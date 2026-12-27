# Stage 2 `baseline_rewrite` plan — blind Finglish-to-Persian query rewriting

**Status:** Proposal for reviewer approval, 2026-12-27. **Plan only — no rewrite code, no dependency installation, no model download, and no run has been done.** The 20 synthetic dev queries are saved in this directory (`stage-2/dev/`); stop here for review.

**Scope of this plan:** define the Stage 2 `baseline_rewrite` track required by spec §6.1.1 B2, §6.2.7, §6.6, and L16, select a leading off-the-shelf Finglish-to-Persian rewriter with a verified licence, and state a dev-only tuning and logging protocol. It does not modify Stage 1 data or the frozen Stage 2 exploratory outputs.

---

## 1. Data status and hard limitations

- **Saved dev data:** `stage-2/dev/` contains 5 needs × 4 variants (`colloquial`, `finglish`, `typo`, `english_mix`) = 20 queries, all `split: "dev"`, `is_synthetic: true`, `authoring_method: "llm"`, `is_ai_written: true`, `human_validated: false`, `validation_status: "not_validated"`. These are **dev only and must never be reported as test data or headline results**.
- **No formal anchors were supplied:** only 4 variants per need exist, and `typo`/`english_mix` are marked as based on an unsupplied formal source. Formal-side rewrite cost and formal-relative gaps cannot be computed on dev from this directory alone.
- **No dev corpus, gold documents, qrels, or protected-span annotations were supplied:** dev retrieval metrics (Recall@1, Recall@5, MRR), formal/colloquial baselines, and paired gap changes cannot yet be computed. Until those inputs exist, the dev step can measure rewrite diagnostics and audit outputs, not retrieval effectiveness.
- **Tiny, unvalidated data:** 5 needs (N = 5 per variant), AI-written, not human-validated, and without human naturalness/equivalence review. It can support only low-power, descriptive dev decisions.
- **Test contamination limitation (must be carried forward):** the Stage 1 test queries were **already seen** earlier during the Stage 2 exploratory baseline, including exploratory rankings and rank-1 misses. The test split is not blind to the agent. Do not inspect or tune on test queries, qrels, rankings, or scores. Any future test evaluation done by this agent is contaminated/non-confirmatory unless performed by an independent blind operator or replaced by a fresh hidden test set. The Stage 1 mini-set also remains unreviewed and process-test-only; nothing in this directory changes that.

---

## 2. Required properties of `baseline_rewrite`

Per spec §6.1.1 B2, §6.2.7, §6.4, §6.6, and L16:

| Requirement | Proposed implementation / control |
|---|---|
| Track composition | `baseline_norm` (B1) plus **exactly one** declared rewriter, applied identically to every query. Each rewriter is a separate baseline row; no opaque "best" combination. |
| Rewriter types allowed | Deterministic transliteration, deterministic spell correction, or a fixed non-candidate LLM rewrite to formal Persian. This plan concerns Finglish-to-Persian transliteration as the leading row; an LLM rewrite is a separate optional row. |
| `baseline_norm` prerequisite | B1 must be frozen first: one deterministic, open, version-pinned character/digit/ZWNJ/letter-form cleanup with **no** spell correction, transliteration, expansion, translation, or LLM rewriting. It applies to all queries and all corpus documents; document representations are computed once and reused. Recipe, version, and checksum are published. |
| Proposed order | `baseline_norm(query)` → single rewriter (query only) → retriever's native wrapper. Documents receive `baseline_norm` only, once, then the retriever's native wrapper. There is no second cleanup after the rewriter unless it is explicitly part of the frozen rewriter definition. Order must be frozen in the manifest before any run. |
| Query-only rewriting | `rewrite_component.applies_to: "query"`. Documents are not rewritten by `baseline_rewrite`. |
| Blindness | The rewriter processes each query independently and sees only `(query_id, text)` from `queries.jsonl`. It receives no variant labels, need IDs, sibling queries, gold documents, qrels, test scores, or validation metadata. `query_metadata.jsonl`, `needs.jsonl`, qrels, and test outputs stay outside the rewriter process. |
| No evaluated model as rewriter | The rewriter must not be an evaluated embedding model, its teacher, or a derivative. Excluded: `intfloat/multilingual-e5-small`, `Yaldat/Yalda-Embedding`, `BAAI/bge-m3`, and any derivative of them. |
| Pinning and logs | Pinned rewriter code/version, rules/lexicon SHA-256 (and model ID/revision, exact prompt, temperature 0 or fixed seed for an LLM), exact configuration, `code_commit` (or runner-file SHA-256 because the workspace is not a git repository), and the original + normalized + rewritten text log. |
| Failure handling | Empty/failed outputs and any drop/alteration of protected entities or constraints are reported as rewrite failures, never silently repaired or hand-edited. Rewrite change rate, failure/empty-output rate, and a protected-span audit by variant are reported. |
| Reporting | Separate baseline table only, never mixed into the `primary_native` headline. Same metrics and gaps as the headline, plus paired gap changes vs the same retriever under `primary_native` and formal-side change. Dev numbers, if later computable, stay dev-only. |

