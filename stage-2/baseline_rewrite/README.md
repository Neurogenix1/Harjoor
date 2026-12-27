# Stage 2 `baseline_rewrite` — dev-only first run (`dev_v1`)

**Status:** `dev_v1` (first dev-only rewrite diagnostic) complete and approved; test-only run `test_v1` complete and stopped for review. **`test_v1` is UNREVIEWED — process test only, a separate baseline table (not the `primary_native` headline), and the test queries were already seen earlier (contaminated/non-confirmatory).** No LLM row, no tuning, no dev corpus. Both runs are `off_the_shelf` (`baseline_rewrite` track) diagnostics, not benchmark results.

See [`runs/test_v1/test_report.md`](runs/test_v1/test_report.md) for the UNREVIEWED test-split report (Finglish R@1/R@5/MRR before vs after rewrite for BM25, e5-small, Yalda and bge-m3; per-query rank changes; all 25 rewritten test queries; non-Finglish unaffected check). Runners: `run_test.py`, `run_test_retrieval.py`, `evaluate_test.py`.

Approved choices implemented here: pinned `elektito/finglish` at commit `b71250293c26ba5401cc156a88b6da340a52ed6b` with default data/default parameters and no tuning, plus the punctuation-preserving wrapper; `baseline_norm` recipe `baseline-norm-v1`; no LLM row.

## Frozen configuration

- **`baseline_norm` (`baseline-norm-v1`)** — deterministic character/digit/ZWNJ/letter-form cleanup: Unicode NFKC; Arabic `ي`/`ك`/`ى` → Persian `ی`/`ک`/`ی`; remove tatweel; Arabic-Indic and Extended Arabic-Indic digits → ASCII digits; collapse ZWNJ runs and remove boundary/whitespace-adjacent ZWNJ; collapse Unicode whitespace to one ASCII space and strip ends. No spell correction, transliteration, expansion, translation, or LLM. Declared `applies_to: query+document`; in this run it normalized the 20 dev queries only (no dev corpus exists).
- **Single blind rewriter (`elektito-finglish-b7125029-punct-wrapper-v1`)** — vendored `elektito/finglish` v1.5.1 (MIT, commit `b71250293c26ba5401cc156a88b6da340a52ed6b`) with default `max_word_size=15`, `cutoff=3`, default data, and the library's candidate order for ties. Arabic-script queries pass through verbatim; ASCII-Latin-only queries are transliterated word-by-word; every non-letter character (spaces, `,`, `?`, digits, etc.) is preserved in place. Empty/unsupported/failed cases are logged and fall back to the normalized original; none occurred on dev.
- **Order and blindness:** `baseline_norm(query)` → rewriter → native retriever wrapper (not run here). The runner read only `stage-2/dev/queries.jsonl` (`query_id`, `text`); metadata was joined only by the evaluator after outputs were fixed. A reverse-order pass produced identical outputs.
- **Pinning:** vendor files verified against the GitHub tree API at the pinned commit; hashes are in `vendor/elektito-finglish/vendor_manifest.json` and `runs/dev_v1/run_manifest.json`. For release, only `vendor_manifest.json` is tracked; `setup_rewriter.py` fetches and verifies the other 12 pinned files. `NOTICE` records the package MIT attribution and the frequency list's CC BY-SA 3.0 terms; the frequency-list share-alike/provenance question remains open.

## Results (dev only; 20 synthetic queries)

- **Finglish (5/5):** all transliterated to non-empty Persian-script output; 0 failures, 0 empty outputs, 0 residual Latin tokens; change rate 5/20 (25%).
- **Word-level accuracy vs matching dev colloquial query (evaluator-side):** **24/35 = 68.57%** micro-average (macro-average 66.45%); per-row 5/7, 5/7, 2/4, 4/6, 8/11. Full-string exact matches: 0/5. Accuracy ignores edge punctuation; ZWNJ and spelling differences count as errors. The rewriter never saw the colloquial sibling.
- **English words/spans:** all 5 `english_mix` rows unchanged; **5/5 Latin spans preserved verbatim** (`cancel`, `address`, `order` ×2, `item`); `cancel` and `order` rows intact.
- **Pass-through:** all 15 Persian-script dev queries (colloquial, typo, english_mix) returned verbatim; `baseline_norm` changed 0/20 dev queries; failures 0/20; empty outputs 0/20.

The full per-query table (Finglish input, rewritten output, matching colloquial, word-level accuracy), mismatch list, and English-span table are in [`runs/dev_v1/dev_report.md`](runs/dev_v1/dev_report.md).

## Files

| Path | Purpose |
|---|---|
| `baseline_norm.py` | B1 recipe `baseline-norm-v1` and `RECIPE_SPEC`. |
| `rewriter.py` | Single rewriter wrapper and script routing; loads only the vendored pinned library. |
| `run_dev.py` | Blind dev runner: reads only `stage-2/dev/queries.jsonl`; writes log + manifest. |
| `evaluate_dev.py` | Evaluator-side dev audit: pairs Finglish with colloquial, computes word accuracy, checks English spans. Reads only `stage-2/dev/` and the dev log. |
| `setup_rewriter.py` | Fetches/verifies the pinned upstream files from `vendor_manifest.json`; never modifies the manifest or valid existing files. |
| `vendor/elektito-finglish/` | Only `vendor_manifest.json` is tracked; other pinned package/data files (including `LICENSE.txt` and `persian-word-freq.txt`) are fetched locally by `setup_rewriter.py` and gitignored. |
| `runs/dev_v1/rewritten_text_log.jsonl` | Complete 20-query evaluation-only log (original, normalized, rewritten, route/status, word records). |
| `runs/dev_v1/run_manifest.json` | Run manifest: pinned commit, data/code hashes, recipe, wrapper parameters, blindness checks. |
| `runs/dev_v1/dev_report.md` | Human-readable report for review. |
| `runs/dev_v1/dev_audit.json` | Machine-readable audit metrics and comparisons. |
| `runs/dev_v1/word_accuracy.csv` | Finglish/colloquial pairs and word-level accuracy. |
| `runs/dev_v1/english_preservation.csv` | English-span audit. |

## Reproduction (dev only)

From the repository root:

```
python -X utf8 stage-2/baseline_rewrite/setup_rewriter.py
python -X utf8 stage-2/baseline_rewrite/run_dev.py
python -X utf8 stage-2/baseline_rewrite/evaluate_dev.py
```

Both scripts are restricted to `stage-2/dev/` inputs and `stage-2/baseline_rewrite/runs/dev_v1/` outputs. No test query, test qrel, Stage 1 ranking, or exploratory output was accessed for this run.

## Limits

- No dev corpus, gold documents, qrels, formal anchors, or human validation exist; no retrieval metrics (Recall/MRR/gaps) can be computed and none are claimed.
- N = 5 finglish dev rows: descriptive only. The library-default errors (for example `سفرشم` for `سفارشم`, `آواز` for `عوض`, `میرس` for `می‌رسه`) are retained unchanged because no tuning/hand-correction was approved.
- Output punctuation follows the Finglish input (ASCII `?`/`,` preserved by the wrapper), not the Persian `؟`/`،` in the colloquial reference.
- Test contamination limitation remains: the test queries were already seen earlier (rankings/rank-1 misses during the exploratory baseline), so any future test evaluation by this agent is non-confirmatory without an independent blind operator or a fresh hidden test set.
