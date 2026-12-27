# -*- coding: utf-8 -*-
"""Test-split baseline_rewrite runner (blind query-rewrite step only).

UNREVIEWED - process test only. The test queries were already seen during the
Stage 2 exploratory baseline, so this run is contaminated/non-confirmatory.

Approved scope: run the frozen dev_v1 rewriter configuration unchanged on the
Stage 1 test queries, once. No tuning, no hand fixes.

Reads ONLY stage-1/templates/public/queries.jsonl (query_id, text), applies the
frozen baseline-norm-v1 recipe, then the single declared rewriter. Writes the
evaluation-only rewritten-text log and rewrite manifest under runs/test_v1/.

This script does not read query_metadata.jsonl, needs.jsonl, qrels, the corpus,
or any exploratory ranking/score. No retriever is run here.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent
TEST_QUERIES_PATH = REPO_ROOT / "stage-1" / "templates" / "public" / "queries.jsonl"
RUN_DIR = BASE_DIR / "runs" / "test_v1"
DEV_MANIFEST_PATH = BASE_DIR / "runs" / "dev_v1" / "run_manifest.json"

sys.path.insert(0, str(BASE_DIR))
import baseline_norm  # noqa: E402
import rewriter  # noqa: E402

RUN_ID = "stage2-baseline-rewrite-test-v1"
CREATED_AT = "2026-12-27"
EXPECTED_QUERY_COUNT = 25
STATUS = "UNREVIEWED - process test only"
BENCHMARK_SNAPSHOT = (
    "stage1-mini-v1 (UNREVIEWED snapshot; R1 query validation pending; "
    "A1 passage verdicts partial)"
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_test_queries() -> list[dict]:
    rows = []
    for line in TEST_QUERIES_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    if len(rows) != EXPECTED_QUERY_COUNT:
        raise RuntimeError(f"expected {EXPECTED_QUERY_COUNT} test queries, got {len(rows)}")
    if len({r["query_id"] for r in rows}) != EXPECTED_QUERY_COUNT:
        raise RuntimeError("duplicate query_id in test queries")
    for row in rows:
        if set(row.keys()) != {"query_id", "text"}:
            raise RuntimeError(f"queries.jsonl must have exactly query_id and text: {row.keys()}")
        if not isinstance(row["query_id"], str) or not isinstance(row["text"], str):
            raise RuntimeError("query_id and text must be strings")
    return rows


def run_one(query_id: str, original_text: str) -> dict:
    normalized = baseline_norm.normalize_text(original_text)
    result = rewriter.rewrite_query(normalized)
    return {
        "run_id": RUN_ID,
        "query_id": query_id,
        "original_text": original_text,
        "normalized_text": normalized,
        "rewritten_text": result["rewritten_text"],
        "normalization_changed": normalized != original_text,
        "rewriter_changed": result["rewriter_changed"],
        "pipeline_changed": result["rewritten_text"] != original_text,
        "rewrite_route": result["route"],
        "rewrite_status": result["status"],
        "failure_reason": result["failure_reason"],
        "empty_output": result["empty_output"],
        "residual_latin_tokens": result["residual_latin_tokens"],
        "rewriter_id": result["rewriter_id"],
        "library_version": result["library_version"],
        "word_records": result["word_records"],
    }


def verify_frozen_dev_v1_hashes() -> dict:
    """Ensure the transform code and vendored data equal the frozen dev_v1 row."""
    dev_manifest = json.loads(DEV_MANIFEST_PATH.read_text(encoding="utf-8"))
    checks = {
        "baseline_norm.py": (
            sha256_file(BASE_DIR / "baseline_norm.py"),
            dev_manifest["normalization_component"]["code_sha256"]["baseline_norm.py"],
        ),
        "rewriter.py": (
            sha256_file(BASE_DIR / "rewriter.py"),
            dev_manifest["rewrite_component"]["code_sha256"]["rewriter.py"],
        ),
        "vendor_manifest.json": (
            sha256_file(rewriter.VENDOR_DIR / "vendor_manifest.json"),
            dev_manifest["rewrite_component"]["rules_or_lexicon_sha256"],
        ),
    }
    for name, (actual, expected) in checks.items():
        if actual != expected:
            raise RuntimeError(f"frozen dev_v1 hash mismatch for {name}: {actual} != {expected}")

    vendor_manifest_path = rewriter.VENDOR_DIR / "vendor_manifest.json"
    vendor_manifest = json.loads(vendor_manifest_path.read_text(encoding="utf-8"))
    for entry in vendor_manifest["files"]:
        actual = sha256_file(rewriter.VENDOR_DIR / entry["path"])
        if actual != entry["sha256"]:
            raise RuntimeError(f"vendored file hash mismatch: {entry['path']}")
    expected_vendor_data = dev_manifest["rewrite_component"]["vendor_data_sha256"]
    for rel, expected in expected_vendor_data.items():
        actual = sha256_file(rewriter.VENDOR_DIR / rel)
        if actual != expected:
            raise RuntimeError(f"vendored data differs from dev_v1: {rel}")
    return dev_manifest


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    dev_manifest = verify_frozen_dev_v1_hashes()
    RUN_DIR.mkdir(parents=True, exist_ok=True)

    queries = read_test_queries()
    log_rows = [run_one(row["query_id"], row["text"]) for row in queries]

    # Blindness/independence check: reverse processing order must give identical outputs.
    reverse_rows = list(reversed(queries))
    reverse_outputs = {
        row["query_id"]: run_one(row["query_id"], row["text"])["rewritten_text"]
        for row in reverse_rows
    }
    for row in log_rows:
        if reverse_outputs[row["query_id"]] != row["rewritten_text"]:
            raise RuntimeError(f"order-dependence detected for {row['query_id']}")

    log_path = RUN_DIR / "rewritten_text_log.jsonl"
    log_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in log_rows),
        encoding="utf-8",
        newline="\n",
    )

    vendor_manifest_path = rewriter.VENDOR_DIR / "vendor_manifest.json"
    vendor_manifest = json.loads(vendor_manifest_path.read_text(encoding="utf-8"))
    vendor_files = {
        entry["path"]: entry["sha256"]
        for entry in vendor_manifest["files"]
        if entry["path"].startswith("finglish/")
    }

    manifest = {
        "run_id": RUN_ID,
        "created_at": CREATED_AT,
        "status": STATUS,
        "scope": "test-split standalone query-rewrite step (UNREVIEWED, contaminated); no retriever run here",
        "benchmark_snapshot": BENCHMARK_SNAPSHOT,
        "split": "test",
        "system_id": "baseline_rewrite__elektito_finglish_b7125029__punct_wrapper_v1",
        "system_family": "other",
        "tier": "off_the_shelf",
        "track": "baseline_rewrite",
        "model_id": None,
        "model_revision": None,
        "weight_file": None,
        "tokenizer_id": None,
        "tokenizer_revision": None,
        "code_commit": None,
        "license": "MIT (elektito/finglish); baseline_norm, rewriter wrapper, and runners authored for this stage",
        "pooling": None,
        "similarity": None,
        "query_template": None,
        "document_template": None,
        "prompt_name": None,
        "rewrite_component": {
            "type": "transliteration",
            "version": "elektito/finglish 1.5.1 @ b71250293c26ba5401cc156a88b6da340a52ed6b + punctuation wrapper v1",
            "applies_to": "query",
            "rules_or_lexicon_sha256": sha256_file(vendor_manifest_path),
            "model_id": None,
            "model_revision": None,
            "model_license": "MIT",
            "model_source": "https://github.com/elektito/finglish",
            "model_commit": rewriter.VENDOR_COMMIT,
            "library_version": rewriter.VENDOR_VERSION,
            "parameters": {
                "max_word_size": rewriter.MAX_WORD_SIZE,
                "cutoff": rewriter.CUTOFF,
                "candidate_selection": "top candidate by library confidence",
                "tie_break": rewriter.TIE_BREAK,
                "script_routing": "pass through if any Arabic-script letter; transliterate if ASCII-Latin-only; otherwise logged failure",
                "separator_handling": "tokenize ASCII Latin letter runs [A-Za-z]+ with f2p_word; preserve every non-Latin-letter character verbatim in place",
            },
            "vendor_data_sha256": vendor_files,
            "prompt_template": None,
            "temperature": None,
            "seed": None,
            "rewritten_text_log": "stage-2/baseline_rewrite/runs/test_v1/rewritten_text_log.jsonl",
            "rewritten_text_log_sha256": sha256_file(log_path),
            "code_sha256": {
                "baseline_norm.py": sha256_file(BASE_DIR / "baseline_norm.py"),
                "rewriter.py": sha256_file(BASE_DIR / "rewriter.py"),
                "run_test.py": sha256_file(Path(__file__).resolve()),
            },
            "tuned": False,
            "tuning_note": "No tuning; frozen dev_v1 configuration and default data/parameters applied unchanged. No hand fixes.",
            "frozen_dev_v1_rewriter_sha256": dev_manifest["rewrite_component"]["code_sha256"]["rewriter.py"],
            "frozen_dev_v1_baseline_norm_sha256": dev_manifest["normalization_component"]["code_sha256"]["baseline_norm.py"],
        },
        "normalization_component": {
            "type": "deterministic_norm",
            "id": baseline_norm.RECIPE_ID,
            "version": baseline_norm.RECIPE_VERSION,
            "applies_to": "query",
            "recipe_declared_applies_to": baseline_norm.RECIPE_SPEC["applies_to"],
            "documents_normalized_in_this_run": False,
            "documents_note": (
                "baseline_rewrite is query-only (spec §6.6 B2): documents are not rewritten or "
                "normalized in this run; the frozen corpus/index of the exploratory baseline is "
                "reused unchanged so the before/after contrast isolates the query rewrite. This "
                "matches dev_v1, where no corpus was supplied and only queries were normalized. "
                "A document-normalizing run would be a separate baseline_norm variant."
            ),
            "recipe_spec": baseline_norm.RECIPE_SPEC,
            "rules_or_lexicon_sha256": sha256_file(BASE_DIR / "baseline_norm.py"),
            "code_sha256": {"baseline_norm.py": sha256_file(BASE_DIR / "baseline_norm.py")},
        },
        "applies_to": "query",
        "max_query_tokens": None,
        "max_document_tokens": None,
        "truncation_side": None,
        "dtype": None,
        "batch_size_query": 1,
        "batch_size_document": None,
        "framework_versions": {"python": platform.python_version()},
        "hardware": {"platform": platform.platform(), "device": "CPU", "note": "standard-library-only rewrite step"},
        "index": None,
        "query_independence_attestation": True,
        "query_order_independence_check": "passed (reverse-order pass produced identical per-query outputs)",
        "queries_file": "stage-1/templates/public/queries.jsonl",
        "queries_file_sha256": sha256_file(TEST_QUERIES_PATH),
        "queries_count": len(log_rows),
        "dev_v1_frozen_hashes_verified": True,
        "test_metadata_accessed_by_rewriter": False,
        "corpus_or_rankings_accessed_by_rewriter": False,
        "test_queries_already_seen_earlier": True,
        "contamination_note": (
            "The Stage 1 test queries were already seen earlier during the Stage 2 exploratory "
            "baseline, including rankings and rank-1 misses. This test run is UNREVIEWED and "
            "non-confirmatory."
        ),
        "llm_row": False,
        "retrieval_run": False,
        "submission_date": CREATED_AT,
    }
    (RUN_DIR / "rewrite_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    route_counts: dict[str, int] = {}
    for r in log_rows:
        route_counts[r["rewrite_route"]] = route_counts.get(r["rewrite_route"], 0) + 1
    print(
        f"queries: {len(log_rows)}; routes: {route_counts}; "
        f"rewriter_changed: {sum(r['rewriter_changed'] for r in log_rows)}; "
        f"failures: {sum(r['rewrite_status'] == 'failure' for r in log_rows)}; "
        f"empty: {sum(r['empty_output'] for r in log_rows)}"
    )
    print("log:", log_path)
    print("manifest:", RUN_DIR / "rewrite_manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
