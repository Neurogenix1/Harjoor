# Authoring sheet — `english_mix` variant (human-written, derived from `formal`)

**Who writes it:** a human author. The agent does not write `english_mix` queries. Write variants without looking at gold passage text.
**Source form:** the need's frozen `formal` query only.
**Output per query:** the `english_mix` text in `public/queries.jsonl` + its metadata row in `evaluation/query_metadata.jsonl`.

## Rules (deterministic validator checks)

1. Start from the frozen `formal` query. Change **only** what is covered by **1–3 recorded English spans**; everything outside the spans must reconstruct the formal query exactly.
2. Each span is either:
   - `replace`: a formal Persian span replaced by an English translation-equivalent (the English spelling is inserted in place of the Persian words); or
   - `gloss`: the formal Persian span is kept and an English gloss is inserted next to it (typically in parentheses, e.g. right after the Persian word).
3. `english_spans` entries must be **non-overlapping** (recording them in position order is recommended); `start_char`/`end_char` are 0-based Python character offsets into the variant text and `variant_text[start_char:end_char]` must equal `english` exactly.
4. Each `english` span must contain Latin letters and **no** Persian/Arabic-script characters. It must not split a Latin word at either boundary (no Latin letter immediately before `start_char` or immediately after `end_char`).
5. `persian_counterpart` must occur **verbatim** in the formal query and must be the actual formal counterpart of the English span (same meaning; no added or removed constraints).
6. At least one span must be `substantive: true` (a content word carrying meaning, e.g. a noun/verb/adjective — not a function word or punctuation). Use `substantive: false` only for spans that do not change the core content.
7. **Protected spans** (`needs.jsonl` → `constraints[].protected_surface`) must remain verbatim in the variant and must not overlap any English span. Do not translate or gloss a protected value away.
8. **Frame reconstruction rule:** replace every `replace` span with its `persian_counterpart`, delete every `gloss` span (and any parentheses that become empty), collapse whitespace — the result must equal the formal query exactly. This is how the validator proves nothing else was edited, dropped, or added.
9. No Latin letters are allowed outside the recorded English spans and protected entities. Do not introduce ASCII digits anywhere (Persian digits ۰۱۲۳۴۵۶۷۸۹ stay Persian; no new numbers are needed for this variant). Keep Arabic `ي`/`ك` out.
10. Keep the question frame, register, intent, answer type, and constraints. The span must be a translation-equivalent, not a new question. Avoid making the English share too large: if English word tokens exceed 40% of total whitespace tokens the validator emits a warning for review.

## `edit_evidence.english_spans` entry format

Each span object has exactly:

| key | meaning |
|---|---|
| `start_char` | 0-based start offset of the English substring in the variant text |
| `end_char` | 0-based end offset (exclusive); `variant_text[start_char:end_char] == english` |
| `english` | the English span text exactly as it appears in the variant |
| `persian_counterpart` | the formal Persian counterpart, verbatim from the formal query |
| `mode` | `replace` or `gloss` |
| `substantive` | boolean; at least one span per query must be `true` |

Schematic illustrations (placeholders, not real queries):

- `replace`: formal has tokens `... A P B ...` (P a content word). Variant has `... A <English P> B ...`; the span covers `<English P>`; `persian_counterpart = P`.
  Reconstruction: replace span with `P` → formal.
- `gloss`: formal has tokens `... P ...`. Variant has `... P (<English P>) ...`; the span covers only `<English P>` inside the parentheses; `persian_counterpart = P`.
  Reconstruction: delete span → `... P () ...` → strip empty parentheses → formal.

## Metadata row shape

```json
{
  "query_id": "q_...",
  "need_id": "n_...",
  "split": "<same as need>",
  "variant": "english_mix",
  "derived_from": "formal",
  "generator": {"method": "human", "model_id": null, "model_revision": null, "prompt_version": null},
  "edit_evidence": {
    "typo_ops": [],
    "english_spans": [
      {"start_char": 0, "end_char": 0, "english": "<span>", "persian_counterpart": "<formal span>", "mode": "replace", "substantive": true}
    ],
    "colloquial_markers": [],
    "finglish_notes": []
  },
  "whitespace_token_count": 0,
  "char_length": 0,
  "validation_status": "passed"
}
```

- `whitespace_token_count` = `len(text.split())`; `char_length` = Unicode code points (ZWNJ counts as 1).
- Compute offsets against the exact final variant string (after any edits you make). Re-run after any change.

## Review expectations

- `interpretability_variant_only` (formal hidden): naturalness, register authenticity, and English-mix naturalness are rated; the reviewer checks whether the mixed English reads naturally in Persian.
- `equivalence_side_by_side` (formal visible): `intent_preserved`, `meaning_equivalence_1_5`, `constraint_preservation`; any intent shift, answer-type change, or constraint add/remove is a MUST failure.

## Self-check before handing in

- [ ] 1–3 spans, non-overlapping, offsets match the final text exactly, `start_char < end_char`.
- [ ] Every `persian_counterpart` occurs verbatim in the formal query.
- [ ] At least one span `substantive: true`.
- [ ] Every protected surface still occurs verbatim and no span overlaps one.
- [ ] Reconstructing the frame outside spans reproduces the formal query exactly.
- [ ] No Latin outside recorded spans/protected entities; Persian digits only; no Arabic `ي`/`ك`.
- [ ] Variant authored without seeing gold passage text.
- [ ] Run `python stage-1/validator/validate.py <dataset_dir>` and fix any errors (warnings go to human review).
