"""Описательная статистика корпуса и примеры структурных связей в исходных статьях."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING

import pandas as pd

from src.chunking import Chunk
from src.config import DEFAULT_CHUNK_SIZE
from src.corpus_audit import Audit, StructuredArticle, decisions

if TYPE_CHECKING:
    from src.retriever import SearchIndex
    from src.transform import PreparedChunk, PreparedIndex


def long_sections_label(window: int) -> str:
    return f"Разделы длиннее {window} токенов"


def _article_features(
    article: StructuredArticle,
    audit: Audit,
    windows: Sequence[Chunk],
    window: int,
) -> dict[str, int]:
    links = Counter(ref.kind for ref in article.references)
    resolved = Counter(ref.kind for ref in article.references if ref.target)
    tables = Counter(kind for kind, _ in article.tables)
    counts = {
        long_sections_label(window): sum(s.tokens > window for s in article.sections),
        "Текстовые отсылки · кандидаты": links["text_ref"],
        "Текстовые отсылки · подтверждены": resolved["text_ref"],
        "Ссылки на раздел · разрешены": resolved["section_link"],
        "Ссылки на другие статьи корпуса": resolved["article_link"],
        "Ссылки на раздел · кандидаты": links["section_link"],
        "Адреса с якорем вне снимка": links["outside_anchor"],
        "Другие адреса вне снимка": links["outside_link"],
        "Сокращения · употребления": len(article.uses),
        "Сокращения · с расшифровкой": sum(
            audit.unique_definition(w) is not None for _, w in article.uses
        ),
        "Таблицы данных": tables["data"],
        "Таблицы с иллюстрациями": tables["layout"],
        "Таблицы неопределённого типа": tables["unknown"],
        "Списки после вводной фразы": len(article.lists),
        "Термины dt · кандидаты": sum(n.tag == "dt" and bool(n.blocks) for n in article.nodes),
    }
    for label, pairs in (
        ("Термин и определение", article.terms),
        ("Вопрос и ответ FAQ", article.faqs),
    ):
        counts[label] = len(pairs)
        broken = 0
        for first, stop in pairs:
            start_char = article.blocks[first]["begin"]
            end_char = article.blocks[stop - 1]["stop"]
            if not any(c.start_char <= start_char and c.end_char >= end_char for c in windows):
                broken += 1
        counts[label + " · целиком вне одного окна"] = broken
    counts["Служебные блоки видеоплеера"] = len(article.noise)
    return counts


def corpus_tables(
    audit: Audit,
    baseline_chunks: Sequence[Chunk],
    window: int = DEFAULT_CHUNK_SIZE,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Свести длины статей и разделов, число вхождений и число статей с каждым признаком."""
    windows = defaultdict(list)
    for chunk in baseline_chunks:
        windows[chunk.doc_id].append(chunk)
    documents, sections, feature_rows = [], [], []
    for article in audit.articles.values():
        key = article.doc_id
        documents.append(
            (key, article.title, len(article.text), len(article.text.split()), article.tokens)
        )
        sections.extend((key, section.label, section.tokens) for section in article.sections)
        counts = _article_features(article, audit, windows[key], window)
        feature_rows.extend((key, feature, count) for feature, count in counts.items())

    features = pd.DataFrame(feature_rows, columns=["ID", "Признак", "Число"])
    per_article = features.pivot(index="ID", columns="Признак", values="Число")
    totals = features.groupby("Признак", sort=False)["Число"].agg(
        Вхождений="sum", Статей=lambda values: int((values > 0).sum())
    )
    totals.attrs.update(article_count=len(documents), window=window)
    docs = pd.DataFrame(documents, columns=["ID", "Статья", "Символы", "Слова", "Токены"])
    return (
        docs.join(per_article, on="ID"),
        pd.DataFrame(sections, columns=["ID", "Раздел", "Токены"]),
        totals,
    )


def length_summary(docs: pd.DataFrame, sections: pd.DataFrame, window: int) -> pd.DataFrame:
    """Сопоставить распределения длин статей и разделов с размером окна."""
    rows = []
    for kind, frame in (("Статьи", docs), ("Разделы", sections)):
        lengths = frame["Токены"]
        longer = lengths > window
        rows.append(
            (kind, len(frame), lengths.median(), lengths.max(), longer.sum(), longer.mean())
        )
    return pd.DataFrame(
        rows,
        columns=[
            "Единица",
            "Число",
            "Медиана, токены",
            "Максимум, токены",
            f"Длиннее {window}",
            "Доля",
        ],
    )


