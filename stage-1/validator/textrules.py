"""Deterministic, offline text-rule checks for the Stage 1 mini-set."""
from __future__ import annotations

import difflib
import re
import unicodedata
from itertools import combinations
from typing import Any

from common import (
    ARABIC_KAF,
    ARABIC_SCRIPT_RANGES,
    ARABIC_YEH,
    CONSTRAINT_KEYS,
    CONSTRAINT_TYPES,
    ENGLISH_MODES,
    ENGLISH_SPAN_KEYS,
    FINGLISH_ALLOWED_DIGITS,
    FINGLISH_ALLOWED_LETTERS,
    FINGLISH_ALLOWED_PUNCTUATION,
    FINGLISH_APPROVED,
    FINGLISH_CONVENTION_ID,
    FINGLISH_DOUBLE_VOWELS,
    FINGLISH_FORBIDDEN_LETTERS,
    FINGLISH_NOTE_KEYS,
    FINGLISH_TOKEN_KEYS,
    OVERLAP_WARN_CHAR_LCS,
    OVERLAP_WARN_TOKEN_RUN,
    PERSIAN_DIGIT_SET,
    PERSIAN_LETTER_RE,
    TYPO_OPS,
    TYPO_OP_KEYS,
    ZWNJ,
    Report,
    check_keys,
    is_bool,
    is_int,
    is_nonempty_str,
)


# ---- Protected surfaces / masking ------------------------------------------
def get_protected_surfaces(need: dict) -> list[str]:
    surfaces: list[str] = []
    for c in need.get("constraints", []) or []:
        if isinstance(c, dict):
            s = c.get("protected_surface")
            if is_nonempty_str(s) and s not in surfaces:
                surfaces.append(s)
    return surfaces


def find_occurrences(text: str, surface: str) -> list[tuple[int, int]]:
    if not surface:
        return []
    out: list[tuple[int, int]] = []
    start = 0
    while True:
        idx = text.find(surface, start)
        if idx < 0:
            break
        out.append((idx, idx + len(surface)))
        start = idx + 1  # allow overlapping occurrences
    return out


def protected_ranges(text: str, surfaces: list[str]) -> list[tuple[int, int]]:
    ranges: list[tuple[int, int]] = []
    for s in surfaces:
        ranges.extend(find_occurrences(text, s))
    return ranges


def mask_ranges(text: str, ranges: list[tuple[int, int]]) -> str:
    if not ranges:
        return text
    chars = list(text)
    for start, end in ranges:
        for i in range(max(0, start), min(len(chars), end)):
            chars[i] = " "
    return "".join(chars)


def mask_protected(text: str, surfaces: list[str]) -> str:
    return mask_ranges(text, protected_ranges(text, surfaces))


def token_spans(text: str) -> list[tuple[int, int, str]]:
    return [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\S+", text)]


def protected_token_indices(text: str, surfaces: list[str]) -> set[int]:
    ranges = protected_ranges(text, surfaces)
    idxs: set[int] = set()
    for i, (ts, te, _) in enumerate(token_spans(text)):
        for rs, re_ in ranges:
            if ts < re_ and rs < te:
                idxs.add(i)
                break
    return idxs


# ---- Generic query-text checks ---------------------------------------------
def check_query_text_basic(report: Report, path: str, text: Any) -> bool:
    if not is_nonempty_str(text):
        report.error("queries.text", path, "query text must be a non-empty string")
        return False
    ok = True
    if text != text.strip():
        report.error("queries.whitespace", path, "leading/trailing whitespace is forbidden")
        ok = False
    for ch in text:
        if ch.isspace() and ch != " ":
            report.error("queries.whitespace", path, f"non-space whitespace U+{ord(ch):04X} is forbidden")
            ok = False
            break
    if "  " in text:
        report.error("queries.whitespace", path, "repeated spaces are forbidden")
        ok = False
    return ok


def in_arabic_script(ch: str) -> bool:
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in ARABIC_SCRIPT_RANGES)


