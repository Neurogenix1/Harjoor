# Stage 2 exploratory baseline — UNREVIEWED process test

**UNREVIEWED - process test only.** This directory holds an exploratory baseline run on the Stage 1 5-need / 25-query / 30-passage mini-set. The mini-set has **not** passed human validation or corpus review: all 25 `query_metadata.jsonl` rows still have `validation_status: "pending"` and `evaluation/validation.jsonl` is empty (R1 query ratings remain pending). A1's supplied 30-row passage verdict table (yes/partial/no; typed with an AI tool, confirmed by A1; some items were hard to judge) is recorded in `working/corpus_review.jsonl` only at the level the table states: `reviewer_id: "A1"`, `answers_any_need` set from the verdict, and the raw verdict in `notes`; unstated schema fields remain null and all 30 `decision` values remain `"pending"`, so corpus review is not validator-complete. Queries and passages were not changed by this run. Nothing here is a benchmark result, a go/no-go signal, or a scaling decision.

## Scope

- **Data snapshot:** `stage-1/templates` used as-is on 2026-12-26 (5 needs × 5 variants = 25 queries; 30 passages = 5 gold + 25 near-miss distractors; all needs in the `test` split; single gold document per need; rater R1 / adjudicator A1 with the recorded author/adjudicator same-person limitation from Stage 1). R1 query ratings are pending; A1's passage verdicts are only partially recorded as described above (24 `yes`, 6 `partial`, 0 `no`; all 6 `partial` are non-gold passages; 19 non-gold passages are marked `yes`).
- **Task:** full-corpus retrieval (30 passages) for each query; one frozen configuration per system applied identically to all variants; no query rewriting, transliteration, spell correction, or query expansion.
- **Systems:** BM25 (Apache Lucene 9.12.0 `BM25Similarity` + `PersianAnalyzer`), `intfloat/multilingual-e5-small`, `Yaldat/Yalda-Embedding`, `BAAI/bge-m3` (dense mode).
- **Metrics:** Recall@1, Recall@5, MRR per variant (5 needs per variant), plus overall (25 queries). Supplementary tables: formal-relative and source-relative gaps, Finglish `RegisterGap`/`ScriptGap` decomposition, score-tie diagnostics, per-query metrics, and rank-1 misses with top-3 passages.
- **Not included (exploratory scope):** confidence intervals, significance tests, `MeanGap`/`WorstGap`, `baseline_norm`/`baseline_rewrite` tracks, ANN indexes, and any tuning. N = 5 needs per variant is too small for inference; numbers are descriptive only.

## Systems and exact configurations

| System | Model / implementation | Revision | Prefix / prompt | Pooling | Similarity | Length cap |
|---|---|---|---|---|---|---|
| BM25 | Apache Lucene 9.12.0 `BM25Similarity` (`k1=1.2`, `b=0.75`, `discountOverlaps=true`) + `PersianAnalyzer` | Lucene 9.12.0 | none | n/a | BM25 | none |
| multilingual-e5-small | `intfloat/multilingual-e5-small` | `614241f622f53c4eeff9890bdc4f31cfecc418b3` | query `"query: "`, passage `"passage: "` | mean | cosine | 512 tokens, right truncation |
| Yalda-Embedding | `Yaldat/Yalda-Embedding` | `998d1710853957d4108eff6ebebdc9474d986552` | saved query prompt `"Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"` (no trailing space, `prompt_name="query"`); documents raw (`prompt_name="document"` = `""`) | last token | cosine | 512 tokens, right truncation |
| bge-m3 | `BAAI/bge-m3` | `5617a9f61b028005a4858fdac845db406aefb181` | none (raw query and passage) | CLS | cosine | 512 tokens, right truncation (native 8192) |

Details:

