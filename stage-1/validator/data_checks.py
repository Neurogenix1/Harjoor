"""Structured-file and cross-file checks for the Stage 1 mini-set."""
from __future__ import annotations

import re
from collections import Counter
from typing import Any

from common import (
    ANSWERABILITY_VALUES,
    CORPUS_KEYS,
    CORPUS_REVIEW_KEYS,
    DOC_SOURCES,
    DOC_TYPES,
    EDIT_KEYS,
    EXPECTED_GOLD,
    EXPECTED_NEEDS,
    EXPECTED_PASSAGES,
    EXPECTED_QUERIES,
    EXPECTED_VARIANTS,
    FILE_CORPUS,
    FILE_CORPUS_REVIEW,
    FILE_NEEDS,
    FILE_PROVENANCE,
    FILE_QRELS,
    FILE_METADATA,
    FILE_QUERIES,
    FILE_SPLITS,
    FINGLISH_APPROVED,
    FINGLISH_CONVENTION_ID,
    GENERATOR_KEYS,
    GENERATOR_METHODS,
    ID_PATTERNS,
    INTENT_TYPES,
    METADATA_KEYS,
    NEED_ALLOWED_KEYS,
    NEED_PROVENANCE_KEYS,
    NEED_REQUIRED_KEYS,
    NON_FORMAL_VARIANTS,
    QREL_KEYS,
    QUERY_KEYS,
    SCHEMA_VERSION,
    SOURCE_FORM,
    SPLIT_KEYS,
    SPLIT_VALUES,
    VALIDATION_STATUS,
    VARIANTS,
    Report,
    check_keys,
    is_bool,
    is_int,
    is_iso_date,
    is_nonempty_str,
    PSEUDONYM_RE,
)
from textrules import (
    check_no_latin,
    check_query_text_basic,
    check_script_and_digits,
    find_occurrences,
    get_protected_surfaces,
    mask_protected,
    validate_constraints,
    validate_english_spans,
    validate_finglish,
    validate_typo_ops,
)

# ---- Expected provenance fixed blocks --------------------------------------
EXPECTED_LIMITS = {
    "purpose": "process_validation_only",
    "go_no_go_conclusions": "not_applicable",
    "pii_scan": "deferred_to_30_need_scale",
    "checksums": "deferred_to_30_need_scale",
}
EXPECTED_CONVENTIONS = {
    "finglish_romanization": {
        "id": FINGLISH_CONVENTION_ID,
        "approved": FINGLISH_APPROVED,
        "digraphs": ["ch", "sh", "kh", "zh", "gh"],
        "vowels": ["a", "e", "o", "i", "u"],
        "dropped": ["ع", "hamza"],
        "gh_covers": ["ق", "غ"],
        "a_covers": ["َ", "آ"],
    },
    "digits": {
        "persian_script_variants": "Persian digits ۰۱۲۳۴۵۶۷۸۹ preserved; ASCII digits forbidden outside protected entities",
        "finglish": "not exercised; no digits in supplied queries",
    },
}
PROVENANCE_KEYS = {
    "benchmark_name", "semantic_version", "schema_version", "release_date",
    "corpus_snapshot_date", "corpus_snapshot_hash",
    "source_domains_or_licences", "counts", "annotation_protocol_version",
    "generator_judge_models", "validation_summary", "known_limitations",
    "tie_breaking_aggregation_constants", "checksum_manifest",
    "mini_set_limits", "conventions",
}
COUNT_KEYS = {
    "needs", "queries", "variants", "passages", "gold_passages",
    "distractor_passages", "by_split", "by_variant", "by_scenario",
    "by_doc_type",
}
HTML_RE = re.compile(r"<[A-Za-z!/][^>]*>")


def _label(file: str, lineno: int) -> str:
    return f"{file}:{lineno}"


