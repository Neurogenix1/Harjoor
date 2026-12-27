# Stage 1 mini-set — templates and data dictionary

**Status:** Phase 0 skeleton for reviewer inspection. Spec v1.0.0 is frozen; no passages or query variants have been written yet. Do not populate these files until the reviewer accepts the templates and validator and directs the next step.

**Scope (approved 2026-12-26):** 5 needs × 5 variants = 25 queries; 30 passages = 5 gold (one per need) + 25 near-miss distractors. Supplied inputs live in `docs/stage-1/inputs.md` and the five store rules are the only source of truth.

**Limits (approved 2026-12-26):**
- Process-only mini-set: no go/no-go conclusion and no scaling decision is drawn from it.
- Automated PII scan and checksums are deferred to the 30-need scale. The validator reports both under `skipped`; no `CHECKSUMS.sha256` file is produced in Stage 1.
- Persian-script variants keep Persian digits (۰۱۲۳۴۵۶۷۸۹); ASCII digits are forbidden there outside protected entities.
- Finglish follows `ch, sh, kh, zh, gh (ق/غ), a (َ/آ), e, o, i, u; drop ع and hamza`; the single-spelling limitation is recorded in `known_limitations`.

## Directory layout

```
stage-1/templates/
  public/
    corpus.jsonl          30 rows: 5 gold + 25 near-miss distractors (all is_synthetic: true)
    queries.jsonl         25 rows: exactly query_id + text
    provenance.json       fixed approved blocks prefilled; fill the empty fields later
  evaluation/
    needs.jsonl           5 rows: one per need, includes constraints + protected spans + gold doc ID
    query_metadata.jsonl  25 rows: derivation graph, generator, edit evidence, counts, validation status
    qrels.jsonl           5 rows: one positive (relevance: 1) pair per need, gold docs only
    validation.jsonl      human validation rows (non-formal variants only; empty until review rounds)
    splits.json           skeleton: one mini-set split (test) holding all 5 needs
  working/
    corpus_review.jsonl   30 rows: one human review row per passage
    adjudication.jsonl    adjudication records (only when a validation round is flagged/disagreed)
  authoring/
    typo_sheet.md         instructions for the human writing `typo` from `formal`
    english_mix_sheet.md  instructions for the human writing `english_mix` from `formal`
    finglish_sheet.md     instructions for the human writing `finglish` from `colloquial`
validator/                  offline validator + tests (see stage-1/README.md)
```

The `.jsonl` files are intentionally 0-byte placeholders; a 0-byte JSONL file is valid empty JSONL. The validator fails the template directory on expected count errors until data is populated.

## File format and shared conventions

- UTF-8, no BOM. JSONL: one JSON object per line, no blank lines, no trailing commas. JSON: one root object.
- Opaque IDs: `doc_id` `^d_[a-z0-9]{4,}$`, `query_id` `^q_[a-z0-9]{4,}$`, `need_id` `^n_[a-z0-9]{4,}$`. Do not encode Persian words or meaning in IDs.
- Pseudonymous codes (`author_id`, `rater_id`, `reviewer_id`, `adjudicator_id`): `^[A-Za-z][A-Za-z0-9_-]*$`. Never real names or contact details.
- Dates: `YYYY-MM-DD`.
- Exact key sets: extra keys are errors everywhere (the only allowed-optional key is `difficulty_tags` in `needs.jsonl`).
- Query counts in metadata are computed on Python strings: `char_length` = Unicode code points (ZWNJ counts as one), `whitespace_token_count` = `len(text.split())`.
- Query text: no leading/trailing whitespace, no repeated spaces, no tabs or non-ASCII whitespace.

## `public/corpus.jsonl` — 30 passages

Required keys: `doc_id`, `parent_doc_id`, `title`, `text`, `doc_type`, `category`, `source`, `source_ref`, `license`, `snapshot_date`, `is_synthetic`, `language`.

