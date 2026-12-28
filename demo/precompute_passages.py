# -*- coding: utf-8 -*-
"""Precompute the 30 normalized bge-m3 passage vectors for the local demo.

Run from the repository root with the project Python environment:

    python -X utf8 demo/precompute_passages.py

This uses the frozen local snapshot at stage-2/exploratory/models/bge_m3 and
the frozen corpus at stage-1/templates/public/corpus.jsonl. It writes only the
static passage-vector file demo/data/passages_bge_m3.npz.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import numpy as np

DEMO_DIR = Path(__file__).resolve().parent
if str(DEMO_DIR) not in sys.path:
    sys.path.insert(0, str(DEMO_DIR))

import demo_core  # noqa: E402


def main() -> int:
    import torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    docs = demo_core.load_corpus()
    t0 = time.perf_counter()
    model = demo_core.load_bge_m3(device)
    vectors = demo_core.encode_documents(model, docs)
    elapsed = time.perf_counter() - t0

    demo_core.EMBEDDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = demo_core.EMBEDDINGS_PATH.with_name(demo_core.EMBEDDINGS_PATH.stem + ".tmp.npz")
    np.savez_compressed(
        tmp_path,
        embeddings=vectors,
        doc_ids=np.asarray([d["doc_id"] for d in docs]),
        model_id=np.asarray(demo_core.MODEL_ID),
        model_revision=np.asarray(demo_core.MODEL_REVISION),
        max_seq_length=np.asarray(demo_core.MAX_SEQ_LENGTH, dtype=np.int32),
        corpus_sha256=np.asarray(demo_core.corpus_sha256()),
    )
    os.replace(tmp_path, demo_core.EMBEDDINGS_PATH)

    norms = np.linalg.norm(vectors, axis=1)
    print(f"wrote {demo_core.EMBEDDINGS_PATH.relative_to(demo_core.ROOT)}")
    print(f"docs={len(docs)} dim={vectors.shape[1]} dtype={vectors.dtype} norm_min={norms.min():.6f} norm_max={norms.max():.6f}")
    print(f"device={device} wall_seconds={elapsed:.2f} corpus_sha256={demo_core.corpus_sha256()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
