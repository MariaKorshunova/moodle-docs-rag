"""Загрузка статей в той же системе координат, что и разметка."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

from moodle_docs_4_5_corpus.evaluation.validate_dataset import read_corpus
from src.config import CORPUS_DIR

Corpus = dict[str, tuple[dict, str, list[dict]]]


@dataclass(frozen=True)
class Document:
    """Канонический текст статьи и её атрибуция из манифеста."""

    doc_id: str
    title: str
    source_url: str
    text: str


def load_verified_corpus(corpus_dir: Path) -> tuple[Corpus, str]:
    """Прочитать статьи парсером разметки и вычислить общую сумму снимка."""
    articles = read_corpus(corpus_dir)
    digest = hashlib.sha256()
    for doc_id, (metadata, _, _) in sorted(articles.items()):
        digest.update(f"{doc_id}\t{metadata['sha256']}\n".encode("utf-8"))
    return articles, digest.hexdigest()


def load_documents(corpus_dir: Path = CORPUS_DIR) -> tuple[list[Document], str]:
    """Вернуть канонический текст каждой статьи и сумму снимка."""
    articles, checksum = load_verified_corpus(corpus_dir)
    documents = [
        Document(doc_id, metadata["title"], metadata["source_url"], text)
        for doc_id, (metadata, text, _) in sorted(articles.items())
    ]
    return documents, checksum
