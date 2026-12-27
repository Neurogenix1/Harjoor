# -*- coding: utf-8 -*-
"""Exploratory dense baseline runs: multilingual-e5-small, Yalda, bge-m3.

UNREVIEWED - process test only. Retrieval reads only public/corpus.jsonl and
public/queries.jsonl. query_metadata.jsonl is joined only after rankings are
written, for truncation reporting by variant.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATES = ROOT / "stage-1" / "templates"
MODELS_DIR = HERE / "models"
STATUS = "UNREVIEWED - process test only"
DATE = "2026-12-26"
MAX_SEQ_LENGTH = 512

MODELS = {
    "e5_small": {
        "system_id": "multilingual_e5_small",
        "model_id": "intfloat/multilingual-e5-small",
        "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
        "weight_file": "model.safetensors",
        "license": "MIT",
        "pooling": "mean",
        "similarity": "cosine",
        "query_prefix": "query: ",
        "document_prefix": "passage: ",
        "prompt_name": None,
        "use_prompt_name": False,
        "native_max_seq_length": 512,
        "padding_side": "right",
        "query_template": "query: {text}",
        "document_template": "passage: {index_text}",
        "notes": "Required E5 prefixes applied: 'query: ' (trailing space) and 'passage: ' (trailing space).",
    },
    "yalda": {
        "system_id": "yalda_embedding",
        "model_id": "Yaldat/Yalda-Embedding",
        "revision": "998d1710853957d4108eff6ebebdc9474d986552",
        "weight_file": "model.safetensors",
        "license": "Apache-2.0",
        "pooling": "last_token",
        "similarity": "cosine",
        "query_prefix": "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:",
        "document_prefix": "",
        "prompt_name": "query",
        "use_prompt_name": True,
        "native_max_seq_length": 512,
        "padding_side": "left",
        "query_template": "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:{text}",
        "document_template": "{index_text}",
        "notes": (
            "Saved query prompt selected via prompt_name='query' (no trailing space; query text follows 'Query:' directly). "
            "Saved document prompt is '' (raw passage). padding_side='left', max_seq_length=512, normalize_embeddings=True. "
            "The model config declares torch_dtype=bfloat16; this run passes model_kwargs={'dtype': torch.float32}, "
            "casts with model.float(), and asserts all parameters are float32 so the frozen float32 spec is honoured."
        ),
    },
    "bge_m3": {
        "system_id": "bge_m3",
        "model_id": "BAAI/bge-m3",
        "revision": "5617a9f61b028005a4858fdac845db406aefb181",
        "weight_file": "pytorch_model.bin",
        "license": "MIT",
        "pooling": "cls",
        "similarity": "cosine",
        "query_prefix": "",
        "document_prefix": "",
        "prompt_name": None,
        "use_prompt_name": False,
        "native_max_seq_length": 8192,
        "padding_side": "right",
        "query_template": "{text}",
        "document_template": "{index_text}",
        "notes": (
            "No query instruction/prefix required; raw query and raw passage. Dense CLS-pooled normalized embeddings. "
            "Native max is 8192 tokens; capped at 512 tokens for this exploratory run (spec §6.3 proposed default)."
        ),
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def index_text(doc: dict) -> str:
    title = doc.get("title") or ""
    text = doc["text"]
    return f"{title}\n{text}" if title else text


def token_lengths(tokenizer, texts: list[str]) -> list[int]:
    enc = tokenizer(texts, truncation=False, padding=False, add_special_tokens=True, return_length=True)
    return [int(x) for x in enc["length"]]


def stats(values: list[int]) -> dict:
    if not values:
        return {"count": 0}
    s = sorted(values)
    n = len(s)
    p95 = s[min(n - 1, int(round(0.95 * (n - 1))))]
    return {
        "count": n,
        "min": s[0],
        "mean": round(sum(s) / n, 3),
        "p95": p95,
        "max": s[-1],
    }


def run_model(key: str, cfg: dict, corpus: list[dict], queries: list[dict], metadata: list[dict]) -> None:
    import numpy as np
    import sentence_transformers
    import torch
    import transformers
    import huggingface_hub
    from huggingface_hub import hf_hub_download
    from sentence_transformers import SentenceTransformer

    out_dir = HERE / "rankings"
    man_dir = HERE / "manifests"
    out_dir.mkdir(parents=True, exist_ok=True)
    man_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n=== {cfg['system_id']} ({cfg['model_id']} @ {cfg['revision'][:12]}) ===", flush=True)
    t0 = time.perf_counter()

    # Prefer a verified local snapshot fetched from the pinned revision; otherwise
    # fall back to the Hugging Face cache at the pinned revision.
    local_dir = MODELS_DIR / key
    local_weight = local_dir / cfg["weight_file"]
    if local_weight.exists():
        weight_path = local_weight
        weight_sha = sha256_file(weight_path)
        weight_bytes = weight_path.stat().st_size
        model_source = {
            "type": "local_snapshot",
            "path": str(local_dir.relative_to(HERE)).replace("\\", "/"),
            "fetched_from": cfg["model_id"],
            "revision": cfg["revision"],
        }
        model = SentenceTransformer(
            str(local_dir), device="cpu", trust_remote_code=False,
            model_kwargs={"dtype": torch.float32},
        )
    else:
        weight_path = Path(hf_hub_download(repo_id=cfg["model_id"], filename=cfg["weight_file"], revision=cfg["revision"]))
        weight_sha = sha256_file(weight_path)
        weight_bytes = weight_path.stat().st_size
        model_source = {
            "type": "hf_hub_cache",
            "path": str(weight_path),
            "fetched_from": cfg["model_id"],
            "revision": cfg["revision"],
        }
        model = SentenceTransformer(
            cfg["model_id"], revision=cfg["revision"], device="cpu", trust_remote_code=False,
            model_kwargs={"dtype": torch.float32},
        )

    # Enforce the frozen float32 run dtype even when a model config declares
    # bfloat16 (Yalda's config does), then verify actual parameter/buffer dtypes.
    model = model.float()
    param_dtypes = sorted({str(p.dtype) for p in model.parameters()})
    float_buffer_dtypes = sorted({str(b.dtype) for b in model.buffers() if b.is_floating_point()})
    if param_dtypes != ["torch.float32"] or any(d != "torch.float32" for d in float_buffer_dtypes):
        raise RuntimeError(f"non-float32 model tensors: params={param_dtypes} buffers={float_buffer_dtypes}")
    print(f"weight: {weight_path.name} {weight_bytes} bytes sha256={weight_sha[:16]}...", flush=True)
    print(f"dtypes verified: params={param_dtypes} floating_buffers={float_buffer_dtypes}", flush=True)

    dl_manifest = MODELS_DIR / "download_manifest.json"
    if dl_manifest.exists():
        dm = json.loads(dl_manifest.read_text(encoding="utf-8"))
        rec = dm.get("models", {}).get(key, {}).get("files", {}).get(cfg["weight_file"], {})
        expected_sha = rec.get("sha256")
        if expected_sha and expected_sha != weight_sha:
            raise RuntimeError(f"weight sha256 mismatch: {weight_sha} != {expected_sha}")

    model.max_seq_length = MAX_SEQ_LENGTH
    model.tokenizer.padding_side = cfg["padding_side"]

    # Verify saved prompts for Yalda against the frozen literal.
    saved_prompts = dict(getattr(model, "prompts", {}) or {})
    if cfg["use_prompt_name"]:
        actual = saved_prompts.get(cfg["prompt_name"])
        if actual != cfg["query_prefix"]:
            raise RuntimeError(f"saved prompt mismatch: {actual!r} != {cfg['query_prefix']!r}")
        if saved_prompts.get("document", "") != cfg["document_prefix"]:
            raise RuntimeError(f"saved document prompt mismatch: {saved_prompts.get('document')!r}")

    docs = [(d["doc_id"], index_text(d)) for d in corpus]
    doc_texts = [t for _, t in docs]
    query_ids = [q["query_id"] for q in queries]
    query_texts = [q["text"] for q in queries]

    # Build exact model inputs.
    if cfg["use_prompt_name"]:
        # Yalda: pass raw text with prompt_name; effective input is prefix + text.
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

    # Token lengths before truncation (including prefix/prompt tokens).
    q_lens = token_lengths(model.tokenizer, query_inputs_effective)
    d_lens = token_lengths(model.tokenizer, doc_inputs_effective)

    t_docs0 = time.perf_counter()
    doc_emb = np.asarray(encode_docs(), dtype=np.float32)
    t_docs = time.perf_counter() - t_docs0
    t_q0 = time.perf_counter()
    query_emb = np.asarray(encode_queries(), dtype=np.float32)
    t_q = time.perf_counter() - t_q0

    if doc_emb.shape[0] != len(docs) or query_emb.shape[0] != len(queries):
        raise RuntimeError("embedding count mismatch")
    if not np.all(np.isfinite(doc_emb)) or not np.all(np.isfinite(query_emb)):
        raise RuntimeError("non-finite embedding")

    # Cosine similarity = dot product of L2-normalized embeddings.
    scores = query_emb @ doc_emb.T
    if not np.all(np.isfinite(scores)):
        raise RuntimeError("non-finite similarity score")

    rankings_path = out_dir / f"{cfg['system_id']}.jsonl"
    doc_ids = [d for d, _ in docs]
    with rankings_path.open("w", encoding="utf-8", newline="\n") as f:
        for qi, qid in enumerate(query_ids):
            row = scores[qi]
            order = sorted(range(len(doc_ids)), key=lambda j: (-float(row[j]), doc_ids[j]))
            for rank, j in enumerate(order, start=1):
                rec = {"query_id": qid, "doc_id": doc_ids[j], "score": float(row[j]), "rank": rank}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # Reporting-only join with metadata for truncation counts by variant.
    variant_by_qid = {m["query_id"]: m["variant"] for m in metadata}
    by_variant = {}
    for qid, ln in zip(query_ids, q_lens):
        v = variant_by_qid[qid]
        by_variant.setdefault(v, []).append(ln)
    trunc_by_variant = {
        v: {"count": len(vals), "truncated_over_512": sum(1 for x in vals if x > MAX_SEQ_LENGTH), "max_tokens": max(vals)}
        for v, vals in sorted(by_variant.items())
    }

    elapsed = time.perf_counter() - t0
    manifest = {
        "run_id": f"exploratory-{cfg['system_id'].replace('_', '-')}-20261226",
        "benchmark_version": "stage1-mini-v1 (UNREVIEWED snapshot; R1 query validation pending; A1 passage verdicts partial)",
        "status": STATUS,
        "system_id": cfg["system_id"],
        "system_family": "dense",
        "tier": "off_the_shelf",
        "track": "primary_native",
        "model_id": cfg["model_id"],
        "model_revision": cfg["revision"],
        "model_source": model_source,
        "weight_file": {"name": cfg["weight_file"], "sha256": weight_sha, "bytes": weight_bytes},
        "tokenizer_id": cfg["model_id"],
        "tokenizer_revision": cfg["revision"],
        "code_commit": None,
        "code_sha256": {"run_dense.py": sha256_file(Path(__file__))},
        "license": cfg["license"],
        "pooling": cfg["pooling"],
        "similarity": cfg["similarity"],
        "query_template": cfg["query_template"],
        "document_template": cfg["document_template"],
        "query_prefix_literal": cfg["query_prefix"],
        "document_prefix_literal": cfg["document_prefix"],
        "prompt_name": cfg["prompt_name"],
        "saved_prompts": saved_prompts,
        "rewrite_component": {
            "type": "none", "version": None, "applies_to": "none",
            "rules_or_lexicon_sha256": None, "model_id": None, "model_revision": None,
            "prompt_template": None, "temperature": None, "seed": None, "rewritten_text_log": None,
        },
        "max_query_tokens": MAX_SEQ_LENGTH,
        "max_document_tokens": MAX_SEQ_LENGTH,
        "native_max_seq_length": cfg["native_max_seq_length"],
        "truncation_side": "right",
        "dtype": "float32",
        "parameter_dtypes": param_dtypes,
        "floating_buffer_dtypes": float_buffer_dtypes,
        "batch_size_query": 1,
        "batch_size_document": 16,
        "padding_side": cfg["padding_side"],
        "framework_versions": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "sentence_transformers": sentence_transformers.__version__,
            "numpy": np.__version__,
            "huggingface_hub": huggingface_hub.__version__,
        },
        "hardware": {
            "gpu": "not used (CPU-only run; torch CPU build)",
            "cpu": platform.processor() or platform.machine(),
            "cpu_count": os.cpu_count(),
            "vram_gb": None,
            "driver": None,
            "cuda": None,
        },
        "index": {
            "type": "exact",
            "params": {"method": "exhaustive cosine similarity over L2-normalized embeddings", "num_docs": len(docs)},
            "verified_ann_recall_at_5": None,
        },
        "token_length_stats": {
            "queries_including_prefix": stats(q_lens),
            "documents_including_prefix": stats(d_lens),
        },
        "truncation_counts_by_variant": trunc_by_variant,
        "tie_break": "score desc, doc_id asc",
        "query_independence_attestation": True,
        "submission_date": DATE,
        "wall_clock_seconds": {"total": round(elapsed, 3), "encode_documents": round(t_docs, 3), "encode_queries": round(t_q, 3)},
        "notes": (
            "Exploratory process test only; mini-set is unreviewed. R1 query validation is pending, and A1's passage verdicts are only partially recorded from the supplied yes/partial/no table (schema acceptance pending). "
            + cfg["notes"]
        ),
    }
    (man_dir / f"{cfg['system_id']}.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {rankings_path} ({len(query_ids) * len(doc_ids)} rows)", flush=True)
    print(f"wrote {man_dir / (cfg['system_id'] + '.json')}", flush=True)
    print(f"timing: docs={t_docs:.2f}s queries={t_q:.2f}s total={elapsed:.2f}s", flush=True)
    print(f"query token lengths: {stats(q_lens)}; doc token lengths: {stats(d_lens)}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=list(MODELS.keys()), choices=list(MODELS.keys()))
    args = ap.parse_args()

    corpus = load_jsonl(TEMPLATES / "public" / "corpus.jsonl")
    queries = load_jsonl(TEMPLATES / "public" / "queries.jsonl")
    metadata = load_jsonl(TEMPLATES / "evaluation" / "query_metadata.jsonl")

    for key in args.models:
        run_model(key, MODELS[key], corpus, queries, metadata)


if __name__ == "__main__":
    main()
