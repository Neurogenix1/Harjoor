# Related work: Persian retrieval robustness and adjacent resources

**Stage:** 0 (research and definition)  
**Access date for every source:** 2026-12-25  
**Status:** Draft for review. No code, data, or model downloads were produced in Stage 0.

## 1. Bottom line

**No existing work examined here answers the benchmark question.** As of 2026-12-25, we did not find a public, controlled retrieval benchmark that holds one Persian online-store customer-support need fixed while varying only five surface forms — formal, colloquial, Finglish, typo-bearing, and English-mixed — and measures embedding-retrieval degradation relative to formal and, for Finglish, relative to its colloquial source form.

The closest resources each cover part of the problem:

- **ganjeh** is the closest partial precedent for Persian robustness variants: it has a small frozen Persian retrieval benchmark with colloquial, typo, spelling-variant, and Finglish queries, and it shows large model- and variant-dependent gaps. It is a synthetic personal *Saved Messages* archive with one relevant item per query, disjoint variant subsets, no online-store support passages, and no controlled five-way realization of the same formal need. [RW9][RW10]
- **FaMTEB** is the broad Persian embedding benchmark and includes translated retrieval sets, synthetic chatbot/RAG data, and noisy query-pair data, but it does not document matched support-need variants or a five-way noise design, and benchmark-wide dataset licensing is unclear. [RW1][RW2][RW3]
- **MiLQ** and **CSR-L / CS-MTEB** measure mixed-language/code-switched retrieval, including a small Persian slice in MiLQ, but they target natural code-switching in news/web retrieval rather than Persian online-store support, Finglish, typos, or colloquial register. [RW13][RW14]
- **CMR-IR** is a strong design precedent for controlled romanized-vs-native-vs-English queries, but it covers Tamil, Telugu, and Hindi, not Persian, and does not cover online-store support, colloquial Persian, or typos; it also reports that rank fusion closes 34.4% of the romanized gap. [RW15]
- **Ranjbar & Baghbani (JAIDM 2026)** is the closest recent English-Persian *perturbation* robustness benchmark: 120 clean movie-domain queries and 720 aligned perturbations across 14 labels/four families, with BM25, dense MiniLM, character n-gram TF-IDF, hybrid retrieval, and extractive vs RAG answering. It is not online-store customer support, does not hold one need across the five formal/colloquial/Finglish/typo/English-mix forms, and its perturbations are rule-based rather than natural customer queries. [RW29]
- **Persian e-commerce dialogue and Q&A resources** (the Digikala conversational product-search corpus and MegaChat) establish that Persian e-commerce language resources exist, but they are multi-turn dialogue or answer-generation resources, not controlled retrieval-robustness benchmarks. [RW11][RW12]

**Search scope and caveat.** This conclusion is bounded by the sources reachable on 2026-12-25: direct arXiv pages/API, Hugging Face API/card pages, GitHub API/raw files, and direct publisher/repository pages. General web search returned HTTP 403 and Semantic Scholar returned HTTP 403 during this stage, so paid databases, some search-engine-only results, and unpublished/private leaderboards are not covered. "Not found" here means "not found in the examined public sources", not a proof of non-existence.

## 2. Starting sources

### 2.1 FaMTEB — Persian Massive Text Embedding Benchmark

| Field | Detail |
|---|---|
| **Link** | Paper: <https://arxiv.org/abs/2502.11571v2> (v2, 2025-05-19); Findings of EMNLP 2025 record: <https://aclanthology.org/2025.findings-emnlp.614/>; benchmark organisation: <https://huggingface.co/MCINext> [RW1][RW2][RW3] |
| **Size** | 63 datasets across seven tasks: classification, clustering, pair classification, reranking, retrieval, summary retrieval, and STS; the paper evaluates 15 Persian/multilingual embedding models. [RW1] |
| **Licence** | The paper is under the arXiv perpetual non-exclusive licence. No benchmark-wide dataset licence is stated in the paper, and the Hugging Face API returned no licence metadata for the `MCINext` retrieval cards checked on 2026-12-25 (for example, `MCINext/synthetic-persian-qa-retrieval`, `MCINext/persian-web-document-retrieval`, `MCINext/msmarco-fa`). Dataset-level licences are therefore **unverified / apparently unspecified**. [RW1][RW3] |
| **How built** | Combines pre-existing Persian datasets with new data built by web collection, translation of English retrieval datasets (BEIR and mMARCO translated with Google Translate; documents over 5,000 characters truncated because of the translation limit, giving `BEIR-Fa`), and LLM-generated synthetic data (GPT-4o-mini for many chatbot/RAG/tone/QA/STS sets). Retrieval combines existing Persian/MIRACL/NeuCLIR sets, translated BEIR-Fa, `SynPerChatbotRAGFAQRetrieval`, `SynPerChatbotTopicsRetrieval`, `SynPerChatbotRAGTopicsRetrieval`, and `SynPerQARetrieval`. [RW1] |
| **Noisy/colloquial pieces** | Synthetic chatbot data includes tone variation (including formal/casual/childish/literary tones in some derived sets), and `Query2Query` uses Zarebin search-engine query pairs described as containing spelling errors and incomplete sentences. These are not matched retrieval variants of a single need: `Query2Query` is an STS set, and the synthetic chatbot sets are GPT-generated conversations/RAG messages rather than controlled five-way surface realizations. [RW1] |
| **What it does not cover** | (a) No documented controlled five-way parallel design (formal / colloquial / Finglish / typo / English-mix) for the same support need; (b) no Persian online-store customer-support retrieval task with product/policy passages; (c) no Finglish-specific evaluation; (d) no online-store-support lexical/semantic qrels. The reviewed paper and cards do not claim these. [RW1][RW3] |