# ---- corpus -----------------------------------------------------------------
def check_corpus(report: Report, rows: list[tuple[int, dict]]) -> dict[str, dict]:
    doc_by_id: dict[str, dict] = {}
    for lineno, obj in rows:
        path = _label(FILE_CORPUS, lineno)
        check_keys(report, "corpus.schema", path, obj, CORPUS_KEYS)
        did = obj.get("doc_id")
        if not is_nonempty_str(did) or not ID_PATTERNS["doc_id"].match(str(did)):
            report.error("corpus.doc_id", path, "doc_id must match ^d_[a-z0-9]{4,}$ (opaque, lowercase)")
        elif did in doc_by_id:
            report.error("corpus.doc_id", path, f"duplicate doc_id {did!r}")
        else:
            doc_by_id[did] = obj
        parent = obj.get("parent_doc_id")
        if parent is not None and not is_nonempty_str(parent):
            report.error("corpus.schema", path, "parent_doc_id must be null or a non-empty string")
        for field in ("title",):
            if not isinstance(obj.get(field), str):
                report.error("corpus.schema", path, f"{field} must be a string")
        if not is_nonempty_str(obj.get("text")):
            report.error("corpus.schema", path, "text must be a non-empty string")
        for field in ("title", "text"):
            val = obj.get(field)
            if isinstance(val, str) and HTML_RE.search(val):
                report.error("corpus.html", path, f"{field} must be plain text (HTML/script markup found)")
        if obj.get("doc_type") not in DOC_TYPES:
            report.error("corpus.schema", path, f"doc_type must be one of {DOC_TYPES}")
        if not is_nonempty_str(obj.get("category")):
            report.error("corpus.schema", path, "category must be a non-empty string")
        if obj.get("source") not in DOC_SOURCES:
            report.error("corpus.schema", path, f"source must be one of {DOC_SOURCES}")
        if not is_nonempty_str(obj.get("source_ref")):
            report.error("corpus.schema", path, "source_ref must be a non-empty string")
        if not is_nonempty_str(obj.get("license")):
            report.error("corpus.schema", path, "license must be a non-empty string")
        if not is_iso_date(obj.get("snapshot_date")):
            report.error("corpus.schema", path, "snapshot_date must be YYYY-MM-DD")
        syn = obj.get("is_synthetic")
        if not is_bool(syn):
            report.error("corpus.synthetic", path, "is_synthetic must be boolean")
        elif syn is not True:
            report.error("corpus.synthetic", path, "all 30 mini-set passages must have is_synthetic: true")
        if not is_nonempty_str(obj.get("language")):
            report.error("corpus.schema", path, "language must be a non-empty string")
    for did, obj in doc_by_id.items():
        parent = obj.get("parent_doc_id")
        if is_nonempty_str(parent) and parent not in doc_by_id:
            report.error("corpus.parent", did, f"parent_doc_id {parent!r} does not exist in corpus")
    if len(rows) != EXPECTED_PASSAGES:
        report.error("corpus.count", FILE_CORPUS, f"expected {EXPECTED_PASSAGES} passages, found {len(rows)}")
    if len(doc_by_id) != EXPECTED_PASSAGES and len(rows) == EXPECTED_PASSAGES:
        report.error("corpus.count", FILE_CORPUS, f"expected {EXPECTED_PASSAGES} unique doc_ids, found {len(doc_by_id)}")
    return doc_by_id


# ---- queries ----------------------------------------------------------------
def check_queries(report: Report, rows: list[tuple[int, dict]]) -> dict[str, dict]:
    query_by_id: dict[str, dict] = {}
    for lineno, obj in rows:
        path = _label(FILE_QUERIES, lineno)
        check_keys(report, "queries.schema", path, obj, QUERY_KEYS)
        qid = obj.get("query_id")
        if not is_nonempty_str(qid) or not ID_PATTERNS["query_id"].match(str(qid)):
            report.error("queries.query_id", path, "query_id must match ^q_[a-z0-9]{4,}$ (opaque)")
        elif qid in query_by_id:
            report.error("queries.query_id", path, f"duplicate query_id {qid!r}")
        else:
            query_by_id[qid] = obj
        check_query_text_basic(report, path, obj.get("text"))
    if len(rows) != EXPECTED_QUERIES:
        report.error("queries.count", FILE_QUERIES, f"expected {EXPECTED_QUERIES} queries, found {len(rows)}")
    return query_by_id


