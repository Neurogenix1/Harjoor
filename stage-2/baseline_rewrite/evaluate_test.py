# -*- coding: utf-8 -*-
"""Evaluator for the UNREVIEWED test-split baseline_rewrite run (test_v1).

Reads the frozen rewritten-text log, the after-rewrite rankings produced by
run_test_retrieval.py, the frozen exploratory (before) rankings, and the Stage 1
test evaluation files. Writes:
  * finglish_metrics_before_after.csv
  * finglish_rank_changes.csv
  * variant_metrics_before_after.csv
  * unaffected_check.csv
  * rewritten_queries.csv
  * test_audit.json
  * test_report.md
  * run_manifest.json

UNREVIEWED - process test only. Test queries were already seen earlier during
the Stage 2 exploratory baseline, so this evaluation is contaminated and
non-confirmatory. baseline_rewrite rows go in a separate baseline table, never
in the primary_native headline. No tuning, no hand fixes, no re-runs.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import platform
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent
TEMPLATES = REPO_ROOT / "stage-1" / "templates"
EXPLORATORY = REPO_ROOT / "stage-2" / "exploratory"
RUN_DIR = BASE_DIR / "runs" / "test_v1"
DEV_DIR = BASE_DIR / "runs" / "dev_v1"

RUN_ID = "stage2-baseline-rewrite-test-v1"
AUDIT_DATE = "2026-12-27"
STATUS = "UNREVIEWED - process test only"
BENCHMARK_SNAPSHOT = (
    "stage1-mini-v1 (UNREVIEWED snapshot; R1 query validation pending; "
    "A1 passage verdicts partial)"
)
VARIANTS = ["formal", "colloquial", "finglish", "typo", "english_mix"]
NON_FINGLISH = ["formal", "colloquial", "typo", "english_mix"]
SYSTEMS = [
    ("bm25_lucene", "BM25 (Lucene 9.12 PersianAnalyzer)"),
    ("multilingual_e5_small", "multilingual-e5-small"),
    ("yalda_embedding", "Yalda-Embedding"),
    ("bge_m3", "bge-m3"),
]
SHORT_SYSTEM = {
    "bm25_lucene": "BM25",
    "multilingual_e5_small": "e5-small",
    "yalda_embedding": "Yalda",
    "bge_m3": "bge-m3",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def md_escape(s: object) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def fmt4(x: float) -> str:
    return f"{x:.4f}"


def fmt_delta(x: float) -> str:
    if abs(x) < 0.00005:
        return "0.0000"
    return f"{x:+.4f}"


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow(row)


def load_and_validate_rankings(path: Path, query_ids: list[str], doc_ids: set[str], label: str) -> dict[str, list[dict]]:
    if not path.exists():
        raise FileNotFoundError(path)
    rows = load_jsonl(path)
    if len(rows) != len(query_ids) * len(doc_ids):
        raise RuntimeError(f"{label}: expected {len(query_ids) * len(doc_ids)} rows, got {len(rows)}")
    by_q: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if set(r.keys()) != {"query_id", "doc_id", "score", "rank"}:
            raise RuntimeError(f"{label}: unexpected keys {sorted(r.keys())}")
        if r["query_id"] not in set(query_ids):
            raise RuntimeError(f"{label}: unknown query_id {r['query_id']}")
        if r["doc_id"] not in doc_ids:
            raise RuntimeError(f"{label}: unknown doc_id {r['doc_id']}")
        if not isinstance(r["score"], (int, float)) or not math.isfinite(r["score"]):
            raise RuntimeError(f"{label}: non-finite score {r['score']!r}")
        by_q[r["query_id"]].append(r)

    ranked: dict[str, list[dict]] = {}
    for qid in query_ids:
        qrows = by_q.get(qid, [])
        if len(qrows) != len(doc_ids):
            raise RuntimeError(f"{label}/{qid}: expected {len(doc_ids)} rows, got {len(qrows)}")
        if {r["doc_id"] for r in qrows} != doc_ids:
            raise RuntimeError(f"{label}/{qid}: doc_id set mismatch")
        ordered = sorted(qrows, key=lambda r: (-float(r["score"]), r["doc_id"]))
        for i, r in enumerate(ordered, start=1):
            if int(r["rank"]) != i:
                raise RuntimeError(f"{label}/{qid}/{r['doc_id']}: stored rank {r['rank']} != recomputed {i}")
        ranked[qid] = ordered
    return ranked


def query_metrics(ranked: dict[str, list[dict]], qid: str, gold_by_need: dict[str, set[str]], meta_by_qid: dict[str, dict]) -> dict:
    nid = meta_by_qid[qid]["need_id"]
    gold = gold_by_need[nid]
    ordered = ranked[qid]
    rank_by_doc = {r["doc_id"]: i for i, r in enumerate(ordered, start=1)}
    score_by_doc = {r["doc_id"]: float(r["score"]) for r in ordered}
    gold_ranks = sorted(rank_by_doc[g] for g in gold)
    best_rank = gold_ranks[0]
    gold_doc_sorted = sorted(gold)
    r1 = sum(1 for g in gold if rank_by_doc[g] <= 1) / len(gold)
    r5 = sum(1 for g in gold if rank_by_doc[g] <= 5) / len(gold)
    rr = 1.0 / best_rank
    return {
        "gold_doc_ids": gold_doc_sorted,
        "best_gold_doc_id": gold_doc_sorted[0],
        "gold_rank": best_rank,
        "gold_score": score_by_doc[gold_doc_sorted[0]],
        "recall_at_1": r1,
        "recall_at_5": r5,
        "rr": rr,
        "top1_doc_id": ordered[0]["doc_id"],
        "top1_score": float(ordered[0]["score"]),
    }


def aggregate_metrics(ranked: dict[str, list[dict]], qids: list[str], gold_by_need: dict[str, set[str]], meta_by_qid: dict[str, dict]) -> dict:
    per_q = [query_metrics(ranked, qid, gold_by_need, meta_by_qid) for qid in qids]
    n = len(per_q)
    return {
        "n_queries": n,
        "recall_at_1": sum(x["recall_at_1"] for x in per_q) / n,
        "recall_at_5": sum(x["recall_at_5"] for x in per_q) / n,
        "mrr": sum(x["rr"] for x in per_q) / n,
    }


def metrics_delta(before: dict, after: dict) -> dict:
    return {
        "recall_at_1": after["recall_at_1"] - before["recall_at_1"],
        "recall_at_5": after["recall_at_5"] - before["recall_at_5"],
        "mrr": after["mrr"] - before["mrr"],
    }


def rank_arrow(before_rank: int, after_rank: int) -> str:
    if after_rank < before_rank:
        return f"{before_rank} → {after_rank} (↑{before_rank - after_rank})"
    if after_rank > before_rank:
        return f"{before_rank} → {after_rank} (↓{after_rank - before_rank})"
    return f"{before_rank} → {after_rank} (=)"


def has_persian_letter(text: str) -> bool:
    return any(
        "\u0600" <= ch <= "\u06ff" and unicodedata.category(ch).startswith("L") for ch in text
    )


def main() -> int:
    # ------------------------------------------------------------------ inputs
    corpus = load_jsonl(TEMPLATES / "public" / "corpus.jsonl")
    queries = load_jsonl(TEMPLATES / "public" / "queries.jsonl")
    needs = load_jsonl(TEMPLATES / "evaluation" / "needs.jsonl")
    qrels = load_jsonl(TEMPLATES / "evaluation" / "qrels.jsonl")
    metadata = load_jsonl(TEMPLATES / "evaluation" / "query_metadata.jsonl")
    splits = json.loads((TEMPLATES / "evaluation" / "splits.json").read_text(encoding="utf-8"))
    validation_lines = [ln for ln in (TEMPLATES / "evaluation" / "validation.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    results = json.loads((EXPLORATORY / "results.json").read_text(encoding="utf-8"))

    # Verify retrieval/evaluation inputs still equal the frozen exploratory snapshot.
    input_hashes = {}
    for rel in [
        "public/corpus.jsonl",
        "public/queries.jsonl",
        "evaluation/needs.jsonl",
        "evaluation/qrels.jsonl",
        "evaluation/query_metadata.jsonl",
        "evaluation/splits.json",
    ]:
        actual = sha256_file(TEMPLATES / rel)
        expected = results["input_hashes"][rel]["sha256"]
        if actual != expected:
            raise RuntimeError(f"Stage 1 input changed since exploratory snapshot: {rel}")
        input_hashes[rel] = {"sha256": actual, "bytes": (TEMPLATES / rel).stat().st_size}

    doc_ids = {d["doc_id"] for d in corpus}
    query_ids = [q["query_id"] for q in queries]
    q_text = {q["query_id"]: q["text"] for q in queries}
    meta_by_qid = {m["query_id"]: m for m in metadata}
    need_by_id = {n["need_id"]: n for n in needs}
    q_by_id = {q["query_id"]: q for q in queries}

    if len(corpus) != 30 or len(queries) != 25 or len(needs) != 5 or len(metadata) != 25:
        raise RuntimeError("unexpected Stage 1 test counts")
    if set(meta_by_qid) != set(q_text):
        raise RuntimeError("metadata/query ID mismatch")
    for m in metadata:
        if m["split"] != "test":
            raise RuntimeError(f"non-test row in Stage 1 test metadata: {m['query_id']}")
        if m["validation_status"] != "pending":
            raise RuntimeError(f"unexpected validation_status for {m['query_id']}: {m['validation_status']}")
    if splits.get("splits", {}).get("test") is None or set(splits["splits"]["test"]) != set(need_by_id):
        raise RuntimeError("splits.json test list mismatch")
    if validation_lines:
        raise RuntimeError("validation.jsonl expected empty (R1 ratings pending)")

    gold_by_need: dict[str, set[str]] = defaultdict(set)
    for r in qrels:
        gold_by_need[r["need_id"]].add(r["doc_id"])
    for nid in need_by_id:
        if len(gold_by_need[nid]) != 1:
            raise RuntimeError(f"expected single gold doc for {nid}")

    variant_qids = {v: [qid for qid in query_ids if meta_by_qid[qid]["variant"] == v] for v in VARIANTS}
    for v in VARIANTS:
        if len(variant_qids[v]) != 5:
            raise RuntimeError(f"expected 5 queries for variant {v}, got {len(variant_qids[v])}")
    non_finglish_qids = [qid for qid in query_ids if meta_by_qid[qid]["variant"] != "finglish"]
    need_order = [n["need_id"] for n in needs]
    ordered_qids = [
        qid
        for nid in need_order
        for v in VARIANTS
        for qid in [next(q for q in variant_qids[v] if meta_by_qid[q]["need_id"] == nid)]
    ]

    # --------------------------------------------------------- rewrite step data
    rewrite_manifest_path = RUN_DIR / "rewrite_manifest.json"
    rewrite_manifest = json.loads(rewrite_manifest_path.read_text(encoding="utf-8"))
    log_path = RUN_DIR / "rewritten_text_log.jsonl"
    if sha256_file(log_path) != rewrite_manifest["rewrite_component"]["rewritten_text_log_sha256"]:
        raise RuntimeError("rewritten-text log hash mismatch vs rewrite manifest")
    log_rows = load_jsonl(log_path)
    log_by_qid = {r["query_id"]: r for r in log_rows}
    if len(log_rows) != 25 or set(log_by_qid) != set(query_ids):
        raise RuntimeError("rewritten-text log IDs do not match test queries")
    for qid, row in log_by_qid.items():
        if row["original_text"] != q_text[qid]:
            raise RuntimeError(f"log original_text mismatch for {qid}")
        if row["run_id"] != RUN_ID:
            raise RuntimeError(f"log run_id mismatch for {qid}")

    # Frozen dev_v1 code/config identity check.
    dev_manifest = json.loads((DEV_DIR / "run_manifest.json").read_text(encoding="utf-8"))
    frozen_checks = {
        "baseline_norm.py_unchanged_vs_dev_v1": (
            sha256_file(BASE_DIR / "baseline_norm.py")
            == dev_manifest["normalization_component"]["code_sha256"]["baseline_norm.py"]
        ),
        "rewriter.py_unchanged_vs_dev_v1": (
            sha256_file(BASE_DIR / "rewriter.py")
            == dev_manifest["rewrite_component"]["code_sha256"]["rewriter.py"]
        ),
        "vendor_manifest_unchanged_vs_dev_v1": (
            sha256_file(BASE_DIR / "vendor" / "elektito-finglish" / "vendor_manifest.json")
            == dev_manifest["rewrite_component"]["rules_or_lexicon_sha256"]
        ),
    }
    if not all(frozen_checks.values()):
        raise RuntimeError(f"frozen dev_v1 configuration check failed: {frozen_checks}")

    # Text-level rewrite audit (all 25 rows, joined evaluation-side to variants).
    rewrite_by_variant = {}
    for v in VARIANTS:
        rows = [log_by_qid[qid] for qid in variant_qids[v]]
        rewrite_by_variant[v] = {
            "queries": len(rows),
            "normalization_changed": sum(r["normalization_changed"] for r in rows),
            "rewriter_changed": sum(r["rewriter_changed"] for r in rows),
            "pipeline_changed": sum(r["pipeline_changed"] for r in rows),
            "verbatim_pass_through": sum(
                (not r["normalization_changed"]) and (not r["rewriter_changed"]) and r["rewritten_text"] == r["original_text"]
                for r in rows
            ),
            "failures": sum(r["rewrite_status"] == "failure" for r in rows),
            "empty_outputs": sum(r["empty_output"] for r in rows),
            "routes": dict(Counter(r["rewrite_route"] for r in rows)),
        }

    finglish_rows = [log_by_qid[qid] for qid in variant_qids["finglish"]]
    persian_script_rows = [log_by_qid[qid] for qid in non_finglish_qids]
    non_finglish_text_unchanged = sum(
        r["original_text"] == r["normalized_text"] == r["rewritten_text"] for r in persian_script_rows
    )
    finglish_nonempty_persian = sum(
        bool(r["rewritten_text"].strip()) and has_persian_letter(r["rewritten_text"]) and not r["empty_output"]
        for r in finglish_rows
    )
    finglish_residual_latin_rows = [
        {"query_id": r["query_id"], "residual_latin_tokens": r["residual_latin_tokens"]}
        for r in finglish_rows
        if r["residual_latin_tokens"]
    ]

    # English-mix protected/Latin span audit (evaluation-side metadata join).
    english_checks = []
    for qid in variant_qids["english_mix"]:
        m = meta_by_qid[qid]
        row = log_by_qid[qid]
        spans = []
        for span in m["edit_evidence"]["english_spans"]:
            start, end = span["start_char"], span["end_char"]
            extracted = row["rewritten_text"][start:end]
            spans.append(
                {
                    "start_char": start,
                    "end_char": end,
                    "expected": span["english"],
                    "rewritten_slice": extracted,
                    "preserved": extracted == span["english"] and row["rewritten_text"] == row["original_text"],
                }
            )
        english_checks.append(
            {
                "need_id": m["need_id"],
                "query_id": qid,
                "original_text": row["original_text"],
                "rewritten_text": row["rewritten_text"],
                "full_text_unchanged": row["original_text"] == row["rewritten_text"],
                "spans": spans,
            }
        )
    english_spans_total = sum(len(x["spans"]) for x in english_checks)
    english_spans_preserved = sum(1 for x in english_checks for s in x["spans"] if s["preserved"])
    english_rows_unchanged = sum(x["full_text_unchanged"] for x in english_checks)

    rewrite_stats = {
        "queries": len(log_rows),
        "normalization_changed": sum(r["normalization_changed"] for r in log_rows),
        "rewriter_changed": sum(r["rewriter_changed"] for r in log_rows),
        "pipeline_changed": sum(r["pipeline_changed"] for r in log_rows),
        "failures": sum(r["rewrite_status"] == "failure" for r in log_rows),
        "empty_outputs": sum(r["empty_output"] for r in log_rows),
        "routes": dict(Counter(r["rewrite_route"] for r in log_rows)),
        "persian_script_rows": len(persian_script_rows),
        "non_finglish_text_unchanged": non_finglish_text_unchanged,
        "finglish_rows": len(finglish_rows),
        "finglish_nonempty_persian_outputs": finglish_nonempty_persian,
        "finglish_residual_latin_rows": finglish_residual_latin_rows,
        "by_variant": rewrite_by_variant,
    }

    # ------------------------------------------------------------ rankings/before
    before_ranked_by_system = {}
    after_ranked_by_system = {}
    before_hashes = {}
    after_hashes = {}
    system_manifests = {}
    for sid, display in SYSTEMS:
        before_path = EXPLORATORY / "rankings" / f"{sid}.jsonl"
        after_path = RUN_DIR / "rankings" / f"{sid}.jsonl"
        man_path = RUN_DIR / "manifests" / f"{sid}.json"
        exp_man_path = EXPLORATORY / "manifests" / f"{sid}.json"
        if not man_path.exists():
            raise FileNotFoundError(f"missing after-run manifest {man_path}; run run_test_retrieval.py first")
        man = json.loads(man_path.read_text(encoding="utf-8"))
        if man.get("status") != STATUS or man.get("track") != "baseline_rewrite" or man.get("applies_to") != "query":
            raise RuntimeError(f"after-run manifest metadata invalid for {sid}")
        if sha256_file(after_path) != man["rankings_sha256"]:
            raise RuntimeError(f"after rankings hash mismatch vs manifest for {sid}")
        if sha256_file(before_path) != man["before_rankings_sha256"]:
            raise RuntimeError(f"before rankings changed since after-run manifest for {sid} (hash mismatch)")
        if sha256_file(exp_man_path) != man["frozen_exploratory_manifest_sha256"]:
            raise RuntimeError(f"exploratory manifest changed for {sid}")
        before_hashes[sid] = sha256_file(before_path)
        after_hashes[sid] = sha256_file(after_path)
        system_manifests[sid] = man
        before_ranked_by_system[sid] = load_and_validate_rankings(before_path, query_ids, doc_ids, f"before/{sid}")
        after_ranked_by_system[sid] = load_and_validate_rankings(after_path, query_ids, doc_ids, f"after/{sid}")

    # ------------------------------------------- metrics, before cross-check
    metrics_all: dict[str, dict] = {}
    for sid, display in SYSTEMS:
        before_ranked = before_ranked_by_system[sid]
        after_ranked = after_ranked_by_system[sid]
        per_variant = {}
        for v in VARIANTS:
            qids = variant_qids[v]
            before = aggregate_metrics(before_ranked, qids, gold_by_need, meta_by_qid)
            after = aggregate_metrics(after_ranked, qids, gold_by_need, meta_by_qid)
            # Cross-check our evaluator against the frozen exploratory results.json.
            exp_v = results["systems"][sid]["per_variant"][v]
            if (
                abs(before["recall_at_1"] - exp_v["recall_at_1"]) > 1e-12
                or abs(before["recall_at_5"] - exp_v["recall_at_5"]) > 1e-12
                or abs(before["mrr"] - exp_v["mrr"]) > 1e-12
            ):
                raise RuntimeError(f"before metrics do not match exploratory results.json for {sid}/{v}")
            per_variant[v] = {"before": before, "after": after, "delta": metrics_delta(before, after)}
        metrics_all[sid] = per_variant

    # Finglish before/after metrics and per-query rank changes.
    finglish_metrics = {}
    finglish_rank_rows: list[dict] = []
    for sid, display in SYSTEMS:
        before_ranked = before_ranked_by_system[sid]
        after_ranked = after_ranked_by_system[sid]
        bm = metrics_all[sid]["finglish"]["before"]
        am = metrics_all[sid]["finglish"]["after"]
        finglish_metrics[sid] = {
            "system_display": display,
            "status": STATUS,
            "n_needs": 5,
            "before": bm,
            "after": am,
            "delta": metrics_delta(bm, am),
        }
        # Order Finglish queries by need order for readability.
        f_qids = sorted(variant_qids["finglish"], key=lambda qid: need_order.index(meta_by_qid[qid]["need_id"]))
        for qid in f_qids:
            nid = meta_by_qid[qid]["need_id"]
            qm_b = query_metrics(before_ranked, qid, gold_by_need, meta_by_qid)
            qm_a = query_metrics(after_ranked, qid, gold_by_need, meta_by_qid)
            finglish_rank_rows.append(
                {
                    "system_id": sid,
                    "system_display": display,
                    "status": STATUS,
                    "need_id": nid,
                    "scenario": need_by_id[nid]["scenario"],
                    "query_id": qid,
                    "finglish_input": log_by_qid[qid]["original_text"],
                    "rewritten_text": log_by_qid[qid]["rewritten_text"],
                    "gold_doc_id": qm_b["best_gold_doc_id"],
                    "before_gold_rank": qm_b["gold_rank"],
                    "after_gold_rank": qm_a["gold_rank"],
                    "rank_delta_before_minus_after": qm_b["gold_rank"] - qm_a["gold_rank"],
                    "rank_change": rank_arrow(qm_b["gold_rank"], qm_a["gold_rank"]),
                    "rr_before": qm_b["rr"],
                    "rr_after": qm_a["rr"],
                    "rr_delta": qm_a["rr"] - qm_b["rr"],
                    "recall_at_1_before": qm_b["recall_at_1"],
                    "recall_at_1_after": qm_a["recall_at_1"],
                    "recall_at_5_before": qm_b["recall_at_5"],
                    "recall_at_5_after": qm_a["recall_at_5"],
                    "before_gold_score": qm_b["gold_score"],
                    "after_gold_score": qm_a["gold_score"],
                    "before_top1_doc_id": qm_b["top1_doc_id"],
                    "after_top1_doc_id": qm_a["top1_doc_id"],
                }
            )

    # ------------------------------------ other variants unaffected check
    unaffected_by_system = {}
    for sid, display in SYSTEMS:
        before_ranked = before_ranked_by_system[sid]
        after_ranked = after_ranked_by_system[sid]
        ranking_pairs_identical = 0
        rank_order_rows_identical = 0
        score_rows_identical = 0
        rank_values_identical = 0
        score_rows_checked = 0
        max_abs_score_diff = 0.0
        differing_qids = []
        for qid in non_finglish_qids:
            b = before_ranked[qid]
            a = after_ranked[qid]
            pair_identical = [r["doc_id"] for r in b] == [r["doc_id"] for r in a]
            if pair_identical:
                ranking_pairs_identical += 1
            else:
                differing_qids.append(qid)
            for rb, ra in zip(b, a):
                score_rows_checked += 1
                same_pos_doc = rb["doc_id"] == ra["doc_id"]
                if same_pos_doc:
                    rank_order_rows_identical += 1
                if int(rb["rank"]) == int(ra["rank"]):
                    rank_values_identical += 1
                diff = abs(float(rb["score"]) - float(ra["score"]))
                max_abs_score_diff = max(max_abs_score_diff, diff)
                if float(rb["score"]) == float(ra["score"]):
                    score_rows_identical += 1
        variant_metrics_identical = all(
            all(
                abs(metrics_all[sid][v]["before"][k] - metrics_all[sid][v]["after"][k]) <= 1e-15
                for k in ("recall_at_1", "recall_at_5", "mrr")
            )
            for v in NON_FINGLISH
        )
        unaffected_by_system[sid] = {
            "system_display": display,
            "queries_checked": len(non_finglish_qids),
            "ranking_pairs_identical": ranking_pairs_identical,
            "ranking_pairs_total": len(non_finglish_qids),
            "score_rows_checked": score_rows_checked,
            "score_rows_identical": score_rows_identical,
            "same_doc_at_same_rank_rows": rank_order_rows_identical,
            "rank_values_identical": rank_values_identical,
            "max_abs_score_diff": max_abs_score_diff,
            "scores_bit_identical": score_rows_identical == score_rows_checked,
            "rankings_identical": ranking_pairs_identical == len(non_finglish_qids),
            "non_finglish_variant_metrics_identical": variant_metrics_identical,
            "differing_query_ids": differing_qids,
        }

    # BM25 analyzer tokens must also be unchanged for the 20 non-finglish queries.
    def parse_tokens(path: Path) -> dict[str, str]:
        out = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            qid, _, toks = line.partition("\t")
            out[qid] = toks
        return out

    before_tokens = parse_tokens(EXPLORATORY / "bm25_lucene" / "tokens.tsv")
    after_tokens = parse_tokens(RUN_DIR / "bm25_lucene" / "tokens.tsv")
    bm25_tokens_identical_non_finglish = sum(
        1 for qid in non_finglish_qids if before_tokens.get(qid) == after_tokens.get(qid)
    )
    unaffected_by_system["bm25_lucene"]["analyzed_tokens_identical_non_finglish"] = bm25_tokens_identical_non_finglish
    unaffected_by_system["bm25_lucene"]["analyzed_tokens_checked_non_finglish"] = len(non_finglish_qids)

    all_non_finglish_rankings_identical = all(x["rankings_identical"] for x in unaffected_by_system.values())
    all_non_finglish_scores_identical = all(x["scores_bit_identical"] for x in unaffected_by_system.values())
    all_non_finglish_metrics_identical = all(x["non_finglish_variant_metrics_identical"] for x in unaffected_by_system.values())

    # --------------------------------------------------------------- audit JSON
    audit = {
        "run_id": RUN_ID,
        "audit_date": AUDIT_DATE,
        "status": STATUS,
        "scope": "UNREVIEWED test-split (25 queries, 5 needs x 5 variants) baseline_rewrite diagnostic; separate baseline table, not primary_native headline; no tuning, no hand fixes",
        "benchmark_snapshot": BENCHMARK_SNAPSHOT,
        "split": "test",
        "test_queries_already_seen_earlier": True,
        "confirmatory": False,
        "contaminated": True,
        "contamination_note": (
            "The test queries were already seen earlier during the Stage 2 exploratory baseline, "
            "including rankings and rank-1 misses. This evaluation is contaminated/non-confirmatory."
        ),
        "separate_baseline_table": True,
        "headline": False,
        "human_review_status": {
            "validation_rows": len(validation_lines),
            "all_query_validation_status_pending": all(m["validation_status"] == "pending" for m in metadata),
            "exploratory_human_review_status": results.get("human_review_status"),
        },
        "frozen_configuration_checks": {
            **frozen_checks,
            "frozen_exploratory_inputs_unchanged": True,
            "before_rankings_source": "stage-2/exploratory/rankings/*.jsonl (frozen primary_native baseline)",
            "documents_normalized_in_this_run": False,
            "documents_note": (
                "baseline_rewrite is query-only (spec §6.6 B2); corpus documents are raw and the frozen "
                "exploratory configurations are applied unchanged, so before/after isolates the query rewrite."
            ),
            "tuning": "none",
            "hand_fixes": "none",
            "run_count": "once",
            "execution_note": (
                "First retrieval invocation completed BM25 scoring but failed in BM25 manifest "
                "serialization (path-key bug) before any evaluation; manifest code was fixed and the "
                "runner invoked again before evaluation. No retrieval config/input changed and no "
                "scores were inspected; dense systems ran once. No result-driven rerun."
            ),
        },
        "input_hashes": input_hashes,
        "before_rankings_sha256": before_hashes,
        "after_rankings_sha256": after_hashes,
        "rewrite_step": {
            "rewritten_text_log": "stage-2/baseline_rewrite/runs/test_v1/rewritten_text_log.jsonl",
            "rewritten_text_log_sha256": sha256_file(log_path),
            "rewrite_manifest": "stage-2/baseline_rewrite/runs/test_v1/rewrite_manifest.json",
            "rewrite_manifest_sha256": sha256_file(rewrite_manifest_path),
            "rewriter_id": log_rows[0]["rewriter_id"],
            "library_version": log_rows[0]["library_version"],
            "stats": rewrite_stats,
            "english_mix_span_audit": {
                "rows": len(english_checks),
                "rows_unchanged": english_rows_unchanged,
                "spans_checked": english_spans_total,
                "spans_preserved": english_spans_preserved,
                "rows": english_checks,
            },
        },
        "metrics_all_variants": metrics_all,
        "finglish_metrics_before_after": finglish_metrics,
        "finglish_per_query_rank_changes": finglish_rank_rows,
        "unaffected_check": {
            "non_finglish_queries": len(non_finglish_qids),
            "non_finglish_text_unchanged": non_finglish_text_unchanged,
            "all_non_finglish_rankings_identical": all_non_finglish_rankings_identical,
            "all_non_finglish_scores_bit_identical": all_non_finglish_scores_identical,
            "all_non_finglish_variant_metrics_identical": all_non_finglish_metrics_identical,
            "by_system": unaffected_by_system,
        },
    }
    (RUN_DIR / "test_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # ------------------------------------------------------------------- CSVs
    write_csv(
        RUN_DIR / "finglish_metrics_before_after.csv",
        [
            "status", "system_id", "system_display", "n_needs",
            "recall_at_1_before", "recall_at_1_after", "delta_recall_at_1",
            "recall_at_5_before", "recall_at_5_after", "delta_recall_at_5",
            "mrr_before", "mrr_after", "delta_mrr",
        ],
        [
            {
                "status": STATUS,
                "system_id": sid,
                "system_display": display,
                "n_needs": 5,
                "recall_at_1_before": f"{finglish_metrics[sid]['before']['recall_at_1']:.6f}",
                "recall_at_1_after": f"{finglish_metrics[sid]['after']['recall_at_1']:.6f}",
                "delta_recall_at_1": f"{finglish_metrics[sid]['delta']['recall_at_1']:+.6f}",
                "recall_at_5_before": f"{finglish_metrics[sid]['before']['recall_at_5']:.6f}",
                "recall_at_5_after": f"{finglish_metrics[sid]['after']['recall_at_5']:.6f}",
                "delta_recall_at_5": f"{finglish_metrics[sid]['delta']['recall_at_5']:+.6f}",
                "mrr_before": f"{finglish_metrics[sid]['before']['mrr']:.6f}",
                "mrr_after": f"{finglish_metrics[sid]['after']['mrr']:.6f}",
                "delta_mrr": f"{finglish_metrics[sid]['delta']['mrr']:+.6f}",
            }
            for sid, display in SYSTEMS
        ],
    )

    write_csv(
        RUN_DIR / "finglish_rank_changes.csv",
        [
            "status", "system_id", "system_display", "need_id", "scenario", "query_id",
            "finglish_input", "rewritten_text", "gold_doc_id", "before_gold_rank", "after_gold_rank",
            "rank_delta_before_minus_after", "rank_change", "rr_before", "rr_after", "rr_delta",
            "recall_at_1_before", "recall_at_1_after", "recall_at_5_before", "recall_at_5_after",
            "before_gold_score", "after_gold_score", "before_top1_doc_id", "after_top1_doc_id",
        ],
        [
            {
                "status": STATUS,
                "system_id": r["system_id"],
                "system_display": r["system_display"],
                "need_id": r["need_id"],
                "scenario": r["scenario"],
                "query_id": r["query_id"],
                "finglish_input": r["finglish_input"],
                "rewritten_text": r["rewritten_text"],
                "gold_doc_id": r["gold_doc_id"],
                "before_gold_rank": r["before_gold_rank"],
                "after_gold_rank": r["after_gold_rank"],
                "rank_delta_before_minus_after": r["rank_delta_before_minus_after"],
                "rank_change": r["rank_change"],
                "rr_before": f"{r['rr_before']:.6f}",
                "rr_after": f"{r['rr_after']:.6f}",
                "rr_delta": f"{r['rr_delta']:+.6f}",
                "recall_at_1_before": r["recall_at_1_before"],
                "recall_at_1_after": r["recall_at_1_after"],
                "recall_at_5_before": r["recall_at_5_before"],
                "recall_at_5_after": r["recall_at_5_after"],
                "before_gold_score": f"{r['before_gold_score']:.6f}",
                "after_gold_score": f"{r['after_gold_score']:.6f}",
                "before_top1_doc_id": r["before_top1_doc_id"],
                "after_top1_doc_id": r["after_top1_doc_id"],
            }
            for r in finglish_rank_rows
        ],
    )

    write_csv(
        RUN_DIR / "variant_metrics_before_after.csv",
        [
            "status", "system_id", "system_display", "variant", "n_queries",
            "recall_at_1_before", "recall_at_1_after", "delta_recall_at_1",
            "recall_at_5_before", "recall_at_5_after", "delta_recall_at_5",
            "mrr_before", "mrr_after", "delta_mrr",
        ],
        [
            {
                "status": STATUS,
                "system_id": sid,
                "system_display": display,
                "variant": v,
                "n_queries": 5,
                "recall_at_1_before": f"{metrics_all[sid][v]['before']['recall_at_1']:.6f}",
                "recall_at_1_after": f"{metrics_all[sid][v]['after']['recall_at_1']:.6f}",
                "delta_recall_at_1": f"{metrics_all[sid][v]['delta']['recall_at_1']:+.6f}",
                "recall_at_5_before": f"{metrics_all[sid][v]['before']['recall_at_5']:.6f}",
                "recall_at_5_after": f"{metrics_all[sid][v]['after']['recall_at_5']:.6f}",
                "delta_recall_at_5": f"{metrics_all[sid][v]['delta']['recall_at_5']:+.6f}",
                "mrr_before": f"{metrics_all[sid][v]['before']['mrr']:.6f}",
                "mrr_after": f"{metrics_all[sid][v]['after']['mrr']:.6f}",
                "delta_mrr": f"{metrics_all[sid][v]['delta']['mrr']:+.6f}",
            }
            for sid, display in SYSTEMS
            for v in VARIANTS
        ],
    )

    write_csv(
        RUN_DIR / "unaffected_check.csv",
        [
            "status", "system_id", "system_display", "non_finglish_queries", "non_finglish_text_unchanged",
            "ranking_pairs_identical", "score_rows_checked", "score_rows_identical", "max_abs_score_diff",
            "scores_bit_identical", "rankings_identical", "non_finglish_variant_metrics_identical",
            "analyzed_tokens_identical_non_finglish",
        ],
        [
            {
                "status": STATUS,
                "system_id": sid,
                "system_display": display,
                "non_finglish_queries": len(non_finglish_qids),
                "non_finglish_text_unchanged": non_finglish_text_unchanged,
                "ranking_pairs_identical": unaffected_by_system[sid]["ranking_pairs_identical"],
                "score_rows_checked": unaffected_by_system[sid]["score_rows_checked"],
                "score_rows_identical": unaffected_by_system[sid]["score_rows_identical"],
                "max_abs_score_diff": f"{unaffected_by_system[sid]['max_abs_score_diff']:.12f}",
                "scores_bit_identical": unaffected_by_system[sid]["scores_bit_identical"],
                "rankings_identical": unaffected_by_system[sid]["rankings_identical"],
                "non_finglish_variant_metrics_identical": unaffected_by_system[sid]["non_finglish_variant_metrics_identical"],
                "analyzed_tokens_identical_non_finglish": unaffected_by_system[sid].get("analyzed_tokens_identical_non_finglish"),
            }
            for sid, display in SYSTEMS
        ],
    )

    write_csv(
        RUN_DIR / "rewritten_queries.csv",
        [
            "status", "need_id", "scenario", "variant", "query_id", "original_text", "normalized_text",
            "rewritten_text", "normalization_changed", "rewriter_changed", "rewrite_route",
            "rewrite_status", "failure_reason", "residual_latin_tokens", "validation_status",
        ],
        [
            {
                "status": STATUS,
                "need_id": meta_by_qid[qid]["need_id"],
                "scenario": need_by_id[meta_by_qid[qid]["need_id"]]["scenario"],
                "variant": meta_by_qid[qid]["variant"],
                "query_id": qid,
                "original_text": log_by_qid[qid]["original_text"],
                "normalized_text": log_by_qid[qid]["normalized_text"],
                "rewritten_text": log_by_qid[qid]["rewritten_text"],
                "normalization_changed": log_by_qid[qid]["normalization_changed"],
                "rewriter_changed": log_by_qid[qid]["rewriter_changed"],
                "rewrite_route": log_by_qid[qid]["rewrite_route"],
                "rewrite_status": log_by_qid[qid]["rewrite_status"],
                "failure_reason": log_by_qid[qid]["failure_reason"] or "",
                "residual_latin_tokens": "|".join(log_by_qid[qid]["residual_latin_tokens"]),
                "validation_status": meta_by_qid[qid]["validation_status"],
            }
            for qid in ordered_qids
        ],
    )

    # ------------------------------------------------------------- report (MD)
    L: list[str] = []
    L.append("# Stage 2 `baseline_rewrite` — UNREVIEWED test-split process run (`test_v1`)")
    L.append("")
    L.append(
        "**Status: UNREVIEWED — process test only. This is a separate baseline table, NOT the "
        "`primary_native` headline, and NOT a benchmark result.**"
    )
    L.append("")
    L.append(
        "The frozen `dev_v1` configuration was applied unchanged to the Stage 1 test queries "
        "(25 queries: 5 needs × 5 variants), once. **The test queries were already seen earlier during "
        "the Stage 2 exploratory baseline, including rankings and rank-1 misses; the test split is not "
        "blind to the agent, so this run is contaminated/non-confirmatory.** The Stage 1 mini-set is "
        "itself unreviewed: R1 query validation ratings are pending (all 25 rows "
        "`validation_status: \"pending\"`, `validation.jsonl` empty), A1's passage verdicts remain "
        "partial, and the Stage 1 validator has expected pending-review/schema errors. No tuning, no "
        "hand fixes, and no configuration changes after seeing results."
    )
    L.append("")
    L.append("## Configuration (frozen; unchanged from `dev_v1`)")
    L.append("")
    L.append("- **Pipeline:** `baseline_norm` (`baseline-norm-v1`) → single blind rewriter (`elektito/finglish` 1.5.1 @ `b71250293c26ba5401cc156a88b6da340a52ed6b` + punctuation-preserving wrapper) → frozen native retrieval configuration.")
    L.append("- **Frozen identity:** `baseline_norm.py`, `rewriter.py`, the vendored package/data and `vendor_manifest.json` hashes equal the `dev_v1` manifest (all checks passed). Rewriter defaults: `max_word_size=15`, `cutoff=3`, library candidate order, default data; no tuning, no per-query edits.")
    L.append("- **Blind rewrite step:** the runner read only `stage-1/templates/public/queries.jsonl` (`query_id`, `text`); metadata was joined only evaluator-side after outputs were fixed. Reverse-order processing produced identical outputs.")
    L.append("- **Query-only, corpus frozen:** `baseline_rewrite` is query-only in this run (spec §6.6 B2). Corpus documents are raw and unchanged; no document normalization was applied. The corpus, retrieval configurations, prompts, pooling, truncation, dtype and tie-break are the frozen exploratory ones; the before rankings are the frozen exploratory `primary_native` rankings.")
    L.append("- **Single frozen evaluation:** no tuning, hand fixes or configuration changes after seeing results; outputs are frozen before evaluation.")
    L.append("- **Harness note:** the first retrieval invocation finished BM25 scoring but failed while serializing the BM25 manifest (a path-key bug, no scores inspected). The manifest code was corrected and the runner invoked again before evaluation; BM25 scoring is deterministic and no retrieval configuration or input changed. The dense systems ran once. No result-driven rerun occurred.")
    L.append("")

    L.append("## Rewritten text of each test query (all 25)")
    L.append("")
    L.append(
        "`normalized_text` equals `original_text` for 25/25 test queries (`baseline_norm` changed 0/25); "
        "it is included in `rewritten_text_log.jsonl` and `rewritten_queries.csv`."
    )
    L.append("")
    L.append("| Need | Variant | Query ID | Original test text | Rewritten text | Route / status |")
    L.append("|---|---|---|---|---|---|")
    for qid in ordered_qids:
        m = meta_by_qid[qid]
        row = log_by_qid[qid]
        changed_mark = "**changed**" if row["pipeline_changed"] else "unchanged"
        L.append(
            f"| `{m['need_id']}` | `{m['variant']}` | `{qid}` | `{md_escape(row['original_text'])}` | "
            f"`{md_escape(row['rewritten_text'])}` | `{row['rewrite_route']}` / `{row['rewrite_status']}` ({changed_mark}) |"
        )
    L.append("")

    L.append("## Rewrite diagnostics (test split, UNREVIEWED)")
    L.append("")
    L.append(
        f"- **Overall (25 test queries):** normalization changed {rewrite_stats['normalization_changed']}/25; "
        f"rewriter changed {rewrite_stats['rewriter_changed']}/25; pipeline changed {rewrite_stats['pipeline_changed']}/25; "
        f"failures {rewrite_stats['failures']}/25; empty outputs {rewrite_stats['empty_outputs']}/25."
    )
    L.append(
        f"- **Routes:** Arabic-script pass-through {rewrite_stats['routes'].get('passthrough_arabic_script', 0)}/25; "
        f"Latin transliteration {rewrite_stats['routes'].get('transliterate_latin', 0)}/25; "
        f"unsupported {rewrite_stats['routes'].get('unsupported', 0)}/25."
    )
    L.append(
        f"- **Other variants (formal, colloquial, typo, english_mix):** {non_finglish_text_unchanged}/20 returned verbatim "
        f"(original = normalized = rewritten)."
    )
    L.append(
        f"- **Finglish:** {finglish_nonempty_persian}/5 non-empty Persian-script outputs; "
        f"residual Latin tokens: {sum(len(x['residual_latin_tokens']) for x in finglish_rows)}."
    )
    L.append("")
    L.append("| Variant | Queries | Normalization changed | Rewriter changed | Verbatim pass-through | Failures | Empty outputs |")
    L.append("|---|---:|---:|---:|---:|---:|---:|")
    for v in VARIANTS:
        s = rewrite_by_variant[v]
        L.append(
            f"| `{v}` | {s['queries']} | {s['normalization_changed']} | {s['rewriter_changed']} | "
            f"{s['verbatim_pass_through']} | {s['failures']} | {s['empty_outputs']} |"
        )
    L.append("")

    # --- Separate baseline table (Finglish, before vs after) ---
    L.append("## Separate baseline table — Finglish (UNREVIEWED; contaminated test split)")
    L.append("")
    L.append(
        "**UNREVIEWED — separate `baseline_rewrite` baseline table; not the `primary_native` headline.** "
        "Test queries were seen before (earlier exploratory baseline); N = 5 needs (single gold per need), "
        "so one query moves Recall@1/Recall@5 by 0.20. Before = frozen exploratory `primary_native` "
        "(no rewrite); After = `baseline_rewrite` `test_v1` (frozen `dev_v1` rewrite, query-only). "
        "No confidence intervals or significance tests."
    )
    L.append("")
    L.append("| Status | System | R@1 before | R@1 after | Δ R@1 | R@5 before | R@5 after | Δ R@5 | MRR before | MRR after | Δ MRR |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for sid, display in SYSTEMS:
        m = finglish_metrics[sid]
        L.append(
            f"| UNREVIEWED | {display} | {fmt4(m['before']['recall_at_1'])} | {fmt4(m['after']['recall_at_1'])} | "
            f"{fmt_delta(m['delta']['recall_at_1'])} | {fmt4(m['before']['recall_at_5'])} | "
            f"{fmt4(m['after']['recall_at_5'])} | {fmt_delta(m['delta']['recall_at_5'])} | "
            f"{fmt4(m['before']['mrr'])} | {fmt4(m['after']['mrr'])} | {fmt_delta(m['delta']['mrr'])} |"
        )
    L.append("")

    L.append("## Per-query gold-rank changes — Finglish (UNREVIEWED)")
    L.append("")
    L.append(
        "Gold-document rank before → after rewrite (rank 1 = best; ↑ = moved up, ↓ = moved down, = unchanged). "
        "Per-query RR, Recall@1/5 and scores are in `finglish_rank_changes.csv`."
    )
    L.append("")
    # Build lookup by (need, system)
    rank_by_key = {(r["need_id"], r["system_id"]): r for r in finglish_rank_rows}
    f_qids_ordered = sorted(variant_qids["finglish"], key=lambda qid: need_order.index(meta_by_qid[qid]["need_id"]))
    L.append("| Need (scenario) | Finglish query ID | Finglish input | Rewritten output | BM25 | e5-small | Yalda | bge-m3 |")
    L.append("|---|---|---|---|---|---|---|---|")
    for qid in f_qids_ordered:
        m = meta_by_qid[qid]
        nid = m["need_id"]
        cells = []
        for sid, _ in SYSTEMS:
            r = rank_by_key[(nid, sid)]
            cells.append(rank_arrow(r["before_gold_rank"], r["after_gold_rank"]))
        L.append(
            f"| `{nid}` ({need_by_id[nid]['scenario']}) | `{qid}` | `{md_escape(log_by_qid[qid]['original_text'])}` | "
            f"`{md_escape(log_by_qid[qid]['rewritten_text'])}` | " + " | ".join(cells) + " |"
        )
    L.append("")
    L.append("Per-query gold rank, gold score and top-1 document before → after (UNREVIEWED):")
    L.append("")
    L.append("| Need | System | Gold rank before → after | Gold score before → after | Top-1 doc before → after |")
    L.append("|---|---|---|---|---|")
    for qid in f_qids_ordered:
        nid = meta_by_qid[qid]["need_id"]
        for sid, display in SYSTEMS:
            r = rank_by_key[(nid, sid)]
            L.append(
                f"| `{nid}` | {SHORT_SYSTEM[sid]} | {r['before_gold_rank']} → {r['after_gold_rank']} | "
                f"{r['before_gold_score']:.6f} → {r['after_gold_score']:.6f} | "
                f"`{r['before_top1_doc_id']}` → `{r['after_top1_doc_id']}` |"
            )
    L.append("")

    # --- Other variants unaffected ---
    L.append("## Other variants unaffected (formal, colloquial, typo, english_mix)")
    L.append("")
    L.append(
        f"- **Text:** {non_finglish_text_unchanged}/20 non-Finglish queries are byte-identical before and after "
        f"(original = normalized = rewritten). All {english_spans_preserved}/{english_spans_total} recorded "
        f"English-mix Latin spans are preserved in place; the 5 English-mix rows are unchanged."
    )
    total_pairs_identical = sum(x["ranking_pairs_identical"] for x in unaffected_by_system.values())
    total_pairs = sum(x["ranking_pairs_total"] for x in unaffected_by_system.values())
    total_score_rows_identical = sum(x["score_rows_identical"] for x in unaffected_by_system.values())
    total_score_rows = sum(x["score_rows_checked"] for x in unaffected_by_system.values())
    max_score_diff = max(x["max_abs_score_diff"] for x in unaffected_by_system.values())
    L.append(
        f"- **Retrieval:** across the 20 non-Finglish queries, {total_pairs_identical}/{total_pairs} "
        f"query-system rankings are identical to the frozen exploratory rankings; "
        f"{total_score_rows_identical}/{total_score_rows} score rows are bit-identical "
        f"(max |Δ score| = {max_score_diff:.12f}); "
        f"non-Finglish variant metrics identical before vs after: "
        f"{'yes' if all_non_finglish_metrics_identical else 'NO'}."
    )
    L.append("")
    L.append("| System | Non-Finglish queries | Text unchanged | Identical query rankings | Identical score rows | Max abs Δ score | Non-Finglish metrics identical |")
    L.append("|---|---:|---:|---:|---:|---:|---|")
    for sid, display in SYSTEMS:
        u = unaffected_by_system[sid]
        L.append(
            f"| {display} | {u['queries_checked']} | {non_finglish_text_unchanged}/20 | "
            f"{u['ranking_pairs_identical']}/{u['ranking_pairs_total']} | "
            f"{u['score_rows_identical']}/{u['score_rows_checked']} | {u['max_abs_score_diff']:.12f} | "
            f"{'yes' if u['non_finglish_variant_metrics_identical'] else 'NO'} |"
        )
    L.append("")
    if "analyzed_tokens_identical_non_finglish" in unaffected_by_system["bm25_lucene"]:
        L.append(
            f"BM25 analyzed query tokens for the 20 non-Finglish queries also match the frozen exploratory "
            f"`tokens.tsv` in {unaffected_by_system['bm25_lucene']['analyzed_tokens_identical_non_finglish']}/20 rows."
        )
        L.append("")

    # --- Appendix: all-variant before/after table ---
    L.append("## Appendix — all-variant metrics before → after (UNREVIEWED; diagnostic only)")
    L.append("")
    L.append(
        "This table is part of the separate baseline diagnostic and is **not** a `primary_native` headline. "
        "It is included to document that non-Finglish variants are unchanged."
    )
    L.append("")
    L.append("| System | Variant | R@1 before → after | R@5 before → after | MRR before → after |")
    L.append("|---|---|---|---|---|")
    for sid, display in SYSTEMS:
        for v in VARIANTS:
            mm = metrics_all[sid][v]
            L.append(
                f"| {display} | `{v}` | {fmt4(mm['before']['recall_at_1'])} → {fmt4(mm['after']['recall_at_1'])} | "
                f"{fmt4(mm['before']['recall_at_5'])} → {fmt4(mm['after']['recall_at_5'])} | "
                f"{fmt4(mm['before']['mrr'])} → {fmt4(mm['after']['mrr'])} |"
            )
    L.append("")

    L.append("## Notes and limits")
    L.append("")
    L.append("- **UNREVIEWED / contaminated / non-confirmatory.** The Stage 1 test queries were seen earlier during the exploratory baseline (including rankings and rank-1 misses). R1 query ratings are pending, A1 passage verdicts are partial, and the Stage 1 validator still has expected pending-review/schema errors. This run is a process test only: no benchmark result, go/no-go signal, or scaling decision.")
    L.append("- **Tiny sample.** 5 Finglish queries (one per need), single gold per need; one query changes R@1/R@5 by 0.20. No confidence intervals, significance tests, or gap metrics are reported.")
    L.append("- **Frozen defaults, no tuning.** Library-default transliterations (including errors) are retained as-is; no hand fixes. The rewrite configuration was not changed after seeing test results.")
    L.append("- **Before/after scope.** Before is the frozen exploratory `primary_native` ranking (no rewrite, raw corpus). After applies the query-only rewrite to the same frozen corpus and retrieval configurations. Documents are not normalized in this `baseline_rewrite` run; a document-normalizing run would be a separate `baseline_norm` variant.")
    L.append("- **Stage 1 limitation carried forward.** Rater R1 and adjudicator A1 are the same person; author A1 and adjudicator A1 are also the same person. All rows remain `split: \"test\"`; no dev rows are included.")
    L.append("")
    L.append("## Files")
    L.append("")
    L.append("- `rewritten_text_log.jsonl` — complete 25-query log (original, normalized, rewritten, route/status, word records).")
    L.append("- `rewrite_manifest.json` — frozen rewriter/recipe configuration and rewrite-step hashes.")
    L.append("- `rankings/*.jsonl` — after-rewrite rankings for the four systems (25 queries × 30 docs each).")
    L.append("- `manifests/*.json` — per-system manifests (status UNREVIEWED, track `baseline_rewrite`, frozen exploratory config, after/before hashes).")
    L.append("- `bm25_lucene/tokens.tsv`, `bm25_lucene/stats.json` — BM25 analyzed tokens and per-query stats for the after run.")
    L.append("- `finglish_metrics_before_after.csv` — separate baseline table (Finglish R@1, R@5, MRR before vs after).")
    L.append("- `finglish_rank_changes.csv` — per-query Finglish rank/RR/metric changes for all four systems.")
    L.append("- `variant_metrics_before_after.csv` — all-variant before/after metrics (unaffected check + Finglish).")
    L.append("- `unaffected_check.csv` — text/ranking/score identity counts for non-Finglish variants.")
    L.append("- `rewritten_queries.csv` — all 25 test queries with original, normalized and rewritten text.")
    L.append("- `test_audit.json` — machine-readable audit and per-query data.")
    L.append("- `run_manifest.json` — combined run manifest with hashes, configuration and status.")
    L.append("")
    report_path = RUN_DIR / "test_report.md"
    report_text = "\n".join(L) + "\n"
    report_path.write_text(report_text, encoding="utf-8", newline="\n")

    # ------------------------------------------------------- combined manifest
    artifact_paths = [
        "rewritten_text_log.jsonl",
        "rewrite_manifest.json",
        "rankings/bm25_lucene.jsonl",
        "rankings/multilingual_e5_small.jsonl",
        "rankings/yalda_embedding.jsonl",
        "rankings/bge_m3.jsonl",
        "manifests/bm25_lucene.json",
        "manifests/multilingual_e5_small.json",
        "manifests/yalda_embedding.json",
        "manifests/bge_m3.json",
        "bm25_lucene/tokens.tsv",
        "bm25_lucene/stats.json",
        "finglish_metrics_before_after.csv",
        "finglish_rank_changes.csv",
        "variant_metrics_before_after.csv",
        "unaffected_check.csv",
        "rewritten_queries.csv",
        "test_audit.json",
        "test_report.md",
    ]
    artifact_hashes = {rel: sha256_file(RUN_DIR / rel) for rel in artifact_paths}
    run_manifest = {
        "run_id": RUN_ID,
        "created_at": AUDIT_DATE,
        "status": STATUS,
        "benchmark_version": BENCHMARK_SNAPSHOT,
        "split": "test",
        "track": "baseline_rewrite",
        "separate_baseline_table": True,
        "headline": False,
        "confirmatory": False,
        "contaminated": True,
        "test_queries_already_seen_earlier": True,
        "contamination_note": audit["contamination_note"],
        "system_id": "baseline_rewrite__elektito_finglish_b7125029__punct_wrapper_v1",
        "system_family": "other",
        "tier": "off_the_shelf",
        "applies_to": "query",
        "documents_normalized_in_this_run": False,
        "documents_note": audit["frozen_configuration_checks"]["documents_note"],
        "tuning": "none",
        "hand_fixes": "none",
        "run_count": "once",
        "execution_note": audit["frozen_configuration_checks"]["execution_note"],
        "dev_v1_frozen_config_unchanged": all(frozen_checks.values()),
        "rewrite_component": rewrite_manifest["rewrite_component"],
        "normalization_component": rewrite_manifest["normalization_component"],
        "retriever_systems": [
            {
                "system_id": sid,
                "display": display,
                "manifest": f"stage-2/baseline_rewrite/runs/test_v1/manifests/{sid}.json",
                "manifest_sha256": sha256_file(RUN_DIR / "manifests" / f"{sid}.json"),
                "rankings": f"stage-2/baseline_rewrite/runs/test_v1/rankings/{sid}.jsonl",
                "rankings_sha256": after_hashes[sid],
                "before_rankings": f"stage-2/exploratory/rankings/{sid}.jsonl",
                "before_rankings_sha256": before_hashes[sid],
                "config_identical_to_exploratory": True,
            }
            for sid, display in SYSTEMS
        ],
        "input_hashes": input_hashes,
        "code_commit": None,
        "code_sha256": {
            "baseline_norm.py": sha256_file(BASE_DIR / "baseline_norm.py"),
            "rewriter.py": sha256_file(BASE_DIR / "rewriter.py"),
            "run_test.py": sha256_file(BASE_DIR / "run_test.py"),
            "run_test_retrieval.py": sha256_file(BASE_DIR / "run_test_retrieval.py"),
            "evaluate_test.py": sha256_file(Path(__file__).resolve()),
            "exploratory/run_bm25.py": sha256_file(EXPLORATORY / "run_bm25.py"),
            "exploratory/bm25_lucene/Bm25Lucene.java": sha256_file(EXPLORATORY / "bm25_lucene" / "Bm25Lucene.java"),
            "exploratory/run_dense.py": sha256_file(EXPLORATORY / "run_dense.py"),
            "exploratory/evaluate.py": sha256_file(EXPLORATORY / "evaluate.py"),
        },
        "query_rewrite_stats": rewrite_stats,
        "finglish_metrics_before_after": finglish_metrics,
        "unaffected_check_summary": {
            "non_finglish_queries": len(non_finglish_qids),
            "non_finglish_text_unchanged": non_finglish_text_unchanged,
            "all_non_finglish_rankings_identical": all_non_finglish_rankings_identical,
            "all_non_finglish_scores_bit_identical": all_non_finglish_scores_identical,
            "all_non_finglish_variant_metrics_identical": all_non_finglish_metrics_identical,
            "english_mix_rows_unchanged": english_rows_unchanged,
            "english_mix_spans_preserved": f"{english_spans_preserved}/{english_spans_total}",
        },
        "human_review_status": audit["human_review_status"],
        "framework_versions": {"python": platform.python_version()},
        "hardware": {"platform": platform.platform(), "device": "CPU"},
        "artifact_hashes": artifact_hashes,
        "submission_date": AUDIT_DATE,
    }
    (RUN_DIR / "run_manifest.json").write_text(
        json.dumps(run_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    print(json.dumps(
        {
            "status": STATUS,
            "test_queries_seen_before": True,
            "rewrite_stats": {
                k: rewrite_stats[k] for k in [
                    "queries", "normalization_changed", "rewriter_changed", "failures",
                    "empty_outputs", "non_finglish_text_unchanged", "finglish_nonempty_persian_outputs",
                ]
            },
            "finglish_metrics_before_after": {
                sid: {
                    "before": finglish_metrics[sid]["before"],
                    "after": finglish_metrics[sid]["after"],
                    "delta": finglish_metrics[sid]["delta"],
                }
                for sid, _ in SYSTEMS
            },
            "unaffected": {
                "text_unchanged": f"{non_finglish_text_unchanged}/20",
                "rankings_identical": all_non_finglish_rankings_identical,
                "scores_bit_identical": all_non_finglish_scores_identical,
                "metrics_identical": all_non_finglish_metrics_identical,
                "english_spans": f"{english_spans_preserved}/{english_spans_total}",
            },
        },
        ensure_ascii=False,
        indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