def has_persian_script(text: str) -> bool:
    return any(in_arabic_script(ch) and ch.isalpha() for ch in text)


def check_script_and_digits(
    report: Report, path: str, variant: str, text: str,
    protected_surfaces: list[str],
) -> None:
    """Arabic letter-form, script-boundary, and approved Persian-digit checks."""
    # Arabic yeh/kaf are excluded from all five primary variants.
    if ARABIC_YEH in text or ARABIC_KAF in text:
        report.error(
            "script.arabic_letter_forms", path,
            "Arabic yeh (ي U+064A) or kaf (ك U+0643) is forbidden in primary variants",
        )

    masked = mask_protected(text, protected_surfaces)
    if variant == "finglish":
        bad = sorted({ch for ch in masked if in_arabic_script(ch) or ch == ZWNJ})
        if bad:
            shown = ", ".join(f"U+{ord(c):04X}" for c in bad[:8])
            report.error(
                "script.finglish_persian_script", path,
                f"Persian/Arabic-script characters or ZWNJ are forbidden in finglish outside protected entities: {shown}",
            )
        if not re.search(r"[A-Za-z]", masked):
            report.error("script.finglish_latin", path, "finglish must contain Latin-script Persian words")
        return

    # Persian-script variants: formal, colloquial, typo, english_mix.
    if not has_persian_script(masked):
        report.error("script.missing_persian", path, f"{variant} must contain Persian script")
    bad_digits = sorted(
        {
            ch for ch in masked
            if unicodedata.category(ch) == "Nd" and ch not in PERSIAN_DIGIT_SET
        }
    )
    if bad_digits:
        report.error(
            "script.non_persian_digits", path,
            "Persian-script variants must use Persian digits ۰۱۲۳۴۵۶۷۸۹; found "
            + ", ".join(f"U+{ord(c):04X}" for c in bad_digits),
        )
    if ZWNJ in masked and not masked.strip():
        report.error("script.zwnj", path, "stray ZWNJ-only content")


def check_no_latin(report: Report, path: str, text: str, protected_surfaces: list[str]) -> None:
    masked = mask_protected(text, protected_surfaces)
    latin = sorted({ch for ch in masked if ("A" <= ch <= "Z") or ("a" <= ch <= "z")})
    if latin:
        report.error(
            "script.unexpected_latin", path,
            f"Latin letters are forbidden in this Persian-script variant outside protected entities: {''.join(latin)}",
        )


# ---- Needs constraints ------------------------------------------------------
def validate_constraints(report: Report, path: str, constraints: Any, formal_text: str | None) -> list[str]:
    """Validate need constraints and return protected surfaces."""
    surfaces: list[str] = []
    if not isinstance(constraints, list):
        report.error("needs.constraints", path, "constraints must be an array")
        return surfaces
    seen_ids: set[str] = set()
    for i, c in enumerate(constraints):
        cpath = f"{path}.constraints[{i}]"
        if not isinstance(c, dict):
            report.error("needs.constraints", cpath, "constraint must be an object")
            continue
        check_keys(report, "needs.constraints", cpath, c, CONSTRAINT_KEYS)
        cid = c.get("constraint_id")
        if not is_nonempty_str(cid):
            report.error("needs.constraints", cpath, "constraint_id must be a non-empty string")
        elif cid in seen_ids:
            report.error("needs.constraints", cpath, f"duplicate constraint_id {cid!r}")
        else:
            seen_ids.add(cid)
        if c.get("type") not in CONSTRAINT_TYPES:
            report.error("needs.constraints", cpath, f"type must be one of {CONSTRAINT_TYPES}")
        if not is_nonempty_str(c.get("value")):
            report.error("needs.constraints", cpath, "value must be a non-empty string")
        surface = c.get("protected_surface")
        if not is_nonempty_str(surface):
            report.error("needs.constraints", cpath, "protected_surface must be a non-empty string")
        else:
            if surface not in surfaces:
                surfaces.append(surface)
            if formal_text is not None and surface not in formal_text:
                report.error(
                    "needs.protected_surface", cpath,
                    "protected_surface must occur verbatim in the need's formal query",
                )
    return surfaces