- **BM25:** single field `contents` = `title + "\n" + text` (title omitted if empty); `QueryBuilder.createBooleanQuery("contents", text)` with default `SHOULD` operator; non-matching documents receive score `0.0`; Lucene float scores; portable OpenJDK 21.0.13.1; `lucene-core-9.12.0.jar` SHA-256 `6c7b774b75cd8f369e246f365a47caa54ae991cae6afa49c7f339e9921ca58a0`, `lucene-analysis-common-9.12.0.jar` SHA-256 `8c79d8741f711cc6d7501805b03f7b5f505805d09cab1beb95f0be24b6d27655`. Analyzed query tokens are in `bm25_lucene/tokens.tsv`; per-query match counts and top scores are in `bm25_lucene/stats.json`.
- **Dense models:** `sentence-transformers` 6.3.0 on CPU (`torch` 2.13.0+cpu), float32, `normalize_embeddings=True`, cosine similarity via dot product of L2-normalized embeddings, exhaustive exact scoring over all 30 passages, `batch_size_query=1`, `batch_size_document=16`. Document embeddings computed once per system and reused for all queries. Yalda uses `padding_side="left"`; E5 and BGE-M3 use right padding. Yalda's saved prompt was verified byte-for-byte against the frozen literal before encoding. Yalda's saved `config.json` declares `torch_dtype: "bfloat16"`, which caused `SentenceTransformer` to auto-load bfloat16 on CPU; the runner explicitly passes `model_kwargs={"dtype": torch.float32}`, calls `model.float()`, and asserts every parameter and floating buffer is `torch.float32` (recorded in each manifest as `parameter_dtypes`/`floating_buffer_dtypes`).
- **Prefixes:** E5 `"query: "` / `"passage: "` (trailing spaces); Yalda saved query prompt with no trailing space and raw documents; BGE-M3 raw; BM25 no prefix.
- **Tie-break:** score descending, then `doc_id` ascending (opaque string order). Ties are counted in `ties.csv`.
- **Hardware:** CPU-only (8 logical CPUs); the RTX 2060 8 GB GPU was present but not used. Package versions are in `environment.json` and each manifest.

## Results

**UNREVIEWED - process test only**

### Per-variant metrics (n = 5 needs per variant)

| System | Variant | Recall@1 | Recall@5 | MRR |
|---|---|---:|---:|---:|
| BM25 (Lucene 9.12 PersianAnalyzer) | `formal` | 0.6000 | 1.0000 | 0.7333 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `colloquial` | 0.6000 | 0.6000 | 0.6341 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | 0.0000 | 0.0000 | 0.0502 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `typo` | 0.4000 | 0.8000 | 0.6083 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `english_mix` | 0.6000 | 0.8000 | 0.7083 |
| multilingual-e5-small | `formal` | 1.0000 | 1.0000 | 1.0000 |
| multilingual-e5-small | `colloquial` | 0.4000 | 0.8000 | 0.5317 |
| multilingual-e5-small | `finglish` | 0.0000 | 0.0000 | 0.0873 |
| multilingual-e5-small | `typo` | 0.6000 | 1.0000 | 0.8000 |
| multilingual-e5-small | `english_mix` | 0.6000 | 1.0000 | 0.8000 |
| Yalda-Embedding | `formal` | 1.0000 | 1.0000 | 1.0000 |
| Yalda-Embedding | `colloquial` | 0.4000 | 1.0000 | 0.6667 |
| Yalda-Embedding | `finglish` | 0.4000 | 0.4000 | 0.4390 |
| Yalda-Embedding | `typo` | 1.0000 | 1.0000 | 1.0000 |
| Yalda-Embedding | `english_mix` | 1.0000 | 1.0000 | 1.0000 |
| bge-m3 | `formal` | 1.0000 | 1.0000 | 1.0000 |
| bge-m3 | `colloquial` | 1.0000 | 1.0000 | 1.0000 |
| bge-m3 | `finglish` | 0.4000 | 0.6000 | 0.4722 |
| bge-m3 | `typo` | 1.0000 | 1.0000 | 1.0000 |
| bge-m3 | `english_mix` | 1.0000 | 1.0000 | 1.0000 |

