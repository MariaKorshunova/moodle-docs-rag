"""Диагностика выдачи, покрытия цитат и объёма текста, полученного при поиске."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from src.chunking import Chunk, token_lengths
from src.corpus_audit import Audit
from src.evaluation import Run, search_query
from src.metrics import covered_chars, describe_passages
from src.retriever import SearchIndex

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer
    from transformers import PreTrainedTokenizerBase

OUTCOME_LABELS = (
    "Статья отсутствует",
    "Статья без цитаты",
    "Частичное покрытие",
    "Полное покрытие",
)


def _span_outcome(span: dict, top: Sequence[Chunk]) -> int:
    count = covered_chars(span, top)
    if count == span["end_char"] - span["start_char"]:
        return 3
    if count:
        return 2
    return int(any(chunk.doc_id == span["doc_id"] for chunk in top))


def group_outcomes(
    rankings: Mapping[str, Sequence[Chunk]],
    annotations: Mapping[str, dict],
    k: int = 5,
) -> pd.DataFrame:
    """Классифицировать каждую группу по лучшему покрытию одной допустимой цитаты."""
    rows = []
    for key, ranking in rankings.items():
        top = ranking[:k]
        for group in annotations[key]["evidence"]:
            best = max(_span_outcome(span, top) for span in group["any_of"])
            rows.append((key, group["group_id"], OUTCOME_LABELS[best]))
    return pd.DataFrame(rows, columns=["Вопрос", "Группа", "Исход"])


def diagnose_baseline(run: Run, annotations: Mapping[str, dict]) -> pd.DataFrame:
    """Подсчитать три типа промахов и составные вопросы с одним подтверждением в top-5."""
    outcomes = group_outcomes(run.rankings, annotations)
    rows = []
    for label in OUTCOME_LABELS[:-1]:
        groups = outcomes.loc[outcomes["Исход"] == label, "Группа"]
        rows.append((label, "группы цитат", len(groups), len(outcomes), ", ".join(groups.head(3))))
    multi = run.scores.loc[run.scores["type"] == "multi", "Recall@5"]
    one_part = multi.index[multi.eq(0.5)]
    rows.append(
        (
            "Найдена одна из двух частей",
            "вопросы multi",
            len(one_part),
            len(multi),
            ", ".join(one_part[:3]),
        )
    )
    return pd.DataFrame(
        rows, columns=["Промах в top-5", "Единица", "Случаев", "Всего", "Примеры ID"]
    )


def noise_top5(audit: Audit, rankings: Mapping[str, Sequence[Chunk]]) -> list[str]:
    """Найти вопросы, в выдаче которых встречается текст согласия видеоплеера."""
    spans = [
        {
            "doc_id": article.doc_id,
            "start_char": article.blocks[i]["begin"],
            "end_char": article.blocks[i]["stop"],
        }
        for article in audit.articles.values()
        for i in article.noise
    ]
    return [
        key
        for key, ranking in rankings.items()
        if any(covered_chars(span, ranking[:5]) for span in spans)
    ]


def baseline_facts(
    audit: Audit,
    base: Run,
    annotations: Mapping[str, dict],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Свести исходы групп и наблюдения по полному ранжированию baseline."""
    groups = group_outcomes(base.rankings, annotations)
    outcomes = groups["Исход"].value_counts().to_frame("Групп")
    facts = pd.DataFrame(
        [
            ("Групп доказательств", len(groups)),
            ("Вопросов с соседними окнами в top-5", int(base.scores["adjacent_top5"].sum())),
            ("Вопросов с текстом плеера в top-5", len(noise_top5(audit, base.rankings))),
            (
                "Вопросов без целой цитаты в любом отдельном чанке",
                base.scores["first_rank"].isna().sum(),
            ),
        ],
        columns=["Наблюдение", "Количество"],
    )
    return outcomes, facts


def chunk_sizes(
    base: SearchIndex,
    indexes: Mapping[str, SearchIndex],
    tokenizer: PreTrainedTokenizerBase,
) -> pd.DataFrame:
    """Измерить длины исходных тел и фактических входов энкодера по индексам."""
    rows = []
    for name, index in [("baseline", base), *indexes.items()]:
        chunks = index.chunks
        bodies = token_lengths(tokenizer, [chunk.text for chunk in chunks])
        inputs = token_lengths(
            tokenizer, [chunk.encoder_text for chunk in chunks], add_special_tokens=True
        )
        rows.append(
            (
                name,
                len(chunks),
                min(bodies),
                np.median(bodies),
                max(bodies),
                np.median(inputs),
                max(inputs),
            )
        )
    return pd.DataFrame(
        rows,
        columns=[
            "Индекс",
            "Чанки",
            "Мин. тело",
            "Медиана тела",
            "Макс. тело",
            "Медиана входа",
            "Макс. входа",
        ],
    )