def dictionary_statistics(audit: Audit) -> tuple[pd.DataFrame, pd.DataFrame, int, int]:
    """Подсчитать употребления, варианты расшифровок и исходы разрешения ссылок."""
    uses = Counter(word for article in audit.articles.values() for _, word in article.uses)
    rows = [
        (
            word,
            " / ".join(dict.fromkeys(form.text for form in forms)),
            ", ".join(dict.fromkeys(form.doc_id for form in forms)),
            uses[word],
        )
        for word, forms in sorted(audit.definitions.items())
    ]
    forms = pd.DataFrame(rows, columns=["Сокращение", "Расшифровка", "Источники", "Употребления"])
    ledger = pd.DataFrame(decisions(audit), columns=["kind", "outcome"])
    counts = ledger.groupby(["kind", "outcome"]).size().unstack(fill_value=0)
    ambiguous = sum(audit.unique_definition(word) is None for word in audit.definitions)
    return forms, counts, len(uses), ambiguous


def faq_mixing(audit: Audit, chunks: Sequence[Chunk]) -> pd.DataFrame:
    """Найти окна статьи FAQ, которые целиком содержат несколько заголовков-вопросов."""
    article = audit.articles["D05"]
    rows = []
    for chunk in chunks:
        if chunk.doc_id != article.doc_id:
            continue
        questions = [
            article.blocks[i]["text"]
            for i, _ in article.faqs
            if chunk.start_char <= article.blocks[i]["begin"]
            and article.blocks[i]["stop"] <= chunk.end_char
        ]
        if len(questions) >= 2:
            rows.append((chunk.chunk_id, len(questions), " / ".join(questions[:2]), article.url))
    return pd.DataFrame(
        rows, columns=["Чанк", "Целых заголовков-вопросов", "Два заголовка", "Источник"]
    )


def examples_from_corpus(audit: Audit) -> pd.DataFrame:
    """Собрать дословные примеры признаков для разбора фиксированного снимка."""
    rows = []

    def add(label: str, article: StructuredArticle, index: int, text: str) -> None:
        section = article.section_at(index)
        rows.append((label, article.doc_id, section.label, text, article.section_url(section)))

    settings = audit.articles["D02"]
    ref = next(
        r
        for r in settings.references
        if r.kind == "text_ref" and "review options" in r.label.lower() and r.target
    )
    add("Отсылка", settings, ref.block, ref.label)
    block = next(i for i, word in settings.uses if word == "CBM")
    add("Сокращение", settings, block, settings.blocks[block]["text"][:170])
    definition = next(d for d in audit.definitions["CBM"] if d.doc_id == "D15")
    source = audit.articles[definition.doc_id]
    block = next(
        i for i, b in enumerate(source.blocks) if b["begin"] <= definition.start < b["stop"]
    )
    add("Расшифровка", source, block, source.blocks[block]["text"])

    gift = audit.articles["D12"]
    first, (stop, _) = next(iter(gift.rows.items()))
    add("Строка таблицы", gift, first, gift.passage(first, stop))
    faq = audit.articles["D05"]
    for first, stop in faq.faqs[:2]:
        add("FAQ", faq, first, faq.passage(first, stop)[:170])
    quiz = audit.articles["D01"]
    add(
        "Плеер",
        quiz,
        min(quiz.noise),
        " / ".join(quiz.blocks[i]["text"] for i in sorted(quiz.noise)),
    )
    return pd.DataFrame(rows, columns=["Признак", "ID", "Раздел", "Исходный текст", "Источник"])


def overlap_example(chunks: Sequence[Chunk], audit: Audit) -> pd.DataFrame:
    """Найти общее содержимое первых перекрывающихся окон одной статьи."""
    columns = ["Чанки", "Статья", "Общие координаты", "Общий текст", "Источник"]
    for left, right in zip(chunks, chunks[1:]):
        start, end = max(left.start_char, right.start_char), min(left.end_char, right.end_char)
        if left.doc_id == right.doc_id and start < end:
            article = audit.articles[left.doc_id]
            row = (
                f"{left.chunk_id}, {right.chunk_id}",
                article.doc_id,
                f"[{start}, {end})",
                article.text[start:end],
                article.url,
            )
            return pd.DataFrame([row], columns=columns)
    return pd.DataFrame(columns=columns)