### Overall (25 queries)

| System | Rank-1 misses (of 25) | Recall@1 | Recall@5 | MRR |
|---|---:|---:|---:|---:|
| BM25 (Lucene 9.12 PersianAnalyzer) | 14 | 0.4400 | 0.6400 | 0.5469 |
| multilingual-e5-small | 12 | 0.5200 | 0.7600 | 0.6438 |
| Yalda-Embedding | 6 | 0.7600 | 0.8800 | 0.8211 |
| bge-m3 | 3 | 0.8800 | 0.9200 | 0.8944 |

Full outputs:

- `metrics_per_variant.md` / `metrics_per_variant.csv` — Recall@1, Recall@5, MRR per system × variant (n = 5 needs each).
- `metrics_overall.csv` — overall metrics over all 25 queries.
- `gaps_per_variant.csv` — formal-relative `Gap` and source-relative `SourceGap` per non-formal variant.
- `finglish_decomposition.csv` — `RegisterGap` (formal − colloquial) and `ScriptGap` (colloquial − finglish).
- `ties.csv` — score-tie diagnostics per system.
- `per_query_metrics.csv` — per-query gold rank/score, top-1 doc, Recall@1, Recall@5, RR.
- `rank1_misses.md` / `rank1_misses.csv` — every rank-1 miss with query, gold doc id, gold rank/score, and the top-3 retrieved passages (doc id, score, title, text).
- `results.json` — machine-readable metrics, gaps, ties, misses, and input file hashes.
- `rankings/*.jsonl` — 750 rows per system (25 queries × 30 passages), fields `query_id`, `doc_id`, `score`, `rank`.
- `manifests/*.json` — run manifests (model revision, weight SHA-256, tokenizer, templates, token-length stats, truncation counts by variant, framework versions, hardware, timings).
- `environment.json` — Python/package versions and hardware note.

## Rank-1 misses

Every query whose gold passage is not ranked 1 is listed in `rank1_misses.md` (and `rank1_misses.csv`) with the query text, gold doc id, gold rank and score, and the top-3 retrieved passages (doc id, score, title, full text). Miss counts per system are in the summary table above and in `metrics_per_variant.md` §6.

Compact list of all rank-1 misses (top passages shown as `doc_id` (score); the full title and text of each top-3 passage are in `rank1_misses.md`):

