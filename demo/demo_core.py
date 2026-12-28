# -*- coding: utf-8 -*-
"""Shared local demo logic for the Harjoor preliminary retrieval demo.

Frozen demo configuration:
- corpus: stage-1/templates/public/corpus.jsonl (30 synthetic passages)
- model: BAAI/bge-m3 @ 5617a9f61b028005a4858fdac845db406aefb181
- pooling: CLS-pooled, L2-normalized embeddings; cosine similarity (dot product)
- max_seq_length: 512, padding_side: right, float32, no prefixes
- before query: raw query
- after query: baseline_norm.normalize_text -> frozen rewriter.rewrite_query
- top-3 tie-break: score desc, doc_id asc

This module never writes query text, rewritten text, or results to disk and
never prints them. Passage vectors are precomputed offline by
`precompute_passages.py`; only a single query is encoded at request time.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

DEMO_DIR = Path(__file__).resolve().parent
ROOT = DEMO_DIR.parent
CORPUS_PATH = ROOT / "stage-1" / "templates" / "public" / "corpus.jsonl"
MODEL_DIR = ROOT / "stage-2" / "exploratory" / "models" / "bge_m3"
EMBEDDINGS_PATH = DEMO_DIR / "data" / "passages_bge_m3.npz"
BASELINE_REWRITE_DIR = ROOT / "stage-2" / "baseline_rewrite"

MODEL_ID = "BAAI/bge-m3"
MODEL_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
MAX_SEQ_LENGTH = 512
EMBEDDING_DIM = 1024
TOP_K = 3
EXPECTED_CORPUS_SIZE = 30

# Import the frozen transform code without modifying it.
if str(BASELINE_REWRITE_DIR) not in sys.path:
    sys.path.insert(0, str(BASELINE_REWRITE_DIR))
import baseline_norm  # noqa: E402
import rewriter  # noqa: E402


def corpus_sha256() -> str:
    return hashlib.sha256(CORPUS_PATH.read_bytes()).hexdigest()


def load_corpus() -> list[dict]:
    docs: list[dict] = []
    for line in CORPUS_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            docs.append(json.loads(line))
    if len(docs) != EXPECTED_CORPUS_SIZE:
        raise RuntimeError(f"expected {EXPECTED_CORPUS_SIZE} synthetic passages, found {len(docs)}")
    for doc in docs:
        if doc.get("is_synthetic") is not True or doc.get("license") != "CC0-1.0":
            raise RuntimeError("demo corpus is expected to be synthetic CC0-1.0 passages only")
        if not isinstance(doc.get("doc_id"), str) or not isinstance(doc.get("text"), str):
            raise RuntimeError("malformed corpus row")
    return docs


def index_text(doc: dict) -> str:
    """Frozen bge-m3 document input: title + newline + text (raw, no rewrite)."""
    title = doc.get("title") or ""
    text = doc["text"]
    return f"{title}\n{text}" if title else text


def rewrite_pipeline(raw_query: str) -> dict:
    """Apply the frozen query-only pipeline to one query and return its result."""
    normalized = baseline_norm.normalize_text(raw_query)
    result = rewriter.rewrite_query(normalized)
    return {
        "raw_query": raw_query,
        "normalized_text": normalized,
        "rewritten_text": result["rewritten_text"],
        "route": result["route"],
        "status": result["status"],
        "rewriter_changed": bool(result["rewriter_changed"]),
        "failure_reason": result["failure_reason"],
        "residual_latin_tokens": list(result["residual_latin_tokens"]),
        "empty_output": bool(result["empty_output"]),
    }


def import_ml():
    """Import heavy ML dependencies only when a model is actually needed."""
    import torch
    from sentence_transformers import SentenceTransformer

    return torch, SentenceTransformer


def load_bge_m3(device: str):
    """Load the frozen local bge-m3 snapshot, or the pinned Hub revision if absent."""
    torch, SentenceTransformer = import_ml()
    local_weight = MODEL_DIR / "pytorch_model.bin"
    common = {
        "device": device,
        "trust_remote_code": False,
        "model_kwargs": {"dtype": torch.float32},
    }
    if local_weight.is_file():
        model = SentenceTransformer(str(MODEL_DIR), **common)
    else:
        model = SentenceTransformer(MODEL_ID, revision=MODEL_REVISION, **common)
    model = model.float()
    model.max_seq_length = MAX_SEQ_LENGTH
    model.tokenizer.padding_side = "right"
    return model


def encode_documents(model, docs: list[dict]) -> np.ndarray:
    """Precompute normalized passage vectors exactly as the frozen runner does."""
    doc_texts = [index_text(d) for d in docs]
    vectors = model.encode(
        doc_texts,
        batch_size=16,
        show_progress_bar=False,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    vectors = np.asarray(vectors, dtype=np.float32)
    if vectors.shape != (len(docs), EMBEDDING_DIM):
        raise RuntimeError(f"unexpected passage embedding shape: {vectors.shape}")
    if not np.all(np.isfinite(vectors)):
        raise RuntimeError("non-finite passage embedding")
    return vectors


def encode_query(model, text: str) -> np.ndarray:
    """Encode a single raw or rewritten query; no prefixes, normalized float32."""
    vector = model.encode(
        [text],
        batch_size=1,
        show_progress_bar=False,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    vector = np.asarray(vector, dtype=np.float32)
    if vector.shape != (1, EMBEDDING_DIM) or not np.all(np.isfinite(vector)):
        raise RuntimeError("invalid query embedding")
    return vector[0]


def load_passage_embeddings(docs: list[dict]) -> np.ndarray:
    if not EMBEDDINGS_PATH.is_file():
        raise RuntimeError(
            "precomputed passage embeddings are missing; run demo/precompute_passages.py"
        )
    data = np.load(EMBEDDINGS_PATH, allow_pickle=False)
    embeddings = np.asarray(data["embeddings"], dtype=np.float32)
    doc_ids = [str(x) for x in data["doc_ids"].tolist()]
    expected_ids = [d["doc_id"] for d in docs]
    if doc_ids != expected_ids:
        raise RuntimeError("precomputed passage embeddings do not match the frozen corpus order")
    if str(data["model_id"]) != MODEL_ID or str(data["model_revision"]) != MODEL_REVISION:
        raise RuntimeError("precomputed passage embeddings were built for a different model revision")
    if str(data["corpus_sha256"]) != corpus_sha256():
        raise RuntimeError("precomputed passage embeddings do not match the frozen corpus bytes")
    if embeddings.shape != (len(docs), EMBEDDING_DIM) or not np.all(np.isfinite(embeddings)):
        raise RuntimeError("invalid precomputed passage embeddings")
    norms = np.linalg.norm(embeddings, axis=1)
    if not np.allclose(norms, 1.0, atol=1e-4):
        raise RuntimeError("precomputed passage embeddings are not L2-normalized")
    return embeddings


def top_k(query_vector: np.ndarray, passage_embeddings: np.ndarray, docs: list[dict], k: int = TOP_K) -> list[dict]:
    """Exact cosine top-k with the frozen tie-break: score desc, doc_id asc."""
    scores = np.asarray(query_vector, dtype=np.float32) @ passage_embeddings.T
    if not np.all(np.isfinite(scores)):
        raise RuntimeError("non-finite similarity score")
    order = sorted(
        range(len(docs)),
        key=lambda j: (-float(scores[j]), docs[j]["doc_id"]),
    )[:k]
    results = []
    for rank, j in enumerate(order, start=1):
        doc = docs[j]
        results.append(
            {
                "rank": rank,
                "doc_id": doc["doc_id"],
                "title": doc.get("title") or "",
                "text": doc["text"],
                "score": float(scores[j]),
            }
        )
    return results