- Exactly 30 rows, unique `doc_id`s; `parent_doc_id` is `null` or an existing `doc_id`.
- `is_synthetic` MUST be `true` for all 30 mini-set passages (agent-drafted, human-reviewed).
- `title`/`text`: plain text only; non-empty `text`; no HTML/script tags.
- `doc_type` ∈ `policy`, `product`, `faq`, `guide`, `category`, `other`.
- `source` ∈ `public_web`, `licensed`, `internal`, `synthetic`, `other` (mini-set drafts use `synthetic`).
- `category`, `source_ref`, `license`, `language` are non-empty strings; `snapshot_date` is `YYYY-MM-DD`.
- Content rules (human review, not fully machine-checkable): a gold passage answers its own need from the five rules only and does not copy query wording; a distractor answers no need and contradicts no rule. The validator warns (does not fail) when a query and its gold passage share a ≥4-token run or a ≥30-char common substring.

## `public/queries.jsonl` — 25 queries

Exactly two keys: `query_id`, `text`. Nothing else (no variant labels, no need IDs — those live in `evaluation/query_metadata.jsonl`).

- 5 variants per need: `formal`, `colloquial`, `finglish`, `typo`, `english_mix`.
- Human-written: the 10 supplied `formal`/`colloquial` queries verbatim from `docs/stage-1/inputs.md`, plus human-written `typo`, `english_mix` (from formal) and `finglish` (from colloquial). Humans write variants without seeing gold passage text.
- Arabic letter forms `ي` (U+064A) and `ك` (U+0643) are forbidden in all five variants.
- Persian-script variants (`formal`, `colloquial`, `typo`, `english_mix`): must contain Persian script; no ASCII digits (or other non-Persian decimal digits) outside protected entities; no Latin letters outside protected entities / recorded English spans.
- `finglish`: no Persian/Arabic script characters or ZWNJ outside protected entities; must contain Latin words.

## `evaluation/needs.jsonl` — 5 needs

Required keys: `need_id`, `split`, `scenario`, `intent_category`, `intent_type`, `expected_answer_type`, `formal_query_id`, `answerability`, `constraints`, `gold_doc_ids`, `provenance`. Optional: `difficulty_tags` (array of strings).

- `split` ∈ `train`, `dev`, `test`; all 5 mini-set needs share the one mini-set split (the skeleton uses `test`).
- `scenario`, `intent_category`, `expected_answer_type`: non-empty strings chosen by the reviewer.
- `intent_type` ∈ `policy_conditions`, `procedure_how_to`, `status_check`, `availability_check`, `eligibility_check`, `price_or_fee`, `product_compatibility`, `other`.
- `formal_query_id`: the query_id of this need's `formal` query (must match its metadata row).
- `answerability`: `answerable` for all mini-set needs.
- `constraints`: array (may be empty only if the need has no constraint). Each object has exactly:
  - `constraint_id` (unique non-empty string),
  - `type` ∈ `entity`, `product_attribute`, `order`, `number`, `date`, `policy`, `negation`, `other`,
  - `value` (non-empty string),
  - `protected_surface` (non-empty string that MUST occur verbatim in the formal query; preserved verbatim in `colloquial`, `typo`, `english_mix`, and not overlapped by English spans).
- `gold_doc_ids`: exactly one existing `doc_id`; the 5 needs have 5 distinct gold docs.
- `provenance`: exactly `author_id`, `authoring_method` (`human`, `llm`, `hybrid`), `created_at` (`YYYY-MM-DD`).

## `evaluation/query_metadata.jsonl` — 25 rows

Required keys: `query_id`, `need_id`, `split`, `variant`, `derived_from`, `generator`, `edit_evidence`, `whitespace_token_count`, `char_length`, `validation_status`.

### Source-form graph

| `variant` | `derived_from` | Authored by | Allowed change from source |
|---|---|---|---|
| `formal` | `null` | human (supplied) | — (anchor) |
| `colloquial` | `formal` | human (supplied) | register → natural informal spoken Persian |
| `finglish` | `colloquial` | human | Latin-script Finglish, token-for-token |
| `typo` | `formal` | human | 1–3 character-level typos on ordinary non-protected tokens |
| `english_mix` | `formal` | human | 1–3 English content spans (replace or gloss) in the formal frame |

### `generator`