**Proposed input contract.** A future rewriter process should be run as a separate step that can read only `queries.jsonl` (which has exactly `query_id` and `text`). It emits one row per query to an evaluation-only log. Evaluator-side scripts may join `query_metadata.jsonl` afterwards for reporting; the rewriter itself must not import or read it. `queries.jsonl` is already sorted by opaque `query_id` rather than need/variant order.

**Proposed failure/empty policy (needs approval).** On empty output, no candidate, exception, or non-finite state, log `rewrite_status: "failure"` with the reason and fall back to the original normalized query for scoring so the run is complete; the fallback is explicit, counted in the failure rate, and never presented as a successful rewrite. If a protected entity/span is dropped or altered, keep the actual output, mark the row as a rewrite failure, and report it; do not patch it. Any failure may also be reported as an incomplete run if the reviewer prefers no fallback.

---

## 3. Off-the-shelf options and licences (checked 2026-12-27)

Candidate search covered GitHub repositories and Hugging Face model metadata; licences below are as detected/reported at access time. This is an engineering licence review, not legal advice.

### 3.1 Rule/dictionary/transliteration tools

| Option | Type / direction | Stack; maintenance signal | Licence (verified) | Pinned revision | Fit and caveats |
|---|---|---|---|---|---|
| **`elektito/finglish`** | Finglish → Persian converter using rules, a dictionary, and a Persian word-frequency list; returns candidate words with confidence in [0, 1]; CLI entry point `f2p` | Python 3; 89 stars; last push 2021-09-27 | **MIT** (`LICENSE.txt`, © 2017 Mostafa Razavi) | commit `b71250293c26ba5401cc156a88b6da340a52ed6b` | **Leading deterministic candidate.** Small, Python-native, direct direction, permissive licence. Caveats: raw `f2p(phrase)` splits on punctuation and rejoins words, so its phrase function drops punctuation; a fixed wrapper is needed to preserve separators. Bundled `persian-word-freq.txt` cites a `behnam/persian-word-frequency` project URL that returned HTTP 404 on 2026-12-27; confirm data-file provenance/licence before public redistribution. |
| **`hctilg/finglish`** | PHP implementation of the same Finglish → Persian converter/dictionary/frequency approach | PHP; 20 stars; last push 2026-08-19 | **MIT** (`LICENSE`, © 2024 hctilg) | commit `a9aba0fbb2d7dbcc26fdf4a872f1f4249b3b1f41` | Licence-clean but adds a PHP runtime; appears to port the same approach and carries the same bundled-data provenance caveat. Not preferred; optional cross-check only, not a combined pipeline. |
| **`sina-cb/PersianTransliterator`** | Small Java project: "transliterate Finglish Word into Persian" | Java; 4 stars; last commit 2014-11-30 | **Apache-2.0** (`LICENSE`) | commit `72e5965622baa91e0aaa78429f4f09ce4a34a070` | Permissive licence but very old, minimal documentation, no maintained packaging, and unverified quality. Low priority. |
| **`masihyeganeh/PersianLiteration`** | PHP class converting Finglish text to Persian | PHP; 27 stars; last push 2012-06-01 | GitHub detects **no licence**; README claims "MIT Style License" but no `LICENSE` file is present | commit `98b4624e1627f35ae3d4f542cc7acdb4c2f2fbdc` | **Excluded pending clarification** — licence claim is not verifiable from a licence file. |
| **`FarsioIR/NeveshtYar`** | Persian/English writing assistant browser extension, including Finglish correction | JavaScript browser extension; 23 stars; active 2026 | **MIT** (repository `LICENSE`) | commit `f47f64dbb504a87fa768e8ec119aa783b7ba7385` | Not a standalone library/CLI; extracting the correction logic would be a bespoke wrapper. Optional reference only, not a baseline. |
| **`radanbahrami/typersian`** | Desktop clipboard app for Finglish → Persian | Python desktop app; 12 stars; last push 2026-08-10 | GitHub reports **NOASSERTION**; README says GPLv3 with "additional terms" | commit `f9335a5cce9a1918e1ce7a92ee765b172f24eec8` | **Excluded** — not a library, and the non-standard/ambiguous licence and additional terms are unsuitable. |
| `ammont/finglify`; `brothersincode/f2f` | Persian → Finglish transliteration (reverse direction) | Python / JavaScript | No licence detected / MIT respectively | Not pinned (rejected) | Wrong direction for this baseline; rejected. |
| **`hazm` 0.12.1** | Persian NLP toolkit: normalizer, tokenizer, etc. | Python; PyPI package | **MIT** (PyPI metadata) | Version 0.12.1 (would pin wheel/sdist hash) | **Not a Finglish rewriter.** Only a possible candidate component for `baseline_norm` if its exact rules are audited to remain character/digit/ZWNJ/letter-form cleanup without spell correction or expansion. |

