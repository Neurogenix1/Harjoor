# -*- coding: utf-8 -*-
"""Evaluate exploratory rankings against the Stage 1 mini-set (UNREVIEWED).

Reads rankings from stage-2/exploratory/rankings/ and evaluation files from
stage-1/templates/evaluation/. Writes metrics tables, rank-1 misses, and
results.json. Every table is marked "UNREVIEWED - process test only".
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import platform
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATES = ROOT / "stage-1" / "templates"
RANKINGS = HERE / "rankings"
MANIFESTS = HERE / "manifests"
STATUS = "UNREVIEWED - process test only"
DATE = "2026-12-26"

VARIANTS = ["formal", "colloquial", "finglish", "typo", "english_mix"]
NON_FORMAL = ["colloquial", "finglish", "typo", "english_mix"]
SOURCE_FORM = {"colloquial": "formal", "finglish": "colloquial", "typo": "formal", "english_mix": "formal"}

SYSTEMS = [
    ("bm25_lucene", "BM25 (Lucene 9.12 PersianAnalyzer)"),
    ("multilingual_e5_small", "multilingual-e5-small"),
    ("yalda_embedding", "Yalda-Embedding"),
    ("bge_m3", "bge-m3"),
]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def md_escape(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow(row)


def fmt(x: float) -> str:
    return f"{x:.4f}"


def main() -> None:
    corpus = load_jsonl(TEMPLATES / "public" / "corpus.jsonl")
    queries = load_jsonl(TEMPLATES / "public" / "queries.jsonl")
    needs = load_jsonl(TEMPLATES / "evaluation" / "needs.jsonl")
    qrels = load_jsonl(TEMPLATES / "evaluation" / "qrels.jsonl")
    metadata = load_jsonl(TEMPLATES / "evaluation" / "query_metadata.jsonl")

    doc_by_id = {d["doc_id"]: d for d in corpus}
    query_by_id = {q["query_id"]: q for q in queries}
    meta_by_qid = {m["query_id"]: m for m in metadata}
    need_by_id = {n["need_id"]: n for n in needs}
    gold_by_need = defaultdict(set)
    for r in qrels:
        gold_by_need[r["need_id"]].add(r["doc_id"])

    # Sanity: every query has metadata, every need has gold.
    assert len(queries) == 25 and len(corpus) == 30 and len(needs) == 5
    for q in queries:
        assert q["query_id"] in meta_by_qid
    for n in needs:
        assert gold_by_need[n["need_id"]]

    all_results = {}
    per_query_rows = []
    per_variant_rows = []
    overall_rows = []
    gap_rows = []
    finglish_rows = []
    tie_rows = []
    miss_rows = []
    misses_by_system = {}

    for system_id, display in SYSTEMS:
        rpath = RANKINGS / f"{system_id}.jsonl"
        if not rpath.exists():
            print(f"SKIP {system_id}: {rpath} missing")
            continue
        rows = load_jsonl(rpath)
        by_q = defaultdict(list)
        for r in rows:
            by_q[r["query_id"]].append(r)

        # Validate completeness, finiteness, and recompute ranks with tie-break.
        ranked_by_q = {}
        ties = {"queries_with_any_score_tie": 0, "queries_with_top_score_tie": 0, "total_tied_groups": 0, "max_tie_group_size": 1}
        for q in queries:
            qid = q["query_id"]
            qrows = by_q.get(qid, [])
            if len(qrows) != len(corpus):
                raise RuntimeError(f"{system_id}/{qid}: expected {len(corpus)} rows, got {len(qrows)}")
            if {r["doc_id"] for r in qrows} != set(doc_by_id):
                raise RuntimeError(f"{system_id}/{qid}: doc_id set mismatch")
            for r in qrows:
                if not isinstance(r["score"], (int, float)) or not math.isfinite(r["score"]):
                    raise RuntimeError(f"{system_id}/{qid}: non-finite score {r['score']!r}")
            ordered = sorted(qrows, key=lambda r: (-float(r["score"]), r["doc_id"]))
            for i, r in enumerate(ordered, start=1):
                if int(r["rank"]) != i:
                    raise RuntimeError(f"{system_id}/{qid}/{r['doc_id']}: stored rank {r['rank']} != recomputed {i}")
            ranked_by_q[qid] = ordered

            # Tie diagnostics.
            groups = defaultdict(list)
            for r in ordered:
                groups[float(r["score"])].append(r["doc_id"])
            tied_groups = [g for g in groups.values() if len(g) > 1]
            if tied_groups:
                ties["queries_with_any_score_tie"] += 1
                ties["total_tied_groups"] += len(tied_groups)
                ties["max_tie_group_size"] = max(ties["max_tie_group_size"], max(len(g) for g in tied_groups))
                top_score = float(ordered[0]["score"])
                if len(groups[top_score]) > 1:
                    ties["queries_with_top_score_tie"] += 1

        # Per-query metrics.
        per_query = {}
        for q in queries:
            qid = q["query_id"]
            m = meta_by_qid[qid]
            nid = m["need_id"]
            variant = m["variant"]
            gold = gold_by_need[nid]
            ordered = ranked_by_q[qid]
            rank_by_doc = {r["doc_id"]: i for i, r in enumerate(ordered, start=1)}
            score_by_doc = {r["doc_id"]: float(r["score"]) for r in ordered}
            gold_ranks = sorted(rank_by_doc[g] for g in gold)
            best_rank = gold_ranks[0]
            r1 = sum(1 for g in gold if rank_by_doc[g] <= 1) / len(gold)
            r5 = sum(1 for g in gold if rank_by_doc[g] <= 5) / len(gold)
            rr = 1.0 / best_rank
            per_query[qid] = {
                "query_id": qid, "need_id": nid, "variant": variant, "query_text": q["text"],
                "gold_doc_ids": sorted(gold), "gold_rank": best_rank, "gold_score": score_by_doc[sorted(gold)[0]],
                "recall_at_1": r1, "recall_at_5": r5, "rr": rr,
                "top1_doc_id": ordered[0]["doc_id"], "top1_score": float(ordered[0]["score"]),
            }
            per_query_rows.append({
                "system_id": system_id, "system_display": display, "query_id": qid, "need_id": nid,
                "variant": variant, "query_text": q["text"], "gold_doc_id": sorted(gold)[0],
                "gold_rank": best_rank, "gold_score": f"{score_by_doc[sorted(gold)[0]]:.6f}",
                "top1_doc_id": ordered[0]["doc_id"], "top1_score": f"{float(ordered[0]['score']):.6f}",
                "recall_at_1": f"{r1:.4f}", "recall_at_5": f"{r5:.4f}", "rr": f"{rr:.4f}",
                "status": STATUS,
            })

            # Rank-1 misses: gold not at rank 1.
            if best_rank != 1:
                top3 = []
                for r in ordered[:3]:
                    d = doc_by_id[r["doc_id"]]
                    top3.append({
                        "rank": int(r["rank"]), "doc_id": r["doc_id"], "score": float(r["score"]),
                        "title": d["title"], "text": d["text"], "is_gold": r["doc_id"] in gold,
                    })
                miss_rows.append({
                    "system_id": system_id, "system_display": display, "query_id": qid, "need_id": nid,
                    "variant": variant, "query_text": q["text"], "gold_doc_id": sorted(gold)[0],
                    "gold_rank": best_rank, "gold_score": f"{score_by_doc[sorted(gold)[0]]:.6f}",
                    "gold_in_top3": "yes" if best_rank <= 3 else "no",
                    "top1_doc_id": top3[0]["doc_id"], "top1_score": f"{top3[0]['score']:.6f}",
                    "top1_title": top3[0]["title"], "top1_text": top3[0]["text"],
                    "top2_doc_id": top3[1]["doc_id"], "top2_score": f"{top3[1]['score']:.6f}",
                    "top2_title": top3[1]["title"], "top2_text": top3[1]["text"],
                    "top3_doc_id": top3[2]["doc_id"], "top3_score": f"{top3[2]['score']:.6f}",
                    "top3_title": top3[2]["title"], "top3_text": top3[2]["text"],
                    "status": STATUS,
                })

        # Aggregate per variant.
        variant_metrics = {}
        for v in VARIANTS:
            qids = [q["query_id"] for q in queries if meta_by_qid[q["query_id"]]["variant"] == v]
            assert len(qids) == 5, (v, len(qids))
            r1 = sum(per_query[q]["recall_at_1"] for q in qids) / len(qids)
            r5 = sum(per_query[q]["recall_at_5"] for q in qids) / len(qids)
            mrr = sum(per_query[q]["rr"] for q in qids) / len(qids)
            variant_metrics[v] = {"n_needs": len(qids), "recall_at_1": r1, "recall_at_5": r5, "mrr": mrr}
            per_variant_rows.append({
                "system_id": system_id, "system_display": display, "variant": v, "n_needs": len(qids),
                "recall_at_1": fmt(r1), "recall_at_5": fmt(r5), "mrr": fmt(mrr), "status": STATUS,
            })

        all_qids = [q["query_id"] for q in queries]
        overall = {
            "n_queries": len(all_qids),
            "recall_at_1": sum(per_query[q]["recall_at_1"] for q in all_qids) / len(all_qids),
            "recall_at_5": sum(per_query[q]["recall_at_5"] for q in all_qids) / len(all_qids),
            "mrr": sum(per_query[q]["rr"] for q in all_qids) / len(all_qids),
        }
        overall_rows.append({
            "system_id": system_id, "system_display": display, "n_queries": overall["n_queries"],
            "recall_at_1": fmt(overall["recall_at_1"]), "recall_at_5": fmt(overall["recall_at_5"]),
            "mrr": fmt(overall["mrr"]), "status": STATUS,
        })

        # Gaps (formal-relative and source-relative) per non-formal variant.
        gaps = {}
        for v in NON_FORMAL:
            src = SOURCE_FORM[v]
            g = {}
            sg = {}
            for metric in ("recall_at_1", "recall_at_5", "mrr"):
                g[metric] = variant_metrics["formal"][metric] - variant_metrics[v][metric]
                sg[metric] = variant_metrics[src][metric] - variant_metrics[v][metric]
            gaps[v] = {"gap": g, "source_gap": sg, "source_form": src}
            gap_rows.append({
                "system_id": system_id, "system_display": display, "variant": v, "source_form": src,
                "gap_recall_at_1": fmt(g["recall_at_1"]), "gap_recall_at_5": fmt(g["recall_at_5"]), "gap_mrr": fmt(g["mrr"]),
                "source_gap_recall_at_1": fmt(sg["recall_at_1"]), "source_gap_recall_at_5": fmt(sg["recall_at_5"]),
                "source_gap_mrr": fmt(sg["mrr"]), "status": STATUS,
            })

        # Finglish decomposition: Gap(finglish) = RegisterGap + ScriptGap.
        reg = {m: variant_metrics["formal"][m] - variant_metrics["colloquial"][m] for m in ("recall_at_1", "recall_at_5", "mrr")}
        scr = {m: variant_metrics["colloquial"][m] - variant_metrics["finglish"][m] for m in ("recall_at_1", "recall_at_5", "mrr")}
        finglish_rows.append({
            "system_id": system_id, "system_display": display,
            "register_gap_recall_at_1": fmt(reg["recall_at_1"]), "script_gap_recall_at_1": fmt(scr["recall_at_1"]),
            "register_gap_recall_at_5": fmt(reg["recall_at_5"]), "script_gap_recall_at_5": fmt(scr["recall_at_5"]),
            "register_gap_mrr": fmt(reg["mrr"]), "script_gap_mrr": fmt(scr["mrr"]), "status": STATUS,
        })

        tie_rows.append({
            "system_id": system_id, "system_display": display,
            "queries_with_any_score_tie": ties["queries_with_any_score_tie"],
            "queries_with_top_score_tie": ties["queries_with_top_score_tie"],
            "total_tied_groups": ties["total_tied_groups"], "max_tie_group_size": ties["max_tie_group_size"],
            "status": STATUS,
        })

        miss_count = sum(1 for q in all_qids if per_query[q]["gold_rank"] != 1)
        misses_by_system[system_id] = {
            "display": display, "miss_count": miss_count,
            "misses": [r for r in miss_rows if r["system_id"] == system_id],
        }
        all_results[system_id] = {
            "display": display,
            "per_variant": variant_metrics,
            "overall": overall,
            "gaps": gaps,
            "finglish_decomposition": {"register_gap": reg, "script_gap": scr},
            "ties": ties,
            "rank1_miss_count": miss_count,
            "rank1_misses": [r for r in miss_rows if r["system_id"] == system_id],
        }
        print(f"{system_id}: R@1={overall['recall_at_1']:.4f} R@5={overall['recall_at_5']:.4f} MRR={overall['mrr']:.4f} rank1_misses={miss_count}")

    # ---- CSV outputs --------------------------------------------------------
    write_csv(
        HERE / "metrics_per_variant.csv",
        ["system_id", "system_display", "variant", "n_needs", "recall_at_1", "recall_at_5", "mrr", "status"],
        per_variant_rows,
    )
    write_csv(
        HERE / "metrics_overall.csv",
        ["system_id", "system_display", "n_queries", "recall_at_1", "recall_at_5", "mrr", "status"],
        overall_rows,
    )
    write_csv(
        HERE / "gaps_per_variant.csv",
        ["system_id", "system_display", "variant", "source_form", "gap_recall_at_1", "gap_recall_at_5", "gap_mrr",
         "source_gap_recall_at_1", "source_gap_recall_at_5", "source_gap_mrr", "status"],
        gap_rows,
    )
    write_csv(
        HERE / "finglish_decomposition.csv",
        ["system_id", "system_display", "register_gap_recall_at_1", "script_gap_recall_at_1",
         "register_gap_recall_at_5", "script_gap_recall_at_5", "register_gap_mrr", "script_gap_mrr", "status"],
        finglish_rows,
    )
    write_csv(
        HERE / "ties.csv",
        ["system_id", "system_display", "queries_with_any_score_tie", "queries_with_top_score_tie",
         "total_tied_groups", "max_tie_group_size", "status"],
        tie_rows,
    )
    write_csv(
        HERE / "per_query_metrics.csv",
        ["system_id", "system_display", "query_id", "need_id", "variant", "query_text", "gold_doc_id",
         "gold_rank", "gold_score", "top1_doc_id", "top1_score", "recall_at_1", "recall_at_5", "rr", "status"],
        per_query_rows,
    )
    write_csv(
        HERE / "rank1_misses.csv",
        ["system_id", "system_display", "query_id", "need_id", "variant", "query_text", "gold_doc_id",
         "gold_rank", "gold_score", "gold_in_top3",
         "top1_doc_id", "top1_score", "top1_title", "top1_text",
         "top2_doc_id", "top2_score", "top2_title", "top2_text",
         "top3_doc_id", "top3_score", "top3_title", "top3_text", "status"],
        miss_rows,
    )

    # ---- Markdown report ----------------------------------------------------
    md = []
    md.append("# Stage 2 exploratory baseline — metrics")
    md.append("")
    md.append(f"**{STATUS}.** This is an exploratory process test on the 5-need / 25-query / 30-passage mini-set. "
              "R1 query validation remains pending, and A1's passage verdicts are only partially recorded from the supplied yes/partial/no table; "
              "nothing here is a benchmark result, a go/no-go signal, or a scaling decision.")
    md.append("")
    md.append(f"- Data snapshot: `stage-1/templates` as-is on {DATE} (all 25 queries `validation_status: pending`; `validation.jsonl` empty; A1 passage verdicts recorded in `corpus_review.jsonl` only as supplied, with unstated schema fields null and decisions pending).")
    md.append("- Metrics: Recall@1, Recall@5, MRR per variant (5 needs per variant), full-corpus ranking, ties broken by score desc then `doc_id` asc.")
    md.append("- Systems: BM25 (Apache Lucene 9.12.0 `BM25Similarity` defaults + `PersianAnalyzer`), `intfloat/multilingual-e5-small`, `Yaldat/Yalda-Embedding`, `BAAI/bge-m3` (dense mode, 512-token cap).")
    md.append("- Prefixes: E5 `query: ` / `passage: `; Yalda saved query prompt (`Instruct: ...\\nQuery:`, no trailing space) and raw documents; BGE-M3 raw; BM25 no prefix.")
    md.append("- No confidence intervals or significance tests are reported in this exploratory run (N=5 needs).")
    md.append("")

    md.append("## 1. Per-variant metrics")
    md.append("")
    md.append(f"**{STATUS}**")
    md.append("")
    md.append("| System | Variant | n needs | Recall@1 | Recall@5 | MRR |")
    md.append("|---|---|---:|---:|---:|---:|")
    for r in per_variant_rows:
        md.append(f"| {md_escape(r['system_display'])} | `{r['variant']}` | {r['n_needs']} | {r['recall_at_1']} | {r['recall_at_5']} | {r['mrr']} |")
    md.append("")

    md.append("## 2. Overall (all 25 queries)")
    md.append("")
    md.append(f"**{STATUS}**")
    md.append("")
    md.append("| System | n queries | Recall@1 | Recall@5 | MRR |")
    md.append("|---|---:|---:|---:|---:|")
    for r in overall_rows:
        md.append(f"| {md_escape(r['system_display'])} | {r['n_queries']} | {r['recall_at_1']} | {r['recall_at_5']} | {r['mrr']} |")
    md.append("")

    md.append("## 3. Gaps per non-formal variant")
    md.append("")
    md.append(f"**{STATUS}**")
    md.append("")
    md.append("Positive = degradation relative to the base. `Gap` is formal-relative (`formal − variant`); `SourceGap` is source-relative (`src(v) − variant`, with `src(finglish)=colloquial`, otherwise `formal`).")
    md.append("")
    md.append("| System | Variant | Source | Gap R@1 | Gap R@5 | Gap MRR | SourceGap R@1 | SourceGap R@5 | SourceGap MRR |")
    md.append("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for r in gap_rows:
        md.append(f"| {md_escape(r['system_display'])} | `{r['variant']}` | `{r['source_form']}` | {r['gap_recall_at_1']} | {r['gap_recall_at_5']} | {r['gap_mrr']} | {r['source_gap_recall_at_1']} | {r['source_gap_recall_at_5']} | {r['source_gap_mrr']} |")
    md.append("")

    md.append("## 4. Finglish decomposition (`Gap = RegisterGap + ScriptGap`)")
    md.append("")
    md.append(f"**{STATUS}**")
    md.append("")
    md.append("| System | RegisterGap R@1 | ScriptGap R@1 | RegisterGap R@5 | ScriptGap R@5 | RegisterGap MRR | ScriptGap MRR |")
    md.append("|---|---:|---:|---:|---:|---:|---:|")
    for r in finglish_rows:
        md.append(f"| {md_escape(r['system_display'])} | {r['register_gap_recall_at_1']} | {r['script_gap_recall_at_1']} | {r['register_gap_recall_at_5']} | {r['script_gap_recall_at_5']} | {r['register_gap_mrr']} | {r['script_gap_mrr']} |")
    md.append("")

    md.append("## 5. Score ties")
    md.append("")
    md.append(f"**{STATUS}**")
    md.append("")
    md.append("| System | Queries with any score tie | Queries with top-score tie | Tied score groups | Max tie group size |")
    md.append("|---|---:|---:|---:|---:|")
    for r in tie_rows:
        md.append(f"| {md_escape(r['system_display'])} | {r['queries_with_any_score_tie']} | {r['queries_with_top_score_tie']} | {r['total_tied_groups']} | {r['max_tie_group_size']} |")
    md.append("")

    md.append("## 6. Rank-1 misses")
    md.append("")
    md.append(f"**{STATUS}**")
    md.append("")
    md.append("| System | Rank-1 misses (of 25) |")
    md.append("|---|---:|")
    for sid, info in misses_by_system.items():
        md.append(f"| {md_escape(info['display'])} | {info['miss_count']} |")
    md.append("")
    md.append("Full query / gold id / top-3 passages for every rank-1 miss are in `rank1_misses.md` and `rank1_misses.csv`.")
    md.append("")

    (HERE / "metrics_per_variant.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # ---- Rank-1 misses Markdown --------------------------------------------
    mm = []
    mm.append("# Stage 2 exploratory baseline — rank-1 misses")
    mm.append("")
    mm.append(f"**{STATUS}.** Every query where the gold passage is not ranked 1 is listed below with the query, gold doc id, gold rank/score, and the top-3 retrieved passages.")
    mm.append("")
    mm.append(f"**{STATUS}**")
    mm.append("")
    mm.append("| System | Rank-1 misses (of 25) |")
    mm.append("|---|---:|")
    for sid, info in misses_by_system.items():
        mm.append(f"| {md_escape(info['display'])} | {info['miss_count']} |")
    mm.append("")
    for sid, info in misses_by_system.items():
        mm.append(f"## {info['display']} — {info['miss_count']} rank-1 miss(es)")
        mm.append("")
        if not info["misses"]:
            mm.append("No rank-1 misses.")
            mm.append("")
            continue
        for i, r in enumerate(info["misses"], start=1):
            mm.append(f"### {sid} miss {i}: `{r['query_id']}` ({r['variant']}, need `{r['need_id']}`)")
            mm.append("")
            mm.append(f"- **Query:** {r['query_text']}")
            mm.append(f"- **Gold doc id:** `{r['gold_doc_id']}` — gold rank **{r['gold_rank']}**, score **{r['gold_score']}** (gold in top-3: {r['gold_in_top3']})")
            mm.append("- **Top-3 passages:**")
            for k in (1, 2, 3):
                mm.append(f"  {k}. `{r[f'top{k}_doc_id']}` (score {r[f'top{k}_score']}) — **{r[f'top{k}_title']}** — {r[f'top{k}_text']}")
            mm.append("")
    (HERE / "rank1_misses.md").write_text("\n".join(mm) + "\n", encoding="utf-8")

    # ---- results.json -------------------------------------------------------
    input_hashes = {}
    for rel in [
        "public/corpus.jsonl", "public/queries.jsonl", "evaluation/needs.jsonl",
        "evaluation/qrels.jsonl", "evaluation/query_metadata.jsonl", "evaluation/splits.json",
        "evaluation/validation.jsonl", "working/corpus_review.jsonl",
    ]:
        p = TEMPLATES / rel
        input_hashes[rel] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}

    results = {
        "status": STATUS,
        "date": DATE,
        "benchmark_snapshot": "stage1-mini-v1 (unfrozen; R1 query validation pending; A1 passage verdicts partial)",
        "human_review_status": "R1 query validation pending; A1 passage verdicts (yes/partial/no) partially recorded; schema acceptance pending",
        "n_needs": len(needs),
        "n_queries": len(queries),
        "n_passages": len(corpus),
        "single_gold_needs": sum(1 for n in needs if len(gold_by_need[n["need_id"]]) == 1),
        "multi_gold_needs": sum(1 for n in needs if len(gold_by_need[n["need_id"]]) > 1),
        "input_hashes": input_hashes,
        "systems": all_results,
    }
    (HERE / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- environment.json ---------------------------------------------------
    env = {
        "status": STATUS,
        "date": DATE,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": __import__("os").cpu_count(),
        "gpu_used": False,
        "note": "CPU-only exploratory run; torch CPU build. GPU (RTX 2060 8 GB) was present but not used.",
    }
    try:
        import importlib.metadata as im
        pkgs = {}
        for name in ["numpy", "scipy", "scikit-learn", "torch", "transformers", "sentence-transformers", "huggingface-hub", "safetensors", "tokenizers"]:
            try:
                pkgs[name] = im.version(name)
            except Exception:
                pkgs[name] = None
        env["packages"] = pkgs
    except Exception as e:
        env["packages_error"] = str(e)
    (HERE / "environment.json").write_text(json.dumps(env, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"wrote metrics tables, rank1_misses.md/csv, results.json, environment.json to {HERE}")


if __name__ == "__main__":
    main()
