# -*- coding: utf-8 -*-
"""Fetch and verify the pinned elektito/finglish files for baseline_rewrite.

Only vendor_manifest.json is committed to the repository. This script reads it,
checks whether each listed file already exists with the expected bytes, SHA-256
and git blob SHA-1, and downloads missing files from their pinned commit URL.
Existing valid files are never rewritten. The manifest itself is never written.

Standard library only. Run from anywhere:

    python -X utf8 stage-2/baseline_rewrite/setup_rewriter.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath

BASE_DIR = Path(__file__).resolve().parent
VENDOR_DIR = BASE_DIR / "vendor" / "elektito-finglish"
MANIFEST_PATH = VENDOR_DIR / "vendor_manifest.json"

EXPECTED_REPOSITORY = "https://github.com/elektito/finglish"
EXPECTED_COMMIT = "b71250293c26ba5401cc156a88b6da340a52ed6b"
EXPECTED_RAW_PREFIX = (
    f"https://raw.githubusercontent.com/elektito/finglish/{EXPECTED_COMMIT}/"
)

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SHA1_RE = re.compile(r"^[0-9a-f]{40}$")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def check_bytes(entry: dict, data: bytes) -> list[str]:
    problems: list[str] = []
    if len(data) != entry["bytes"]:
        problems.append(f"bytes {len(data)} != expected {entry['bytes']}")
    actual_sha256 = sha256_bytes(data)
    if actual_sha256 != entry["sha256"]:
        problems.append(f"sha256 {actual_sha256} != expected {entry['sha256']}")
    actual_blob = git_blob_sha1(data)
    if actual_blob != entry["git_blob_sha1"]:
        problems.append(
            f"git blob sha1 {actual_blob} != expected {entry['git_blob_sha1']}"
        )
    return problems


def load_entries() -> list[dict]:
    """Read and validate the committed manifest, returning safe file entries."""
    manifest_bytes = MANIFEST_PATH.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))

    if manifest.get("repository") != EXPECTED_REPOSITORY:
        raise ValueError(
            f"manifest repository {manifest.get('repository')!r} != {EXPECTED_REPOSITORY!r}"
        )
    if manifest.get("commit") != EXPECTED_COMMIT:
        raise ValueError(
            f"manifest commit {manifest.get('commit')!r} != {EXPECTED_COMMIT!r}"
        )
    if manifest.get("pinned_ref") != EXPECTED_COMMIT:
        raise ValueError(
            f"manifest pinned_ref {manifest.get('pinned_ref')!r} != {EXPECTED_COMMIT!r}"
        )

    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("manifest 'files' must be a non-empty list")

    vendor_root = VENDOR_DIR.resolve()
    entries: list[dict] = []
    seen_paths: set[str] = set()

    for index, raw_entry in enumerate(files):
        if not isinstance(raw_entry, dict):
            raise ValueError(f"files[{index}] must be an object")
        path = raw_entry.get("path")
        if not isinstance(path, str) or not path:
            raise ValueError(f"files[{index}].path must be a non-empty string")
        if "\\" in path or path.startswith("/") or ":" in path:
            raise ValueError(f"unsafe manifest path: {path!r}")
        if path == "vendor_manifest.json" or path in seen_paths:
            raise ValueError(f"duplicate or reserved manifest path: {path!r}")
        posix_path = PurePosixPath(path)
        if posix_path.is_absolute() or any(
            part in ("", ".", "..") for part in path.split("/")
        ):
            raise ValueError(f"unsafe manifest path: {path!r}")

        expected_bytes = raw_entry.get("bytes")
        if type(expected_bytes) is not int or expected_bytes < 0:
            raise ValueError(f"invalid byte count for {path!r}")
        sha256 = raw_entry.get("sha256")
        if not isinstance(sha256, str) or not _SHA256_RE.fullmatch(sha256):
            raise ValueError(f"invalid sha256 for {path!r}")
        blob_sha1 = raw_entry.get("git_blob_sha1")
        if not isinstance(blob_sha1, str) or not _SHA1_RE.fullmatch(blob_sha1):
            raise ValueError(f"invalid git_blob_sha1 for {path!r}")
        source_url = raw_entry.get("source_url")
        expected_url = EXPECTED_RAW_PREFIX + path
        if source_url != expected_url:
            raise ValueError(
                f"source_url for {path!r} is not the pinned raw URL: {source_url!r}"
            )

        target = VENDOR_DIR.joinpath(*posix_path.parts)
        resolved = target.resolve()
        if resolved == vendor_root or not resolved.is_relative_to(vendor_root):
            raise ValueError(f"manifest path escapes vendor directory: {path!r}")

        entry = {
            "path": path,
            "bytes": expected_bytes,
            "sha256": sha256,
            "git_blob_sha1": blob_sha1,
            "source_url": source_url,
            "target": target,
        }
        entries.append(entry)
        seen_paths.add(path)

    license_file = manifest.get("license_file")
    if license_file not in seen_paths:
        raise ValueError(
            f"manifest license_file {license_file!r} is not present in files"
        )
    return entries


def download_pinned(url: str, timeout: float = 60.0) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "persian-retrieval-setup-rewriter/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if getattr(response, "status", 200) != 200:
            raise RuntimeError(f"HTTP {response.status} for {url}")
        return response.read()


def atomic_write(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=target.name + ".", suffix=".part", dir=str(target.parent)
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except BaseException:
        try:
            tmp_path.unlink()
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Fetch and verify the pinned elektito/finglish files listed in "
            "vendor_manifest.json. Missing files are downloaded; existing valid "
            "files are left untouched; the manifest is never modified."
        )
    )
    parser.add_argument(
        "--repair",
        action="store_true",
        help="re-download existing files whose bytes do not match the manifest",
    )
    args = parser.parse_args()

    if not MANIFEST_PATH.is_file():
        print(f"error: missing manifest: {MANIFEST_PATH}", file=sys.stderr)
        return 1

    try:
        manifest_before = MANIFEST_PATH.read_bytes()
        entries = load_entries()
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"error: invalid vendor manifest: {exc}", file=sys.stderr)
        return 1

    pending: list[tuple[dict, str]] = []
    existing_bad: list[tuple[dict, list[str]]] = []

    for entry in entries:
        target: Path = entry["target"]
        if not target.exists():
            pending.append((entry, "missing"))
            continue
        if not target.is_file():
            existing_bad.append((entry, ["path exists but is not a regular file"]))
            continue
        data = target.read_bytes()
        problems = check_bytes(entry, data)
        if problems:
            existing_bad.append((entry, problems))
        else:
            print(
                f"ok       {entry['path']} "
                f"({len(data)} bytes, sha256 and git blob sha1 verified)"
            )

    if existing_bad and not args.repair:
        for entry, problems in existing_bad:
            print(
                f"error: existing file does not match the pinned manifest: "
                f"{entry['path']}: {'; '.join(problems)}",
                file=sys.stderr,
            )
        print(
            "error: refusing to overwrite mismatched files without --repair",
            file=sys.stderr,
        )
        return 1
    if args.repair:
        for entry, problems in existing_bad:
            print(
                f"repair   {entry['path']} ({'; '.join(problems)})",
                flush=True,
            )
            pending.append((entry, "repair"))

    for entry, reason in pending:
        label = "fetch" if reason == "missing" else "repair"
        print(f"{label:<8} {entry['path']} ...", end="", flush=True)
        try:
            data = download_pinned(entry["source_url"])
        except (urllib.error.URLError, RuntimeError, TimeoutError) as exc:
            print(" failed", flush=True)
            print(
                f"error: could not download {entry['source_url']}: {exc}",
                file=sys.stderr,
            )
            return 1
        problems = check_bytes(entry, data)
        if problems:
            print(" FAILED verification", flush=True)
            print(
                f"error: downloaded file does not match the pinned manifest: "
                f"{entry['path']}: {'; '.join(problems)}",
                file=sys.stderr,
            )
            return 1
        atomic_write(entry["target"], data)
        print(
            f" {len(data)} bytes, sha256 and git blob sha1 verified, wrote "
            f"{entry['path']}",
            flush=True,
        )

    manifest_after = MANIFEST_PATH.read_bytes()
    if manifest_after != manifest_before:
        print(
            "error: vendor_manifest.json changed unexpectedly; no manifest writes are allowed",
            file=sys.stderr,
        )
        return 1

    print(
        f"done: {len(entries)} pinned files ready at commit {EXPECTED_COMMIT}; "
        f"vendor_manifest.json sha256={sha256_bytes(manifest_after)} (unchanged)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