Other notes from the check: a Hugging Face model search for `finglish` returned only a Persian speech/TTS model (`speecht5`), not a text Finglish → Persian rewriter; no dedicated licensed neural Finglish → Persian translator appeared in that search. Rejected reverse-direction tools above were the only other direct repository hits.

### 3.2 Fixed LLM rewrite candidates (separate row; optional, not combined with transliteration)

An LLM row would apply one fixed prompt to **every** query (all 20 dev queries, not just Finglish ones), with model ID/revision, prompt, temperature 0 (or fixed seed), and outputs pinned and logged. None of the candidates below is an evaluated embedding model or its teacher/derivative.

| Model | Licence (Hugging Face metadata) | Pinned revision (SHA) | Safetensors size | Assessment |
|---|---|---|---:|---|
| **`Qwen/Qwen2.5-0.5B-Instruct`** | **Apache-2.0** | `7ae557604adf67be50417f59c2c2f167def9a775` | 988,097,824 B (~0.99 GB) | **Leading LLM candidate if an LLM baseline row is approved:** ungated, small enough for CPU testing, clear permissive licence. |
| `Qwen/Qwen2.5-1.5B-Instruct` | **Apache-2.0** | `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` | 3,087,467,144 B (~3.09 GB) | Ungated fallback if the 0.5B model fails the dev audit and resources allow. |
| `Qwen/Qwen3-1.7B` | **Apache-2.0** | `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` | 4,063,515,592 B (~4.06 GB) | Ungated alternative; larger, and decoding/thinking mode would need to be explicitly pinned. |
| `microsoft/Phi-3.5-mini-instruct` | **MIT** | Not yet pinned (not shortlisted) | ~7.64 GB (two safetensors files) | Licence-clean but much larger and not Persian-specialised; low priority. |
| `Qwen/Qwen2.5-3B-Instruct` | `other` | Not pinned | ~6.17 GB | **Excluded** — non-standard/`other` licence. |
| `google/gemma-2-2b-it` | `gemma` (custom, gated manual) | Not pinned | ~5.23 GB | **Excluded** — custom/gated terms. |
| `meta-llama/Llama-3.2-1B-Instruct` | `llama3.2` (custom/gated) | Not pinned | — | **Excluded** — custom/gated terms. |

**Licence follow-ups before any public release:** include the chosen MIT/Apache-2.0 licence texts and attribution, record exact source/commit/weight hashes, and confirm the provenance/licence of `elektito/finglish`'s bundled frequency list and dictionary (the frequency-project URL is dead). If that data provenance is unacceptable, the fallback choices are the Apache-2.0 Java transliterator (low priority on quality/maintenance) or the Apache-2.0 Qwen LLM row (larger compute and more rewriting risk).

---

## 4. Recommendation for the first `baseline_rewrite` row

**Recommended leading row: `baseline_norm` + pinned `elektito/finglish` (`b7125029…`), deterministic transliteration, `applies_to: "query"`.**

Proposed fixed rewriter definition (to be implemented only after approval):