def structure_examples(base: SearchIndex, index: PreparedIndex) -> pd.DataFrame:
    """Показать одни и те же фразы в исходных окнах и в структурных чанках."""
    rows = []
    for doc_id, phrase in (
        ("D05", "How can guests answer a Moodle quiz?"),
        ("D02", "Later, while the quiz is still open"),
    ):
        for name, chunks in (("baseline", base.chunks), ("structure", index.chunks)):
            chunk = next(c for c in chunks if c.doc_id == doc_id and phrase in c.text)
            section = " › ".join(getattr(chunk, "section", ())) or "Исходное окно"
            position = chunk.text.index(phrase)
            rows.append(
                (
                    name,
                    chunk.chunk_id,
                    section,
                    chunk.text[max(0, position - 65) : position + 180],
                    chunk.source_url,
                )
            )
    return pd.DataFrame(
        rows, columns=["Индекс", "Чанк", "Раздел / окно", "Дословный фрагмент", "Источник"]
    )


def _player_example(
    audit: Audit,
    clean: PreparedIndex,
    left: int,
    right: int,
) -> tuple[PreparedChunk, str, str]:
    article = audit.articles["D01"]
    before = article.passage(min(article.noise) - 1, max(article.noise) + 2)[-250:]
    caption = "Quiz overview"
    chunk = next(c for c in clean.chunks if c.doc_id == article.doc_id and caption in c.text)
    position = chunk.text.index(caption)
    return chunk, before, chunk.text[max(0, position - left) : position + right]


def cleaning_example(audit: Audit, clean: PreparedIndex) -> pd.DataFrame:
    """Сопоставить текст около видеоплеера с тем же фрагментом после очистки."""
    chunk, before, after = _player_example(audit, clean, 90, 50)
    return pd.DataFrame(
        [
            {
                "Статья": chunk.doc_id,
                "Раздел": " › ".join(chunk.section),
                "Чанк": chunk.chunk_id,
                "До": before,
                "После": after,
                "Источник": chunk.source_url,
            }
        ]
    )


def before_after(audit: Audit, indexes: Mapping[str, PreparedIndex]) -> pd.DataFrame:
    """Сопоставить показательные исходные отрезки с результатами каждого правила."""
    rows = []

    def add(rule: str, chunk: PreparedChunk, before: str, after: str, url: str = "") -> None:
        rows.append(
            (
                rule,
                chunk.chunk_id,
                " › ".join(chunk.section) or "Введение",
                before,
                after,
                url or chunk.source_url,
            )
        )

    chunk, before, after = _player_example(audit, indexes["clean"], 75, 75)
    add("Очистка", chunk, before, after)
    chunks = indexes["context"].chunks
    for kind, doc_id, needle, label in (
        ("text_ref", "D02", "review options", "Текстовая отсылка"),
        ("section_link", None, None, "Ссылка по якорю"),
        ("article_link", None, None, "Ссылка на статью"),
        ("abbreviation", "D02", "CBM", "Сокращение"),
        ("column", "D12", "// text", "Строка таблицы"),
    ):
        chunk, item = next(
            (c, context)
            for c in chunks
            for context in c.added_context
            if context.rule == kind
            and (doc_id is None or c.doc_id == doc_id)
            and (needle is None or needle.lower() in c.text.lower())
            and (kind != "text_ref" or "Review options" in context.text)
        )
        position = chunk.text.lower().find((needle or "").lower())
        if kind in {"section_link", "article_link"}:
            for ref in audit.articles[chunk.doc_id].references:
                if ref.kind == kind and ref.target == item.doc_id and ref.link_text in chunk.text:
                    position = chunk.text.index(ref.link_text)
                    break
        start = max(0, position - 45)
        after = chunk.search_text if kind == "column" else item.text
        add(label, chunk, chunk.text[start : start + 155], f"{after} [{item.doc_id}]", item.url)

    caption = "Adding a question"
    chunk = next(c for c in chunks if c.doc_id == "D03" and caption in c.text)
    start = chunk.text.index(caption)
    add("Подпись иллюстрации", chunk, caption, chunk.text[start : start + 100])
    chunk = next(
        c for c in chunks if c.doc_id == "D05" and any("How can guests" in s for s in c.section)
    )
    add("FAQ и путь раздела", chunk, chunk.text[:155], chunk.search_text[:270])
    return pd.DataFrame(
        rows, columns=["Правило", "Чанк", "Раздел", "До", "После / добавлено", "Источник"]
    )
