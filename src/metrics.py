"""Оценка полного ранжирования по символьным интервалам эталонных цитат."""

from collections.abc import Mapping, Sequence

import pandas as pd

from src.artifacts import load_rankings
from src.chunking import Chunk

__all__ = [
    "aggregates",
    "covered_chars",
    "describe_passages",
    "evaluate_rankings",
    "first_complete_rank",
    "has_adjacent_chunks",
    "load_rankings",
    "summarize_metrics",
]


def covered_chars(span: dict, chunks: Sequence[Chunk]) -> int:
    """Длина объединения пересечений с цитатой в одной исходной статье."""
    begin, end = span["start_char"], span["end_char"]
    intervals = sorted(
        (max(begin, left), min(end, right))
        for c in chunks
        for doc_id, left, right in c.evidence_ranges
        if doc_id == span["doc_id"] and right > begin and left < end
    )
    covered, cursor = 0, begin
    for left, right in intervals:
        covered += max(0, right - max(cursor, left))
        cursor = max(cursor, right)
    return covered


def _group_covered(group: dict, chunks: Sequence[Chunk]) -> bool:
    return any(
        covered_chars(span, chunks) == span["end_char"] - span["start_char"]
        for span in group["any_of"]
    )


def first_complete_rank(group: dict, ranking: Sequence[Chunk]) -> int | None:
    """Первый отдельный чанк, содержащий целиком любой вариант данной группы."""
    for rank, chunk in enumerate(ranking, start=1):
        if _group_covered(group, [chunk]):
            return rank
    return None


def has_adjacent_chunks(chunks: Sequence[Chunk]) -> bool:
    """Есть ли в выдаче два соседних окна одной статьи, независимо от их рангов."""
    positions = {(chunk.doc_id, chunk.chunk_index) for chunk in chunks}
    return any((doc_id, index + 1) in positions for doc_id, index in positions)


def _passage_details(group_id: str, span: dict, ranking: Sequence[Chunk]) -> dict:
    size = span["end_char"] - span["start_char"]
    pieces = []
    first, first_count, whole, together = "—", 0, "—", "—"
    for rank, chunk in enumerate(ranking, start=1):
        count = covered_chars(span, [chunk])
        if not count:
            continue
        if not pieces:
            first, first_count = f"{rank} · {chunk.chunk_id}", count
        pieces.append(chunk)
        if count == size and whole == "—":
            whole = f"{rank} · {chunk.chunk_id}"
        if together == "—" and covered_chars(span, pieces) == size:
            together = str(rank)
    return {
        "Группа": group_id, "Документ": span["doc_id"], "Первое пересечение": first,
        "Символы в нём": f"{first_count}/{size}", "Покрыто в top-5": covered_chars(span, ranking[:5]) / size,
        "Первый чанк с целой цитатой": whole, "Ранг покрытия в объединении": together,
    }


def describe_passages(
    rankings: Mapping[str, Sequence[Chunk]], annotations: Mapping[str, dict],
) -> pd.DataFrame:
    """Показать частичные и полные попадания для цитат выбранных вопросов."""
    rows = [
        _passage_details(group["group_id"], span, ranking)
        for key, ranking in rankings.items()
        for group in annotations[key]["evidence"]
        for span in group["any_of"]
    ]
    return pd.DataFrame(rows)


def evaluate_rankings(
    rankings: Mapping[str, Sequence[Chunk]],
    annotations: Mapping[str, dict],
) -> pd.DataFrame:
    """Рассчитать долю найденных групп и обратный ранг по каждому вопросу."""
    rows = []
    for key, ranking in rankings.items():
        question = annotations[key]
        groups = question["evidence"]
        ranks = [first_complete_rank(group, ranking) for group in groups]
        first = min((rank for rank in ranks if rank is not None), default=None)
        row = {
            "question_id": key,
            "split": question["split"],
            "type": question["type"],
            "first_rank": first,
            "RR": 1 / first if first is not None else 0.0,
            "adjacent_top5": has_adjacent_chunks(ranking[:5]),
        }
        for k in (3, 5):
            top = ranking[:k]
            found = sum(_group_covered(group, top) for group in groups)
            row[f"Recall@{k}"] = found / len(groups)
            row[f"Full@{k}"] = found == len(groups)
        rows.append(row)
    return pd.DataFrame(rows).set_index("question_id")


def _mean_metrics(scores: pd.DataFrame) -> dict:
    return {
        "Вопросов": len(scores),
        "Recall@3": scores["Recall@3"].mean(),
        "Recall@5": scores["Recall@5"].mean(),
        "MRR": scores["RR"].mean(),
    }


def aggregates(scores: pd.DataFrame) -> dict:
    """Усреднить метрики выборки и выделить полные ответы на составные вопросы."""
    multi = scores.loc[scores["type"] == "multi", "Full@5"]
    return {
        **_mean_metrics(scores),
        "All@5 multi": multi.mean(),
        "Обе части": f"{int(multi.sum())}/{len(multi)}" if len(multi) else "—",
    }


def summarize_metrics(scores: pd.DataFrame) -> pd.DataFrame:
    """Усреднить по вопросам для всей выбранной совокупности и её подгрупп."""
    splits = list(scores.groupby("split", sort=True))
    if len(splits) > 1:
        splits.insert(0, ("all", scores))
    rows = []
    for split, subset in splits:
        for kind, group in [("все", subset), *subset.groupby("type", sort=True)]:
            rows.append(
                {
                    "Выборка": split,
                    "Тип": kind,
                    **_mean_metrics(group),
                    "Все группы@3": group["Full@3"].mean(),
                    "Все группы@5": group["Full@5"].mean(),
                }
            )
    return pd.DataFrame(rows).set_index(["Выборка", "Тип"])