### 2.2 Hakim — Persian embedding model and training resources

| Field | Detail |
|---|---|
| **Link** | Paper: <https://arxiv.org/abs/2505.08435v3> (v3, 2025-10-08); model card: <https://huggingface.co/MCINext/Hakim> [RW4][RW5] |
| **Type** | **Not a benchmark.** A Persian text-embedding model and three associated training resources. [RW4][RW5] |
| **Size** | Model: ~124M parameters. Training resources: Corpesia (>11B tokens from 46 websites across 21 topics), hmBlogs (~6.8B tokens from ~20M blog posts), 8.5M anonymised search queries, Pairsia-unsup (5,371,643 pairs after filtering), and Pairsia-sup (1.3M supervised instances, 9 negatives each). [RW4][RW5] |
| **Licence / availability** | Model weights are proprietary/closed-weight and not publicly available; the experimental inference API was discontinued. The paper describes Corpesia as proprietary and does not state a public licence for Corpesia/Pairsia; no public data release was found. The paper itself carries the arXiv perpetual non-exclusive licence. [RW4][RW5] |
| **How built** | Continues Persian pretraining with a custom WordPiece tokenizer (50k vocabulary; NFKC, Arabic-letter-to-Persian normalisation, and digit standardisation), then contrastive training on Pairsia-unsup, then instruction-based training on Pairsia-sup. The supervised mix explicitly includes train splits of FaMTEB datasets (BEIR-fa, synthetic, chatbot, and Query-to-Query data), with nine hard/random negatives per query. [RW4] |
| **Relevance to our benchmark** | Marks the state of Persian embedding data construction and shows that query-log data can be used to expose conversational language, misspellings, and incomplete intent. It also shows why FaMTEB scores are not clean zero-shot evidence for models trained on FaMTEB train splits. [RW4][RW5] |
| **What it does not cover** | It is not an evaluation benchmark, provides no public weights for reproduction, and does not contribute a controlled noisy/colloquial/Finglish/English-mix online-store retrieval set. [RW4][RW5] |

### 2.3 Yalda-Embedding — open Persian retrieval model and engineering report

| Field | Detail |
|---|---|
| **Link** | Paper: <https://arxiv.org/abs/2610.32933> (v1, 2026-10-23); model card: <https://huggingface.co/Yaldat/Yalda-Embedding>; code: <https://github.com/yaldat/yalda-embedding> [RW6][RW7][RW8] |
| **Type** | **Not a benchmark.** An open Persian retrieval embedding model with an engineering report. [RW6][RW7] |
| **Size** | 595,776,512 parameters; 1,024-dimensional embeddings; trained on 1,035,981 Persian query–positive-document pairs from 13 retrieval resources; evaluated on eight FaMTEB retrieval test tasks. [RW7] |
| **Licence** | Model: Apache-2.0. Paper: CC BY 4.0 (arXiv licence link). Training dataset cards `Yaldat/Persian-Pairwise` and `Yaldat/Persian-Pairwise-Embedded` returned no licence metadata via the Hugging Face API on 2026-12-25; their licence terms are **unverified**. [RW6][RW7] |
| **How built** | Fine-tunes `Qwen/Qwen3-Embedding-0.6B` for one epoch with InfoNCE plus relational knowledge distillation (weight 0.75) from an offline `F2LLM-v2-8B` teacher; uses source training splits and evaluates on corresponding test splits. It documents a saved query prompt, no document prompt, cosine similarity, and a 512-token training/evaluation input length. [RW6][RW7] |
| **Reported results** | Mean of eight FaMTEB retrieval test tasks: 0.5488, compared with 0.4713 for its Qwen3-Embedding-0.6B initialisation and 0.5563 for Qwen3-Embedding-4B; the card compares several other Persian/multilingual models as well. [RW7] |
| **What it does not cover** | It is a model, not a robustness benchmark. Its own limitations note that broader overlap auditing and repeated seeded runs remain open. FaMTEB train/test separation is used, but the training data mix means FaMTEB is not a clean zero-shot benchmark for this model family. [RW6][RW7] |

### 2.4 ganjeh — Persian-first “second brain” with a frozen retrieval benchmark

