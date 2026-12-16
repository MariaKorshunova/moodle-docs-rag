"""Контроль разметки HTML, происхождения добавлений и сопоставления цитат."""

import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from transformers import BertTokenizerFast

from scripts.validate_dataset_1 import parse_article
from src.config import BaselineConfig
from src.corpus_audit import (
    Audit,
    Definition,
    _references,
    _structure,
    acronym_definitions,
    resolve_text,
)
from src.metrics import covered_chars, first_complete_rank
from src.transform import (
    Context,
    PreparedChunk,
    PreparedIndex,
    SourceSegment,
    prepare_chunks,
    verify_sources,
)


class TransformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        p = Path(tmp.name) / "vocab.txt"
        p.write_text("[PAD]\n[UNK]\n[CLS]\n[SEP]\n[MASK]\none\ntwo\nword\n", encoding="utf-8")
        cls.tokenizer = BertTokenizerFast(vocab_file=str(p))
        raw = b"""<div class="mw-parser-output"><h2 id="Intro">Intro</h2>
        <p>Use Review options (see below).</p><p><a href="#Review">Go</a></p>
        <p>Keep this caption.</p><div class="embedvideo-consent">Load video</div>
        <p>Keep this source code: &lt;x&gt;.</p>
        <h2 id="Review">Review options</h2><p>one two</p>
        <table><tr><th>Symbol</th><th>Meaning</th></tr>
        <tr><td>::</td><td>Title</td></tr></table>
        <table><tr><td><img src="a">Screenshot caption</td></tr></table></div>"""
        text, blocks = parse_article(raw)
        cls.d = _structure(
            {"doc_id": "D", "title": "Article", "source_url": "https://example.org/D"},
            text,
            blocks,
            raw,
            cls.tokenizer,
        )
        _references(cls.d, {"D": cls.d}, {}, {})
        cls.audit = Audit({"D": cls.d}, {}, "abc")

    def test_only_unique_references(self):
        refs = self.d.references
        self.assertTrue(any(r.kind == "text_ref" and r.target == "D" for r in refs))
        self.assertTrue(any(r.kind == "section_link" and r.target == "D" for r in refs))
        self.assertEqual(resolve_text("See something below.", self.d, 1)[0], -1)
        ambiguous = replace(self.d, sections=self.d.sections + [self.d.sections[-1]])
        self.assertEqual(
            resolve_text("Use Review options (see below).", ambiguous, 1)[1], "несколько целей"
        )

    def test_acronym_evidence_and_conflicts(self):
        s = "Feedback with Certainty-based marking (CBM)."
        [(word, a, b)] = acronym_definitions(s)
        self.assertEqual((word, s[a:b]), ("CBM", "Certainty-based marking"))
        self.assertEqual(acronym_definitions("CBM (some other words)"), [])
        defs = [
            Definition("Certainty-based marking", "D", 0, 22),
            Definition("Computer based management", "X", 0, 25),
        ]
        self.assertIsNone(Audit({}, {"CBM": defs}, "").unique_definition("CBM"))

    def test_tables_cleanup_original_slices_and_input_limit(self):
        chunks, report = prepare_chunks(
            self.audit,
            self.tokenizer,
            BaselineConfig(chunk_size=25, chunk_overlap=3),
            "context",
            48,
        )
        self.assertCountEqual([k for k, _ in self.d.tables], ["data", "layout"])
        texts = " ".join(c.encoder_text for c in chunks)
        self.assertIn("Symbol: ::", texts)
        self.assertIn("Meaning: Title", texts)
        self.assertIn("Screenshot caption", texts)
        self.assertIn("<x>", texts)
        self.assertNotIn("Load video", texts)
        self.assertEqual(report["Удалено блоков плеера"], 1)
        for c in chunks:
            self.assertLessEqual(len(self.tokenizer(c.encoder_text)["input_ids"]), 48)
            for s in c.source_segments:
                self.assertEqual(self.d.text[s.start_char : s.end_char], s.text)
        noise = next(iter(self.d.noise))
        b = self.d.blocks[noise]
        self.assertEqual(
            covered_chars(
                {"doc_id": "D", "start_char": b["begin"], "end_char": b["stop"]}, chunks
            ),
            0,
        )

    def test_no_credit_for_holes_or_borrowed_context(self):
        parts = (SourceSegment("D", 0, 3, "abc"), SourceSegment("D", 5, 8, "fgh"))
        added = (Context("text_ref", "de", "X", "https://example.org/X", ((3, 5),)),)
        c = PreparedChunk(
            "D_S001",
            "D",
            1,
            "abc\nfgh",
            0,
            8,
            3,
            "Title",
            "url",
            "abc de fgh",
            parts,
            added,
            (),
            5,
        )
        span = {"doc_id": "D", "start_char": 0, "end_char": 8}
        self.assertEqual(covered_chars(span, [c]), 6)
        self.assertIsNone(first_complete_rank({"any_of": [span]}, [c]))
        self.assertEqual(covered_chars({**span, "doc_id": "X"}, [c]), 0)
        complete = replace(c, source_segments=parts + (SourceSegment("D", 3, 5, "de"),))
        self.assertEqual(first_complete_rank({"any_of": [span]}, [complete]), 1)

    def test_structural_index_covers_canonical_separators(self):
        chunks, _ = prepare_chunks(
            self.audit,
            self.tokenizer,
            BaselineConfig(chunk_size=8, chunk_overlap=2),
            "structure",
            48,
        )
        span = {"doc_id": "D", "start_char": 0, "end_char": len(self.d.text)}
        self.assertEqual(covered_chars(span, chunks), len(self.d.text))

    def test_source_verification_rejects_a_clipped_slice(self) -> None:
        chunks, counts = prepare_chunks(
            self.audit, self.tokenizer, BaselineConfig(), "structure", 48
        )
        index = PreparedIndex(Mock(chunks=chunks), Path("structure"), False, counts)
        self.assertEqual(verify_sources(index, self.audit, self.tokenizer, 48), len(chunks))
        last = chunks[-1]
        segment = last.source_segments[-1]
        clipped = replace(segment, end_char=len(self.d.text) + 1)
        chunks[-1] = replace(last, source_segments=(*last.source_segments[:-1], clipped))
        with self.assertRaisesRegex(ValueError, "Неверные координаты"):
            verify_sources(index, self.audit, self.tokenizer, 48)
