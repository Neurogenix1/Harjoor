# -*- coding: utf-8 -*-
"""Blind Finglish-to-Persian rewriter wrapper: baseline-rewrite-v1.

Uses the pinned `elektito/finglish` package (v1.5.1, commit
b71250293c26ba5401cc156a88b6da340a52ed6b) with its default data and default
per-word parameters (max_word_size=15, cutoff=3). No tuning.

Single declared rewriter:
  * Arabic-script queries are returned unchanged (pass-through).
  * Latin-only queries are transliterated word-by-word with `f2p_word`; the
    highest-confidence candidate in the library's own candidate order is
    selected. Every separator/punctuation span is preserved verbatim.
  * Anything else is a logged failure/fallback, never guessed.

The module never reads query metadata, sibling queries, qrels, or test files.
"""
from __future__ import annotations

import contextlib
import io
import re
import sys
import unicodedata
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENDOR_DIR = BASE_DIR / "vendor" / "elektito-finglish"
VENDOR_COMMIT = "b71250293c26ba5401cc156a88b6da340a52ed6b"
VENDOR_VERSION = "1.5.1"
REWRITER_ID = "elektito-finglish-b7125029-punct-wrapper-v1"
MAX_WORD_SIZE = 15
CUTOFF = 3
TIE_BREAK = "library candidate order (highest confidence; first among equal-confidence candidates as returned by f2p_word)"

_LATIN_WORD_RE = re.compile(r"[A-Za-z]+")
_ARABIC_SCRIPT_RANGES = (
    (0x0600, 0x06FF),
    (0x0750, 0x077F),
    (0x08A0, 0x08FF),
    (0xFB50, 0xFDFF),
    (0xFE70, 0xFEFF),
)


def _load_vendor():
    vendor = str(VENDOR_DIR)
    if vendor not in sys.path:
        sys.path.insert(0, vendor)
    import_log = io.StringIO()
    with contextlib.redirect_stdout(import_log):
        import finglish  # type: ignore
    loaded = Path(finglish.__file__).resolve()
    if VENDOR_DIR.resolve() not in loaded.parents:
        raise RuntimeError(f"finglish was not loaded from the pinned vendor tree: {loaded}")
    if finglish.__version__ != VENDOR_VERSION:
        raise RuntimeError(f"unexpected finglish version: {finglish.__version__}")
    return finglish


_FINGLISH = _load_vendor()


def has_arabic_script_letter(text: str) -> bool:
    """True if text contains any letter in Arabic-script Unicode ranges."""
    for ch in text:
        if not unicodedata.category(ch).startswith("L"):
            continue
        cp = ord(ch)
        if any(lo <= cp <= hi for lo, hi in _ARABIC_SCRIPT_RANGES):
            return True
    return False


def is_latin_only(text: str) -> bool:
    """True if text has at least one ASCII Latin letter and no non-ASCII letters."""
    has_latin = False
    for ch in text:
        if not ch.isalpha():
            continue
        if "A" <= ch <= "Z" or "a" <= ch <= "z":
            has_latin = True
        else:
            return False
    return has_latin


def _has_ascii_letter(text: str) -> bool:
    return any("A" <= ch <= "Z" or "a" <= ch <= "z" for ch in text)


def rewrite_query(text: str) -> dict:
    """Apply the declared single rewriter to one query string (no metadata)."""
    if not isinstance(text, str):
        raise TypeError(f"rewrite_query expects str, got {type(text).__name__}")

    result = {
        "rewriter_id": REWRITER_ID,
        "library_version": VENDOR_VERSION,
        "route": None,
        "status": None,
        "rewritten_text": text,
        "rewriter_changed": False,
        "empty_output": False,
        "failure_reason": None,
        "residual_latin_tokens": [],
        "word_records": [],
    }

    if has_arabic_script_letter(text):
        result["route"] = "passthrough_arabic_script"
        result["status"] = "unchanged_arabic_script"
        return result

    if not is_latin_only(text):
        result["route"] = "unsupported"
        result["status"] = "failure"
        result["failure_reason"] = "unsupported_script_or_empty"
        return result

    result["route"] = "transliterate_latin"
    out = []
    cursor = 0
    word_records = []
    residual = []
    try:
        for match in _LATIN_WORD_RE.finditer(text):
            if match.start() > cursor:
                out.append(text[cursor : match.start()])  # exact separators before the word
            word = match.group(0)
            candidates = _FINGLISH.f2p_word(word, max_word_size=MAX_WORD_SIZE, cutoff=CUTOFF)
            if not candidates:
                result["status"] = "failure"
                result["failure_reason"] = f"no_candidate:{word}"
                result["word_records"] = word_records
                result["empty_output"] = text.strip() == ""
                return result
            chosen, confidence = candidates[0]
            if not chosen:
                result["status"] = "failure"
                result["failure_reason"] = f"empty_candidate:{word}"
                result["word_records"] = word_records
                result["empty_output"] = True
                return result
            out.append(chosen)
            record = {
                "input_word": word,
                "output_word": chosen,
                "confidence": confidence,
                "candidates": [
                    {"word": w, "confidence": c} for w, c in candidates
                ],
                "residual_latin": _has_ascii_letter(chosen),
            }
            word_records.append(record)
            if record["residual_latin"]:
                residual.append(chosen)
            cursor = match.end()
        out.append(text[cursor:])  # exact trailing separators
    except Exception as exc:  # failure policy: log, fallback to normalized input
        result["status"] = "failure"
        result["failure_reason"] = f"exception:{type(exc).__name__}:{exc}"
        result["word_records"] = word_records
        return result

    rewritten = "".join(out)
    result["rewritten_text"] = rewritten
    result["rewriter_changed"] = rewritten != text
    result["empty_output"] = rewritten.strip() == ""
    result["word_records"] = word_records
    result["residual_latin_tokens"] = residual
    if result["empty_output"]:
        result["status"] = "failure"
        result["failure_reason"] = "empty_output"
    else:
        result["status"] = "transliterated" if result["rewriter_changed"] else "unchanged_latin_identical"
    return result
