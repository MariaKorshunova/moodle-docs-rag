"""Пути проекта и параметры воспроизводимого эксперимента."""

from dataclasses import dataclass
from numbers import Integral
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CORPUS_DIR = PROJECT_ROOT / "moodle_docs_4_5_corpus"
EVALUATION_DIR = CORPUS_DIR / "evaluation"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
BASELINE_DIR = ARTIFACTS_DIR / "baseline"
RESEARCH_DIR = ARTIFACTS_DIR / "research"
MODEL_CACHE = ARTIFACTS_DIR / "models"

DEVICE = "cpu"
VARIANTS = ("structure", "clean", "context")
REFERENCE_EXCERPT_TOKENS = 20
COLUMN_RESERVE_TOKENS = 8
DEFAULT_CHUNK_SIZE = 200
DEFAULT_BATCH_SIZE = 32


@dataclass(frozen=True)
class BaselineConfig:
    """Параметры разбиения и кодирования документов и запросов."""

    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    model_revision: str = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
    chunk_size: int = DEFAULT_CHUNK_SIZE
    chunk_overlap: int = 30
    batch_size: int = DEFAULT_BATCH_SIZE

    def __post_init__(self) -> None:
        counts = (self.chunk_size, self.chunk_overlap, self.batch_size)
        if any(isinstance(n, bool) or not isinstance(n, Integral) for n in counts):
            raise ValueError("Размеры окна, перекрытия и пакета должны быть целыми.")
        if not 0 <= self.chunk_overlap < self.chunk_size:
            raise ValueError("Требуется 0 <= chunk_overlap < chunk_size.")
        if self.batch_size < 1:
            raise ValueError("batch_size должен быть положительным.")
