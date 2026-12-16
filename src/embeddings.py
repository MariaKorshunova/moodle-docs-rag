"""Локальная модель и кэш нормализованных векторов корпуса."""

from __future__ import annotations

import hashlib
import json
import os
import warnings
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

import numpy as np
from filelock import FileLock

from src.chunking import Chunk, chunks_jsonl
from src.config import BASELINE_DIR, DEVICE, MODEL_CACHE, BaselineConfig

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer
    from transformers import PreTrainedTokenizerBase

MODEL_FILES = (
    "config.json",
    "config_sentence_transformers.json",
    "modules.json",
    "sentence_bert_config.json",
    "1_Pooling/config.json",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.txt",
)


def model_snapshot(config: BaselineConfig, cache_dir: Path = MODEL_CACHE) -> Path:
    """Получить один локальный снимок весов, настроек и быстрого токенизатора."""
    directory = cache_dir / config.model_name.replace("/", "--") / config.model_revision
    if not all((directory / name).is_file() for name in MODEL_FILES):
        from huggingface_hub import snapshot_download

        snapshot_download(
            repo_id=config.model_name,
            revision=config.model_revision,
            local_dir=directory,
            allow_patterns=list(MODEL_FILES),
            cache_dir=cache_dir / ".hub" / "hub",
        )
    return directory


def load_resources(config: BaselineConfig) -> tuple[PreTrainedTokenizerBase, SentenceTransformer]:
    """Загрузить токенизатор и энкодер из одной закреплённой ревизии."""
    os.environ.setdefault("HF_HOME", str(MODEL_CACHE / ".hub"))
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    # Энкодер работает без индикатора прогресса и его необязательных Jupyter-виджетов.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="IProgress not found.*", module=r"tqdm\.auto")
        from sentence_transformers import SentenceTransformer
        from transformers import AutoTokenizer

    path = model_snapshot(config)
    tokenizer = AutoTokenizer.from_pretrained(path, use_fast=True, local_files_only=True)
    model = SentenceTransformer(str(path), device=DEVICE, local_files_only=True)
    return tokenizer, model


def encode_texts(
    model: SentenceTransformer,
    texts: Sequence[str],
    batch_size: int,
) -> np.ndarray:
    """Закодировать только переданные строки одной моделью на CPU."""
    vectors = model.encode(
        list(texts),
        device=DEVICE,
        batch_size=batch_size,
        show_progress_bar=False,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    return np.asarray(vectors, dtype=np.float32)


def validate_embeddings(matrix: np.ndarray, count: int, dimension: int) -> None:
    """Проверить соответствие каждой строке индекса и единичные нормы."""
    if matrix.shape != (count, dimension) or not count or not dimension:
        raise ValueError(f"Форма матрицы {matrix.shape}, ожидалась {(count, dimension)}.")
    if not np.allclose(np.linalg.norm(matrix, axis=1), 1.0, rtol=0, atol=1e-5):
        raise ValueError("Векторы должны быть конечными и единичной длины.")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_metadata(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _cached_matrix(
    directory: Path,
    metadata: dict,
    signature: dict,
) -> np.ndarray | None:
    if any(metadata.get(key) != value for key, value in signature.items()):
        return None
    matrix_path = directory / "embeddings.npy"
    try:
        if _sha256((directory / "chunks.jsonl").read_bytes()) != signature["chunks_sha256"]:
            return None
        if _sha256(matrix_path.read_bytes()) != metadata.get("embeddings_sha256"):
            return None
        matrix = np.load(matrix_path, allow_pickle=False)
        validate_embeddings(matrix, signature["chunk_count"], signature["embedding_dimension"])
    except (FileNotFoundError, ValueError, EOFError):
        # Содержимое неполного или повреждённого кэша восстанавливается из корпуса.
        return None
    return matrix if matrix.dtype == np.float32 else None


def _store_index(
    output_dir: Path, chunks_data: bytes, matrix: np.ndarray, signature: dict,
    batch_size: int, previous: dict,
) -> None:
    """Под блокировкой опубликовать чанки, матрицу и в последнюю очередь их метаданные."""
    chunks_path = output_dir / "chunks.jsonl"
    matrix_path = output_dir / "embeddings.npy"
    config_path = output_dir / "config.json"
    with TemporaryDirectory(dir=output_dir) as temporary:
        staging = Path(temporary)
        (staging / chunks_path.name).write_bytes(chunks_data)
        np.save(staging / matrix_path.name, matrix, allow_pickle=False)
        metadata = {
            **signature,
            "batch_size": batch_size,
            "embeddings_sha256": _sha256((staging / matrix_path.name).read_bytes()),
        }
        (staging / config_path.name).write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        # При смене индекса ранги прежнего запуска теряют привязку к векторам.
        if any(previous.get(k) != v for k, v in metadata.items() if k != "batch_size"):
            for suffix in ("", "_dev", "_test"):
                (output_dir / f"retrieval_results{suffix}.jsonl").unlink(missing_ok=True)
        for path in (chunks_path, matrix_path, config_path):
            (staging / path.name).replace(path)


def load_or_build_embeddings(
    chunks: Sequence[Chunk],
    corpus_sha256: str,
    model: SentenceTransformer,
    config: BaselineConfig,
    output_dir: Path = BASELINE_DIR,
    *,
    force_rebuild: bool = False,
    preparation: dict | None = None,
) -> tuple[np.ndarray, bool]:
    """Вернуть матрицу в порядке чанков и признак загрузки из кэша."""
    if not chunks:
        raise ValueError("Для построения индекса нужен хотя бы один чанк.")
    dimension = model.get_sentence_embedding_dimension()
    chunks_data = chunks_jsonl(chunks)
    signature = {
        "corpus_sha256": corpus_sha256,
        "chunks_sha256": _sha256(chunks_data),
        "model_name": config.model_name,
        "model_revision": config.model_revision,
        "chunk_size": config.chunk_size,
        "chunk_overlap": config.chunk_overlap,
        "max_seq_length": model.max_seq_length,
        "chunk_count": len(chunks),
        "embedding_dimension": dimension,
        "normalize_embeddings": True,
        "dtype": "float32",
        "device": DEVICE,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    if preparation is not None:
        signature["preparation"] = preparation
    with FileLock(str(output_dir / ".index.lock")):
        cached = _read_metadata(output_dir / "config.json")
        if not force_rebuild:
            matrix = _cached_matrix(output_dir, cached, signature)
            if matrix is not None:
                return matrix, True

        matrix = encode_texts(model, [chunk.encoder_text for chunk in chunks], config.batch_size)
        validate_embeddings(matrix, len(chunks), dimension)
        _store_index(output_dir, chunks_data, matrix, signature, config.batch_size, cached)
        return matrix, False
