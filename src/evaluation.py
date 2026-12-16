"""Выборки вопросов, пакетный поиск и оценка полного ранжирования индекса."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd
from filelock import FileLock

from moodle_docs_4_5_corpus.evaluation.validate_dataset import read_jsonl
from src.artifacts import load_rankings, verify_rankings
from src.chunking import Chunk, chunks_jsonl
from src.config import BASELINE_DIR, EVALUATION_DIR
from src.metrics import evaluate_rankings
from src.retriever import SearchIndex, SearchResult, VectorRetriever

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer


def load_annotations(dataset_dir: Path = EVALUATION_DIR) -> dict[str, dict]:
    """Прочитать вопросы и группы эталонных фрагментов в порядке разметки."""
    return {row["question_id"]: row for row in read_jsonl(dataset_dir / "questions.jsonl")}


def load_queries(dataset_dir: Path = EVALUATION_DIR, split: str = "all") -> dict[str, str]:
    """Получить пары ID и query. Для выборки из разметки читается принадлежность ID."""
    if split not in {"all", "dev", "test"}:
        raise ValueError("Выберите all, dev или test.")
    rows = read_jsonl(dataset_dir / "queries_en.jsonl")
    queries = {row["question_id"]: row["query"] for row in rows}
    if len(queries) != len(rows):
        raise ValueError("Повторяющийся question_id в английских запросах.")
    if split == "all":
        return queries
    wanted = {
        row["question_id"]
        for row in read_jsonl(dataset_dir / "questions.jsonl")
        if row["split"] == split
    }
    if not wanted or not wanted.issubset(queries):
        raise ValueError(f"Для выборки {split} отсутствуют запросы.")
    return {key: query for key, query in queries.items() if key in wanted}


def run_batch(
    retriever: VectorRetriever,
    split: str = "all",
    dataset_dir: Path = EVALUATION_DIR,
    output_dir: Path = BASELINE_DIR,
) -> tuple[Path, int]:
    """Выполнить поиск по выборке и опубликовать проверенный JSONL."""
    queries = load_queries(dataset_dir, split)
    rankings = retriever.search_batch(list(queries.values()))
    suffix = "" if split == "all" else f"_{split}"
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"retrieval_results{suffix}.jsonl"
    with TemporaryDirectory(dir=output_dir) as temporary:
        path = Path(temporary) / destination.name
        with path.open("w", encoding="utf-8") as stream:
            for question_id, results in zip(queries, rankings, strict=True):
                for result in results:
                    row = {
                        "question_id": question_id,
                        "rank": result["rank"],
                        "chunk_id": result["chunk_id"],
                        "score": result["score"],
                    }
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        count = verify_rankings(path, queries.keys(), retriever.chunk_ids)
        with FileLock(str(output_dir / ".index.lock")):
            # За время поиска другое ядро могло опубликовать новый индекс в эту папку.
            if (output_dir / "config.json").exists():
                stored = np.load(output_dir / "embeddings.npy", allow_pickle=False)
                if not np.array_equal(stored, retriever.embeddings) or (
                    output_dir / "chunks.jsonl"
                ).read_bytes() != chunks_jsonl(retriever.chunks):
                    raise ValueError("Индекс изменился. Заново загрузите его перед поиском.")
            path.replace(destination)
    return destination, count


@dataclass
class Run:
    """Полное ранжирование выбранных вопросов и оценки по каждому из них."""

    chunks: tuple[Chunk, ...]
    rankings: dict[str, list[Chunk]]
    scores: pd.DataFrame
    directory: Path
    retriever: VectorRetriever | None = field(default=None, repr=False, compare=False)


def evaluate_index(
    index: SearchIndex,
    annotations: Mapping[str, dict],
    split: str = "dev",
    *,
    dataset_dir: Path = EVALUATION_DIR,
) -> Run:
    """Заново выполнить поиск по текстам запросов указанной выборки."""
    path, _ = run_batch(index.retriever, split, dataset_dir, index.directory)
    ids = [key for key, row in annotations.items() if split == "all" or row["split"] == split]
    ranked = load_rankings(path, index.chunks, ids)
    return Run(
        index.chunks,
        ranked,
        evaluate_rankings(ranked, annotations),
        index.directory,
        index.retriever,
    )


def search_query(
    base: Run | SearchIndex, model: SentenceTransformer, query: str
) -> list[SearchResult]:
    """Получить полную выдачу для произвольного запроса к индексу эксперимента."""
    retriever = base.retriever
    if retriever is not None and retriever.model is model:
        return retriever.search(query, top_k=None)
    matrix = (
        retriever.embeddings
        if retriever is not None
        else np.load(base.directory / "embeddings.npy", allow_pickle=False)
    )
    return VectorRetriever(base.chunks, matrix, model).search(query, top_k=None)


def split_info(annotations: dict[str, dict]) -> pd.DataFrame:
    """Подсчитать одиночные и составные вопросы каждой выборки."""
    frame = pd.DataFrame(annotations.values())
    return pd.crosstab(frame["split"], frame["type"], margins=True, margins_name="Всего")
