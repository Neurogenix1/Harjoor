# Stage 2 exploratory baseline — metrics

**UNREVIEWED - process test only.** This is an exploratory process test on the 5-need / 25-query / 30-passage mini-set. R1 query validation remains pending, and A1's passage verdicts are only partially recorded from the supplied yes/partial/no table; nothing here is a benchmark result, a go/no-go signal, or a scaling decision.

- Data snapshot: `stage-1/templates` as-is on 2026-12-26 (all 25 queries `validation_status: pending`; `validation.jsonl` empty; A1 passage verdicts recorded in `corpus_review.jsonl` only as supplied, with unstated schema fields null and decisions pending).
- Metrics: Recall@1, Recall@5, MRR per variant (5 needs per variant), full-corpus ranking, ties broken by score desc then `doc_id` asc.
- Systems: BM25 (Apache Lucene 9.12.0 `BM25Similarity` defaults + `PersianAnalyzer`), `intfloat/multilingual-e5-small`, `Yaldat/Yalda-Embedding`, `BAAI/bge-m3` (dense mode, 512-token cap).
- Prefixes: E5 `query: ` / `passage: `; Yalda saved query prompt (`Instruct: ...\nQuery:`, no trailing space) and raw documents; BGE-M3 raw; BM25 no prefix.
- No confidence intervals or significance tests are reported in this exploratory run (N=5 needs).

## 1. Per-variant metrics

**UNREVIEWED - process test only**

| System | Variant | n needs | Recall@1 | Recall@5 | MRR |
|---|---|---:|---:|---:|---:|
| BM25 (Lucene 9.12 PersianAnalyzer) | `formal` | 5 | 0.6000 | 1.0000 | 0.7333 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `colloquial` | 5 | 0.6000 | 0.6000 | 0.6341 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | 5 | 0.0000 | 0.0000 | 0.0502 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `typo` | 5 | 0.4000 | 0.8000 | 0.6083 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `english_mix` | 5 | 0.6000 | 0.8000 | 0.7083 |
| multilingual-e5-small | `formal` | 5 | 1.0000 | 1.0000 | 1.0000 |
| multilingual-e5-small | `colloquial` | 5 | 0.4000 | 0.8000 | 0.5317 |
| multilingual-e5-small | `finglish` | 5 | 0.0000 | 0.0000 | 0.0873 |
| multilingual-e5-small | `typo` | 5 | 0.6000 | 1.0000 | 0.8000 |
| multilingual-e5-small | `english_mix` | 5 | 0.6000 | 1.0000 | 0.8000 |
| Yalda-Embedding | `formal` | 5 | 1.0000 | 1.0000 | 1.0000 |
| Yalda-Embedding | `colloquial` | 5 | 0.4000 | 1.0000 | 0.6667 |
| Yalda-Embedding | `finglish` | 5 | 0.4000 | 0.4000 | 0.4390 |
| Yalda-Embedding | `typo` | 5 | 1.0000 | 1.0000 | 1.0000 |
| Yalda-Embedding | `english_mix` | 5 | 1.0000 | 1.0000 | 1.0000 |
| bge-m3 | `formal` | 5 | 1.0000 | 1.0000 | 1.0000 |
| bge-m3 | `colloquial` | 5 | 1.0000 | 1.0000 | 1.0000 |
| bge-m3 | `finglish` | 5 | 0.4000 | 0.6000 | 0.4722 |
| bge-m3 | `typo` | 5 | 1.0000 | 1.0000 | 1.0000 |
| bge-m3 | `english_mix` | 5 | 1.0000 | 1.0000 | 1.0000 |

## 2. Overall (all 25 queries)

**UNREVIEWED - process test only**

| System | n queries | Recall@1 | Recall@5 | MRR |
|---|---:|---:|---:|---:|
| BM25 (Lucene 9.12 PersianAnalyzer) | 25 | 0.4400 | 0.6400 | 0.5469 |
| multilingual-e5-small | 25 | 0.5200 | 0.7600 | 0.6438 |
| Yalda-Embedding | 25 | 0.7600 | 0.8800 | 0.8211 |
| bge-m3 | 25 | 0.8800 | 0.9200 | 0.8944 |

## 3. Gaps per non-formal variant

**UNREVIEWED - process test only**

