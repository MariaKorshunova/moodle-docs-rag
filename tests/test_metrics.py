"""Проверки правил совпадения цитат и усреднения по вопросам."""

import unittest

from src.chunking import Chunk
from src.metrics import (
    covered_chars,
    describe_passages,
    evaluate_rankings,
    has_adjacent_chunks,
    summarize_metrics,
)


def chunk(doc: str, index: int, begin: int, end: int) -> Chunk:
    return Chunk(f"{doc}_C{index:03d}", doc, index, "x" * (end - begin), begin, end, 1, doc, "")


def span(doc: str, begin: int, end: int) -> dict:
    return {"doc_id": doc, "start_char": begin, "end_char": end}


class MetricsTests(unittest.TestCase):
    def test_overlap_gap_and_document_coordinates(self) -> None:
        target = span("A", 3, 10)
        parts = [chunk("A", 1, 0, 5), chunk("A", 2, 4, 7), chunk("A", 3, 8, 12)]
        parts += [chunk("B", 1, 0, 12), chunk("A", 4, 10, 20)]
        self.assertEqual(covered_chars(target, parts), 6)
        parts.append(chunk("A", 5, 7, 8))
        self.assertEqual(covered_chars(target, parts), 7)
        self.assertTrue(has_adjacent_chunks([parts[0], parts[3], parts[1]]))
        self.assertFalse(has_adjacent_chunks([parts[0], parts[2], parts[3]]))

    def test_union_recall_mrr_beyond_five_and_partial_multi(self) -> None:
        ranking = [
            chunk("A", 1, 0, 3),
            chunk("A", 2, 3, 6),
            chunk("B", 1, 0, 1),
            chunk("C", 1, 1, 2),
            chunk("B", 2, 2, 4),
            chunk("B", 3, 0, 4),
        ]
        questions = {
            "Q": {
                "type": "multi",
                "split": "dev",
                "evidence": [
                    {"group_id": "Q-1", "any_of": [span("A", 1, 5)]},
                    {"group_id": "Q-2", "any_of": [span("B", 0, 4)]},
                ],
            }
        }
        scores = evaluate_rankings({"Q": ranking}, questions).loc["Q"]
        self.assertEqual(scores["Recall@3"], 0.5)
        self.assertEqual(scores["Recall@5"], 0.5)
        self.assertFalse(scores["Full@5"])
        self.assertAlmostEqual(scores["RR"], 1 / 6)
        detail = describe_passages({"Q": ranking}, questions)
        self.assertEqual(detail.loc[0, "Ранг покрытия в объединении"], "2")
        self.assertEqual(detail.loc[0, "Первый чанк с целой цитатой"], "—")

    def test_alternatives_stay_distinct_and_group_counts_once(self) -> None:
        groups = [{"any_of": [span("A", 0, 4), span("B", 0, 4)]}]
        q = {"Q": {"type": "single", "split": "test", "evidence": groups}}
        ranking = [chunk("A", 1, 0, 2), chunk("B", 1, 2, 4), chunk("X", 1, 0, 4)]
        miss = evaluate_rankings({"Q": ranking}, q).loc["Q"]
        self.assertEqual(miss["Recall@3"], 0)
        self.assertEqual(miss["RR"], 0)
        ranking += [chunk("B", 2, 0, 4), chunk("A", 2, 0, 4)]
        hit = evaluate_rankings({"Q": ranking}, q).loc["Q"]
        self.assertEqual(hit["Recall@5"], 1)
        self.assertEqual(hit["RR"], 0.25)

    def test_each_question_has_equal_weight(self) -> None:
        evidence = [{"any_of": [span("A", 0, 2)]}]
        qs = {
            "Q1": {"type": "single", "split": "dev", "evidence": evidence},
            "Q2": {
                "type": "multi",
                "split": "test",
                "evidence": evidence + [{"any_of": [span("B", 0, 2)]}],
            },
        }
        found = [chunk("A", 1, 0, 3)]
        scores = evaluate_rankings({"Q1": found, "Q2": found}, qs)
        table = summarize_metrics(scores)
        self.assertEqual(table.loc[("all", "все"), "Recall@5"], 0.75)
        self.assertEqual(table.loc[("all", "все"), "MRR"], 1.0)
        self.assertEqual(table.loc[("test", "multi"), "Все группы@5"], 0)
