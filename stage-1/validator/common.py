"""Shared constants and helpers for the Stage 1 mini-set validator.

Stage 1 mini-set validator — schema/spec v1.0.0 (frozen) + approved limits
of 2026-12-26. Offline, stdlib only. No model/API calls.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

# ---- Approved mini-set scope / limits (2026-12-26) -------------------------
EXPECTED_NEEDS = 5
EXPECTED_VARIANTS = 5
EXPECTED_QUERIES = 25
EXPECTED_PASSAGES = 30
EXPECTED_GOLD = 5
EXPECTED_DISTRACTORS = 25

VARIANTS = ("formal", "colloquial", "finglish", "typo", "english_mix")
NON_FORMAL_VARIANTS = ("colloquial", "finglish", "typo", "english_mix")
SOURCE_FORM = {
    "formal": None,
    "colloquial": "formal",
    "finglish": "colloquial",
    "typo": "formal",
    "english_mix": "formal",
}

SCHEMA_VERSION = "1.0.0"
FINGLISH_CONVENTION_ID = "stage1-mini-finglish-v1"
FINGLISH_APPROVED = (
    "ch, sh, kh, zh, gh (ق/غ), a (َ/آ), e, o, i, u; drop ع and hamza"
)

DEFERRED_CHECKS = {
    "pii_scan": "deferred to 30-need scale (approved 2026-12-26 limit)",
    "checksums": "deferred to 30-need scale (approved 2026-12-26 limit)",
}

# ---- File paths inside a dataset directory ---------------------------------
FILE_CORPUS = "public/corpus.jsonl"
FILE_QUERIES = "public/queries.jsonl"
FILE_PROVENANCE = "public/provenance.json"
FILE_NEEDS = "evaluation/needs.jsonl"
FILE_METADATA = "evaluation/query_metadata.jsonl"
FILE_QRELS = "evaluation/qrels.jsonl"
FILE_VALIDATION = "evaluation/validation.jsonl"
FILE_SPLITS = "evaluation/splits.json"
FILE_CORPUS_REVIEW = "working/corpus_review.jsonl"
FILE_ADJUDICATION = "working/adjudication.jsonl"

# ---- Controlled vocabularies ----------------------------------------------
SPLIT_VALUES = ("train", "dev", "test")
DOC_TYPES = ("policy", "product", "faq", "guide", "category", "other")
DOC_SOURCES = ("public_web", "licensed", "internal", "synthetic", "other")
INTENT_TYPES = (
    "policy_conditions",
    "procedure_how_to",
    "status_check",
    "availability_check",
    "eligibility_check",
    "price_or_fee",
    "product_compatibility",
    "other",
)
CONSTRAINT_TYPES = (
    "entity", "product_attribute", "order", "number", "date", "policy",
    "negation", "other",
)
ANSWERABILITY_VALUES = ("answerable", "unanswerable")
GENERATOR_METHODS = ("human", "llm", "hybrid")
VALIDATION_STATUS = ("passed", "adjudicated", "failed")
TYPO_OPS = ("substitute", "delete", "insert", "transpose")
ENGLISH_MODES = ("replace", "gloss")
PROTOCOLS = ("interpretability_variant_only", "equivalence_side_by_side")
ERROR_FLAGS = (
    "real_word_typo", "protected_span_changed", "intent_shift",
    "answer_type_changed", "constraint_added", "constraint_removed",
    "not_natural", "still_contains_persian_script", "unexpected_english",
    "finglish_hard_to_read", "copy_from_gold", "pii",
)
RATING_KEYS = (
    "naturalness_1_5",
    "register_authenticity_1_5",
    "intent_preserved",
    "meaning_equivalence_1_5",
    "constraint_preservation",
    "typo_interpretability_1_5",
    "typo_reads_accidental",
    "finglish_recoverability_1_5",
    "english_mix_naturalness_1_5",
)

# Fields required (non-null) in each protocol row, by variant.
INTENT_AVOID = "intent_preserved"
VARIANT_ONLY_REQUIRED = {
    "colloquial": ("naturalness_1_5", "register_authenticity_1_5"),
    "finglish": (
        "naturalness_1_5", "register_authenticity_1_5",
        "finglish_recoverability_1_5",
    ),
    "english_mix": (
        "naturalness_1_5", "register_authenticity_1_5",
        "english_mix_naturalness_1_5",
    ),
    "typo": ("typo_interpretability_1_5", "typo_reads_accidental"),
}
EQUIVALENCE_REQUIRED = (
    "intent_preserved", "meaning_equivalence_1_5", "constraint_preservation",
)

# ---- Exact key sets (no extra keys allowed for these records) -------------
CORPUS_KEYS = {
    "doc_id", "parent_doc_id", "title", "text", "doc_type", "category",
    "source", "source_ref", "license", "snapshot_date", "is_synthetic",
    "language",
}
QUERY_KEYS = {"query_id", "text"}
NEED_REQUIRED_KEYS = {
    "need_id", "split", "scenario", "intent_category", "intent_type",
    "expected_answer_type", "formal_query_id", "answerability", "constraints",
    "gold_doc_ids", "provenance",
}
NEED_ALLOWED_KEYS = NEED_REQUIRED_KEYS | {"difficulty_tags"}
CONSTRAINT_KEYS = {"constraint_id", "type", "value", "protected_surface"}
NEED_PROVENANCE_KEYS = {"author_id", "authoring_method", "created_at"}
METADATA_KEYS = {
    "query_id", "need_id", "split", "variant", "derived_from", "generator",
    "edit_evidence", "whitespace_token_count", "char_length",
    "validation_status",
}
GENERATOR_KEYS = {"method", "model_id", "model_revision", "prompt_version"}
EDIT_KEYS = {
    "typo_ops", "english_spans", "colloquial_markers", "finglish_notes",
}
TYPO_OP_KEYS = {
    "token_index", "original", "edited", "op", "char_positions",
}
ENGLISH_SPAN_KEYS = {
    "start_char", "end_char", "english", "persian_counterpart", "mode",
    "substantive",
}
FINGLISH_NOTE_KEYS = {
    "convention", "token_map", "ambiguous_tokens",
    "all_protected_latin_entities_preserved",
}
FINGLISH_TOKEN_KEYS = {
    "token_index", "colloquial_token", "finglish_token", "protected_entity",
}
VALIDATION_KEYS = {
    "query_id", "round", "rater_id", "rater_background", "protocol",
    "ratings", "error_flags", "accept", "notes",
}
ADJUDICATION_KEYS = {
    "adjudication_id", "query_id", "adjudicator_id", "original_rows",
    "final_decision", "reason", "created_at",
}
ADJUDICATION_DECISIONS = ("accept", "reject", "revise")
CORPUS_REVIEW_KEYS = {
    "doc_id", "reviewer_id", "rule_ids", "rule_fidelity",
    "no_rule_contradiction", "answers_any_need", "copies_query_wording",
    "decision", "notes",
}
QREL_KEYS = {"need_id", "doc_id", "relevance"}
SPLIT_KEYS = {"version", "group_key", "seed", "splits"}

# ---- Regexes ----------------------------------------------------------------
ID_PATTERNS = {
    "doc_id": re.compile(r"^d_[a-z0-9]{4,}$"),
    "query_id": re.compile(r"^q_[a-z0-9]{4,}$"),
    "need_id": re.compile(r"^n_[a-z0-9]{4,}$"),
}
PSEUDONYM_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Persian digits U+06F0..U+06F9.
PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
PERSIAN_DIGIT_SET = set(PERSIAN_DIGITS)
# Arabic yeh/kaf and Arabic-script ranges forbidden in Persian-script variants.
ARABIC_YEH = "\u064a"
ARABIC_KAF = "\u0643"
ZWNJ = "\u200c"
ARABIC_SCRIPT_RANGES = (
    (0x0600, 0x06FF),  # Arabic (includes Persian letters and Persian punctuation)
    (0x0750, 0x077F),
    (0x08A0, 0x08FF),
    (0xFB50, 0xFDFF),
    (0xFE70, 0xFEFF),
)
PERSIAN_LETTER_RE = re.compile(
    "^[\u0621-\u063A\u0641-\u064A\u067E\u0686\u0698\u06A9\u06AF\u06CC\u0622\u0627]+$"
)

# Finglish convention controls.
FINGLISH_ALLOWED_LETTERS = set("abcdefghijklmnoprstuvyz")  # no q, x, w; c checked
FINGLISH_FORBIDDEN_LETTERS = {"q", "x", "w"}
FINGLISH_DOUBLE_VOWELS = ("aa", "ee", "ii", "oo", "uu")
FINGLISH_ALLOWED_PUNCTUATION = set(".,?!:;()/-_")
FINGLISH_ALLOWED_DIGITS = set("0123456789")

# Overlap audit thresholds (flags for human review, not automatic failures).
OVERLAP_WARN_TOKEN_RUN = 4
OVERLAP_WARN_CHAR_LCS = 30


# ---- Issue / Report ---------------------------------------------------------
@dataclass
class Issue:
    check: str
    path: str
    message: str
    severity: str = "error"  # error | warning

    def as_dict(self) -> dict[str, str]:
        return {
            "severity": self.severity,
            "check": self.check,
            "path": self.path,
            "message": self.message,
        }


@dataclass
class Report:
    errors: list[Issue] = field(default_factory=list)
    warnings: list[Issue] = field(default_factory=list)
    skipped: dict[str, str] = field(default_factory=lambda: dict(DEFERRED_CHECKS))
    info: dict[str, Any] = field(default_factory=dict)

    def error(self, check: str, path: str, message: str) -> None:
        self.errors.append(Issue(check, path, message, "error"))

    def warn(self, check: str, path: str, message: str) -> None:
        self.warnings.append(Issue(check, path, message, "warning"))

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": [i.as_dict() for i in self.errors],
            "warnings": [i.as_dict() for i in self.warnings],
            "skipped": dict(self.skipped),
            "info": self.info,
        }


# ---- Small validation helpers ----------------------------------------------
def is_bool(v: Any) -> bool:
    return isinstance(v, bool)


def is_int(v: Any, minimum: int | None = None, maximum: int | None = None) -> bool:
    if not isinstance(v, int) or isinstance(v, bool):
        return False
    if minimum is not None and v < minimum:
        return False
    if maximum is not None and v > maximum:
        return False
    return True


def is_nonempty_str(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def is_iso_date(v: Any) -> bool:
    if not isinstance(v, str) or not ISO_DATE_RE.match(v):
        return False
    try:
        date.fromisoformat(v)
    except ValueError:
        return False
    return True


def is_rating_1_5(v: Any) -> bool:
    return is_int(v, 1, 5)


def check_keys(
    report: Report, check: str, path: str, obj: dict, required: set[str],
    allowed: set[str] | None = None,
) -> bool:
    """Check required/extra keys; returns True when no key problems."""
    ok = True
    missing = sorted(required - set(obj))
    if missing:
        report.error(check, path, f"missing required key(s): {missing}")
        ok = False
    allowed = required if allowed is None else allowed
    extra = sorted(set(obj) - allowed)
    if extra:
        report.error(check, path, f"unexpected key(s): {extra}")
        ok = False
    return ok


def whitespace_token_count(text: str) -> int:
    return len(text.split())


def load_jsonl(path: Path, report: Report, check: str) -> list[tuple[int, dict]]:
    """Load strict JSONL (UTF-8 no BOM, one JSON object per line, no blank lines)."""
    rows: list[tuple[int, dict]] = []
    if not path.exists():
        report.error(check, str(path), "file is missing")
        return rows
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        report.error(check, str(path), "UTF-8 BOM is forbidden")
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        report.error(check, str(path), f"not valid UTF-8: {exc}")
        return rows
    if text == "":
        return rows
    lines = text.splitlines()
    for lineno, line in enumerate(lines, start=1):
        if line.strip() == "":
            report.error(check, f"{path}:{lineno}", "blank line is forbidden in JSONL")
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            report.error(check, f"{path}:{lineno}", f"invalid JSON: {exc}")
            continue
        if not isinstance(obj, dict):
            report.error(check, f"{path}:{lineno}", "JSONL row must be a JSON object")
            continue
        rows.append((lineno, obj))
    return rows


def load_json(path: Path, report: Report, check: str) -> dict | None:
    if not path.exists():
        report.error(check, str(path), "file is missing")
        return None
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        report.error(check, str(path), "UTF-8 BOM is forbidden")
        raw = raw[3:]
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        report.error(check, str(path), f"invalid JSON: {exc}")
        return None
    if not isinstance(obj, dict):
        report.error(check, str(path), "JSON root must be an object")
        return None
    return obj
