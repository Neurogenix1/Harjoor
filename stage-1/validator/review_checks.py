"""Human-validation and adjudication checks for the Stage 1 mini-set."""
from __future__ import annotations

from typing import Any

from common import (
    ADJUDICATION_DECISIONS,
    ADJUDICATION_KEYS,
    EQUIVALENCE_REQUIRED,
    ERROR_FLAGS,
    FILE_ADJUDICATION,
    FILE_VALIDATION,
    NON_FORMAL_VARIANTS,
    PROTOCOLS,
    RATING_KEYS,
    VALIDATION_KEYS,
    VARIANT_ONLY_REQUIRED,
    Report,
    check_keys,
    is_bool,
    is_int,
    is_iso_date,
    is_nonempty_str,
    is_rating_1_5,
    PSEUDONYM_RE,
)

BOOL_RATINGS = {"intent_preserved", "constraint_preservation", "typo_reads_accidental"}
NUMERIC_RATINGS = set(RATING_KEYS) - BOOL_RATINGS


def _valid_pseudonym(v: Any) -> bool:
    return is_nonempty_str(v) and bool(PSEUDONYM_RE.match(v))


def _check_ratings(report: Report, path: str, ratings: Any, protocol: str, variant: str) -> bool:
    if not isinstance(ratings, dict):
        report.error("validation.ratings", path, "ratings must be an object")
        return False
    ok = True
    if set(ratings) != set(RATING_KEYS):
        missing = sorted(set(RATING_KEYS) - set(ratings))
        extra = sorted(set(ratings) - set(RATING_KEYS))
        report.error("validation.ratings", path, f"ratings keys mismatch; missing={missing} extra={extra}")
        return False
    for key in RATING_KEYS:
        val = ratings[key]
        if val is None:
            continue
        if key in BOOL_RATINGS:
            if not is_bool(val):
                report.error("validation.ratings", path, f"{key} must be boolean or null")
                ok = False
        else:
            if not is_rating_1_5(val):
                report.error("validation.ratings", path, f"{key} must be an integer 1-5 or null")
                ok = False
    if protocol == "interpretability_variant_only":
        required = VARIANT_ONLY_REQUIRED.get(variant)
        if required is None:
            report.error("validation.protocol", path, f"protocol not applicable to variant {variant!r}")
            return False
        for key in RATING_KEYS:
            if key in required:
                if ratings[key] is None:
                    report.error("validation.ratings", path, f"{protocol} for {variant} requires {key}")
                    ok = False
            elif ratings[key] is not None:
                report.error("validation.ratings", path, f"{key} must be null in {protocol} for {variant}")
                ok = False
    elif protocol == "equivalence_side_by_side":
        for key in RATING_KEYS:
            if key in EQUIVALENCE_REQUIRED:
                if ratings[key] is None:
                    report.error("validation.ratings", path, f"{protocol} requires {key}")
                    ok = False
            elif ratings[key] is not None:
                report.error("validation.ratings", path, f"{key} must be null in {protocol}")
                ok = False
    return ok


def check_adjudication(
    report: Report, rows: list[tuple[int, dict]], meta_by_id: dict[str, dict],
    validation_keys: set[tuple[str, str, int, str]],
) -> list[dict]:
    out: list[dict] = []
    seen_ids: set[str] = set()
    for lineno, obj in rows:
        path = f"{FILE_ADJUDICATION}:{lineno}"
        if not check_keys(report, "adjudication", path, obj, ADJUDICATION_KEYS):
            continue
        ok = True
        aid = obj["adjudication_id"]
        if not is_nonempty_str(aid):
            report.error("adjudication", path, "adjudication_id must be a non-empty string")
            ok = False
        elif aid in seen_ids:
            report.error("adjudication", path, f"duplicate adjudication_id {aid!r}")
            ok = False
        else:
            seen_ids.add(aid)
        qid = obj["query_id"]
        meta = meta_by_id.get(qid) if isinstance(qid, str) else None
        if not meta:
            report.error("adjudication", path, f"unknown query_id {qid!r}")
            ok = False
        elif meta.get("variant") == "formal":
            report.error("adjudication", path, "adjudication must reference a non-formal query")
            ok = False
        if not _valid_pseudonym(obj["adjudicator_id"]):
            report.error("adjudication", path, "adjudicator_id must be a non-empty pseudonymous code")
            ok = False
        if obj["final_decision"] not in ADJUDICATION_DECISIONS:
            report.error("adjudication", path, f"final_decision must be one of {ADJUDICATION_DECISIONS}")
            ok = False
        if not is_nonempty_str(obj["reason"]):
            report.error("adjudication", path, "reason must be a non-empty string")
            ok = False
        if not is_iso_date(obj["created_at"]):
            report.error("adjudication", path, "created_at must be YYYY-MM-DD")
            ok = False
        orig = obj["original_rows"]
        if not isinstance(orig, list) or not orig:
            report.error("adjudication", path, "original_rows must be a non-empty array")
            ok = False
        else:
            for j, ref in enumerate(orig):
                rpath = f"{path}.original_rows[{j}]"
                if not isinstance(ref, dict) or set(ref) != {"rater_id", "round", "protocol"}:
                    report.error("adjudication", rpath, "original row reference must have keys rater_id, round, protocol")
                    ok = False
                    continue
                key = (qid, ref["rater_id"], ref["round"], ref["protocol"])
                if not all(isinstance(x, (str, int)) for x in key) or key not in validation_keys:
                    report.error("adjudication", rpath, f"original row reference {key!r} does not match a validation row")
                    ok = False
        if ok:
            out.append(obj)
    return out


