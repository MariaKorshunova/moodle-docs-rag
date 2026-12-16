"""Проверки границ окон на настоящем быстром токенизаторе с локальным словарём."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from transformers import BertTokenizerFast

from scripts.validate_dataset_1 import read_jsonl
from src.chunking import chunk_documents
from src.config import EVALUATION_DIR, BaselineConfig
from src.document_loader import Document, load_documents


class ChunkingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        vocab = Path(directory.name) / "vocab.txt"
        vocab.write_text(
            "[PAD]\n[UNK]\n[CLS]\n[SEP]\n[MASK]\nalpha\nbeta\ngamma\ndelta\n"
            "epsilon\nzeta\nabc\n##de\nd\n##e\nx\ny\ncafe\n,\n",
            encoding="utf-8",
        )
        cls.tokenizer = BertTokenizerFast(vocab_file=str(vocab))

    def test_exact_offsets_overlap_and_separate_documents(self) -> None:
        text = " \tAlpha  beta\ngamma delta  epsilon\nzeta  "
        docs = [Document("D01", "First", "url-a", text), Document("D02", "Second", "url-b", "β")]
        chunks = chunk_documents(
            docs,
            self.tokenizer,
            BaselineConfig(chunk_size=4, chunk_overlap=2),
            8,
        )
        self.assertEqual([c.chunk_id for c in chunks], ["D01_C001", "D01_C002", "D02_C001"])
        self.assertEqual([c.token_count for c in chunks], [4, 4, 1])
        first, second, last = chunks
        self.assertEqual(first.start_char, 0)
        self.assertEqual(second.end_char, len(text))
        self.assertEqual(text[second.start_char : first.end_char], "gamma delta  ")
        self.assertEqual(last.text, "β")
        for chunk in chunks:
            doc = next(d for d in docs if d.doc_id == chunk.doc_id)
            self.assertTrue(chunk.text.strip())
            self.assertEqual(chunk.text, doc.text[chunk.start_char : chunk.end_char])

    def test_zero_overlap_covers_whitespace_and_unicode(self) -> None:
        text = "  CAFÉ\tcafe\u0301,  \nalpha beta  "
        chunks = chunk_documents(
            [Document("D01", "", "", text)],
            self.tokenizer,
            BaselineConfig(chunk_size=2, chunk_overlap=0),
            8,
        )
        self.assertEqual("".join(c.text for c in chunks), text)
        self.assertEqual([c.token_count for c in chunks], [2, 2, 1])
        self.assertTrue(all(a.end_char == b.start_char for a, b in zip(chunks, chunks[1:])))

    def test_exact_size_and_empty_input(self) -> None:
        config = BaselineConfig(chunk_size=2, chunk_overlap=1)
        for text, count in (("", 0), (" \n ", 0), ("alpha", 1), ("alpha beta", 1)):
            with self.subTest(text=text):
                result = chunk_documents([Document("D", "", "", text)], self.tokenizer, config, 4)
                self.assertEqual(len(result), count)

    def test_invalid_window_or_document_ids(self) -> None:
        for size, overlap in ((0, 0), (2, -1), (2, 2), (2, 3)):
            with self.subTest(size=size, overlap=overlap), self.assertRaises(ValueError):
                BaselineConfig(chunk_size=size, chunk_overlap=overlap)
        doc = Document("D01", "", "", "x")
        with self.assertRaises(ValueError):
            chunk_documents([doc], self.tokenizer, BaselineConfig(), 201)
        with self.assertRaises(ValueError):
            chunk_documents([doc, doc], self.tokenizer, BaselineConfig(), 256)

    def test_actual_model_input_checked_at_subword_boundary(self) -> None:
        doc = Document("D01", "", "", "abcde x y")
        config = BaselineConfig(chunk_size=2, chunk_overlap=1)
        chunks = chunk_documents([doc], self.tokenizer, config, 5)
        self.assertEqual(chunks[1].text, "de x ")
        self.assertEqual(chunks[1].token_count, 2)
        self.assertEqual(len(self.tokenizer(chunks[1].text)["input_ids"]), 5)
        with self.assertRaisesRegex(ValueError, "D01_C002"):
            chunk_documents([doc], self.tokenizer, config, 4)

    def test_canonical_loader_matches_all_annotated_passages(self) -> None:
        documents, digest = load_documents()
        articles = {d.doc_id: d.text for d in documents}
        self.assertEqual(len(articles), 26)
        self.assertEqual(len(digest), 64)
        count = 0
        for question in read_jsonl(EVALUATION_DIR / "questions.jsonl"):
            for group in question["evidence"]:
                for span in group["any_of"]:
                    text = articles[span["doc_id"]]
                    self.assertEqual(text[span["start_char"] : span["end_char"]], span["quote"])
                    count += 1
        self.assertEqual(count, 61)
