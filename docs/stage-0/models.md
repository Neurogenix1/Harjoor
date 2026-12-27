# Candidate baselines: BM25 and embedding models

**Stage:** 0 (research and definition)  
**Access date for every source:** 2026-12-25  
**Status:** Draft for review. No model weights were downloaded, loaded, or runtime-tested in Stage 0. Every 8 GB VRAM statement below is an `[Unverified estimate]`, not a measured result.

## 1. Bottom line

This document shortlists runnable baselines for a first, single-GPU (8 GB VRAM) evaluation track and records exact identifiers, licences, checkpoint sizes, and input-format requirements. The candidates are a **sparse lexical baseline (BM25)** plus **open-weight Persian-specialised and multilingual embedding models** that have a public checkpoint on Hugging Face at the checked revision. [M1]–[M20]

**Proposed shortlist for reviewer approval — not a final benchmark decision:**

| Tier | Candidates | Reason for the tier |
|---|---|---|
| **Core sparse baseline** | BM25, implemented with Apache Lucene 9.12 `BM25Similarity` and `PersianAnalyzer` (plus a simple whitespace/character-level baseline if approved) | Non-neural reference; exposes how much surface robustness comes from lexical normalisation/stemming alone. [M1][M2][M3] |
| **Core Persian-specialised dense** | `Yaldat/Yalda-Embedding`, `Qwen/Qwen3-Embedding-0.6B` (base model), `codefuse-ai/F2LLM-v2-0.6B`, `Dibachain/Diba-Embed` (pending prompt clarification), `PartAI/Tooka-SBERT` (V1) | Public, runnable Persian-capable checkpoints; includes a fine-tuned Persian retrieval model and a licence-clean earlier-generation Persian model. [M4][M5][M6][M7][M15] |
| **Core multilingual dense** | `BAAI/bge-m3`, `intfloat/multilingual-e5-small`, `intfloat/multilingual-e5-base`, `intfloat/multilingual-e5-large`, `Alibaba-NLP/gte-multilingual-base` | Widely used multilingual baselines; E5-small/base/large give a size ladder, and BGE-M3/GTE add long-context and strong multilingual baselines. [M8][M9][M10][M11][M14] |
| **Legacy/controlled comparison** | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | Small, fast, and used in prior Persian comparisons, but its configured 128-token limit makes it truncation-sensitive; include only if its known cap is acceptable. [M12] |
| **Conditional** | `PartAI/Tooka-SBERT-V2-Large`, `PartAI/Tooka-SBERT-V2-Small`; `jinaai/jina-embeddings-v3`; `heydariAI/persian-embeddings`; `SimWalther/Yalda-Embedding-GGUF` | Tooka V2 has **no licence metadata**; Jina is **CC BY-NC 4.0** (non-commercial); heydariAI has a checkpoint/base-model provenance discrepancy and weak reported Persian scores; the GGUF file is an unofficial conversion for CPU sanity checks only. [M13][M16][M17][M18][M19] |
| **Excluded from runnable baseline table** | `MCINext/Hakim`; larger models such as `Qwen/Qwen3-Embedding-4B`/`8B` and `F2LLM-v2-1.7B`/`4B`/`8B`/`14B` | Hakim weights are closed and its API is discontinued; the larger variants are excluded from an 8 GB, small-batch track on an `[Unverified estimate]` that their weights plus activations will not fit. [M5][M6][M20] |

The final shortlist, and whether "core" is mandatory, remain open decisions in `open-questions.md`.

## 2. How the metadata was checked

- Exact model IDs, current Hub revisions (`sha`), licences, file lists, parameter counts, and tensor dtypes were read from the Hugging Face model API on 2026-12-25. [M4]–[M19]
- Saved `config.json`, `config_sentence_transformers.json`, `sentence_bert_config.json`, and `1_Pooling/config.json` were read from each repository to check sequence length, pooling, prompts, and default prompt behaviour. [M4]–[M18]
- Weight-file byte sizes were checked from the Hub file metadata on 2026-12-25. [M4]–[M19]
- **No weights were downloaded, no model was executed, and no GPU memory was measured.** The byte sizes and `[Unverified estimate]` labels below are inputs for Stage 1, not runtime evidence.
- Revision identifiers shown are the first 12 characters of the Hub commit SHA observed on 2026-12-25; pin the full SHA in the run manifest. [M4]–[M20]

**General 8 GB caveat.** Weight-file size is only a lower bound on VRAM use. Peak memory also depends on batch size, sequence length, dtype, attention implementation, whether gradients are enabled, CUDA/framework overhead, and output buffer size. None of these was measured in Stage 0. The `[Unverified estimate]` column therefore says "likely" or "very likely" only as a screening judgement from public file sizes; it is not a feasibility guarantee.

## 3. Dense and sparse candidate overview

### 3.1 Persian-focused and base-model candidates