def check_validation(
    report: Report, rows: list[tuple[int, dict]], meta_by_id: dict[str, dict],
    adjudications: list[dict],
) -> None:
    recs: list[dict] = []
    seen_keys: set[tuple[str, str, int, str]] = set()
    for lineno, obj in rows:
        path = f"{FILE_VALIDATION}:{lineno}"
        if not check_keys(report, "validation", path, obj, VALIDATION_KEYS):
            continue
        schema_ok = True
        qid = obj["query_id"]
        meta = meta_by_id.get(qid) if isinstance(qid, str) else None
        if not meta:
            report.error("validation.query_id", path, f"unknown query_id {qid!r}")
            schema_ok = False
        else:
            variant = meta.get("variant")
            if variant == "formal":
                report.error("validation.query_id", path, "validation rows are required only for non-formal variants; formal is the anchor")
                schema_ok = False
            elif variant not in NON_FORMAL_VARIANTS:
                report.error("validation.query_id", path, f"unknown variant {variant!r}")
                schema_ok = False
        variant = meta.get("variant") if meta else None
        rnd = obj["round"]
        if not is_int(rnd, 1):
            report.error("validation.round", path, "round must be a positive integer")
            schema_ok = False
        if not _valid_pseudonym(obj["rater_id"]):
            report.error("validation.rater_id", path, "rater_id must be a non-empty pseudonymous code")
            schema_ok = False
        if not is_nonempty_str(obj["rater_background"]):
            report.error("validation.rater_background", path, "rater_background must be a non-empty string")
            schema_ok = False
        protocol = obj["protocol"]
        if protocol not in PROTOCOLS:
            report.error("validation.protocol", path, f"protocol must be one of {PROTOCOLS}")
            schema_ok = False
        if not is_bool(obj["accept"]):
            report.error("validation.accept", path, "accept must be boolean")
            schema_ok = False
        if not isinstance(obj["notes"], str):
            report.error("validation.notes", path, "notes must be a string")
            schema_ok = False
        flags = obj["error_flags"]
        if not isinstance(flags, list) or any(not isinstance(f, str) for f in flags):
            report.error("validation.error_flags", path, "error_flags must be an array of strings")
            schema_ok = False
            flags_list: list[str] = []
        else:
            flags_list = list(flags)
            if len(set(flags_list)) != len(flags_list):
                report.error("validation.error_flags", path, "error_flags contains duplicates")
                schema_ok = False
            bad = [f for f in flags_list if f not in ERROR_FLAGS]
            if bad:
                report.error("validation.error_flags", path, f"unknown error_flags: {bad}")
                schema_ok = False
        ratings = obj["ratings"]
        if protocol in PROTOCOLS and variant in NON_FORMAL_VARIANTS:
            ratings_ok = _check_ratings(report, path, ratings, protocol, variant)
            if not ratings_ok:
                schema_ok = False
        elif not isinstance(ratings, dict):
            ratings_ok = False
            schema_ok = False
        key = (qid, obj["rater_id"], rnd, protocol)
        if all(isinstance(x, (str, int)) for x in key) and isinstance(rnd, int):
            if key in seen_keys:
                report.error("validation.duplicate", path, f"duplicate validation row key {key!r}")
                schema_ok = False
            seen_keys.add(key)
        rec = {
            "path": path, "query_id": qid, "round": rnd, "rater_id": obj["rater_id"],
            "protocol": protocol, "variant": variant, "accept": obj["accept"],
            "error_flags": flags_list, "ratings": ratings if isinstance(ratings, dict) else {},
            "schema_ok": schema_ok,
        }
        recs.append(rec)

    # Group and evaluate current-round cleanliness.
    by_qp: dict[tuple[str, str], list[dict]] = {}
    for rec in recs:
        if isinstance(rec["query_id"], str) and rec["protocol"] in PROTOCOLS and isinstance(rec["round"], int):
            by_qp.setdefault((rec["query_id"], rec["protocol"]), []).append(rec)

    non_formal = sorted(
        qid for qid, m in meta_by_id.items() if m.get("variant") in NON_FORMAL_VARIANTS
    )
    dirty: dict[str, list[str]] = {}
    for qid in non_formal:
        variant = meta_by_id[qid].get("variant")
        for protocol in PROTOCOLS:
            group = by_qp.get((qid, protocol), [])
            if not group:
                msg = f"missing {protocol} validation row(s)"
                dirty.setdefault(qid, []).append(msg)
                report.error("validation.missing", qid, msg)
                continue
            max_round = max(r["round"] for r in group)
            current = [r for r in group if r["round"] == max_round]
            for r in current:
                reason = _unclean_reason(r, protocol, variant)
                if reason:
                    dirty.setdefault(qid, []).append(
                        f"{protocol} round {max_round} ({r['rater_id']}): {reason}"
                    )
            if len(current) > 1:
                sigs = set()
                for r in current:
                    if protocol == "equivalence_side_by_side":
                        sigs.add((
                            r["accept"], tuple(sorted(r["error_flags"])),
                            r["ratings"].get("intent_preserved"),
                            r["ratings"].get("constraint_preservation"),
                        ))
                    else:
                        sigs.add((
                            r["accept"], tuple(sorted(r["error_flags"])),
                            r["ratings"].get("typo_reads_accidental"),
                        ))
                if len(sigs) > 1:
                    dirty.setdefault(qid, []).append(
                        f"{protocol} round {max_round}: current raters disagree on acceptance/flags/MUST checks"
                    )

    adj_by_q: dict[str, list[dict]] = {}
    for a in adjudications:
        adj_by_q.setdefault(a["query_id"], []).append(a)

    for qid in non_formal:
        meta = meta_by_id[qid]
        status = meta.get("validation_status")
        adj = adj_by_q.get(qid, [])
        accepts = [a for a in adj if a["final_decision"] == "accept"]
        reasons = dirty.get(qid, [])
        if reasons:
            if not accepts:
                report.error(
                    "validation.unresolved", qid,
                    "current validation rows need adjudication but no accepting adjudication record exists: "
                    + "; ".join(reasons[:4]),
                )
            elif status != "adjudicated":
                report.error(
                    "validation.status", qid,
                    "validation_status must be 'adjudicated' when an adjudication resolves validation flags/disagreement",
                )
        else:
            if adj and not accepts:
                report.error(
                    "validation.adjudication", qid,
                    "adjudication record(s) exist for this query but none has final_decision 'accept'",
                )
            if status == "failed":
                report.error("validation.status", qid, "validation_status 'failed' blocks the item")
            elif status == "adjudicated":
                if not accepts:
                    report.error("validation.status", qid, "validation_status 'adjudicated' requires an accepting adjudication record")
            elif status == "passed":
                pass
            else:
                report.error("validation.status", qid, f"invalid validation_status {status!r}")
        # If adjudication exists with accept, status may be passed only if clean;
        # when clean + accepts, 'adjudicated' is acceptable as well.
        if not reasons and accepts and status not in ("passed", "adjudicated"):
            report.error("validation.status", qid, "validation_status must be 'passed' or 'adjudicated'")

    # Formal anchor: no validation rows, status must be passed.
    for qid, meta in sorted(meta_by_id.items()):
        if meta.get("variant") == "formal":
            if meta.get("validation_status") != "passed":
                report.error(
                    "validation.status", qid,
                    "formal anchor query must have validation_status 'passed' (no validation rows are used for formal)",
                )


def _unclean_reason(rec: dict, protocol: str, variant: Any) -> str | None:
    if not rec["schema_ok"]:
        return "schema/ratings error"
    if rec["accept"] is not True:
        return "accept is not true"
    if rec["error_flags"]:
        return f"error_flags not empty: {rec['error_flags']}"
    ratings = rec["ratings"]
    if protocol == "equivalence_side_by_side":
        if ratings.get("intent_preserved") is not True:
            return "intent_preserved is not true"
        if ratings.get("constraint_preservation") is not True:
            return "constraint_preservation is not true"
        if not is_rating_1_5(ratings.get("meaning_equivalence_1_5")):
            return "meaning_equivalence_1_5 missing/invalid"
    else:
        if variant == "typo" and ratings.get("typo_reads_accidental") is not True:
            return "typo_reads_accidental is not true"
        for key in VARIANT_ONLY_REQUIRED.get(variant, ()):  # numeric/likert presence
            if key not in ("typo_reads_accidental",) and not is_rating_1_5(ratings.get(key)):
                return f"{key} missing/invalid"
    return None
