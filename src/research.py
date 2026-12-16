"""Построение baseline, выбор преобразования на dev и парная оценка эксперимента."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from src.artifacts import write_json
from src.chunking import Chunk, chunk_documents
from src.config import RESEARCH_DIR, VARIANTS, BaselineConfig
from src.corpus_analysis import corpus_tables, examples_from_corpus
from src.diagnostics import (
    change_cases,
    diagnose_baseline,
    group_outcomes,
    noise_top5,
    passage_comparison,
    rank_examples,
)
from src.document_loader import load_documents
from src.embeddings import load_or_build_embeddings
from src.evaluation import Run, evaluate_index
from src.evaluation import load_annotations as dataset
from src.metrics import aggregates
from src.retriever import SearchIndex, VectorRetriever

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer
    from transformers import PreTrainedTokenizerBase

__all__ = [
    "Run",
    "aggregates",
    "build_baseline",
    "change_cases",
    "changes",
    "comparison",
    "corpus_tables",
    "dataset",
    "dev_comparison",
    "diagnose_baseline",
    "evaluate_effect",
    "evaluate_index",
    "examples_from_corpus",
    "freeze_choice",
    "group_outcomes",
    "noise_top5",
    "passage_comparison",
    "rank_examples",
    "select_on_dev",
]

SELECTION_METRICS = ("Recall@5", "MRR", "Recall@3")


def build_baseline(
    tokenizer: PreTrainedTokenizerBase | None,
    model: SentenceTransformer,
    config: BaselineConfig,
    output_root: Path = RESEARCH_DIR,
    *,
    chunks: Sequence[Chunk] | None = None,
    expected_checksum: str | None = None,
) -> SearchIndex[Chunk]:
    """Построить исходный индекс по каноническому тексту HTML."""
    docs, digest = load_documents()
    if expected_checksum is not None and digest != expected_checksum:
        raise ValueError("Индекс и аудит используют разные снимки корпуса.")
    if chunks is None:
        if tokenizer is None:
            raise ValueError("Для разбиения документов нужен токенизатор.")
        chunks = chunk_documents(docs, tokenizer, config, model.max_seq_length)
    directory = output_root / "baseline"
    matrix, hit = load_or_build_embeddings(chunks, digest, model, config, directory)
    return SearchIndex(VectorRetriever(chunks, matrix, model, config.batch_size), directory, hit)


def dev_comparison(baseline: Run, trials: Mapping[str, Run]) -> pd.DataFrame:
    """Сравнить варианты на одних и тех же вопросах dev."""
    dev = baseline.scores[baseline.scores["split"] == "dev"]
    rows = {"baseline": aggregates(dev)}
    for name, run in trials.items():
        if set(run.scores["split"]) != {"dev"}:
            raise ValueError("Выбор варианта допускает только dev.")
        if set(run.scores.index) != set(dev.index):
            raise ValueError("Разные вопросы dev.")
        rows[name] = aggregates(run.scores)
    return pd.DataFrame.from_dict(rows, orient="index")


def freeze_choice(
    table: pd.DataFrame,
    indexes: Mapping[str, SearchIndex],
    directory: Path = RESEARCH_DIR,
) -> str:
    """Зафиксировать выбор по dev и снимок выбранного индекса перед оценкой на test."""
    best = max(
        VARIANTS, key=lambda name: tuple(table.loc[name, metric] for metric in SELECTION_METRICS)
    )
    metadata = json.loads((indexes[best].directory / "config.json").read_text(encoding="utf-8"))
    choice = {
        "variant": best,
        "selection_split": "dev",
        "tie_order": list(VARIANTS),
        "criteria": list(SELECTION_METRICS),
        "dev": table.to_dict("index"),
        "index": metadata,
    }
    write_json(directory / "dev_selection.json", choice)
    return best


def select_on_dev(
    baseline_dev: Run,
    indexes: Mapping[str, SearchIndex],
    annotations: Mapping[str, dict],
    output_root: Path = RESEARCH_DIR,
) -> tuple[str, pd.DataFrame]:
    """Оценить преобразования на dev и вернуть выбранный вариант и таблицу оценок."""
    trials = {name: evaluate_index(indexes[name], annotations, split="dev") for name in VARIANTS}
    table = dev_comparison(baseline_dev, trials)
    return freeze_choice(table, indexes, output_root), table


def comparison(baseline: Run, final: Run) -> pd.DataFrame:
    """Сравнить оценки на общих ID. All@5 рассчитывается по составным вопросам."""
    if set(baseline.scores.index) != set(final.scores.index):
        raise ValueError("Наборы вопросов различаются.")
    rows = []
    for split, kind in (
        ("test", "все"),
        ("all", "все"),
        ("test", "single"),
        ("test", "multi"),
        ("all", "single"),
        ("all", "multi"),
    ):
        subset = baseline.scores
        if split != "all":
            subset = subset[subset["split"] == split]
        if kind != "все":
            subset = subset[subset["type"] == kind]
        before = aggregates(subset)
        after = aggregates(final.scores.loc[subset.index])
        for metric in ("Recall@3", "Recall@5", "MRR", "All@5 multi"):
            if metric == "All@5 multi" and pd.isna(before[metric]):
                continue
            scale = 1 if metric == "MRR" else 100
            multi_counts = (
                f"{before['Обе части']} → {after['Обе части']}" if metric == "All@5 multi" else ""
            )
            rows.append(
                {
                    "Выборка": split,
                    "Тип": kind,
                    "Вопросов": len(subset),
                    "Метрика": metric,
                    "Baseline": before[metric],
                    "Преобразование": after[metric],
                    "∆": scale * (after[metric] - before[metric]),
                    "Ед. ∆": "абс." if scale == 1 else "п. п.",
                    "Обе части до → после": multi_counts,
                }
            )
    return pd.DataFrame(rows)


def changes(baseline: Run, final: Run) -> pd.DataFrame:
    """Рассчитать парное изменение Recall@5 для каждого вопроса."""
    frame = baseline.scores[["split", "type", "Recall@5"]].rename(columns={"Recall@5": "До"})
    frame["После"] = final.scores["Recall@5"]
    frame["∆"] = frame["После"] - frame["До"]
    frame["Исход"] = "Без изменения"
    frame.loc[frame["∆"] > 0, "Исход"] = "Выше"
    frame.loc[frame["∆"] < 0, "Исход"] = "Ниже"
    return frame


def evaluate_effect(
    baseline_index: SearchIndex,
    selected_index: SearchIndex,
    annotations: Mapping[str, dict],
    output_root: Path = RESEARCH_DIR,
) -> tuple[Run, Run, pd.DataFrame, pd.DataFrame]:
    """Оценить два индекса на одинаковых запросах и записать агрегаты и парные разности."""
    baseline = evaluate_index(baseline_index, annotations, split="all")
    final = evaluate_index(selected_index, annotations, split="all")
    table = comparison(baseline, final)
    paired = changes(baseline, final)
    write_json(output_root / "comparison.json", table.to_dict("records"))
    write_json(output_root / "paired_questions.json", paired.reset_index().to_dict("records"))
    return baseline, final, table, paired
