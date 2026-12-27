# -*- coding: utf-8 -*-
"""Dev-only baseline_rewrite runner (blind rewriter step).

Reads ONLY stage-2/dev/queries.jsonl (query_id, text), applies the frozen
baseline-norm-v1 recipe, then the single declared rewriter. Writes the
evaluation-only rewritten-text log and run manifest under runs/dev_v1/.

This script does not read query_metadata.jsonl, needs.jsonl, qrels, Stage 1
test queries, or Stage 2 exploratory outputs.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent
DEV_DIR = REPO_ROOT / "stage-2" / "dev"
QUERIES_PATH = DEV_DIR / "queries.jsonl"
RUN_DIR = BASE_DIR / "runs" / "dev_v1"

sys.path.insert(0, str(BASE_DIR))
import baseline_norm  # noqa: E402
import rewriter  # noqa: E402

RUN_ID = "stage2-baseline-rewrite-dev-v1"
CREATED_AT = "2026-12-27"
EXPECTED_QUERY_COUNT = 20


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_dev_queries() -> list[dict]:
    rows = []
    for line in QUERIES_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    if len(rows) != EXPECTED_QUERY_COUNT:
        raise RuntimeError(f"expected {EXPECTED_QUERY_COUNT} dev queries, got {len(rows)}")
    if len({r["query_id"] for r in rows}) != EXPECTED_QUERY_COUNT:
        raise RuntimeError("duplicate query_id in dev queries")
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


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    RUN_DIR.mkdir(parents=True, exist_ok=True)

    queries = read_dev_queries()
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
    dev_file_hashes = {
        p.name: sha256_file(p)
        for p in sorted(DEV_DIR.iterdir())
        if p.is_file()
    }

    manifest = {
        "run_id": RUN_ID,
        "created_at": CREATED_AT,
        "scope": "dev-only standalone rewrite diagnostic; no retriever run and no test evaluation",
        "benchmark_version": "stage2-dev-v1",
        "split": "dev",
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
            "rewritten_text_log": "stage-2/baseline_rewrite/runs/dev_v1/rewritten_text_log.jsonl",
            "rewritten_text_log_sha256": sha256_file(log_path),
            "code_sha256": {
                "baseline_norm.py": sha256_file(BASE_DIR / "baseline_norm.py"),
                "rewriter.py": sha256_file(BASE_DIR / "rewriter.py"),
                "run_dev.py": sha256_file(Path(__file__).resolve()),
            },
            "tuned": False,
            "tuning_note": "No tuning; approved default data and default per-word parameters, plus the approved punctuation-preserving wrapper only.",
        },
        "normalization_component": {
            "type": "deterministic_norm",
            "id": baseline_norm.RECIPE_ID,
            "version": baseline_norm.RECIPE_VERSION,
            "applies_to": "query+document",
            "documents_normalized_in_this_run": False,
            "documents_note": "No dev corpus was supplied; this run normalizes dev queries only. The same function is declared for corpus documents when a corpus exists.",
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
        "queries_file": "stage-2/dev/queries.jsonl",
        "queries_file_sha256": sha256_file(QUERIES_PATH),
        "queries_count": len(log_rows),
        "dev_files_sha256": dev_file_hashes,
        "dev_metadata_accessed_by_rewriter": False,
        "test_queries_or_outputs_accessed": False,
        "llm_row": False,
        "retrieval_run": False,
        "dev_corpus_present": False,
        "submission_date": CREATED_AT,
    }
    (RUN_DIR / "run_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    rewrite_changed = sum(r["rewriter_changed"] for r in log_rows)
    failures = sum(r["rewrite_status"] == "failure" for r in log_rows)
    empty = sum(r["empty_output"] for r in log_rows)
    print(f"queries: {len(log_rows)}; rewriter_changed: {rewrite_changed}; failures: {failures}; empty: {empty}")
    print("log:", log_path)
    print("manifest:", RUN_DIR / "run_manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
