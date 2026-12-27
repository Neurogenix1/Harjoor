# Authoring sheet — `typo` variant (human-written, derived from `formal`)

**Who writes it:** a human author. The agent does not write `typo` queries. Write variants without looking at gold passage text.
**Source form:** the need's frozen `formal` query only.
**Output per query:** the `typo` text in `public/queries.jsonl` + its metadata row in `evaluation/query_metadata.jsonl`.

## Rules (deterministic validator checks)

1. Start from the frozen `formal` query and keep the same whitespace-token count, token order, and every unedited token byte-for-byte identical.
2. Apply **1–3 typo edits**, each to a **different** whitespace token. Never edit the same token twice.
3. Only edit **ordinary Persian-script word tokens**: the `original` token must consist solely of Persian letters (plus optional ZWNJ inside the word). A token containing a digit, Latin letter, punctuation (e.g. `؟`), or a protected surface cannot be edited. A token that is part of a protected span cannot be edited at all.
4. Protected spans (`needs.jsonl` → `constraints[].protected_surface`) must remain verbatim in the `typo` query.
5. The typo is a character-level slip inside that token (substitute / delete / insert / transpose). Do not change other tokens, do not add or drop words, do not rewrite the wording.
6. Keep the register, intent, question frame, expected answer type, and constraints of the formal query. The query must still read as a plausible accidental typo a real customer might make, not a deliberate pun or a different word with a different meaning. (Humans judge naturalness/interpretability in the variant-only review round with hidden formal: `typo_reads_accidental: true` and `typo_interpretability_1_5`.)
7. Persian-script rules still apply: no Arabic `ي`/`ك`, Persian digits only (none are introduced by typo edits), no Latin letters.
8. If the formal query does not have enough eligible non-protected tokens for your chosen count, tell the reviewer — do not edit protected or punctuation-bearing tokens to compensate.

## `edit_evidence.typo_ops` entry format

For every edit record one object with exactly these keys:

| key | meaning |
|---|---|
| `token_index` | 0-based index into the whitespace-split **formal** tokens |
| `original` | the formal token at `token_index` (must match exactly) |
| `edited` | the typo token at the same index (must equal the `typo` query token at that index) |
| `op` | one of `substitute`, `delete`, `insert`, `transpose` |
| `char_positions` | `[pos]` — one 0-based character offset into `original` |

Operation semantics (checked by the validator; applying the ops to formal must reproduce the typo query exactly):

| `op` | requirement | example shape (schematic) |
|---|---|---|
| `substitute` | `len(edited) == len(original)`; `original[pos] != edited[pos]`; `edited == original[:pos] + edited[pos] + original[pos+1:]`; both characters are Persian word characters, neither ZWNJ | one letter replaced in place |
| `delete` | `edited == original[:pos] + original[pos+1:]`; `original[pos]` is not ZWNJ | one letter removed |
| `insert` | `0 <= pos <= len(original)`; `edited == original[:pos] + ch + original[pos:]`; inserted `ch` is a Persian word character, not ZWNJ | one letter added |
| `transpose` | `original[pos] != original[pos+1]`; `edited == original[:pos] + original[pos+1] + original[pos] + original[pos+2:]`; neither adjacent character is ZWNJ | two adjacent letters swapped |

`char_positions` always has exactly one integer. For `insert`, `pos` is the position in `original` before which the character is inserted (`pos == len(original)` appends). For `transpose`, `pos` is the index of the first of the two swapped characters.

## Metadata row shape

```json
{
  "query_id": "q_...",
  "need_id": "n_...",
  "split": "<same as need>",
  "variant": "typo",
  "derived_from": "formal",
  "generator": {"method": "human", "model_id": null, "model_revision": null, "prompt_version": null},
  "edit_evidence": {
    "typo_ops": [
      {"token_index": 0, "original": "<formal token>", "edited": "<typo token>", "op": "substitute", "char_positions": [0]}
    ],
    "english_spans": [],
    "colloquial_markers": [],
    "finglish_notes": []
  },
  "whitespace_token_count": 0,
  "char_length": 0,
  "validation_status": "passed"
}
```

- `whitespace_token_count` = `len(text.split())`; `char_length` = number of Unicode code points (ZWNJ counts as 1).
- `validation_status` starts as `passed` and becomes `adjudicated` only if an accepting adjudication record resolves a flagged round.
- 1–3 ops per query. A target token shorter than 3 Persian letters triggers a warning for reviewer attention.

## Self-check before handing in

- [ ] Typo text equals formal with only the recorded tokens changed.
- [ ] Each op reproduces the exact `edited` string from `original` and `char_positions`.
- [ ] Every `token_index` is distinct, in range, and on a plain Persian word token outside every protected span.
- [ ] Protected surfaces still occur verbatim.
- [ ] No Arabic `ي`/`ك`, no ASCII digits/Latin introduced.
- [ ] Variant authored without seeing gold passage text.
- [ ] Run `python stage-1/validator/validate.py <dataset_dir>` and fix any errors (warnings go to human review).
