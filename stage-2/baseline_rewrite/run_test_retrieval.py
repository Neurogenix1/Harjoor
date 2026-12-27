# -*- coding: utf-8 -*-
"""Test-split baseline_rewrite retrieval run (UNREVIEWED, contaminated).

Applies the FROZEN exploratory retrieval configurations (BM25 Lucene 9.12
PersianAnalyzer; multilingual-e5-small; Yalda-Embedding; bge-m3) to the
rewritten test queries produced by run_test.py. The corpus, index/embedding
configuration, prompts, pooling, truncation, dtype and tie-break are identical
to the frozen exploratory baseline; only the query text differs, and only for
the 5 Latin-only Finglish test queries (the 20 Persian-script test queries pass
through verbatim). baseline_rewrite is query-only: corpus documents are neither
rewritten nor normalized in this run, so before/after differs only by the
approved query rewrite.

Reads public/corpus.jsonl, the frozen rewritten-text log and rewrite manifest.
Does NOT read query metadata, needs, qrels, or rankings. Never writes to the
exploratory directory. Run once; no tuning or hand fixes.
"""
from __future__ import annotations

import argparse
import base64
import copy
import gc
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent
TEMPLATES = REPO_ROOT / "stage-1" / "templates"
EXPLORATORY = REPO_ROOT / "stage-2" / "exploratory"
RUN_DIR = BASE_DIR / "runs" / "test_v1"
RUN_ID = "stage2-baseline-rewrite-test-v1"
STATUS = "UNREVIEWED - process test only"
DATE = "2026-12-27"
BENCHMARK_SNAPSHOT = (
    "stage1-mini-v1 (UNREVIEWED snapshot; R1 query validation pending; "
    "A1 passage verdicts partial)"
)
LUCENE_VERSION = "9.12.0"
LUCENE_JARS = [
    {
        "name": f"lucene-core-{LUCENE_VERSION}.jar",
        "sha256": "6c7b774b75cd8f369e246f365a47caa54ae991cae6afa49c7f339e9921ca58a0",
    },
    {
        "name": f"lucene-analysis-common-{LUCENE_VERSION}.jar",
        "sha256": "8c79d8741f711cc6d7501805b03f7b5f505805d09cab1beb95f0be24b6d27655",
    },
]
DENSE_SYSTEMS = {
    "multilingual_e5_small": "e5_small",
    "yalda_embedding": "yalda",
    "bge_m3": "bge_m3",
}
ORDERED_SYSTEMS = [
    "bm25_lucene",
    "multilingual_e5_small",
    "yalda_embedding",
    "bge_m3",
]
SYSTEM_LABELS = {
    "bm25_lucene": "BM25 (Lucene 9.12 PersianAnalyzer)",
    "multilingual_e5_small": "multilingual-e5-small",
    "yalda_embedding": "Yalda-Embedding",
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


def b64(s: str) -> str:
    return base64.b64encode(s.encode("utf-8")).decode("ascii")


def rel_posix(path: Path) -> str:
    return path.resolve().relative_to(REPO_ROOT).as_posix()


def find_java(explicit: str | None) -> Path:
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    if os.environ.get("JAVA_HOME"):
        java_name = "java.exe" if os.name == "nt" else "java"
        candidates.append(Path(os.environ["JAVA_HOME"]) / "bin" / java_name)
    which = shutil.which("java")
    if which:
        candidates.append(Path(which))
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError(
        "java not found; pass --java, set JAVA_HOME, or add java to PATH"
    )


def verify_frozen_inputs() -> dict:
    """Verify corpus/query files still equal the exploratory baseline snapshot."""
    results_path = EXPLORATORY / "results.json"
    results = json.loads(results_path.read_text(encoding="utf-8"))
    expected = results["input_hashes"]
    checks = {
        "public/corpus.jsonl": sha256_file(TEMPLATES / "public" / "corpus.jsonl"),
        "public/queries.jsonl": sha256_file(TEMPLATES / "public" / "queries.jsonl"),
    }
    for rel, actual in checks.items():
        if actual != expected[rel]["sha256"]:
            raise RuntimeError(f"input hash mismatch vs exploratory snapshot for {rel}: {actual} != {expected[rel]['sha256']}")
    return results


def load_rewritten_queries() -> tuple[dict, list[dict]]:
    rm_path = RUN_DIR / "rewrite_manifest.json"
    if not rm_path.exists():
        raise FileNotFoundError(f"missing {rm_path}; run run_test.py first")
    rm = json.loads(rm_path.read_text(encoding="utf-8"))
    log_path = RUN_DIR / "rewritten_text_log.jsonl"
    actual_log_sha = sha256_file(log_path)
    if actual_log_sha != rm["rewrite_component"]["rewritten_text_log_sha256"]:
        raise RuntimeError("rewritten-text log hash does not match rewrite manifest")
    rows = load_jsonl(log_path)
    if len(rows) != 25 or rm["queries_count"] != 25:
        raise RuntimeError(f"expected 25 rewritten test queries, got {len(rows)}")
    if len({r["query_id"] for r in rows}) != 25:
        raise RuntimeError("duplicate query_id in rewritten-text log")
    public = load_jsonl(TEMPLATES / "public" / "queries.jsonl")
    if [r["query_id"] for r in rows] != [q["query_id"] for q in public]:
        raise RuntimeError("rewritten-text log order/IDs do not match public test queries")
    for row, pub in zip(rows, public):
        if row["original_text"] != pub["text"]:
            raise RuntimeError(f"original/query mismatch for {row['query_id']}")
        if row["run_id"] != rm["run_id"]:
            raise RuntimeError(f"run_id mismatch for {row['query_id']}")
    return rm, rows


def base_manifest_update(exp_manifest: dict, rm: dict, system_key: str) -> dict:
    """Start from the frozen exploratory manifest and change only run metadata."""
    manifest = copy.deepcopy(exp_manifest)
    manifest.update(
        {
            "run_id": f"{RUN_ID}__{system_key}",
            "benchmark_version": BENCHMARK_SNAPSHOT,
            "status": STATUS,
            "track": "baseline_rewrite",
            "rewrite_component": copy.deepcopy(rm["rewrite_component"]),
            "normalization_component": copy.deepcopy(rm["normalization_component"]),
            "applies_to": "query",
            "documents_normalized_in_this_run": False,
            "query_text_source": "stage-2/baseline_rewrite/runs/test_v1/rewritten_text_log.jsonl (rewritten_text field)",
            "corpus_file": "stage-1/templates/public/corpus.jsonl",
            "corpus_sha256": sha256_file(TEMPLATES / "public" / "corpus.jsonl"),
            "before_rankings_path": f"stage-2/exploratory/rankings/{system_key}.jsonl",
            "before_rankings_sha256": sha256_file(EXPLORATORY / "rankings" / f"{system_key}.jsonl"),
            "frozen_exploratory_manifest": f"stage-2/exploratory/manifests/{system_key}.json",
            "frozen_exploratory_manifest_sha256": sha256_file(EXPLORATORY / "manifests" / f"{system_key}.json"),
            "retrieval_config_unchanged_vs_exploratory": True,
            "tuned": False,
            "tuning_note": "No tuning after seeing results; frozen exploratory retrieval configuration applied unchanged.",
            "test_queries_already_seen_earlier": True,
            "confirmatory": False,
            "contamination_note": (
                "UNREVIEWED, contaminated process run: the test queries were already seen earlier "
                "during the Stage 2 exploratory baseline, including rankings and rank-1 misses. "
                "This is a separate baseline table, not primary_native, and not a benchmark result."
            ),
            "submission_date": DATE,
        }
    )
    return manifest


def run_bm25(corpus: list[dict], rewritten_rows: list[dict], rm: dict, java_arg: str | None, lucene_dir_arg: str) -> None:
    sys.path.insert(0, str(EXPLORATORY))
    import run_bm25 as exp_bm25  # frozen constants only; main() is not called

    java = find_java(java_arg)
    lucene_dir = Path(lucene_dir_arg)
    for jar in LUCENE_JARS:
        p = lucene_dir / jar["name"]
        if not p.exists():
            raise FileNotFoundError(f"missing {p}")
        actual = sha256_file(p)
        if actual != jar["sha256"]:
            raise RuntimeError(f"sha256 mismatch for {p}: {actual} != {jar['sha256']}")

    classes_dir = EXPLORATORY / "bm25_lucene" / "classes"
    if not (classes_dir / "Bm25Lucene.class").is_file():
        raise FileNotFoundError(
            f"missing {classes_dir / 'Bm25Lucene.class'}; compile "
            "stage-2/exploratory/bm25_lucene/Bm25Lucene.java with javac first"
        )
    classes_cp = os.pathsep.join(
        [str(classes_dir)] + [str(lucene_dir / j["name"]) for j in LUCENE_JARS]
    )

    rankings_dir = RUN_DIR / "rankings"
    man_dir = RUN_DIR / "manifests"
    work_dir = RUN_DIR / "bm25_lucene"
    rankings_dir.mkdir(parents=True, exist_ok=True)
    man_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    print("\n=== BM25 (Lucene 9.12 PersianAnalyzer) ===", flush=True)
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="bm25_rewrite_test_") as td:
        td_path = Path(td)
        docs_tsv = td_path / "docs.tsv"
        queries_tsv = td_path / "queries.tsv"
        docs_tsv.write_text(
            "".join(f"{b64(d['doc_id'])}\t{b64(d['title'])}\t{b64(d['text'])}\n" for d in corpus),
            encoding="utf-8",
        )
        queries_tsv.write_text(
            "".join(f"{b64(q['query_id'])}\t{b64(q['rewritten_text'])}\n" for q in rewritten_rows),
            encoding="utf-8",
        )

        rankings_path = rankings_dir / "bm25_lucene.jsonl"
        tokens_path = work_dir / "tokens.tsv"
        stats_path = work_dir / "stats.json"
        cmd = [
            str(java), "-Dfile.encoding=UTF-8", "-cp", classes_cp, "Bm25Lucene",
            str(docs_tsv), str(queries_tsv), str(rankings_path), str(tokens_path), str(stats_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        elapsed = time.perf_counter() - t0
        if proc.returncode != 0:
            print(proc.stdout)
            print(proc.stderr, file=sys.stderr)
            raise SystemExit(proc.returncode)
        print(proc.stdout.strip(), flush=True)

    if sum(1 for _ in rankings_path.open(encoding="utf-8")) != 25 * len(corpus):
        raise RuntimeError("unexpected BM25 ranking row count")
    java_version = subprocess.run(
        [str(java), "-version"], capture_output=True, text=True, encoding="utf-8"
    ).stderr.strip().splitlines()[0]
    stats = json.loads(stats_path.read_text(encoding="utf-8"))
    if stats["num_docs"] != len(corpus) or stats["num_queries"] != len(rewritten_rows):
        raise RuntimeError("BM25 stats count mismatch")

    exp_manifest = json.loads((EXPLORATORY / "manifests" / "bm25_lucene.json").read_text(encoding="utf-8"))
    manifest = base_manifest_update(exp_manifest, rm, "bm25_lucene")
    manifest["code_sha256"] = {
        "run_test_retrieval.py": sha256_file(Path(__file__).resolve()),
        "exploratory/run_bm25.py": sha256_file(EXPLORATORY / "run_bm25.py"),
        "exploratory/bm25_lucene/Bm25Lucene.java": sha256_file(EXPLORATORY / "bm25_lucene" / "Bm25Lucene.java"),
        "exploratory/bm25_lucene/classes/Bm25Lucene.class": sha256_file(classes_dir / "Bm25Lucene.class"),
    }
    manifest["framework_versions"] = {
        "python": platform.python_version(),
        "java": java_version,
        "lucene": LUCENE_VERSION,
    }
    manifest["rankings_path"] = rel_posix(rankings_path)
    manifest["rankings_sha256"] = sha256_file(rankings_path)
    manifest["bm25"]["per_query_stats_path"] = rel_posix(stats_path)
    manifest["bm25"]["analyzed_tokens_path"] = rel_posix(tokens_path)
    manifest["bm25"]["jars"] = [
        {"name": j["name"], "sha256": sha256_file(lucene_dir / j["name"])} for j in LUCENE_JARS
    ]
    manifest["bm25"]["jdk"] = java_version
    manifest["bm25"]["class_file_sha256"] = sha256_file(classes_dir / "Bm25Lucene.class")
    manifest["wall_clock_seconds"] = round(elapsed, 4)
    manifest["notes"] = (
        "UNREVIEWED baseline_rewrite test process run (contaminated; queries seen before). "
        "Frozen exploratory BM25 config applied unchanged to rewritten test queries. Corpus documents "
        "are raw (baseline_rewrite is query-only; no document normalization in this run). "
        "The 20 Persian-script queries are unchanged by the rewrite; only 5 Finglish queries differ. "
        "No tuning or hand fixes. Separate baseline table, not primary_native."
    )
    (man_dir / "bm25_lucene.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"wrote {rankings_path}; wall={elapsed:.3f}s", flush=True)


def run_dense(system_id: str, corpus: list[dict], rewritten_rows: list[dict], rm: dict) -> None:
    import numpy as np
    import sentence_transformers
    import torch
    import transformers
    import huggingface_hub
    from sentence_transformers import SentenceTransformer

    sys.path.insert(0, str(EXPLORATORY))
    import run_dense as exp_dense  # frozen constants/helpers only; main() is not called

    key = DENSE_SYSTEMS[system_id]
    cfg = exp_dense.MODELS[key]
    exp_manifest = json.loads(
        (EXPLORATORY / "manifests" / f"{system_id}.json").read_text(encoding="utf-8")
    )
    # Frozen-config guards against drift in the exploratory module or manifest.
    if cfg["model_id"] != exp_manifest["model_id"] or cfg["revision"] != exp_manifest["model_revision"]:
        raise RuntimeError(f"model config drift for {system_id}")
    if cfg["query_template"] != exp_manifest["query_template"] or cfg["document_template"] != exp_manifest["document_template"]:
        raise RuntimeError(f"template drift for {system_id}")
    if cfg["query_prefix"] != exp_manifest["query_prefix_literal"] or cfg["document_prefix"] != exp_manifest["document_prefix_literal"]:
        raise RuntimeError(f"prefix drift for {system_id}")
    if exp_manifest["track"] != "primary_native":
        raise RuntimeError(f"unexpected exploratory manifest track for {system_id}")

    rankings_dir = RUN_DIR / "rankings"
    man_dir = RUN_DIR / "manifests"
    rankings_dir.mkdir(parents=True, exist_ok=True)
    man_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n=== {cfg['system_id']} ({cfg['model_id']} @ {cfg['revision'][:12]}) ===", flush=True)
    t0 = time.perf_counter()

    local_dir = EXPLORATORY / "models" / key
    local_weight = local_dir / cfg["weight_file"]
    if not local_weight.exists():
        raise FileNotFoundError(f"frozen local model snapshot missing: {local_weight}")
    weight_path = local_weight
    weight_sha = sha256_file(weight_path)
    weight_bytes = weight_path.stat().st_size
    expected_weight = exp_manifest["weight_file"]
    if weight_sha != expected_weight["sha256"] or weight_bytes != expected_weight["bytes"]:
        raise RuntimeError(f"weight hash/size mismatch vs exploratory manifest for {system_id}")
    model_source = {
        "type": "local_snapshot",
        "path": str(local_dir.relative_to(EXPLORATORY)).replace("\\", "/"),
        "fetched_from": cfg["model_id"],
        "revision": cfg["revision"],
    }
    model = SentenceTransformer(
        str(local_dir), device="cpu", trust_remote_code=False,
        model_kwargs={"dtype": torch.float32},
    )
    model = model.float()
    param_dtypes = sorted({str(p.dtype) for p in model.parameters()})
    float_buffer_dtypes = sorted({str(b.dtype) for b in model.buffers() if b.is_floating_point()})
    if param_dtypes != ["torch.float32"] or any(d != "torch.float32" for d in float_buffer_dtypes):
        raise RuntimeError(f"non-float32 model tensors: params={param_dtypes} buffers={float_buffer_dtypes}")
    if param_dtypes != exp_manifest["parameter_dtypes"]:
        raise RuntimeError(f"parameter dtype drift for {system_id}")

    dl_manifest = EXPLORATORY / "models" / "download_manifest.json"
    if dl_manifest.exists():
        dm = json.loads(dl_manifest.read_text(encoding="utf-8"))
        rec = dm.get("models", {}).get(key, {}).get("files", {}).get(cfg["weight_file"], {})
        expected_sha = rec.get("sha256")
        if expected_sha and expected_sha != weight_sha:
            raise RuntimeError(f"download-manifest weight mismatch for {system_id}")
    print(f"weight: {weight_path.name} {weight_bytes} bytes sha256={weight_sha[:16]}...", flush=True)

    model.max_seq_length = exp_dense.MAX_SEQ_LENGTH
    model.tokenizer.padding_side = cfg["padding_side"]
    saved_prompts = dict(getattr(model, "prompts", {}) or {})
    if cfg["use_prompt_name"]:
        actual = saved_prompts.get(cfg["prompt_name"])
        if actual != cfg["query_prefix"]:
            raise RuntimeError(f"saved prompt mismatch: {actual!r} != {cfg['query_prefix']!r}")
        if saved_prompts.get("document", "") != cfg["document_prefix"]:
            raise RuntimeError(f"saved document prompt mismatch: {saved_prompts.get('document')!r}")

    # Documents: raw frozen corpus, no rewrite and no normalization (query-only run).
    docs = [(d["doc_id"], exp_dense.index_text(d)) for d in corpus]
    doc_texts = [t for _, t in docs]
    query_ids = [q["query_id"] for q in rewritten_rows]
    query_texts = [q["rewritten_text"] for q in rewritten_rows]

    if cfg["use_prompt_name"]:
        query_inputs_effective = [cfg["query_prefix"] + t for t in query_texts]
        doc_inputs_effective = [cfg["document_prefix"] + t for t in doc_texts]
        encode_queries = lambda: model.encode(
            query_texts, prompt_name=cfg["prompt_name"], batch_size=1, show_progress_bar=False,
            normalize_embeddings=True, convert_to_numpy=True,
        )
        encode_docs = lambda: model.encode(
            doc_texts, prompt_name="document", batch_size=16, show_progress_bar=False,
            normalize_embeddings=True, convert_to_numpy=True,
        )
    else:
        query_inputs_effective = [cfg["query_prefix"] + t for t in query_texts]
        doc_inputs_effective = [cfg["document_prefix"] + t for t in doc_texts]
        encode_queries = lambda: model.encode(
            query_inputs_effective, batch_size=1, show_progress_bar=False,
            normalize_embeddings=True, convert_to_numpy=True,
        )
        encode_docs = lambda: model.encode(
            doc_inputs_effective, batch_size=16, show_progress_bar=False,
            normalize_embeddings=True, convert_to_numpy=True,
        )

    q_lens = exp_dense.token_lengths(model.tokenizer, query_inputs_effective)
    d_lens = exp_dense.token_lengths(model.tokenizer, doc_inputs_effective)
    if max(q_lens) > exp_dense.MAX_SEQ_LENGTH or max(d_lens) > exp_dense.MAX_SEQ_LENGTH:
        raise RuntimeError(f"unexpected truncation for {system_id}: max q={max(q_lens)} d={max(d_lens)}")

    t_docs0 = time.perf_counter()
    doc_emb = np.asarray(encode_docs(), dtype=np.float32)
    t_docs = time.perf_counter() - t_docs0
    t_q0 = time.perf_counter()
    query_emb = np.asarray(encode_queries(), dtype=np.float32)
    t_q = time.perf_counter() - t_q0

    if doc_emb.shape[0] != len(docs) or query_emb.shape[0] != len(rewritten_rows):
        raise RuntimeError("embedding count mismatch")
    if not np.all(np.isfinite(doc_emb)) or not np.all(np.isfinite(query_emb)):
        raise RuntimeError("non-finite embedding")

    scores = query_emb @ doc_emb.T
    if not np.all(np.isfinite(scores)):
        raise RuntimeError("non-finite similarity score")

    rankings_path = rankings_dir / f"{system_id}.jsonl"
    doc_ids = [d for d, _ in docs]
    with rankings_path.open("w", encoding="utf-8", newline="\n") as f:
        for qi, qid in enumerate(query_ids):
            row = scores[qi]
            order = sorted(range(len(doc_ids)), key=lambda j: (-float(row[j]), doc_ids[j]))
            for rank, j in enumerate(order, start=1):
                rec = {"query_id": qid, "doc_id": doc_ids[j], "score": float(row[j]), "rank": rank}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    elapsed = time.perf_counter() - t0
    manifest = base_manifest_update(exp_manifest, rm, system_id)
    manifest["model_source"] = model_source
    manifest["weight_file"] = {"name": cfg["weight_file"], "sha256": weight_sha, "bytes": weight_bytes}
    manifest["code_sha256"] = {
        "run_test_retrieval.py": sha256_file(Path(__file__).resolve()),
        "exploratory/run_dense.py": sha256_file(EXPLORATORY / "run_dense.py"),
    }
    manifest["parameter_dtypes"] = param_dtypes
    manifest["floating_buffer_dtypes"] = float_buffer_dtypes
    manifest["saved_prompts"] = saved_prompts
    manifest["framework_versions"] = {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "sentence_transformers": sentence_transformers.__version__,
        "numpy": np.__version__,
        "huggingface_hub": huggingface_hub.__version__,
    }
    manifest["token_length_stats"] = {
        "queries_including_prefix": exp_dense.stats(q_lens),
        "documents_including_prefix": exp_dense.stats(d_lens),
    }
    manifest["truncation_counts_by_variant"] = None
    manifest["truncation_note"] = "Not computed in the retrieval runner (metadata not read); overall max query tokens and doc tokens are below 512, so zero truncation."
    manifest["rankings_path"] = rel_posix(rankings_path)
    manifest["rankings_sha256"] = sha256_file(rankings_path)
    manifest["wall_clock_seconds"] = {
        "total": round(elapsed, 3),
        "encode_documents": round(t_docs, 3),
        "encode_queries": round(t_q, 3),
    }
    manifest["notes"] = (
        "UNREVIEWED baseline_rewrite test process run (contaminated; queries seen before). "
        "Frozen exploratory dense config applied unchanged to rewritten test queries. Corpus documents "
        "are raw (baseline_rewrite is query-only; no document normalization in this run). "
        "The 20 Persian-script queries are unchanged by the rewrite; only 5 Finglish queries differ. "
        "No tuning or hand fixes. Separate baseline table, not primary_native. " + cfg["notes"]
    )
    (man_dir / f"{system_id}.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"wrote {rankings_path}; wall={elapsed:.3f}s (docs={t_docs:.2f}s queries={t_q:.2f}s)", flush=True)
    del model, doc_emb, query_emb, scores
    gc.collect()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--java", default=None)
    ap.add_argument(
        "--lucene-dir",
        default=os.environ.get("LUCENE_DIR"),
        help="directory containing the pinned Lucene 9.12.0 jars (or set LUCENE_DIR)",
    )
    ap.add_argument("--systems", nargs="+", default=ORDERED_SYSTEMS, choices=ORDERED_SYSTEMS)
    args = ap.parse_args()
    if not args.lucene_dir:
        ap.error("--lucene-dir is required (or set LUCENE_DIR)")

    verify_frozen_inputs()
    rm, rewritten_rows = load_rewritten_queries()
    corpus = load_jsonl(TEMPLATES / "public" / "corpus.jsonl")
    if len(corpus) != 30:
        raise RuntimeError(f"expected 30 corpus documents, got {len(corpus)}")

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    for system_id in args.systems:
        if system_id == "bm25_lucene":
            run_bm25(corpus, rewritten_rows, rm, args.java, args.lucene_dir)
        else:
            run_dense(system_id, corpus, rewritten_rows, rm)

    print("\nretrieval systems completed:", ", ".join(args.systems))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
