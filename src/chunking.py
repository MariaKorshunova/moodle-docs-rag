"""Скользящее окно по токенам с координатами в каноническом тексте."""

from __future__ import annotations

import json
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING

from src.config import BaselineConfig
from src.document_loader import Document

if TYPE_CHECKING:
    from transformers import PreTrainedTokenizerBase


@dataclass(frozen=True)
class Chunk:
    """Окно токенов документа и соответствующий ему срез [start_char, end_char)."""

    chunk_id: str
    doc_id: str
    chunk_index: int
    text: str
    start_char: int
    end_char: int
    token_count: int
    document_title: str
    source_url: str

    @property
    def encoder_text(self) -> str:
        return self.text

    @property
    def evidence_ranges(self) -> tuple[tuple[str, int, int], ...]:
        return ((self.doc_id, self.start_char, self.end_char),)


def chunks_jsonl(chunks: Sequence[Chunk]) -> bytes:
    """Сериализовать чанки в том же порядке, что и строки матрицы."""
    return "".join(
        json.dumps(asdict(chunk), ensure_ascii=False) + "\n" for chunk in chunks
    ).encode("utf-8")


def token_lengths(
    tokenizer: PreTrainedTokenizerBase,
    texts: list[str],
    *,
    add_special_tokens: bool = False,
) -> list[int]:
    """Измерить фактическую длину каждого текста до возможного усечения."""
    if not texts:
        return []
    return tokenizer(
        texts,
        add_special_tokens=add_special_tokens,
        truncation=False,
        return_length=True,
        verbose=False,
    )["length"]


def _document_windows(
    doc: Document,
    tokenizer: PreTrainedTokenizerBase,
    config: BaselineConfig,
) -> Iterator[Chunk]:
    stride = config.chunk_size - config.chunk_overlap
    offsets = tokenizer(
        doc.text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
        verbose=False,
    )["offset_mapping"]
    if not offsets:
        if doc.text.strip():
            raise ValueError(f"{doc.doc_id}: у непустой статьи нет токенов.")
        return
    previous_end = 0
    for index, first in enumerate(range(0, len(offsets), stride), start=1):
        stop = min(first + config.chunk_size, len(offsets))
        start_char = 0 if first == 0 else offsets[first][0]
        # Промежуток до следующего токена принадлежит левому окну.
        end_char = len(doc.text) if stop == len(offsets) else offsets[stop][0]
        text = doc.text[start_char:end_char]
        chunk_id = f"{doc.doc_id}_C{index:03d}"
        if start_char > previous_end or not text.strip():
            raise ValueError(f"{chunk_id}: пропуск текста или пустое окно.")
        yield Chunk(
            chunk_id=chunk_id,
            doc_id=doc.doc_id,
            chunk_index=index,
            text=text,
            start_char=start_char,
            end_char=end_char,
            token_count=stop - first,
            document_title=doc.title,
            source_url=doc.source_url,
        )
        previous_end = end_char
        if stop == len(offsets):
            break


def chunk_documents(
    documents: Sequence[Document],
    tokenizer: PreTrainedTokenizerBase,
    config: BaselineConfig,
    max_seq_length: int,
) -> list[Chunk]:
    """Разбить каждую статью отдельно. token_count измеряется в токенах статьи."""
    if not tokenizer.is_fast:
        raise ValueError("Для символьных координат нужен быстрый токенизатор.")
    max_seq_length = min(max_seq_length, tokenizer.model_max_length)
    special_count = tokenizer.num_special_tokens_to_add(pair=False)
    if config.chunk_size + special_count > max_seq_length:
        raise ValueError("Окно со специальными токенами превышает предел модели.")
    if len({doc.doc_id for doc in documents}) != len(documents):
        raise ValueError("Повторяющийся doc_id.")

    chunks = [chunk for doc in documents for chunk in _document_windows(doc, tokenizer, config)]
    # Срез внутри слова может получить другую токенизацию при отдельном кодировании.
    lengths = token_lengths(tokenizer, [chunk.text for chunk in chunks], add_special_tokens=True)
    for chunk, length in zip(chunks, lengths, strict=True):
        if length > max_seq_length:
            raise ValueError(f"{chunk.chunk_id}: {length} токенов при лимите {max_seq_length}.")
    return chunks
