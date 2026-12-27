# -*- coding: utf-8 -*-
"""Fetch pinned model snapshots into stage-2/exploratory/models/ using curl.

UNREVIEWED - process test only. Network workaround: on this machine some
us.aws.cdn.hf.co IPs time out, so curl is pinned (--resolve) to a reachable
CDN IP chosen by a TLS probe and a short speed test. Files are verified
against the Hugging Face tree API (size, LFS sha256, git blob sha1).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import shutil
import socket
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
MODELS_DIR = HERE / "models"
CDN_HOST = "us.aws.cdn.hf.co"
CURL = shutil.which("curl") or "curl.exe"

MODELS = {
    "e5_small": {
        "repo": "intfloat/multilingual-e5-small",
        "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
        "include": [
            "1_Pooling/config.json",
            "config.json",
            "model.safetensors",
            "modules.json",
            "sentence_bert_config.json",
            "sentencepiece.bpe.model",
            "special_tokens_map.json",
            "tokenizer.json",
            "tokenizer_config.json",
        ],
    },
    "yalda": {
        "repo": "Yaldat/Yalda-Embedding",
        "revision": "998d1710853957d4108eff6ebebdc9474d986552",
        "include": [
            "1_Pooling/config.json",
            "config.json",
            "config_sentence_transformers.json",
            "generation_config.json",
            "merges.txt",
            "model.safetensors",
            "modules.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "vocab.json",
        ],
    },
    "bge_m3": {
        "repo": "BAAI/bge-m3",
        "revision": "5617a9f61b028005a4858fdac845db406aefb181",
        "include": [
            "1_Pooling/config.json",
            "config.json",
            "config_sentence_transformers.json",
            "modules.json",
            "pytorch_model.bin",
            "sentence_bert_config.json",
            "sentencepiece.bpe.model",
            "special_tokens_map.json",
            "tokenizer.json",
            "tokenizer_config.json",
        ],
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(path: Path) -> str:
    size = path.stat().st_size
    h = hashlib.sha1()
    h.update(f"blob {size}\0".encode("ascii"))
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_ip(ip: str) -> tuple[str, bool]:
    try:
        s = socket.create_connection((ip, 443), timeout=4)
        ctx = ssl.create_default_context()
        ss = ctx.wrap_socket(s, server_hostname=CDN_HOST)
        ss.close()
        return ip, True
    except Exception:
        return ip, False


def speed_test(ip: str, url: str) -> float:
    cmd = [
        CURL, "-sS", "-L", "-o", "NUL", "--max-time", "20",
        "--resolve", f"{CDN_HOST}:443:{ip}",
        "-r", "0-2097151", "-w", "%{speed_download}", url,
    ]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if p.returncode == 0:
            return float(p.stdout.strip() or 0)
    except Exception:
        pass
    return 0.0


def rank_ips(test_url: str) -> list[str]:
    infos = socket.getaddrinfo(CDN_HOST, 443, type=socket.SOCK_STREAM)
    ips = sorted({i[4][0] for i in infos})
    with concurrent.futures.ThreadPoolExecutor(len(ips)) as ex:
        working = [ip for ip, ok in ex.map(probe_ip, ips) if ok]
    print(f"[ips] {len(working)}/{len(ips)} reachable: {working}", flush=True)
    if not working:
        raise RuntimeError("no reachable CDN IPs")
    with concurrent.futures.ThreadPoolExecutor(len(working)) as ex:
        speeds = list(ex.map(lambda ip: speed_test(ip, test_url), working))
    ranked = [ip for _, ip in sorted(zip(speeds, working), reverse=True)]
    print(f"[ips] speed test (B/s): {dict(zip(working, [int(s) for s in speeds]))}", flush=True)
    print(f"[ips] order: {ranked}", flush=True)
    return ranked


def tree_files(repo: str, revision: str) -> dict[str, dict]:
    url = f"https://huggingface.co/api/models/{repo}/tree/{revision}?recursive=true"
    data = json.load(urllib.request.urlopen(url, timeout=60))
    return {x["path"]: x for x in data if x.get("type") == "file"}


def verify(path: Path, meta: dict) -> bool:
    if not path.exists() or path.stat().st_size != meta["size"]:
        return False
    lfs = meta.get("lfs")
    if lfs:
        return sha256_file(path) == lfs["oid"]
    return git_blob_sha1(path) == meta["oid"]


def download_file(url: str, dest: Path, meta: dict, ips: list[str], max_attempts: int = 20) -> str:
    expected = meta["size"]
    is_lfs = bool(meta.get("lfs"))
    dest.parent.mkdir(parents=True, exist_ok=True)
    if verify(dest, meta):
        return "cached"
    if dest.exists() and dest.stat().st_size > expected:
        dest.unlink()
    last_err = ""
    for attempt in range(max_attempts):
        ip = ips[attempt % len(ips)]
        cmd = [
            CURL, "-sS", "-L", "--fail", "--retry", "0", "-C", "-",
            "--speed-limit", "15000", "--speed-time", "30",
            "--connect-timeout", "15", "--max-time", "5400",
            "--resolve", f"{CDN_HOST}:443:{ip}",
            "-o", str(dest), url,
        ]
        t0 = time.time()
        p = subprocess.run(cmd, capture_output=True, text=True)
        dt = time.time() - t0
        size = dest.stat().st_size if dest.exists() else 0
        if p.returncode == 0 and size == expected:
            if verify(dest, meta):
                return f"downloaded via {ip} in {dt:.1f}s"
            last_err = f"verification failed after download via {ip}"
            dest.unlink(missing_ok=True)
        elif p.returncode == 33 and not is_lfs:
            # Server does not support resume for this small non-LFS file.
            dest.unlink(missing_ok=True)
            last_err = f"curl exit 33 (no resume) via {ip}; restarted"
        else:
            last_err = f"curl exit {p.returncode} via {ip} after {dt:.1f}s, size {size}/{expected}: {p.stderr.strip()[:160]}"
        print(f"  retry {attempt + 1}/{max_attempts} {dest.name}: {last_err}", flush=True)
        time.sleep(2)
    raise RuntimeError(f"failed to download {url}: {last_err}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=list(MODELS.keys()), choices=list(MODELS.keys()))
    args = ap.parse_args()

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = MODELS_DIR / "download_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"models": {}}

    test_url = f"https://huggingface.co/{MODELS['e5_small']['repo']}/resolve/{MODELS['e5_small']['revision']}/model.safetensors"
    ips = rank_ips(test_url)

    for key in args.models:
        cfg = MODELS[key]
        repo, rev = cfg["repo"], cfg["revision"]
        files = tree_files(repo, rev)
        out_dir = MODELS_DIR / key
        out_dir.mkdir(parents=True, exist_ok=True)
        entry = manifest["models"].setdefault(key, {"repo": repo, "revision": rev, "files": {}})
        entry["repo"] = repo
        entry["revision"] = rev
        print(f"\n=== {key}: {repo} @ {rev[:12]} ({len(cfg['include'])} files) ===", flush=True)
        for rel in cfg["include"]:
            if rel not in files:
                raise RuntimeError(f"{repo}@{rev}: missing file {rel}")
            meta = files[rel]
            url = f"https://huggingface.co/{repo}/resolve/{rev}/{rel}"
            dest = out_dir / rel
            t0 = time.time()
            status = download_file(url, dest, meta, ips)
            dt = time.time() - t0
            lfs = meta.get("lfs")
            entry["files"][rel] = {
                "size": meta["size"],
                "sha256": lfs["oid"] if lfs else None,
                "git_oid": None if lfs else meta["oid"],
                "url": url,
                "status": status,
            }
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"  {rel}: {meta['size']} bytes -> {status} ({dt:.1f}s)", flush=True)
        print(f"=== {key} complete ===", flush=True)


if __name__ == "__main__":
    main()
