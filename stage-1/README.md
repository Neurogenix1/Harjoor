# Stage 1 — 5-need mini-set: Phase 0 deliverables (templates + offline validator)

**Status:** Phase 0 built and awaiting reviewer inspection. Spec v1.0.0 remains frozen. No passages and no query variants have been drafted; humans will write `typo`, `english_mix`, and `finglish`, and the agent may draft the 30 synthetic passages only after the reviewer accepts these templates + validator and directs the next step.

**Approved plan and inputs:** `docs/stage-1/plan.md`, `docs/stage-1/inputs.md`, frozen spec `docs/stage-0/spec.md`.
**Approved limits (2026-12-26):** process-only mini-set (no go/no-go or scaling conclusion); automated PII scan and checksums deferred to the 30-need scale (reported as skipped); Persian digits kept in Persian-script variants (ASCII digits forbidden there outside protected entities); Finglish convention `ch, sh, kh, zh, gh (ق/غ), a (َ/آ), e, o, i, u; drop ع and hamza`.

## What is in this directory

```
stage-1/
  README.md                     this file
  templates/                    empty/skeleton dataset files prefilled with approved provenance blocks
    README.md                   data dictionary: every file's schema, conventions, validation/adjudication rules
    public/{corpus.jsonl, queries.jsonl, provenance.json}
    evaluation/{needs.jsonl, query_metadata.jsonl, qrels.jsonl, validation.jsonl, splits.json}
    working/{corpus_review.jsonl, adjudication.jsonl}
    authoring/{typo_sheet.md, english_mix_sheet.md, finglish_sheet.md}
  validator/                    offline validator, synthetic test fixtures, unit tests (stdlib only)
    validate.py                 CLI + validate_dataset() orchestrator
    common.py                   constants: counts, key sets, regexes, enums, loaders, Report
    data_checks.py              corpus/queries/needs/metadata/qrels/splits/review/provenance checks
    textrules.py                text rules: script/digits, typo, english_mix, finglish, overlap audit
    review_checks.py            human validation rows + adjudication resolution
    fixture_builder.py          builds a synthetic valid dataset in temp dirs for tests only
    test_validate.py            114 unit tests (valid fixture + one or more broken fixtures per rule)
```

`templates/evaluation/splits.json` and `templates/public/provenance.json` are prefilled skeletons; the eight `.jsonl` files are 0-byte placeholders (valid empty JSONL) waiting for approved authoring.

## Running the validator

```
python stage-1/validator/validate.py stage-1/templates
python stage-1/validator/validate.py <dataset_dir> --json-report report.json
```

- Exit code `0` = no errors (warnings and skipped checks allowed); `1` = at least one error or unwritable report path.
- Output lists loaded/expected counts, overlap-audit maxima, skipped (deferred) checks, and every error/warning with check name and path. `--json-report` writes the full `Report.as_dict()` as UTF-8 JSON.
- On the empty `stage-1/templates` directory the validator exits `1` with the expected count/placeholder errors and still lists `pii_scan` and `checksums` under skipped checks.
- Windows consoles: the CLI reconfigures stdout/stderr to UTF-8 so Persian text in messages prints safely.

Run the tests:

```
python -m unittest discover -s stage-1/validator -p "test_*.py" -v
```

All tests build synthetic datasets in temporary directories via `fixture_builder.py` (invented sentences, not the supplied queries and not the mini-set). The fixture is a complete valid 5-need / 25-query / 30-passage dataset that passes with 0 errors and only the expected Finglish protected-surface warnings (5), proving the validator does not require the deferred checks.

## What the validator checks

**Loading/schema/counts**
- Every required file exists; strict JSONL (UTF-8 no BOM, one JSON object per line, no blank lines); JSON root object; exact key sets (extra keys are errors; only `difficulty_tags` is optional in needs).
- Counts: 30 passages (5 gold + 25 distractors, 5 distinct gold docs), 5 needs, 25 queries, 25 metadata rows, 5 qrels rows, 30 corpus-review rows; one row per non-formal query per protocol (40 validation rows when one rater per protocol, at least 40 otherwise).
- Opaque ID regexes `^d_/q_/n_[a-z0-9]{4,}$`; uniqueness; query keys exactly `{query_id, text}`; pseudonymous codes for author/rater/reviewer/adjudicator.

**Corpus / needs / metadata integrity**
- Corpus: allowed enums (`doc_type`, `source`, `language` non-empty etc.), plain text (no HTML), `parent_doc_id` resolves, all 30 `is_synthetic: true`.
- Needs: enums (`split`, `intent_type`, `answerability` = `answerable`), exactly one gold doc per need, constraints schema, `protected_surface` occurs verbatim in the formal query, need `provenance` shape.
- Metadata: `derived_from` graph (`formal→null`, `colloquial→formal`, `finglish→colloquial`, `typo→formal`, `english_mix→formal`), all five variants present per need, `formal_query_id` link, `generator.method == "human"` with null model fields, `edit_evidence` four arrays with only the variant-relevant one populated, `char_length`/`whitespace_token_count` exact, split matches need, `validation_status`.

