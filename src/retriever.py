"""Полный перебор чанков по косинусному сходству."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from numbers import Integral
from pathlib import Path
from typing import TYPE_CHECKING, Generic, TypedDict, TypeVar

import numpy as np

from src.chunking import Chunk
from src.config import DEFAULT_BATCH_SIZE
from src.embeddings import encode_texts, validate_embeddings

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

ChunkT = TypeVar("ChunkT", bound=Chunk)


class SearchResult(TypedDict):
    """Результат поиска с координатами для чтения первоисточника."""

    rank: int
    chunk_id: str
    doc_id: str
    document_title: str
    score: float
    text: str
    start_char: int
    end_char: int
    source_url: str


class VectorRetriever(Generic[ChunkT]):
    """Искать по строкам нормализованной матрицы в порядке переданных чанков."""

    def __init__(
        self,
        chunks: Sequence[ChunkT],
        embeddings: np.ndarray,
        model: SentenceTransformer,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:
        self.chunks = tuple(chunks)
        self.embeddings = np.asarray(embeddings, dtype=np.float32)
        self.model = model
        self.batch_size = batch_size
        self.chunk_ids = np.array([chunk.chunk_id for chunk in self.chunks])
        validate_embeddings(
            self.embeddings,
            len(chunks),
            model.get_sentence_embedding_dimension(),
        )
        if len(set(self.chunk_ids)) != len(chunks):
            raise ValueError("Идентификаторы чанков должны быть уникальными.")
        if batch_size < 1:
            raise ValueError("batch_size должен быть положительным.")

    def search(self, query: str, top_k: int | None = 5) -> list[SearchResult]:
        """Вернуть лучшие чанки для одной строки запроса."""
        return self.search_batch([query], top_k)[0]

    def search_batch(
        self,
        queries: Sequence[str],
        top_k: int | None = None,
    ) -> list[list[SearchResult]]:
        """Вернуть ранжирования в порядке запросов. None означает все чанки."""
        if top_k is not None and (
            not isinstance(top_k, Integral) or isinstance(top_k, bool) or top_k < 1
        ):
            raise ValueError("top_k должен быть положительным целым числом или None.")
        if isinstance(queries, str) or any(
            not isinstance(q, str) or not q.strip() for q in queries
        ):
            raise ValueError("Ожидался список непустых текстов запросов.")
        if len(queries) == 0:
            return []
        queries_matrix = encode_texts(self.model, queries, self.batch_size)
        validate_embeddings(queries_matrix, len(queries), self.embeddings.shape[1])
        rankings = []
        for scores in queries_matrix @ self.embeddings.T:
            order = np.lexsort((self.chunk_ids, -scores))[:top_k]
            results: list[SearchResult] = []
            for rank, index in enumerate(order, start=1):
                chunk = self.chunks[index]
                results.append(
                    SearchResult(
                        rank=rank,
                        chunk_id=chunk.chunk_id,
                        doc_id=chunk.doc_id,
                        document_title=chunk.document_title,
                        score=float(scores[index]),
                        text=chunk.text,
                        start_char=chunk.start_char,
                        end_char=chunk.end_char,
                        source_url=chunk.source_url,
                    )
                )
            rankings.append(results)
        return rankings


@dataclass
class SearchIndex(Generic[ChunkT]):
    """Индекс на диске и поисковик с тем же порядком векторов и чанков."""

    retriever: VectorRetriever[ChunkT]
    directory: Path
    cache_hit: bool

    @property
    def chunks(self) -> tuple[ChunkT, ...]:
        return self.retriever.chunks