1. **Input:** one normalized query at a time from `queries.jsonl` (no metadata access).
2. **Query-level script routing (not label-based):**
   - If the query contains any Persian/Arabic-script letter, return it unchanged. This preserves all Persian-script variants (including `english_mix` Latin spans) and requires no variant knowledge.
   - If the query is Latin-only, treat it as Finglish and transliterate it with the pinned library.
   - Anything else (empty, digits/punctuation only, or no Latin letters) is logged as a no-op/failure case under the frozen policy rather than guessed.
3. **Deterministic conversion:** use the pinned library's per-word conversion with fixed `max_word_size` and `cutoff`, selecting the highest-confidence candidate; freezes a deterministic tie-break rule before the first run. Preserve the exact separator/punctuation spans around each word (including `,`, `?`, spaces) by reattaching them to the converted words instead of using the raw phrase function that discards separators. This is part of the single declared transliterator wrapper, not a second rewriter.
4. **Numbers/entities:** none of the 20 dev queries has numeric protected entities; any future digits, Latin spans inside mixed text, or protected strings must be preserved verbatim by the wrapper or logged as failures. No manual per-query fixes.
5. **Output:** record original, normalized, and rewritten text; `changed` boolean; failure/empty status and reason; residual Latin tokens in Finglish outputs; token/character counts. Freeze this definition and its file hashes before running.

**Why not start with an LLM row?** The deterministic library is smaller, directly targeted, has a permissive licence, and avoids LLM over-rewriting on already-Persian queries. An LLM row is still worth having as a **separate** baseline row if the reviewer approves: `Qwen/Qwen2.5-0.5B-Instruct`, one fixed prompt to formal Persian, temperature 0, applied identically to all dev queries, with the same blindness, logging, failure, and protected-span rules. Do not combine it with `elektito/finglish` into one opaque pipeline, and do not run it until the deterministic row and `baseline_norm` are frozen.

---

## 5. Dev-only tuning protocol (no test use)

**Rule:** every tuning decision uses only `stage-2/dev/` (and any future dev corpus/gold/qrels explicitly supplied as dev). Never inspect or tune on test queries, test qrels, test rankings, or test scores. Never change the rewriter after seeing test results.

1. **Freeze dev inputs and B1.** Record SHA-256 of the dev data files; approve and freeze the B1 `baseline_norm` recipe, version, checksum, and order. Implement `baseline_norm` first, without spell correction, transliteration, expansion, or an LLM.
2. **Enforce blindness.** The rewriter harness reads only `queries.jsonl`; metadata and qrels remain outside the process. Run one query at a time, or batch only if each query is mathematically independent. Verify that reordering or removing other queries does not change any rewritten output.
3. **Run the default leading configuration.** Produce outputs for all 20 dev queries with the frozen `baseline_norm` + pinned rewriter wrapper; write the complete original/normalized/rewritten log. This first run is off-the-shelf plus the declared wrapper, not tuned.
4. **Audit on dev after outputs are frozen.** Evaluator-side joins may use `query_metadata.jsonl` to report by variant; the rewriter itself never sees it. Compute:
   - rewrite change rate, empty-output rate, failure rate (overall and by variant, descriptive only);
   - verbatim pass-through rate on all 15 Persian-script dev queries;
   - output script profile and residual Latin tokens on the 5 Finglish queries;
   - preservation of the five supplied English-mix Latin spans (`cancel`, `address`, `order` ×2, `item`), all punctuation, and the exact supplied typo tokens/ZWNJ in pass-through rows;
   - a reviewer check of all 5 Finglish rewrites (and all 20 logged rows) for intended need preservation and absence of added/removed constraints. Because dev has only 5 needs, no statistical claim is possible.
5. **If tuning is needed, limit it to pre-declared knobs.** Candidate knobs are: candidate-selection tie-break, wrapper separator/punctuation handling, and the pinned library's `cutoff` / `max_word_size` settings. No per-variant settings, no hand-edits, and no using sibling queries as runtime context. Every tried configuration gets a run ID and a full output log; all attempted configurations are retained and reported, not only the winner.
6. **Avoid sibling-target leakage (reviewer decision).** The rewriter never sees sibling queries. For dev audit, I propose not using the paired `colloquial` text as a training/tuning target unless the reviewer explicitly approves it; the default is blind outputs plus reviewer intent judgement. Even if approved, it would be evaluator-side dev reference only, never rewriter input, and the same configuration must apply to every variant.
7. **Selection rule and status label.** Freeze the chosen configuration before any test work. If no knobs differ from the library/wrapper defaults, keep tier `off_the_shelf`; if any knob/prompt/tie-break is chosen on dev, label the run `prompt_or_config_tuned_on_dev`. No further tuning after the freeze.
8. **Missing retrieval inputs.** With no dev corpus, gold documents, qrels, or formal anchors, the above cannot measure retrieval quality or formal-side cost. To tune retrieval-facing thresholds or report dev Recall/MRR/gaps, the reviewer would need to supply a dev corpus with gold docs/qrels and formal anchors (or approve a separate dev retrieval set). Otherwise the dev step is a rewrite-diagnostics gate only, and no retrieval metric is claimed.

