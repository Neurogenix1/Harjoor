# Stage 2 synthetic dev queries — `dev` split only; synthetic, AI-written, not human-validated

**Do not report these queries as test data.** Every row in this directory belongs to the **`dev`** split. These are the 20 synthetic dev queries supplied on 2026-12-27 under the heading `مجموعه‌ی تنظیم (synthetic dev)`: 5 needs × 4 variants (`colloquial`, `finglish`, `typo`, `english_mix`). All 20 rows are flagged `is_synthetic: true`, `authoring_method: "llm"`, `is_ai_written: true`, `human_validated: false`, `validation_status: "not_validated"`. They have not been human-validated and must not be used for headline/test reporting or for go/no-go conclusions.

The proposed Finglish-to-Persian `baseline_rewrite` plan (no rewrite code yet) is in [`baseline_rewrite_plan.md`](baseline_rewrite_plan.md).

## Files

| File | Rows | Purpose |
|---|---:|---|
| `queries.jsonl` | 20 | Public, text-only rewriter input: **exactly** `query_id` and `text`; sorted by opaque `query_id`, not by need/variant order. This is the only query file a rewriter process may read. |
| `query_metadata.jsonl` | 20 | Evaluation-only metadata: `query_id`, `need_id`, `split`, `variant`, lineage, synthetic/AI/validation flags, character and whitespace-token counts. Keep outside the future rewriter process. |
| `needs.jsonl` | 5 | Dev need IDs, supplied Persian labels, working English glosses, member query IDs, and synthetic/AI/validation flags. No gold documents or qrels. |
| `splits.json` | — | `dev` holds the 5 dev need IDs; `train` and `test` are empty. The empty `test` list means no test data is included here; it is not a test split. |
| `provenance.json` | — | Source, exact counts, synthetic/AI/not-validated flags, allowed use, and limitations. |
| `baseline_rewrite_plan.md` | — | Plan only for the `baseline_rewrite` step; no rewrite implementation or run yet. |

## Needs and query IDs

The opaque IDs were assigned deterministically from a fixed dev salt; they do not encode need meaning or variant labels. The supplied Persian need labels are preserved exactly.

| `need_id` | Supplied label | Working gloss (not supplied) | `colloquial` | `finglish` | `typo` | `english_mix` |
|---|---|---|---|---|---|---|
| `n_6b7bf7aa` | `لغو` | cancellation | `q_2d89e72b` | `q_41bbdeee` | `q_f832d07a` | `q_dbf8e4b4` |
| `n_65553a64` | `نشانی` | address | `q_7df8ea8b` | `q_3028cc21` | `q_d92c8a98` | `q_012321fe` |
| `n_d20c946e` | `زمان تحویل` | delivery time | `q_3420e67c` | `q_85853b9e` | `q_36970b5c` | `q_64123f2a` |
| `n_52791a31` | `کالای اشتباه` | wrong item | `q_c59eee84` | `q_0936d39f` | `q_06b55814` | `q_7f3ba54c` |
| `n_4025773b` | `کسر وجه` | deduction | `q_afb8fa7c` | `q_fb465201` | `q_9c85cfd2` | `q_0d5a3565` |

## Transcription and preservation checks

- All 20 texts were copied verbatim from the supplied tables; no query text was edited. The Persian comma `،`, Persian question mark `؟`, ASCII `?`/`,`, and Latin spans are preserved exactly.
- ZWNJ (U+200C) is preserved in the six forms `می‌تونم`, `می‌تواتم`, `می‌توانم` (three rows), `می‌رسه`, `می‌رسد` (two rows), and `کرده‌ام` (two rows): 10 ZWNJ characters in total across the 20 queries (1 each in 10 rows; 0 in the other 10).
- The supplied typo tokens are preserved exactly: `تواتم`, `تحوبل`, `زمتنی`, `دریافن`, `حسایم`.
- The supplied English-mix Latin spans are preserved exactly: `cancel` (1 row), `address` (1), `order` (2), `item` (1). No other Latin spans occur outside the Finglish rows; the Finglish rows contain no Persian/Arabic script.
- Arabic letter forms `ي` (U+064A) and `ك` (U+0643) do not occur.
- `query_metadata.jsonl` counts match the texts: `char_length` is Unicode code-point length and `whitespace_token_count` is `len(text.split())`.
- Lineage recorded: `finglish` derives from its paired `colloquial` query (the pair is linked by `derived_from_query_id`); `typo` and `english_mix` are marked as deriving from a `formal` source, but **no formal anchors were supplied**, so `derived_from_query_id` is `null` for them. `colloquial` has no supplied source and no formal anchor.

## Not supplied / not available in this directory

- **No `formal` anchors** (hence 4 variants per need, not 5).
- **No dev corpus, gold documents, qrels, or protected-span annotations**; dev retrieval metrics (Recall/MRR) and formal-side rewrite cost cannot be computed from this directory.
- **No human validation** (all rows `human_validated: false`, `validation_status: "not_validated"`).
- **No test data**; `test` is empty in `splits.json` and no Stage 1 test rows are copied here.

## Critical limitation: test queries were already seen

The Stage 1 test queries were already seen earlier during the Stage 2 exploratory baseline, including rankings and rank-1 misses. The test split is therefore **not blind to the agent**. Do not inspect or tune on test queries, test qrels, or test scores. Any future test evaluation performed by this agent is contaminated/non-confirmatory unless run by an independent blind operator or replaced by a fresh hidden test set. The Stage 1 mini-set itself remains unreviewed / process-test-only.

## Status

Saved for review. No rewrite code, dependency installation, model download, or `baseline_rewrite` run has been done. See `baseline_rewrite_plan.md` for the proposed options, licences, blindness controls, and dev-only tuning protocol.
