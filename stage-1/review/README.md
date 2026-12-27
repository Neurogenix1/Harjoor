# Stage 1 review sheets — query ratings pending; A1 later passage judgement recorded

R1 query ratings have not been submitted. All query rating fields remain blank,
and all 25 `evaluation/query_metadata.jsonl` rows remain `validation_status: "pending"`.

A1's later 30-passage judgement is recorded and supersedes the earlier
`yes`/`partial`/`no` table (typed with an AI tool, confirmed by A1). The five
gold passages answer needs 1–5 respectively: `d_m7k2p9` → need 1, `d_r4x8n1` →
need 2, `d_t9c3v6` → need 3, `d_h2w5s8` → need 4, `d_y6b1q4` → need 5. The other
25 passages answer none. Only fields stated by that judgement are filled:
`reviewer_id: A1`, `answers_any_need` (`true` for the five gold passages,
`false` for the other 25), and the later judgement in `notes` (which records
that the earlier table is superseded). `rule_ids` in the JSONL stays at its
prefilled value; `rule_fidelity`, `no_rule_contradiction`,
`copies_query_wording` remain blank/null, and `decision` remains `pending`.
Corpus review is therefore not validator-complete and no passage has been
marked `accept`.

## Files

- `naturalness_blind.csv` — 25 queries, each alone. No variant or need labels.
  Fill `rater_id`, `naturalness_1_5`, and `notes`.
- `equivalence_blind.csv` — 20 non-formal variants, each beside its source form.
  No variant or need labels. Fill `rater_id`, `intent_preserved`,
  `meaning_equivalence_1_5`, `constraint_preservation`, and `notes`.
- `needs_reference.csv` — the 5 needs and the 5 source rules.
- `passages_review.csv` — 30 passages in shuffled review order; A1 later judgement filled.
- `passages_review.md` — the same 30 passages with the 5 needs/rules for reading; A1 later judgement filled.

## Status

- `evaluation/validation.jsonl` is empty.
- `evaluation/query_metadata.jsonl` has `validation_status: "pending"` for all 25 queries.
- `working/corpus_review.jsonl` has `reviewer_id: "A1"`, `answers_any_need` set from A1's later judgement, the later judgement in `notes` (noting the earlier yes/partial table superseded), other schema fields null, and `decision: "pending"`.
- `public/provenance.json` records that R1 query validation is pending and that A1's later passage judgement is recorded (superseding the earlier yes/partial table) while corpus review remains schema-incomplete.

Human judgements are recorded only from the reviewer's actual supplied answers.