| System | Variant | Query ID | Query | Gold doc (rank) | Top-1 doc (score) | Top-2 doc (score) | Top-3 doc (score) |
|---|---|---|---|---|---|---|---|
| BM25 (Lucene 9.12 PersianAnalyzer) | `english_mix` | `q_m4hebp` | پس از تأیید مرجوعی، مبلغ پرداختی چه زمانی به حساب من refund می‌شود؟ | `d_t9c3v6` (2) | `d_s3k9f1` (2.948118) | `d_t9c3v6` (2.015707) | `d_v1r4x8` (1.455712) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `typo` | `q_i65cj4` | برای بازگردادن کالای خریداری‌شده چه شرایطی وجود دارد؟ | `d_r4x8n1` (24) | `d_j1w6c9` (1.675918) | `d_v1r4x8` (1.287903) | `d_a6n3v9` (1.207392) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `formal` | `q_9iotft` | پس از تأیید مرجوعی، مبلغ پرداختی چه زمانی به حساب من بازگردانده می‌شود؟ | `d_t9c3v6` (3) | `d_s3k9f1` (2.948118) | `d_e3r6x8` (2.428064) | `d_t9c3v6` (2.015707) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | `q_qpc1rn` | age bekham jensi ke kharidam ro pas bedam, che sharayeti dare? | `d_r4x8n1` (22) | `d_a3f7j2` (0.000000) | `d_a6n3v9` (0.000000) | `d_b1s7m4` (0.000000) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | `q_36d8x7` | hazine ersal sefaresh ro chejuri hesab mikonin? | `d_h2w5s8` (13) | `d_a3f7j2` (0.000000) | `d_a6n3v9` (0.000000) | `d_b1s7m4` (0.000000) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `colloquial` | `q_engyc3` | سفارش دادم، الان از کجا ببینم به کجا رسیده؟ | `d_m7k2p9` (8) | `d_a3f7j2` (0.509014) | `d_c2q9x6` (0.501598) | `d_b1s7m4` (0.480591) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `colloquial` | `q_aaa8oj` | اگه بخوام جنسی که خریدم رو پس بدم، چه شرایطی داره؟ | `d_r4x8n1` (22) | `d_a3f7j2` (0.000000) | `d_a6n3v9` (0.000000) | `d_b1s7m4` (0.000000) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | `q_02a0ge` | sefaresh dadam, alan az koja bebinam be koja reside? | `d_m7k2p9` (19) | `d_a3f7j2` (0.000000) | `d_a6n3v9` (0.000000) | `d_b1s7m4` (0.000000) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | `q_nyi5ma` | marjuim taid shode, pulam ki barmigarde be hesabam? | `d_t9c3v6` (24) | `d_a3f7j2` (0.000000) | `d_a6n3v9` (0.000000) | `d_b1s7m4` (0.000000) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `english_mix` | `q_79sq2s` | برای return کالای خریداری‌شده چه شرایطی وجود دارد؟ | `d_r4x8n1` (24) | `d_j1w6c9` (1.675918) | `d_v1r4x8` (1.287903) | `d_a6n3v9` (1.207392) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `typo` | `q_tj3184` | پس از تأیید مرجوعی، مبلغ پرداخی چه زمانی به حساب من بازگردانده می‌شود؟ | `d_t9c3v6` (2) | `d_e3r6x8` (2.428064) | `d_t9c3v6` (2.015707) | `d_s3k9f1` (1.575286) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `typo` | `q_9kf59l` | چگونه می‌توانم وضعیت سفارش خود را پیگیزی کنم؟ | `d_m7k2p9` (2) | `d_g4t8p2` (1.733935) | `d_m7k2p9` (1.328266) | `d_a3f7j2` (0.509014) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | `q_wqs0bl` | lavazem barghitun garanti daran? chand vaghte? | `d_y6b1q4` (29) | `d_a3f7j2` (0.000000) | `d_a6n3v9` (0.000000) | `d_b1s7m4` (0.000000) |
| BM25 (Lucene 9.12 PersianAnalyzer) | `formal` | `q_hojeso` | برای بازگرداندن کالای خریداری‌شده چه شرایطی وجود دارد؟ | `d_r4x8n1` (3) | `d_j1w6c9` (1.675918) | `d_v1r4x8` (1.287903) | `d_r4x8n1` (1.268625) |
| multilingual-e5-small | `typo` | `q_i65cj4` | برای بازگردادن کالای خریداری‌شده چه شرایطی وجود دارد؟ | `d_r4x8n1` (2) | `d_v1r4x8` (0.870875) | `d_r4x8n1` (0.866060) | `d_j1w6c9` (0.862931) |
| multilingual-e5-small | `english_mix` | `q_87877i` | چگونه می‌توانم وضعیت order خود را پیگیری کنم؟ | `d_m7k2p9` (2) | `d_g4t8p2` (0.848305) | `d_m7k2p9` (0.840839) | `d_g8m2v7` (0.830734) |
| multilingual-e5-small | `colloquial` | `q_guwbxa` | مرجوعیم تأیید شده، پولم کی برمی‌گرده به حسابم؟ | `d_t9c3v6` (5) | `d_u5m7j3` (0.804805) | `d_c2q9x6` (0.804480) | `d_q8b2s5` (0.801933) |
| multilingual-e5-small | `finglish` | `q_qpc1rn` | age bekham jensi ke kharidam ro pas bedam, che sharayeti dare? | `d_r4x8n1` (20) | `d_y6b1q4` (0.791765) | `d_c2q9x6` (0.786906) | `d_b8m4z5` (0.779823) |
| multilingual-e5-small | `finglish` | `q_36d8x7` | hazine ersal sefaresh ro chejuri hesab mikonin? | `d_h2w5s8` (7) | `d_p6v4h8` (0.790963) | `d_h4q9s3` (0.787298) | `d_e3r6x8` (0.786596) |
| multilingual-e5-small | `colloquial` | `q_engyc3` | سفارش دادم، الان از کجا ببینم به کجا رسیده؟ | `d_m7k2p9` (8) | `d_c2q9x6` (0.848809) | `d_h2w5s8` (0.842645) | `d_x2p5t7` (0.836930) |
| multilingual-e5-small | `colloquial` | `q_aaa8oj` | اگه بخوام جنسی که خریدم رو پس بدم، چه شرایطی داره؟ | `d_r4x8n1` (3) | `d_p6v4h8` (0.827165) | `d_e3r6x8` (0.824902) | `d_r4x8n1` (0.824047) |
| multilingual-e5-small | `finglish` | `q_02a0ge` | sefaresh dadam, alan az koja bebinam be koja reside? | `d_m7k2p9` (23) | `d_b8m4z5` (0.781390) | `d_p6v4h8` (0.774858) | `d_c2q9x6` (0.771877) |
| multilingual-e5-small | `finglish` | `q_nyi5ma` | marjuim taid shode, pulam ki barmigarde be hesabam? | `d_t9c3v6` (30) | `d_b8m4z5` (0.781156) | `d_w9c6n2` (0.778472) | `d_l2x7m4` (0.776782) |
| multilingual-e5-small | `english_mix` | `q_79sq2s` | برای return کالای خریداری‌شده چه شرایطی وجود دارد؟ | `d_r4x8n1` (2) | `d_v1r4x8` (0.874188) | `d_r4x8n1` (0.873467) | `d_e3r6x8` (0.868550) |
| multilingual-e5-small | `typo` | `q_tj3184` | پس از تأیید مرجوعی، مبلغ پرداخی چه زمانی به حساب من بازگردانده می‌شود؟ | `d_t9c3v6` (2) | `d_s3k9f1` (0.859795) | `d_t9c3v6` (0.843726) | `d_u5m7j3` (0.839768) |
| multilingual-e5-small | `finglish` | `q_wqs0bl` | lavazem barghitun garanti daran? chand vaghte? | `d_y6b1q4` (6) | `d_a3f7j2` (0.817411) | `d_j7t1n5` (0.814332) | `d_k9n3r5` (0.811928) |
| Yalda-Embedding | `colloquial` | `q_guwbxa` | مرجوعیم تأیید شده، پولم کی برمی‌گرده به حسابم؟ | `d_t9c3v6` (2) | `d_u5m7j3` (0.366834) | `d_t9c3v6` (0.306156) | `d_z4h8q1` (0.289878) |
| Yalda-Embedding | `finglish` | `q_qpc1rn` | age bekham jensi ke kharidam ro pas bedam, che sharayeti dare? | `d_r4x8n1` (12) | `d_t9c3v6` (0.096412) | `d_y6b1q4` (0.089925) | `d_j7t1n5` (0.081670) |
| Yalda-Embedding | `colloquial` | `q_engyc3` | سفارش دادم، الان از کجا ببینم به کجا رسیده؟ | `d_m7k2p9` (3) | `d_c2q9x6` (0.434007) | `d_x2p5t7` (0.396288) | `d_m7k2p9` (0.373944) |
| Yalda-Embedding | `colloquial` | `q_aaa8oj` | اگه بخوام جنسی که خریدم رو پس بدم، چه شرایطی داره؟ | `d_r4x8n1` (2) | `d_j7t1n5` (0.364927) | `d_r4x8n1` (0.357176) | `d_v1r4x8` (0.351484) |
| Yalda-Embedding | `finglish` | `q_02a0ge` | sefaresh dadam, alan az koja bebinam be koja reside? | `d_m7k2p9` (17) | `d_v1r4x8` (0.172948) | `d_j1w6c9` (0.167057) | `d_a6n3v9` (0.139156) |
| Yalda-Embedding | `finglish` | `q_nyi5ma` | marjuim taid shode, pulam ki barmigarde be hesabam? | `d_t9c3v6` (19) | `d_j7t1n5` (0.154040) | `d_v1r4x8` (0.133789) | `d_l2x7m4` (0.133014) |
| bge-m3 | `finglish` | `q_qpc1rn` | age bekham jensi ke kharidam ro pas bedam, che sharayeti dare? | `d_r4x8n1` (4) | `d_m7k2p9` (0.290199) | `d_y6b1q4` (0.271629) | `d_j7t1n5` (0.260824) |
| bge-m3 | `finglish` | `q_02a0ge` | sefaresh dadam, alan az koja bebinam be koja reside? | `d_m7k2p9` (18) | `d_h4q9s3` (0.208735) | `d_j7t1n5` (0.200227) | `d_z4h8q1` (0.200130) |
| bge-m3 | `finglish` | `q_nyi5ma` | marjuim taid shode, pulam ki barmigarde be hesabam? | `d_t9c3v6` (18) | `d_b8m4z5` (0.362027) | `d_v1r4x8` (0.340887) | `d_u5m7j3` (0.332477) |

