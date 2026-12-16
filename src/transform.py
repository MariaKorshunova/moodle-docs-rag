"""Подготовка структурных чанков, проверка источников и построение индекса."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from src.artifacts import write_json
from src.chunking import Chunk, token_lengths
from src.config import (
    COLUMN_RESERVE_TOKENS,
    REFERENCE_EXCERPT_TOKENS,
    RESEARCH_DIR,
    VARIANTS,
    BaselineConfig,
)
from src.context import ArticleContext, Context, SourceSegment, section_heading
from src.corpus_audit import Audit, Section, StructuredArticle, audit_corpus, decisions
from src.embeddings import load_or_build_embeddings, load_resources
from src.retriever import SearchIndex, VectorRetriever

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer
    from transformers import PreTrainedTokenizerBase

Range = tuple[int, int]
TokenLength = Callable[[str], int]


@dataclass(frozen=True)
class PreparedChunk(Chunk):
    """Исходные отрезки и отдельный поисковый текст с добавленным контекстом."""

    search_text: str
    source_segments: tuple[SourceSegment, ...]
    added_context: tuple[Context, ...]
    section: tuple[str, ...]
    input_tokens: int

    @property
    def encoder_text(self) -> str:
        return self.search_text

    @property
    def evidence_ranges(self) -> tuple[tuple[str, int, int], ...]:
        return tuple((s.doc_id, s.start_char, s.end_char) for s in self.source_segments)


@dataclass
class PreparedIndex(SearchIndex[PreparedChunk]):
    """Поисковый индекс со счётчиками применённых правил."""

    report: Counter[str]


def _coalesce(article: StructuredArticle, ranges: Sequence[Range]) -> list[Range]:
    """Включить разделитель LF только между двумя соседними блоками."""
    merged: list[Range] = []
    for left, right in ranges:
        if merged and left >= merged[-1][1] and article.text[merged[-1][1] : left] in ("", "\n"):
            merged[-1] = (merged[-1][0], right)
        else:
            merged.append((left, right))
    return merged


def _source(article: StructuredArticle, ranges: Sequence[Range]) -> str:
    return "\n".join(article.text[a:b] for a, b in _coalesce(article, ranges))


def _units(
    article: StructuredArticle,
    section: Section,
    clean: bool,
) -> Iterator[tuple[list[Range], bool]]:
    grouped = dict(article.terms)
    for first, end in article.lists:
        grouped[first] = max(end, grouped.get(first, 0))
    # В некоторых статьях после dt описание находится в соседнем абзаце за пределами dl.
    for i in range(section.start, section.stop - 1):
        tags = {article.nodes[j].tag for j in article.members[i]}
        following = {article.nodes[j].tag for j in article.members[i + 1]}
        if "dt" in tags and "p" in following and i not in grouped:
            grouped[i] = i + 2
    i = section.start
    while i < section.stop:
        row = article.rows.get(i)
        stop = min(section.stop, row[0] if row else grouped.get(i, i + 1))
        ranges = [
            (block["begin"], block["stop"])
            for j, block in enumerate(article.blocks[i:stop], i)
            if not (clean and j in article.noise)
        ]
        if ranges:
            yield ranges, bool(row)
        i = stop


def _token_windows(
    text: str,
    start: int,
    budget: int,
    overlap: int,
    tokenizer: PreTrainedTokenizerBase,
    length: TokenLength,
    counts: Counter[str],
) -> Iterator[list[Range]]:
    offsets = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
        verbose=False,
    )["offset_mapping"]
    first = 0
    while first < len(offsets):
        stop = min(first + budget, len(offsets))
        left = 0 if first == 0 else offsets[first][0]
        right = len(text) if stop == len(offsets) else offsets[stop][0]
        # При повторной токенизации начало окна может оказаться внутри слова.
        while length(text[left:right]) > budget and stop > first + 1:
            stop -= 1
            right = offsets[stop][0]
        yield [(start + left, start + right)]
        if stop == len(offsets):
            break
        first = max(first + 1, stop - min(overlap, budget - 1))
        counts["Принудительный разрыв окна с перекрытием"] += 1


def _pack(
    article: StructuredArticle,
    parts: Sequence[Range],
    budget: int,
    length: TokenLength,
) -> Iterator[list[Range]]:
    group = []
    for part in parts:
        if group and length(_source(article, group + [part])) > budget:
            yield group
            group = []
        group.append(part)
    if group:
        yield group


def _split_large(
    article: StructuredArticle,
    ranges: Sequence[Range],
    budget: int,
    overlap: int,
    tokenizer: PreTrainedTokenizerBase,
    length: TokenLength,
    counts: Counter[str],
) -> Iterator[list[Range]]:
    """Сохранить целые блоки или предложения, длинное предложение разбить по токенам."""
    slices = []
    for start, end in ranges:
        text = article.text[start:end]
        if length(text) <= budget:
            slices.append((start, end))
            continue
        boundaries = [0, *(m.end() for m in re.finditer(r"(?<=[.!?])\s+(?=\S)", text)), len(text)]
        for left, right in zip(boundaries, boundaries[1:]):
            sentence = text[left:right]
            if length(sentence) <= budget:
                slices.append((start + left, start + right))
                continue
            yield from _pack(article, slices, budget, length)
            slices.clear()
            yield from _token_windows(
                sentence, start + left, budget, overlap, tokenizer, length, counts
            )
    yield from _pack(article, slices, budget, length)


def _section_parts(
    article: StructuredArticle,
    section: Section,
    clean: bool,
    budget: int,
    overlap: int,
    tokenizer: PreTrainedTokenizerBase,
    length: TokenLength,
    counts: Counter[str],
) -> Iterator[list[Range]]:
    pending = []
    for unit, is_row in _units(article, section, clean):
        if pending and (is_row or length(_source(article, pending + unit)) > budget):
            yield pending
            pending = []
        if length(_source(article, unit)) > budget:
            counts["Длинные логические блоки"] += 1
            yield from _split_large(article, unit, budget, overlap, tokenizer, length, counts)
        elif is_row:
            yield unit
        else:
            pending.extend(unit)
    if pending:
        yield pending


def _source_segments(article: StructuredArticle, parts: list[Range]) -> tuple[SourceSegment, ...]:
    segments = []
    for start, end in _coalesce(article, parts):
        # LF принадлежит левому отрезку и при разрыве окна. Это сохраняет цитаты на стыке.
        if article.text[end : end + 1] == "\n":
            end += 1
        segments.append(SourceSegment(article.doc_id, start, end, article.text[start:end]))
    return tuple(segments)


def _article_chunks(
    article: StructuredArticle,
    audit: Audit,
    tokenizer: PreTrainedTokenizerBase,
    config: BaselineConfig,
    variant: str,
    limit: int,
    length: TokenLength,
    counts: Counter[str],
) -> Iterator[PreparedChunk]:
    clean = variant != "structure"
    context = ArticleContext(article, audit, tokenizer) if variant == "context" else None
    specials = tokenizer.num_special_tokens_to_add(pair=False)
    if clean:
        counts["Удалено блоков плеера"] += len(article.noise)
    index = 0
    for section in article.sections:
        heading = section_heading(article, section) if context else None
        prefix = heading.text + "\n" if heading else ""
        reserve = COLUMN_RESERVE_TOKENS if context else 1
        budget = min(config.chunk_size, limit - specials - length(prefix) - reserve)
        if budget < 1:
            raise ValueError(
                f"Заголовок раздела превышает лимит: {article.doc_id}, {section.path}"
            )
        for parts in _section_parts(
            article, section, clean, budget, config.chunk_overlap, tokenizer, length, counts
        ):
            segments = _source_segments(article, parts)
            body = "\n".join(segment.text for segment in segments)
            search, added = body, ()
            if context and heading:
                search, added = context.enrich(
                    section, heading, segments, body, limit - specials, length, counts
                )
            total = len(
                tokenizer(search, add_special_tokens=True, truncation=False, verbose=False)[
                    "input_ids"
                ]
            )
            if total > limit:
                raise ValueError(
                    f"{article.doc_id} {section.path}: {total} токенов при пределе {limit}"
                )
            index += 1
            counts.update(item.rule for item in added)
            yield PreparedChunk(
                chunk_id=f"{article.doc_id}_S{index:03d}",
                doc_id=article.doc_id,
                chunk_index=index,
                text=body,
                start_char=segments[0].start_char,
                end_char=segments[-1].end_char,
                token_count=length(body),
                document_title=article.title,
                source_url=article.url,
                search_text=search,
                source_segments=segments,
                added_context=added,
                section=section.path,
                input_tokens=total,
            )


def prepare_chunks(
    audit: Audit,
    tokenizer: PreTrainedTokenizerBase,
    config: BaselineConfig,
    variant: str,
    model_limit: int,
) -> tuple[list[PreparedChunk], Counter[str]]:
    """Построить поисковые тексты и карту доказательств по статьям корпуса."""
    if variant not in VARIANTS:
        raise ValueError(f"Неизвестный вариант {variant}")
    limit = min(model_limit, tokenizer.model_max_length)

    @lru_cache(maxsize=8192)
    def length(text: str) -> int:
        return len(tokenizer(text, add_special_tokens=False, verbose=False)["input_ids"])

    counts: Counter[str] = Counter()
    chunks = [
        chunk
        for article in audit.articles.values()
        for chunk in _article_chunks(
            article, audit, tokenizer, config, variant, limit, length, counts
        )
    ]
    counts["Чанки"] = len(chunks)
    return chunks, counts


def verify_sources(
    index: PreparedIndex,
    audit: Audit,
    tokenizer: PreTrainedTokenizerBase,
    limit: int,
) -> int:
    """Сверить входы энкодера, дословные отрезки и покрытие блоков каждого документа."""
    chunks = index.chunks
    lengths = token_lengths(tokenizer, [c.encoder_text for c in chunks], add_special_tokens=True)
    coverage = {key: bytearray(len(article.text)) for key, article in audit.articles.items()}
    for chunk, size in zip(chunks, lengths, strict=True):
        if size != chunk.input_tokens or size > limit:
            raise ValueError(f"Неверная длина {chunk.chunk_id}")
        if chunk.text != "\n".join(s.text for s in chunk.source_segments):
            raise ValueError(f"Неверное тело {chunk.chunk_id}")
        for segment in chunk.source_segments:
            start, end = segment.start_char, segment.end_char
            text = audit.articles[chunk.doc_id].text
            if (
                segment.doc_id != chunk.doc_id
                or not 0 <= start < end <= len(text)
                or segment.text != text[start:end]
            ):
                raise ValueError(f"Неверные координаты {chunk.chunk_id}")
            coverage[chunk.doc_id][start:end] = b"1" * (end - start)
        for item in chunk.added_context:
            text = audit.articles[item.doc_id].text
            if not all(0 <= start < end <= len(text) for start, end in item.ranges):
                raise ValueError(f"Неверный источник дополнения {chunk.chunk_id}")

    preserve_noise = index.directory.name == "structure"
    for key, bitmap in coverage.items():
        article = audit.articles[key]
        for i, block in enumerate(article.blocks):
            covered = bitmap[block["begin"] : block["stop"]]
            if not preserve_noise and i in article.noise:
                if any(covered):
                    raise ValueError("Служебный текст попал в карту доказательств")
            elif not all(covered):
                raise ValueError(f"Потеря содержательного текста {key}/{i}")
        if preserve_noise and not all(bitmap):
            raise ValueError(f"Потеря разделителя в {key}")
    return len(chunks)


def run_pipeline(
    audit: Audit,
    tokenizer: PreTrainedTokenizerBase,
    model: SentenceTransformer,
    config: BaselineConfig,
    variant: str = "context",
    output_root: Path = RESEARCH_DIR,
) -> PreparedIndex:
    """Построить вариант индекса и сохранить применённые правила."""
    chunks, counts = prepare_chunks(audit, tokenizer, config, variant, model.max_seq_length)
    directory = output_root / variant
    matrix, hit = load_or_build_embeddings(
        chunks,
        audit.checksum,
        model,
        config,
        directory,
        preparation={
            "variant": variant,
            "schema": 2,
            "reference_excerpt_tokens": REFERENCE_EXCERPT_TOKENS,
        },
    )
    if variant == "context":
        ledger = decisions(audit)
        write_json(directory / "decisions.json", ledger)
        counts["Кандидаты с неизвестной или неоднозначной целью"] = sum(
            row["outcome"] != "разрешено" for row in ledger
        )
    write_json(directory / "rules.json", dict(counts))
    return PreparedIndex(
        VectorRetriever(chunks, matrix, model, config.batch_size), directory, hit, counts
    )


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--variant", choices=VARIANTS, default="context")
    cli.add_argument("--output-root", type=Path, default=RESEARCH_DIR, help="Каталог результатов.")
    args = cli.parse_args()
    config = BaselineConfig()
    tokenizer, model = load_resources(config)
    audit = audit_corpus(tokenizer)
    result = run_pipeline(audit, tokenizer, model, config, args.variant, args.output_root)
    print(f"{args.variant}: {len(result.chunks)} чанков, матрица из кэша: {result.cache_hit}")
    print(json.dumps(result.report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
