"""Offline validator for the Stage 1 mini-set (schema v1.0.0 + approved limits).

Usage:
    python stage-1/validator/validate.py <dataset_dir> [--json-report PATH]

Exit codes:
    0  no errors (warnings and deferred/skipped checks are allowed)
    1  at least one validation error (or bad CLI usage)

Stdlib only. No network, model, or API calls.
The deferred checks (automated PII scan, checksums) are always reported as
skipped, per the approved 2026-12-26 mini-set limits.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Make sibling modules importable no matter how the script is launched.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from common import (  # noqa: E402
    EXPECTED_DISTRACTORS,
    EXPECTED_GOLD,
    EXPECTED_NEEDS,
    EXPECTED_PASSAGES,
    EXPECTED_QUERIES,
    EXPECTED_VARIANTS,
    FILE_ADJUDICATION,
    FILE_CORPUS,
    FILE_CORPUS_REVIEW,
    FILE_METADATA,
    FILE_NEEDS,
    FILE_PROVENANCE,
    FILE_QRELS,
    FILE_QUERIES,
    FILE_SPLITS,
    FILE_VALIDATION,
    Report,
    load_json,
    load_jsonl,
)
from data_checks import (  # noqa: E402
    check_corpus,
    check_corpus_review,
    check_metadata,
    check_needs,
    check_provenance,
    check_qrels,
    check_queries,
    check_splits,
)
from review_checks import check_adjudication, check_validation  # noqa: E402
from textrules import overlap_audit  # noqa: E402


def validate_dataset(data_dir: str | Path) -> Report:
    """Validate one mini-set dataset directory and return a Report.

    The dataset directory must contain:
        public/corpus.jsonl, public/queries.jsonl, public/provenance.json
        evaluation/needs.jsonl, evaluation/query_metadata.jsonl,
        evaluation/qrels.jsonl, evaluation/validation.jsonl,
        evaluation/splits.json
        working/corpus_review.jsonl, working/adjudication.jsonl
    """
    root = Path(data_dir)
    report = Report()
    if not root.is_dir():
        report.error("dataset", str(root), "dataset directory does not exist")
        return report

    # ---- Load every file (missing/malformed files are reported, then the
    # remaining structural checks still run so the author sees all problems).
    corpus_rows = load_jsonl(root / FILE_CORPUS, report, "loader.corpus")
    query_rows = load_jsonl(root / FILE_QUERIES, report, "loader.queries")
    need_rows = load_jsonl(root / FILE_NEEDS, report, "loader.needs")
    meta_rows = load_jsonl(root / FILE_METADATA, report, "loader.metadata")
    qrel_rows = load_jsonl(root / FILE_QRELS, report, "loader.qrels")
    validation_rows = load_jsonl(root / FILE_VALIDATION, report, "loader.validation")
    corpus_review_rows = load_jsonl(root / FILE_CORPUS_REVIEW, report, "loader.corpus_review")
    adjudication_rows = load_jsonl(root / FILE_ADJUDICATION, report, "loader.adjudication")
    splits_obj = load_json(root / FILE_SPLITS, report, "loader.splits")
    prov_obj = load_json(root / FILE_PROVENANCE, report, "loader.provenance")

    # ---- Structured + cross-file checks.
    doc_by_id = check_corpus(report, corpus_rows)
    query_by_id = check_queries(report, query_rows)
    need_by_id = check_needs(report, need_rows, doc_by_id)
    meta_by_id = check_metadata(report, meta_rows, query_by_id, need_by_id)
    check_qrels(report, qrel_rows, need_by_id, doc_by_id)
    check_splits(report, splits_obj, need_by_id)
    check_corpus_review(report, corpus_review_rows, doc_by_id, need_by_id)

    # ---- Human validation + adjudication.
    validation_keys: set[tuple[Any, Any, Any, Any]] = set()
    for _, obj in validation_rows:
        key = (obj.get("query_id"), obj.get("rater_id"), obj.get("round"), obj.get("protocol"))
        try:
            hash(key)
        except TypeError:
            continue
        validation_keys.add(key)
    adjudications = check_adjudication(report, adjudication_rows, meta_by_id, validation_keys)
    check_validation(report, validation_rows, meta_by_id, adjudications)

    # ---- Query-vs-gold overlap audit (warnings only; flags for human review).
    overlap_audit(report, list(need_by_id.values()), query_by_id, doc_by_id, meta_by_id)

    # ---- Provenance (approved limits/conventions blocks + exact counts).
    check_provenance(
        report,
        prov_obj,
        need_by_id=need_by_id,
        query_by_id=query_by_id,
        meta_by_id=meta_by_id,
        doc_by_id=doc_by_id,
    )

    # ---- Summary info.
    gold_count = sum(
        len(n.get("gold_doc_ids", []) or [])
        for n in need_by_id.values()
        if isinstance(n.get("gold_doc_ids"), list)
    )
    report.info.update(
        {
            "dataset_dir": str(root),
            "expected": {
                "needs": EXPECTED_NEEDS,
                "variants_per_need": EXPECTED_VARIANTS,
                "queries": EXPECTED_QUERIES,
                "passages": EXPECTED_PASSAGES,
                "gold_passages": EXPECTED_GOLD,
                "distractor_passages": EXPECTED_DISTRACTORS,
            },
            "loaded_counts": {
                "needs": len(need_by_id),
                "queries": len(query_by_id),
                "query_metadata": len(meta_by_id),
                "passages": len(doc_by_id),
                "gold_assignments": gold_count,
                "qrels": len(qrel_rows),
                "validation_rows": len(validation_rows),
                "adjudication_rows": len(adjudication_rows),
                "corpus_review_rows": len(corpus_review_rows),
            },
            "deferred_checks": dict(report.skipped),
        }
    )
    return report


def format_report(report: Report) -> str:
    """Human-readable text report."""
    lines: list[str] = []
    status = "PASS" if report.ok else "FAIL"
    lines.append(
        f"Stage 1 mini-set validation: {status} "
        f"({len(report.errors)} error(s), {len(report.warnings)} warning(s))"
    )
    info = report.info
    if "loaded_counts" in info:
        exp = info.get("expected", {})
        loaded = info["loaded_counts"]
        lines.append(
            "counts: "
            f"needs={loaded['needs']}/{exp.get('needs')} "
            f"queries={loaded['queries']}/{exp.get('queries')} "
            f"passages={loaded['passages']}/{exp.get('passages')} "
            f"gold={loaded['gold_assignments']}/{exp.get('gold_passages')} "
            f"qrels={loaded['qrels']} "
            f"validation={loaded['validation_rows']} "
            f"corpus_review={loaded['corpus_review_rows']}"
        )
    if "overlap_max" in info:
        om = info["overlap_max"]
        lines.append(
            f"overlap audit maxima: token_run={om.get('token_run')} "
            f"char_lcs={om.get('char_lcs')} flagged_pairs={om.get('flags')}"
        )
    lines.append("skipped (deferred) checks:")
    for name, reason in report.skipped.items():
        lines.append(f"  - {name}: {reason}")
    if report.errors:
        lines.append(f"ERRORS ({len(report.errors)}):")
        for issue in report.errors:
            lines.append(f"  [{issue.check}] {issue.path}: {issue.message}")
    if report.warnings:
        lines.append(f"WARNINGS ({len(report.warnings)}):")
        for issue in report.warnings:
            lines.append(f"  [{issue.check}] {issue.path}: {issue.message}")
    if report.ok and not report.warnings:
        lines.append("No errors or warnings.")
    return "\n".join(lines)


def _force_utf8_console() -> None:
    """Avoid UnicodeEncodeError on legacy Windows consoles (cp1252 etc.)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass


def main(argv: list[str] | None = None) -> int:
    _force_utf8_console()
    parser = argparse.ArgumentParser(
        description=(
            "Offline validator for the Stage 1 mini-set (schema v1.0.0, "
            "approved mini-set limits of 2026-12-26)."
        )
    )
    parser.add_argument("dataset_dir", help="dataset directory (e.g. stage-1/templates)")
    parser.add_argument(
        "--json-report",
        metavar="PATH",
        default=None,
        help="also write the full report as JSON to PATH (UTF-8)",
    )
    args = parser.parse_args(argv)

    report = validate_dataset(args.dataset_dir)
    print(format_report(report))

    if args.json_report:
        out = Path(args.json_report)
        try:
            if out.parent and not out.parent.exists():
                out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(
                json.dumps(report.as_dict(), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(f"JSON report written to: {out}")
        except OSError as exc:
            print(f"error: could not write JSON report to {out}: {exc}", file=sys.stderr)
            return 1

    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