| Field | Detail |
|---|---|
| **Link** | Repository: <https://github.com/Abolfazlrwm/ganjeh>, MIT licence; benchmark documentation pinned at commit `b8380bc05c260edd172d966e84badd7a9d0ef85e` (2026-12-24): <https://github.com/Abolfazlrwm/ganjeh/blob/b8380bc05c260edd172d966e84badd7a9d0ef85e/eval/README.md> [RW9][RW10] |
| **Size** | Frozen `ganjeh-fa-retrieval` v1: 167 documents (112 target notes, 25 added everyday notes, 30 distractors) and 386 queries. Query counts: keyword 112, paraphrase 112, spelling 112, colloquial 17, typo 15, Finglish 18. Optional, outside the frozen 386: `data/finglish.jsonl` adds 72 Finglish queries (90 total including benchmark Finglish) and `data/english.jsonl` adds 24 English queries as a cross-lingual guard. [RW10] |
| **Licence** | Repository MIT licence (data files are in the repository); no separate dataset licence was found on the pinned page. [RW9][RW10] |
| **How built** | Synthetic personal `Saved Messages` archive authored by the maintainer (`build_dataset.py`), with query variants generated/authored around target notes (`spelling_variant()` produces Arabic ي/ك, no-ZWNJ, and digit-script variants). Every query has one expected item; the scoring harness (`run_eval.py`) computes Recall@k and MRR@10 with bootstrap confidence intervals. [RW10] |
| **Reported findings** | On the original 336 queries: BM25 without Persian normalisation R@5 0.652 / MRR@10 0.566; normalised BM25 (Ganjeh keyword) R@5 0.821; `multilingual-e5-small` vector R@5 0.940 / MRR@10 0.861; shipped hybrid R@5 0.938 / MRR@10 0.852. By query variant, R@5 is: no-normalisation BM25 0.938 keyword / 0.339 paraphrase / 0.679 spelling; normalised BM25 0.991 / 0.482 / 0.991; e5-small vector 1.000 / 0.839 / 0.982. For all 90 Finglish queries, e5-small vector R@5 rises from 0.544 to 0.967 and shipped hybrid from 0.678 to 1.000 after the documented respelling change. [RW10] |
| **What it does not cover** | (a) Not online-store customer support and not product/policy passages; (b) no formal reference query set paired with every variant; keyword/paraphrase/spelling are paired to targets, while colloquial (17), typo (15), and benchmark Finglish (18) are small, separately authored sets; (c) no English-mixed Persian queries — `english.jsonl` is an all-English guard, not code-mixed queries; (d) one relevant item per query, no graded/multiple relevance, no independent inter-annotator agreement; (e) corpus and queries are synthetic personal notes, not realistic store support intents. [RW10] |
| **Why it matters** | It is the clearest existing evidence that Persian retrieval is sensitive to surface variation and that normalisation/respelling can produce very large changes; it is also the closest partial design template. [RW10] |

## 3. Persian e-commerce, dialogue, and noisy-language resources

### 3.1 Persian e-commerce conversational product-search dialogues

| Field | Detail |
|---|---|
| **Link** | Paper: <https://arxiv.org/abs/2611.29356v1> (v1, 2026-11-22); code/data: <https://github.com/farinfr/persian-cps-dialogues> [RW11] |
| **Size** | 12,926 Digikala products in seven categories grouped into 170 clusters; 1,000 requirement-driven Persian dialogues totalling 12,540 messages (mean 12.5 messages and 3.75 planned questions per dialogue; 186 distinct features). [RW11] |
| **Licence** | Dialogue dataset: CC BY-NC 4.0; code: MIT; product data remain subject to Digikala platform terms and are shared for research. [RW11] |
| **How built** | Crawls public Digikala product pages, clusters products, plans assistant questions with a Regularized Partition Balance score, and verbalises question plans with a free LLM API using a single-prompt strategy. Includes automatic checks and an LLM judge; the paper reports a qualitative review of an earlier version by the authors without independent annotators or agreement scores. [RW11] |
| **What it does not cover** | Multi-turn product search dialogue, not single-turn retrieval robustness; no controlled formal/colloquial/Finglish/typo/English-mix variants; no support-policy passages; one marketplace and seven categories; no independent human equivalence/realism annotation reported. [RW11] |

### 3.2 MegaChat — synthetic Persian sales-chatbot Q&A

| Field | Detail |
|---|---|
| **Link** | Paper: <https://arxiv.org/abs/2511.23397v1> (v1, 2025-11-28); repository: <https://github.com/MegaChat-Tech/MegaChat-DataSet> [RW12] |
| **Size** | Repository README reports 48 Telegram shopping channels and ~88,000 collected posts (5,000 recent posts per channel), from which 137 generated Q&A pairs were produced across five channels. [RW12] |
| **Licence** | Repository README declares CC BY 4.0 for the dataset and MIT for code (self-declared; the GitHub API did not detect a licence file on 2026-12-25). Individual channel content may carry platform/user rights; not independently verified. [RW12] |
| **How built** | Multi-agent LLM pipeline (generator, validator, refiner) creates persona-aware questions from Telegram commerce posts; answer candidates come from classic RAG and an agentic retrieval system and are ranked by GPT-5.1 as judge. [RW12] |
| **What it does not cover** | Q&A/answer evaluation, not controlled retrieval robustness; no formal/colloquial/Finglish/typo/English-mix design documented in the abstract or repository README; only five channels contribute generated pairs; no human validation of variant equivalence or retrieval qrels reported. [RW12] |

### 3.3 Finglish-to-Persian transliteration corpus

| Field | Detail |
|---|---|
| **Link** | <https://huggingface.co/datasets/Arshia82sbn/Finglish-To-Persian-Dataset-Large> [RW17] |
| **Size** | ~9,851,664 sentence pairs, ~9.72 GB in Parquet. [RW17] |
| **Licence** | Apache-2.0 (dataset card). [RW17] |
| **How built** | Synthetic word-by-word transliteration of Persian sentences from `mshojaei77/PersianCorpus_merged`, using lexical mappings from `finglify` and `Virastyar` `PingHelper`/`Pinglish.dat` plus a fallback phoneme table. The card itself warns that algorithmic generation may not capture chaotic real-world slang/abbreviations. [RW17] |
| **What it does not cover** | Transliteration pairs only: no retrieval corpus, no qrels, no support queries, no five-way variants, no naturalistic colloquial/Finglish query validation. It is a potential aid for building or auditing Finglish mappings, not a benchmark. [RW17] |