Exactly `method`, `model_id`, `model_revision`, `prompt_version`. `method` MUST be `human` for mini-set queries, and when `method == "human"` the three model fields MUST be `null`.

### `edit_evidence`

Exactly four arrays: `typo_ops`, `english_spans`, `colloquial_markers`, `finglish_notes`. Only the array matching the variant may be non-empty (all four empty for `formal`).

- **`colloquial`** → `colloquial_markers`: non-empty array of non-empty strings (or non-empty objects with non-empty string values), e.g. informal verbs/particles that justify the register.
- **`typo`** → `typo_ops`: 1–3 operations, each exactly `token_index`, `original`, `edited`, `op`, `char_positions`:
  - `token_index`: 0-based whitespace-token index, distinct across ops; the token must be a plain Persian-script word token (letters only; no digits, Latin, punctuation; ZWNJ allowed in the token but cannot be the edited/deleted/inserted character) and must not lie inside a protected surface.
  - `original`: the formal token at `token_index`; `edited`: the typo token at the same index; all other tokens identical to formal.
  - `op` and `char_positions` (always a one-element array `[pos]`, 0-based offset into `original`):
    - `substitute`: `edited` has the same length; only `original[pos]` differs; both characters are Persian word characters (not ZWNJ).
    - `delete`: `edited == original[:pos] + original[pos+1:]`; `original[pos]` is not ZWNJ.
    - `insert`: `edited == original[:pos] + ch + original[pos:]` with `0 <= pos <= len(original)`; inserted `ch` is a Persian word character (not ZWNJ).
    - `transpose`: `edited == original[:pos] + original[pos+1] + original[pos] + original[pos+2:]` with adjacent unequal characters, neither ZWNJ.
  - Applying the ops to formal must reproduce the typo query exactly (inverse property); typos preserve token count and all protected surfaces verbatim.
  - Warning (not error): a target token with fewer than 3 Persian letters.
- **`english_mix`** → `english_spans`: 1–3 non-overlapping spans, each exactly `start_char`, `end_char`, `english`, `persian_counterpart`, `mode`, `substantive`:
  - `variant_text[start_char:end_char] == english`; `english` contains Latin letters, no Persian/Arabic script, and does not split a Latin word at either boundary.
  - `persian_counterpart` occurs verbatim in the formal query.
  - `mode` ∈ `replace`, `gloss`.
  - At least one span has `substantive: true` (a content word, not a function word).
  - No span overlaps a protected surface, and every protected surface still occurs verbatim in the variant.
  - Frame reconstruction: replacing each span with its `persian_counterpart` (`replace`) or deleting it (`gloss`, stripping emptied `()` parentheses), then normalising whitespace, MUST equal the formal query exactly.
  - Outside recorded spans and protected surfaces, no Latin letters are allowed. Warning when English word tokens exceed 40% of total tokens.
- **`finglish`** → `finglish_notes`: an array with exactly one summary object, exactly `convention`, `token_map`, `ambiguous_tokens`, `all_protected_latin_entities_preserved`:
  - `convention`: `stage1-mini-finglish-v1`.
  - `token_map`: one entry per whitespace token, ordered `token_index` 0..N-1; each entry exactly `token_index`, `colloquial_token`, `finglish_token`, `protected_entity`. Colloquial and Finglish whitespace-token counts must be equal (token-for-token rendering). `colloquial_token`/`finglish_token` must equal the real tokens at that index; `protected_entity` is boolean and MUST be `true` for tokens overlapping a protected surface.
  - `ambiguous_tokens`: array of token indices (empty when none); non-empty raises a warning for human review.
  - `all_protected_latin_entities_preserved`: MUST be `true`.
  - Alphabet/vowel checks on non-protected Finglish tokens: lowercase (uppercase warns), only `a b c d e f g h i j k l m n o p r s t u v y z` (no `q`, `x`, `w`), `c` only as part of `ch`, no doubled vowels `aa ee ii oo uu`, allowed punctuation `.,?!:;()/-_` and ASCII digits. Persian-script protected surfaces in Finglish raise a warning for human confirmation of the rendered value; protected Latin/digit entities must survive verbatim.

### Counts and status

