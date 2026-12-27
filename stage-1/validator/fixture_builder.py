"""Synthetic valid-fixture builder for the Stage 1 mini-set validator tests.

Everything written here is dummy test data, NOT the Stage 1 mini-set: five
invented needs with invented five-variant queries, 30 invented passages,
dummy human-validation/corpus-review logs and matching provenance. It exists
only so the unit tests can exercise the validator end to end without touching
the supplied inputs in docs/stage-1/inputs.md.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from common import (
    EXPECTED_VARIANTS,
    FINGLISH_CONVENTION_ID,
    RATING_KEYS,
    SCHEMA_VERSION,
    VARIANTS,
)
from data_checks import EXPECTED_CONVENTIONS, EXPECTED_LIMITS

FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
FINGLISH_LIMITATION = (
    "A single canonical Finglish spelling convention may understate real-world "
    "difficulty: real customer Finglish includes spelling variation, and "
    "alternative-spelling/noise realizations are deferred to a separate "
    "diagnostic arm."
)

VARIANT_PREFIX = {
    "formal": "form",
    "colloquial": "coll",
    "finglish": "fing",
    "typo": "typo",
    "english_mix": "emix",
}

# ---- Invented per-need fixtures ---------------------------------------------
# Each entry deliberately starts its colloquial query with the protected
# surface (colloquial token 0), and its typo op targets an ordinary Persian
# word token of the formal query.
NEED_SPECS: list[dict] = [
    {
        "n": 1,
        "scenario": "returns_policy",
        "intent_category": "after_sales",
        "intent_type": "policy_conditions",
        "expected_answer_type": "policy_conditions_list",
        "constraint_type": "entity",
        "protected": "کالا",
        "formal": "شرایط بازگشت کالا چگونه است؟",
        "colloquial": "کالا رو چطور پس بدم؟",
        "markers": ["رو", "چطور"],
        "typo_op": {
            "token_index": 1,
            "original": "بازگشت",
            "edited": "بازکشت",
            "op": "substitute",
            "char_positions": [3],
        },
        "english": {
            "mode": "replace", "token_index": 3, "english": "how",
            "substantive": True,
        },
        "finglish": "kala ro chetor pas bedam?",
    },
    {
        "n": 2,
        "scenario": "shipping_fee",
        "intent_category": "shipping",
        "intent_type": "price_or_fee",
        "expected_answer_type": "fee_amount",
        "constraint_type": "policy",
        "protected": "ارسال",
        "formal": "هزینه ارسال چقدر است؟",
        "colloquial": "ارسال چقدر هزینه داره؟",
        "markers": ["داره"],
        "typo_op": {
            "token_index": 2,
            "original": "چقدر",
            "edited": "جقدر",
            "op": "substitute",
            "char_positions": [0],
        },
        "english": {
            "mode": "gloss", "token_index": 0, "english": "cost",
            "substantive": True,
        },
        "finglish": "ersal cheghadr hazine dare?",
    },
    {
        "n": 3,
        "scenario": "refund_timing",
        "intent_category": "payments",
        "intent_type": "status_check",
        "expected_answer_type": "refund_timeline",
        "constraint_type": "number",
        "protected": "پرداختی",
        "formal": "مبلغ پرداختی چه زمانی برمی‌گردد؟",
        "colloquial": "پرداختی کی برمی‌گرده؟",
        "markers": ["کی"],
        "typo_op": {
            "token_index": 3,
            "original": "زمانی",
            "edited": "سمانی",
            "op": "substitute",
            "char_positions": [0],
        },
        "english": {
            "mode": "replace", "token_index": 0, "english": "amount",
            "substantive": True,
        },
        "finglish": "pardakhti key barmigarde?",
    },
    {
        "n": 4,
        "scenario": "warranty_coverage",
        "intent_category": "warranty",
        "intent_type": "policy_conditions",
        "expected_answer_type": "warranty_duration",
        "constraint_type": "product_attribute",
        "protected": "گارانتی",
        "formal": "آیا لوازم برقی گارانتی دارند؟",
        "colloquial": "گارانتی لوازم برقی چنده؟",
        "markers": ["چنده"],
        "typo_op": {
            "token_index": 2,
            "original": "برقی",
            "edited": "برغی",
            "op": "substitute",
            "char_positions": [2],
        },
        "english": {
            "mode": "replace", "token_index": 1, "english": "appliances",
            "substantive": True,
        },
        "finglish": "garanti lavazem barghi chande?",
    },
    {
        "n": 5,
        "scenario": "order_tracking",
        "intent_category": "orders",
        "intent_type": "procedure_how_to",
        "expected_answer_type": "tracking_steps",
        "constraint_type": "policy",
        "protected": "رهگیری",
        "formal": "کد رهگیری تا چند ساعت پیامک می‌شود؟",
        "colloquial": "رهگیری سفارش رو از کجا ببینم؟",
        "markers": ["رو"],
        "typo_op": {
            "token_index": 3,
            "original": "چند",
            "edited": "جند",
            "op": "substitute",
            "char_positions": [0],
        },
        "english": {
            "mode": "replace", "token_index": 5, "english": "SMS",
            "substantive": True,
        },
        "finglish": "rehgiri sefaresh ro az koja bebinam?",
    },
]

DISTRACTOR_DOC_TYPES = ("faq", "guide", "product", "category", "other")


def fa_num(n: int) -> str:
    return "".join(FA_DIGITS[int(d)] for d in str(n))


def _dump_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    path.write_bytes(text.encode("utf-8"))


def _dump_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def need_id(i: int) -> str:
    return f"n_need{i}"


def query_id(i: int, variant: str) -> str:
    return f"q_{VARIANT_PREFIX[variant]}{i}"


def gold_doc_id(i: int) -> str:
    return f"d_gold{i}"


def distractor_doc_id(k: int) -> str:
    return f"d_dist{k:02d}"


def build_typo_text(formal: str, spec: dict) -> str:
    toks = formal.split()
    op = spec["typo_op"]
    toks[op["token_index"]] = op["edited"]
    return " ".join(toks)


def build_english_mix(formal: str, spec: dict) -> tuple[str, dict]:
    toks = formal.split()
    es = spec["english"]
    counterpart = toks[es["token_index"]]
    if es["mode"] == "replace":
        toks[es["token_index"]] = es["english"]
    elif es["mode"] == "gloss":
        toks[es["token_index"]] = f"{counterpart} ({es['english']})"
    else:  # pragma: no cover - fixture authoring error
        raise ValueError(f"unknown english mode {es['mode']!r}")
    text = " ".join(toks)
    start = text.index(es["english"])
    span = {
        "start_char": start,
        "end_char": start + len(es["english"]),
        "english": es["english"],
        "persian_counterpart": counterpart,
        "mode": es["mode"],
        "substantive": es["substantive"],
    }
    return text, span


def build_finglish_note(colloquial: str, finglish: str) -> dict:
    coll_tokens = colloquial.split()
    fing_tokens = finglish.split()
    if len(coll_tokens) != len(fing_tokens):
        raise ValueError(
            f"fixture finglish token count mismatch: {len(coll_tokens)} vs {len(fing_tokens)}"
        )
    token_map = [
        {
            "token_index": i,
            "colloquial_token": coll_tokens[i],
            "finglish_token": fing_tokens[i],
            "protected_entity": i == 0,
        }
        for i in range(len(coll_tokens))
    ]
    return {
        "convention": FINGLISH_CONVENTION_ID,
        "token_map": token_map,
        "ambiguous_tokens": [],
        "all_protected_latin_entities_preserved": True,
    }


def _empty_edit_evidence() -> dict:
    return {
        "typo_ops": [],
        "english_spans": [],
        "colloquial_markers": [],
        "finglish_notes": [],
    }


def _human_generator() -> dict:
    return {
        "method": "human",
        "model_id": None,
        "model_revision": None,
        "prompt_version": None,
    }


def variant_only_ratings(variant: str) -> dict:
    ratings = {k: None for k in RATING_KEYS}
    if variant == "colloquial":
        ratings["naturalness_1_5"] = 5
        ratings["register_authenticity_1_5"] = 4
    elif variant == "finglish":
        ratings["naturalness_1_5"] = 4
        ratings["register_authenticity_1_5"] = 4
        ratings["finglish_recoverability_1_5"] = 4
    elif variant == "english_mix":
        ratings["naturalness_1_5"] = 4
        ratings["register_authenticity_1_5"] = 4
        ratings["english_mix_naturalness_1_5"] = 4
    elif variant == "typo":
        ratings["typo_interpretability_1_5"] = 4
        ratings["typo_reads_accidental"] = True
    else:  # pragma: no cover
        raise ValueError(variant)
    return ratings


def equivalence_ratings() -> dict:
    ratings = {k: None for k in RATING_KEYS}
    ratings["intent_preserved"] = True
    ratings["meaning_equivalence_1_5"] = 5
    ratings["constraint_preservation"] = True
    return ratings


def validation_row(
    qid: str, variant: str, protocol: str, rater_id: str, round_: int = 1,
    ratings: dict | None = None, accept: bool = True,
    error_flags: list | None = None,
) -> dict:
    if ratings is None:
        ratings = (
            variant_only_ratings(variant)
            if protocol == "interpretability_variant_only"
            else equivalence_ratings()
        )
    return {
        "query_id": qid,
        "round": round_,
        "rater_id": rater_id,
        "rater_background": "Persian native speaker (synthetic fixture rater)",
        "protocol": protocol,
        "ratings": ratings,
        "error_flags": [] if error_flags is None else error_flags,
        "accept": accept,
        "notes": "",
    }


def adjudication_row(
    adjudication_id: str, qid: str, rater_id: str, round_: int, protocol: str,
    decision: str = "accept", adjudicator_id: str = "AdjudicatorA",
) -> dict:
    return {
        "adjudication_id": adjudication_id,
        "query_id": qid,
        "adjudicator_id": adjudicator_id,
        "original_rows": [{"rater_id": rater_id, "round": round_, "protocol": protocol}],
        "final_decision": decision,
        "reason": "Synthetic fixture adjudication rationale.",
        "created_at": "2026-12-26",
    }


def write_valid_dataset(root: Path) -> Path:
    """Write the full synthetic valid fixture under ``root``."""
    root = Path(root)

    # ---- corpus (5 gold + 25 near-miss distractors, all synthetic) ----------
    docs: list[dict] = []
    review_rows: list[dict] = []
    doc_index = 0
    for spec in NEED_SPECS:
        i = spec["n"]
        doc_index += 1
        did = gold_doc_id(i)
        docs.append(
            {
                "doc_id": did,
                "parent_doc_id": None,
                "title": f"سند آزمایشی {fa_num(doc_index)}",
                "text": f"متن آزمایشی شماره {fa_num(doc_index)} درباره قوانین نمونه فروشگاه.",
                "doc_type": "policy",
                "category": "support",
                "source": "synthetic",
                "source_ref": f"synthetic://stage1-fixture/doc-{doc_index:02d}",
                "license": "CC0-1.0",
                "snapshot_date": "2026-12-26",
                "is_synthetic": True,
                "language": "fa",
            }
        )
        review_rows.append(
            {
                "doc_id": did,
                "reviewer_id": "ReviewerA",
                "rule_ids": [i],
                "rule_fidelity": True,
                "no_rule_contradiction": True,
                "answers_any_need": True,
                "copies_query_wording": False,
                "decision": "accept",
                "notes": "",
            }
        )
    for k in range(1, 26):
        doc_index += 1
        did = distractor_doc_id(k)
        dtype = DISTRACTOR_DOC_TYPES[(k - 1) % len(DISTRACTOR_DOC_TYPES)]
        docs.append(
            {
                "doc_id": did,
                "parent_doc_id": None,
                "title": f"سند آزمایشی {fa_num(doc_index)}",
                "text": f"متن آزمایشی شماره {fa_num(doc_index)} درباره قوانین نمونه فروشگاه.",
                "doc_type": dtype,
                "category": "support",
                "source": "synthetic",
                "source_ref": f"synthetic://stage1-fixture/doc-{doc_index:02d}",
                "license": "CC0-1.0",
                "snapshot_date": "2026-12-26",
                "is_synthetic": True,
                "language": "fa",
            }
        )
        review_rows.append(
            {
                "doc_id": did,
                "reviewer_id": "ReviewerA",
                "rule_ids": [1 + (k % 5)],
                "rule_fidelity": True,
                "no_rule_contradiction": True,
                "answers_any_need": False,
                "copies_query_wording": False,
                "decision": "accept",
                "notes": "",
            }
        )
    _dump_jsonl(root / "public/corpus.jsonl", docs)

    # ---- queries, metadata, validation --------------------------------------
    needs: list[dict] = []
    queries: list[dict] = []
    metadata: list[dict] = []
    validation_rows: list[dict] = []

    for spec in NEED_SPECS:
        i = spec["n"]
        nid = need_id(i)
        formal = spec["formal"]
        colloquial = spec["colloquial"]
        typo_text = build_typo_text(formal, spec)
        emix_text, emix_span = build_english_mix(formal, spec)
        finglish = spec["finglish"]
        texts = {
            "formal": formal,
            "colloquial": colloquial,
            "finglish": finglish,
            "typo": typo_text,
            "english_mix": emix_text,
        }
        needs.append(
            {
                "need_id": nid,
                "split": "test",
                "scenario": spec["scenario"],
                "intent_category": spec["intent_category"],
                "intent_type": spec["intent_type"],
                "expected_answer_type": spec["expected_answer_type"],
                "formal_query_id": query_id(i, "formal"),
                "answerability": "answerable",
                "constraints": [
                    {
                        "constraint_id": f"c{i}_protected",
                        "type": spec["constraint_type"],
                        "value": spec["protected"],
                        "protected_surface": spec["protected"],
                    }
                ],
                "gold_doc_ids": [gold_doc_id(i)],
                "provenance": {
                    "author_id": "AuthorA",
                    "authoring_method": "human",
                    "created_at": "2026-12-26",
                },
            }
        )
        for variant in VARIANTS:
            qid = query_id(i, variant)
            text = texts[variant]
            queries.append({"query_id": qid, "text": text})
            ev = _empty_edit_evidence()
            if variant == "colloquial":
                ev["colloquial_markers"] = list(spec["markers"])
            elif variant == "typo":
                ev["typo_ops"] = [dict(spec["typo_op"])]
            elif variant == "english_mix":
                ev["english_spans"] = [dict(emix_span)]
            elif variant == "finglish":
                ev["finglish_notes"] = [build_finglish_note(colloquial, finglish)]
            metadata.append(
                {
                    "query_id": qid,
                    "need_id": nid,
                    "split": "test",
                    "variant": variant,
                    "derived_from": None if variant == "formal" else (
                        "colloquial" if variant == "finglish" else "formal"
                    ),
                    "generator": _human_generator(),
                    "edit_evidence": ev,
                    "whitespace_token_count": len(text.split()),
                    "char_length": len(text),
                    "validation_status": "passed",
                }
            )
            if variant != "formal":
                validation_rows.append(
                    validation_row(qid, variant, "interpretability_variant_only", "RaterA")
                )
                validation_rows.append(
                    validation_row(qid, variant, "equivalence_side_by_side", "RaterB")
                )

    _dump_jsonl(root / "public/queries.jsonl", queries)
    _dump_jsonl(root / "evaluation/needs.jsonl", needs)
    _dump_jsonl(root / "evaluation/query_metadata.jsonl", metadata)
    _dump_jsonl(root / "evaluation/validation.jsonl", validation_rows)
    _dump_jsonl(root / "working/adjudication.jsonl", [])

    # ---- qrels, splits, corpus review ---------------------------------------
    qrels = [
        {"need_id": need_id(s["n"]), "doc_id": gold_doc_id(s["n"]), "relevance": 1}
        for s in NEED_SPECS
    ]
    _dump_jsonl(root / "evaluation/qrels.jsonl", qrels)
    _dump_json(
        root / "evaluation/splits.json",
        {
            "version": "stage1-fixture-v1",
            "group_key": "need_id",
            "seed": "2026-12-26-fixture",
            "splits": {
                "train": [],
                "dev": [],
                "test": [need_id(s["n"]) for s in NEED_SPECS],
            },
        },
    )
    _dump_jsonl(root / "working/corpus_review.jsonl", review_rows)

    # ---- provenance (computed counts + approved fixed blocks) ---------------
    gold_ids = {gold_doc_id(s["n"]) for s in NEED_SPECS}
    counts = {
        "needs": len(needs),
        "queries": len(queries),
        "variants": EXPECTED_VARIANTS,
        "passages": len(docs),
        "gold_passages": len(gold_ids),
        "distractor_passages": len(docs) - len(gold_ids),
        "by_split": dict(Counter(n["split"] for n in needs)),
        "by_variant": dict(Counter(m["variant"] for m in metadata)),
        "by_scenario": dict(Counter(n["scenario"] for n in needs)),
        "by_doc_type": dict(Counter(d["doc_type"] for d in docs)),
    }
    provenance = {
        "benchmark_name": "Persian five-variant support retrieval — synthetic validator fixture",
        "semantic_version": "0.0.0-fixture",
        "schema_version": SCHEMA_VERSION,
        "release_date": "2026-12-26",
        "corpus_snapshot_date": "2026-12-26",
        "corpus_snapshot_hash": None,
        "source_domains_or_licences": ["Synthetic fixture data; no third-party sources"],
        "counts": counts,
        "annotation_protocol_version": "stage1-fixture-annotation-v1",
        "generator_judge_models": [],
        "validation_summary": {"rounds": [], "iaa": None, "notes": "synthetic fixture"},
        "known_limitations": [FINGLISH_LIMITATION],
        "tie_breaking_aggregation_constants": {
            "status": "not_applicable_no_scoring_in_stage1"
        },
        "checksum_manifest": {"status": "deferred_to_30_need_scale"},
        "mini_set_limits": json.loads(json.dumps(EXPECTED_LIMITS)),
        "conventions": json.loads(json.dumps(EXPECTED_CONVENTIONS)),
    }
    _dump_json(root / "public/provenance.json", provenance)
    return root