# ---- needs ------------------------------------------------------------------
def check_needs(report: Report, rows: list[tuple[int, dict]], doc_by_id: dict[str, dict]) -> dict[str, dict]:
    need_by_id: dict[str, dict] = {}
    seen_gold: set[str] = set()
    for lineno, obj in rows:
        path = _label(FILE_NEEDS, lineno)
        check_keys(report, "needs.schema", path, obj, NEED_REQUIRED_KEYS, NEED_ALLOWED_KEYS)
        nid = obj.get("need_id")
        if not is_nonempty_str(nid) or not ID_PATTERNS["need_id"].match(str(nid)):
            report.error("needs.need_id", path, "need_id must match ^n_[a-z0-9]{4,}$ (opaque)")
            nid = None
        elif nid in need_by_id:
            report.error("needs.need_id", path, f"duplicate need_id {nid!r}")
            nid = None
        if obj.get("split") not in SPLIT_VALUES:
            report.error("needs.schema", path, f"split must be one of {SPLIT_VALUES}")
        for field in ("scenario", "intent_category", "expected_answer_type"):
            if not is_nonempty_str(obj.get(field)):
                report.error("needs.schema", path, f"{field} must be a non-empty string")
        if obj.get("intent_type") not in INTENT_TYPES:
            report.error("needs.schema", path, f"intent_type must be one of {INTENT_TYPES}")
        formal_qid = obj.get("formal_query_id")
        if not is_nonempty_str(formal_qid) or not ID_PATTERNS["query_id"].match(formal_qid):
            report.error("needs.schema", path, "formal_query_id must be a query_id")
        if obj.get("answerability") not in ANSWERABILITY_VALUES:
            report.error("needs.schema", path, f"answerability must be one of {ANSWERABILITY_VALUES}")
        elif obj.get("answerability") != "answerable":
            report.error("needs.answerability", path, "mini-set needs must be answerable")
        validate_constraints(report, path, obj.get("constraints"), None)
        gold = obj.get("gold_doc_ids")
        if not isinstance(gold, list) or any(not is_nonempty_str(g) for g in gold):
            report.error("needs.gold_doc_ids", path, "gold_doc_ids must be an array of doc_ids")
        else:
            if len(gold) != 1:
                report.error("needs.gold_doc_ids", path, "mini-set requires exactly one gold passage per need")
            if len(set(gold)) != len(gold):
                report.error("needs.gold_doc_ids", path, "gold_doc_ids must be unique")
            for g in gold:
                if g not in doc_by_id:
                    report.error("needs.gold_doc_ids", path, f"gold doc_id {g!r} is not in corpus.jsonl")
                if g in seen_gold:
                    report.error("needs.gold_doc_ids", path, f"gold doc_id {g!r} is assigned to more than one need")
                seen_gold.add(g)
        tags = obj.get("difficulty_tags")
        if tags is not None and (not isinstance(tags, list) or any(not isinstance(t, str) for t in tags)):
            report.error("needs.schema", path, "difficulty_tags must be an array of strings when present")
        prov = obj.get("provenance")
        if not isinstance(prov, dict):
            report.error("needs.provenance", path, "provenance must be an object")
        else:
            if check_keys(report, "needs.provenance", f"{path}.provenance", prov, NEED_PROVENANCE_KEYS):
                if not is_nonempty_str(prov["author_id"]) or not PSEUDONYM_RE.match(prov["author_id"]):
                    report.error("needs.provenance", path, "author_id must be a pseudonymous code")
                if prov["authoring_method"] not in GENERATOR_METHODS:
                    report.error("needs.provenance", path, f"authoring_method must be one of {GENERATOR_METHODS}")
                if not is_iso_date(prov["created_at"]):
                    report.error("needs.provenance", path, "created_at must be YYYY-MM-DD")
        if nid is not None:
            need_by_id[nid] = obj
    if len(rows) != EXPECTED_NEEDS:
        report.error("needs.count", FILE_NEEDS, f"expected {EXPECTED_NEEDS} needs, found {len(rows)}")
    if len(seen_gold) != EXPECTED_GOLD:
        report.error("needs.gold_count", FILE_NEEDS, f"expected {EXPECTED_GOLD} distinct gold passages, found {len(seen_gold)}")
    return need_by_id


# ---- query_metadata + text rules -------------------------------------------
def _markers_valid(markers: Any) -> bool:
    if not isinstance(markers, list) or not markers:
        return False
    for m in markers:
        if isinstance(m, str):
            if not m.strip():
                return False
        elif isinstance(m, dict):
            if not m or any(not is_nonempty_str(v) for v in m.values()):
                return False
        else:
            return False
    return True


def _other_arrays_empty(report: Report, path: str, ev: dict, allowed: str | None) -> None:
    for key in EDIT_KEYS:
        if key == allowed:
            continue
        val = ev.get(key)
        if isinstance(val, list) and val:
            report.error("metadata.edit_evidence", path, f"{key} must be empty for this variant")
        elif not isinstance(val, list):
            report.error("metadata.edit_evidence", path, f"edit_evidence.{key} must be an array")


def _check_english_mix_latin_outside_spans(
    report: Report, path: str, text: str, spans: list, surfaces: list[str],
) -> None:
    masked_chars = list(text)
    ranges: list[tuple[int, int]] = []
    for sp in spans:
        if isinstance(sp, dict) and is_int(sp.get("start_char")) and is_int(sp.get("end_char")):
            s, e = sp["start_char"], sp["end_char"]
            if 0 <= s < e <= len(text):
                ranges.append((s, e))
    for s, e in ranges:
        for i in range(s, e):
            masked_chars[i] = " "
    masked = mask_protected("".join(masked_chars), surfaces)
    latin = sorted({ch for ch in masked if ("A" <= ch <= "Z") or ("a" <= ch <= "z")})
    if latin:
        report.error(
            "script.unexpected_latin", path,
            f"Latin letters are forbidden in english_mix outside recorded English spans/protected entities: {''.join(latin)}",
        )


