# Persian online-store retrieval robustness — Stage 1 mini-set and Stage 2 diagnostics

**Author:** Alireza Rezaei Aref ([@Neurogenix1](https://github.com/Neurogenix1))

## خلاصهٔ فارسی

این مخزن یک مجموعهٔ کوچک آزمایشی برای بازیابی پاسخ‌های پشتیبانی یک فروشگاه اینترنتی فارسی (۵ نیاز، ۲۵ پرسش آزمون و ۳۰ قطعهٔ متنی ساختگی برای یک فروشگاه خیالی) و آزمایش‌های تشخیصی مرحلهٔ دوم، از جمله بازنویسی پرسش‌های فینگلیش، را نگه می‌دارد. همهٔ نتایج «بررسی‌نشده» و مقدماتی‌اند: پرسش‌های آزمون قبلاً دیده شده‌اند، قطعه‌ها ساختگی‌اند و اعتبارسنجی انسانی کامل نشده است؛ بنابراین هیچ‌کدام ادعای نتیجهٔ معیار نیستند. کد ما تحت مجوز MIT و پرسش‌ها، قطعه‌ها و فراداده‌های خودمان (از جمله `stage-2/dev`) تحت CC0-1.0 ارائه می‌شوند. فایل بسامد واژگان فارسی و وزن‌های مدل در مخزن نگه داشته نمی‌شوند و هنگام راه‌اندازی جداگانه دریافت می‌شوند؛ جزئیات مجوزها در `NOTICE` آمده است.

**Status: v0.1.0 (PRELIMINARY) — UNREVIEWED process test only. Nothing here is a benchmark result; test-split results are contaminated/non-confirmatory. Repository published for review; the demo is not deployed.**

This workspace contains a small Persian online-store support-retrieval mini-set and two Stage 2 diagnostics (an exploratory baseline and a query-rewrite baseline). All numbers below are descriptive and non-confirmatory; see [What this does and does not show](#what-this-does-and-does-not-show).

## The question

How much do common Persian surface variations — especially **Finglish** (Persian written in Latin script) — hurt retrieval of online-store support answers, and how much does an off-the-shelf, untuned Finglish-to-Persian **query rewrite** recover for lexical and dense retrievers?

## Method

- **Mini-set (Stage 1):** 5 needs × 5 variants (`formal`, `colloquial`, `finglish`, `typo`, `english_mix`) = 25 test queries; 30 **synthetic** passages (5 gold, one per need, plus 25 near-miss distractors) built from five fictional store rules. All 25 test query rows are `split: "test"` and `validation_status: "pending"`.
- **Retrievers:** BM25 (Apache Lucene 9.12.0 `PersianAnalyzer`), `intfloat/multilingual-e5-small`, `Yaldat/Yalda-Embedding`, and `BAAI/bge-m3` (dense), frozen local snapshots, CPU float32, 512-token cap (no query/passage truncated), tie-break `score desc, doc_id asc`.
- **Before:** frozen exploratory `primary_native` rankings — raw queries, raw corpus (`stage-2/exploratory/`).
- **After (`baseline_rewrite`):** query-only pipeline `baseline_norm` (`baseline-norm-v1`) → one blind rewriter (`elektito/finglish` 1.5.1 @ `b71250293c26ba5401cc156a88b6da340a52ed6b`, MIT, defaults `max_word_size=15`, `cutoff=3`, plus a punctuation-preserving wrapper) → the same frozen retriever. Corpus documents are raw and unchanged, so before/after isolates the query rewrite. Arabic-script queries pass through verbatim; Latin-only queries are transliterated word-by-word. No tuning, no hand fixes, no LLM row.
- **Dev diagnostic (separate):** 20 synthetic, AI-written, not-human-validated dev queries (5 needs × 4 variants; **never test data**); word-level rewrite accuracy against the matching dev colloquial query was 24/35 = 68.57%. No dev corpus/qrels exist, so no dev retrieval metric was computed.

## Before/after Finglish table (UNREVIEWED; contaminated test split)

**UNREVIEWED — separate `baseline_rewrite` baseline table, not the `primary_native` headline.** N = 5 Finglish test queries (one per need, single gold per need); one query moves Recall@1/Recall@5 by 0.20. No confidence intervals or significance tests. Before = frozen exploratory `primary_native`; After = `baseline_rewrite` `test_v1` (frozen `dev_v1` config, query-only).

| Status | System | R@1 before | R@1 after | Δ R@1 | R@5 before | R@5 after | Δ R@5 | MRR before | MRR after | Δ MRR |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UNREVIEWED | BM25 (Lucene 9.12 PersianAnalyzer) | 0.0000 | 0.4000 | +0.4000 | 0.0000 | 0.4000 | +0.4000 | 0.0502 | 0.4396 | +0.3894 |
| UNREVIEWED | multilingual-e5-small | 0.0000 | 0.4000 | +0.4000 | 0.0000 | 0.4000 | +0.4000 | 0.0873 | 0.4419 | +0.3546 |
| UNREVIEWED | Yalda-Embedding | 0.4000 | 0.4000 | 0.0000 | 0.4000 | 0.8000 | +0.4000 | 0.4390 | 0.5889 | +0.1499 |
| UNREVIEWED | bge-m3 | 0.4000 | 0.6000 | +0.2000 | 0.6000 | 1.0000 | +0.4000 | 0.4722 | 0.7500 | +0.2778 |

Rewrite diagnostics: `baseline_norm` changed 0/25 queries; the rewriter changed only the 5 Finglish queries (all 5 non-empty Persian-script, 0 failures, 0 empty outputs, 0 residual Latin tokens). All 20 non-Finglish queries are byte-identical before/after; their 80/80 query-system rankings and 2400/2400 score rows are identical, and their metrics are unchanged. Library-default mistransliterations were kept as-is (for example `شریعتی` for `شرایطی`, `آلن` for `الان`, `داران` for `دارن`).

Full detail: `stage-2/baseline_rewrite/runs/test_v1/test_report.md` (all 25 rewritten test queries, per-query rank changes, unaffected checks); dev: `stage-2/baseline_rewrite/runs/dev_v1/dev_report.md`.

## What this does and does not show

**Descriptively, on this mini-set:** under the frozen, untuned, query-only rewrite, Finglish Recall@1, Recall@5 and MRR are higher after rewriting than before for all four systems, while non-Finglish variants are untouched.

**Limits — it does not show a benchmark result or a general claim:**

- **Tiny sample:** only 5 needs / 5 Finglish queries, one gold passage per need; coarse 0.20 steps. No CIs, significance tests, or gap metrics are reported.
- **UNREVIEWED:** all 25 Stage 1 query rows still have `validation_status: "pending"` and `evaluation/validation.jsonl` is empty; A1's passage verdicts are partial and corpus review is not validator-complete; the validator has expected pending-review errors. No go/no-go or scaling decision follows from this.
- **Synthetic passages:** all 30 passages are synthetic (drafted from five fictional store rules; all `is_synthetic: true`, `license: CC0-1.0`), not real store policies or customer text.
- **Test queries were already seen:** the Stage 1 test queries, rankings and rank-1 misses were inspected earlier during the exploratory baseline. The test split is therefore **contaminated / non-confirmatory**; a confirmatory claim needs an independent blind operator or a fresh hidden test set.
- **No independent rater:** rater R1 and adjudicator A1 are the same person, and passage author A1 and adjudicator A1 are also the same person; adjudication is not independent.
- **Single Finglish convention:** the Finglish queries use one canonical romanization; real spelling variation and noise are not covered.
- **Query-only scope:** documents are raw; no document-normalisation comparison, no formal-side rewrite cost/other baselines, no LLM rewriter. Dev results are synthetic, AI-written, not human-validated, and have no retrieval metrics.

## How to reproduce

Layout: `docs/` (frozen spec, stage plans and `docs/demo-plan.md`), `stage-1/` (mini-set templates, review files, offline validator), `stage-2/dev/` (synthetic dev queries), `stage-2/exploratory/` (frozen before baseline), `stage-2/baseline_rewrite/` (rewriter, vendor manifest, setup script, runs). Historical manifests were recorded before git initialisation and record file SHA-256 hashes (`code_commit: null`). Release files added for v0.1.0 (preliminary): `LICENSE`, `LICENSE-CC0-1.0.txt`, `NOTICE`, `.gitignore`, `stage-2/baseline_rewrite/setup_rewriter.py` and `docs/demo-plan.md`. The demo has not been deployed.

Environment: Windows, Python 3.12.0, CPU-only; pinned packages in `stage-2/exploratory/environment.json` (numpy 2.5.5, scipy 1.18.1, scikit-learn 1.10.0, torch 2.13.0+cpu, transformers 5.27.1, sentence-transformers 6.3.0, huggingface_hub 2.8.0, safetensors 0.8.0, tokenizers 0.23.3). Rewrite and evaluation scripts are standard-library only. BM25 needs an externally supplied JDK 21 and Lucene 9.12.0 `lucene-core` + `lucene-analysis-common` jars (SHA-256 pinned in `stage-2/baseline_rewrite/run_test_retrieval.py`); both BM25 runners accept `--java` (or use `JAVA_HOME`/`PATH`) and require `--lucene-dir` or `LUCENE_DIR`. Compiled classes are gitignored: after cloning, compile `stage-2/exploratory/bm25_lucene/Bm25Lucene.java` into `stage-2/exploratory/bm25_lucene/classes/` with `javac` and the two Lucene jars on the classpath. Model snapshots are fetched into the gitignored `stage-2/exploratory/models/` with `fetch_models.py`. Upstream rewriter files other than `vendor_manifest.json` are gitignored; `setup_rewriter.py` fetches missing files from the pinned commit and verifies bytes, SHA-256 and git blob SHA-1 without rewriting existing valid files or the manifest.

From the repository root:

```text
# 0. After cloning: fetch/verify pinned rewriter source and data (not committed)
python -X utf8 stage-2/baseline_rewrite/setup_rewriter.py

# 1. Test-split run already performed (frozen dev_v1 config; overwrites runs/test_v1 outputs)
python -X utf8 stage-2/baseline_rewrite/run_test.py
python -X utf8 stage-2/baseline_rewrite/run_test_retrieval.py --java <java.exe> --lucene-dir <dir-with-lucene-jars>
python -X utf8 stage-2/baseline_rewrite/evaluate_test.py

# 2. Dev-only rewrite diagnostic
python -X utf8 stage-2/baseline_rewrite/run_dev.py
python -X utf8 stage-2/baseline_rewrite/evaluate_dev.py

# 3. Frozen exploratory before baseline (only on a clean copy; do not overwrite frozen outputs)
python -X utf8 stage-2/exploratory/fetch_models.py --models e5_small
python -X utf8 stage-2/exploratory/fetch_models.py --models yalda
python -X utf8 stage-2/exploratory/fetch_models.py --models bge_m3
# compile BM25 helper once; use ';' between jars on Windows and ':' on Linux/macOS
javac -encoding UTF-8 -cp "<lucene-core.jar>;<lucene-analysis-common.jar>" -d stage-2/exploratory/bm25_lucene/classes stage-2/exploratory/bm25_lucene/Bm25Lucene.java
python -X utf8 stage-2/exploratory/run_bm25.py --java <java.exe> --lucene-dir <dir-with-lucene-jars>
python -X utf8 stage-2/exploratory/run_dense.py --models e5_small yalda bge_m3
python -X utf8 stage-2/exploratory/evaluate.py

# 4. Offline Stage 1 checks (validator exits non-zero while review items are pending, as expected)
python -X utf8 stage-1/validator/validate.py stage-1/templates
python -m unittest discover -s stage-1/validator -p "test_*.py" -v
```

Verify regenerated outputs against the hashes in `stage-2/baseline_rewrite/runs/test_v1/run_manifest.json` (19 artifacts) and `test_audit.json`. **Execution note:** the first retrieval invocation finished BM25 scoring but failed while serialising the BM25 manifest (a path-key bug, before any evaluation or score inspection). The manifest code was fixed and the runner invoked again before evaluation; no retrieval config/input changed, BM25 is deterministic, and the dense systems ran once. No result-driven rerun occurred.

**Release edit note:** hard-coded local JDK/Lucene defaults were removed from `stage-2/baseline_rewrite/run_test_retrieval.py` and `stage-2/exploratory/run_bm25.py` for release, and a clear missing-class check was added. Historical manifests were not rewritten and still record the as-run code SHA-256 hashes, so rerunning those two scripts will yield different `code_sha256` values for them; retrieval configuration, inputs and frozen results are unchanged.

## Licences and release files

| Scope | Licence | Notes |
|---|---|---|
| Our code, scripts, tests and documentation | MIT (`LICENSE`) | Copyright (c) 2026 Alireza Rezaei Aref and The Persian online-store retrieval robustness contributors. |
| Our own queries, passages, annotations and metadata, including `stage-2/dev/` | CC0-1.0 (`LICENSE-CC0-1.0.txt`; scope in `NOTICE`) | Covers Stage 1 templates/review data, Stage 2 dev data and the synthetic corpus; corpus rows also carry per-row `license: CC0-1.0`. |
| `elektito/finglish` v1.5.1 @ `b7125029…` | MIT | 12 pinned upstream files; only `vendor_manifest.json` is tracked. `setup_rewriter.py` fetches/verifies the rest from the pinned commit. Upstream `LICENSE.txt` (Copyright 2017 Mostafa Razavi) is fetched with the package; MIT text is reproduced in `NOTICE`. |
| `intfloat/multilingual-e5-small` @ `614241f6…` | MIT | Hub metadata verified 2026-12-27; local snapshot is gitignored and not redistributed. |
| `Yaldat/Yalda-Embedding` @ `998d1710…` | Apache-2.0 | Hub metadata verified 2026-12-27; local snapshot is gitignored and not redistributed. |
| `BAAI/bge-m3` @ `5617a9f6…` | MIT | Hub metadata verified 2026-12-27; local snapshot is gitignored and not redistributed. |
| `finglish/persian-word-freq.txt` (inside the upstream rewriter snapshot) | CC BY-SA 3.0 | Copyright 2012 Behnam Esfahbod, data version 2012.02.02; attribution in `NOTICE`. Gitignored, not redistributed; fetched by setup with the pinned rewriter. Its stated project URL returns HTTP 404 (checked 2026-12-27). |
| Apache Lucene 9.12.0; OpenJDK 21; Python packages | Apache-2.0; GPLv2 with Classpath Exception; permissive (BSD/Apache-2.0/MIT-family) | Supplied/installed locally, not vendored; full third-party notes in `NOTICE`. |

**Release exclusions (`.gitignore`):** upstream rewriter files other than `vendor_manifest.json`, model weights/snapshots, logs, caches, compiled classes/JARs, portable JDK paths, secrets/env files and raw chat exports are not committed. `NOTICE` records third-party attribution. `docs/demo-plan.md` is the no-code public-demo plan.

**Open licence/provenance items**

1. **Frequency list vs package MIT.** `persian-word-freq.txt` is CC BY-SA 3.0 while the upstream package is MIT; its stated project page returns HTTP 404, and the share-alike scope (including whether rewrite outputs are adaptations) is unresolved. Release preparation mitigates this by not committing/redistributing the file and by attributing it in `NOTICE`; legal review remains.
2. **Other upstream rewriter data.** `f2p-beginning.txt`, `f2p-middle.txt`, `f2p-ending.txt` and `f2p-dict.txt` carry no per-file licence header. They are not committed; confirm provenance before redistributing them.
3. **Model snapshots / weights.** Local snapshots lack bundled upstream licence/README files and are multi-GB, so they are ignored and not redistributed. If weights are ever redistributed, include upstream notices and the Apache License 2.0 text where required (Yalda-Embedding).
4. **Release paperwork.** Benchmark card, complete provenance/checksum manifest and licence sign-off required by the frozen spec are still incomplete.

## Next steps

1. **Review this release preparation:** check `LICENSE`, `LICENSE-CC0-1.0.txt`, `NOTICE`, `.gitignore`, `setup_rewriter.py`, the sanitized runner paths, the commit-candidate list and `docs/demo-plan.md`; accept `test_v1` only as an UNREVIEWED process diagnostic.
2. **Independent human review:** complete R1 query validation and the remaining A1/corpus-review fields with an independent rater/adjudicator; resolve the Stage 1 validator's pending errors.
3. **Decontaminate before any confirmatory test claim:** use a fresh hidden test set or an independent blind operator; keep dev/test separation, no tuning on test.
4. **If scaling beyond the process test:** add needs, human-validated queries, real/licensed or larger corpus with dev gold docs, uncertainty intervals, formal-side rewrite cost, a Finglish spelling-variation arm, and (only if approved) a separately declared LLM rewriter row.
5. **Legal/release follow-up:** resolve the `persian-word-freq.txt` CC BY-SA scope/dead URL and other `f2p-*.txt` provenance, complete the benchmark card/checksum manifest and licence sign-off, and re-check `NOTICE` before any model-weight redistribution.
6. **Do not deploy the demo or present results as confirmatory** until review and licence sign-off are complete; the demo has not been deployed and `test_v1` remains non-confirmatory.