def budget_table(runs: Mapping[str, Run], tokenizer: PreTrainedTokenizerBase) -> pd.DataFrame:
    """Измерить объём первых пяти поисковых текстов для вопросов test."""
    rows = []
    for name, run in runs.items():
        sizes = token_lengths(tokenizer, [chunk.encoder_text for chunk in run.chunks])
        lengths = {chunk.chunk_id: size for chunk, size in zip(run.chunks, sizes, strict=True)}
        ids = run.scores.index[run.scores["split"] == "test"]
        values = [sum(lengths[chunk.chunk_id] for chunk in run.rankings[key][:5]) for key in ids]
        rows.append((name, len(values), np.median(values), np.mean(values)))
    return pd.DataFrame(
        rows,
        columns=[
            "Индекс",
            "Вопросов test",
            "Медиана токенов в top-5",
            "Среднее токенов в top-5",
        ],
    )


def _evidence_excerpt(chunk: Chunk, groups: list[dict], audit: Audit) -> str:
    hits = ((covered_chars(span, [chunk]), span) for group in groups for span in group["any_of"])
    count, span = max(hits, key=lambda pair: pair[0], default=(0, None))
    if count:
        for doc_id, start, end in chunk.evidence_ranges:
            if doc_id == span["doc_id"] and max(start, span["start_char"]) < min(
                end, span["end_char"]
            ):
                # Выдержка ограничена дословным отрезком даже для чанков с несколькими источниками.
                left = max(start, span["start_char"] - 25)
                return audit.articles[doc_id].text[left : min(left + 145, end)]
    return chunk.text[:145]


def rank_examples(
    runs: Mapping[str, Run],
    ids: Iterable[str],
    annotations: Mapping[str, dict],
    queries: Mapping[str, str],
    audit: Audit,
    depth: int = 3,
) -> pd.DataFrame:
    """Сопоставить ранги с дословными выдержками около наибольшего пересечения с цитатой."""
    rows = []
    for key in ids:
        for name, run in runs.items():
            for rank, chunk in enumerate(run.rankings[key][:depth], 1):
                article = audit.articles[chunk.doc_id]
                section = next(
                    s
                    for s in reversed(article.sections)
                    if article.blocks[s.start]["begin"] <= chunk.start_char
                )
                excerpt = _evidence_excerpt(chunk, annotations[key]["evidence"], audit)
                rows.append(
                    (
                        key,
                        queries[key],
                        name,
                        rank,
                        chunk.chunk_id,
                        chunk.doc_id,
                        section.label,
                        excerpt,
                        article.section_url(section),
                    )
                )
    return pd.DataFrame(
        rows,
        columns=[
            "Вопрос",
            "Запрос",
            "Индекс",
            "Ранг",
            "Чанк",
            "Документ",
            "Раздел начала чанка",
            "Найденный текст",
            "Источник",
        ],
    )


def passage_comparison(
    runs: Mapping[str, Run],
    ids: Sequence[str],
    annotations: Mapping[str, dict],
) -> pd.DataFrame:
    """Сопоставить покрытие одних и тех же цитат разными индексами."""
    frames = [
        describe_passages({key: run.rankings[key] for key in ids}, annotations).assign(Индекс=name)
        for name, run in runs.items()
    ]
    return pd.concat(frames, ignore_index=True)


def change_cases(frame: pd.DataFrame) -> list[str]:
    """Выбрать максимальный рост и снижение на test с разрешением равенства по ID."""
    test = frame[frame["split"] == "test"].sort_index()
    delta = test["∆"]
    improved, declined = delta[delta > 0], delta[delta < 0]
    cases = []
    if not improved.empty:
        cases.append(improved.idxmax())
    if not declined.empty:
        cases.append(declined.idxmin())
    return cases


def outcomes_by_split(frame: pd.DataFrame) -> pd.DataFrame:
    """Подсчитать улучшения, ухудшения и равные оценки на каждой выборке."""
    counts = pd.crosstab(frame["split"], frame["Исход"]).reindex(
        columns=["Выше", "Ниже", "Без изменения"], fill_value=0
    )
    counts.loc["Все"] = counts.sum()
    return counts


def original_search(
    base: Run | SearchIndex, model: SentenceTransformer, query: str
) -> pd.DataFrame:
    """Показать top-5 ручного запроса и место фрагмента о продлении времени в примере."""
    rows = []
    marker = "15-min extension for a student"
    manual_example = query == "How can I give a student extra time on a quiz?"
    for result in search_query(base, model, query):
        text = result["text"]
        show_marker = manual_example and result["doc_id"] == "D02" and marker in text
        if result["rank"] <= 5 or show_marker:
            start = max(0, text.index(marker) - 35) if show_marker else 0
            rows.append(
                (
                    "ручной",
                    result["rank"],
                    result["chunk_id"],
                    result["score"],
                    text[start : start + 165],
                    result["source_url"],
                )
            )
    return pd.DataFrame(
        rows,
        columns=[
            "ID запроса",
            "Ранг",
            "Чанк",
            "Сходство",
            "Фрагмент найденного текста",
            "Источник",
        ],
    )
