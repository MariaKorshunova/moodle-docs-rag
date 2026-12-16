"""Запись JSON-артефактов и чтение проверенных полных ранжирований."""

import json
import math
from collections.abc import Collection, Iterator, Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

from src.chunking import Chunk


def write_json(path: Path, value: object) -> None:
    """Опубликовать JSON только после успешной сериализации."""
    with TemporaryDirectory(dir=path.parent) as temporary:
        staged = Path(temporary) / path.name
        with staged.open("w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        staged.replace(path)


def _ranking_rows(
    path: Path,
    question_ids: Collection[str],
    chunk_ids: Collection[str],
) -> Iterator[tuple[str, str]]:
    expected = set(chunk_ids)
    seen: dict[str, set[str]] = {key: set() for key in question_ids}
    previous: dict[str, tuple[float, str]] = {}
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if not isinstance(row, dict) or row.keys() != {
                "question_id",
                "rank",
                "chunk_id",
                "score",
            }:
                raise ValueError("Неверные поля строки ранжирования.")
            key, chunk_id = row["question_id"], row["chunk_id"]
            if key not in seen or chunk_id not in expected:
                raise ValueError("Неизвестный вопрос или чанк.")
            found = seen[key]
            if chunk_id in found or row["rank"] != len(found) + 1:
                raise ValueError(f"{key}: повтор чанка или нарушение нумерации.")
            score = row["score"]
            if not isinstance(score, (int, float)) or not math.isfinite(score):
                raise ValueError(f"{key}: ожидалось конечное значение сходства.")
            order = (-score, chunk_id)
            if key in previous and order < previous[key]:
                raise ValueError(f"{key}: нарушен порядок сходства.")
            found.add(chunk_id)
            previous[key] = order
            yield key, chunk_id
    if any(found != expected for found in seen.values()):
        raise ValueError("Сохранено неполное ранжирование.")


def verify_rankings(
    path: Path,
    question_ids: Collection[str],
    chunk_ids: Collection[str],
) -> int:
    """Проверить состав, порядок и полноту выдачи, вернуть число строк."""
    return sum(1 for _ in _ranking_rows(path, question_ids, chunk_ids))


def load_rankings(
    path: Path,
    chunks: Sequence[Chunk],
    question_ids: Collection[str],
) -> dict[str, list[Chunk]]:
    """Прочитать и проверить полные ранжирования за один проход по файлу."""
    by_id = {chunk.chunk_id: chunk for chunk in chunks}
    rankings: dict[str, list[Chunk]] = {key: [] for key in question_ids}
    for key, chunk_id in _ranking_rows(path, question_ids, by_id.keys()):
        rankings[key].append(by_id[chunk_id])
    return rankings