**Query-text rules**
- All variants: Arabic `ي`/`ك` forbidden; no leading/trailing/repeated/non-space whitespace; Persian-script variants need Persian script, no Latin outside protected entities/English spans, and only Persian digits (۰–۹) outside protected entities; `finglish` has no Persian/Arabic script or ZWNJ outside protected entities and must contain Latin words.
- `colloquial`: non-empty `colloquial_markers`; protected surfaces preserved verbatim.
- `typo`: 1–3 ops on distinct plain Persian word tokens outside protected spans; op semantics for `substitute`/`delete`/`insert`/`transpose`; applying ops to formal reproduces typo exactly; protected surfaces preserved; target token <3 letters warns.
- `english_mix`: 1–3 non-overlapping spans whose offsets match the text; Latin letters, no Persian script, no split Latin words; `persian_counterpart` verbatim in formal; `mode` replace/gloss; ≥1 substantive span; protected surfaces preserved verbatim and not overlapped; frame reconstruction outside spans equals formal (gloss parentheses/whitespace tolerated); English token share >40% warns.
- `finglish`: single summary note object; convention id `stage1-mini-finglish-v1`; token-for-token alignment with colloquial via `token_map` (ordered 0..N-1); `protected_entity` true for protected tokens; `all_protected_latin_entities_preserved: true`; alphabet/vowel rules (lowercase warning, no `q`/`x`/`w`, `c` only in `ch`, no `aa/ee/ii/oo/uu`, allowed punctuation, ASCII digits allowed); Persian-script protected surfaces warn for human confirmation, protected Latin/digit entities must survive; non-empty `ambiguous_tokens` warns.

**Leakage / splits / qrels**
- qrels reference existing needs/docs, relevance `1`, exactly the gold set per need (a distractor in qrels is an error), 5 distinct gold docs.
- splits: `group_key == "need_id"`, non-empty version/seed, all needs in exactly one list, exactly one non-empty split list for the mini-set, need split matches; unknown IDs rejected.
- Overlap audit (queries vs their need's gold passages, normalized): warns (does not fail) when the longest common token run is ≥4 or the longest common character substring is ≥30, so a human can review possible gold copying; maxima reported in `info.overlap_max`.

**Human validation and adjudication**
- Validation rows only for non-formal variants; formal anchor has no validation rows and must have `validation_status: "passed"`.
- Exact nine rating keys; protocol/variant required ratings (see `templates/README.md`); boolean vs 1–5 typing; unique `(query_id, rater_id, round, protocol)` keys; controlled `error_flags` vocabulary.
- Both protocols required for every non-formal query. For each `(query, protocol)` the maximum round must be clean (`accept: true`, no flags, required booleans true, required ratings present) and multiple current raters must agree on the critical signature; otherwise an accepting adjudication record referencing existing rows is required and `validation_status` must be `adjudicated`. Non-accept adjudications do not resolve flags. `failed` blocks the item.

**Corpus review and provenance**
- One human review row per passage: `rule_ids` non-empty unique subset of 1..5; `rule_fidelity`/`no_rule_contradiction` true; `copies_query_wording` false; `decision: accept`; `answers_any_need` true for gold, false for distractors.
- Provenance: exact `mini_set_limits` and `conventions` blocks (approved 2026-12-26), Finglish single-spelling limitation present in `known_limitations`, `checksum_manifest.status == "deferred_to_30_need_scale"`, `schema_version == "1.0.0"`, required dates/strings, and all `counts` (totals and `by_*` maps) equal to the values computed from the loaded data.

**Explicitly skipped (deferred, reported under `skipped`)**
- `pii_scan` and `checksums` — deferred to the 30-need scale per the approved 2026-12-26 limits. No PII scan is run and no checksum manifest file is required.

## Reviewer decisions still needed before data authoring

1. Accept (or request changes to) these templates, the validator, and the authoring sheets.
2. Confirm the five `intent_type` / `expected_answer_type` labels, scenario/category names, and constraint types for the 5 needs.
3. Confirm the protected surfaces per need (they must occur verbatim in the supplied formal queries).
4. Provide pseudonymous author/reviewer/rater/adjudicator IDs and the split version/seed strings.
5. Direct the next step: agent drafts the 30 synthetic passages from the five supplied rules only; human reviews each one (rule fidelity, no answer/no contradiction, no query copying); only then humans write the three non-supplied variants without seeing gold passage text.

## Scope reminders

- Supplied 5 rules and 10 formal/colloquial queries are copied verbatim only in `docs/stage-1/inputs.md`; they have **not** been transcribed into the dataset templates yet.
- No passage text, no query variants, no synthetic data exist in `stage-1/templates`; the only Persian sentences in this directory are generic schema documentation/placeholder phrasing and the approved Finglish convention string.
- Stage 1 has no model runs, no retrieval scoring, and no go/no-go or scaling conclusion.