def check_metadata(
    report: Report, rows: list[tuple[int, dict]], query_by_id: dict[str, dict],
    need_by_id: dict[str, dict],
) -> dict[str, dict]:
    meta_by_id: dict[str, dict] = {}
    # First pass: schema + index.
    for lineno, obj in rows:
        path = _label(FILE_METADATA, lineno)
        check_keys(report, "metadata.schema", path, obj, METADATA_KEYS)
        qid = obj.get("query_id")
        if not is_nonempty_str(qid) or not ID_PATTERNS["query_id"].match(str(qid)):
            report.error("metadata.query_id", path, "query_id must be a query_id")
            continue
        if qid in meta_by_id:
            report.error("metadata.query_id", path, f"duplicate metadata row for query_id {qid!r}")
            continue
        meta_by_id[qid] = obj
        if qid not in query_by_id:
            report.error("metadata.query_id", path, f"query_id {qid!r} not found in queries.jsonl")
        nid = obj.get("need_id")
        need = need_by_id.get(nid) if isinstance(nid, str) else None
        if not need:
            report.error("metadata.need_id", path, f"unknown need_id {nid!r}")
        elif obj.get("split") != need.get("split"):
            report.error("metadata.split", path, "split must match the need's split")
        variant = obj.get("variant")
        if variant not in VARIANTS:
            report.error("metadata.variant", path, f"variant must be one of {VARIANTS}")
        elif obj.get("derived_from") != SOURCE_FORM[variant]:
            report.error(
                "metadata.derived_from", path,
                f"derived_from for {variant!r} (query {qid}) must be "
                f"{SOURCE_FORM[variant]!r} (source-form graph)",
            )
        gen = obj.get("generator")
        if not isinstance(gen, dict):
            report.error("metadata.generator", path, "generator must be an object")
        elif check_keys(report, "metadata.generator", f"{path}.generator", gen, GENERATOR_KEYS):
            if gen["method"] not in GENERATOR_METHODS:
                report.error("metadata.generator", path, f"generator.method must be one of {GENERATOR_METHODS}")
            if gen["method"] != "human":
                report.error("metadata.generator", path, "mini-set queries are human-written; generator.method must be 'human'")
            if gen["method"] == "human":
                for k in ("model_id", "model_revision", "prompt_version"):
                    if gen[k] is not None:
                        report.error("metadata.generator", path, f"{k} must be null when generator.method is 'human'")
        ev = obj.get("edit_evidence")
        if not isinstance(ev, dict):
            report.error("metadata.edit_evidence", path, "edit_evidence must be an object")
        else:
            if check_keys(report, "metadata.edit_evidence", f"{path}.edit_evidence", ev, EDIT_KEYS):
                for k in EDIT_KEYS:
                    if not isinstance(ev[k], list):
                        report.error("metadata.edit_evidence", path, f"edit_evidence.{k} must be an array")
        if not is_int(obj.get("whitespace_token_count"), 0):
            report.error("metadata.counts", path, "whitespace_token_count must be a non-negative integer")
        if not is_int(obj.get("char_length"), 0):
            report.error("metadata.counts", path, "char_length must be a non-negative integer")
        if obj.get("validation_status") not in VALIDATION_STATUS:
            report.error("metadata.validation_status", path, f"validation_status must be one of {VALIDATION_STATUS}")
        elif obj.get("validation_status") == "failed":
            report.error("metadata.validation_status", path, "validation_status 'failed' blocks the item")
        q = query_by_id.get(qid)
        if q and isinstance(q.get("text"), str):
            text = q["text"]
            if obj.get("char_length") != len(text):
                report.error("metadata.counts", path, f"char_length must be {len(text)} (Unicode code points)")
            if obj.get("whitespace_token_count") != len(text.split()):
                report.error("metadata.counts", path, f"whitespace_token_count must be {len(text.split())}")
    if len(rows) != EXPECTED_QUERIES:
        report.error("metadata.count", FILE_METADATA, f"expected {EXPECTED_QUERIES} rows, found {len(rows)}")
    if len(meta_by_id) != EXPECTED_QUERIES:
        report.error("metadata.count", FILE_METADATA, f"expected {EXPECTED_QUERIES} unique query_ids, found {len(meta_by_id)}")
    # Every query in queries.jsonl must have metadata and vice versa.
    for qid in sorted(query_by_id):
        if qid not in meta_by_id:
            report.error("metadata.coverage", FILE_METADATA, f"query_id {qid!r} in queries.jsonl has no metadata row")

    # Group by need and check 5-variant completeness / formal link.
    by_need: dict[str, dict[str, str]] = {}
    for qid, meta in meta_by_id.items():
        nid = meta.get("need_id")
        variant = meta.get("variant")
        if isinstance(nid, str) and variant in VARIANTS:
            by_need.setdefault(nid, {})
            if variant in by_need[nid]:
                report.error("metadata.completeness", FILE_METADATA, f"need {nid!r} has duplicate variant {variant!r}")
            else:
                by_need[nid][variant] = qid
    for nid, need in need_by_id.items():
        vmap = by_need.get(nid, {})
        missing = [v for v in VARIANTS if v not in vmap]
        if missing:
            report.error("metadata.completeness", nid, f"missing variant(s) for need: {missing}")
        extra = [v for v in vmap if v not in VARIANTS]
        if extra:
            report.error("metadata.completeness", nid, f"unknown variants for need: {extra}")
        fqid = vmap.get("formal")
        if fqid is None:
            report.error("metadata.formal_link", nid, "need has no formal query metadata")
        elif fqid != need.get("formal_query_id"):
            report.error("metadata.formal_link", nid, "needs.formal_query_id does not match the need's formal metadata row")
    for nid in by_need:
        if nid not in need_by_id:
            report.error("metadata.need_id", FILE_METADATA, f"metadata references unknown need_id {nid!r}")

    # Text-rule checks per need (formal source first).
    for nid, need in need_by_id.items():
        vmap = by_need.get(nid, {})
        surfaces = get_protected_surfaces(need)
        formal_text = None
        if "formal" in vmap and vmap["formal"] in query_by_id:
            ft = query_by_id[vmap["formal"]].get("text")
            if isinstance(ft, str):
                formal_text = ft
        if formal_text is not None:
            for c in need.get("constraints", []) or []:
                if isinstance(c, dict) and is_nonempty_str(c.get("protected_surface")):
                    if c["protected_surface"] not in formal_text:
                        report.error(
                            "needs.protected_surface", nid,
                            f"protected_surface {c['protected_surface']!r} does not occur verbatim in the formal query",
                        )
        coll_text = None
        if "colloquial" in vmap and vmap["colloquial"] in query_by_id:
            ct = query_by_id[vmap["colloquial"]].get("text")
            if isinstance(ct, str):
                coll_text = ct
        for variant in VARIANTS:
            qid = vmap.get(variant)
            if not qid or qid not in query_by_id:
                continue
            text = query_by_id[qid].get("text")
            meta = meta_by_id.get(qid, {})
            path = f"{nid}/{variant}/{qid}"
            if not isinstance(text, str):
                continue
            ev = meta.get("edit_evidence")
            ev_ok = isinstance(ev, dict) and all(isinstance(ev.get(k), list) for k in EDIT_KEYS)
            check_script_and_digits(report, path, variant, text, surfaces)
            if variant == "formal":
                if ev_ok:
                    _other_arrays_empty(report, path, ev, None)
                check_no_latin(report, path, text, surfaces)
            elif variant == "colloquial":
                if ev_ok:
                    _other_arrays_empty(report, path, ev, "colloquial_markers")
                    if not _markers_valid(ev["colloquial_markers"]):
                        report.error(
                            "colloquial.markers", path,
                            "colloquial_markers must be a non-empty array of non-empty strings/objects (formal→colloquial inventory)",
                        )
                check_no_latin(report, path, text, surfaces)
                for s in surfaces:
                    if s not in text:
                        report.error("colloquial.protected", path, f"protected surface {s!r} is not preserved verbatim")
            elif variant == "typo":
                if ev_ok:
                    _other_arrays_empty(report, path, ev, "typo_ops")
                if formal_text is not None and ev_ok:
                    validate_typo_ops(report, path, formal_text, text, ev["typo_ops"], surfaces)
                check_no_latin(report, path, text, surfaces)
                for s in surfaces:
                    if s not in text:
                        report.error("typo.protected", path, f"protected surface {s!r} is not preserved verbatim")
            elif variant == "english_mix":
                if ev_ok:
                    _other_arrays_empty(report, path, ev, "english_spans")
                if formal_text is not None and ev_ok:
                    validate_english_spans(report, path, formal_text, text, ev["english_spans"], surfaces)
                    _check_english_mix_latin_outside_spans(report, path, text, ev["english_spans"], surfaces)
            elif variant == "finglish":
                if ev_ok:
                    _other_arrays_empty(report, path, ev, "finglish_notes")
                if coll_text is None:
                    report.error("finglish.source", path, "cannot validate finglish without the need's colloquial source text")
                elif ev_ok:
                    validate_finglish(report, path, coll_text, text, ev["finglish_notes"], surfaces)
    return meta_by_id