| Exact model ID | Observed Hub revision | Params (from Hub metadata) / dim / layers | Max input length (source) | Main weight file | Licence | 8 GB VRAM, single-query/small-batch (screening only) | Source |
|---|---:|---|---|---|---|---|---|
| `Yaldat/Yalda-Embedding` | `998d17108539` | 595,776,512 / 1024 / 28 | Card trains, evaluates, and truncates at 512 tokens; backbone config allows longer positions but card does not establish longer retrieval quality | FP32 `model.safetensors`, 2,383,139,448 B | Apache-2.0 | `[Unverified estimate]` Likely fits at a 512-token cap (2.38 GB FP32 weights plus activations); not assessed at longer lengths | [M4] |
| `Qwen/Qwen3-Embedding-0.6B` | `97b0c614be4d` | 595,776,512 / 1024 (MRL 32–1024) / 28 | Card gives 32k context and the usage examples set `max_length = 8192`; config max positions = 32,768 | BF16 `model.safetensors`, 1,191,586,416 B | Apache-2.0 | `[Unverified estimate]` Likely fits at 512–1024 tokens with BF16 weights (1.19 GB); no claim for long-context use | [M5] |
| `codefuse-ai/F2LLM-v2-0.6B` | `8786315a8711` | 596,049,920 / 1024 (MRL down to 8) / 28 | Config max positions = 40,960; no specific retrieval cap is stated in the card | BF16 `model.safetensors`, 1,192,133,208 B | Apache-2.0 | `[Unverified estimate]` Likely fits at 512–1024 tokens with BF16 weights (1.19 GB) | [M6] |
| `Dibachain/Diba-Embed` | `9fe78de42f42` | 595,776,512 / 1024 (MRL to 32) / 28 | Card max input length = 32,768 tokens; its Transformers example sets `max_length=512` | BF16 `model.safetensors`, 1,191,586,416 B | Apache-2.0 | `[Unverified estimate]` Likely fits at 512 tokens with BF16 weights (1.19 GB); custom code adds its own memory/loading risk | [M7] |
| `PartAI/Tooka-SBERT` (V1) | `648c3a0a31fe` | 353,039,360 / 1024 / 24 | 512 tokens | FP32 `model.safetensors`, 1,412,202,368 B | Apache-2.0 | `[Unverified estimate]` Likely fits at 512 tokens (1.41 GB FP32 weights plus activations) | [M15] |
| `PartAI/Tooka-SBERT-V2-Large` | `b59682efa961` | 353,039,360 / 1024 / 24 | 512 tokens | FP32 `model.safetensors`, 1,412,202,368 B | **None declared** (`license` empty in Hub metadata); **[Unverified]** | `[Unverified estimate]` Likely fits at 512 tokens | [M16] |
| `PartAI/Tooka-SBERT-V2-Small` | `8bbed87e3666` | 122,905,344 / 768 / 12 | 512 tokens | FP32 `model.safetensors`, 491,643,752 B | **None declared** (`license` empty in Hub metadata); **[Unverified]** | `[Unverified estimate]` Fits at 512 tokens with ample headroom | [M17] |
| `heydariAI/persian-embeddings` | `9fca7a604531` | 559,890,432 / 1024 / 24 | Config max positions = 514 | FP32 `model.safetensors`, 2,239,607,176 B | Apache-2.0 | `[Unverified estimate]` Likely fits at 512 tokens (2.24 GB FP32 weights plus activations) | [M18] |

### 3.2 Multilingual candidates and optional conversion