Positive = degradation relative to the base. `Gap` is formal-relative (`formal − variant`); `SourceGap` is source-relative (`src(v) − variant`, with `src(finglish)=colloquial`, otherwise `formal`).

| System | Variant | Source | Gap R@1 | Gap R@5 | Gap MRR | SourceGap R@1 | SourceGap R@5 | SourceGap MRR |
|---|---|---|---:|---:|---:|---:|---:|---:|
| BM25 (Lucene 9.12 PersianAnalyzer) | `colloquial` | `formal` | 0.0000 | 0.4000 | 0.0992 | 0.0000 | 0.4000 | 0.0992 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `finglish` | `colloquial` | 0.6000 | 1.0000 | 0.6831 | 0.6000 | 0.6000 | 0.5839 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `typo` | `formal` | 0.2000 | 0.2000 | 0.1250 | 0.2000 | 0.2000 | 0.1250 |
| BM25 (Lucene 9.12 PersianAnalyzer) | `english_mix` | `formal` | 0.0000 | 0.2000 | 0.0250 | 0.0000 | 0.2000 | 0.0250 |
| multilingual-e5-small | `colloquial` | `formal` | 0.6000 | 0.2000 | 0.4683 | 0.6000 | 0.2000 | 0.4683 |
| multilingual-e5-small | `finglish` | `colloquial` | 1.0000 | 1.0000 | 0.9127 | 0.4000 | 0.8000 | 0.4444 |
| multilingual-e5-small | `typo` | `formal` | 0.4000 | 0.0000 | 0.2000 | 0.4000 | 0.0000 | 0.2000 |
| multilingual-e5-small | `english_mix` | `formal` | 0.4000 | 0.0000 | 0.2000 | 0.4000 | 0.0000 | 0.2000 |
| Yalda-Embedding | `colloquial` | `formal` | 0.6000 | 0.0000 | 0.3333 | 0.6000 | 0.0000 | 0.3333 |
| Yalda-Embedding | `finglish` | `colloquial` | 0.6000 | 0.6000 | 0.5610 | 0.0000 | 0.6000 | 0.2277 |
| Yalda-Embedding | `typo` | `formal` | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Yalda-Embedding | `english_mix` | `formal` | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| bge-m3 | `colloquial` | `formal` | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| bge-m3 | `finglish` | `colloquial` | 0.6000 | 0.4000 | 0.5278 | 0.6000 | 0.4000 | 0.5278 |
| bge-m3 | `typo` | `formal` | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| bge-m3 | `english_mix` | `formal` | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

## 4. Finglish decomposition (`Gap = RegisterGap + ScriptGap`)

**UNREVIEWED - process test only**

| System | RegisterGap R@1 | ScriptGap R@1 | RegisterGap R@5 | ScriptGap R@5 | RegisterGap MRR | ScriptGap MRR |
|---|---:|---:|---:|---:|---:|---:|
| BM25 (Lucene 9.12 PersianAnalyzer) | 0.0000 | 0.6000 | 0.4000 | 0.6000 | 0.0992 | 0.5839 |
| multilingual-e5-small | 0.6000 | 0.4000 | 0.2000 | 0.8000 | 0.4683 | 0.4444 |
| Yalda-Embedding | 0.6000 | 0.0000 | 0.0000 | 0.6000 | 0.3333 | 0.2277 |
| bge-m3 | 0.0000 | 0.6000 | 0.0000 | 0.4000 | 0.0000 | 0.5278 |

## 5. Score ties

**UNREVIEWED - process test only**

| System | Queries with any score tie | Queries with top-score tie | Tied score groups | Max tie group size |
|---|---:|---:|---:|---:|
| BM25 (Lucene 9.12 PersianAnalyzer) | 25 | 6 | 32 | 30 |
| multilingual-e5-small | 0 | 0 | 0 | 1 |
| Yalda-Embedding | 0 | 0 | 0 | 1 |
| bge-m3 | 0 | 0 | 0 | 1 |

## 6. Rank-1 misses

**UNREVIEWED - process test only**

| System | Rank-1 misses (of 25) |
|---|---:|
| BM25 (Lucene 9.12 PersianAnalyzer) | 14 |
| multilingual-e5-small | 12 |
| Yalda-Embedding | 6 |
| bge-m3 | 3 |

Full query / gold id / top-3 passages for every rank-1 miss are in `rank1_misses.md` and `rank1_misses.csv`.