# ---- qrels ------------------------------------------------------------------
def check_qrels(
    report: Report, rows: list[tuple[int, dict]], need_by_id: dict[str, dict],
    doc_by_id: dict[str, dict],
) -> None:
    pair_to_line: dict[tuple[str, str], int] = {}
    q_by_need: dict[str, set[str]] = {}
    all_gold: set[str] = set()
    for lineno, obj in rows:
        path = _label(FILE_QRELS, lineno)
        check_keys(report, "qrels.schema", path, obj, QREL_KEYS)
        nid, did, rel = obj.get("need_id"), obj.get("doc_id"), obj.get("relevance")
        if not isinstance(nid, str) or nid not in need_by_id:
            report.error("qrels.need_id", path, f"unknown need_id {nid!r}")
        if not isinstance(did, str) or did not in doc_by_id:
            report.error("qrels.doc_id", path, f"unknown doc_id {did!r}")
        if not (isinstance(rel, int) and not isinstance(rel, bool) and rel == 1):
            report.error("qrels.relevance", path, "relevance must be integer 1")
        if isinstance(nid, str) and isinstance(did, str):
            if (nid, did) in pair_to_line:
                report.error("qrels.duplicate", path, f"duplicate (need_id, doc_id) pair {nid!r}/{did!r}")
            else:
                pair_to_line[(nid, did)] = lineno
                q_by_need.setdefault(nid, set()).add(did)
                if nid in need_by_id and did not in (need_by_id[nid].get("gold_doc_ids") or []):
                    report.error("qrels.distractor", path, f"doc_id {did!r} is not a gold doc for need {nid!r}")
                all_gold.add(did)
    if len(rows) != EXPECTED_GOLD:
        report.error("qrels.count", FILE_QRELS, f"expected {EXPECTED_GOLD} qrel rows, found {len(rows)}")
    for nid, need in need_by_id.items():
        want = set(need.get("gold_doc_ids") or []) if isinstance(need.get("gold_doc_ids"), list) else set()
        got = q_by_need.get(nid, set())
        if want != got:
            report.error("qrels.integrity", nid, f"qrels doc set {sorted(got)} != needs gold_doc_ids {sorted(want)}")
    if len(all_gold) != EXPECTED_GOLD:
        report.error("qrels.gold_count", FILE_QRELS, f"expected {EXPECTED_GOLD} distinct gold docs in qrels, found {len(all_gold)}")