# ---- typo -------------------------------------------------------------------
def _persian_word_char(ch: str) -> bool:
    return bool(re.match(r"[\u0621-\u063A\u0641-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC\u0622\u0627\u200c]", ch))


def validate_typo_ops(
    report: Report, path: str, formal_text: str, typo_text: str,
    ops: Any, protected_surfaces: list[str],
) -> None:
    if not isinstance(ops, list):
        report.error("typo.ops", path, "typo_ops must be an array")
        return
    if not (1 <= len(ops) <= 3):
        report.error("typo.count", path, f"typo must have 1-3 documented edits, found {len(ops)}")
    formal_tokens = formal_text.split()
    typo_tokens = typo_text.split()
    if len(formal_tokens) != len(typo_tokens):
        report.error(
            "typo.tokens", path,
            f"typo must preserve formal whitespace token count ({len(formal_tokens)} vs {len(typo_tokens)})",
        )
        return
    protected_idx = protected_token_indices(formal_text, protected_surfaces)
    edited_idx: dict[int, str] = {}
    for i, op_obj in enumerate(ops):
        opath = f"{path}.typo_ops[{i}]"
        if not isinstance(op_obj, dict):
            report.error("typo.ops", opath, "typo op must be an object")
            continue
        if not check_keys(report, "typo.ops", opath, op_obj, TYPO_OP_KEYS):
            continue
        ti = op_obj["token_index"]
        if not is_int(ti, 0, len(formal_tokens) - 1):
            report.error("typo.ops", opath, f"token_index out of range: {ti!r}")
            continue
        if ti in edited_idx:
            report.error("typo.ops", opath, f"token_index {ti} edited more than once (distinct tokens required)")
            continue
        if ti in protected_idx:
            report.error("typo.protected", opath, f"token_index {ti} is a protected span and cannot be edited")
        original, edited = op_obj["original"], op_obj["edited"]
        op = op_obj["op"]
        positions = op_obj["char_positions"]
        if not isinstance(original, str) or not isinstance(edited, str) or not is_nonempty_str(edited):
            report.error("typo.ops", opath, "original and edited must be strings (edited non-empty)")
            continue
        if original != formal_tokens[ti]:
            report.error("typo.ops", opath, "original must equal the formal token at token_index")
            continue
        if edited != typo_tokens[ti]:
            report.error("typo.ops", opath, "edited must equal the typo token at token_index")
            continue
        if op not in TYPO_OPS:
            report.error("typo.ops", opath, f"op must be one of {TYPO_OPS}")
            continue
        if not (isinstance(positions, list) and len(positions) == 1 and is_int(positions[0])):
            report.error("typo.ops", opath, "char_positions must be a one-element array with an integer offset")
            continue
        pos = positions[0]
        if not re.fullmatch(r"[\u0621-\u063A\u0641-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC\u0622\u0627\u200c]+", original):
            report.error(
                "typo.eligibility", opath,
                "target token must be an ordinary Persian-script word token (no digits, Latin, punctuation)",
            )
            continue
        if sum(1 for ch in original if _persian_word_char(ch) and ch != ZWNJ) < 3:
            report.warn("typo.short_token", opath, "target token has fewer than 3 Persian letters")
        n = len(original)
        good = False
        if op == "substitute":
            good = (
                0 <= pos < n and len(edited) == n and original[pos] != edited[pos]
                and original[:pos] + edited[pos] + original[pos + 1:] == edited
                and _persian_word_char(original[pos]) and original[pos] != ZWNJ
                and _persian_word_char(edited[pos]) and edited[pos] != ZWNJ
            )
        elif op == "delete":
            good = (
                0 <= pos < n and len(edited) == n - 1
                and original[:pos] + original[pos + 1:] == edited
                and original[pos] != ZWNJ
            )
        elif op == "insert":
            good = (
                0 <= pos <= n and len(edited) == n + 1
                and original[:pos] + edited[pos] + original[pos:] == edited
                and edited[pos] != ZWNJ and _persian_word_char(edited[pos])
            )
        elif op == "transpose":
            good = (
                0 <= pos < n - 1 and len(edited) == n and original[pos] != original[pos + 1]
                and original[:pos] + original[pos + 1] + original[pos] + original[pos + 2:] == edited
                and original[pos] != ZWNJ and original[pos + 1] != ZWNJ
            )
        if not good:
            report.error("typo.ops", opath, f"documented {op} at offset {pos} does not transform original into edited")
            continue
        edited_idx[ti] = edited

    # Unedited tokens must equal formal; inverse application must recover formal.
    expected = list(formal_tokens)
    for ti, tok in edited_idx.items():
        expected[ti] = tok
    if expected != typo_tokens:
        report.error("typo.inverse", path, "applying documented edits to formal does not reproduce typo text exactly")
    if " ".join(expected) != typo_text:
        report.error("typo.inverse", path, "typo text differs from formal outside documented edit(s)")
    # Inverse: substitute edited token back with original already guaranteed by
    # op semantics; verify explicit reconstruction from typo tokens.
    if " ".join(formal_tokens) != formal_text:
        # only possible if repeated whitespace, already caught by whitespace check
        pass


