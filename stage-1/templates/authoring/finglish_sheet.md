# Authoring sheet — `finglish` variant (human-written, derived from `colloquial`)

**Who writes it:** a human author. The agent does not write `finglish` queries. Write variants without looking at gold passage text.
**Source form:** the need's frozen `colloquial` query (the `formal` query may be consulted for meaning, but the rendering MUST stay token-for-token with the colloquial wording and grammar).
**Output per query:** the `finglish` text in `public/queries.jsonl` + its metadata row in `evaluation/query_metadata.jsonl`.

## Approved mini-set convention (2026-12-26)

> `ch, sh, kh, zh, gh (ق/غ), a (َ/آ), e, o, i, u; drop ع and hamza`

Convention ID: `stage1-mini-finglish-v1`.

- **Digraphs:** `ch`, `sh`, `kh`, `zh`, `gh` (covers both `ق` and `غ`).
- **Vowels:** `a` (covers `َ` and `آ`), `e`, `o`, `i`, `u`.
- **Dropped:** `ع` and hamza (not written as separate letters).
- **Letters:** lowercase Latin; the approved alphabet is `a b c d e f g h i j k l m n o p r s t u v y z` — no `q`, `x`, `w`; `c` appears only as part of `ch`.
- **No doubled vowels:** sequences `aa`, `ee`, `ii`, `oo`, `uu` are rejected (use a single vowel; `آ` is single `a`).
- **Punctuation/digits:** ASCII punctuation allowed: `. , ? ! : ; ( ) / - _`; ASCII digits are permitted by the validator but the supplied queries contain no digits, so this is not exercised (see `public/provenance.json` conventions.digits).
- **Case:** uppercase Latin letters are allowed by the parser but raise a warning; write everything in lowercase.
- **Script:** no Persian/Arabic-script characters and no ZWNJ (U+200C) outside protected entities. Drop ZWNJ when romanizing (e.g. a ZWNJ-joined Persian word becomes one Latin token).

Because this convention fixes one canonical spelling per word, the mini-set measures retrieval under a **single** Finglish spelling convention. Alternative real-world spellings/noise are deferred (recorded in `known_limitations`).

## Rules (deterministic validator checks)

1. **Token-for-token:** the Finglish query must have the same number of whitespace tokens as the `colloquial` source, in the same order. Do not add, drop, merge, split, or formalize words. A Persian punctuation mark inside a token (e.g. the question mark `؟` at the end of a token) becomes an allowed ASCII mark (e.g. `?`) inside the corresponding Latin token, keeping it one token.
2. `edit_evidence.finglish_notes` must be an array containing **exactly one** summary object with exactly these keys: `convention`, `token_map`, `ambiguous_tokens`, `all_protected_latin_entities_preserved`.
   - `convention`: `"stage1-mini-finglish-v1"`.
   - `token_map`: one object per whitespace token, ordered `token_index` 0..N-1; each object has exactly `token_index`, `colloquial_token`, `finglish_token`, `protected_entity`. The colloquial/Finglish token strings must equal the real split tokens at that index.
   - `protected_entity`: boolean; MUST be `true` for any token that overlaps a protected surface (in colloquial or Finglish), `false` otherwise.
   - `ambiguous_tokens`: array of integer token indices where the convention does not give an unambiguous rendering (or where you had to choose between candidates); empty when none. A non-empty list raises a warning for human review; explain the choice in the validation notes if needed.
   - `all_protected_latin_entities_preserved`: MUST be `true`.
3. **Protected spans** (`needs.jsonl` → `constraints[].protected_surface`):
   - Persian-script protected surfaces cannot remain in Persian script in Finglish; render them faithfully with the convention, mark the overlapping token(s) `protected_entity: true`, and keep the meaning unchanged. The validator raises a warning for each Persian-script protected surface so a human confirms the rendered value.
   - Latin/digit protected surfaces must remain verbatim in the Finglish text.
4. Do not change register, grammar, contractions, particles, intent, answer type, or constraints relative to `colloquial`. Do not introduce formal wording absent from the colloquial source.
5. No Persian/Arabic script or ZWNJ anywhere outside protected entities; the query must contain Latin words.

## `edit_evidence` shape

```json
{
  "typo_ops": [],
  "english_spans": [],
  "colloquial_markers": [],
  "finglish_notes": [
    {
      "convention": "stage1-mini-finglish-v1",
      "token_map": [
        {"token_index": 0, "colloquial_token": "<colloquial token>", "finglish_token": "<finglish token>", "protected_entity": true}
      ],
      "ambiguous_tokens": [],
      "all_protected_latin_entities_preserved": true
    }
  ]
}
```

Other `edit_evidence` arrays stay empty (only `finglish_notes` is populated for this variant). The rest of the metadata row:

```json
{
  "query_id": "q_...",
  "need_id": "n_...",
  "split": "<same as need>",
  "variant": "finglish",
  "derived_from": "colloquial",
  "generator": {"method": "human", "model_id": null, "model_revision": null, "prompt_version": null},
  "edit_evidence": { "...": "as above" },
  "whitespace_token_count": 0,
  "char_length": 0,
  "validation_status": "passed"
}
```

- `whitespace_token_count` = `len(text.split())`; `char_length` = Unicode code points (the Finglish text is plain Latin tokens, so `len(text.split())` equals the token-map length).

## Review expectations

- `interpretability_variant_only` (formal hidden): naturalness, register authenticity, and `finglish_recoverability_1_5` are rated — a Persian reader must be able to recover the colloquial meaning.
- `equivalence_side_by_side` (formal visible): `intent_preserved`, `meaning_equivalence_1_5`, `constraint_preservation`. Dropping, adding, or formalizing words is a MUST failure (`intent_shift`/`constraint_*` flags).

## Self-check before handing in

- [ ] Same whitespace-token count and order as the colloquial source; each Finglish token is the token-for-token rendering of that colloquial token.
- [ ] `token_map` has one entry per token with matching strings and `protected_entity` true for every token overlapping a protected span.
- [ ] Convention observed: lowercase; no `q`/`x`/`w`; `c` only in `ch`; no `aa ee ii oo uu`; only allowed punctuation/digits; no Persian script or ZWNJ outside protected entities.
- [ ] `convention` is `stage1-mini-finglish-v1`; `ambiguous_tokens` lists any ambiguous indices; `all_protected_latin_entities_preserved` is `true`.
- [ ] Protected Latin/digit entities survive verbatim; Persian-script protected surfaces are faithfully rendered and flagged for human confirmation.
- [ ] Variant authored without seeing gold passage text.
- [ ] Run `python stage-1/validator/validate.py <dataset_dir>` and fix any errors (warnings go to human review).
