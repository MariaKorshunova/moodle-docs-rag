"""Проверенный контекст для поискового текста и координаты его источников."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.config import REFERENCE_EXCERPT_TOKENS
from src.corpus_audit import Audit, Reference, Section, StructuredArticle

if TYPE_CHECKING:
    from transformers import PreTrainedTokenizerBase


@dataclass(frozen=True)
class SourceSegment:
    """Дословный отрезок статьи, который может подтверждать эталонную цитату."""

    doc_id: str
    start_char: int
    end_char: int
    text: str


@dataclass(frozen=True)
class Context:
    """Дополнение для энкодера. Пустые координаты указывают на название из манифеста."""

    rule: str
    text: str
    doc_id: str
    url: str
    ranges: tuple[tuple[int, int], ...]


def section_heading(article: StructuredArticle, section: Section) -> Context:
    """Привязать каждый уровень пути к последнему подходящему заголовку статьи."""
    ranges = []
    for depth in range(1, len(section.path) + 1):
        prefix = section.path[:depth]
        heading = next(
            (
                s
                for s in reversed(article.sections)
                if s.start <= section.start and s.path == prefix
            ),
            None,
        )
        if heading:
            block = article.blocks[heading.start]
            ranges.append((block["begin"], block["stop"]))
    title = " › ".join((article.title, *section.path))
    return Context("heading", title, article.doc_id, article.url, tuple(ranges))


def _target_context(
    audit: Audit,
    reference: Reference,
    tokenizer: PreTrainedTokenizerBase,
) -> Context:
    article = audit.articles[reference.target]
    if reference.section < 0:
        return Context("article_link", article.title, article.doc_id, article.url, ())
    section = article.sections[reference.section]
    heading = article.blocks[section.start]
    ranges = [(heading["begin"], heading["stop"])]
    title = " › ".join((article.title, *section.path))
    if reference.kind == "text_ref" and section.start + 1 < section.stop:
        block = article.blocks[section.start + 1]
        excerpt = re.split(r"(?<=[.!?])\s+", block["text"], maxsplit=1)[0]
        offsets = tokenizer(
            excerpt, add_special_tokens=False, return_offsets_mapping=True, verbose=False
        )["offset_mapping"]
        if offsets:
            end = offsets[min(len(offsets), REFERENCE_EXCERPT_TOKENS) - 1][1]
            excerpt = excerpt[:end]
            title += " — " + excerpt
            ranges.append((block["begin"], block["begin"] + len(excerpt)))
    return Context(
        reference.kind, title, article.doc_id, article.url + "#" + section.anchor, tuple(ranges)
    )


class ArticleContext:
    """Ссылки, сокращения и заголовки колонок, сгруппированные по блокам статьи."""

    def __init__(
        self, article: StructuredArticle, audit: Audit, tokenizer: PreTrainedTokenizerBase
    ) -> None:
        self.article = article
        self.audit = audit
        self.tokenizer = tokenizer
        self.words: dict[int, set[str]] = defaultdict(set)
        self.references: dict[int, list[Reference]] = defaultdict(list)
        for block, word in article.uses:
            self.words[block].add(word)
        for reference in article.references:
            if reference.target:
                self.references[reference.block].append(reference)
        self.headers_by_offset = {
            article.blocks[cell]["begin"]: article.blocks[header]
            for _, pairs in article.rows.values()
            for cell, header in pairs
        }

    def _render_columns(self, segments: tuple[SourceSegment, ...]) -> tuple[str, list[Context]]:
        article = self.article
        rendered, labels = [], []
        for segment in segments:
            cursor = segment.start_char
            fragments = []
            for position, header in self.headers_by_offset.items():
                if segment.start_char <= position < segment.end_char:
                    fragments.extend([article.text[cursor:position], header["text"] + ": "])
                    cursor = position
                    labels.append(
                        Context(
                            "column",
                            header["text"],
                            article.doc_id,
                            article.url,
                            ((header["begin"], header["stop"]),),
                        )
                    )
            fragments.append(article.text[cursor : segment.end_char])
            rendered.append("".join(fragments))
        return "\n".join(rendered), labels

    def _candidates(
        self,
        section: Section,
        segments: tuple[SourceSegment, ...],
        body: str,
    ) -> Iterator[Context]:
        for i in range(section.start, section.stop):
            block = self.article.blocks[i]
            if not any(
                s.start_char < block["stop"] and s.end_char > block["begin"] for s in segments
            ):
                continue
            for word in sorted(self.words.get(i, ())):
                definition = self.audit.unique_definition(word)
                if definition and re.search(r"\b" + re.escape(word) + r"\b", body):
                    source = self.audit.articles[definition.doc_id]
                    yield Context(
                        "abbreviation",
                        f"{word} — {definition.text}",
                        source.doc_id,
                        source.url,
                        ((definition.start, definition.end),),
                    )
            for ref in self.references.get(i, ()):
                if ref.kind != "text_ref" or ref.label in body:
                    yield _target_context(self.audit, ref, self.tokenizer)

    def enrich(
        self,
        section: Section,
        heading: Context,
        segments: tuple[SourceSegment, ...],
        body: str,
        budget: int,
        length: Callable[[str], int],
        counts: Counter[str],
    ) -> tuple[str, tuple[Context, ...]]:
        """Добавить заголовок, колонки и разрешённые цели в порядке обхода блоков."""
        rendered, columns = self._render_columns(segments)
        search = heading.text + "\n" + rendered
        added = [heading, *columns]
        known = {item.text for item in added}
        for item in self._candidates(section, segments, body):
            if item.text in known:
                continue
            known.add(item.text)
            proposed = search + "\n" + item.text
            if length(proposed) <= budget:
                search = proposed
                added.append(item)
            else:
                counts["Дополнения вне бюджета"] += 1
        return search, tuple(added)
