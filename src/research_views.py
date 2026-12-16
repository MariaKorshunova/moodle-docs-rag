"""Представление таблиц и графиков, используемых исследовательским ноутбуком."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from html import escape
from textwrap import fill
from typing import TYPE_CHECKING

import matplotlib.pyplot as plt
import pandas as pd
from IPython.display import HTML, display

from src.config import DEFAULT_CHUNK_SIZE
from src.corpus_analysis import (
    before_after,
    cleaning_example,
    dictionary_statistics,
    faq_mixing,
    length_summary,
    long_sections_label,
    overlap_example,
    structure_examples,
)
from src.diagnostics import (
    baseline_facts,
    budget_table,
    chunk_sizes,
    original_search,
    outcomes_by_split,
)
from src.evaluation import split_info
from src.transform import verify_sources

if TYPE_CHECKING:
    from src.corpus_audit import Audit
    from src.retriever import SearchIndex
    from src.transform import PreparedIndex

__all__ = [
    "baseline_facts",
    "before_after",
    "budget_table",
    "cache_status",
    "chunk_sizes",
    "cleaning_example",
    "details",
    "dictionary_tables",
    "faq_mixing",
    "feature_chart",
    "length_summary",
    "lengths_chart",
    "metric_chart",
    "original_search",
    "outcomes_by_split",
    "overlap_example",
    "provenance_example",
    "references_table",
    "rule_counts",
    "show",
    "split_info",
    "structure_examples",
    "verify_sources",
]


def _table_html(frame: pd.DataFrame, index: bool = False, *, round_floats: bool = False) -> str:
    with pd.option_context("display.max_colwidth", None):
        return frame.to_html(
            index=index,
            escape=True,
            render_links=True,
            border=0,
            float_format="{:.4f}".format if round_floats else None,
        )


def show(frame: pd.DataFrame, index: bool = False) -> None:
    """Вывести таблицу с кликабельными ссылками на источники."""
    display(HTML(_table_html(frame, index, round_floats=True)))


def details(title: str, frame: pd.DataFrame) -> None:
    """Поместить подробную таблицу в раскрываемый блок."""
    display(HTML(f"<details><summary>{escape(title)}</summary>{_table_html(frame)}</details>"))


def lengths_chart(sections: pd.DataFrame, window: int) -> None:
    """Показать распределение длин разделов и границу токенного окна."""
    _, ax = plt.subplots(figsize=(8, 3.3), constrained_layout=True)
    ax.hist(sections["Токены"], bins=24, color="#396b83", edgecolor="white")
    ax.axvline(window, color="#ab4e21", linestyle="--", label=f"Окно {window} токенов")
    ax.set(
        title="Длина разделов исходных статей",
        xlabel="Длина, токены MiniLM",
        ylabel="Количество разделов",
    )
    ax.legend()
    plt.show()


def feature_chart(features: pd.DataFrame) -> None:
    """Показать число статей с выбранными структурными признаками."""
    names = [
        long_sections_label(features.attrs.get("window", DEFAULT_CHUNK_SIZE)),
        "Текстовые отсылки · кандидаты",
        "Ссылки на другие статьи корпуса",
        "Сокращения · употребления",
        "Списки после вводной фразы",
        "Таблицы с иллюстрациями",
        "Таблицы данных",
        "Термин и определение",
        "Вопрос и ответ FAQ",
        "Служебные блоки видеоплеера",
    ]
    values = features.loc[names, "Статей"].sort_values()
    total = features.attrs.get("article_count")
    _, ax = plt.subplots(figsize=(8.3, 4.6), constrained_layout=True)
    bars = ax.barh([fill(name, 32) for name in values.index], values, color="#477765")
    ax.bar_label(bars, padding=3)
    ax.set(
        xlabel=f"Количество статей из {total}" if total is not None else "Количество статей",
        title="В скольких статьях встречается признак",
        xlim=(0, (total if total is not None else values.max()) + 1),
    )
    plt.show()


def metric_chart(comparison: pd.DataFrame) -> None:
    """Сопоставить метрики исходного и выбранного индексов на test."""
    frame = comparison.query("Выборка == 'test' and Тип == 'все'").set_index("Метрика")
    ax = frame[["Baseline", "Преобразование"]].plot.bar(
        figsize=(8.3, 4), rot=0, color=["#576c80", "#257464"], width=0.73
    )
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=9)
    ax.set(
        title=f"Качество поиска на {frame['Вопросов'].iloc[0]} отложенных вопросах",
        ylabel="Значение метрики",
        xlabel="",
        ylim=(0, 1.03),
    )
    ax.legend(loc="upper left", ncol=2)
    ax.figure.tight_layout()
    plt.show()


def dictionary_tables(audit: Audit) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Подписать таблицы сокращений и вывести число неоднозначных расшифровок."""
    forms, resolutions, candidates, ambiguous = dictionary_statistics(audit)
    resolutions.index = resolutions.index.map(
        {
            "abbreviation": "Сокращения",
            "article_link": "Ссылка на статью",
            "section_link": "Ссылка на раздел внутри снимка",
            "text_ref": "Текстовая отсылка",
            "outside_anchor": "Адрес с якорем вне снимка",
            "outside_link": "Другой адрес вне снимка",
        }
    )
    print(f"Различных кандидатов в сокращения: {candidates}. Подтверждённых форм: {len(forms)}.")
    print(f"Сокращений с конкурирующими расшифровками: {ambiguous}.")
    return forms, resolutions