## Files and scripts

```
stage-2/exploratory/
  README.md                     this file
  run_bm25.py                   BM25 runner (calls Bm25Lucene compiled from the Java source; JDK/Lucene supplied externally)
  bm25_lucene/Bm25Lucene.java   Lucene 9.12 BM25 + PersianAnalyzer program
  bm25_lucene/classes/          compiled classes (generated; gitignored)
  bm25_lucene/tokens.tsv        analyzed query tokens per query
  bm25_lucene/stats.json        per-query token count, matching docs, top score
  fetch_models.py               pinned-snapshot fetcher (curl --resolve, resume, size/hash verify)
  models/                       verified local snapshots for e5_small, yalda, bge_m3 (gitignored)
  models/download_manifest.json fetched files, pinned revisions, sizes, sha256/git oids (gitignored with models/)
  fetch_models_*.log            fetch logs for the three models (gitignored)
  run_dense.py                  dense runner for e5_small, yalda, bge_m3
  evaluate.py                   metrics, gaps, ties, rank-1 misses, Markdown/CSV/JSON outputs
  rankings/                     bm25_lucene.jsonl, multilingual_e5_small.jsonl, yalda_embedding.jsonl, bge_m3.jsonl
  manifests/                    bm25_lucene.json, multilingual_e5_small.json, yalda_embedding.json, bge_m3.json
  metrics_per_variant.md/.csv   per-variant metrics
  metrics_overall.csv           overall metrics
  gaps_per_variant.csv          formal-relative and source-relative gaps
  finglish_decomposition.csv    RegisterGap / ScriptGap
  ties.csv                      score-tie diagnostics
  per_query_metrics.csv         per-query metrics
  rank1_misses.md/.csv          rank-1 misses with top-3 passages
  results.json                  machine-readable results
  environment.json              environment record
```

