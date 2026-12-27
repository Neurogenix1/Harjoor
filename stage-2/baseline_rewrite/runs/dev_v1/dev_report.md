# Stage 2 `baseline_rewrite` — first dev-only run (`dev_v1`)

**Status:** Dev-only diagnostic run for review; **not a test run and not a benchmark result**. 20 synthetic dev queries, `off_the_shelf`, no tuning, no LLM row, no dev corpus, no retrievers run. No test query, test qrel, or test score was accessed.

## Configuration

- **Pipeline:** `baseline_norm` (`baseline-norm-v1`) → single blind rewriter (`elektito/finglish` 1.5.1 @ `b71250293c26ba5401cc156a88b6da340a52ed6b` + punctuation-preserving wrapper) → (native retriever wrapper not run here).
- **Rewriter defaults:** `max_word_size=15`, `cutoff=3`, library candidate order for equal-confidence ties, default dictionary/frequency data; no tuning, no per-query edits.
- **Routing:** Arabic-script queries pass through verbatim; ASCII-Latin-only queries are transliterated word-by-word; every non-letter character (spaces, comma, `?`, digits, etc.) is preserved verbatim in place.
- **Blindness:** the runner read only `stage-2/dev/queries.jsonl` (`query_id`, `text`). Metadata was joined only here, evaluator-side, after outputs were fixed. Reverse-order processing produced identical outputs.

## Finglish input → rewritten output vs matching colloquial query

Word-level accuracy compares the rewritten output with the matching dev `colloquial` query on whitespace-separated word tokens after stripping edge punctuation; ZWNJ is kept as part of a word; no stemming/fuzzy matching. The rewriter never saw the colloquial query.

| Need | Finglish input | Rewritten output | Matching colloquial query | Word-level accuracy |
|---|---|---|---|---:|
| `n_6b7bf7aa` — cancellation (`لغو`) | `ta ki mitunam sefaresham ro konsel konam?` | `تا کی میتونم سفرشم رو کنسل کنم?` | `تا کی می‌تونم سفارشم رو کنسل کنم؟` | 5/7 = 71.43% |
| `n_65553a64` — address (`نشانی`) | `chejuri adres tahvile sefaresham ro avaz konam?` | `چجوری آدرس تحویل سفرشم رو آواز کنم?` | `چجوری آدرس تحویل سفارشم رو عوض کنم؟` | 5/7 = 71.43% |
| `n_d20c946e` — delivery time (`زمان تحویل`) | `sefaresham ki mirese dastam?` | `سفرشم کی میرس دستم?` | `سفارشم کی می‌رسه دستم؟` | 2/4 = 50.00% |
| `n_52791a31` — wrong item (`کالای اشتباه`) | `jense eshtebahi baram ferestadin, chikar konam?` | `جنس اشتباهی برم فرستدین, چیکار کنم?` | `جنس اشتباهی برام فرستادین، چیکار کنم؟` | 4/6 = 66.67% |
| `n_4025773b` — deduction (`کسر وجه`) | `pul az kartam kam shode vali sefaresham sabt nashode, chikar konam?` | `پول از کرتم کم شد ولی سفرشم ثبت نشده, چیکار کنم?` | `پول از کارتم کم شده ولی سفارشم ثبت نشده، چیکار کنم؟` | 8/11 = 72.73% |

**Overall word-level accuracy:** 24/35 = **68.57%** (micro-average across the 5 Finglish rows; macro-average of the 5 row accuracies = 66.45%). Full-string exact matches: 0/5. Exact whitespace-token matches with punctuation kept: 18/35.

### Word mismatches (rewritten output ≠ matching colloquial)

| Need | Matched | Mismatched word positions (rewritten ≠ colloquial) |
|---|---:|---|
| `n_6b7bf7aa` — cancellation (`لغو`) | 5/7 | 3: `میتونم` ≠ `می‌تونم`; 4: `سفرشم` ≠ `سفارشم` |
| `n_65553a64` — address (`نشانی`) | 5/7 | 4: `سفرشم` ≠ `سفارشم`; 6: `آواز` ≠ `عوض` |
| `n_d20c946e` — delivery time (`زمان تحویل`) | 2/4 | 1: `سفرشم` ≠ `سفارشم`; 3: `میرس` ≠ `می‌رسه` |
| `n_52791a31` — wrong item (`کالای اشتباه`) | 4/6 | 3: `برم` ≠ `برام`; 4: `فرستدین` ≠ `فرستادین` |
| `n_4025773b` — deduction (`کسر وجه`) | 8/11 | 3: `کرتم` ≠ `کارتم`; 5: `شد` ≠ `شده`; 7: `سفرشم` ≠ `سفارشم` |