### 3.4 Other Persian noisy/informal language resources (noisy text, not retrieval benchmarks)

These resources are relevant as linguistic/data-construction evidence, but none is a retrieval robustness benchmark. Licences were not stated in the primary pages checked unless noted; those entries are marked **[Unverified]**.

| Resource | Link | Size | Licence | How built | What it does not cover |
|---|---|---|---|---|---|
| **FarsTypo** (Dehghani & Faili) | <https://arxiv.org/abs/2305.11731v5> [RW18] | 3.4M words; 51 typo classes [RW18] | **[Unverified]** — no dataset licence in the arXiv page/API checked [RW18] | Algorithmically applies Persian-specific typographical errors to a POS-tagged word corpus; used for error-type detection, not retrieval. [RW18] | Word-level typo detection; not passage retrieval, not online-store support, no colloquial/Finglish/English-mix design. [RW18] |
| **BERT + Levenshtein misspelling correction dataset** (Naziri & Zeinali) | <https://arxiv.org/abs/2407.17383v1> [RW19] | Dataset size not stated in the abstract [RW19] | **[Unverified]** — not stated in the page checked [RW19] | Compiles non-real-word and real-word Persian spelling errors and corrects with BERT masked-language modelling plus Levenshtein distance. [RW19] | Correction, not retrieval; no benchmark qrels; no controlled query variants or store/support domain. [RW19] |
| **Informal–Formal Persian parallel corpus** (Tajalli et al.) | <https://arxiv.org/abs/2308.05336v1> [RW20] | 50,000 sentence pairs, ~530,000 word/phrase alignments, 49,397 dictionary entries [RW20] | **[Unverified]** — not stated in the abstract/API checked [RW20] | Collects informal sentences and derives/aligns formal equivalents using lexical/syntactic change patterns. [RW20] | Parallel style conversion corpus, not retrieval; no qrels, store support, Finglish, typos, or English-mixing evaluation. [RW20] |
| **LSCP** (Khojasteh et al., LREC 2020) | <https://arxiv.org/abs/2003.06499v1> [RW21] | 120M sentences derived from 27M tweets; parsing, POS, sentiment, and translations into five languages [RW21] | **[Unverified]** — not stated in the abstract/API checked [RW21] | Large-scale colloquial Persian corpus with semantic taxonomy and multi-task annotations. [RW21] | Corpus for colloquial understanding, not a retrieval benchmark; no support queries, qrels, Finglish-matched variants, or English-mix design. [RW21] |

**Related typo-IR work outside Persian.** Zhuang and Zuccon’s SIGIR 2022 paper introduces CharacterBERT + Self-Teaching and the **DL-typo** dataset: 60 real typo-bearing queries (and their 60 corrected queries) sampled from a public spelling-correction corpus across insert/delete/substitute/adjacent-swap types, with relevance assessments over MS MARCO’s 8.8M passages (average 63.52 assessed passages per query). Paper: CC BY-NC-ND 4.0; repository (`https://github.com/ielab/CharacterBERT-DR`): Apache-2.0; separate dataset licence within the repo not independently verified. It covers English web passage retrieval only, with no Persian, online-store support, colloquial, Finglish, or English-mix design. [RW16] Earlier/adjacent method papers on BERT retrieval with typos, dual-encoder misspellings, and multi-positive contrastive typo robustness also target English MS MARCO-style passage retrieval and do not provide a Persian benchmark. [RW26][RW27][RW28]

**Related Persian e-commerce typo work outside retrieval benchmarking.** The Microsoft AppSource spell-checker study addresses domain-specific typo tolerance for short online-marketplace product queries using synthetic data augmentation and an RNN, deployed in a production API. The abstract describes the method and deployment, not a public controlled benchmark; dataset size and licence are **[Unverified]** from the abstract. It targets spell correction/product-name matching, not embedding-retrieval degradation across five query variants. [RW22]

### 3.5 English-Persian RAG robustness under query perturbations (JAIDM 2026)