### Model fetching and verification

`fetch_models.py` downloads the pinned revisions listed in the configuration table into `models/<key>/` in the approved order (`e5_small`, `yalda`, `bge_m3`). On this machine several `us.aws.cdn.hf.co` IPs time out, so the script probes CDN IPs with TLS verification enabled, ranks reachable IPs by a short download speed test, and uses `curl --resolve us.aws.cdn.hf.co:443:<ip>` (TLS certificate verification remains on). Downloads are resumable with `curl -C -` across retries/IPs; each file is verified after download against the Hugging Face tree API at the pinned revision (byte size plus LFS SHA-256 or git blob SHA-1). The verified result is recorded in `models/download_manifest.json`; `run_dense.py` loads the local snapshot, recomputes the weight SHA-256, and checks it against that manifest before encoding.

## Limitations and caveats

- **Unreviewed data.** The mini-set is a process test. R1 query validation ratings are pending (all 25 metadata rows remain `validation_status: "pending"` and `evaluation/validation.jsonl` is empty). A1's supplied passage verdicts (typed with an AI tool, confirmed by A1; some items were hard to judge) are recorded only as the table states: 24 `yes` and 6 `partial`; all 6 `partial` are non-gold passages, while 19 non-gold passages are marked `yes`. Under the frozen `corpus_review` schema, `answers_any_need` must be false for every near-miss distractor, so those 19 flags remain validator role conflicts; unstated fields remain null and decisions remain pending. The Stage 1 validator still exits 1 with expected pending-review/schema errors (319 errors: 90 query-validation + 229 corpus-review, including the 19 role conflicts); nothing was fabricated or bypassed.
- **Tiny sample.** 5 needs per variant, 25 queries, 30 passages, one gold passage per need. No confidence intervals or significance tests; differences of one query move a variant metric by 0.20.
- **Single-gold needs.** Recall@5 equals Recall@1 whenever the gold passage is not in the top 5; all needs are single-gold.
- **BM25 zero-score ties.** Finglish queries and some colloquial/typo queries share no analyzed tokens with the corpus, so all 30 documents score 0.0 and are ordered by `doc_id` ascending; these ranks are tie-break artifacts, not retrieval signal. Tie counts are in `ties.csv`.
- **bge-m3 length cap.** bge-m3 natively supports 8192 tokens; this run caps all dense models at 512 tokens (spec §6.3 proposed default). All passages and queries are far below 512 tokens (see manifests), so no truncation occurred.
- **Yalda prompt.** The saved query prompt has no trailing space; the query text follows `Query:` directly, as frozen in `docs/stage-0/models.md`.
- **CPU-only.** Dense runs used CPU float32; GPU/float16 results may differ slightly.
- **No code commit.** The workspace is not a git repository, so manifests record `code_commit: null` and SHA-256 hashes of the runner scripts instead.
- **Stage 1 limitation carried forward.** Rater R1 and adjudicator A1 are the same person; author A1 and adjudicator A1 are also the same person (adjudication is not independent). A1's passage review was typed with an AI tool and confirmed by A1; some items were hard to judge, and the review table records only the yes/partial/no verdict with no additional notes.

