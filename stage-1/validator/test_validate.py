"""Tests for the Stage 1 mini-set offline validator.

Run from the repository root:
    python -m unittest discover -s stage-1/validator -p "test_*.py" -v
or:
    python stage-1/validator/test_validate.py

All datasets used here are synthetic fixtures built in temporary directories
by fixture_builder.py; no real mini-set data is written or required.
"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

VALIDATOR_DIR = Path(__file__).resolve().parent
STAGE1_DIR = VALIDATOR_DIR.parent
TEMPLATES_DIR = STAGE1_DIR / "templates"
if str(VALIDATOR_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATOR_DIR))

import data_checks  # noqa: E402
import fixture_builder as fb  # noqa: E402
from common import RATING_KEYS, Report  # noqa: E402
from textrules import validate_typo_ops  # noqa: E402
from validate import main, validate_dataset  # noqa: E402


# ---- File / report helpers ---------------------------------------------------
def read_jsonl(path: Path) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    Path(path).write_bytes(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8")
    )


def read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path, obj: dict) -> None:
    Path(path).write_bytes(
        (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )


def find_row(rows: list[dict], key: str, value) -> dict:
    for row in rows:
        if row.get(key) == value:
            return row
    raise AssertionError(f"row with {key}={value!r} not found")


def fmt_errors(issues) -> str:
    return "; ".join(f"[{i.check}] {i.path}: {i.message}" for i in issues) or "(none)"


class ValidatorTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._n = 0
        self.root = self.new_dataset()

    def tearDown(self):
        self._tmp.cleanup()

    # -- fixture management
    def new_dataset(self) -> Path:
        self._n += 1
        root = Path(self._tmp.name) / f"ds{self._n}"
        fb.write_valid_dataset(root)
        return root

    def mutate_jsonl(self, root: Path, rel: str, fn) -> None:
        path = root / rel
        rows = read_jsonl(path)
        res = fn(rows)
        if res is not None:
            if not isinstance(res, list):
                raise TypeError("mutate_jsonl callback must return None or a list of rows")
            rows = res
        write_jsonl(path, rows)

    def mutate_json(self, root: Path, rel: str, fn) -> None:
        path = root / rel
        obj = read_json(path)
        res = fn(obj)
        write_json(path, obj if res is None else res)

    # -- assertions
    def assert_has_error(self, report, check, path_part=None, msg_part=None):
        matches = [
            e for e in report.errors
            if e.check == check
            and (path_part is None or path_part in e.path)
            and (msg_part is None or msg_part in e.message)
        ]
        self.assertTrue(
            matches,
            f"expected error check={check!r} path~{path_part!r} msg~{msg_part!r}; "
            f"got: {fmt_errors(report.errors)}",
        )
        self.assertFalse(report.ok)

    def assert_has_warning(self, report, check, path_part=None, msg_part=None):
        matches = [
            w for w in report.warnings
            if w.check == check
            and (path_part is None or path_part in w.path)
            and (msg_part is None or msg_part in w.message)
        ]
        self.assertTrue(
            matches,
            f"expected warning check={check!r} path~{path_part!r} msg~{msg_part!r}; "
            f"got: {fmt_errors(report.warnings)}",
        )

    def assert_no_check(self, report, check):
        bad = [e for e in report.errors if e.check == check]
        self.assertFalse(bad, f"unexpected {check} error(s): {fmt_errors(bad)}")


# =============================================================================
# Base fixture, templates, loading, CLI
# =============================================================================
class TestBaseFixture(ValidatorTestCase):
    def test_valid_fixture_passes_with_deferred_checks(self):
        report = validate_dataset(self.root)
        self.assertTrue(report.ok, fmt_errors(report.errors))
        self.assertEqual(report.errors, [])
        # Only the expected human-review warnings for Persian-script protected
        # surfaces in Finglish (5 needs x 1 surface).
        self.assertEqual([w.check for w in report.warnings], ["finglish.protected"] * 5)
        self.assertIn("pii_scan", report.skipped)
        self.assertIn("checksums", report.skipped)
        loaded = report.info["loaded_counts"]
        self.assertEqual(loaded["needs"], 5)
        self.assertEqual(loaded["queries"], 25)
        self.assertEqual(loaded["query_metadata"], 25)
        self.assertEqual(loaded["passages"], 30)
        self.assertEqual(loaded["gold_assignments"], 5)
        self.assertEqual(loaded["qrels"], 5)
        self.assertEqual(loaded["validation_rows"], 40)
        self.assertEqual(loaded["adjudication_rows"], 0)
        self.assertEqual(loaded["corpus_review_rows"], 30)
        self.assertEqual(report.info["overlap_max"]["flags"], 0)
        self.assertEqual(report.info["deferred_checks"], report.skipped)

    def test_template_skeleton_fails_cleanly(self):
        report = validate_dataset(TEMPLATES_DIR)
        self.assertFalse(report.ok)
        self.assert_has_error(report, "corpus.count", msg_part="expected 30 passages, found 0")
        self.assert_has_error(report, "queries.count")
        self.assert_has_error(report, "needs.count")
        self.assert_has_error(report, "metadata.count")
        self.assert_has_error(report, "qrels.count")
        self.assert_has_error(report, "corpus_review.count")
        # Deferred checks are still reported, not treated as failures.
        self.assertIn("pii_scan", report.skipped)
        self.assertIn("checksums", report.skipped)

    def test_template_provenance_blocks_match_approved_values(self):
        prov = read_json(TEMPLATES_DIR / "public/provenance.json")
        self.assertEqual(prov["schema_version"], "1.0.0")
        self.assertEqual(prov["mini_set_limits"], data_checks.EXPECTED_LIMITS)
        self.assertEqual(prov["conventions"], data_checks.EXPECTED_CONVENTIONS)
        self.assertEqual(prov["checksum_manifest"], {"status": "deferred_to_30_need_scale"})
        self.assertEqual(prov["counts"]["variants"], 5)
        self.assertIn("Finglish", " ".join(prov["known_limitations"]))
        self.assertIn("spelling", " ".join(prov["known_limitations"]))
        self.assertEqual(fb.FINGLISH_LIMITATION, prov["known_limitations"][0])

    def test_missing_dataset_directory(self):
        report = validate_dataset(Path(self._tmp.name) / "does_not_exist")
        self.assertFalse(report.ok)
        self.assert_has_error(report, "dataset")

    def test_missing_files_are_reported(self):
        empty = Path(self._tmp.name) / "empty"
        empty.mkdir()
        report = validate_dataset(empty)
        checks = {e.check for e in report.errors}
        for name in (
            "loader.corpus", "loader.queries", "loader.needs", "loader.metadata",
            "loader.qrels", "loader.validation", "loader.corpus_review",
            "loader.adjudication", "loader.splits", "loader.provenance",
        ):
            self.assertIn(name, checks)

    def test_loader_rejects_bom(self):
        p = self.root / "public/corpus.jsonl"
        p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes())
        report = validate_dataset(self.root)
        self.assert_has_error(report, "loader.corpus", msg_part="BOM")

    def test_loader_rejects_blank_line(self):
        p = self.root / "public/queries.jsonl"
        p.write_bytes(p.read_bytes() + b"\n")
        report = validate_dataset(self.root)
        self.assert_has_error(report, "loader.queries", msg_part="blank line")

    def test_cli_exit_codes_and_json_report(self):
        report_path = Path(self._tmp.name) / "reports" / "report.json"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main([str(self.root), "--json-report", str(report_path)])
        self.assertEqual(code, 0, buf.getvalue())
        text = buf.getvalue()
        self.assertIn("PASS", text)
        self.assertIn("skipped (deferred) checks:", text)
        self.assertIn("pii_scan", text)
        self.assertIn("checksums", text)
        data = read_json(report_path)
        self.assertTrue(data["ok"])
        self.assertEqual(data["error_count"], 0)
        self.assertEqual(data["warning_count"], 5)
        self.assertIn("pii_scan", data["skipped"])
        self.assertIn("checksums", data["skipped"])
        self.assertIn("overlap_max", data["info"])

        bad_root = Path(self._tmp.name) / "bad"
        shutil.copytree(self.root, bad_root)
        (bad_root / "public/corpus.jsonl").write_bytes(b"")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main([str(bad_root)])
        self.assertEqual(code, 1)
        self.assertIn("FAIL", buf.getvalue())
        self.assertIn("corpus.count", buf.getvalue())


# =============================================================================
# Schema / counts / structural rules
# =============================================================================
class TestSchemaAndCounts(ValidatorTestCase):
    def test_corpus_count(self):
        self.mutate_jsonl(self.root, "public/corpus.jsonl", lambda rows: rows[:-1])
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus.count", msg_part="expected 30 passages, found 29")

    def test_corpus_all_passages_must_be_synthetic(self):
        def fn(rows):
            rows[0]["is_synthetic"] = False
        self.mutate_jsonl(self.root, "public/corpus.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus.synthetic", msg_part="is_synthetic: true")

    def test_corpus_rejects_html_markup(self):
        def fn(rows):
            rows[0]["text"] += " <b>bold</b>"
        self.mutate_jsonl(self.root, "public/corpus.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus.html", path_part="public/corpus.jsonl:1")

    def test_corpus_duplicate_doc_id(self):
        def fn(rows):
            rows[1]["doc_id"] = rows[0]["doc_id"]
        self.mutate_jsonl(self.root, "public/corpus.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus.doc_id", msg_part="duplicate doc_id")

    def test_corpus_doc_id_pattern(self):
        def fn(rows):
            rows[0]["doc_id"] = "D-BAD"
        self.mutate_jsonl(self.root, "public/corpus.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus.doc_id", msg_part="opaque")

    def test_corpus_parent_doc_must_exist(self):
        def fn(rows):
            rows[1]["parent_doc_id"] = "d_missing"
        self.mutate_jsonl(self.root, "public/corpus.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus.parent", msg_part="d_missing")

    def test_corpus_extra_key_forbidden(self):
        def fn(rows):
            rows[0]["rule_text"] = "x"
        self.mutate_jsonl(self.root, "public/corpus.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus.schema", msg_part="unexpected key")

    def test_queries_only_query_id_and_text(self):
        def fn(rows):
            rows[0]["need_id"] = "n_need1"
        self.mutate_jsonl(self.root, "public/queries.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "queries.schema", msg_part="unexpected key(s): ['need_id']")

    def test_queries_count(self):
        self.mutate_jsonl(self.root, "public/queries.jsonl", lambda rows: rows[:-1])
        report = validate_dataset(self.root)
        self.assert_has_error(report, "queries.count", msg_part="expected 25 queries, found 24")

    def test_queries_duplicate_query_id(self):
        def fn(rows):
            rows[1]["query_id"] = rows[0]["query_id"]
        self.mutate_jsonl(self.root, "public/queries.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "queries.query_id", msg_part="duplicate query_id")

    def test_queries_query_id_pattern(self):
        def fn(rows):
            rows[0]["query_id"] = "Q-Form1"
        self.mutate_jsonl(self.root, "public/queries.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "queries.query_id", msg_part="opaque")

    def test_queries_repeated_whitespace(self):
        def fn(rows):
            rows[0]["text"] = rows[0]["text"].replace(" ", "  ", 1)
        self.mutate_jsonl(self.root, "public/queries.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "queries.whitespace", msg_part="repeated spaces")

    def test_needs_count_and_intent_type(self):
        def fn(rows):
            rows[0]["intent_type"] = "made_up"
        self.mutate_jsonl(self.root, "evaluation/needs.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "needs.schema", msg_part="intent_type must be one of")

    def test_needs_answerability_must_be_answerable(self):
        def fn(rows):
            rows[0]["answerability"] = "unanswerable"
        self.mutate_jsonl(self.root, "evaluation/needs.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "needs.answerability")

    def test_needs_exactly_one_gold_per_need(self):
        def fn(rows):
            rows[0]["gold_doc_ids"].append(fb.distractor_doc_id(1))
        self.mutate_jsonl(self.root, "evaluation/needs.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "needs.gold_doc_ids", msg_part="exactly one gold passage")

    def test_needs_gold_doc_unique_across_needs(self):
        def fn(rows):
            rows[1]["gold_doc_ids"] = [fb.gold_doc_id(1)]
        self.mutate_jsonl(self.root, "evaluation/needs.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "needs.gold_doc_ids", msg_part="more than one need")
        self.assert_has_error(report, "needs.gold_count")

    def test_needs_constraint_schema(self):
        def fn(rows):
            rows[0]["constraints"][0]["type"] = "bogus"
        self.mutate_jsonl(self.root, "evaluation/needs.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "needs.constraints", msg_part="type must be one of")

    def test_needs_protected_surface_must_occur_in_formal(self):
        def fn(rows):
            rows[0]["constraints"][0]["protected_surface"] = "ناموجود"
        self.mutate_jsonl(self.root, "evaluation/needs.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "needs.protected_surface", path_part="n_need1")

    def test_metadata_derived_from_graph(self):
        cases = [
            ("colloquial", "colloquial"),  # must be formal
            ("finglish", "formal"),        # must be colloquial
            ("typo", "colloquial"),        # must be formal
            ("english_mix", "colloquial"), # must be formal
            ("formal", "formal"),          # must be null
        ]
        for variant, bad in cases:
            with self.subTest(variant=variant, bad=bad):
                root = self.new_dataset()
                qid = fb.query_id(1, variant)

                def fn(rows, qid=qid, bad=bad):
                    find_row(rows, "query_id", qid)["derived_from"] = bad
                self.mutate_jsonl(root, "evaluation/query_metadata.jsonl", fn)
                report = validate_dataset(root)
                self.assert_has_error(
                    report, "metadata.derived_from",
                    path_part="evaluation/query_metadata.jsonl",
                    msg_part=f"for {variant!r} (query {qid})",
                )

    def test_metadata_missing_row_and_coverage(self):
        qid = fb.query_id(1, "colloquial")
        self.mutate_jsonl(
            self.root, "evaluation/query_metadata.jsonl",
            lambda rows: [r for r in rows if r["query_id"] != qid],
        )
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.count", msg_part="found 24")
        self.assert_has_error(report, "metadata.coverage", msg_part=qid)
        self.assert_has_error(report, "metadata.completeness", msg_part="colloquial")

    def test_metadata_variant_completeness_duplicate(self):
        qid = fb.query_id(1, "colloquial")

        def fn(rows):
            find_row(rows, "query_id", qid)["variant"] = "typo"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.completeness", msg_part="duplicate variant 'typo'")
        self.assert_has_error(report, "metadata.completeness", msg_part="missing variant(s) for need: ['colloquial']")

    def test_metadata_char_length_and_token_count(self):
        def fn(rows):
            rows[0]["char_length"] += 1
            rows[0]["whitespace_token_count"] += 1
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.counts", msg_part="char_length")
        self.assert_has_error(report, "metadata.counts", msg_part="whitespace_token_count")

    def test_metadata_generator_must_be_human_with_null_model_fields(self):
        def fn(rows):
            rows[0]["generator"]["method"] = "llm"
            rows[0]["generator"]["model_id"] = "some-model"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.generator", msg_part="generator.method must be 'human'")

    def test_metadata_edit_evidence_must_be_empty_for_other_variants(self):
        def fn(rows):
            rows[0]["edit_evidence"]["typo_ops"] = [{"token_index": 0}]
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.edit_evidence", msg_part="typo_ops must be empty")

    def test_metadata_extra_key(self):
        def fn(rows):
            rows[0]["note"] = "x"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.schema", msg_part="unexpected key")

    def test_metadata_split_must_match_need(self):
        def fn(rows):
            rows[0]["split"] = "train"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.split", msg_part="split must match the need's split")

    def test_metadata_unknown_need_id(self):
        def fn(rows):
            rows[1]["need_id"] = "n_missing"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.need_id", msg_part="unknown need_id")


# =============================================================================
# Source forms and text rules
# =============================================================================
class TestTextRules(ValidatorTestCase):
    # ---- formal / colloquial -------------------------------------------------
    def test_colloquial_protected_surface_must_be_preserved(self):
        qid = fb.query_id(1, "colloquial")

        def qfn(rows):
            row = find_row(rows, "query_id", qid)
            row["text"] = row["text"].replace("کالا", "جنس")
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "colloquial.protected", path_part=f"n_need1/colloquial/{qid}")

    def test_colloquial_markers_required(self):
        qid = fb.query_id(1, "colloquial")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["colloquial_markers"] = []
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "colloquial.markers", path_part=qid)

    def test_latin_forbidden_in_formal_outside_protected(self):
        qid = fb.query_id(1, "formal")

        def qfn(rows):
            find_row(rows, "query_id", qid)["text"] += " ok"
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "script.unexpected_latin", path_part="n_need1/formal")

    def test_arabic_yeh_and_kaf_forbidden(self):
        qid = fb.query_id(1, "formal")

        def qfn(rows):
            row = find_row(rows, "query_id", qid)
            row["text"] = row["text"].replace("\u06cc", "\u064a").replace("\u06a9", "\u0643")
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "script.arabic_letter_forms", path_part="n_need1/formal")

    def test_ascii_digits_forbidden_in_persian_script_variants(self):
        qid = fb.query_id(1, "formal")

        def qfn(rows):
            find_row(rows, "query_id", qid)["text"] += " 5"
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(
            report, "script.non_persian_digits",
            path_part="n_need1/formal", msg_part="U+0035",
        )

    def test_persian_digits_allowed_in_persian_script_variants(self):
        qid = fb.query_id(1, "formal")

        def qfn(rows):
            find_row(rows, "query_id", qid)["text"] += " ۵"
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_no_check(report, "script.non_persian_digits")

    # ---- typo ------------------------------------------------------------------
    def test_typo_inverse_other_token_changed(self):
        qid = fb.query_id(1, "typo")

        def qfn(rows):
            row = find_row(rows, "query_id", qid)
            row["text"] = row["text"].replace("چگونه", "چطور")
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "typo.inverse", path_part="n_need1/typo")

    def test_typo_op_semantics_wrong_offset(self):
        qid = fb.query_id(1, "typo")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["typo_ops"][0]["char_positions"] = [0]
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "typo.ops", msg_part="does not transform original into edited")

    def test_typo_requires_1_to_3_edits(self):
        qid = fb.query_id(1, "typo")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["typo_ops"] = []
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "typo.count", msg_part="found 0")

    def test_typo_cannot_edit_protected_token(self):
        qid = fb.query_id(1, "typo")

        def qfn(rows):
            row = find_row(rows, "query_id", qid)
            toks = row["text"].split()
            toks[2] = "گالا"
            row["text"] = " ".join(toks)
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)

        def mfn(rows):
            row = find_row(rows, "query_id", qid)
            row["edit_evidence"]["typo_ops"] = [{
                "token_index": 2, "original": "کالا", "edited": "گالا",
                "op": "substitute", "char_positions": [0],
            }]
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "typo.protected", path_part="typo_ops[0]", msg_part="protected span")
        self.assert_has_error(report, "typo.protected", path_part="n_need1/typo", msg_part="not preserved verbatim")

    def test_typo_target_must_be_plain_word_token(self):
        qid = fb.query_id(1, "typo")

        def qfn(rows):
            row = find_row(rows, "query_id", qid)
            toks = row["text"].split()
            toks[4] = "است"
            row["text"] = " ".join(toks)
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)

        def mfn(rows):
            row = find_row(rows, "query_id", qid)
            row["edit_evidence"]["typo_ops"] = [{
                "token_index": 4, "original": "است؟", "edited": "است",
                "op": "delete", "char_positions": [3],
            }]
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "typo.eligibility", msg_part="ordinary Persian-script word token")

    def test_typo_op_semantics_delete_insert_transpose(self):
        formal = "شرایط بازگشت کالا چگونه است؟"
        ops = [
            {
                "token_index": 0, "original": "شرایط", "edited": "شاریط",
                "op": "transpose", "char_positions": [1],
            },
            {
                "token_index": 1, "original": "بازگشت", "edited": "بازگش",
                "op": "delete", "char_positions": [5],
            },
            {
                "token_index": 3, "original": "چگونه", "edited": "بچگونه",
                "op": "insert", "char_positions": [0],
            },
        ]
        typo_text = "شاریط بازگش کالا بچگونه است؟"
        report = Report()
        validate_typo_ops(report, "t", formal, typo_text, ops, ["کالا"])
        self.assertEqual(report.errors, [], fmt_errors(report.errors))

    def test_typo_transpose_rejects_equal_adjacent_chars(self):
        formal = "کالا"
        ops = [{
            "token_index": 0, "original": "کالا", "edited": "کالا",
            "op": "transpose", "char_positions": [2],
        }]
        report = Report()
        validate_typo_ops(report, "t", formal, "کالا", ops, [])
        self.assertTrue(any(e.check == "typo.ops" for e in report.errors))

    # ---- english_mix -----------------------------------------------------------
    def test_english_mix_frame_altered_outside_spans(self):
        qid = fb.query_id(1, "english_mix")

        def qfn(rows):
            row = find_row(rows, "query_id", qid)
            row["text"] = row["text"].replace("است؟", "هست؟")
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "english_mix.frame", path_part="n_need1/english_mix")

    def test_english_mix_latin_outside_recorded_spans_forbidden(self):
        qid = fb.query_id(1, "english_mix")

        def qfn(rows):
            find_row(rows, "query_id", qid)["text"] += " ok"
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "script.unexpected_latin", path_part="n_need1/english_mix")

    def test_english_mix_span_offsets_must_match_text(self):
        qid = fb.query_id(1, "english_mix")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["english_spans"][0]["start_char"] += 1
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "english_mix.offsets", msg_part="must equal english")

    def test_english_mix_requires_1_to_3_spans(self):
        qid = fb.query_id(1, "english_mix")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["english_spans"] = []
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "english_mix.count", msg_part="found 0")

    def test_english_mix_requires_substantive_span(self):
        qid = fb.query_id(1, "english_mix")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["english_spans"][0]["substantive"] = False
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "english_mix.substantive", path_part="n_need1/english_mix")

    def test_english_mix_cannot_swap_out_protected_surface(self):
        qid = fb.query_id(1, "english_mix")
        new_text = "شرایط بازگشت goods چگونه است؟"
        start = new_text.index("goods")

        def qfn(rows):
            find_row(rows, "query_id", qid)["text"] = new_text
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)

        def mfn(rows):
            mrow = find_row(rows, "query_id", qid)
            mrow["char_length"] = len(new_text)
            mrow["whitespace_token_count"] = len(new_text.split())
            mrow["edit_evidence"]["english_spans"] = [{
                "start_char": start, "end_char": start + len("goods"),
                "english": "goods", "persian_counterpart": "کالا",
                "mode": "replace", "substantive": True,
            }]
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "english_mix.protected", path_part="n_need1/english_mix", msg_part="missing")

    def test_english_mix_overlapping_spans_rejected(self):
        qid = fb.query_id(1, "english_mix")

        def mfn(rows):
            spans = find_row(rows, "query_id", qid)["edit_evidence"]["english_spans"]
            spans.append(dict(spans[0]))
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "english_mix.overlap", path_part="n_need1/english_mix")

    def test_english_mix_counterpart_must_be_in_formal(self):
        qid = fb.query_id(1, "english_mix")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["english_spans"][0]["persian_counterpart"] = "چطور"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "english_mix.counterpart", msg_part="must occur verbatim in the formal query")

    # ---- finglish --------------------------------------------------------------
    def test_finglish_convention_id_required(self):
        qid = fb.query_id(1, "finglish")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["finglish_notes"][0]["convention"] = "other-convention"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "finglish.convention", msg_part="stage1-mini-finglish-v1")

    def test_finglish_notes_must_be_single_summary_object(self):
        qid = fb.query_id(1, "finglish")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["finglish_notes"] = []
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "finglish.notes", msg_part="exactly one summary object")

    def test_finglish_token_map_must_have_one_entry_per_token(self):
        qid = fb.query_id(1, "finglish")

        def mfn(rows):
            tm = find_row(rows, "query_id", qid)["edit_evidence"]["finglish_notes"][0]["token_map"]
            tm.pop()
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "finglish.token_map", msg_part="one entry per whitespace token")

    def test_finglish_token_alignment(self):
        qid = fb.query_id(1, "finglish")

        def mfn(rows):
            tm = find_row(rows, "query_id", qid)["edit_evidence"]["finglish_notes"][0]["token_map"]
            tm[1]["finglish_token"] = "wrong"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "finglish.token_map", msg_part="does not equal the finglish token")

    def test_finglish_token_map_colloquial_token_alignment(self):
        qid = fb.query_id(1, "finglish")

        def mfn(rows):
            tm = find_row(rows, "query_id", qid)["edit_evidence"]["finglish_notes"][0]["token_map"]
            tm[1]["colloquial_token"] = "چیز"
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "finglish.token_map", msg_part="does not equal the colloquial source token")

    def test_finglish_protected_entity_flag_required(self):
        qid = fb.query_id(1, "finglish")

        def mfn(rows):
            tm = find_row(rows, "query_id", qid)["edit_evidence"]["finglish_notes"][0]["token_map"]
            tm[0]["protected_entity"] = False
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "finglish.token_map", msg_part="protected_entity must be true")

    def test_finglish_persian_script_forbidden_outside_protected(self):
        qid = fb.query_id(1, "finglish")

        def qfn(rows):
            row = find_row(rows, "query_id", qid)
            row["text"] = " ".join("رو" if t == "ro" else t for t in row["text"].split())
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "script.finglish_persian_script", path_part="n_need1/finglish")

    def test_finglish_requires_latin_words(self):
        qid = fb.query_id(1, "finglish")

        def qfn(rows):
            find_row(rows, "query_id", qid)["text"] = "۱۲۳"
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "script.finglish_latin", path_part="n_need1/finglish")

    def test_finglish_token_for_token_required(self):
        qid = fb.query_id(1, "finglish")

        def qfn(rows):
            find_row(rows, "query_id", qid)["text"] += " extra"
        self.mutate_jsonl(self.root, "public/queries.jsonl", qfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "finglish.token_map", msg_part="token-for-token")

    def test_finglish_alphabet_and_vowel_convention(self):
        cases = [
            (1, "pas", "paas", "doubled vowel"),
            (4, "chande?", "cande?", "digraph 'ch'"),
            (5, "koja", "qoja", "letter 'q'"),
        ]
        for need_n, old, new, msg in cases:
            with self.subTest(token=old, replacement=new):
                root = self.new_dataset()
                qid = fb.query_id(need_n, "finglish")
                mpath = root / "evaluation/query_metadata.jsonl"
                mrows = read_jsonl(mpath)
                mrow = find_row(mrows, "query_id", qid)
                tm = mrow["edit_evidence"]["finglish_notes"][0]["token_map"]
                entry = next(e for e in tm if e["finglish_token"] == old)
                entry["finglish_token"] = new
                write_jsonl(mpath, mrows)
                qpath = root / "public/queries.jsonl"
                qrows = read_jsonl(qpath)
                qrow = find_row(qrows, "query_id", qid)
                qrow["text"] = " ".join(new if t == old else t for t in qrow["text"].split())
                write_jsonl(qpath, qrows)
                report = validate_dataset(root)
                self.assert_has_error(
                    report, "finglish.convention",
                    path_part=f":token[{entry['token_index']}]", msg_part=msg,
                )

    def test_finglish_uppercase_is_warning_only(self):
        qid = fb.query_id(1, "finglish")
        mpath = self.root / "evaluation/query_metadata.jsonl"
        mrows = read_jsonl(mpath)
        tm = find_row(mrows, "query_id", qid)["edit_evidence"]["finglish_notes"][0]["token_map"]
        entry = next(e for e in tm if e["finglish_token"] == "pas")
        entry["finglish_token"] = "Pas"
        write_jsonl(mpath, mrows)
        qpath = self.root / "public/queries.jsonl"
        qrows = read_jsonl(qpath)
        row = find_row(qrows, "query_id", qid)
        row["text"] = " ".join("Pas" if t == "pas" else t for t in row["text"].split())
        write_jsonl(qpath, qrows)
        report = validate_dataset(self.root)
        self.assertTrue(report.ok, fmt_errors(report.errors))
        self.assert_has_warning(report, "finglish.uppercase", path_part=":token[3]")

    def test_finglish_ambiguous_tokens_is_warning(self):
        qid = fb.query_id(1, "finglish")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["finglish_notes"][0]["ambiguous_tokens"] = [1]
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assertTrue(report.ok, fmt_errors(report.errors))
        self.assert_has_warning(report, "finglish.ambiguous", path_part="n_need1/finglish")

    def test_finglish_all_protected_latin_entities_preserved_must_be_true(self):
        qid = fb.query_id(1, "finglish")

        def mfn(rows):
            find_row(rows, "query_id", qid)["edit_evidence"]["finglish_notes"][0][
                "all_protected_latin_entities_preserved"
            ] = False
        self.mutate_jsonl(self.root, "evaluation/query_metadata.jsonl", mfn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "finglish.protected", msg_part="all_protected_latin_entities_preserved must be true")


# =============================================================================
# Qrels, splits, leakage / overlap audit
# =============================================================================
class TestIntegrity(ValidatorTestCase):
    def test_qrels_rejects_distractor(self):
        def fn(rows):
            find_row(rows, "need_id", "n_need1")["doc_id"] = fb.distractor_doc_id(1)
        self.mutate_jsonl(self.root, "evaluation/qrels.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "qrels.distractor", msg_part="is not a gold doc for need 'n_need1'")
        self.assert_has_error(report, "qrels.integrity", path_part="n_need1")

    def test_qrels_count_and_relevance(self):
        with self.subTest(case="relevance"):
            root = self.new_dataset()
            self.mutate_jsonl(root, "evaluation/qrels.jsonl", lambda rows: rows[0].update(relevance=2))
            report = validate_dataset(root)
            self.assert_has_error(report, "qrels.relevance", msg_part="relevance must be integer 1")
        with self.subTest(case="count"):
            root = self.new_dataset()
            self.mutate_jsonl(root, "evaluation/qrels.jsonl", lambda rows: rows[:-1])
            report = validate_dataset(root)
            self.assert_has_error(report, "qrels.count", msg_part="expected 5 qrel rows, found 4")

    def test_qrels_duplicate_pair(self):
        def fn(rows):
            rows.append(dict(rows[0]))
        self.mutate_jsonl(self.root, "evaluation/qrels.jsonl", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "qrels.duplicate", path_part="evaluation/qrels.jsonl:6")

    def test_splits_need_must_appear(self):
        def fn(splits):
            splits["splits"]["test"] = [n for n in splits["splits"]["test"] if n != "n_need1"]
        self.mutate_json(self.root, "evaluation/splits.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "splits.partition", msg_part="need 'n_need1' does not appear in any split list")

    def test_splits_need_cannot_be_in_two_splits(self):
        def fn(splits):
            splits["splits"]["train"].append("n_need1")
        self.mutate_json(self.root, "evaluation/splits.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "splits.partition", msg_part="more than one split")
        self.assert_has_error(report, "splits.single_split")

    def test_splits_single_split_and_mismatch(self):
        def fn(splits):
            splits["splits"]["test"] = [n for n in splits["splits"]["test"] if n != "n_need1"]
            splits["splits"]["train"].append("n_need1")
        self.mutate_json(self.root, "evaluation/splits.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "splits.single_split", msg_part="exactly one split list")
        self.assert_has_error(report, "splits.mismatch", msg_part="needs.split='test'")

    def test_splits_schema_fields(self):
        def fn(splits):
            splits["group_key"] = "doc_type"
            splits["seed"] = ""
        self.mutate_json(self.root, "evaluation/splits.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "splits.schema", msg_part="group_key must be 'need_id'")
        self.assert_has_error(report, "splits.schema", msg_part="seed must be a non-empty recorded seed")

    def test_overlap_audit_warns_when_gold_copies_query_wording(self):
        copied = fb.NEED_SPECS[0]["formal"]

        def fn(rows):
            rows[0]["text"] = copied
        self.mutate_jsonl(self.root, "public/corpus.jsonl", fn)
        report = validate_dataset(self.root)
        # Leakage is flagged for human review; it is not a hard structural error.
        self.assertTrue(report.ok, fmt_errors(report.errors))
        self.assert_has_warning(
            report, "overlap.gold_copy",
            path_part="n_need1/formal/d_gold1", msg_part="token_run=5",
        )
        self.assertGreaterEqual(report.info["overlap_max"]["flags"], 1)


# =============================================================================
# Human validation rows and adjudication
# =============================================================================
class TestValidationAndAdjudication(ValidatorTestCase):
    def _edit_val_row(self, root: Path, qid: str, protocol: str, fn) -> None:
        def edit(rows):
            row = next(
                r for r in rows
                if r.get("query_id") == qid and r.get("protocol") == protocol
            )
            fn(row)
        self.mutate_jsonl(root, "evaluation/validation.jsonl", edit)

    def _append_adjudication(self, root: Path, row: dict) -> None:
        def fn(rows):
            rows.append(row)
        self.mutate_jsonl(root, "working/adjudication.jsonl", fn)

    def _set_status(self, root: Path, qid: str, status: str) -> None:
        def fn(rows):
            find_row(rows, "query_id", qid)["validation_status"] = status
        self.mutate_jsonl(root, "evaluation/query_metadata.jsonl", fn)

    def test_missing_protocol_row(self):
        qid = fb.query_id(1, "colloquial")
        self.mutate_jsonl(
            self.root, "evaluation/validation.jsonl",
            lambda rows: [
                r for r in rows
                if not (r["query_id"] == qid and r["protocol"] == "equivalence_side_by_side")
            ],
        )
        report = validate_dataset(self.root)
        self.assert_has_error(report, "validation.missing", path_part=qid, msg_part="missing equivalence_side_by_side")

    def test_every_non_formal_query_needs_validation_rows(self):
        self.mutate_jsonl(self.root, "evaluation/validation.jsonl", lambda rows: [])
        report = validate_dataset(self.root)
        missing = [e for e in report.errors if e.check == "validation.missing"]
        self.assertEqual(len(missing), 40)  # 20 non-formal queries x 2 protocols
        unresolved = [e for e in report.errors if e.check == "validation.unresolved"]
        self.assertEqual(len(unresolved), 20)

    def test_validation_rows_for_formal_query_forbidden(self):
        row = fb.validation_row(
            fb.query_id(1, "formal"), "colloquial",
            "interpretability_variant_only", "RaterA",
        )
        self.mutate_jsonl(self.root, "evaluation/validation.jsonl", lambda rows: rows.append(row))
        report = validate_dataset(self.root)
        self.assert_has_error(
            report, "validation.query_id", path_part="evaluation/validation.jsonl",
            msg_part="formal is the anchor",
        )

    def test_dirty_current_round_requires_adjudication(self):
        qid = fb.query_id(1, "colloquial")
        cases = [
            (
                "constraint_preservation false",
                lambda r: r["ratings"].update(constraint_preservation=False),
                "constraint_preservation is not true",
            ),
            (
                "intent_preserved false",
                lambda r: r["ratings"].update(intent_preserved=False),
                "intent_preserved is not true",
            ),
            ("accept false", lambda r: r.update(accept=False), "accept is not true"),
            (
                "error flag",
                lambda r: r.update(error_flags=["intent_shift"]),
                "error_flags not empty",
            ),
        ]
        for label, mutator, msg in cases:
            with self.subTest(case=label):
                root = self.new_dataset()
                self._edit_val_row(root, qid, "equivalence_side_by_side", mutator)
                report = validate_dataset(root)
                self.assert_has_error(report, "validation.unresolved", path_part=qid, msg_part=msg)

    def test_interpretability_ratings_shape(self):
        qid_c = fb.query_id(1, "colloquial")
        qid_t = fb.query_id(1, "typo")
        cases = [
            (
                qid_c, "interpretability_variant_only",
                lambda r: r["ratings"].update(intent_preserved=True),
                "intent_preserved must be null in interpretability_variant_only for colloquial",
            ),
            (
                qid_c, "interpretability_variant_only",
                lambda r: r["ratings"].update(naturalness_1_5=None),
                "interpretability_variant_only for colloquial requires naturalness_1_5",
            ),
            (
                qid_c, "interpretability_variant_only",
                lambda r: r["ratings"].update(register_authenticity_1_5=6),
                "register_authenticity_1_5 must be an integer 1-5 or null",
            ),
            (
                qid_t, "interpretability_variant_only",
                lambda r: r["ratings"].update(typo_reads_accidental="yes"),
                "typo_reads_accidental must be boolean or null",
            ),
        ]
        for qid, protocol, mutator, msg in cases:
            with self.subTest(msg=msg):
                root = self.new_dataset()
                self._edit_val_row(root, qid, protocol, mutator)
                report = validate_dataset(root)
                self.assert_has_error(report, "validation.ratings", msg_part=msg)

    def test_equivalence_ratings_shape(self):
        qid = fb.query_id(1, "colloquial")
        cases = [
            (
                lambda r: r["ratings"].update(meaning_equivalence_1_5=None),
                "equivalence_side_by_side requires meaning_equivalence_1_5",
            ),
            (
                lambda r: r["ratings"].update(naturalness_1_5=4),
                "naturalness_1_5 must be null in equivalence_side_by_side",
            ),
            (
                lambda r: r["ratings"].pop("english_mix_naturalness_1_5"),
                "ratings keys mismatch",
            ),
        ]
        for mutator, msg in cases:
            with self.subTest(msg=msg):
                root = self.new_dataset()
                self._edit_val_row(root, qid, "equivalence_side_by_side", mutator)
                report = validate_dataset(root)
                self.assert_has_error(report, "validation.ratings", msg_part=msg)

    def test_unknown_error_flag(self):
        qid = fb.query_id(1, "colloquial")
        self._edit_val_row(
            self.root, qid, "equivalence_side_by_side",
            lambda r: r.update(error_flags=["not_a_real_flag"]),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(report, "validation.error_flags", msg_part="unknown error_flags")

    def test_duplicate_validation_row_key(self):
        qid = fb.query_id(1, "colloquial")
        self.mutate_jsonl(
            self.root, "evaluation/validation.jsonl",
            lambda rows: rows.append(dict(find_row(rows, "query_id", qid))),
        )
        report = validate_dataset(self.root)
        # find_row returns the interpretability row for q_coll1 (first match).
        self.assert_has_error(report, "validation.duplicate", msg_part="duplicate validation row key")

    def test_second_clean_rater_agrees_passes(self):
        qid = fb.query_id(1, "colloquial")
        row = fb.validation_row(qid, "colloquial", "interpretability_variant_only", "RaterC")
        self.mutate_jsonl(self.root, "evaluation/validation.jsonl", lambda rows: rows.append(row))
        report = validate_dataset(self.root)
        self.assertTrue(report.ok, fmt_errors(report.errors))

    def test_rater_disagreement_reported(self):
        qid = fb.query_id(1, "typo")
        ratings = fb.variant_only_ratings("typo")
        ratings["typo_reads_accidental"] = False
        row = fb.validation_row(
            qid, "typo", "interpretability_variant_only", "RaterC", ratings=ratings,
        )
        self.mutate_jsonl(self.root, "evaluation/validation.jsonl", lambda rows: rows.append(row))
        report = validate_dataset(self.root)
        self.assert_has_error(report, "validation.unresolved", path_part=qid, msg_part="disagree")

    def test_adjudication_accept_resolves_dirty_round(self):
        qid = fb.query_id(1, "colloquial")
        self._edit_val_row(
            self.root, qid, "interpretability_variant_only",
            lambda r: r.update(accept=False),
        )
        self._append_adjudication(
            self.root,
            fb.adjudication_row("adj_0001", qid, "RaterA", 1, "interpretability_variant_only"),
        )
        self._set_status(self.root, qid, "adjudicated")
        report = validate_dataset(self.root)
        self.assertTrue(report.ok, fmt_errors(report.errors))
        self.assertEqual(report.info["loaded_counts"]["adjudication_rows"], 1)

    def test_adjudication_accept_but_status_still_passed(self):
        qid = fb.query_id(1, "colloquial")
        self._edit_val_row(
            self.root, qid, "interpretability_variant_only",
            lambda r: r.update(accept=False),
        )
        self._append_adjudication(
            self.root,
            fb.adjudication_row("adj_0001", qid, "RaterA", 1, "interpretability_variant_only"),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(
            report, "validation.status", path_part=qid,
            msg_part="validation_status must be 'adjudicated'",
        )

    def test_adjudication_reject_does_not_resolve(self):
        qid = fb.query_id(1, "colloquial")
        self._edit_val_row(
            self.root, qid, "interpretability_variant_only",
            lambda r: r.update(accept=False),
        )
        self._append_adjudication(
            self.root,
            fb.adjudication_row(
                "adj_0001", qid, "RaterA", 1, "interpretability_variant_only",
                decision="reject",
            ),
        )
        self._set_status(self.root, qid, "adjudicated")
        report = validate_dataset(self.root)
        self.assert_has_error(report, "validation.unresolved", path_part=qid)

    def test_adjudication_bad_row_reference(self):
        qid = fb.query_id(1, "colloquial")
        self._append_adjudication(
            self.root,
            fb.adjudication_row("adj_0001", qid, "RaterX", 1, "interpretability_variant_only"),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(report, "adjudication", msg_part="does not match a validation row")

    def test_adjudication_schema_and_decision_enum(self):
        qid = fb.query_id(1, "colloquial")
        with self.subTest(case="extra key"):
            root = self.new_dataset()
            row = fb.adjudication_row("adj_0001", qid, "RaterA", 1, "interpretability_variant_only")
            row["extra_field"] = "x"
            self._append_adjudication(root, row)
            report = validate_dataset(root)
            self.assert_has_error(report, "adjudication", msg_part="unexpected key")
        with self.subTest(case="bad decision"):
            root = self.new_dataset()
            row = fb.adjudication_row(
                "adj_0001", qid, "RaterA", 1, "interpretability_variant_only",
                decision="maybe",
            )
            self._append_adjudication(root, row)
            report = validate_dataset(root)
            self.assert_has_error(report, "adjudication", msg_part="final_decision must be one of")

    def test_adjudication_on_formal_query_forbidden(self):
        fqid = fb.query_id(1, "formal")
        self._append_adjudication(
            self.root,
            fb.adjudication_row("adj_0001", fqid, "RaterA", 1, "interpretability_variant_only"),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(report, "adjudication", msg_part="non-formal query")

    def test_adjudicated_status_requires_accepting_record(self):
        qid = fb.query_id(1, "colloquial")
        self._set_status(self.root, qid, "adjudicated")
        report = validate_dataset(self.root)
        self.assert_has_error(
            report, "validation.status", path_part=qid,
            msg_part="requires an accepting adjudication record",
        )

    def test_formal_anchor_has_no_validation_rows_and_status_passed(self):
        fqid = fb.query_id(1, "formal")
        self._set_status(self.root, fqid, "adjudicated")
        report = validate_dataset(self.root)
        self.assert_has_error(
            report, "validation.status", path_part=fqid,
            msg_part="formal anchor query must have validation_status 'passed'",
        )

    def test_validation_status_failed_blocks_item(self):
        qid = fb.query_id(1, "colloquial")
        self._set_status(self.root, qid, "failed")
        report = validate_dataset(self.root)
        self.assert_has_error(report, "metadata.validation_status", msg_part="'failed' blocks the item")


# =============================================================================
# working/corpus_review.jsonl
# =============================================================================
class TestCorpusReview(ValidatorTestCase):
    def _edit_review(self, root: Path, doc_id: str, fn) -> None:
        def edit(rows):
            fn(find_row(rows, "doc_id", doc_id))
        self.mutate_jsonl(root, "working/corpus_review.jsonl", edit)

    def test_missing_review_row(self):
        self.mutate_jsonl(self.root, "working/corpus_review.jsonl", lambda rows: rows[:-1])
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus_review.missing", msg_part="d_dist25")
        self.assert_has_error(report, "corpus_review.count", msg_part="found 29")

    def test_duplicate_review_row(self):
        self.mutate_jsonl(
            self.root, "working/corpus_review.jsonl",
            lambda rows: rows.append(dict(rows[0])),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus_review.doc_id", msg_part="duplicate review row")

    def test_distractor_must_not_answer_any_need(self):
        self._edit_review(
            self.root, fb.distractor_doc_id(1),
            lambda r: r.update(answers_any_need=True),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(
            report, "corpus_review.role",
            path_part="working/corpus_review.jsonl",
            msg_part="near-miss distractor must have answers_any_need: false",
        )

    def test_gold_must_answer_its_need(self):
        self._edit_review(
            self.root, fb.gold_doc_id(2),
            lambda r: r.update(answers_any_need=False),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(
            report, "corpus_review.role",
            msg_part="gold passage must have answers_any_need: true",
        )

    def test_review_decision_must_be_accept(self):
        self._edit_review(
            self.root, fb.gold_doc_id(1),
            lambda r: r.update(decision="revise"),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus_review.decision", msg_part="decision must be 'accept'")

    def test_review_copying_flag_must_be_false(self):
        self._edit_review(
            self.root, fb.gold_doc_id(1),
            lambda r: r.update(copies_query_wording=True),
        )
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus_review.copying")

    def test_review_fidelity_and_contradiction_flags(self):
        cases = [
            ("rule_fidelity", "corpus_review.fidelity"),
            ("no_rule_contradiction", "corpus_review.contradiction"),
        ]
        for field, check in cases:
            with self.subTest(field=field):
                root = self.new_dataset()
                self._edit_review(root, fb.gold_doc_id(1), lambda r, field=field: r.update({field: False}))
                report = validate_dataset(root)
                self.assert_has_error(report, check)

    def test_review_rule_ids_subset_of_1_to_5_unique(self):
        for bad in ([], [0], [6], [1, 1], [True]):
            with self.subTest(rule_ids=bad):
                root = self.new_dataset()
                self._edit_review(root, fb.gold_doc_id(1), lambda r, bad=bad: r.update(rule_ids=bad))
                report = validate_dataset(root)
                self.assert_has_error(report, "corpus_review.rules", msg_part="subset of 1..5")

    def test_review_unknown_doc_id(self):
        extra = {
            "doc_id": "d_unknown", "reviewer_id": "ReviewerA", "rule_ids": [1],
            "rule_fidelity": True, "no_rule_contradiction": True,
            "answers_any_need": False, "copies_query_wording": False,
            "decision": "accept", "notes": "",
        }
        self.mutate_jsonl(self.root, "working/corpus_review.jsonl", lambda rows: rows.append(extra))
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus_review.doc_id", msg_part="unknown doc_id 'd_unknown'")

    def test_review_extra_key_forbidden(self):
        self._edit_review(self.root, fb.gold_doc_id(1), lambda r: r.update(extra="x"))
        report = validate_dataset(self.root)
        self.assert_has_error(report, "corpus_review.schema", msg_part="unexpected key")


# =============================================================================
# public/provenance.json
# =============================================================================
class TestProvenance(ValidatorTestCase):
    def test_counts_mismatch(self):
        def fn(prov):
            prov["counts"]["queries"] = 24
        self.mutate_json(self.root, "public/provenance.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "provenance.counts", msg_part="counts.queries must be 25")

    def test_counts_keys_exact(self):
        def fn(prov):
            prov["counts"].pop("by_scenario")
        self.mutate_json(self.root, "public/provenance.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "provenance.counts", msg_part="counts keys mismatch")

    def test_counts_by_variant_and_doc_type_mismatch(self):
        def fn(prov):
            prov["counts"]["by_variant"]["formal"] = 4
            prov["counts"]["by_doc_type"].pop("other")
        self.mutate_json(self.root, "public/provenance.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "provenance.counts", msg_part="counts.by_variant must be")
        self.assert_has_error(report, "provenance.counts", msg_part="counts.by_doc_type must be")

    def test_checksum_manifest_deferred_to_30_need_scale(self):
        def fn(prov):
            prov["checksum_manifest"] = {"status": "present"}
        self.mutate_json(self.root, "public/provenance.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "provenance.schema", msg_part="checksum_manifest")

    def test_mini_set_limits_must_match_approved_block(self):
        def fn(prov):
            prov["mini_set_limits"]["pii_scan"] = "done"
        self.mutate_json(self.root, "public/provenance.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "provenance.limits", msg_part="mini_set_limits")

    def test_conventions_must_match_approved_block(self):
        def fn(prov):
            prov["conventions"]["finglish_romanization"]["approved"] = "anything"
        self.mutate_json(self.root, "public/provenance.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "provenance.conventions", msg_part="conventions")

    def test_finglish_single_spelling_limitation_required(self):
        def fn(prov):
            prov["known_limitations"] = ["Some other limitation."]
        self.mutate_json(self.root, "public/provenance.json", fn)
        report = validate_dataset(self.root)
        self.assert_has_error(report, "provenance.limitations", msg_part="Finglish single-spelling-convention limitation")

    def test_schema_version_and_extra_keys(self):
        with self.subTest(case="schema_version"):
            root = self.new_dataset()
            self.mutate_json(root, "public/provenance.json", lambda p: p.update(schema_version="0.9.0"))
            report = validate_dataset(root)
            self.assert_has_error(report, "provenance.schema", msg_part="schema_version must be '1.0.0'")
        with self.subTest(case="extra key"):
            root = self.new_dataset()
            self.mutate_json(root, "public/provenance.json", lambda p: p.update(unexpected="x"))
            report = validate_dataset(root)
            self.assert_has_error(report, "provenance.schema", msg_part="unexpected key")


if __name__ == "__main__":
    unittest.main()
