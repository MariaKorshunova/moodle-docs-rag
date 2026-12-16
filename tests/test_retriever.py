"""Численные проверки поиска и совместимости файлов индекса."""

import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import numpy as np

from src.chunking import Chunk
from src.config import BaselineConfig
from src.diagnostics import original_search
from src.embeddings import load_or_build_embeddings
from src.evaluation import run_batch, verify_rankings
from src.research import build_baseline, evaluate_index
from src.retriever import SearchIndex, VectorRetriever


class RetrievalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.chunks = [
            Chunk(f"{doc_id}_C001", doc_id, 1, word, 0, len(word), 1, doc_id, "url")
            for doc_id, word in (("D03", "three"), ("D01", "one"), ("D02", "two"), ("D04", "four"))
        ]
        self.matrix = np.array([[0.6, 0.8], [0.6, 0.8], [1, 0], [-1, 0]], dtype=np.float32)
        vectors = {c.text: v for c, v in zip(self.chunks, self.matrix)}
        vectors.update({"first query": [1, 0], "second query": [0, 1]})
        self.model = Mock(max_seq_length=256)
        self.model.get_sentence_embedding_dimension.return_value = 2

        def encode(texts: list[str], **kwargs: object) -> np.ndarray:
            return np.array([vectors[text] for text in texts])

        self.model.encode.side_effect = encode
        self.retriever = VectorRetriever(self.chunks, self.matrix, self.model, batch_size=2)
        self.config = BaselineConfig()
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def test_cosine_scores_order_and_return_fields(self) -> None:
        found = self.retriever.search("first query", top_k=None)
        self.assertEqual([r["doc_id"] for r in found], ["D02", "D01", "D03", "D04"])
        self.assertEqual([r["rank"] for r in found], [1, 2, 3, 4])
        np.testing.assert_allclose([r["score"] for r in found], [1, 0.6, 0.6, -1])
        self.assertEqual(
            set(found[0]),
            {
                "rank",
                "doc_id",
                "chunk_id",
                "document_title",
                "score",
                "text",
                "start_char",
                "end_char",
                "source_url",
            },
        )
        self.assertEqual(found[0]["text"], "two")

    def test_top_k_and_batch_order(self) -> None:
        self.assertEqual(len(self.retriever.search("first query", 99)), 4)
        batch = self.retriever.search_batch(["second query", "first query"], top_k=1)
        self.assertEqual([group[0]["doc_id"] for group in batch], ["D01", "D02"])
        self.assertEqual(self.retriever.search_batch([]), [])
        for bad in (0, -1, 1.5, True):
            with self.subTest(top_k=bad), self.assertRaises(ValueError):
                self.retriever.search("first query", bad)
        with self.assertRaises(ValueError):
            self.retriever.search("   ")

    def test_incompatible_matrix_and_duplicate_ids(self) -> None:
        for matrix in (
            self.matrix[:-1],
            np.ones((4, 3)),
            self.matrix * 2,
            np.full((4, 2), np.nan),
        ):
            with self.assertRaises(ValueError):
                VectorRetriever(self.chunks, matrix, self.model)
        with self.assertRaises(ValueError):
            VectorRetriever([self.chunks[0]] * 4, self.matrix, self.model)

    def test_cache_hit_force_rebuild_and_corruption(self) -> None:
        args = (self.chunks, "corpus-a", self.model, self.config, self.directory)
        first, hit = load_or_build_embeddings(*args)
        self.assertFalse(hit)
        self.model.encode.assert_called_once_with(
            [c.text for c in self.chunks],
            device="cpu",
            batch_size=32,
            show_progress_bar=False,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        self.model.encode.reset_mock()
        second, hit = load_or_build_embeddings(
            *args[:3],
            replace(self.config, batch_size=1),
            self.directory,
        )
        self.assertTrue(hit)
        self.model.encode.assert_not_called()
        np.testing.assert_array_equal(first, second)
        self.assertFalse(load_or_build_embeddings(*args, force_rebuild=True)[1])
        (self.directory / "embeddings.npy").write_bytes(b"partial")
        self.assertFalse(load_or_build_embeddings(*args)[1])
        (self.directory / "chunks.jsonl").write_text("{}\n")
        self.assertFalse(load_or_build_embeddings(*args)[1])
        self.assertEqual(self.model.encode.call_count, 3)

    def test_cache_depends_on_source_model_parameters_and_row_order(self) -> None:
        cases = [
            (self.chunks, "a", self.config),
            (self.chunks, "b", self.config),
            (self.chunks, "b", replace(self.config, model_revision="new")),
            (self.chunks, "b", replace(self.config, model_revision="new", chunk_overlap=10)),
        ]
        cases.append((list(reversed(self.chunks)), cases[-1][1], cases[-1][2]))
        for chunks, digest, config in cases:
            with self.subTest(digest=digest, config=config, first=chunks[0].chunk_id):
                _, hit = load_or_build_embeddings(
                    chunks,
                    digest,
                    self.model,
                    config,
                    self.directory,
                )
                self.assertFalse(hit)

    def test_old_retriever_cannot_replace_results_of_a_new_index(self) -> None:
        (self.directory / "queries_en.jsonl").write_text(
            '{"question_id":"Q1","query":"first query"}\n',
            encoding="utf-8",
        )
        load_or_build_embeddings(self.chunks, "a", self.model, self.config, self.directory)
        path, _ = run_batch(self.retriever, "all", self.directory, self.directory)
        reordered = list(reversed(self.chunks))
        matrix, _ = load_or_build_embeddings(
            reordered,
            "b",
            self.model,
            self.config,
            self.directory,
        )
        self.assertFalse(path.exists())
        current = VectorRetriever(reordered, matrix, self.model)
        run_batch(current, "all", self.directory, self.directory)
        saved = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "Индекс изменился"):
            run_batch(self.retriever, "all", self.directory, self.directory)
        self.assertEqual(path.read_bytes(), saved)

    def test_complete_rankings_and_isolation_of_queries_and_splits(self) -> None:
        rows = [("Q1", "first query", "dev"), ("Q2", "second query", "test")]
        queries = [{"question_id": key, "query": text} for key, text, _ in rows]
        labels = [
            {"question_id": key, "split": split, "answer_ru": "gold", "question_en": "other"}
            for key, _, split in rows
        ]
        for filename, records in (("queries_en.jsonl", queries), ("questions.jsonl", labels)):
            (self.directory / filename).write_text(
                "".join(json.dumps(row) + "\n" for row in records),
                encoding="utf-8",
            )
        full, count = run_batch(self.retriever, "all", self.directory, self.directory)
        self.assertEqual(count, 8)
        self.assertEqual(self.model.encode.call_args.args[0], ["first query", "second query"])
        original = full.read_bytes()
        for split, expected in (("dev", "first query"), ("test", "second query")):
            path, count = run_batch(self.retriever, split, self.directory, self.directory)
            self.assertEqual(path.name, f"retrieval_results_{split}.jsonl")
            self.assertEqual(count, 4)
            self.assertEqual(self.model.encode.call_args.args[0], [expected])
            self.assertEqual(full.read_bytes(), original)
        lines = original.splitlines(keepends=True)
        for invalid in (lines[:-1], [lines[0], *lines], [lines[1], lines[0], *lines[2:]]):
            full.write_bytes(b"".join(invalid))
            with self.assertRaises(ValueError):
                verify_rankings(full, ["Q1", "Q2"], self.retriever.chunk_ids)

    def test_cached_baseline_scores_the_current_query_text(self) -> None:
        annotations = {
            "Q1": {
                "split": "test",
                "type": "single",
                "evidence": [{"any_of": [{"doc_id": "D02", "start_char": 0, "end_char": 3}]}],
            }
        }
        for text, expected_rank, cached in [("first query", 1, False), ("second query", 3, True)]:
            with (
                self.subTest(query=text),
                patch("src.research.load_documents", return_value=([], "fixture")),
            ):
                (self.directory / "queries_en.jsonl").write_text(
                    json.dumps({"question_id": "Q1", "query": text}) + "\n", encoding="utf-8"
                )
                index = build_baseline(
                    None, self.model, self.config, self.directory, chunks=self.chunks
                )
                self.assertEqual(index.cache_hit, cached)
                run = evaluate_index(index, annotations, split="all", dataset_dir=self.directory)
                self.assertEqual(run.scores.at["Q1", "RR"], 1 / expected_rank)

    def test_manual_query_reuses_the_evaluated_index(self) -> None:
        (self.directory / "queries_en.jsonl").write_text(
            '{"question_id":"Q1","query":"first query"}\n',
            encoding="utf-8",
        )
        annotations = {
            "Q1": {
                "split": "dev",
                "type": "single",
                "evidence": [
                    {"any_of": [{"doc_id": "D02", "start_char": 0, "end_char": 3}]},
                ],
            }
        }
        index = SearchIndex(self.retriever, self.directory, cache_hit=False)
        run = evaluate_index(index, annotations, split="all", dataset_dir=self.directory)
        table = original_search(run, self.model, "second query")
        self.assertEqual(list(table["Чанк"]), ["D01_C001", "D03_C001", "D02_C001", "D04_C001"])