# ---- splits -----------------------------------------------------------------
def check_splits(
    report: Report, splits_obj: dict | None, need_by_id: dict[str, dict],
) -> None:
    if splits_obj is None:
        return
    path = FILE_SPLITS
    if not check_keys(report, "splits.schema", path, splits_obj, SPLIT_KEYS):
        return
    if not is_nonempty_str(splits_obj["version"]):
        report.error("splits.schema", path, "version must be a non-empty string")
    if splits_obj["group_key"] != "need_id":
        report.error("splits.schema", path, "group_key must be 'need_id'")
    if not is_nonempty_str(splits_obj["seed"]):
        report.error("splits.schema", path, "seed must be a non-empty recorded seed")
    splits = splits_obj["splits"]
    if not isinstance(splits, dict):
        report.error("splits.schema", path, "splits must be an object")
        return
    unknown_keys = sorted(set(splits) - set(SPLIT_VALUES))
    if unknown_keys:
        report.error("splits.schema", path, f"unknown split names: {unknown_keys}")
    where: dict[str, str] = {}
    for sname in SPLIT_VALUES:
        ids = splits.get(sname, [])
        if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
            report.error("splits.schema", path, f"splits.{sname} must be an array of need_ids")
            continue
        if len(set(ids)) != len(ids):
            report.error("splits.schema", path, f"splits.{sname} contains duplicate need_ids")
        for nid in ids:
            if nid in where:
                report.error("splits.partition", path, f"need {nid!r} appears in more than one split ({where[nid]}, {sname})")
            else:
                where[nid] = sname
            if nid not in need_by_id:
                report.error("splits.partition", path, f"unknown need_id {nid!r} in splits.{sname}")
    for nid, need in need_by_id.items():
        if nid not in where:
            report.error("splits.partition", path, f"need {nid!r} does not appear in any split list")
        elif where[nid] != need.get("split"):
            report.error("splits.mismatch", path, f"need {nid!r} is in splits.{where[nid]} but needs.split={need.get('split')!r}")
    nonempty = [s for s in SPLIT_VALUES if isinstance(splits.get(s), list) and splits.get(s)]
    if len(nonempty) != 1:
        report.error("splits.single_split", path, f"mini-set must use exactly one split list; non-empty: {nonempty}")
    elif need_by_id and any(n.get("split") != nonempty[0] for n in need_by_id.values()):
        report.error("splits.single_split", path, "all needs must be in the single mini-set split")