- `whitespace_token_count` and `char_length` MUST equal the actual query text.
- `validation_status` ∈ `passed`, `adjudicated`, `failed`. `failed` blocks the item.
- `formal` rows MUST be `passed` and have no validation rows.
- Non-formal rows MUST be `passed` when the current validation rounds are clean, or `adjudicated` when an accepting adjudication record resolves flagged/disagreed rounds.

## `evaluation/qrels.jsonl` — 5 rows

Exactly `need_id`, `doc_id`, `relevance`. `relevance` is integer `1`. Exactly 5 rows; for each need the qrel `doc_id` set equals `gold_doc_ids`; no distractor may appear.

## `evaluation/validation.jsonl` — human review rows

One row per `(query_id, rater_id, round, protocol)` assessment; duplicate keys are errors. Only non-formal variants get rows (formal is the anchor). Required keys exactly:

`query_id`, `round`, `rater_id`, `rater_background`, `protocol`, `ratings`, `error_flags`, `accept`, `notes`.

- `round` positive integer; `rater_id` pseudonym; `rater_background` non-empty string (e.g. `native_fa`); `notes` string; `accept` boolean.
- `protocol` ∈ `interpretability_variant_only`, `equivalence_side_by_side`.
- `error_flags`: array of unique strings from: `real_word_typo`, `protected_span_changed`, `intent_shift`, `answer_type_changed`, `constraint_added`, `constraint_removed`, `not_natural`, `still_contains_persian_script`, `unexpected_english`, `finglish_hard_to_read`, `copy_from_gold`, `pii`.
- `ratings` MUST contain exactly these nine keys (value `null` when not applicable):
  `naturalness_1_5`, `register_authenticity_1_5`, `intent_preserved`, `meaning_equivalence_1_5`, `constraint_preservation`, `typo_interpretability_1_5`, `typo_reads_accidental`, `finglish_recoverability_1_5`, `english_mix_naturalness_1_5`.

Filled keys by protocol and variant (all other keys MUST be `null`):

| Protocol | Variant | Required non-null ratings |
|---|---|---|
| `interpretability_variant_only` | `colloquial` | `naturalness_1_5`, `register_authenticity_1_5` |
| `interpretability_variant_only` | `finglish` | `naturalness_1_5`, `register_authenticity_1_5`, `finglish_recoverability_1_5` |
| `interpretability_variant_only` | `english_mix` | `naturalness_1_5`, `register_authenticity_1_5`, `english_mix_naturalness_1_5` |
| `interpretability_variant_only` | `typo` | `typo_interpretability_1_5`, `typo_reads_accidental` |
| `equivalence_side_by_side` | any non-formal | `intent_preserved`, `meaning_equivalence_1_5`, `constraint_preservation` |

Boolean ratings: `intent_preserved`, `constraint_preservation`, `typo_reads_accidental`; all other ratings are integers 1–5.

**Current-round cleanliness.** For every non-formal query and each protocol, rows must exist. Take the maximum `round` for that `(query, protocol)`; every row in that round must be clean:
- schema/ratings valid, `accept: true`, `error_flags: []`;
- `equivalence_side_by_side`: `intent_preserved: true`, `constraint_preservation: true`, integer `meaning_equivalence_1_5`;
- `interpretability_variant_only`: for `typo`, `typo_reads_accidental: true`; numeric ratings present as required above.
- If several raters have rows in the current round, they must agree on the critical signature: `(accept, sorted error_flags, intent_preserved, constraint_preservation)` for equivalence, and `(accept, sorted error_flags, typo_reads_accidental)` for interpretability.

If any current round is not clean, the query needs an accepting adjudication record and `validation_status: adjudicated`; otherwise the validator reports unresolved validation. More than one non-clean round requires the round be re-run in a higher round or adjudicated.

## `working/adjudication.jsonl` — adjudication records

Required keys exactly: `adjudication_id`, `query_id`, `adjudicator_id`, `original_rows`, `final_decision`, `reason`, `created_at`.