| Exact model ID | Observed Hub revision | Params (from Hub metadata) / dim / layers | Max input length (source) | Main weight file | Licence | 8 GB VRAM, single-query/small-batch (screening only) | Source |
|---|---:|---|---|---|---|---|---|
| `BAAI/bge-m3` | `5617a9f61b02` | Hub API exposes no safetensors parameter total; config: 24 layers, hidden 1024, XLM-RoBERTa architecture | Card: 8,192 tokens | PyTorch `.bin`, 2,271,145,830 B (no safetensors metadata exposed) | MIT | `[Unverified estimate]` Likely fits at 512–1024 tokens; not assessed at 8,192 | [M8] |
| `intfloat/multilingual-e5-small` | `614241f622f5` | 117,654,272 / 384 / 12 | 512 tokens | FP32 `model.safetensors`, 470,641,600 B | MIT | `[Unverified estimate]` Very likely fits (0.47 GB weights) | [M9] |
| `intfloat/multilingual-e5-base` | `d12875059715` | 278,044,162 / 768 / 12 | 512 tokens | FP32 `model.safetensors`, 1,112,201,288 B | MIT | `[Unverified estimate]` Very likely fits (1.11 GB weights) | [M10] |
| `intfloat/multilingual-e5-large` | `3d7cfbdacd47` | 559,890,946 / 1024 / 24 | 512 tokens | FP32 `model.safetensors`, 2,239,611,368 B | MIT | `[Unverified estimate]` Likely fits at 512 tokens (2.24 GB weights plus activations) | [M11] |
| `Alibaba-NLP/gte-multilingual-base` | `6dde5e2ebcac` | 305,369,089 / 768 / 12 | Card: 8,192 tokens | FP16 `model.safetensors`, 610,753,338 B | Apache-2.0 | `[Unverified estimate]` Very likely fits at 512–1024 tokens (0.61 GB weights); not assessed at 8,192 | [M14] |
| `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | `e8f8c211226b` | 117,654,272 / 384 / 12 | **128 tokens** (`sentence_bert_config.json`) | FP32 `model.safetensors`, 470,641,600 B | Apache-2.0 | `[Unverified estimate]` Very likely fits (0.47 GB weights); the 128-token cap is the main limitation | [M12] |
| `jinaai/jina-embeddings-v3` | `ab036b023d30` | 572,310,396 / 1024 (MRL 32–1024) / 24 | Card: 8,192 tokens with RoPE | BF16 `model.safetensors`, 1,144,685,320 B | **CC BY-NC 4.0** (non-commercial) | `[Unverified estimate]` Likely fits at 512–1024 tokens with BF16 weights (1.14 GB); requires `trust_remote_code=True` | [M13] |
| `SimWalther/Yalda-Embedding-GGUF` (unofficial, optional CPU sanity check only) | `3a6b37da1df6` | Community GGUF conversion of Yalda; no safetensors parameter metadata | Not stated for this conversion | F32 `Yalda-Embedding-F32.gguf`, 2,389,051,168 B (no quantised file listed) | Apache-2.0 (Hub metadata) | `[Unverified estimate]` CPU-only optional check; not a substitute for the official Yalda checkpoint and not recommended as a primary GPU baseline | [M19] |

### 3.3 BM25 reference (sparse, non-neural)

| Candidate | Components | Default scoring / analysis | Required query/passage prefixes | Licence | Hardware |
|---|---|---|---|---|---|
| BM25 (Lucene reference) | Apache Lucene 9.12 `BM25Similarity` + `PersianAnalyzer` [M1][M2] | `BM25Similarity()` defaults: `k1 = 1.2`, `b = 0.75`, `discountOverlaps = true` [M1]. `PersianAnalyzer` replaces zero-width non-joiner with an ordinary space via `PersianCharFilter`, standardises Persian variant letter forms, and applies lower-casing, decimal-digit, Arabic-normalisation, Persian-normalisation, and Persian-stopword filtering as documented. [M2] | None | Apache-2.0 [M3] | CPU only; no GPU/VRAM requirement, so the 8 GB question does not apply |

**Caveat for the "raw" primary track.** BM25 cannot index raw surface strings without some analyser: Lucene's `PersianAnalyzer` performs character/orthographic normalisation and stopword removal as part of its defaults. [M2] Therefore "no external normalisation" means no benchmark- or system-level repair/normalisation **before** the declared BM25 analyser; the analyser itself is part of the sparse system and must be declared. Whether the primary BM25 baseline uses Lucene `PersianAnalyzer`, a simple whitespace/punctuation analyser, or both as separate reported rows remains open.

## 4. Exact input formatting and prompts

This table is the operational reference. **"Raw"** means the query or passage text is passed unchanged apart from whatever the model tokenizer/encoder does internally; **"no prefix"** means the model card documents no query/passage instruction. [M1]–[M18]

| Model | Query-side input | Document/passage-side input | How to apply / control | Notes and unresolved ambiguities | Source |
|---|---|---|---|---|---|
| **BM25 (Lucene)** | Unmodified query text through declared analyser | Title/body text through the same declared analyser (field weights/body indexing to be decided) | Declare analyser, `k1`, `b`, title/body indexing, stopword policy, tokenisation | Lucene `PersianAnalyzer` itself normalises ZWNJ, Persian variant forms, digits and stopwords; this is not a "raw codepoint" baseline. [M2] | [M1][M2] |
| `Yaldat/Yalda-Embedding` | Add saved query prompt by selecting `prompt_name="query"` (no default prompt exists). Exact prompt string: `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:` **(no trailing space)**, then query text. | Raw passage with no instruction; saved `document` prompt is `""`. | Sentence Transformers card sets `padding_side = "left"` and `max_seq_length = 512`; `normalize_embeddings=True`; cosine similarity. | Must explicitly request `prompt_name="query"`; otherwise no query prompt is applied. Query text follows `Query:` directly when the saved prompt is prepended. Longer-context retrieval quality is not evaluated in the card. | [M4] |
| `Qwen/Qwen3-Embedding-0.6B` | Saved query prompt is identical to Yalda's: `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:` **(no trailing space)**, then query text. | Raw passages with no instruction; saved `document` prompt is `""`. | Prefer `prompt_name="query"` (config) or the official helper `f'Instruct: {task_description}\nQuery:{query}'`; do not add a trailing space unless protocol fixes it. | **Whitespace discrepancy:** the card's Python helper has `Query:{query}` (no space) and the saved prompt has no trailing space, while the card's curl example shows `\nQuery: What...` with a space. [M5] The card also says not using an instruction can reduce retrieval by roughly 1–5% and recommends task/language-specific English instructions. [M5] **One exact prompt must be frozen for all five variants.** | [M5] |
| `codefuse-ai/F2LLM-v2-0.6B` | Saved query prompt `prompt_name="query"`: `Instruct: Given a question, retrieve passages that can help answer the question.\nQuery: ` **(trailing space)**, then query text. `encode_query` uses this. | Raw documents; do not prepend the prompt; saved `document` prompt is `""`. | Use `encode_query` / `prompt_name="query"` for queries and `encode_document`/raw encoding for documents; cosine similarity. | Query-only prompt is the documented retrieval/reranking convention. 60M-pair composite training data and 200+ languages are claimed; Persian (`fa`) is in the card language list. | [M6] |
| `Dibachain/Diba-Embed` | **Unresolved prompt conflict.** Saved `query` prompt via `prompt_name="query"`: `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:` **(no trailing space)**, then query text. | Raw documents, no instruction. | Card's Sentence Transformers example uses `prompt_name="query"`; card's Transformers example instead prepends `Instruct: Given a query, retrieve passages that answer it\nQuery: {t}`. Must load with `trust_remote_code=True`. | **Blocking discrepancy:** the two documented query prompts differ. Do not run Diba as a headline baseline until one cascade is chosen and recorded (open question). Card warns that quality is strongest on general/formal Persian and that noisy/specialised text may need domain adaptation. | [M7] |
| `PartAI/Tooka-SBERT` (V1) | No prompt/prefix documented; raw query. | No prompt/prefix documented; raw passage. | Use the card's Sentence Transformers encode call; cosine similarity. | The card carries a warning pointing to V2; V1's licence is Apache-2.0 and V1 is listed as a prior Persian comparison baseline. [M15] | [M15] |
| `PartAI/Tooka-SBERT-V2-Large` and `-Small` | **Manual query prefix** `"سوال: "` **(trailing space)**, then query. | **Manual document prefix** `"متن: "` **(trailing space)**, then document. | Card documents the prefixes for retrieval and reranking; `config_sentence_transformers.json` has `prompts: {}`, so prefixes are not automatic and must be applied consistently on both sides. | **Licence is unverified / not declared** in Hub metadata; do not include in a redistributable/public baseline set without clarification. [M16][M17] | [M16][M17] |
| `heydariAI/persian-embeddings` | No prompt/prefix documented; raw query. | No prompt/prefix documented; raw passage. | Card's Sentence Transformers usage or Transformers usage with mean pooling; cosine similarity. | Card frontmatter claims base `FacebookAI/xlm-roberta-base`, which conflicts with the checkpoint's 24-layer, ~560M-parameter XLM-R architecture; base-model provenance is **[Unverified]**. Optional legacy baseline only. | [M18] |
| `BAAI/bge-m3` | No query instruction/prefix required; raw query. | Raw passage. | Card says "no longer requires adding instructions to the queries"; dense cosine retrieval; supports dense/sparse/multi-vector modes but this table's baseline is dense unless another mode is approved. | Long input (8,192 tokens) is documented, but 8 GB behaviour at that length was not assessed here. | [M8] |
| `intfloat/multilingual-e5-small`, `-base`, `-large` | **Required prefix** `"query: "` **(trailing space)**, then query. | **Required prefix** `"passage: "` **(trailing space)**, then passage. | Card explicitly requires the prefixes "even for non-English texts" and states performance degrades otherwise. [M9][M10][M11] | Same formatting for all three sizes; max 512 tokens. | [M9][M10][M11] |
| `Alibaba-NLP/gte-multilingual-base` | No prompt/prefix documented; raw query. | No prompt/prefix documented; raw passage. | CLS pooling (token 0), L2 normalise, cosine similarity; card's example uses `max_length=8192` but the protocol may cap it. | Card notes native `transformers>=5.18.0` works without custom code; older versions should pin `revision="9bbca17"` with `trust_remote_code=True`. [M14] Record the exact revision/loader path used. | [M14] |
| `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | No prompt/prefix documented; raw query. | No prompt/prefix documented; raw passage. | Mean pooling per card/pooling config; cosine similarity. | Configured max sequence length is **128** (`sentence_bert_config.json`), much shorter than the 512-token models; truncation may dominate results. | [M12] |
| `jinaai/jina-embeddings-v3` | Task `retrieval.query`, with saved prompt `"Represent the query for retrieving evidence documents: "` **(trailing space)**, then query. | Task `retrieval.passage`, with saved prompt `"Represent the document for retrieval: "` **(trailing space)**, then passage. | Load with `trust_remote_code=True`; pass matching task/prompt names. [M13] | Card says the foundation supports 100 languages but tuning focused on 30 listed languages that **do not include Persian** (the card frontmatter lists `fa`, so the support status is inconsistent). Licence is CC BY-NC 4.0; non-commercial use only. [M13] | [M13] |
| `SimWalther/Yalda-Embedding-GGUF` | Depends on the conversion/llama.cpp/project implementation; not specified for this benchmark | Same | Optional CPU sanity check only | Unofficial community conversion, F32 only, no quantised file in the repo; do not mix its scores with the official Yalda baseline. | [M19] |

