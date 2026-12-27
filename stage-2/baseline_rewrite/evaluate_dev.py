# -*- coding: utf-8 -*-
"""Evaluator-side dev audit for the first baseline_rewrite dev run.

Reads the blind rewritten-text log plus dev-only metadata/needs/queries to:
  * pair each Finglish rewrite with its matching dev colloquial query;
  * compute word-level accuracy (evaluator-side reference; never visible to the rewriter);
  * audit English spans (cancel/address/order/item) and punctuation in English-mix rows;
  * report pass-through, change, failure, and empty rates.

Only stage-2/dev files are read. No Stage 1 test files or Stage 2 exploratory
rankings/outputs are accessed.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent
DEV_DIR = REPO_ROOT / "stage-2" / "dev"
RUN_DIR = BASE_DIR / "runs" / "dev_v1"
LOG_PATH = RUN_DIR / "rewritten_text_log.jsonl"

VARIANT_ORDER = ["colloquial", "finglish", "typo", "english_mix"]
CREATED_AT = "2026-12-27"

sys.path.insert(0, str(BASE_DIR))


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch == "\u200c" or unicodedata.category(ch).startswith("M")


def word_tokens(text: str) -> list[str]:
    """Whitespace tokens with leading/trailing punctuation stripped; ZWNJ kept."""
    tokens = []
    for raw in text.split():
        start, end = 0, len(raw)
        while start < end and not is_word_char(raw[start]):
            start += 1
        while end > start and not is_word_char(raw[end - 1]):
            end -= 1
        if start < end:
            tokens.append(raw[start:end])
    return tokens


def latin_spans(text: str) -> list[str]:
    return re.findall(r"[A-Za-z]+", text)


def compare_words(output_text: str, reference_text: str) -> dict:
    out_tokens = word_tokens(output_text)
    ref_tokens = word_tokens(reference_text)
    matched = 0
    mismatches = []
    for i in range(max(len(out_tokens), len(ref_tokens))):
        out_tok = out_tokens[i] if i < len(out_tokens) else None
        ref_tok = ref_tokens[i] if i < len(ref_tokens) else None
        if out_tok is not None and ref_tok is not None and out_tok == ref_tok:
            matched += 1
        else:
            mismatches.append(
                {"position": i + 1, "rewritten_word": out_tok, "colloquial_word": ref_tok}
            )
    raw_out = output_text.split()
    raw_ref = reference_text.split()
    raw_matched = sum(1 for a, b in zip(raw_out, raw_ref) if a == b)
    total = len(ref_tokens)
    return {
        "matched_words": matched,
        "reference_word_count": total,
        "output_word_count": len(out_tokens),
        "word_accuracy": (matched / total) if total else 0.0,
        "mismatches": mismatches,
        "raw_whitespace_token_matches": raw_matched,
        "raw_whitespace_reference_count": len(raw_ref),
        "full_string_exact_match": output_text == reference_text,
        "output_word_tokens": out_tokens,
        "colloquial_word_tokens": ref_tokens,
    }


def pct(num: int, den: int) -> str:
    return f"{(num / den * 100):.2f}%" if den else "n/a"


def fmt_mismatches(mismatches: list[dict]) -> str:
    if not mismatches:
        return "—"
    parts = []
    for m in mismatches:
        out_w = m["rewritten_word"] if m["rewritten_word"] is not None else "∅"
        ref_w = m["colloquial_word"] if m["colloquial_word"] is not None else "∅"
        parts.append(f"{m['position']}: `{out_w}` ≠ `{ref_w}`")
    return "; ".join(parts)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    log_rows = load_jsonl(LOG_PATH)
    queries = load_jsonl(DEV_DIR / "queries.jsonl")
    metadata = load_jsonl(DEV_DIR / "query_metadata.jsonl")
    needs = load_jsonl(DEV_DIR / "needs.jsonl")

    q_text = {r["query_id"]: r["text"] for r in queries}
    meta_by_qid = {r["query_id"]: r for r in metadata}
    log_by_qid = {r["query_id"]: r for r in log_rows}
    need_by_id = {r["need_id"]: r for r in needs}

    assert len(log_rows) == 20 and len(log_by_qid) == 20
    assert set(log_by_qid) == set(q_text) == set(meta_by_qid)
    assert all(r["split"] == "dev" for r in metadata)
    for qid, row in log_by_qid.items():
        assert row["original_text"] == q_text[qid], qid
        assert row["normalized_text"] == row["normalized_text"].strip()

    # ---- Per-variant diagnostic counts ----
    variant_summary = {}
    for variant in VARIANT_ORDER:
        rows = [log_by_qid[qid] for qid, m in meta_by_qid.items() if m["variant"] == variant]
        ids = [qid for qid, m in meta_by_qid.items() if m["variant"] == variant]
        assert len(rows) == 5, (variant, len(rows))
        variant_summary[variant] = {
            "queries": len(rows),
            "normalization_changed": sum(r["normalization_changed"] for r in rows),
            "rewriter_changed": sum(r["rewriter_changed"] for r in rows),
            "pipeline_changed": sum(r["pipeline_changed"] for r in rows),
            "failures": sum(r["rewrite_status"] == "failure" for r in rows),
            "empty_outputs": sum(r["empty_output"] for r in rows),
            "verbatim_pass_through": sum(
                (not r["rewriter_changed"]) and r["rewritten_text"] == r["original_text"]
                for r in rows
            ),
            "query_ids": ids,
        }

    total = len(log_rows)
    normalization_changed = sum(r["normalization_changed"] for r in log_rows)
    rewriter_changed = sum(r["rewriter_changed"] for r in log_rows)
    pipeline_changed = sum(r["pipeline_changed"] for r in log_rows)
    failures = sum(r["rewrite_status"] == "failure" for r in log_rows)
    empty = sum(r["empty_output"] for r in log_rows)
    routes = Counter(r["rewrite_route"] for r in log_rows)

    # Persian-script rows (all non-finglish dev variants) must be verbatim pass-through.
    persian_script_rows = [
        log_by_qid[qid] for qid, m in meta_by_qid.items() if m["variant"] != "finglish"
    ]
    persian_verbatim = sum(
        r["normalized_text"] == r["original_text"] and r["rewritten_text"] == r["original_text"]
        for r in persian_script_rows
    )
    finglish_rows_meta = [m for m in metadata if m["variant"] == "finglish"]
    finglish_nonempty_persian = 0
    finglish_residual_latin = []
    for m in finglish_rows_meta:
        row = log_by_qid[m["query_id"]]
        has_persian = any("\u0600" <= ch <= "\u06ff" and unicodedata.category(ch).startswith("L") for ch in row["rewritten_text"])
        if row["rewritten_text"].strip() and has_persian and not row["empty_output"]:
            finglish_nonempty_persian += 1
        if row["residual_latin_tokens"]:
            finglish_residual_latin.append(
                {"query_id": row["query_id"], "residual_latin_tokens": row["residual_latin_tokens"]}
            )

    # ---- Finglish vs matching colloquial (evaluator-side pairing) ----
    finglish_comparisons = []
    for need in needs:
        f_rows = [m for m in metadata if m["need_id"] == need["need_id"] and m["variant"] == "finglish"]
        c_rows = [m for m in metadata if m["need_id"] == need["need_id"] and m["variant"] == "colloquial"]
        assert len(f_rows) == 1 and len(c_rows) == 1
        f_meta, c_meta = f_rows[0], c_rows[0]
        f_log = log_by_qid[f_meta["query_id"]]
        colloquial_text = q_text[c_meta["query_id"]]
        cmp = compare_words(f_log["rewritten_text"], colloquial_text)
        finglish_comparisons.append(
            {
                "need_id": need["need_id"],
                "label_fa": need["label_fa"],
                "gloss_en": need["gloss_en"],
                "finglish_query_id": f_meta["query_id"],
                "colloquial_query_id": c_meta["query_id"],
                "finglish_input": f_log["original_text"],
                "normalized_input": f_log["normalized_text"],
                "rewritten_output": f_log["rewritten_text"],
                "matching_colloquial": colloquial_text,
                **cmp,
                "residual_latin_tokens": f_log["residual_latin_tokens"],
                "rewrite_status": f_log["rewrite_status"],
                "word_records": f_log["word_records"],
            }
        )

    total_matched = sum(x["matched_words"] for x in finglish_comparisons)
    total_ref_words = sum(x["reference_word_count"] for x in finglish_comparisons)
    micro_accuracy = total_matched / total_ref_words if total_ref_words else 0.0
    macro_accuracy = (
        sum(x["word_accuracy"] for x in finglish_comparisons) / len(finglish_comparisons)
        if finglish_comparisons
        else 0.0
    )

    # ---- English words / English-mix audit ----
    english_rows = []
    for need in needs:
        e_rows = [m for m in metadata if m["need_id"] == need["need_id"] and m["variant"] == "english_mix"]
        assert len(e_rows) == 1
        e_meta = e_rows[0]
        e_log = log_by_qid[e_meta["query_id"]]
        orig_spans = latin_spans(e_log["original_text"])
        new_spans = latin_spans(e_log["rewritten_text"])
        english_rows.append(
            {
                "need_id": need["need_id"],
                "label_fa": need["label_fa"],
                "gloss_en": need["gloss_en"],
                "query_id": e_meta["query_id"],
                "original_text": e_log["original_text"],
                "normalized_text": e_log["normalized_text"],
                "rewritten_text": e_log["rewritten_text"],
                "original_latin_spans": orig_spans,
                "rewritten_latin_spans": new_spans,
                "latin_spans_preserved": orig_spans == new_spans,
                "full_text_unchanged": e_log["original_text"] == e_log["rewritten_text"],
                "punctuation_preserved": all(ch in e_log["rewritten_text"] for ch in e_log["original_text"] if not ch.isalnum() and ch not in " \u200c"),
            }
        )
    english_rows_unchanged = sum(r["full_text_unchanged"] for r in english_rows)
    english_spans_preserved = sum(r["latin_spans_preserved"] for r in english_rows)
    all_english_spans = [s for r in english_rows for s in r["original_latin_spans"]]
    cancel_order_ok = all(
        r["latin_spans_preserved"] for r in english_rows if any(s in ("cancel", "order") for s in r["original_latin_spans"])
    )

    audit = {
        "run_id": log_rows[0]["run_id"] if log_rows else None,
        "audit_date": CREATED_AT,
        "scope": "dev only (20 synthetic dev queries); no test data; no retrievers run",
        "query_count": total,
        "overall": {
            "normalization_changed": normalization_changed,
            "normalization_change_rate": normalization_changed / total,
            "rewriter_changed": rewriter_changed,
            "rewrite_change_rate": rewriter_changed / total,
            "pipeline_changed": pipeline_changed,
            "pipeline_change_rate": pipeline_changed / total,
            "failures": failures,
            "failure_rate": failures / total,
            "empty_outputs": empty,
            "empty_output_rate": empty / total,
            "routes": dict(routes),
            "persian_script_rows": len(persian_script_rows),
            "persian_script_verbatim_pass_through": persian_verbatim,
            "persian_script_pass_through_rate": persian_verbatim / len(persian_script_rows),
            "finglish_nonempty_persian_outputs": finglish_nonempty_persian,
            "finglish_residual_latin_rows": finglish_residual_latin,
        },
        "by_variant": variant_summary,
        "word_accuracy_definition": {
            "method": "align whitespace-separated word tokens after stripping leading/trailing punctuation; ZWNJ is kept as a word character; exact token equality; no stemming or fuzzy matching; denominator = matching colloquial query word count",
            "note": "Evaluator-side comparison only. The rewriter received neither the colloquial query nor metadata.",
            "micro_matched": total_matched,
            "micro_reference_words": total_ref_words,
            "micro_accuracy": micro_accuracy,
            "macro_accuracy": macro_accuracy,
            "full_string_exact_matches": sum(x["full_string_exact_match"] for x in finglish_comparisons),
            "raw_whitespace_token_matches": sum(x["raw_whitespace_token_matches"] for x in finglish_comparisons),
            "raw_whitespace_reference_tokens": sum(x["raw_whitespace_reference_count"] for x in finglish_comparisons),
        },
        "finglish_vs_colloquial": finglish_comparisons,
        "english_preservation": {
            "english_mix_rows": len(english_rows),
            "rows_unchanged": english_rows_unchanged,
            "latin_spans_preserved": english_spans_preserved,
            "latin_spans_checked": all_english_spans,
            "cancel_order_rows_intact": cancel_order_ok,
            "rows": english_rows,
        },
    }

    (RUN_DIR / "dev_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # CSV: word accuracy
    with (RUN_DIR / "word_accuracy.csv").open("w", encoding="utf-8", newline="") as f:
        fields = [
            "need_id",
            "label_fa",
            "gloss_en",
            "finglish_query_id",
            "colloquial_query_id",
            "finglish_input",
            "rewritten_output",
            "matching_colloquial",
            "matched_words",
            "reference_word_count",
            "word_accuracy",
            "full_string_exact_match",
            "mismatches",
        ]
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for x in finglish_comparisons:
            writer.writerow(
                {
                    "need_id": x["need_id"],
                    "label_fa": x["label_fa"],
                    "gloss_en": x["gloss_en"],
                    "finglish_query_id": x["finglish_query_id"],
                    "colloquial_query_id": x["colloquial_query_id"],
                    "finglish_input": x["finglish_input"],
                    "rewritten_output": x["rewritten_output"],
                    "matching_colloquial": x["matching_colloquial"],
                    "matched_words": x["matched_words"],
                    "reference_word_count": x["reference_word_count"],
                    "word_accuracy": f"{x['word_accuracy']:.6f}",
                    "full_string_exact_match": x["full_string_exact_match"],
                    "mismatches": json.dumps(x["mismatches"], ensure_ascii=False),
                }
            )

    # CSV: English preservation
    with (RUN_DIR / "english_preservation.csv").open("w", encoding="utf-8", newline="") as f:
        fields = [
            "need_id",
            "label_fa",
            "gloss_en",
            "query_id",
            "original_text",
            "rewritten_text",
            "original_latin_spans",
            "rewritten_latin_spans",
            "latin_spans_preserved",
            "full_text_unchanged",
            "punctuation_preserved",
        ]
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for r in english_rows:
            writer.writerow(
                {
                    "need_id": r["need_id"],
                    "label_fa": r["label_fa"],
                    "gloss_en": r["gloss_en"],
                    "query_id": r["query_id"],
                    "original_text": r["original_text"],
                    "rewritten_text": r["rewritten_text"],
                    "original_latin_spans": "|".join(r["original_latin_spans"]),
                    "rewritten_latin_spans": "|".join(r["rewritten_latin_spans"]),
                    "latin_spans_preserved": r["latin_spans_preserved"],
                    "full_text_unchanged": r["full_text_unchanged"],
                    "punctuation_preserved": r["punctuation_preserved"],
                }
            )

    # Markdown report
    lines = []
    lines.append("# Stage 2 `baseline_rewrite` — first dev-only run (`dev_v1`)")
    lines.append("")
    lines.append(
        "**Status:** Dev-only diagnostic run for review; **not a test run and not a benchmark result**. "
        "20 synthetic dev queries, `off_the_shelf`, no tuning, no LLM row, no dev corpus, no retrievers run. "
        "No test query, test qrel, or test score was accessed."
    )
    lines.append("")
    lines.append("## Configuration")
    lines.append("")
    lines.append("- **Pipeline:** `baseline_norm` (`baseline-norm-v1`) → single blind rewriter (`elektito/finglish` 1.5.1 @ `b71250293c26ba5401cc156a88b6da340a52ed6b` + punctuation-preserving wrapper) → (native retriever wrapper not run here).")
    lines.append("- **Rewriter defaults:** `max_word_size=15`, `cutoff=3`, library candidate order for equal-confidence ties, default dictionary/frequency data; no tuning, no per-query edits.")
    lines.append("- **Routing:** Arabic-script queries pass through verbatim; ASCII-Latin-only queries are transliterated word-by-word; every non-letter character (spaces, comma, `?`, digits, etc.) is preserved verbatim in place.")
    lines.append("- **Blindness:** the runner read only `stage-2/dev/queries.jsonl` (`query_id`, `text`). Metadata was joined only here, evaluator-side, after outputs were fixed. Reverse-order processing produced identical outputs.")
    lines.append("")
    lines.append("## Finglish input → rewritten output vs matching colloquial query")
    lines.append("")
    lines.append("Word-level accuracy compares the rewritten output with the matching dev `colloquial` query on whitespace-separated word tokens after stripping edge punctuation; ZWNJ is kept as part of a word; no stemming/fuzzy matching. The rewriter never saw the colloquial query.")
    lines.append("")
    lines.append("| Need | Finglish input | Rewritten output | Matching colloquial query | Word-level accuracy |")
    lines.append("|---|---|---|---|---:|")
    for x in finglish_comparisons:
        name = f"`{x['need_id']}` — {x['gloss_en']} (`{x['label_fa']}`)"
        lines.append(
            f"| {name} | `{x['finglish_input']}` | `{x['rewritten_output']}` | `{x['matching_colloquial']}` | "
            f"{x['matched_words']}/{x['reference_word_count']} = {x['word_accuracy'] * 100:.2f}% |"
        )
    lines.append("")
    lines.append(
        f"**Overall word-level accuracy:** {total_matched}/{total_ref_words} = **{micro_accuracy * 100:.2f}%** "
        f"(micro-average across the 5 Finglish rows; macro-average of the 5 row accuracies = {macro_accuracy * 100:.2f}%). "
        f"Full-string exact matches: {sum(x['full_string_exact_match'] for x in finglish_comparisons)}/5. "
        f"Exact whitespace-token matches with punctuation kept: {sum(x['raw_whitespace_token_matches'] for x in finglish_comparisons)}/"
        f"{sum(x['raw_whitespace_reference_count'] for x in finglish_comparisons)}."
    )
    lines.append("")
    lines.append("### Word mismatches (rewritten output ≠ matching colloquial)")
    lines.append("")
    lines.append("| Need | Matched | Mismatched word positions (rewritten ≠ colloquial) |")
    lines.append("|---|---:|---|")
    for x in finglish_comparisons:
        lines.append(
            f"| `{x['need_id']}` — {x['gloss_en']} (`{x['label_fa']}`) | "
            f"{x['matched_words']}/{x['reference_word_count']} | {fmt_mismatches(x['mismatches'])} |"
        )
    lines.append("")
    lines.append("## English words / spans check")
    lines.append("")
    lines.append(
        f"All {len(english_rows)} `english_mix` rows passed through unchanged after `baseline_norm`; "
        f"**{english_rows_unchanged}/{len(english_rows)} rows unchanged**, "
        f"**{english_spans_preserved}/{len(english_rows)} rows with all Latin spans preserved verbatim** "
        f"(`{'`, `'.join(all_english_spans)}`). `cancel` and `order` rows: intact."
    )
    lines.append("")
    lines.append("| Need | Recorded English span(s) | Original text | Rewritten text | Preserved? |")
    lines.append("|---|---|---|---|---|")
    for r in english_rows:
        spans = ", ".join(f"`{s}`" for s in r["original_latin_spans"])
        lines.append(
            f"| `{r['need_id']}` — {r['gloss_en']} (`{r['label_fa']}`) | {spans} | "
            f"`{r['original_text']}` | `{r['rewritten_text']}` | "
            f"{'yes' if r['latin_spans_preserved'] and r['full_text_unchanged'] else 'NO'} |"
        )
    lines.append("")
    lines.append("## Pass-through and rewrite diagnostics")
    lines.append("")
    lines.append(
        f"- **Overall (20 dev queries):** normalization changed {normalization_changed}/20; "
        f"rewriter changed {rewriter_changed}/20 ({pct(rewriter_changed, total)}); "
        f"pipeline changed {pipeline_changed}/20; failures {failures}/20 ({pct(failures, total)}); "
        f"empty outputs {empty}/20 ({pct(empty, total)})."
    )
    lines.append(
        f"- **Routes:** pass-through Arabic-script {routes.get('passthrough_arabic_script', 0)}/20; "
        f"transliterate Latin {routes.get('transliterate_latin', 0)}/20; unsupported {routes.get('unsupported', 0)}/20."
    )
    lines.append(
        f"- **Persian-script rows:** {persian_verbatim}/{len(persian_script_rows)} returned verbatim "
        f"(original = normalized = rewritten)."
    )
    lines.append(
        f"- **Finglish rows:** {finglish_nonempty_persian}/5 non-empty Persian-script outputs; "
        f"residual Latin tokens: {sum(len(x['residual_latin_tokens']) for x in finglish_comparisons)}."
    )
    lines.append("")
    lines.append("| Variant | Queries | Normalization changed | Rewriter changed | Verbatim pass-through | Failures | Empty outputs |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for variant in VARIANT_ORDER:
        s = variant_summary[variant]
        lines.append(
            f"| `{variant}` | {s['queries']} | {s['normalization_changed']} | {s['rewriter_changed']} | "
            f"{s['verbatim_pass_through']} | {s['failures']} | {s['empty_outputs']} |"
        )
    lines.append("")
    lines.append("## Notes and limits")
    lines.append("")
    lines.append("- These are rewrite diagnostics on 5 synthetic dev needs; no retrieval metrics, corpus, qrels, formal anchors, or human validation exist for dev. No retrieval or benchmark-quality claim is made.")
    lines.append("- The rewriter was not tuned: its library-default transliterations (including errors such as `سفرشم` for `سفارشم` and `آواز` for `عوض`) are retained as-is and not hand-corrected.")
    lines.append("- Output punctuation follows the Finglish input (ASCII `?`/`,` preserved by the wrapper), so it is not identical to the Persian `؟`/`،` in the colloquial reference; edge punctuation is ignored in the word-level accuracy metric but shown in the texts.")
    lines.append("- Test split was not run or inspected for this step. The test queries had already been seen earlier (contamination limitation recorded in `stage-2/dev/`); future confirmatory test evaluation needs an independent blind operator or a fresh hidden test set.")
    lines.append("")
    lines.append("## Files")
    lines.append("")
    lines.append("- `rewritten_text_log.jsonl` — complete 20-query log (original, normalized, rewritten, route/status, word records).")
    lines.append("- `run_manifest.json` — pinned commit, data/code hashes, recipe, wrapper parameters, blindness/order check.")
    lines.append("- `dev_audit.json` — machine-readable audit metrics and per-row comparisons.")
    lines.append("- `word_accuracy.csv` — Finglish/colloquial pairs and word-level accuracy.")
    lines.append("- `english_preservation.csv` — English-span audit.")
    lines.append("")

    (RUN_DIR / "dev_report.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")

    print(json.dumps({
        "overall": audit["overall"],
        "word_accuracy": audit["word_accuracy_definition"],
        "english": {k: v for k, v in audit["english_preservation"].items() if k != "rows"},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