## English words / spans check

All 5 `english_mix` rows passed through unchanged after `baseline_norm`; **5/5 rows unchanged**, **5/5 rows with all Latin spans preserved verbatim** (`cancel`, `address`, `order`, `item`, `order`). `cancel` and `order` rows: intact.

| Need | Recorded English span(s) | Original text | Rewritten text | Preserved? |
|---|---|---|---|---|
| `n_6b7bf7aa` — cancellation (`لغو`) | `cancel` | `تا چه زمانی می‌توانم سفارشم را cancel کنم؟` | `تا چه زمانی می‌توانم سفارشم را cancel کنم؟` | yes |
| `n_65553a64` — address (`نشانی`) | `address` | `چگونه می‌توانم address تحویل سفارشم را تغییر دهم؟` | `چگونه می‌توانم address تحویل سفارشم را تغییر دهم؟` | yes |
| `n_d20c946e` — delivery time (`زمان تحویل`) | `order` | `order من چه زمانی به دستم می‌رسد؟` | `order من چه زمانی به دستم می‌رسد؟` | yes |
| `n_52791a31` — wrong item (`کالای اشتباه`) | `item` | `item اشتباهی دریافت کرده‌ام، چه کاری باید انجام دهم؟` | `item اشتباهی دریافت کرده‌ام، چه کاری باید انجام دهم؟` | yes |
| `n_4025773b` — deduction (`کسر وجه`) | `order` | `مبلغ از حسابم کسر شده ولی order ثبت نشده است، چه کاری باید انجام دهم؟` | `مبلغ از حسابم کسر شده ولی order ثبت نشده است، چه کاری باید انجام دهم؟` | yes |

## Pass-through and rewrite diagnostics

- **Overall (20 dev queries):** normalization changed 0/20; rewriter changed 5/20 (25.00%); pipeline changed 5/20; failures 0/20 (0.00%); empty outputs 0/20 (0.00%).
- **Routes:** pass-through Arabic-script 15/20; transliterate Latin 5/20; unsupported 0/20.
- **Persian-script rows:** 15/15 returned verbatim (original = normalized = rewritten).
- **Finglish rows:** 5/5 non-empty Persian-script outputs; residual Latin tokens: 0.

| Variant | Queries | Normalization changed | Rewriter changed | Verbatim pass-through | Failures | Empty outputs |
|---|---:|---:|---:|---:|---:|---:|
| `colloquial` | 5 | 0 | 0 | 5 | 0 | 0 |
| `finglish` | 5 | 0 | 5 | 0 | 0 | 0 |
| `typo` | 5 | 0 | 0 | 5 | 0 | 0 |
| `english_mix` | 5 | 0 | 0 | 5 | 0 | 0 |

## Notes and limits

- These are rewrite diagnostics on 5 synthetic dev needs; no retrieval metrics, corpus, qrels, formal anchors, or human validation exist for dev. No retrieval or benchmark-quality claim is made.
- The rewriter was not tuned: its library-default transliterations (including errors such as `سفرشم` for `سفارشم` and `آواز` for `عوض`) are retained as-is and not hand-corrected.
- Output punctuation follows the Finglish input (ASCII `?`/`,` preserved by the wrapper), so it is not identical to the Persian `؟`/`،` in the colloquial reference; edge punctuation is ignored in the word-level accuracy metric but shown in the texts.
- Test split was not run or inspected for this step. The test queries had already been seen earlier (contamination limitation recorded in `stage-2/dev/`); future confirmatory test evaluation needs an independent blind operator or a fresh hidden test set.

## Files

- `rewritten_text_log.jsonl` — complete 20-query log (original, normalized, rewritten, route/status, word records).
- `run_manifest.json` — pinned commit, data/code hashes, recipe, wrapper parameters, blindness/order check.
- `dev_audit.json` — machine-readable audit metrics and per-row comparisons.
- `word_accuracy.csv` — Finglish/colloquial pairs and word-level accuracy.
- `english_preservation.csv` — English-span audit.