# ---- working/corpus_review.jsonl --------------------------------------------
def check_corpus_review(
    report: Report, rows: list[tuple[int, dict]], doc_by_id: dict[str, dict],
    need_by_id: dict[str, dict],
) -> None:
    gold_set: set[str] = set()
    for n in need_by_id.values():
        if isinstance(n.get("gold_doc_ids"), list):
            gold_set.update(x for x in n["gold_doc_ids"] if isinstance(x, str))
    seen: set[str] = set()
    for lineno, obj in rows:
        path = _label(FILE_CORPUS_REVIEW, lineno)
        if not check_keys(report, "corpus_review.schema", path, obj, CORPUS_REVIEW_KEYS):
            continue
        did = obj["doc_id"]
        if not isinstance(did, str) or did not in doc_by_id:
            report.error("corpus_review.doc_id", path, f"unknown doc_id {did!r}")
            continue
        if did in seen:
            report.error("corpus_review.doc_id", path, f"duplicate review row for doc_id {did!r}")
        seen.add(did)
        if not is_nonempty_str(obj["reviewer_id"]) or not PSEUDONYM_RE.match(obj["reviewer_id"]):
            report.error("corpus_review.reviewer", path, "reviewer_id must be a pseudonymous code")
        rule_ids = obj["rule_ids"]
        if (
            not isinstance(rule_ids, list) or not rule_ids
            or any(not (isinstance(r, int) and not isinstance(r, bool) and 1 <= r <= 5) for r in rule_ids)
            or len(set(rule_ids)) != len(rule_ids)
        ):
            report.error("corpus_review.rules", path, "rule_ids must be a non-empty unique subset of 1..5")
        for bkey in ("rule_fidelity", "no_rule_contradiction", "answers_any_need", "copies_query_wording"):
            if not is_bool(obj[bkey]):
                report.error("corpus_review.schema", path, f"{bkey} must be boolean")
        if not isinstance(obj["notes"], str):
            report.error("corpus_review.schema", path, "notes must be a string")
        if obj["decision"] != "accept":
            report.error("corpus_review.decision", path, f"passage review decision must be 'accept', found {obj['decision']!r}")
        if obj["rule_fidelity"] is not True:
            report.error("corpus_review.fidelity", path, "rule_fidelity must be true")
        if obj["no_rule_contradiction"] is not True:
            report.error("corpus_review.contradiction", path, "no_rule_contradiction must be true")
        if obj["copies_query_wording"] is not False:
            report.error("corpus_review.copying", path, "copies_query_wording must be false")
        is_gold = did in gold_set
        if is_gold and obj["answers_any_need"] is not True:
            report.error("corpus_review.role", path, "gold passage must have answers_any_need: true")
        if not is_gold and obj["answers_any_need"] is not False:
            report.error("corpus_review.role", path, "near-miss distractor must have answers_any_need: false (must not answer any need)")
    for did in sorted(set(doc_by_id) - seen):
        report.error("corpus_review.missing", FILE_CORPUS_REVIEW, f"missing human review row for doc_id {did!r}")
    if len(rows) != EXPECTED_PASSAGES:
        report.error("corpus_review.count", FILE_CORPUS_REVIEW, f"expected {EXPECTED_PASSAGES} review rows, found {len(rows)}")


