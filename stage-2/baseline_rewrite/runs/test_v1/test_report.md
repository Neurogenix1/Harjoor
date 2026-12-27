# Stage 2 `baseline_rewrite` — UNREVIEWED test-split process run (`test_v1`)

**Status: UNREVIEWED — process test only. This is a separate baseline table, NOT the `primary_native` headline, and NOT a benchmark result.**

The frozen `dev_v1` configuration was applied unchanged to the Stage 1 test queries (25 queries: 5 needs × 5 variants), once. **The test queries were already seen earlier during the Stage 2 exploratory baseline, including rankings and rank-1 misses; the test split is not blind to the agent, so this run is contaminated/non-confirmatory.** The Stage 1 mini-set is itself unreviewed: R1 query validation ratings are pending (all 25 rows `validation_status: "pending"`, `validation.jsonl` empty), A1's passage verdicts remain partial, and the Stage 1 validator has expected pending-review/schema errors. No tuning, no hand fixes, and no configuration changes after seeing results.

## Configuration (frozen; unchanged from `dev_v1`)

- **Pipeline:** `baseline_norm` (`baseline-norm-v1`) → single blind rewriter (`elektito/finglish` 1.5.1 @ `b71250293c26ba5401cc156a88b6da340a52ed6b` + punctuation-preserving wrapper) → frozen native retrieval configuration.
- **Frozen identity:** `baseline_norm.py`, `rewriter.py`, the vendored package/data and `vendor_manifest.json` hashes equal the `dev_v1` manifest (all checks passed). Rewriter defaults: `max_word_size=15`, `cutoff=3`, library candidate order, default data; no tuning, no per-query edits.
- **Blind rewrite step:** the runner read only `stage-1/templates/public/queries.jsonl` (`query_id`, `text`); metadata was joined only evaluator-side after outputs were fixed. Reverse-order processing produced identical outputs.
- **Query-only, corpus frozen:** `baseline_rewrite` is query-only in this run (spec §6.6 B2). Corpus documents are raw and unchanged; no document normalization was applied. The corpus, retrieval configurations, prompts, pooling, truncation, dtype and tie-break are the frozen exploratory ones; the before rankings are the frozen exploratory `primary_native` rankings.
- **Single frozen evaluation:** no tuning, hand fixes or configuration changes after seeing results; outputs are frozen before evaluation.
- **Harness note:** the first retrieval invocation finished BM25 scoring but failed while serializing the BM25 manifest (a path-key bug, no scores inspected). The manifest code was corrected and the runner invoked again before evaluation; BM25 scoring is deterministic and no retrieval configuration or input changed. The dense systems ran once. No result-driven rerun occurred.

## Rewritten text of each test query (all 25)

`normalized_text` equals `original_text` for 25/25 test queries (`baseline_norm` changed 0/25); it is included in `rewritten_text_log.jsonl` and `rewritten_queries.csv`.