### 4.1 Exact-whitespace ledger

These strings differ only by invisible trailing spaces; the benchmark harness should store them as escaped literals and compare byte-for-byte against each model's saved config/card.

| Model | Literal query prompt (JSON-escaped) | Trailing space? | Literal document prompt |
|---|---|---|---|
| Yalda | `"Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"` | No | `""` |
| Qwen3-Embedding-0.6B | `"Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"` | No | `""` |
| F2LLM-v2-0.6B | `"Instruct: Given a question, retrieve passages that can help answer the question.\nQuery: "` | **Yes** | `""` |
| Diba (saved config cascade) | `"Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"` | No | `""` |
| Diba (Transformers snippet) | `"Instruct: Given a query, retrieve passages that answer it\nQuery: "` + text | **Yes** after colon | none |
| E5 (all sizes) | `"query: "` + text | **Yes** | `"passage: "` + text |
| Tooka V2 (both sizes) | `"سوال: "` + text | **Yes** | `"متن: "` + text |
| Jina v3 (query) | `"Represent the query for retrieving evidence documents: "` + text | **Yes** | `"Represent the document for retrieval: "` + text |
| BGE-M3, GTE, MiniLM, heydariAI, Tooka V1 | none | — | none |

The prompt strings and prefix conventions above come from the saved `config_sentence_transformers.json` files and/or model cards cited in the source column of Section 4. [M4]–[M18] The "trailing space" facts for Tooka V2, E5, Jina, and F2LLM are also visible in the quoted card/config strings in those sources. [M6][M9][M10][M11][M13][M16][M17]