# ---- english_mix ------------------------------------------------------------
def validate_english_spans(
    report: Report, path: str, formal_text: str, variant_text: str,
    spans: Any, protected_surfaces: list[str],
) -> None:
    if not isinstance(spans, list):
        report.error("english_mix.spans", path, "english_spans must be an array")
        return
    if not (1 <= len(spans) <= 3):
        report.error("english_mix.count", path, f"english_mix must have 1-3 English spans, found {len(spans)}")
    parsed: list[dict] = []
    substantive_count = 0
    for i, sp in enumerate(spans):
        spath = f"{path}.english_spans[{i}]"
        if not isinstance(sp, dict):
            report.error("english_mix.spans", spath, "English span must be an object")
            continue
        if not check_keys(report, "english_mix.spans", spath, sp, ENGLISH_SPAN_KEYS):
            continue
        start, end = sp["start_char"], sp["end_char"]
        english, counterpart = sp["english"], sp["persian_counterpart"]
        mode, substantive = sp["mode"], sp["substantive"]
        if not is_int(start) or not is_int(end) or not (0 <= start < end <= len(variant_text)):
            report.error("english_mix.offsets", spath, f"invalid start_char/end_char: {start!r}/{end!r}")
            continue
        if not is_nonempty_str(english):
            report.error("english_mix.spans", spath, "english must be a non-empty string")
            continue
        if variant_text[start:end] != english:
            report.error("english_mix.offsets", spath, "variant text at [start_char:end_char] must equal english")
            continue
        if not re.search(r"[A-Za-z]", english):
            report.error("english_mix.spans", spath, "english span must contain Latin letters")
        if any(in_arabic_script(ch) for ch in english):
            report.error("english_mix.spans", spath, "english span must not contain Persian/Arabic script")
        if start > 0 and variant_text[start - 1].isascii() and variant_text[start - 1].isalpha():
            report.error("english_mix.boundary", spath, "English span must not split a Latin word at its start")
        if end < len(variant_text) and variant_text[end].isascii() and variant_text[end].isalpha():
            report.error("english_mix.boundary", spath, "English span must not split a Latin word at its end")
        if not is_nonempty_str(counterpart):
            report.error("english_mix.counterpart", spath, "persian_counterpart must be a non-empty string")
        elif counterpart not in formal_text:
            report.error("english_mix.counterpart", spath, "persian_counterpart must occur verbatim in the formal query")
        if mode not in ENGLISH_MODES:
            report.error("english_mix.mode", spath, f"mode must be one of {ENGLISH_MODES}")
        if not is_bool(substantive):
            report.error("english_mix.spans", spath, "substantive must be boolean")
        elif substantive:
            substantive_count += 1
        parsed.append(sp)
    if parsed and substantive_count == 0:
        report.error("english_mix.substantive", path, "at least one English span must be substantive")

    # Non-overlapping spans.
    ordered = sorted(parsed, key=lambda x: x["start_char"])
    for a, b in zip(ordered, ordered[1:]):
        if a["end_char"] > b["start_char"]:
            report.error("english_mix.overlap", path, "recorded English spans must not overlap")

    # Protected spans must remain unchanged and not be swapped out by English.
    span_ranges = [(s["start_char"], s["end_char"]) for s in ordered]
    for surface in protected_surfaces:
        occ = find_occurrences(variant_text, surface)
        if not occ:
            report.error("english_mix.protected", path, f"protected surface {surface!r} is missing from english_mix text")
        for (rs, re_) in occ:
            for (ss, se) in span_ranges:
                if rs < se and ss < re_:
                    report.error("english_mix.protected", path, f"protected surface {surface!r} overlaps an English span")
                    break

    # Frame reconstruction: replace spans with counterparts, or remove glosses.
    pieces: list[str] = []
    last = 0
    has_gloss = False
    for sp in ordered:
        start, end = sp["start_char"], sp["end_char"]
        if start < last:
            continue
        pieces.append(variant_text[last:start])
        if sp["mode"] == "replace":
            pieces.append(sp["persian_counterpart"])
        else:
            pieces.append("")
            has_gloss = True
        last = end
    pieces.append(variant_text[last:])
    recon = "".join(pieces)
    if has_gloss:
        recon = re.sub(r"\(\s*\)", "", recon)
    recon_norm = " ".join(recon.split())
    formal_norm = " ".join(formal_text.split())
    if recon_norm != formal_norm:
        report.error(
            "english_mix.frame", path,
            "english_mix text outside the recorded spans must reconstruct the formal query exactly "
            "(apart from gloss parentheses/whitespace)",
        )

    total_tokens = len(variant_text.split())
    if total_tokens:
        eng_tokens = sum(len(re.findall(r"[A-Za-z]+", s["english"])) for s in parsed)
        if eng_tokens / total_tokens > 0.40:
            report.warn(
                "english_mix.token_share", path,
                f"English content tokens {eng_tokens}/{total_tokens} exceed the provisional 40% cap",
            )