| Field | Detail |
|---|---|
| **Link** | Paper: <https://jad.shahroodut.ac.ir/article_3856.html>; PDF: <https://jad.shahroodut.ac.ir/article_3856_2c82e7655335c819817d1fe4055a0cdf.pdf>; DOI: `10.22044/jadm.2026.17608.2908`. Niloofar Ranjbar and Hamed Baghbani (Jam Technical Faculty, Persian Gulf University, Jam, Iran), *Journal of AI and Data Mining* (JAIDM), Shahrood University of Technology, Vol. 14, Issue 4, Oct 2026, pp. 533–541. [RW29] |
| **Size** | Corpus of 31,564 movie records; 120 clean queries built from 20 bilingual movies × 6 deterministic query types (Year, Director, EN→FA title, Year-constrained, Year+director, Cross-lingual fields); 720 aligned perturbations (6 per clean query) across 14 operational labels in four families. [RW29] |
| **Licence / availability** | Journal footer states JAD is licensed under CC BY 4.0. The paper's "Data and Code Availability" says the benchmark, evaluation code, prompts, scoring rules, retrieval outputs, generated answers, bootstrap summaries, and audit sheets "will be released upon acceptance", and that third-party corpus sources remain under their original licences. The actual public release location and benchmark licence were not verified on 2026-12-25 → **[Unverified]**. [RW29] |
| **How built** | Corpus merged from Persian Wikipedia/Wikidata-derived JSONL, an Iranian Movies Kaggle dataset, and The Movies Dataset, then cleaned/deduplicated into a unified schema. Perturbations are rule-based with row-by-row human review (fixed 39 unchanged perturbations, 1 bilingual title alignment, 36 associated perturbations, and 32 duplicated/operator-inconsistent realizations); no independent multi-annotator IAA is reported. The 14 labels and counts are: `arabic_script_confusion` 120, `spacing_variant` 51, `char_deletion` 61, `char_repetition` 80, `typing_transposition` 54, `homophone_spelling_confusion` 5, `homophone_or_typing_confusion` 20, `english_spacing_variant` 70, `english_char_deletion` 40, `english_transposition_or_repetition` 40, `english_punctuation_drop` 10, `question_variant` 100, `missing_qmark` 60, `punctuation_drop` 9. Systems: BM25, dense `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, character 3–5-gram TF-IDF, min-max normalized BM25+dense hybrid (α = 0.5 prespecified); top-1 deterministic extraction vs top-5 RAG with `Qwen/Qwen2-7B-Instruct`. [RW29] |
| **Reported findings** | Hybrid MRR@10 81.50 clean / 67.76 perturbed; BM25 60.65/50.21; dense 52.40/45.17; character n-gram 41.87/37.01. RAG accuracy 84.17%/72.08% vs top-1 extraction 75.83%/60.69%. Hybrid MRR@10 by family: query form 80.90, Persian script/spacing 75.49, Persian character noise 71.36, English-title noise 40.65 (hardest). Parent-clustered paired bootstrap with 10,000 resamples. [RW29] |
| **What it does not cover** | (a) Not Persian online-store customer support and not product/policy passages; (b) no five-way formal/colloquial/Finglish/typo/English-mix parallel design — the perturbations are surface corruptions of clean movie queries, not matched register/script realizations; (c) no colloquial Persian and no Finglish (Persian character-noise and spacing variants only); (d) movie domain only, with 20 movies/120 clean queries; (e) one dense encoder and one generator; (f) perturbations are synthetic/rule-based rather than natural customer queries; (g) no independent multi-annotator IAA. [RW29] |

## 4. Mixed-language, code-switching, and romanized retrieval

### 4.1 MiLQ — mixed-language queries for bilingual web search

| Field | Detail |
|---|---|
| **Link** | Paper: <https://arxiv.org/abs/2505.16631v2> (v2, 2025-10-19; EMNLP 2025 Main); dataset: ELRA-E0047 <https://catalogue.elra.info/en-us/repository/browse/ELRA-E0047/>; repository: <https://github.com/jonghwi-kim/milq> [RW13] |
| **Size** | Nine languages: English paired with Swahili, Somali, Finnish, German, French, Chinese, Persian, and Russian. The Persian slice has 45 query IDs and 90 title+description queries (Appendix A.1); mixed queries are supplied for both short title and longer description forms. The paper reports a rise in Persian Code-Mixing Index from 2.2 to 15.0 (title) and 0.1 to 5.6 (description). [RW13] |
| **Licence** | Paper: CC BY-NC-SA 4.0. Dataset: distributed through ELRA under the Evaluation Use – ELRA EVALUATION licence (free evaluation access; research use), ELRA ID E0047; repository declares no separate licence in the GitHub API check. [RW13] |
| **How built** | Bilingual annotators rewrote queries from CLEF 2000–2003 and NeuCLIR22 into mixed native-language + English queries, with a separate validation group; relevance comes from the original retrieval collections. Human evaluation judged accuracy, fluency, and realism. [RW13] |
| **What it does not cover** | Natural mixed-language queries in news/web retrieval, not Persian online-store support; Persian written in Latin-script Finglish is not the intervention; no deliberate typos, no controlled colloquial-vs-formal rewriting, and no five-way matched design. [RW13] |

### 4.2 CSR-L and CS-MTEB — code-switching IR benchmarks

| Field | Detail |
|---|---|
| **Link** | Paper: <https://arxiv.org/abs/2604.17632v1> (v1, 2026-04-19; arXiv comment: Finding of ACL 2026); repository: <https://github.com/paddler2022/Code-Switching-Information-Retrieval>; datasets: Hugging Face organisation <https://huggingface.co/UTokyo-Yokoya-Lab> [RW14] |
| **Size** | **CSR-L:** human-rewritten code-switched retrieval benchmark on four English datasets for Chinese/Japanese: Touché 2020 (49 queries, 303,732 docs), HumanEval (158/158), TRECCOVID (50, 171,332 docs), and FollowIR (198 queries, 98,312 docs), with Japanese results in the appendix. **CS-MTEB:** LLM-assisted code-switched variants over 11 tasks in the paper (13 tasks in the current repository README) across nine language pairs with English: Chinese, Japanese, German, Spanish, Korean, French, Italian, Portuguese, Dutch. [RW14] |
| **Licence** | Paper: arXiv perpetual non-exclusive licence. Code repository: Apache-2.0. Hugging Face dataset cards checked (`UTokyo-Yokoya-Lab/*-CSR-L`, `*_CS-MTEB`) returned no licence metadata via the API on 2026-12-25; dataset-level licence terms are **unverified**. [RW14] |
| **How built** | CSR-L queries were rewritten by three native-Chinese authors with a second-annotator validation pass. CS-MTEB variants were generated with an LLM (MiMo-V2-Flash) with a manual check of 50 queries. Evaluates BM25, bi-encoders, cross-encoders, and vocabulary expansion; reports systematic code-switching degradation across model families. [RW14] |
| **What it does not cover** | No Persian; no online-store/support; no Latin-script Finglish (Persian is not one of the languages); no controlled typo or colloquial Persian variants; not a same-need five-way design. [RW14] |

### 4.3 CMR-IR — romanized code-mixed queries in Tamil, Telugu, and Hindi

| Field | Detail |
|---|---|
| **Link** | Paper: <https://arxiv.org/abs/2612.23682v1> (Srinivasa Sai Chava; v1, 2026-12-15; 7 pages; cs.CL; non-archival FrontierIR@AAAI-27 workshop paper) [RW15] |
| **Size** | 421 information needs in Tamil, Telugu, and Hindi; each need has three query conditions — native script, romanized code-mixed, and English — over one shared native-script corpus. Corpora mix IndicQA gold passages with 50,000 sampled Wikipedia/MIRACL distractors per language; chunks are 900 characters with 150-character overlap. [RW15] |
| **Licence** | Paper: arXiv perpetual non-exclusive licence. The paper says the testbed and sensitivity ratio are released, but the release location and testbed licence were not specified in the paper text checked; **release/licence [Unverified]**. [RW15] |
| **How built** | Romanized forms were produced automatically and fully checked by one native speaker per language (406/421 perfect, 15 corrected, 96.4% agreement with the automatic pass); native and English forms came from IndicQA/translation. Evaluates BM25, mE5-base, mE5-large, and BGE-M3. Against the strongest retriever, English exceeds romanized queries by +0.1426 nDCG@10; BGE-M3 nDCG@10 changes from 0.665 native to 0.427 romanized and 0.570 English, and BM25 from 0.320 to 0.007 romanized. Rank fusion (RRF over romanized, transliterated, and LLM-English views) closes 34.4% of the romanized gap. A character-noise curve shows native-script retrieval keeps 90% of native nDCG@10 only up to CER = 0.042 and 80% up to 0.093, with romanization costing about as much as corrupting the native query at CER = 0.159. [RW15] |
| **What it does not cover** | Not Persian and not online-store/support; no colloquial-vs-formal axis; no typo variant; Finglish transliteration convention is not studied; only one romanized spelling per need, one generator, one annotator per language (no inter-annotator agreement), only romanized queries were human-validated, romanization is semi-automatic, and version skew between retrieval and generation/NLI subsets are explicitly reported as limitations. [RW15] |
| **Verification (2026-12-25)** | Re-checked live against arXiv:2612.23682v1 (abstract, HTML, and PDF metadata): title, author, submission date, 421 queries, 96.4% validation agreement, four retrievers, and 34.4% RRF gap closure match this entry; mE5-large, RRF, and character-noise findings were added from the live paper. [RW15] |

## 5. General embedding-retrieval robustness frameworks

These frameworks test robustness across models/datasets, but none is a Persian online-store support benchmark with the five matched query variants.

| Resource | Link | Size / scope | Licence | How built | What it does not cover |
|---|---|---|---|---|---|
| **HTEB** (Harder Text Embedding Benchmark) | <https://arxiv.org/abs/2605.28190v2> [RW23] | 16 open-weight embedding models; 32 datasets; 42 languages; 4,800 individual human ratings on an English subsample; axes: lexical/stylistic, length, language [RW23] | **[Unverified]** — code availability stated, licence not captured from the checked page [RW23] | Dynamic evaluation that stochastically transforms inputs at evaluation time with an LLM; supplements with Spanish-source and STS-B pair-label studies. [RW23] | Generic multilingual robustness, not a matched five-way Persian support benchmark; no evidence of a Persian e-commerce/support slice in the checked abstract; does not separate formal/colloquial/Finglish/typo/English-mix as five realizations of the same need. [RW23] |
| **Multilingual ranking robustness meta-study** | <https://arxiv.org/abs/2605.31142v1> [RW24] | In-depth analysis of five languages (English, French, German, Hindi, Spanish) across nine tasks; additional results for ~230 languages [RW24] | **[Unverified]** — not captured from the checked page [RW24] | Sensitivity analysis of MTEB rankings under dataset-composition and aggregation-scheme changes using multiple multi-criteria decision-making schemes. [RW24] | Studies ranking-method and dataset-composition robustness, not query-surface noise; not a dataset; Persian is not among the five in-depth languages (at most among aggregate additional-language results). [RW24] |
| **SQuTR** (spoken query to text retrieval under acoustic noise) | <https://arxiv.org/abs/2602.12783v3> [RW25] | 37,317 unique queries from six English/Chinese text-retrieval datasets; 200 speaker voice profiles; 17 real-world noise categories under controlled SNR [RW25] | **[Unverified]** — not captured from the checked page [RW25] | Aggregates text queries, synthesises speech with speaker profiles, mixes environmental noise, and evaluates cascaded/end-to-end retrieval systems. [RW25] | Acoustic/speech noise in English and Chinese; not Persian text variants, not online-store support, no Finglish/typo/colloquial design. [RW25] |

## 6. Coverage synthesis

Legend: **●** = explicitly documented as a first-class part of the resource; **◐** = partial/adjacent only (not a matched or sufficiently scoped instance); **—** = not found/documented in the sources checked. This matrix is our synthesis of the cited entries, not a claim from any single paper.

| Resource | Persian | Online-store support retrieval | Same need matched across variants | Formal | Colloquial | Finglish | Typo | English-mix |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **FaMTEB** [RW1][RW3] | ● | — | — | ● | ◐ | — | ◐ | — |
| **Hakim** (training/model, not benchmark) [RW4][RW5] | ● | — | — | ◐ | ◐ | — | ◐ | — |
| **Yalda-Embedding** (model, not benchmark) [RW6][RW7] | ● | — | — | ● | — | — | — | — |
| **ganjeh** [RW9][RW10] | ● | — | ◐ | ◐ | ● small (17) | ● small (18; 90 with optional) | ● small (15) | — (all-English guard only) |
| **Persian e-commerce dialogues** [RW11] | ● | ◐ product search only | — | ◐ | — | — | — | — |
| **MegaChat** [RW12] | ● | ◐ sales Q&A only | — | ◐ | — | — | — | — |
| **Finglish-to-Persian corpus** [RW17] | ● | — | — | — | — | ● transliteration pairs only | — | — |
| **MiLQ** [RW13] | ● | — | ◐ native vs mixed forms | ◐ | — | — | — | ● (45 Persian IDs / 90 query forms) |
| **CSR-L / CS-MTEB** [RW14] | — | — | ◐ original vs code-switched | ◐ | — | — | — | ● (non-Persian languages) |
| **CMR-IR** [RW15] | — | — | ◐ 3 of 5 conditions | ◐ | — | — | — | ◐ English condition, not mixed |
| **Ranjbar & Baghbani (JAIDM 2026)** [RW29] | ● (English-Persian) | — | ◐ clean + 6 perturbations (not five-way) | ● clean anchors | — | — | ◐ character/spacing noise only | — (English-title noise, not code-mixing) |
| **DL-typo / CharacterBERT-DR** [RW16] | — | — | — | ◐ | — | — | ● (English, 60 real queries) | — |
| **HTEB / meta-study / SQuTR** [RW23][RW24][RW25] | — / ◐ / — | — | — | — | — | — | — | — |

**Interpretation of the synthesis.**

1. **Persian formal retrieval is well covered** by FaMTEB and related models, so a new benchmark should not duplicate FaMTEB's broad task suite; it should add the missing controlled robustness dimension. [RW1][RW2]
2. **Persian surface-noise coverage exists only in adjacent fragments**: ganjeh for colloquial/typo/Finglish on personal notes, FaMTEB's `Query2Query` and synthetic chatbot data for noisy/informal fragments, Persian transliteration/correction corpora for Finglish/typos, and Ranjbar & Baghbani's English-Persian movie-domain perturbation benchmark for character/spacing/English-title noise. None is a matched five-way online-store support benchmark. [RW3][RW10][RW17][RW18][RW19][RW29]
3. **Mixed-English retrieval is measured in MiLQ and code-switching papers**, but Persian online-store support and Finglish are outside their scope. [RW13][RW14]
4. **The controlled parallel design is methodologically closest to CMR-IR, MiLQ, and Ranjbar & Baghbani's aligned clean/perturbed design**, but none covers the Persian five-way combination. [RW13][RW15][RW29]

## 7. What is new here (working claim for review, not final prose)

Subject to reviewer approval, the intended contribution is the first public benchmark that: (i) uses Persian online-store customer-support needs and product/policy passages; (ii) represents every need in five matched realizations (formal, colloquial, Finglish, typo, English-mix); (iii) evaluates embedding retrieval with Recall@1, Recall@5, MRR, and per-variant degradation from formal and from each variant's declared source form (formal; colloquial for Finglish); and (iv) documents qrels, annotation/validation, and leakage controls. The review of the sources above found no existing resource that already does this, but the search was bounded as described in Section 1, so the claim should be phrased as "no examined existing work" in any external write-up. The closest new precedent, Ranjbar & Baghbani's English-Persian movie-domain perturbation benchmark [RW29], aligns clean and perturbed queries but is not online-store support and does not cover colloquial, Finglish, or English-mixed realizations.

## 8. Sources

All URLs were accessed on 2026-12-25.

- **[RW1]** FaMTEB: Massive Text Embedding Benchmark in Persian Language, arXiv:2502.11571v2. <https://arxiv.org/abs/2502.11571v2>
- **[RW2]** FaMTEB, Findings of EMNLP 2025 record. <https://aclanthology.org/2025.findings-emnlp.614/>
- **[RW3]** FaMTEB / MCINext Hugging Face organisation and retrieval dataset cards, e.g. <https://huggingface.co/MCINext>, <https://huggingface.co/datasets/MCINext/synthetic-persian-qa-retrieval>, <https://huggingface.co/datasets/MCINext/persian-web-document-retrieval>, <https://huggingface.co/datasets/MCINext/msmarco-fa> (Hugging Face API metadata checked; licence fields empty).
- **[RW4]** Hakim: Farsi Text Embedding Model, arXiv:2505.08435v3. <https://arxiv.org/abs/2505.08435v3>
- **[RW5]** Hakim model card, MCINext. <https://huggingface.co/MCINext/Hakim>
- **[RW6]** Yalda-Embedding: Open Development of a Competitive Persian Retrieval Model, arXiv:2610.32933v1. <https://arxiv.org/abs/2610.32933>
- **[RW7]** Yalda-Embedding model card. <https://huggingface.co/Yaldat/Yalda-Embedding>
- **[RW8]** Yalda-Embedding code repository. <https://github.com/yaldat/yalda-embedding>
- **[RW9]** ganjeh repository and MIT licence. <https://github.com/Abolfazlrwm/ganjeh>
- **[RW10]** ganjeh frozen benchmark documentation, pinned commit `b8380bc05c260edd172d966e84badd7a9d0ef85e`. <https://github.com/Abolfazlrwm/ganjeh/blob/b8380bc05c260edd172d966e84badd7a9d0ef85e/eval/README.md>
- **[RW11]** Automatic Construction of Persian E-Commerce Dialogue Datasets for Conversational Product Search, arXiv:2611.29356v1; repository. <https://arxiv.org/abs/2611.29356> and <https://github.com/farinfr/persian-cps-dialogues>
- **[RW12]** MegaChat: A Synthetic Persian Q&A Dataset for High-Quality Sales Chatbot Evaluation, arXiv:2511.23397v1; repository. <https://arxiv.org/abs/2511.23397> and <https://github.com/MegaChat-Tech/MegaChat-DataSet>
- **[RW13]** MiLQ: Benchmarking IR Models for Bilingual Web Search with Mixed Language Queries, arXiv:2505.16631v2; ELRA-E0047; repository. <https://arxiv.org/abs/2505.16631> , <https://catalogue.elra.info/en-us/repository/browse/ELRA-E0047/> , <https://github.com/jonghwi-kim/milq>
- **[RW14]** Code-Switching Information Retrieval: Benchmarks, Analysis, and the Limits of Current Retrievers, arXiv:2604.17632v1; repository; Hugging Face organisation. <https://arxiv.org/abs/2604.17632> , <https://github.com/paddler2022/Code-Switching-Information-Retrieval> , <https://huggingface.co/UTokyo-Yokoya-Lab>
- **[RW15]** Faithful but Wrong: Romanized Code-Mixed Queries Break Retrieval While Faithfulness Metrics Barely Move, arXiv:2612.23682v1. <https://arxiv.org/abs/2612.23682>
- **[RW16]** CharacterBERT and Self-Teaching for Improving the Robustness of Dense Retrievers on Queries with Typos, arXiv:2204.00716v2; repository. <https://arxiv.org/abs/2204.00716> and <https://github.com/ielab/CharacterBERT-DR>
- **[RW17]** Finglish to Persian Large Dataset, Hugging Face. <https://huggingface.co/datasets/Arshia82sbn/Finglish-To-Persian-Dataset-Large>
- **[RW18]** Persian Typographical Error Type Detection Using Deep Neural Networks on Algorithmically-Generated Misspellings (FarsTypo), arXiv:2305.11731v5. <https://arxiv.org/abs/2305.11731>
- **[RW19]** A Comprehensive Approach to Misspelling Correction with BERT and Levenshtein Distance, arXiv:2407.17383v1. <https://arxiv.org/abs/2407.17383>
- **[RW20]** Developing an Informal-Formal Persian Corpus, arXiv:2308.05336v1. <https://arxiv.org/abs/2308.05336>
- **[RW21]** LSCP: Enhanced Large Scale Colloquial Persian Language Understanding, arXiv:2003.06499v1. <https://arxiv.org/abs/2003.06499>
- **[RW22]** Domain specificity and data efficiency in typo tolerant spell checkers: the case of search in online marketplaces, arXiv:2308.01976v1. <https://arxiv.org/abs/2308.01976>
- **[RW23]** The Harder Text Embedding Benchmark (HTEB): Beyond One-dimensional Static Robustness, arXiv:2605.28190v2. <https://arxiv.org/abs/2605.28190>
- **[RW24]** On the Robustness of Multilingual Text Embedding Rankings Across Learning Tasks, Languages, and Benchmark Datasets, arXiv:2605.31142v1. <https://arxiv.org/abs/2605.31142>
- **[RW25]** SQuTR: A Robustness Benchmark for Spoken Query to Text Retrieval under Acoustic Noise, arXiv:2602.12783v3. <https://arxiv.org/abs/2602.12783>
- **[RW26]** Dealing with Typos for BERT-based Passage Retrieval and Ranking, arXiv:2108.12139v2. <https://arxiv.org/abs/2108.12139>
- **[RW27]** Analysing the Robustness of Dual Encoders for Dense Retrieval Against Misspellings, arXiv:2205.02303v1. <https://arxiv.org/abs/2205.02303>
- **[RW28]** Improving the Robustness of Dense Retrievers Against Typos via Multi-Positive Contrastive Learning, arXiv:2403.10939v1. <https://arxiv.org/abs/2403.10939>
- **[RW29]** Robust Multilingual RAG under Query Perturbations: An English-Persian Benchmark, Niloofar Ranjbar and Hamed Baghbani, *Journal of AI and Data Mining* (JAIDM), Shahrood University of Technology, Vol. 14, Issue 4, Oct 2026, pp. 533–541, DOI `10.22044/jadm.2026.17608.2908`. <https://jad.shahroodut.ac.ir/article_3856.html> (PDF: <https://jad.shahroodut.ac.ir/article_3856_2c82e7655335c819817d1fe4055a0cdf.pdf>)