## 5. Model notes, limitations, and contamination-relevant provenance

All items in this section are descriptive facts from the cited cards/configs, followed where indicated by our assessment. No model's score on this benchmark has been measured.

### 5.1 Persian-focused models

- **Yalda-Embedding.** Fine-tuned from `Qwen/Qwen3-Embedding-0.6B` on 1,035,981 Persian query–positive-document pairs from 13 retrieval resources, with relational distillation from `F2LLM-v2-8B`; its card reports 0.5488 mean across eight FaMTEB retrieval tasks, compared with 0.4713 for the Qwen3-Embedding-0.6B initialisation and 0.5063 for F2LLM-v2-0.6B. [M4] The card says source training/test splits are used but explicitly notes that **broader overlap auditing remains open**. [M4] Our assessment: include as the main Persian-specialised baseline, and audit its public training resources for overlap with this benchmark before any zero-shot claim.
- **Qwen3-Embedding-0.6B.** The base checkpoint for Yalda; 0.6B parameters, 100+ languages, 32k context, MRL 32–1024, instruction-aware, and the card recommends custom retrieval instructions. [M5] Our assessment: include as a general-purpose reference and as the un-fine-tuned control for Yalda; freeze the exact prompt choice because the card has a whitespace discrepancy. [M5]
- **F2LLM-v2-0.6B.** Fully open multilingual embedding family; the 0.6B instruct checkpoint is trained on a 60M-example composite, claims 200+ languages, and lists `fa` among supported languages. [M6] Our assessment: a strong multilingual/Persian-capable open baseline, with released training data that makes overlap auditing more feasible than for models with undisclosed data.
- **Diba-Embed.** Persian-first 0.6B model with Apache-2.0 metadata and GGUF files; its card reports self-run results on 400 Persian Q/A pairs drawn from its own grounded data (Recall@1 82%, Recall@3 95%, MRR 0.89) and warns that very specialised or noisy text may need domain adaptation. [M7] Our assessment: include only after resolving the query-prompt conflict; the self-reported benchmark is not independent evidence of support-domain robustness.
- **Tooka-SBERT (V1).** 353M-parameter Persian Sentence Transformers model from `PartAI/TookaBERT-Large`; it is superseded by V2 per its own card and is listed on PTEB comparisons, but its Apache-2.0 licence makes it a clean fallback. [M15] Our assessment: include V1 as the licence-clean Tooka baseline and keep V2 conditional on licence clarification.
- **Tooka-SBERT-V2 Large/Small.** Persian retrieval/reranking models that prepend `"سوال: "` to queries and `"متن: "` to documents, with card-reported PTEB retrieval averages of 59.80 (Large, 353M) and 61.24 (Small, 123M). [M16][M17] Hub metadata exposes **no licence** for either checkpoint; [M16][M17] our assessment: do not release or headline these until terms are clarified in writing.
- **heydariAI/persian-embeddings.** XLM-RoBERTa-architecture Persian embedding model; its card claims fine-tuning from `xlm-roberta-base`, but the checkpoint has 559,890,432 parameters and 24 layers, which does not match that base model's size. [M18] Our assessment: optional legacy point only; record the provenance discrepancy.

### 5.2 Multilingual and legacy models

- **BAAI/bge-m3.** MIT-licensed multilingual model supporting 100+ working languages, up to 8,192 tokens, dense/sparse/multi-vector retrieval, and requiring no query instruction. [M8] Our assessment: core baseline; use dense mode for the primary table and treat sparse/multi-vector modes as separate systems if approved.
- **multilingual-e5-small/base/large.** MIT-licensed family covering `fa`; all require `"query: "` and `"passage: "` prefixes, and the cards state performance degrades otherwise. [M9][M10][M11] Our assessment: core size ladder and useful sensitivity check for small vs large and for prefix sensitivity.
- **gte-multilingual-base.** Apache-2.0, 305M parameters, 70+ languages, 8,192-token context, CLS pooling; card says Persian (`fa`) is in the language metadata. [M14] Our assessment: core multilingual baseline; watch the `trust_remote_code`/transformers version split.
- **paraphrase-multilingual-MiniLM-L12-v2.** Apache-2.0 118M-parameter multilingual sentence model, widely used in earlier comparisons; its local sentence-transformers config caps sequences at **128** tokens. [M12] Our assessment: optional legacy baseline; because support queries and passages can exceed 128 tokens, report it with a clear truncation note or exclude it from the primary rankings.
- **jina-embeddings-v3.** 572M-parameter multilingual model with five LoRA task adapters and 8,192-token RoPE context; the card says tuning focused on 30 languages, a list that does **not** include Persian, although the metadata language list includes `fa`. [M13] Its licence is **CC BY-NC 4.0**, so it is not suitable for a commercially reusable release without a separate permission or non-commercial-only track. [M13] Our assessment: conditional non-commercial-only comparison.
- **SimWalther/Yalda-Embedding-GGUF.** Unofficial F32 GGUF conversion with no quantised file and no benchmark harness; useful only for CPU sanity checks. [M19] Our assessment: not part of the primary GPU baseline.