def references_table(ids: Iterable[str], annotations: Mapping[str, dict]) -> pd.DataFrame:
    """Развернуть эталонные цитаты и ссылки выбранных вопросов в строки таблицы."""
    rows = []
    for key in ids:
        question = annotations[key]
        for group in question["evidence"]:
            for span in group["any_of"]:
                rows.append(
                    (
                        key,
                        question["split"],
                        question["question_en"],
                        question["question_ru"],
                        question["answer_ru"],
                        group["group_id"],
                        span["doc_id"],
                        span["section"],
                        span["quote"],
                        span["url"],
                    )
                )
    return pd.DataFrame(
        rows,
        columns=[
            "ID",
            "Выборка",
            "Запрос в поиске",
            "Перевод",
            "Эталонный ответ",
            "Группа",
            "Статья",
            "Раздел",
            "Дословная цитата",
            "Источник",
        ],
    )


def provenance_example(index: PreparedIndex) -> tuple[str, pd.DataFrame]:
    """Показать источники первого чанка с несколькими дословными отрезками."""
    chunk = next(c for c in index.chunks if len(c.source_segments) > 1)
    rows = [
        ("Дословный отрезок", s.doc_id, f"[{s.start_char}, {s.end_char})", s.text[:100])
        for s in chunk.source_segments
    ]
    rows.extend(
        (
            "Контекст · " + item.rule,
            item.doc_id,
            str(item.ranges) if item.ranges else "манифест",
            item.text[:110],
        )
        for item in chunk.added_context
    )
    return chunk.chunk_id, pd.DataFrame(rows, columns=["Тип", "Источник", "Координаты", "Текст"])


def cache_status(indexes: Mapping[str, SearchIndex]) -> pd.DataFrame:
    """Показать размер индекса и источник его матрицы."""
    return pd.DataFrame(
        [(name, len(index.chunks), index.cache_hit) for name, index in indexes.items()],
        columns=["Вариант", "Чанки", "Матрица загружена из кэша"],
    )


def rule_counts(indexes: Mapping[str, PreparedIndex]) -> pd.DataFrame:
    """Подписать счётчики правил из отчётов преобразований."""
    counts = pd.DataFrame({name: dict(index.report) for name, index in indexes.items()})
    return (
        counts.fillna(0)
        .astype(int)
        .rename(
            index={
                "heading": "Заголовок и путь",
                "article_link": "Название связанной статьи",
                "text_ref": "Явная текстовая отсылка",
                "section_link": "Целевой раздел ссылки",
                "column": "Подпись колонки",
                "abbreviation": "Расшифровка сокращения",
            }
        )
    )