# ---- finglish ---------------------------------------------------------------
def validate_finglish(
    report: Report, path: str, colloquial_text: str, finglish_text: str,
    notes: Any, protected_surfaces: list[str],
) -> None:
    if not isinstance(notes, list) or len(notes) != 1 or not isinstance(notes[0], dict):
        report.error(
            "finglish.notes", path,
            "finglish_notes must be an array containing exactly one summary object "
            "(convention, token_map, ambiguous_tokens, all_protected_latin_entities_preserved)",
        )
        return
    note = notes[0]
    if not check_keys(report, "finglish.notes", path, note, FINGLISH_NOTE_KEYS):
        return
    if note["convention"] != FINGLISH_CONVENTION_ID:
        report.error(
            "finglish.convention", path,
            f"convention must be {FINGLISH_CONVENTION_ID!r} (approved mini-set convention)",
        )
    if note["all_protected_latin_entities_preserved"] is not True:
        report.error(
            "finglish.protected", path,
            "all_protected_latin_entities_preserved must be true",
        )
    coll_tokens = colloquial_text.split()
    fing_tokens = finglish_text.split()
    token_map = note["token_map"]
    coll_protected = protected_token_indices(colloquial_text, protected_surfaces)
    if not isinstance(token_map, list) or not token_map:
        report.error("finglish.token_map", path, "token_map must be a non-empty array")
    else:
        if len(coll_tokens) != len(fing_tokens):
            report.error(
                "finglish.token_map", path,
                f"token-for-token rendering required: colloquial has {len(coll_tokens)} whitespace tokens, finglish has {len(fing_tokens)}",
            )
        if len(token_map) != len(coll_tokens) or len(token_map) != len(fing_tokens):
            report.error(
                "finglish.token_map", path,
                f"token_map must have one entry per whitespace token ({len(coll_tokens)} colloquial / {len(fing_tokens)} finglish), found {len(token_map)}",
            )
        for i, item in enumerate(token_map):
            ipath = f"{path}.finglish_notes[0].token_map[{i}]"
            if not isinstance(item, dict):
                report.error("finglish.token_map", ipath, "token_map entry must be an object")
                continue
            if not check_keys(report, "finglish.token_map", ipath, item, FINGLISH_TOKEN_KEYS):
                continue
            if not is_int(item["token_index"], 0, len(coll_tokens) - 1):
                report.error("finglish.token_map", ipath, f"invalid token_index {item['token_index']!r}")
                continue
            if item["token_index"] != i:
                report.error("finglish.token_map", ipath, "token_map entries must be ordered by token_index 0..N-1")
            if i < len(coll_tokens) and item["colloquial_token"] != coll_tokens[i]:
                report.error("finglish.token_map", ipath, "colloquial_token does not equal the colloquial source token")
            if i < len(fing_tokens) and item["finglish_token"] != fing_tokens[i]:
                report.error("finglish.token_map", ipath, "finglish_token does not equal the finglish token")
            if not is_bool(item["protected_entity"]):
                report.error("finglish.token_map", ipath, "protected_entity must be boolean")
            elif i in coll_protected and item["protected_entity"] is not True:
                report.error("finglish.token_map", ipath, "token lies in a protected span; protected_entity must be true")
    ambiguous = note["ambiguous_tokens"]
    if not isinstance(ambiguous, list):
        report.error("finglish.ambiguous", path, "ambiguous_tokens must be an array")
    else:
        for idx in ambiguous:
            if not is_int(idx, 0, max(len(coll_tokens) - 1, 0)):
                report.error("finglish.ambiguous", path, f"ambiguous_tokens contains invalid token index {idx!r}")
        if ambiguous:
            report.warn("finglish.ambiguous", path, "ambiguous_tokens is non-empty; human review must confirm recoverability")

    # Alphabet / digraph / vowel convention on non-protected Finglish tokens.
    for i, tok in enumerate(fing_tokens):
        if i in coll_protected:
            continue
        upper = any("A" <= ch <= "Z" for ch in tok)
        if upper:
            report.warn("finglish.uppercase", f"{path}:token[{i}]", f"uppercase Latin letters in Finglish token {tok!r}; convention uses lowercase")
        for ch in tok:
            if "a" <= ch <= "z" or "A" <= ch <= "Z":
                continue
            if ch in FINGLISH_ALLOWED_DIGITS or ch in FINGLISH_ALLOWED_PUNCTUATION:
                continue
            report.error(
                "finglish.charset", f"{path}:token[{i}]",
                f"disallowed character U+{ord(ch):04X} in Finglish token {tok!r}",
            )
        for run in re.findall(r"[A-Za-z]+", tok):
            low = run.lower()
            for bad in sorted(FINGLISH_FORBIDDEN_LETTERS & set(low)):
                report.error(
                    "finglish.convention", f"{path}:token[{i}]",
                    f"letter {bad!r} is not in the approved Finglish convention (use approved digraphs/vowels; no q, x, w)",
                )
            for j, ch in enumerate(low):
                if ch == "c" and (j + 1 >= len(low) or low[j + 1] != "h"):
                    report.error(
                        "finglish.convention", f"{path}:token[{i}]",
                        "letter 'c' is only allowed as part of the approved digraph 'ch'",
                    )
                if ch not in FINGLISH_ALLOWED_LETTERS and ch != "c":
                    report.error(
                        "finglish.convention", f"{path}:token[{i}]",
                        f"letter {ch!r} is outside the approved Finglish letters",
                    )
            for vv in FINGLISH_DOUBLE_VOWELS:
                if vv in low:
                    report.error(
                        "finglish.convention", f"{path}:token[{i}]",
                        f"doubled vowel {vv!r} is not in the approved convention (use single a, e, o, i, u; آ -> a)",
                    )
    # Protected Latin values/IDs from constraints must survive in Finglish.
    for surface in protected_surfaces:
        if any(in_arabic_script(ch) for ch in surface):
            report.warn(
                "finglish.protected", path,
                f"Persian-script protected_surface {surface!r} needs human confirmation of its Finglish value",
            )
        elif surface not in finglish_text:
            report.error("finglish.protected", path, f"protected Latin/digit value {surface!r} is missing from finglish text")


