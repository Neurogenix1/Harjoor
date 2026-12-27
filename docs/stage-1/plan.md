# Stage 1 plan — 5-need mini-set (25 queries, 30 passages)

**Status:** Approved 2026-12-26 with limits (below). Spec stays frozen at v1.0.0. Phase 0 (templates + validator) is the only work authorised until reviewer checks them; no passages or query variants yet; no model runs in Stage 1.

## Approved limits (2026-12-26)
- Skip automated PII scan and checksums until scaling to 30 needs; the validator reports both as deferred.
- Mini-set tests the process only: no go/no-go conclusions and no scaling decision from it.
- Finglish convention: `ch, sh, kh, zh, gh (ق/غ), a (َ/آ), e, o, i, u; drop ع and hamza`.
- Persian-script variants keep Persian digits; ASCII digits are forbidden there.

## Scope and fixed inputs
- **Source of truth:** the five supplied store rules only. The ten supplied formal/colloquial queries are copied verbatim.
- **Mini-set:** 5 needs × 5 variants = 25 queries; 30 passages = 5 gold (one per need) + 25 near-miss distractors.
- **Authorship:** humans write `typo` (from formal), `english_mix` (from formal), and `finglish` (from colloquial). The agent drafts passages only after approval, flags all `synthetic`, and a human reviews each one.
- **Hard constraints:** gold passages do not copy query wording; no distractor answers any need or contradicts any rule.

## Files and templates (spec §4.1, schema v1.0.0)
- Inputs: `docs/stage-1/inputs.md` (5 rules + 10 queries verbatim); templates README.
- `public/corpus.jsonl` (30); `public/queries.jsonl` (25; `query_id`+`text` only); `evaluation/needs.jsonl` (5: `intent_type`, `expected_answer_type`, constraints, protected spans, `formal_query_id`, gold IDs); `evaluation/query_metadata.jsonl` (25: `derived_from`, typo ops, English spans, Finglish token map); `evaluation/qrels.jsonl` (5 gold pairs); `evaluation/validation.jsonl`; `evaluation/splits.json` (one mini-set split); `public/provenance.json` (synthetic flags, IDs, conventions, Finglish limitation); `CHECKSUMS.sha256` deferred to 30-need scale.
- Human-authoring sheets for the three human-written variants; JSONL skeletons with field shapes only.

## Validator checks (offline, no model/API)
- **Schema/counts:** parsing, keys/types/enums; counts 30/5/5/25/25; one gold and all five variants per need; opaque unique IDs; query keys exactly `query_id`, `text`.
- **Source forms/text:** `derived_from` graph; typo = formal + 1–3 documented ops, inverse recovers formal; english_mix frame outside spans = formal with 1–3 recorded spans; finglish has no Persian outside protected entities and a complete colloquial→finglish token map; protected values/digits follow confirmed conventions.
- **Integrity/leakage:** same split/gold for variants; gold IDs exist, no distractor in qrels; n-gram/longest-common-substring overlap audit flagged for review; Arabic `ي`/`ك`, ZWNJ, stray-script checks; all 30 passages `is_synthetic: true`; automated PII scan deferred (skipped check reported).
- **Review records:** required naturalness and equivalence/intent/constraint rows; `intent_preserved` present; no accepted item with open MUST failure or failed flag; per-passage review log complete.
- Per-item errors + summary; non-zero exit on error; valid fixture passes and broken fixtures fail per rule.

## Review order
1. Approved 2026-12-26; conventions recorded as above. Confirm the five `intent_type`/expected-answer-type labels, protected spans, and author/reviewer IDs.
2. Reviewer checks templates and validator.
3. Agent drafts 30 passages from the five rules only; human reviews all 30 one by one (rule fidelity, no-answer/no-contradiction, no query copying); revise until accepted; freeze corpus.
4. Human authors write the three non-supplied variants without seeing gold passage text.
5. Validator run (authors fix); variant-alone naturalness/interpretability round; equivalence/intent/constraint round against declared source; adjudicate flags.
6. Final validator run, overlap/leakage audit, provenance; reviewer signs off mini-set freeze. (PII scan and checksums deferred; no automated PII flags in done criteria.)

## Done criteria
- **Corpus:** 30/30 human-accepted (5 gold, 25 near-miss); zero distractors answer a need or contradict a rule; zero gold passages copy query wording beyond the agreed overlap check; all synthetic-flagged and traceable to rules.
- **Queries:** 25/25 validator-clean and human-authored (10 formal/colloquial verbatim; 15 typo/finglish/english_mix from declared sources); fixed intent and expected answer type per need.
- **Reviews:** 100% adjudicated E1 intent/equivalence/constraint pass and naturalness/interpretability acceptance; no open MUST or leakage flag (automated PII scan/checksums deferred).
- **Freeze:** files, validation log, provenance frozen with reviewer sign-off; friction log closed. This mini-set is process-only: no go/no-go conclusion is drawn and it does not gate the 30-need scaling decision.
