# -*- coding: utf-8 -*-
"""Exploratory BM25 run: Apache Lucene 9.12.0 BM25Similarity + PersianAnalyzer.

UNREVIEWED - process test only. Reads only public/corpus.jsonl and
public/queries.jsonl for retrieval; evaluation files are not read here.
"""
from __future__ import annotations

import argparse
import base64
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATES = ROOT / "stage-1" / "templates"
STATUS = "UNREVIEWED - process test only"
DATE = "2026-12-26"

LUCENE_VERSION = "9.12.0"
LUCENE_JARS = [
    {
        "name": f"lucene-core-{LUCENE_VERSION}.jar",
        "url": f"https://repo1.maven.org/maven2/org/apache/lucene/lucene-core/{LUCENE_VERSION}/lucene-core-{LUCENE_VERSION}.jar",
        "sha256": "6c7b774b75cd8f369e246f365a47caa54ae991cae6afa49c7f339e9921ca58a0",
    },
    {
        "name": f"lucene-analysis-common-{LUCENE_VERSION}.jar",
        "url": f"https://repo1.maven.org/maven2/org/apache/lucene/lucene-analysis-common/{LUCENE_VERSION}/lucene-analysis-common-{LUCENE_VERSION}.jar",
        "sha256": "8c79d8741f711cc6d7501805b03f7b5f505805d09cab1beb95f0be24b6d27655",
    },
]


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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--java", default=None)
    ap.add_argument(
        "--lucene-dir",
        default=os.environ.get("LUCENE_DIR"),
        help="directory containing the pinned Lucene 9.12.0 jars (or set LUCENE_DIR)",
    )
    args = ap.parse_args()
    if not args.lucene_dir:
        ap.error("--lucene-dir is required (or set LUCENE_DIR)")

    java = find_java(args.java)
    lucene_dir = Path(args.lucene_dir)
    for jar in LUCENE_JARS:
        p = lucene_dir / jar["name"]
        if not p.exists():
            raise FileNotFoundError(f"missing {p}; download from {jar['url']}")
        actual = sha256_file(p)
        if actual != jar["sha256"]:
            raise RuntimeError(f"sha256 mismatch for {p}: {actual} != {jar['sha256']}")

    corpus = load_jsonl(TEMPLATES / "public" / "corpus.jsonl")
    queries = load_jsonl(TEMPLATES / "public" / "queries.jsonl")

    out_dir = HERE / "rankings"
    man_dir = HERE / "manifests"
    work_dir = HERE / "bm25_lucene"
    out_dir.mkdir(parents=True, exist_ok=True)
    man_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="bm25_lucene_") as td:
        td_path = Path(td)
        docs_tsv = td_path / "docs.tsv"
        queries_tsv = td_path / "queries.tsv"
        docs_tsv.write_text(
            "".join(f"{b64(d['doc_id'])}\t{b64(d['title'])}\t{b64(d['text'])}\n" for d in corpus),
            encoding="utf-8",
        )
        queries_tsv.write_text(
            "".join(f"{b64(q['query_id'])}\t{b64(q['text'])}\n" for q in queries),
            encoding="utf-8",
        )

        rankings_path = out_dir / "bm25_lucene.jsonl"
        tokens_path = work_dir / "tokens.tsv"
        stats_path = work_dir / "stats.json"
        classes_dir = work_dir / "classes"
        if not (classes_dir / "Bm25Lucene.class").is_file():
            raise FileNotFoundError(
                f"missing {classes_dir / 'Bm25Lucene.class'}; compile "
                "stage-2/exploratory/bm25_lucene/Bm25Lucene.java with javac first"
            )
        cp = os.pathsep.join([str(classes_dir)] + [str(lucene_dir / j["name"]) for j in LUCENE_JARS])
        cmd = [
            str(java), "-Dfile.encoding=UTF-8", "-cp", cp, "Bm25Lucene",
            str(docs_tsv), str(queries_tsv), str(rankings_path), str(tokens_path), str(stats_path),
        ]
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        elapsed = time.perf_counter() - t0
        if proc.returncode != 0:
            print(proc.stdout)
            print(proc.stderr, file=sys.stderr)
            raise SystemExit(proc.returncode)
        print(proc.stdout.strip())

    java_version = subprocess.run([str(java), "-version"], capture_output=True, text=True, encoding="utf-8").stderr.strip().splitlines()[0]
    stats = json.loads(stats_path.read_text(encoding="utf-8"))

    manifest = {
        "run_id": "exploratory-bm25-lucene912-persian-20261226",
        "benchmark_version": "stage1-mini-v1 (UNREVIEWED snapshot; human review pending)",
        "status": STATUS,
        "system_id": "bm25_lucene912_persian",
        "system_family": "bm25",
        "tier": "off_the_shelf",
        "track": "primary_native",
        "model_id": None,
        "model_revision": None,
        "weight_file": None,
        "tokenizer_id": "org.apache.lucene.analysis.fa.PersianAnalyzer (Lucene 9.12.0)",
        "tokenizer_revision": LUCENE_VERSION,
        "code_commit": None,
        "code_sha256": {
            "run_bm25.py": sha256_file(Path(__file__)),
            "Bm25Lucene.java": sha256_file(work_dir / "Bm25Lucene.java"),
        },
        "license": "Apache-2.0 (Apache Lucene 9.12.0)",
        "pooling": None,
        "similarity": "bm25",
        "query_template": "{text}",
        "document_template": "{index_text}",
        "prompt_name": None,
        "rewrite_component": {
            "type": "none", "version": None, "applies_to": "none",
            "rules_or_lexicon_sha256": None, "model_id": None, "model_revision": None,
            "prompt_template": None, "temperature": None, "seed": None, "rewritten_text_log": None,
        },
        "max_query_tokens": None,
        "max_document_tokens": None,
        "truncation_side": None,
        "dtype": None,
        "batch_size_query": 1,
        "batch_size_document": None,
        "framework_versions": {
            "python": platform.python_version(),
            "java": java_version,
            "lucene": LUCENE_VERSION,
        },
        "hardware": {
            "gpu": "not used (CPU-only run)",
            "cpu": platform.processor() or platform.machine(),
            "cpu_count": os.cpu_count(),
            "vram_gb": None,
            "driver": None,
            "cuda": None,
        },
        "index": {
            "type": "exact",
            "params": {
                "directory": "ByteBuffersDirectory (in-memory)",
                "field": "contents",
                "index_text": "title + '\\n' + text when title non-empty, else text",
                "field_weights": "none (single field)",
                "num_docs": stats["num_docs"],
            },
            "verified_ann_recall_at_5": None,
        },
        "bm25": {
            "implementation": "Apache Lucene 9.12.0",
            "similarity_class": "org.apache.lucene.search.similarities.BM25Similarity",
            "k1": 1.2,
            "b": 0.75,
            "discount_overlaps": True,
            "analyzer_class": "org.apache.lucene.analysis.fa.PersianAnalyzer",
            "analyzer_chain": [
                "PersianCharFilter (ZWNJ -> space)",
                "StandardTokenizer",
                "DecimalDigitFilter",
                "ArabicNormalizationFilter",
                "PersianNormalizationFilter",
                "LowerCaseFilter",
                "PersianStopFilter (default stopword set)",
            ],
            "stopword_set": "PersianAnalyzer.getDefaultStopSet()",
            "query_builder": "org.apache.lucene.util.QueryBuilder.createBooleanQuery('contents', text); default SHOULD operator",
            "jars": LUCENE_JARS,
            "jdk": java_version,
            "per_query_stats_path": "bm25_lucene/stats.json",
            "analyzed_tokens_path": "bm25_lucene/tokens.tsv",
        },
        "tie_break": "score desc, doc_id asc",
        "query_independence_attestation": True,
        "submission_date": DATE,
        "wall_clock_seconds": round(elapsed, 4),
        "notes": (
            "Exploratory process test only; mini-set is unreviewed and human validation/corpus review are pending. "
            "BM25 scores are Lucene float scores; non-matching docs receive 0.0. "
            "No benchmark-side normalization, spell correction, transliteration, or query expansion is applied."
        ),
    }
    (man_dir / "bm25_lucene.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {rankings_path} ({sum(1 for _ in rankings_path.open(encoding='utf-8'))} rows)")
    print(f"wrote {man_dir / 'bm25_lucene.json'}")
    print(f"wall clock: {elapsed:.3f}s")


if __name__ == "__main__":
    main()
