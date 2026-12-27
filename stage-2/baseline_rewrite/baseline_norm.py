# -*- coding: utf-8 -*-
"""baseline_norm (spec §6.1.1 B1) — recipe baseline-norm-v1.

Deterministic, open, character/digit/ZWNJ/letter-form cleanup only. It does
not perform spell correction, transliteration, query expansion, translation,
or LLM rewriting. The same function is intended for every query and every
corpus document in a baseline_norm / baseline_rewrite run.
"""
from __future__ import annotations

import re
import unicodedata

RECIPE_ID = "baseline-norm-v1"
RECIPE_VERSION = "1.0.0"

# Arabic letter forms -> Persian forms; remove tatweel; map Arabic-Indic and
# Extended Arabic-Indic digits to ASCII digits.
_TRANSLATION = str.maketrans(
    {
        "\u064a": "\u06cc",  # ARABIC LETTER YEH -> PERSIAN LETTER YEH
        "\u0643": "\u06a9",  # ARABIC LETTER KAF -> KEHEH
        "\u0649": "\u06cc",  # ARABIC LETTER ALEF MAKSURA -> PERSIAN LETTER YEH
        "\u0640": None,  # ARABIC TATWEEL
        **{chr(0x0660 + i): str(i) for i in range(10)},
        **{chr(0x06F0 + i): str(i) for i in range(10)},
    }
)

_ZWNJ = "\u200c"
_ZWNJ_RUN_RE = re.compile(_ZWNJ + "+")
_ZWNJ_EDGE_RE = re.compile("^" + _ZWNJ + "+|" + _ZWNJ + "+$")
_ZWNJ_WHITESPACE_RE = re.compile(r"(?<=\s)" + _ZWNJ + r"+|" + _ZWNJ + r"+(?=\s)")
_WHITESPACE_RE = re.compile(r"\s+", flags=re.UNICODE)

RECIPE_SPEC = {
    "id": RECIPE_ID,
    "version": RECIPE_VERSION,
    "steps": [
        "Unicode NFKC normalization",
        "unify Arabic letter forms: U+064A -> U+06CC, U+0643 -> U+06A9, U+0649 -> U+06CC",
        "remove Arabic tatweel U+0640",
        "map Arabic-Indic digits U+0660-U+0669 and Extended Arabic-Indic digits U+06F0-U+06F9 to ASCII 0-9",
        "collapse ZWNJ runs; remove ZWNJ at string boundaries or adjacent to whitespace",
        "collapse Unicode whitespace runs to one ASCII space and strip ends",
    ],
    "excluded": [
        "spell correction",
        "transliteration",
        "query expansion",
        "translation",
        "LLM rewriting",
    ],
    "applies_to": "query+document",
}


def normalize_text(text: str) -> str:
    """Apply the frozen baseline-norm-v1 recipe to one string."""
    if not isinstance(text, str):
        raise TypeError(f"baseline_norm expects str, got {type(text).__name__}")

    text = unicodedata.normalize("NFKC", text)
    text = text.translate(_TRANSLATION)

    # Normalize ZWNJ runs and dangling/whitespace-adjacent ZWNJ until stable.
    while True:
        updated = _ZWNJ_RUN_RE.sub(_ZWNJ, text)
        updated = _ZWNJ_EDGE_RE.sub("", updated)
        updated = _ZWNJ_WHITESPACE_RE.sub("", updated)
        if updated == text:
            break
        text = updated

    text = _WHITESPACE_RE.sub(" ", text).strip()
    return text