- `adjudication_id` unique non-empty string; `adjudicator_id` pseudonym; `reason` non-empty string; `created_at` `YYYY-MM-DD`.
- `query_id`: non-formal query.
- `original_rows`: non-empty array of objects with exactly `rater_id`, `round`, `protocol`; each reference MUST match an existing validation row for that `query_id`.
- `final_decision` ∈ `accept`, `reject`, `revise`. Only `accept` resolves flagged/disagreed current rounds (and then `validation_status` must be `adjudicated`). A non-accept adjudication on the only record for a query is an error; unresolved rounds remain errors.

## `evaluation/splits.json`

Keys exactly: `version`, `group_key`, `seed`, `splits`. `group_key` MUST be `need_id`; `version` and `seed` non-empty recorded strings. `splits` has `train`, `dev`, `test` arrays of need IDs; the mini-set uses exactly one non-empty split list containing all 5 needs, matching each need's `split` (skeleton: `test`). Every need in exactly one list; no unknown IDs.

## `working/corpus_review.jsonl` — 30 human review rows

Required keys exactly: `doc_id`, `reviewer_id`, `rule_ids`, `rule_fidelity`, `no_rule_contradiction`, `answers_any_need`, `copies_query_wording`, `decision`, `notes`.

- One row per corpus doc (30 total), unique `doc_id`; `reviewer_id` pseudonym; `notes` string.
- `rule_ids`: non-empty unique subset of integers 1..5 (which supplied rules the passage is built from).
- `rule_fidelity` MUST be `true`; `no_rule_contradiction` MUST be `true`; `copies_query_wording` MUST be `false`; `decision` MUST be `accept`.
- `answers_any_need`: `true` for gold passages (the 5 gold docs), `false` for all 25 near-miss distractors.

## `public/provenance.json`

Prefilled fixed blocks (must remain byte-for-value equal to the approved values; the validator checks them):
- `schema_version`: `"1.0.0"`.
- `mini_set_limits`: `purpose: process_validation_only`, `go_no_go_conclusions: not_applicable`, `pii_scan: deferred_to_30_need_scale`, `checksums: deferred_to_30_need_scale`.
- `conventions`: Finglish romanization block (`id: stage1-mini-finglish-v1`, approved string, digraphs, vowels, dropped `ع`/`hamza`, `gh` covers `ق`/`غ`, `a` covers `َ`/`آ`) and digits note.
- `checksum_manifest`: `{"status": "deferred_to_30_need_scale"}`.
- `known_limitations`: keeps the accepted Finglish single-spelling limitation; may add more.

To fill when the mini-set is frozen: `semantic_version`, `release_date`, `corpus_snapshot_date` (`YYYY-MM-DD`), `corpus_snapshot_hash` (`null` or string), `source_domains_or_licences` (non-empty array), `annotation_protocol_version`, `generator_judge_models` (array; empty for human-only), `validation_summary` (`rounds` array, `iaa` null or value, `notes` string), `tie_breaking_aggregation_constants`, and `counts`.

`counts` keys exactly: `needs`, `queries`, `variants`, `passages`, `gold_passages`, `distractor_passages`, `by_split`, `by_variant`, `by_scenario`, `by_doc_type`. All must equal the values computed from the data:
expected totals are needs 5, queries 25, variants 5, passages 30, gold 5, distractors 25; `by_*` are frequency maps of the actual loaded rows (only non-zero categories appear).

## Validation and review protocol reminders

- Rater IDs are pseudonymous; validation rows never contain real names/contact details.
- `interpretability_variant_only` shows the variant only (no formal, no variant label). `equivalence_side_by_side` shows formal and variant side by side.
- Any automated flag (overlap warnings, Finglish ambiguous/uppercase/protected warnings) and any MUST failure goes to a human adjudicator; a `reject`/`revise` decision requires re-authoring and re-validation, and a need can never remain with fewer than five variants.
- All S1 mini-set passages are synthetic (`is_synthetic: true`) and each has an individual human review row in `working/corpus_review.jsonl`.

## Running the validator on these templates

```
python stage-1/validator/validate.py stage-1/templates
```

The command is expected to exit `1` on the empty skeleton (count and placeholder-field errors) and prints the skipped `pii_scan` / `checksums` checks. See `stage-1/README.md` for the full check list and tests.
