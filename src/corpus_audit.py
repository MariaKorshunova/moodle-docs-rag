"""Аудит HTML по структуре разметки и координатам исходного валидатора."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import unquote, urlsplit

from moodle_docs_4_5_corpus.evaluation.validate_dataset import Article
from src.chunking import token_lengths
from src.config import CORPUS_DIR
from src.document_loader import load_verified_corpus

if TYPE_CHECKING:
    from transformers import PreTrainedTokenizerBase

VOID = set("area base br col embed hr img input link meta param source track wbr".split())
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
ACRONYM = re.compile(r"(?<![\w/])([A-Z][A-Z0-9]{1,9})(?![\w/])")
WORDS = re.compile(r"[A-Za-z]+")
REF_CUE = re.compile(r"\b(?:above|below|see also|refer to|see (?:the )?section)\b", re.I)

TableRows = dict[int, tuple[int, list[tuple[int, int]]]]


@dataclass
class Node:
    """Элемент HTML и индексы канонических блоков, в которые вошёл его текст."""

    tag: str
    attrs: dict
    parent: int
    blocks: list[int] = field(default_factory=list)
    link_text: str = ""


class MarkedArticle(Article):
    """Дополняет исходный парсер DOM-принадлежностью видимых блоков."""

    def __init__(self) -> None:
        super().__init__()
        self.nodes: list[Node] = []
        self.stack: list[int] = []
        self.touched: set[int] = set()
        self.media_parts: list[bool] = []
        self.noise: set[int] = set()
        self.members: list[set[int]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        super().handle_starttag(tag, attrs)
        if self.depth and not self.skip:
            parent = self.stack[-1] if self.stack else -1
            self.nodes.append(Node(tag, dict(attrs), parent))
            if tag not in VOID:
                self.stack.append(len(self.nodes) - 1)

    def handle_endtag(self, tag: str) -> None:
        was_skipped = bool(self.skip)
        super().handle_endtag(tag)
        if not was_skipped:
            for i in range(len(self.stack) - 1, -1, -1):
                if self.nodes[self.stack[i]].tag == tag:
                    del self.stack[i:]
                    break

    def handle_data(self, data: str) -> None:
        if self.depth and not self.skip:
            for i in self.stack:
                if self.nodes[i].tag == "a":
                    self.nodes[i].link_text += data
        if self.depth and not self.skip and data.strip():
            self.touched.update(self.stack)
            self.media_parts.append(
                any(
                    "embedvideo-consent" in self.nodes[i].attrs.get("class", "").split()
                    for i in self.stack
                )
            )
        super().handle_data(data)

    def flush(self) -> None:
        index = len(self.blocks)
        super().flush()
        if index < len(self.blocks):
            self.members.append(self.touched)
            for node in self.touched:
                self.nodes[node].blocks.append(index)
            if self.media_parts and all(self.media_parts):
                self.noise.add(index)
        self.touched = set()
        self.media_parts = []


@dataclass(frozen=True)
class Section:
    """Диапазон блоков раздела, путь заголовков и якорь в HTML."""

    start: int
    stop: int
    path: tuple[str, ...]
    anchor: str
    tokens: int

    @property
    def label(self) -> str:
        return " › ".join(self.path) or "Введение"


@dataclass(frozen=True)
class Reference:
    """Исходная ссылка или текстовая отсылка и результат её разрешения."""

    kind: str
    block: int
    label: str
    target: str = ""
    section: int = -1
    reason: str = ""
    link_text: str = ""


@dataclass
class StructuredArticle:
    """Статья со структурными связями в координатах канонического текста."""

    doc_id: str
    title: str
    url: str
    text: str
    blocks: list[dict]
    nodes: list[Node]
    members: list[set[int]]
    sections: list[Section]
    noise: set[int]
    # Индексы блоков в парах и строках таблиц имеют правую исключённую границу.
    terms: list[tuple[int, int]]
    lists: list[tuple[int, int]]
    faqs: list[tuple[int, int]]
    tables: list[tuple[str, int]]
    rows: TableRows
    tokens: int
    references: list[Reference] = field(default_factory=list)
    uses: list[tuple[int, str]] = field(default_factory=list)

    def section_url(self, section: Section) -> str:
        return f"{self.url}#{section.anchor}" if section.anchor else self.url

    def section_at(self, index: int) -> Section:
        return next(s for s in self.sections if s.start <= index < s.stop)

    def passage(self, first: int, stop: int) -> str:
        return self.text[self.blocks[first]["begin"] : self.blocks[stop - 1]["stop"]]


@dataclass(frozen=True)
class Definition:
    """Дословная расшифровка сокращения и её источник."""

    text: str
    doc_id: str
    start: int
    end: int


@dataclass
class Audit:
    """Структура снимка корпуса и найденные в статьях расшифровки."""

    articles: dict[str, StructuredArticle]
    definitions: dict[str, list[Definition]]
    checksum: str

    def unique_definition(self, word: str) -> Definition | None:
        forms = self.definitions.get(word, [])
        keys = {re.sub(r"[\s-]+", " ", x.text.casefold()) for x in forms}
        return forms[0] if len(keys) == 1 else None


def _sections(
    nodes: list[Node],
    text: str,
    blocks: list[dict],
    tokenizer: PreTrainedTokenizerBase,
) -> list[Section]:
    starts = sorted({0} | {n.blocks[0] for n in nodes if n.tag in HEADINGS and n.blocks})
    bounds = list(zip(starts, starts[1:] + [len(blocks)]))
    texts = [text[blocks[a]["begin"] : blocks[b - 1]["stop"]] for a, b in bounds]
    return [
        Section(a, b, tuple(blocks[a]["section"]), blocks[a]["anchor"], size)
        for (a, b), size in zip(bounds, token_lengths(tokenizer, texts), strict=True)
    ]


def _term_end(nodes: list[Node], index: int, siblings: list[int]) -> int:
    end = nodes[index].blocks[-1] + 1
    for sibling in siblings[siblings.index(index) + 1 :]:
        description = nodes[sibling]
        if description.tag != "dd":
            break
        if description.blocks:
            end = description.blocks[-1] + 1
    return end


def _table(
    nodes: list[Node],
    index: int,
    children: dict[int, list[int]],
) -> tuple[str, TableRows]:
    rows = [
        i for i, node in enumerate(nodes) if node.tag == "tr" and index in _ancestors(nodes, i)
    ]
    cells = [[nodes[i] for i in children[row] if nodes[i].tag in {"th", "td"}] for row in rows]
    if (
        len(cells) >= 2
        and cells[0]
        and all(cell.tag == "th" and cell.blocks for cell in cells[0])
        and any(cell.tag == "td" for row in cells[1:] for cell in row)
    ):
        mapped = {}
        headers = cells[0]
        for row in cells[1:]:
            if len(row) > len(headers):
                continue
            links = [
                (cell.blocks[0], header.blocks[0])
                for cell, header in zip(row, headers)
                if cell.blocks
            ]
            if links:
                end = max(cell.blocks[-1] for cell in row if cell.blocks) + 1
                mapped[links[0][0]] = (end, links)
        return "data", mapped
    if len(rows) == 1 and all(cell.tag != "th" for cell in cells[0]):
        if any(
            node.tag == "img" and index in _ancestors(nodes, i) for i, node in enumerate(nodes)
        ):
            return "layout", {}
    return "unknown", {}


def _structure(
    meta: dict,
    text: str,
    blocks: list[dict],
    raw: bytes,
    tokenizer: PreTrainedTokenizerBase,
) -> StructuredArticle:
    parser = MarkedArticle()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    parser.flush()
    if [b["text"] for b in parser.blocks] != [b["text"] for b in blocks]:
        raise ValueError(f"{meta['doc_id']}: структура потеряла канонические координаты.")
    nodes = parser.nodes
    sections = _sections(nodes, text, blocks, tokenizer)
    faq_doc = re.search(r"\bFAQ\b|frequently asked questions", meta["title"], re.I)
    faqs = [
        (s.start, s.stop)
        for s in sections
        if faq_doc and s.path and s.path[-1].rstrip().endswith("?") and s.stop > s.start + 1
    ]
    table_rows = {}
    tables, terms, lists = [], [], []
    children = defaultdict(list)
    for i, node in enumerate(nodes):
        children[node.parent].append(i)
    for i, node in enumerate(nodes):
        if node.tag == "dt" and node.blocks:
            end = _term_end(nodes, i, children[node.parent])
            if end > node.blocks[-1] + 1:
                terms.append((node.blocks[0], end))
        elif node.tag in {"ol", "ul"} and node.blocks:
            first = node.blocks[0]
            if first and blocks[first - 1]["text"].endswith(":"):
                lists.append((first - 1, node.blocks[-1] + 1))
        elif node.tag == "table":
            kind, rows = _table(nodes, i, children)
            tables.append((kind, i))
            table_rows.update(rows)
    return StructuredArticle(
        doc_id=meta["doc_id"],
        title=meta["title"],
        url=meta["source_url"],
        text=text,
        blocks=blocks,
        nodes=nodes,
        members=parser.members,
        sections=sections,
        noise=parser.noise,
        terms=terms,
        lists=lists,
        faqs=faqs,
        tables=tables,
        rows=table_rows,
        tokens=token_lengths(tokenizer, [text])[0],
    )


def _ancestors(nodes: list[Node], index: int) -> Iterator[int]:
    while index >= 0:
        index = nodes[index].parent
        if index >= 0:
            yield index


def acronym_definitions(text: str) -> list[tuple[str, int, int]]:
    """Согласовать буквы сокращения с инициалами фразы по обе стороны скобок."""
    found = []
    for match in re.finditer(r"\(([^()\n]{2,90})\)", text):
        inside = match.group(1)
        if ACRONYM.fullmatch(inside):
            word = inside
            part = re.search(r"[A-Za-z][A-Za-z '\-]*$", text[: match.start()].rstrip())
            if not part:
                continue
            tokens = list(WORDS.finditer(part.group()))[-12:]
            candidates = [
                (part.start() + t.start(), part.start() + tokens[-1].end())
                for t in reversed(tokens)
            ]
        else:
            word_match = re.search(r"\b([A-Z][A-Z0-9]{1,9})\s*$", text[: match.start()])
            if not word_match:
                continue
            word = word_match.group(1)
            candidates = [(match.start(1), match.end(1))]
        for start, end in candidates:
            words = WORDS.findall(text[start:end])
            initials = "".join(w[0].upper() for w in words)
            short = "".join(
                w[0].upper() for w in words if w.lower() not in {"of", "and", "the", "for"}
            )
            if len(words) >= 2 and word in {initials, short}:
                found.append((word, start, end))
                break
    return found


def resolve_text(sentence: str, article: StructuredArticle, block: int) -> tuple[int, str]:
    """Признать цель только при единственном подходящем заголовке статьи."""
    possible = []
    for i, sec in enumerate(article.sections):
        if not sec.path or sec.start <= block < sec.stop:
            continue
        if re.search(r"\babove\b", sentence, re.I) and sec.start >= block:
            continue
        if re.search(r"\bbelow\b", sentence, re.I) and sec.start <= block:
            continue
        title = re.escape(sec.path[-1])
        # Близость названия к маркеру исключает случайные заголовки «See also» и «Grade».
        pattern = (
            rf"(?<!\w){title}(?!\w)\s*[,;(]?\s*(?:see\s+)?(?:above|below)\b"
            rf"|\b(?:see|refer to)\s+(?:the\s+)?section\s+['\"]?{title}['\"]?[.!)]?$"
        )
        if sec.path[-1].casefold() != "see also" and re.search(pattern, sentence, re.I):
            possible.append(i)
    if len(possible) == 1:
        return possible[0], ""
    return -1, "несколько целей" if possible else "нет точного заголовка"


def _link_references(
    node: Node, doc_id: str, articles: dict[str, StructuredArticle],
    names: dict[str, str], urls: dict[str, str],
) -> Iterator[Reference]:
    href = node.attrs["href"]
    url = urlsplit(href)
    block = node.blocks[0]
    link_text = " ".join(node.link_text.split())
    if url.netloc:
        target = urls.get(href.split("#")[0].rstrip("/"))
    elif not url.path:
        target = doc_id
    else:
        target = names.get(Path(unquote(url.path)).name)
    if not target:
        yield Reference("outside_anchor" if url.fragment else "outside_link",
                        block, href, reason="вне снимка", link_text=link_text)
        return
    if target != doc_id:
        yield Reference("article_link", block, href, target, link_text=link_text)
    if url.fragment:
        anchor = unquote(url.fragment)
        hits = [i for i, section in enumerate(articles[target].sections) if section.anchor == anchor]
        if len(hits) == 1:
            yield Reference("section_link", block, href, target, hits[0], link_text=link_text)
        else:
            yield Reference("section_link", block, href, reason="якорь не найден однозначно",
                            link_text=link_text)


def _references(
    article: StructuredArticle, articles: dict[str, StructuredArticle],
    names: dict[str, str], urls: dict[str, str],
) -> None:
    for node in article.nodes:
        if node.tag == "a" and node.blocks and node.attrs.get("href"):
            article.references.extend(_link_references(node, article.doc_id, articles, names, urls))
    for i, b in enumerate(article.blocks):
        for sentence in re.findall(r"[^.!?\n]+[.!?]?", b["text"]):
            if REF_CUE.search(sentence):
                section, reason = resolve_text(sentence, article, i)
                article.references.append(
                    Reference(
                        "text_ref",
                        i,
                        sentence.strip(),
                        article.doc_id if section >= 0 else "",
                        section,
                        reason,
                    )
                )


def audit_corpus(tokenizer: PreTrainedTokenizerBase, corpus_dir: Path = CORPUS_DIR) -> Audit:
    """Восстановить структуру и связи статей из проверенного снимка корпуса."""
    verified, checksum = load_verified_corpus(corpus_dir)
    articles, names, urls = {}, {}, {}
    definitions = defaultdict(list)
    for doc_id, (meta, text, blocks) in sorted(verified.items()):
        raw = (corpus_dir / meta["relative_path"]).read_bytes()
        article = _structure(meta, text, blocks, raw, tokenizer)
        articles[doc_id] = article
        names[meta["mirror_filename"]] = names[Path(meta["relative_path"]).name] = doc_id
        urls[meta["source_url"].rstrip("/")] = doc_id
        for i, b in enumerate(blocks):
            if i in article.noise or any(
                article.nodes[j].tag == "pre" for j in article.members[i]
            ):
                continue
            article.uses.extend((i, m.group(1)) for m in ACRONYM.finditer(b["text"]))
            for word, start, end in acronym_definitions(b["text"]):
                definitions[word].append(
                    Definition(
                        b["text"][start:end],
                        doc_id,
                        b["begin"] + start,
                        b["begin"] + end,
                    )
                )
    for article in articles.values():
        _references(article, articles, names, urls)
    return Audit(articles, dict(definitions), checksum)


def decisions(audit: Audit) -> list[dict]:
    """Зафиксировать каждый кандидат с координатами, источником и исходом разрешения."""
    rows = []
    for article in audit.articles.values():
        for reference in article.references:
            block = article.blocks[reference.block]
            rows.append(
                {
                    "doc_id": article.doc_id,
                    "start_char": block["begin"],
                    "end_char": block["stop"],
                    "kind": reference.kind,
                    "original": reference.label,
                    "link_text": reference.link_text,
                    "target": reference.target,
                    "target_section": reference.section,
                    "outcome": reference.reason or "разрешено",
                }
            )
        for index in sorted({index for index, _ in article.uses}):
            block = article.blocks[index]
            for match in ACRONYM.finditer(block["text"]):
                word = match.group(1)
                definition = audit.unique_definition(word)
                if definition:
                    reason = "разрешено"
                elif word in audit.definitions:
                    reason = "несколько форм"
                else:
                    reason = "нет определения"
                rows.append(
                    {
                        "doc_id": article.doc_id,
                        "start_char": block["begin"] + match.start(),
                        "end_char": block["begin"] + match.end(),
                        "kind": "abbreviation",
                        "original": word,
                        "target": asdict(definition) if definition else None,
                        "outcome": reason,
                    }
                )
    return rows