| Need | Variant | Query ID | Original test text | Rewritten text | Route / status |
|---|---|---|---|---|---|
| `n_7k2m9x` | `formal` | `q_kh1t7z` | `چگونه می‌توانم وضعیت سفارش خود را پیگیری کنم؟` | `چگونه می‌توانم وضعیت سفارش خود را پیگیری کنم؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_7k2m9x` | `colloquial` | `q_engyc3` | `سفارش دادم، الان از کجا ببینم به کجا رسیده؟` | `سفارش دادم، الان از کجا ببینم به کجا رسیده؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_7k2m9x` | `finglish` | `q_02a0ge` | `sefaresh dadam, alan az koja bebinam be koja reside?` | `سفارش دادم, آلن از کجا ببینم به کجا رسید?` | `transliterate_latin` / `transliterated` (**changed**) |
| `n_7k2m9x` | `typo` | `q_9kf59l` | `چگونه می‌توانم وضعیت سفارش خود را پیگیزی کنم؟` | `چگونه می‌توانم وضعیت سفارش خود را پیگیزی کنم؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_7k2m9x` | `english_mix` | `q_87877i` | `چگونه می‌توانم وضعیت order خود را پیگیری کنم؟` | `چگونه می‌توانم وضعیت order خود را پیگیری کنم؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_4p8q1v` | `formal` | `q_hojeso` | `برای بازگرداندن کالای خریداری‌شده چه شرایطی وجود دارد؟` | `برای بازگرداندن کالای خریداری‌شده چه شرایطی وجود دارد؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_4p8q1v` | `colloquial` | `q_aaa8oj` | `اگه بخوام جنسی که خریدم رو پس بدم، چه شرایطی داره؟` | `اگه بخوام جنسی که خریدم رو پس بدم، چه شرایطی داره؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_4p8q1v` | `finglish` | `q_qpc1rn` | `age bekham jensi ke kharidam ro pas bedam, che sharayeti dare?` | `اگه بخوام جنسی که خریدم رو پس بدم, چه شریعتی در?` | `transliterate_latin` / `transliterated` (**changed**) |
| `n_4p8q1v` | `typo` | `q_i65cj4` | `برای بازگردادن کالای خریداری‌شده چه شرایطی وجود دارد؟` | `برای بازگردادن کالای خریداری‌شده چه شرایطی وجود دارد؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_4p8q1v` | `english_mix` | `q_79sq2s` | `برای return کالای خریداری‌شده چه شرایطی وجود دارد؟` | `برای return کالای خریداری‌شده چه شرایطی وجود دارد؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_9r3t6w` | `formal` | `q_9iotft` | `پس از تأیید مرجوعی، مبلغ پرداختی چه زمانی به حساب من بازگردانده می‌شود؟` | `پس از تأیید مرجوعی، مبلغ پرداختی چه زمانی به حساب من بازگردانده می‌شود؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_9r3t6w` | `colloquial` | `q_guwbxa` | `مرجوعیم تأیید شده، پولم کی برمی‌گرده به حسابم؟` | `مرجوعیم تأیید شده، پولم کی برمی‌گرده به حسابم؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_9r3t6w` | `finglish` | `q_nyi5ma` | `marjuim taid shode, pulam ki barmigarde be hesabam?` | `مرجویم تائید شد, پولم کی برمیگردع به هسبم?` | `transliterate_latin` / `transliterated` (**changed**) |
| `n_9r3t6w` | `typo` | `q_tj3184` | `پس از تأیید مرجوعی، مبلغ پرداخی چه زمانی به حساب من بازگردانده می‌شود؟` | `پس از تأیید مرجوعی، مبلغ پرداخی چه زمانی به حساب من بازگردانده می‌شود؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_9r3t6w` | `english_mix` | `q_m4hebp` | `پس از تأیید مرجوعی، مبلغ پرداختی چه زمانی به حساب من refund می‌شود؟` | `پس از تأیید مرجوعی، مبلغ پرداختی چه زمانی به حساب من refund می‌شود؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_2h5n8c` | `formal` | `q_rmoy7i` | `هزینه ارسال سفارش چگونه محاسبه می‌شود؟` | `هزینه ارسال سفارش چگونه محاسبه می‌شود؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_2h5n8c` | `colloquial` | `q_10lgtv` | `هزینه ارسال سفارش رو چجوری حساب می‌کنین؟` | `هزینه ارسال سفارش رو چجوری حساب می‌کنین؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_2h5n8c` | `finglish` | `q_36d8x7` | `hazine ersal sefaresh ro chejuri hesab mikonin?` | `هزینه ارسال سفارش رو چجوری حساب میکنین?` | `transliterate_latin` / `transliterated` (**changed**) |
| `n_2h5n8c` | `typo` | `q_2rgvwy` | `هزینه ارسال سفارش چگونه محاسیه می‌شود؟` | `هزینه ارسال سفارش چگونه محاسیه می‌شود؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_2h5n8c` | `english_mix` | `q_oaxehv` | `هزینه shipping سفارش چگونه محاسبه می‌شود؟` | `هزینه shipping سفارش چگونه محاسبه می‌شود؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_6s1y4b` | `formal` | `q_46srqk` | `آیا لوازم برقی فروشگاه ضمانت‌نامه دارند و مدت اعتبار آن چقدر است؟` | `آیا لوازم برقی فروشگاه ضمانت‌نامه دارند و مدت اعتبار آن چقدر است؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_6s1y4b` | `colloquial` | `q_50c86d` | `لوازم برقی‌تون گارانتی دارن؟ چند وقته؟` | `لوازم برقی‌تون گارانتی دارن؟ چند وقته؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_6s1y4b` | `finglish` | `q_wqs0bl` | `lavazem barghitun garanti daran? chand vaghte?` | `لوازم برقیتون گارانتی داران? چند وقت?` | `transliterate_latin` / `transliterated` (**changed**) |
| `n_6s1y4b` | `typo` | `q_hharcp` | `آیا لوازم برقی فروشگها ضمانت‌نامه دارند و مدت اعتبار آن چقدر است؟` | `آیا لوازم برقی فروشگها ضمانت‌نامه دارند و مدت اعتبار آن چقدر است؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |
| `n_6s1y4b` | `english_mix` | `q_znvuhg` | `آیا لوازم برقی فروشگاه warranty دارند و مدت اعتبار آن چقدر است؟` | `آیا لوازم برقی فروشگاه warranty دارند و مدت اعتبار آن چقدر است؟` | `passthrough_arabic_script` / `unchanged_arabic_script` (unchanged) |

## Rewrite diagnostics (test split, UNREVIEWED)

- **Overall (25 test queries):** normalization changed 0/25; rewriter changed 5/25; pipeline changed 5/25; failures 0/25; empty outputs 0/25.
- **Routes:** Arabic-script pass-through 20/25; Latin transliteration 5/25; unsupported 0/25.
- **Other variants (formal, colloquial, typo, english_mix):** 20/20 returned verbatim (original = normalized = rewritten).
- **Finglish:** 5/5 non-empty Persian-script outputs; residual Latin tokens: 0.

| Variant | Queries | Normalization changed | Rewriter changed | Verbatim pass-through | Failures | Empty outputs |
|---|---:|---:|---:|---:|---:|---:|
| `formal` | 5 | 0 | 0 | 5 | 0 | 0 |
| `colloquial` | 5 | 0 | 0 | 5 | 0 | 0 |
| `finglish` | 5 | 0 | 5 | 0 | 0 | 0 |
| `typo` | 5 | 0 | 0 | 5 | 0 | 0 |
| `english_mix` | 5 | 0 | 0 | 5 | 0 | 0 |

## Separate baseline table — Finglish (UNREVIEWED; contaminated test split)

**UNREVIEWED — separate `baseline_rewrite` baseline table; not the `primary_native` headline.** Test queries were seen before (earlier exploratory baseline); N = 5 needs (single gold per need), so one query moves Recall@1/Recall@5 by 0.20. Before = frozen exploratory `primary_native` (no rewrite); After = `baseline_rewrite` `test_v1` (frozen `dev_v1` rewrite, query-only). No confidence intervals or significance tests.

| Status | System | R@1 before | R@1 after | Δ R@1 | R@5 before | R@5 after | Δ R@5 | MRR before | MRR after | Δ MRR |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UNREVIEWED | BM25 (Lucene 9.12 PersianAnalyzer) | 0.0000 | 0.4000 | +0.4000 | 0.0000 | 0.4000 | +0.4000 | 0.0502 | 0.4396 | +0.3894 |
| UNREVIEWED | multilingual-e5-small | 0.0000 | 0.4000 | +0.4000 | 0.0000 | 0.4000 | +0.4000 | 0.0873 | 0.4419 | +0.3546 |
| UNREVIEWED | Yalda-Embedding | 0.4000 | 0.4000 | 0.0000 | 0.4000 | 0.8000 | +0.4000 | 0.4390 | 0.5889 | +0.1499 |
| UNREVIEWED | bge-m3 | 0.4000 | 0.6000 | +0.2000 | 0.6000 | 1.0000 | +0.4000 | 0.4722 | 0.7500 | +0.2778 |

## Per-query gold-rank changes — Finglish (UNREVIEWED)

Gold-document rank before → after rewrite (rank 1 = best; ↑ = moved up, ↓ = moved down, = unchanged). Per-query RR, Recall@1/5 and scores are in `finglish_rank_changes.csv`.

| Need (scenario) | Finglish query ID | Finglish input | Rewritten output | BM25 | e5-small | Yalda | bge-m3 |
|---|---|---|---|---|---|---|---|
| `n_7k2m9x` (order_tracking) | `q_02a0ge` | `sefaresh dadam, alan az koja bebinam be koja reside?` | `سفارش دادم, آلن از کجا ببینم به کجا رسید?` | 19 → 9 (↑10) | 23 → 13 (↑10) | 17 → 9 (↑8) | 18 → 4 (↑14) |
| `n_4p8q1v` (return_eligibility) | `q_qpc1rn` | `age bekham jensi ke kharidam ro pas bedam, che sharayeti dare?` | `اگه بخوام جنسی که خریدم رو پس بدم, چه شریعتی در?` | 22 → 22 (=) | 20 → 18 (↑2) | 12 → 2 (↑10) | 4 → 2 (↑2) |
| `n_9r3t6w` (refund_timing) | `q_nyi5ma` | `marjuim taid shode, pulam ki barmigarde be hesabam?` | `مرجویم تائید شد, پولم کی برمیگردع به هسبم?` | 24 → 24 (=) | 30 → 13 (↑17) | 19 → 3 (↑16) | 18 → 1 (↑17) |
| `n_2h5n8c` (shipping_fee) | `q_36d8x7` | `hazine ersal sefaresh ro chejuri hesab mikonin?` | `هزینه ارسال سفارش رو چجوری حساب میکنین?` | 13 → 1 (↑12) | 7 → 1 (↑6) | 1 → 1 (=) | 1 → 1 (=) |
| `n_6s1y4b` (warranty_coverage) | `q_wqs0bl` | `lavazem barghitun garanti daran? chand vaghte?` | `لوازم برقیتون گارانتی داران? چند وقت?` | 29 → 1 (↑28) | 6 → 1 (↑5) | 1 → 1 (=) | 1 → 1 (=) |

Per-query gold rank, gold score and top-1 document before → after (UNREVIEWED):

| Need | System | Gold rank before → after | Gold score before → after | Top-1 doc before → after |
|---|---|---|---|---|
| `n_7k2m9x` | BM25 | 19 → 9 | 0.000000 → 0.432310 | `d_a3f7j2` → `d_w9c6n2` |
| `n_7k2m9x` | e5-small | 23 → 13 | 0.743068 → 0.796458 | `d_b8m4z5` → `d_c2q9x6` |
| `n_7k2m9x` | Yalda | 17 → 9 | 0.102841 → 0.221346 | `d_v1r4x8` → `d_a6n3v9` |
| `n_7k2m9x` | bge-m3 | 18 → 4 | 0.174932 → 0.409735 | `d_h4q9s3` → `d_x2p5t7` |
| `n_4p8q1v` | BM25 | 22 → 22 | 0.000000 → 0.000000 | `d_a3f7j2` → `d_a3f7j2` |
| `n_4p8q1v` | e5-small | 20 → 18 | 0.762397 → 0.774507 | `d_y6b1q4` → `d_l2x7m4` |
| `n_4p8q1v` | Yalda | 12 → 2 | 0.048856 → 0.327483 | `d_t9c3v6` → `d_j7t1n5` |
| `n_4p8q1v` | bge-m3 | 4 → 2 | 0.246189 → 0.494352 | `d_m7k2p9` → `d_j1w6c9` |
| `n_9r3t6w` | BM25 | 24 → 24 | 0.000000 → 0.000000 | `d_a3f7j2` → `d_a3f7j2` |
| `n_9r3t6w` | e5-small | 30 → 13 | 0.731919 → 0.782469 | `d_b8m4z5` → `d_c2q9x6` |
| `n_9r3t6w` | Yalda | 19 → 3 | 0.091136 → 0.275143 | `d_j7t1n5` → `d_u5m7j3` |
| `n_9r3t6w` | bge-m3 | 18 → 1 | 0.277016 → 0.626922 | `d_b8m4z5` → `d_t9c3v6` |
| `n_2h5n8c` | BM25 | 13 → 1 | 0.000000 → 3.221272 | `d_a3f7j2` → `d_h2w5s8` |
| `n_2h5n8c` | e5-small | 7 → 1 | 0.782471 → 0.904301 | `d_p6v4h8` → `d_h2w5s8` |
| `n_2h5n8c` | Yalda | 1 → 1 | 0.235849 → 0.684301 | `d_h2w5s8` → `d_h2w5s8` |
| `n_2h5n8c` | bge-m3 | 1 → 1 | 0.272831 → 0.729979 | `d_h2w5s8` → `d_h2w5s8` |
| `n_6s1y4b` | BM25 | 29 → 1 | 0.000000 → 1.207392 | `d_a3f7j2` → `d_y6b1q4` |
| `n_6s1y4b` | e5-small | 6 → 1 | 0.806874 → 0.850384 | `d_a3f7j2` → `d_y6b1q4` |
| `n_6s1y4b` | Yalda | 1 → 1 | 0.254798 → 0.610233 | `d_y6b1q4` → `d_y6b1q4` |
| `n_6s1y4b` | bge-m3 | 1 → 1 | 0.352486 → 0.770788 | `d_y6b1q4` → `d_y6b1q4` |

## Other variants unaffected (formal, colloquial, typo, english_mix)

- **Text:** 20/20 non-Finglish queries are byte-identical before and after (original = normalized = rewritten). All 5/5 recorded English-mix Latin spans are preserved in place; the 5 English-mix rows are unchanged.
- **Retrieval:** across the 20 non-Finglish queries, 80/80 query-system rankings are identical to the frozen exploratory rankings; 2400/2400 score rows are bit-identical (max |Δ score| = 0.000000000000); non-Finglish variant metrics identical before vs after: yes.

| System | Non-Finglish queries | Text unchanged | Identical query rankings | Identical score rows | Max abs Δ score | Non-Finglish metrics identical |
|---|---:|---:|---:|---:|---:|---|
| BM25 (Lucene 9.12 PersianAnalyzer) | 20 | 20/20 | 20/20 | 600/600 | 0.000000000000 | yes |
| multilingual-e5-small | 20 | 20/20 | 20/20 | 600/600 | 0.000000000000 | yes |
| Yalda-Embedding | 20 | 20/20 | 20/20 | 600/600 | 0.000000000000 | yes |
| bge-m3 | 20 | 20/20 | 20/20 | 600/600 | 0.000000000000 | yes |

BM25 analyzed query tokens for the 20 non-Finglish queries also match the frozen exploratory `tokens.tsv` in 20/20 rows.

## Appendix — all-variant metrics before → after (UNREVIEWED; diagnostic only)

This table is part of the separate baseline diagnostic and is **not** a `primary_native` headline. It is included to document that non-Finglish variants are unchanged.

| System | Variant | R@1 before → after | R@5 before → after | MRR before → after |
|---|---|---|---|---|
| BM25 (Lucene 9.12 PersianAnalyzer) | `formal` | 0.6000 → 0.6000 | 1.0000 → 1.0000 | 0.7333 → 0.7333 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `colloquial` | 0.6000 → 0.6000 | 0.6000 → 0.6000 | 0.6341 → 0.6341 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | 0.0000 → 0.4000 | 0.0000 → 0.4000 | 0.0502 → 0.4396 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `typo` | 0.4000 → 0.4000 | 0.8000 → 0.8000 | 0.6083 → 0.6083 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `english_mix` | 0.6000 → 0.6000 | 0.8000 → 0.8000 | 0.7083 → 0.7083 |
| multilingual-e5-small | `formal` | 1.0000 → 1.0000 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |
| multilingual-e5-small | `colloquial` | 0.4000 → 0.4000 | 0.8000 → 0.8000 | 0.5317 → 0.5317 |
| multilingual-e5-small | `finglish` | 0.0000 → 0.4000 | 0.0000 → 0.4000 | 0.0873 → 0.4419 |
| multilingual-e5-small | `typo` | 0.6000 → 0.6000 | 1.0000 → 1.0000 | 0.8000 → 0.8000 |
| multilingual-e5-small | `english_mix` | 0.6000 → 0.6000 | 1.0000 → 1.0000 | 0.8000 → 0.8000 |
| Yalda-Embedding | `formal` | 1.0000 → 1.0000 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |
| Yalda-Embedding | `colloquial` | 0.4000 → 0.4000 | 1.0000 → 1.0000 | 0.6667 → 0.6667 |
| Yalda-Embedding | `finglish` | 0.4000 → 0.4000 | 0.4000 → 0.8000 | 0.4390 → 0.5889 |
| Yalda-Embedding | `typo` | 1.0000 → 1.0000 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |
| Yalda-Embedding | `english_mix` | 1.0000 → 1.0000 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |
| bge-m3 | `formal` | 1.0000 → 1.0000 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |
| bge-m3 | `colloquial` | 1.0000 → 1.0000 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |
| bge-m3 | `finglish` | 0.4000 → 0.6000 | 0.6000 → 1.0000 | 0.4722 → 0.7500 |
| bge-m3 | `typo` | 1.0000 → 1.0000 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |
| bge-m3 | `english_mix` | 1.0000 → 1.0000 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |

## Notes and limits

- **UNREVIEWED / contaminated / non-confirmatory.** The Stage 1 test queries were seen earlier during the exploratory baseline (including rankings and rank-1 misses). R1 query ratings are pending, A1 passage verdicts are partial, and the Stage 1 validator still has expected pending-review/schema errors. This run is a process test only: no benchmark result, go/no-go signal, or scaling decision.
- **Tiny sample.** 5 Finglish queries (one per need), single gold per need; one query changes R@1/R@5 by 0.20. No confidence intervals, significance tests, or gap metrics are reported.
- **Frozen defaults, no tuning.** Library-default transliterations (including errors) are retained as-is; no hand fixes. The rewrite configuration was not changed after seeing test results.
- **Before/after scope.** Before is the frozen exploratory `primary_native` ranking (no rewrite, raw corpus). After applies the query-only rewrite to the same frozen corpus and retrieval configurations. Documents are not normalized in this `baseline_rewrite` run; a document-normalizing run would be a separate `baseline_norm` variant.
- **Stage 1 limitation carried forward.** Rater R1 and adjudicator A1 are the same person; author A1 and adjudicator A1 are also the same person. All rows remain `split: "test"`; no dev rows are included.

## Files

- `rewritten_text_log.jsonl` — complete 25-query log (original, normalized, rewritten, route/status, word records).
- `rewrite_manifest.json` — frozen rewriter/recipe configuration and rewrite-step hashes.
- `rankings/*.jsonl` — after-rewrite rankings for the four systems (25 queries × 30 docs each).
- `manifests/*.json` — per-system manifests (status UNREVIEWED, track `baseline_rewrite`, frozen exploratory config, after/before hashes).
- `bm25_lucene/tokens.tsv`, `bm25_lucene/stats.json` — BM25 analyzed tokens and per-query stats for the after run.
- `finglish_metrics_before_after.csv` — separate baseline table (Finglish R@1, R@5, MRR before vs after).
- `finglish_rank_changes.csv` — per-query Finglish rank/RR/metric changes for all four systems.
- `variant_metrics_before_after.csv` — all-variant before/after metrics (unaffected check + Finglish).
- `unaffected_check.csv` — text/ranking/score identity counts for non-Finglish variants.
- `rewritten_queries.csv` — all 25 test queries with original, normalized and rewritten text.
- `test_audit.json` — machine-readable audit and per-query data.
- `run_manifest.json` — combined run manifest with hashes, configuration and status.