# ---- provenance.json --------------------------------------------------------
def check_provenance(
    report: Report, prov: dict | None, *, need_by_id: dict[str, dict],
    query_by_id: dict[str, dict], meta_by_id: dict[str, dict], doc_by_id: dict[str, dict],
) -> None:
    if prov is None:
        return
    path = FILE_PROVENANCE
    check_keys(report, "provenance.schema", path, prov, PROVENANCE_KEYS)
    if not is_nonempty_str(prov.get("benchmark_name")):
        report.error("provenance.schema", path, "benchmark_name must be a non-empty string")
    if not is_nonempty_str(prov.get("semantic_version")):
        report.error("provenance.schema", path, "semantic_version must be a non-empty string")
    if prov.get("schema_version") != SCHEMA_VERSION:
        report.error("provenance.schema", path, f"schema_version must be {SCHEMA_VERSION!r}")
    if not is_iso_date(prov.get("release_date")):
        report.error("provenance.schema", path, "release_date must be YYYY-MM-DD")
    if not is_iso_date(prov.get("corpus_snapshot_date")):
        report.error("provenance.schema", path, "corpus_snapshot_date must be YYYY-MM-DD")
    ch = prov.get("corpus_snapshot_hash")
    if ch is not None and not is_nonempty_str(ch):
        report.error("provenance.schema", path, "corpus_snapshot_hash must be null or a non-empty string")
    srcs = prov.get("source_domains_or_licences")
    if not isinstance(srcs, list) or not srcs or any(not is_nonempty_str(s) for s in srcs):
        report.error("provenance.schema", path, "source_domains_or_licences must be a non-empty array of strings")
    if not is_nonempty_str(prov.get("annotation_protocol_version")):
        report.error("provenance.schema", path, "annotation_protocol_version must be a non-empty string")
    if not isinstance(prov.get("generator_judge_models"), list):
        report.error("provenance.schema", path, "generator_judge_models must be an array")

    vs = prov.get("validation_summary")
    if not isinstance(vs, dict):
        report.error("provenance.schema", path, "validation_summary must be an object")
    else:
        if not isinstance(vs.get("rounds"), list):
            report.error("provenance.schema", path, "validation_summary.rounds must be an array")
        if not isinstance(vs.get("notes"), str):
            report.error("provenance.schema", path, "validation_summary.notes must be a string")
        if "iaa" not in vs:
            report.error("provenance.schema", path, "validation_summary.iaa is required (null allowed)")

    lims = prov.get("known_limitations")
    if not isinstance(lims, list) or not lims or any(not is_nonempty_str(s) for s in lims):
        report.error("provenance.limitations", path, "known_limitations must be a non-empty array of strings")
    else:
        joined = " ".join(lims).lower()
        if not ("finglish" in joined and "spelling" in joined and ("understate" in joined or "single" in joined)):
            report.error(
                "provenance.limitations", path,
                "known_limitations must record the accepted Finglish single-spelling-convention limitation",
            )
    if not isinstance(prov.get("tie_breaking_aggregation_constants"), dict):
        report.error("provenance.schema", path, "tie_breaking_aggregation_constants must be an object")
    cm = prov.get("checksum_manifest")
    if not isinstance(cm, dict) or cm.get("status") != "deferred_to_30_need_scale":
        report.error(
            "provenance.schema", path,
            "checksum_manifest must record {'status': 'deferred_to_30_need_scale'} (mini-set limit)",
        )
    if prov.get("mini_set_limits") != EXPECTED_LIMITS:
        report.error("provenance.limits", path, "mini_set_limits must equal the approved 2026-12-26 mini-set limits block")
    if prov.get("conventions") != EXPECTED_CONVENTIONS:
        report.error("provenance.conventions", path, "conventions must equal the approved Finglish/digits conventions block")

    counts = prov.get("counts")
    gold_set: set[str] = set()
    for n in need_by_id.values():
        if isinstance(n.get("gold_doc_ids"), list):
            gold_set.update(x for x in n["gold_doc_ids"] if isinstance(x, str))
    expected_counts = {
        "needs": len(need_by_id),
        "queries": len(query_by_id),
        "variants": EXPECTED_VARIANTS,
        "passages": len(doc_by_id),
        "gold_passages": len(gold_set),
        "distractor_passages": len(doc_by_id) - len(gold_set),
        "by_split": dict(Counter(str(n.get("split")) for n in need_by_id.values())),
        "by_variant": dict(Counter(str(m.get("variant")) for m in meta_by_id.values())),
        "by_scenario": dict(Counter(str(n.get("scenario")) for n in need_by_id.values())),
        "by_doc_type": dict(Counter(str(d.get("doc_type")) for d in doc_by_id.values())),
    }
    if not isinstance(counts, dict):
        report.error("provenance.counts", path, "counts must be an object")
    else:
        if set(counts) != COUNT_KEYS:
            missing = sorted(COUNT_KEYS - set(counts))
            extra = sorted(set(counts) - COUNT_KEYS)
            report.error("provenance.counts", path, f"counts keys mismatch; missing={missing} extra={extra}")
        else:
            for k in ("needs", "queries", "variants", "passages", "gold_passages", "distractor_passages"):
                if counts.get(k) != expected_counts[k]:
                    report.error("provenance.counts", path, f"counts.{k} must be {expected_counts[k]} (actual data), found {counts.get(k)!r}")
            for k in ("by_split", "by_variant", "by_scenario", "by_doc_type"):
                if counts.get(k) != expected_counts[k]:
                    report.error("provenance.counts", path, f"counts.{k} must be {expected_counts[k]} (actual data), found {counts.get(k)!r}")