## Reproduction

From the repository root (Windows, Python 3.12, externally supplied JDK 21 and Lucene 9.12.0 jars; compiled classes are gitignored):

```
python stage-2/exploratory/fetch_models.py --models e5_small
python stage-2/exploratory/fetch_models.py --models yalda
python stage-2/exploratory/fetch_models.py --models bge_m3
javac -encoding UTF-8 -cp "<lucene-core.jar>;<lucene-analysis-common.jar>" -d stage-2/exploratory/bm25_lucene/classes stage-2/exploratory/bm25_lucene/Bm25Lucene.java
python stage-2/exploratory/run_bm25.py --java <java.exe> --lucene-dir <dir-with-lucene-jars>
python stage-2/exploratory/run_dense.py --models e5_small yalda bge_m3
python stage-2/exploratory/evaluate.py
```

Use `:` instead of `;` in the `javac` classpath on Linux/macOS. `run_bm25.py` also accepts `JAVA_HOME`/`PATH` for Java and `LUCENE_DIR` instead of `--lucene-dir`. Release sanitization removed the old hard-coded local JDK/Lucene defaults; historical manifests were not rewritten and still record the as-run code SHA-256 hashes, so reruns will differ in `code_sha256` for `run_bm25.py` (and for `run_test_retrieval.py`), with no retrieval-config change.

`fetch_models.py` can be re-run at any time; already verified files are reported as `cached`, and partial files resume. `evaluate.py` validates completeness (25 queries × 30 docs per system), finite scores, and recomputed ranks with the `(-score, doc_id)` tie-break before writing any table.