**Proposed pass criteria for the deterministic row on dev (for approval before implementation):** zero crashes; zero empty outputs; all 15 Persian-script dev queries returned verbatim; all supplied Latin spans and punctuation preserved; all 5 Finglish queries produce non-empty Persian-script output judged by a reviewer to preserve the supplied need without adding/removing constraints (residual Latin tokens documented). If a Finglish row fails, do not hand-fix it: retain the failure, revise the declared configuration through dev runs, or stop and report.

---

## 6. Logging, manifests, and reporting

- **Rewritten-text log (evaluation-only):** one row per query with `run_id`, `query_id`, original text, normalized text, rewritten text, changed flag, rewrite status/failure reason, rewriter/`baseline_norm` version and hashes, and timestamp. Keep it out of the rewriter's input path.
- **Run manifest:** include all spec §6.4 fields, with `track: "baseline_rewrite"`, `rewrite_component.type` in `transliteration`/`llm_rewrite` (one per row), `applies_to: "query"`, version, rules/lexicon SHA-256, model ID/revision and prompt/temperature/seed where applicable, `rewritten_text_log` path, and `baseline_norm` version/checksum. Keep the retriever/model configuration identical to the frozen exploratory systems so paired changes are attributable to normalization/rewriting. Because this workspace is not a git repository, record runner-file SHA-256 and `code_commit: null` as before.
- **Reporting:** `baseline_rewrite` rows go in a separate baseline table, never in the `primary_native` headline. Once a dev (or future blind test) corpus with qrels exists, report per-variant Recall@1, Recall@5, MRR, formal/colloquial baselines where available, formal-relative and Finglish source-relative gaps with `RegisterGap`/`ScriptGap`, `MeanGap`/`WorstGap`, 95% paired bootstrap CIs, paired gap change vs the same retriever under `primary_native`, formal-side change, rewrite change rate, failure/empty-output rate, and protected-span audit by variant. For now, report only rewrite diagnostics and mark retrieval metrics not computable.

---

## 7. Open decisions for review (stop point)

Before any code, dependency install, model download, or run, please confirm:

1. **Dev files/flags:** approve the layout and IDs in `stage-2/dev/` (20 rows, `dev` only, synthetic/AI/not-human-validated, no formal anchors).
2. **Leading rewriter:** approve `elektito/finglish` pinned at `b71250293c26ba5401cc156a88b6da340a52ed6b` (MIT) with the declared script-routing/punctuation-preserving wrapper, or choose another candidate.
3. **Bundled-data licence risk:** accept or reject `elektito/finglish` given the unverified provenance of its bundled frequency-list data; state whether to fall back to `hctilg/finglish` (same caveat), the Apache-2.0 Java tool (quality risk), or an LLM row.
4. **LLM row:** decide whether to include `Qwen/Qwen2.5-0.5B-Instruct` (Apache-2.0) as a separate `baseline_rewrite` row, and whether to use it if the deterministic row fails dev.
5. **`baseline_norm`:** approve a B1 recipe (custom transparent Unicode cleanup or an audited `hazm`-based recipe) and the order `baseline_norm` → rewriter → native wrapper.
6. **Dev reference policy:** confirm whether paired `colloquial` text may be used evaluator-side as a dev reference (proposed default: no; reviewer intent judgement only), and whether the proposed failure/empty fallback policy is acceptable.
7. **Missing dev inputs:** supply dev corpus/gold docs/qrels and formal anchors if retrieval metrics/tuning on dev are required; otherwise approve proxy-only rewrite diagnostics.
8. **Test contamination control:** confirm that test is off-limits for tuning/inspection and that future confirmatory evaluation requires an independent blind operator or a fresh hidden test set.