### 5.3 Contamination and provenance checklist

| Candidate | Training-data disclosure relevant to overlap auditing | Source | Action before a zero-shot claim (proposed) |
|---|---|---|---|
| Yalda | 13 retrieval resources; source train/test splits used; broader overlap audit explicitly left open | [M4] | Audit released training resources and any source overlaps |
| Qwen3-Embedding-0.6B | Card states 100+ languages and instruction-aware training; exact exhaustive pretraining/training mix not listed in the checked card | [M5] | Treat overlap as unknown; disclose |
| F2LLM-v2-0.6B | 60M publicly available composite; training data released | [M6] | Run direct overlap check against released data |
| Diba-Embed | Card reports its own 400-pair Persian benchmark; comprehensive training-data disclosure not found in the checked card | [M7] | Treat overlap as unknown; disclose |
| Tooka V1/V2 | Card says Targoman News pretraining plus multiple synthetic datasets; itemised data not listed in the checked card | [M15][M16][M17] | Treat overlap as unknown; seek data list |
| heydariAI | Card describes fine-tuning on a "massive corpus of Persian data" but does not list it | [M18] | Treat overlap as unknown; disclose |
| bge-m3 | Card links unified fine-tuning data (`Shitao/bge-m3-data`) and describes 100+ languages; broad web data not exhaustively listed in the checked card | [M8] | Audit linked data where feasible; disclose residual risk |
| E5 small/base/large | Cards list multilingual support and `fa`, but do not enumerate the full training mix in the checked sections | [M9][M10][M11] | Treat overlap as unknown; disclose |
| GTE | Card cites mGTE paper and lists 70+ languages; full data mix not captured here | [M14] | Check paper/data release in Stage 1; disclose |
| MiniLM | Card describes a multilingual sentence model; full training data not enumerated in checked sections | [M12] | Treat overlap as unknown; disclose |
| Jina v3 | Card describes 100-language foundation and 30-language tuning; full data not enumerated in checked sections | [M13] | Conditional only; disclose |
| BM25 | No learned query/qrel training; index statistics come from the benchmark corpus only | [M1][M2] | No model-training overlap; ensure corpus contains no benchmark query/answer leakage |

This checklist is our proposal for Stage 1; the exact audit method and thresholds are open questions.

## 6. 8 GB VRAM feasibility: detailed reasoning and exclusions

| Check | Result |
|---|---|
| **Was any model run on an 8 GB GPU in Stage 0?** | No. No weights were downloaded or executed. |
| **Largest listed main weight file** | BM25: n/a; Yalda 2.38 GB FP32, e5-large 2.24 GB FP32, heydariAI 2.24 GB FP32, bge-m3 2.27 GB `.bin`; all other listed dense main files are at most 1.42 GB. [M1]–[M19] |
| **Screening conclusion at capped lengths** | `[Unverified estimate]` At a 512-token cap and small batch (e.g., one query and small passage batches), all listed dense candidates are likely to fit in 8 GB because weight storage is 0.47–2.38 GB, leaving room for activations and framework overhead. This is not a runtime measurement. |
| **What is not covered by that estimate** | Long-context runs (BGE-M3/GTE/Jina up to 8,192; Qwen/F2LLM/Diba longer configs), large batch sizes, FP32 activations with long sequences, training/fine-tuning, `trust_remote_code` memory behaviour (Diba, Jina), and GPU architecture/dtype compatibility. |
| **Excluded by size (not listed as runnable)** | `Qwen/Qwen3-Embedding-4B` and `8B` (card lists 4B/8B variants); `F2LLM-v2-1.7B`, `4B`, `8B`, `14B` (card lists these instruct sizes). `[Unverified estimate]` These are likely to exceed an 8 GB budget once HF weights and activations are loaded, but no peak-memory test was run. [M5][M6] |
| **Excluded for access/licence reasons** | `MCINext/Hakim` is closed-weight and its API is discontinued; its card lists only `README.md` in the repository. Tooka V2 has no declared licence; Jina is non-commercial; Diba carries a prompt discrepancy and custom-code dependency; these are not purely VRAM exclusions. [M7][M13][M16][M17][M20] |

For Stage 1, record actual GPU model, driver, CUDA/PyTorch versions, dtype, batch size, max input length, peak allocated/reserved VRAM, and wall-clock time in the run manifest. Until then, every fit claim remains `[Unverified estimate]`.

## 7. Excluded or conditional candidates in detail

### 7.1 Hakim (excluded: closed weights)

`MCINext/Hakim` is a roughly 124M-parameter Persian embedding model whose card states that it is **proprietary/closed-weight**, that the weights are not publicly available, and that an experimental inference API was previously offered but has since been discontinued. [M20] The Hub API lists only a README for the model repository. [M20] Its card reports FaMTEB numbers (overall average 73.81; retrieval average 40.43) and documents task-specific Persian input formats for reference, including a retrieval.query prefix `مسئله : تشخیص ارتباط , آیا متن دوم به متن اول مرتبط است ؟ | متن اول : [متن شما]` and a retrieval.passage prefix ending in `| متن دوم : [متن شما]`. [M20] **It cannot be run as a baseline**, so it does not appear in the candidate tables; the documented prefixes are recorded only to explain what a historical Hakim evaluation would require.