# ---- Overlap audit (queries vs gold passages) --------------------------------
def normalize_overlap(text: str) -> str:
    s = text.lower().replace(ZWNJ, "")
    s = s.replace(ARABIC_YEH, "ی").replace(ARABIC_KAF, "ک")
    s = re.sub(r"[^\w]+", " ", s, flags=re.UNICODE)
    s = s.replace("_", " ")
    return " ".join(s.split())


def longest_common_token_run(a: list[str], b: list[str]) -> tuple[int, list[str]]:
    if not a or not b:
        return 0, []
    dp = [0] * (len(b) + 1)
    best = 0
    end_i = 0
    for i in range(1, len(a) + 1):
        new = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                new[j] = dp[j - 1] + 1
                if new[j] > best:
                    best = new[j]
                    end_i = i
        dp = new
    return best, a[end_i - best:end_i]


def longest_common_char_substring(a: str, b: str) -> tuple[int, str]:
    if not a or not b:
        return 0, ""
    m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    return m.size, a[m.a:m.a + m.size]


def overlap_audit(
    report: Report, needs: list[dict], queries_by_id: dict[str, dict],
    doc_by_id: dict[str, dict], query_meta_by_id: dict[str, dict],
) -> None:
    maxima = {"token_run": 0, "char_lcs": 0, "flags": 0}
    for need in needs:
        nid = need.get("need_id", "?")
        gold_ids = need.get("gold_doc_ids", [])
        if not isinstance(gold_ids, list):
            continue
        for qid, q in queries_by_id.items():
            meta = query_meta_by_id.get(qid)
            if not meta or meta.get("need_id") != nid:
                continue
            qtext = q.get("text")
            if not isinstance(qtext, str) or not qtext:
                continue
            qn = normalize_overlap(qtext)
            qtok = qn.split()
            for gid in gold_ids:
                doc = doc_by_id.get(gid)
                if not doc:
                    continue
                dtext = (doc.get("title") or "") + "\n" + (doc.get("text") or "")
                dn = normalize_overlap(dtext)
                dtok = dn.split()
                run_len, run_seq = longest_common_token_run(qtok, dtok)
                lcs_len, lcs = longest_common_char_substring(qn, dn)
                maxima["token_run"] = max(maxima["token_run"], run_len)
                maxima["char_lcs"] = max(maxima["char_lcs"], lcs_len)
                if run_len >= OVERLAP_WARN_TOKEN_RUN or lcs_len >= OVERLAP_WARN_CHAR_LCS:
                    maxima["flags"] += 1
                    report.warn(
                        "overlap.gold_copy",
                        f"{nid}/{meta.get('variant')}/{gid}",
                        f"query-gold overlap flagged for human review: token_run={run_len} "
                        f"({' '.join(run_seq)!r}), char_lcs={lcs_len} ({lcs!r})",
                    )
    report.info["overlap_max"] = maxima