### 7.2 Models above the ~0.6B class (excluded from 8 GB primary track)

The Qwen3-Embedding card lists 0.6B, 4B, and 8B embedding models, and the F2LLM-v2 card lists instruct models from 80M to 14B. [M5][M6] Only the 0.6B-class and smaller open models are screened for the 8 GB primary track here. This is a scope choice with an `[Unverified estimate]` memory rationale, not a measured impossibility result for larger models at very small batch sizes or quantised formats.

## 8. Open decisions specific to models

These are tracked with IDs in `open-questions.md`:

1. Which candidates are mandatory in the first leaderboard release, versus optional or non-commercial-only rows?
2. Do we accept Tooka V2's undeclared licence, or keep only Tooka V1? Do we include Jina non-commercial-only? Do we exclude heydariAI because of its base-model discrepancy?
3. Which Diba prompt cascade is canonical (`prompt_name="query"` saved prompt vs the card's Transformers snippet prompt)?
4. Do we use the saved Qwen/Yalda prompt with `Query:` and no trailing space, or add a separator? Do we retain the saved generic English instruction or use a custom task instruction (which would need to be identical across all variants)?
5. Which BM25 configuration is primary: Lucene 9.12 `PersianAnalyzer` with default `k1=1.2`, `b=0.75`, or a simple analyser, or both?
6. What maximum sequence length should the primary table use for long-context-capable models (for example 512 for all, or each model's native cap), and should MiniLM be excluded or flagged for its 128-token cap?
7. What contamination audit method and threshold will be required before calling a model zero-shot on the benchmark?

## 9. Sources

All URLs were accessed on 2026-12-25.

- **[M1]** Apache Lucene 9.12, `BM25Similarity` class documentation (including default `k1 = 1.2`, `b = 0.75`, `discountOverlaps = true`). <https://lucene.apache.org/core/9_12_0/core/org/apache/lucene/search/similarities/BM25Similarity.html>
- **[M2]** Apache Lucene 9.12, Persian analysis package and `PersianAnalyzer` class documentation. <https://lucene.apache.org/core/9_12_0/analysis/common/org/apache/lucene/analysis/fa/package-summary.html> and <https://lucene.apache.org/core/9_12_0/analysis/common/org/apache/lucene/analysis/fa/PersianAnalyzer.html>
- **[M3]** Apache Lucene project site, licence statement ("Apache 2.0 licensed"). <https://lucene.apache.org/>
- **[M4]** `Yaldat/Yalda-Embedding` model card, Hub API metadata, files, and saved configs. <https://huggingface.co/Yaldat/Yalda-Embedding>, <https://huggingface.co/api/models/Yaldat/Yalda-Embedding>, <https://huggingface.co/Yaldat/Yalda-Embedding/tree/main>, <https://huggingface.co/Yaldat/Yalda-Embedding/raw/main/config_sentence_transformers.json>, <https://huggingface.co/Yaldat/Yalda-Embedding/raw/main/config.json>, <https://huggingface.co/Yaldat/Yalda-Embedding/raw/main/1_Pooling/config.json>
- **[M5]** `Qwen/Qwen3-Embedding-0.6B` model card, Hub API metadata, files, and saved configs. <https://huggingface.co/Qwen/Qwen3-Embedding-0.6B>, <https://huggingface.co/api/models/Qwen/Qwen3-Embedding-0.6B>, <https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/tree/main>, <https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/raw/main/config_sentence_transformers.json>, <https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/raw/main/config.json>
- **[M6]** `codefuse-ai/F2LLM-v2-0.6B` model card, Hub API metadata, files, and saved configs. <https://huggingface.co/codefuse-ai/F2LLM-v2-0.6B>, <https://huggingface.co/api/models/codefuse-ai/F2LLM-v2-0.6B>, <https://huggingface.co/codefuse-ai/F2LLM-v2-0.6B/tree/main>, <https://huggingface.co/codefuse-ai/F2LLM-v2-0.6B/raw/main/config_sentence_transformers.json>, <https://huggingface.co/codefuse-ai/F2LLM-v2-0.6B/raw/main/config.json>
- **[M7]** `Dibachain/Diba-Embed` model card, Hub API metadata, files, and saved configs. <https://huggingface.co/Dibachain/Diba-Embed>, <https://huggingface.co/api/models/Dibachain/Diba-Embed>, <https://huggingface.co/Dibachain/Diba-Embed/tree/main>, <https://huggingface.co/Dibachain/Diba-Embed/raw/main/config_sentence_transformers.json>, <https://huggingface.co/Dibachain/Diba-Embed/raw/main/config.json>
- **[M8]** `BAAI/bge-m3` model card, Hub API metadata, files, and configs. <https://huggingface.co/BAAI/bge-m3>, <https://huggingface.co/api/models/BAAI/bge-m3>, <https://huggingface.co/BAAI/bge-m3/tree/main>, <https://huggingface.co/BAAI/bge-m3/raw/main/config.json>, <https://huggingface.co/BAAI/bge-m3/raw/main/sentence_bert_config.json>
- **[M9]** `intfloat/multilingual-e5-small` model card, Hub API metadata, files, and configs. <https://huggingface.co/intfloat/multilingual-e5-small>, <https://huggingface.co/api/models/intfloat/multilingual-e5-small>, <https://huggingface.co/intfloat/multilingual-e5-small/tree/main>, <https://huggingface.co/intfloat/multilingual-e5-small/raw/main/config.json>
- **[M10]** `intfloat/multilingual-e5-base` model card, Hub API metadata, files, and configs. <https://huggingface.co/intfloat/multilingual-e5-base>, <https://huggingface.co/api/models/intfloat/multilingual-e5-base>, <https://huggingface.co/intfloat/multilingual-e5-base/tree/main>, <https://huggingface.co/intfloat/multilingual-e5-base/raw/main/config.json>
- **[M11]** `intfloat/multilingual-e5-large` model card, Hub API metadata, files, and configs. <https://huggingface.co/intfloat/multilingual-e5-large>, <https://huggingface.co/api/models/intfloat/multilingual-e5-large>, <https://huggingface.co/intfloat/multilingual-e5-large/tree/main>, <https://huggingface.co/intfloat/multilingual-e5-large/raw/main/config.json>
- **[M12]** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` model card, Hub API metadata, files, and configs (including 128-token `sentence_bert_config.json`). <https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2>, <https://huggingface.co/api/models/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2>, <https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/main>, <https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/raw/main/sentence_bert_config.json>
- **[M13]** `jinaai/jina-embeddings-v3` model card, Hub API metadata, files, and saved configs. <https://huggingface.co/jinaai/jina-embeddings-v3>, <https://huggingface.co/api/models/jinaai/jina-embeddings-v3>, <https://huggingface.co/jinaai/jina-embeddings-v3/tree/main>, <https://huggingface.co/jinaai/jina-embeddings-v3/raw/main/config_sentence_transformers.json>
- **[M14]** `Alibaba-NLP/gte-multilingual-base` model card, Hub API metadata, files, and configs. <https://huggingface.co/Alibaba-NLP/gte-multilingual-base>, <https://huggingface.co/api/models/Alibaba-NLP/gte-multilingual-base>, <https://huggingface.co/Alibaba-NLP/gte-multilingual-base/tree/main>, <https://huggingface.co/Alibaba-NLP/gte-multilingual-base/raw/main/config.json>, <https://huggingface.co/Alibaba-NLP/gte-multilingual-base/raw/main/sentence_bert_config.json>
- **[M15]** `PartAI/Tooka-SBERT` model card, Hub API metadata, files, and configs. <https://huggingface.co/PartAI/Tooka-SBERT>, <https://huggingface.co/api/models/PartAI/Tooka-SBERT>, <https://huggingface.co/PartAI/Tooka-SBERT/tree/main>, <https://huggingface.co/PartAI/Tooka-SBERT/raw/main/sentence_bert_config.json>
- **[M16]** `PartAI/Tooka-SBERT-V2-Large` model card, Hub API metadata, files, and configs. <https://huggingface.co/PartAI/Tooka-SBERT-V2-Large>, <https://huggingface.co/api/models/PartAI/Tooka-SBERT-V2-Large>, <https://huggingface.co/PartAI/Tooka-SBERT-V2-Large/tree/main>, <https://huggingface.co/PartAI/Tooka-SBERT-V2-Large/raw/main/config_sentence_transformers.json>, <https://huggingface.co/PartAI/Tooka-SBERT-V2-Large/raw/main/sentence_bert_config.json>
- **[M17]** `PartAI/Tooka-SBERT-V2-Small` model card, Hub API metadata, files, and configs. <https://huggingface.co/PartAI/Tooka-SBERT-V2-Small>, <https://huggingface.co/api/models/PartAI/Tooka-SBERT-V2-Small>, <https://huggingface.co/PartAI/Tooka-SBERT-V2-Small/tree/main>, <https://huggingface.co/PartAI/Tooka-SBERT-V2-Small/raw/main/config_sentence_transformers.json>, <https://huggingface.co/PartAI/Tooka-SBERT-V2-Small/raw/main/sentence_bert_config.json>
- **[M18]** `heydariAI/persian-embeddings` model card, Hub API metadata, files, and configs. <https://huggingface.co/heydariAI/persian-embeddings>, <https://huggingface.co/api/models/heydariAI/persian-embeddings>, <https://huggingface.co/heydariAI/persian-embeddings/tree/main>, <https://huggingface.co/heydariAI/persian-embeddings/raw/main/config.json>
- **[M19]** `SimWalther/Yalda-Embedding-GGUF` model card, Hub API metadata, and files. <https://huggingface.co/SimWalther/Yalda-Embedding-GGUF>, <https://huggingface.co/api/models/SimWalther/Yalda-Embedding-GGUF>, <https://huggingface.co/SimWalther/Yalda-Embedding-GGUF/tree/main>
- **[M20]** `MCINext/Hakim` model card and Hub API metadata. <https://huggingface.co/MCINext/Hakim>, <https://huggingface.co/api/models/MCINext/Hakim>
