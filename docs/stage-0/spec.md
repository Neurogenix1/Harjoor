# Benchmark specification v1.0.0 (frozen): controlled five-variant Persian support retrieval

**Stage:** 0 (research and definition)  
**Access date for cited sources:** 2026-12-25  
**Status:** **Frozen v1.0.0 — signed off 2026-12-25.** The protocol, variant rules, schema, and metric definitions in §§1–8 are frozen. Numerical thresholds marked **Proposed (not decided)** and items recorded in `open-questions.md` remain open until the Stage 1 data freeze. No code, data, or model downloads were produced in Stage 0.

**Citation convention.** `[RW#]` refers to sources in `docs/stage-0/related-work.md`; `[M#]` refers to sources in `docs/stage-0/models.md`. Both source lists were accessed on 2026-12-25.

**Normative keywords.** In this frozen v1.0.0 specification, **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** describe the rules of the benchmark. They do not override unresolved decisions recorded in `open-questions.md`.

---

## 1. Purpose, scope, and relationship to existing work

### 1.1 Question

The benchmark asks:

> When one Persian online-store customer-support need is written in five controlled surface forms — **formal Persian, colloquial Persian, Finglish, typo-bearing Persian, and English-mixed Persian** — how much does retrieval quality degrade relative to the formal form, and relative to each variant's declared source form (formal for colloquial, typo, and English-mix; colloquial for Finglish), for a fixed retriever, corpus, and gold-document set?

The primary target is **embedding retrieval degradation**, with BM25 as the sparse lexical reference. The benchmark is diagnostic: it estimates within-need degradation, not just average retrieval quality. Variants may change surface form only: every variant must preserve the need's intent and expected answer type (for example, asking about the conditions of a policy must not become a how-to question).

### 1.2 What existing work already answers

**No examined existing work already answers this question.** The review in `related-work.md` found no public, controlled benchmark that fixes one Persian online-store support need and measures retrieval across all five matched forms.

Closest precedents, used only for design guidance:

- **CMR-IR** holds a need fixed across native-script, romanized code-mixed, and English query conditions over a shared native corpus for Tamil, Telugu, and Hindi; it reports large condition-dependent gaps and finds that rank fusion closes 34.4% of the romanized gap. It does not cover Persian, online-store support, colloquial Persian, or typos. [RW15]
- **Ranjbar & Baghbani (JAIDM 2026)** is a recent English-Persian movie-domain RAG robustness benchmark with 120 clean queries and 720 aligned perturbations across four families; hybrid MRR@10 falls from 81.50 clean to 67.76 perturbed, with English-title noise hardest (40.65). It does not cover online-store support, colloquial Persian, Finglish, or a five-way matched design. [RW29]
- **MiLQ** uses human-written mixed-language queries, including a 45-query-ID Persian slice, but queries are news/web search queries rather than matched five-way support realizations. [RW13]
- **ganjeh** is the closest partial Persian precedent: a small synthetic personal-notes benchmark with colloquial, typo, and Finglish queries and large observed variant-dependent differences. Its variants are not five matched realizations of each need, its corpus is not online-store support, and its primary design is not a formal-vs-variant controlled comparison. [RW9][RW10]
- **FaMTEB** covers broad Persian embedding tasks, including retrieval and noisy query-pair data, but not a matched five-way online-store support robustness design. [RW1][RW3]

This remains a working claim bounded by the search scope in `related-work.md`, not a proof of non-existence.

### 1.3 Non-goals for v1

- Multi-turn dialogue state or conversational history tracking.
- Answer generation, summarisation, or answer correctness.
- Reranking-only benchmarks or generative query rewriting as the headline task. Query normalization and rewriting appear only as a declared baseline track (§6.1), not as the headline protocol.
- Measuring general Persian embedding quality outside online-store customer support.
- Estimating production search quality on a live store; the corpus is a frozen research snapshot.
- Treating the five variants as five unrelated query sets; matching by `need_id` is essential.

---

## 2. Units, identifiers, and benchmark invariants

### 2.1 Units of analysis

| Unit | Definition | Required properties |
|---|---|---|
| **Document** (`doc_id`) | One indexed retrieval unit (a product passage, policy section, FAQ answer, guide chunk, etc.) from the frozen corpus snapshot | Opaque unique ID; non-empty indexable text; provenance recorded |
| **Need** (`need_id`) | One self-contained, single-turn customer-support information request whose answer is grounded in one or more corpus documents | Unique ID; one split; one frozen formal query; one frozen intent and expected answer type; one binary gold-document set; exactly five query variants derived per §3.1.1 |
| **Query** (`query_id`) | One surface realization of a need in one variant | Opaque unique ID; stored text; exactly one variant label and one parent need in evaluation-only metadata |
| **Gold set** (`G_n`) | Non-empty set of corpus `doc_id`s that together answer need `n` | Same set for all five variants of `n`; binary relevance only in v1 |
| **System** (`system_id`) | A frozen retrieval pipeline that maps one query and the corpus to a complete document ranking | One fixed configuration across all queries; no variant labels at inference |

### 2.2 Structural invariants

For a frozen benchmark version and each answerable need `n`:

1. There MUST be exactly five query records, one for each variant ID in `{formal, colloquial, finglish, typo, english_mix}`.
2. All five queries MUST share the same `need_id`, `split`, `G_n`, constraints, `intent_type`, expected answer type, and category metadata. Only the permitted surface axes (§3.1.1, §3.8) may differ.
3. No query ID, need ID, or document ID may encode variant, split, relevance, or category in its format. IDs SHOULD be opaque prefix + random token (for example, `q_7f3a2c9b`) and MUST be assigned independently of model scores. `need_id` and `query_id` namespaces MUST be separate.
4. The public query file MUST NOT expose `need_id`, `variant`, `formal_query_id`, `split`, category, or gold IDs. The inference process receives only `(query_id, text)` for a query and the public corpus.
5. Within a need, `formal` is the frozen anchor and each non-formal query MUST be derived from its declared source form: `colloquial` from `formal`, `finglish` from `colloquial`, `typo` from `formal`, and `english_mix` from `formal` (§3.1.1). No query may silently update its source form. If `formal` changes, all four non-formal variants MUST be re-derived and revalidated; if `colloquial` changes, `finglish` MUST be re-derived and revalidated even when `formal` is unchanged.
6. All five variants of a need MUST be in the same split. Splits MUST be grouped by `need_id`; variant-level random splitting is forbidden.
7. Every answerable need MUST have at least one gold document. Unanswerable needs MUST NOT contribute to primary Recall/MRR metrics; they MAY be included in a separately reported answerability track if approved.
8. All queries within one benchmark release MUST be single messages (no external context, no attachments) and MUST NOT contain benchmark annotations such as "typo:", "Finglish:", or hidden markup.

### 2.3 Variant identifiers

Use these exact stable IDs everywhere: `formal`, `colloquial`, `finglish`, `typo`, `english_mix`. Human-readable names are Formal, Colloquial, Finglish, Typo, and English-mix respectively. Do not use synonyms such as `formal_fa`, `code_mixed`, or `misspelled` in machine-readable fields.

---

## 3. The five query variants: shared contract and rules

### 3.1 Shared equivalence contract

Every variant of need `n` MUST satisfy all of the following. These are the semantic invariants against which both human annotators and automated checks validate the pair.

| ID | Invariant | Rule |
|---|---|---|
| **E1** | Same intent and answer type | The variant MUST express the same support request, information need, speech act, question frame, and expected answer type as its source form and the formal anchor (asking for the same policy/status/availability/action). It MUST NOT change what is being asked: for example, a request for the conditions or terms of a policy ("what are the conditions for X?") MUST NOT become a how-to/procedure request ("how do I X?"), a status check, or an availability question, and vice versa. It MUST NOT add a second need. |
| **E2** | Same gold evidence | The same document set `G_n` answers the variant; an annotated constraint is neither lost nor made unanswerable. Answerability in the corpus MUST be human-checked. |
| **E3** | Protected details preserved | All entities, product names/codes, order identifiers, prices, quantities, dates/deadlines, percentages, URLs, emails, and negations MUST preserve their value and polarity. Protected values MUST be identical unless a variant-specific rule explicitly permits a glyph-only change; that exception is currently unresolved for Finglish digits. |
| **E4** | No constraint drift | No constraint, condition, qualifier, preference, exception, time limit, or negation may be added, removed, strengthened, or weakened. Adding an English gloss that introduces a new fact is forbidden. |
| **E5** | One axis relative to source | Each non-formal variant is derived from its declared source form (§3.1.1) and changes exactly its named axis relative to that source, without introducing any other variant axis. Relative to `formal`, `finglish` therefore carries both the colloquial register inherited from its `colloquial` source and the script change. Cross-variant feature table in §3.8. |
| **E6** | No answer leakage | Queries MUST NOT copy distinctive answer phrases from gold documents as a shortcut, mention gold doc IDs, or contain hints that make the target passage trivially matchable beyond the natural wording of the need. |
| **E7** | Human-readable | An adult native/near-native Iranian Persian reader can recover the intended support need without seeing its source form or the formal anchor. Register-appropriate naturalness (or typo interpretability) MUST be human-validated. |
| **E8** | Single-turn and self-contained | No reliance on a prior turn, an attached file, a screenshot, or unstated order details. No real personal data, real order IDs, phone numbers, or addresses. Use synthetic identifiers or public facts. |

### 3.1.1 Variant source forms and derivation

Every non-formal variant is derived from exactly one declared source form. The `derived_from` field in `query_metadata.jsonl` records this source variant label (§4.5).

| Variant | Source form (`derived_from`) | Axis changed relative to source | Must remain as in source |
|---|---|---|---|
| `formal` | none (`null`); authored from the need specification | — (frozen anchor) | — |
| `colloquial` | `formal` | register: formal written → natural informal spoken-style Persian in Persian script | intent and answer type, constraints, protected details, script |
| `finglish` | `colloquial` | script: Persian-script colloquial → Latin-script Finglish | colloquial wording/grammar and register, intent and answer type, constraints, protected details |
| `typo` | `formal` | 1–3 documented character-level typos on ordinary non-protected tokens | formal wording/register, intent and answer type, constraints, protected details, existing Latin entities |
| `english_mix` | `formal` | 1–3 English content spans (replace or gloss) | formal frame/register outside the recorded spans, intent and answer type, constraints, protected details |

Rules:

1. **`typo` is derived from `formal`** (not from `colloquial` or `finglish`); it MUST NOT contain colloquial grammar.
2. **`finglish` is derived from `colloquial`** (not directly from `formal`): it romanizes the frozen colloquial query and inherits colloquial grammar and lexicon. A Finglish query that romanizes the formal anchor, formalizes the colloquial wording, or adds colloquial grammar absent from the colloquial source is a source-form failure.
3. **`colloquial` and `english_mix` are derived from `formal`**; `english_mix` keeps the formal frame outside its recorded English spans.
4. **Change propagation.** If `formal` changes, all four non-formal variants MUST be re-derived and revalidated. If `colloquial` changes, `finglish` MUST be re-derived and revalidated even when `formal` is unchanged. No variant may be silently patched without its dependents.
5. **Intent is invariant across the graph.** Every variant MUST keep the intent, question frame, and expected answer type of the need (E1), whether compared with its immediate source form or with `formal`.

### 3.2 `formal` — the frozen baseline

**Definition.** Standard written Iranian Persian in Persian script, in a neutral-to-polite customer-support register, with no intentional noise.

**Source form.** None — `formal` is the frozen anchor, authored from the need specification; it is the source form for `colloquial`, `typo`, and `english_mix` (and, transitively through `colloquial`, for `finglish`).

**Rules:**

1. MUST be written in Persian script using standard Persian orthography and standard Persian letter forms (Persian yeh `ی` and kaf `ک`). Arabic variant letter forms (`ي`, `ك`) MUST NOT be used in the formal anchor.
2. MUST use a consistent, reviewed ZWNJ/space convention for prefixes, suffixes, and compound verbs. Arbitrary ZWNJ removal or insertion is spelling noise and belongs to neither formal nor the typo arm (see §3.5 and §3.8).
3. MUST NOT contain deliberate character typos, misspellings, duplicated words, accidental spacing errors, or keyboard-layout errors.
4. MUST NOT use colloquial grammar or colloquial lexical replacements as the base style (for example, colloquial verb contractions or reduced question forms). Quoted product names or fixed expressions are permitted only when validated and recorded.
5. MUST NOT contain Latin-script Persian (Finglish). Established Persian-script loanwords and public brand/product names SHOULD be written in their ordinary Persian-script form unless the canonical entity is officially Latin-script (for example, a model code, URL, or email), in which case the Latin token is a protected entity.
6. MUST NOT contain avoidable English content words or phrases. Proper names, model codes, URLs, emails, and established loanwords already documented as part of the entity are allowed and MUST be listed in the need's protected spans.
7. Digits, decimal separators, thousands separators, and punctuation MUST follow one global convention for the whole release. The choice between Persian and ASCII digit glyphs (and exact punctuation conventions) is an open decision; whatever is chosen MUST be applied consistently in formal.
8. MUST be a complete, natural support query, not a keyword list or telegram-style fragment unless a validated real support query naturally is one. Final formal anchors MUST pass the same human equivalence/naturalness gate as other variants.

**Formal is the baseline, not a claim that customers normally write formally.** Formal-relative gaps are the headline, and the source-relative gap (`SourceGap`, relative to a variant's own source form, §5.4) is reported alongside.

### 3.3 `colloquial` — informal spoken-style Persian in Persian script

**Definition.** A natural informal Iranian Persian realization of the same need in Persian script, as a customer might type in a support chat or social-media message.

**Source form.** Derived from the frozen `formal` query; changes register only (§3.1.1). `colloquial` is itself the source form for `finglish`.

**Rules:**

1. MUST use Persian script and standard Persian letter forms; Arabic `ي`/`ك` and deliberate character noise MUST NOT be used as colloquial markers.
2. MUST express the same need through natural colloquial grammar, vocabulary, contractions, or discourse particles where appropriate (for example, colloquial verb endings, reduced forms, `رو`/`دیگه`/`واسم`-type particles in their natural written forms). Colloquial replacements MUST be register choices, not random misspellings.
3. Colloquial spelling variants that are conventional for informal Persian MUST be validator-approved as standard informal spellings. Deliberate or accidental typos, deleted letters, transposed letters, and random ZWNJ/spacing errors MUST NOT be introduced; those belong to the `typo` arm.
4. MUST NOT contain Latin-script Persian/Finglish or add English content spans that are absent from formal. English proper names/codes/URLs/emails already in the formal anchor remain protected and MUST be preserved.
5. MUST NOT become a caricature (childish, heavily slang, regional-dialect imitation, meme speech, or rude/offensive) unless a reviewer-approved need genuinely requires that register; default support style stays polite-informal and comprehensible across Iranian Persian readers.
6. MUST preserve all protected details character-for-character, including number glyph style, unless a later global decision allows otherwise. It MUST NOT change a constraint through a colloquial shortening (for example, shortening a date, dropping a qualifier, or making a conditional request unconditional). It MUST also preserve the question frame and expected answer type (E1): a request about conditions (for example, `شرایط مرجوعی ... چیست؟`) MUST remain a request about those conditions and MUST NOT be recast as a how-to question (for example, `چطور ... مرجوع کنم؟`).
7. Colloquial naturalness, register authenticity, and equivalence to formal MUST be human-validated. A colloquial form that is grammatical but unnatural, or natural but loses a constraint, fails.

**Boundary with typo.** Systematic, conventional colloquial forms are allowed even though they differ from formal spelling; accidental-looking single-character errors, letter swaps, and garbled words are not. If a form would fail a "standard informal Persian spelling" reviewer check, it is a typo, not colloquial.

### 3.4 `finglish` — colloquial Persian in Latin script

**Definition.** The frozen `colloquial` query of the same need rendered in Latin-script Persian (Finglish), as an Iranian customer might type in a support chat, preserving the colloquial wording, grammar, and register.

**Source form.** Derived from the frozen `colloquial` query, never directly from `formal` (§3.1.1). Finglish is a script conversion of the colloquial source; it is not a romanization of the formal anchor.

**Rules:**

1. **Base text.** Apart from the Latin-script rendering and any glyph-only digit change permitted by the frozen Finglish digit rule, the query MUST be a faithful token-for-token rendering of the frozen `colloquial` query: same words, colloquial grammar, contractions, particles, and constraints. It MUST NOT add, drop, or formalize colloquial content, and MUST NOT introduce formal wording absent from the colloquial source.
2. **Full script conversion.** Every Persian-script content token of the colloquial source MUST be rendered in Latin letters; Persian script is forbidden outside unchanged protected entities. Latin-script entities already present in the colloquial source (URLs, emails, model codes, brand names) remain unchanged as protected spans.
3. **No English translation.** Finglish encodes Persian words phonetically in Latin script; it MUST NOT translate Persian content into English or add English words absent from the colloquial source. An ordinary Persian content word MUST NOT be replaced by its English translation (that is the `english_mix` axis).
4. **Romanization convention.** One reviewed, release-wide Finglish spelling convention MUST be frozen before authoring (for example, consistent vowel letters and digraph choices such as `sh`, `ch`, `kh`, `gh`, and consistent treatment of `ی`, `و`, and `ه`). The convention and a token-level mapping from the colloquial source (`colloquial_token` → `finglish_token`) MUST be recorded in `edit_evidence.finglish_notes`. The exact convention is open (OQ-C05).
5. **No spelling noise.** A Finglish query MUST NOT contain deliberate typos, inconsistent spellings of the same word within one query, keyboard-layout artifacts, or accidental-looking omissions/swaps. Alternative plausible Finglish spellings are deferred to a separate diagnostic arm.

**Known limitation (accepted at v1.0.0 freeze).** A single canonical Finglish spelling convention removes the spelling variation found in real customer messages. Real-world Finglish includes substantial variation in vowel letters, digraph choices, spacing, and transliteration decisions, so the primary `finglish` results may understate real-world retrieval difficulty. Alternative-spelling and spelling-noise realizations are deferred to a separate diagnostic arm (OQ-C05) and MUST be listed as a known limitation in the benchmark card and `provenance.json`.
6. **Protected details and intent.** Protected values (numbers, identifiers, prices, quantities, dates, negations) MUST preserve their value and polarity exactly; digit glyph rendering follows the frozen Finglish rule (OQ-C04). The query MUST preserve the colloquial source's intent, question frame, and expected answer type (E1); it MUST NOT become a how-to, status, or other different request.
7. **Naturalness and interpretability.** A native Iranian Persian reader fluent in Finglish chat MUST be able to recover the intended need and intended words without seeing the colloquial or formal source. Machine-garbled, ambiguous, or unreadable transliteration fails review.

**Boundary with `english_mix`.** Finglish encodes Persian words in Latin letters; `english_mix` keeps the Persian-script formal frame and inserts actual English content. A Finglish query MUST NOT add an English translation/replacement span, and an `english_mix` query MUST NOT contain Persian words written in Latin letters.

### 3.5 `typo` — formal wording with documented character-level typos

**Definition.** The exact frozen formal anchor with 1–3 deliberate, documented character-level typos applied to ordinary non-protected Persian word tokens, without changing register, script, English content, meaning, or question frame.

**Source form.** Derived from the frozen `formal` query; changes only 1–3 characters (§3.1.1).

**Rules:**

1. **Base text.** Apart from the documented typo edits, the query MUST be identical to the frozen formal anchor, including script, spacing, ZWNJ, punctuation, and existing Latin entities.
2. **Number and distribution of typos.** A query MUST contain **at least 1 and at most 3** typo edits, each applied to a distinct eligible token. A single token MUST NOT receive more than one edit. The exact minimum length and eligible-token constraints are tracked in OQ-C08; every final typo query MUST have enough eligible tokens to meet its chosen count.
3. **Allowed edit operations.** Each edit is one of: single-character **substitution**, single-character **deletion**, single-character **insertion**, or **adjacent-character transposition** (swapping two adjacent characters) within a Persian-script word token. Multi-character insertions/deletions, whole-word replacement, word-boundary edits, and cross-token edits are forbidden.
4. **Eligible target tokens.** Targets MUST be ordinary Persian-script word tokens in the formal anchor and MUST NOT be protected spans (product names/codes, order IDs, prices, quantities, dates, URLs, emails, hashtags/handles, or any span listed in the need's protected set). A target MUST NOT contain digits, Latin characters, or punctuation. Very short tokens (proposed: fewer than 3 Persian letters) SHOULD NOT be targeted.
5. **Non-word errors only (v1).** The edited token MUST NOT become another valid Persian word in context, and MUST NOT become an existing English/brand token or a plausible different product/policy term. Real-word substitutions (for example, a valid but wrong word) are excluded from the primary typo arm and may only be added later as a separately named diagnostic arm.
6. **Not an orthographic/script variant.** Arabic `ي`/`ك`, ZWNJ removal or insertion, digit-script changes, spacing errors, or keyboard-layout substitutions of Persian letters are **not** typos in this variant. They belong to a separate orthographic-noise diagnostic arm if approved (see §3.8).
7. **Other axes frozen.** The typo query MUST NOT introduce colloquial grammar, Finglish, new English spans, or answer hints. Script and Latin entities remain as in formal.
8. **Interpretability.** A native reader seeing only the typo query MUST be able to infer the intended word and the same need, and a reviewer MUST confirm that the error reads as an accidental typo rather than deliberate nonsense. If the edit destroys a protected detail or creates ambiguity about a constraint, the variant fails.
9. **Recorded edit script.** Every typo MUST be recorded in evaluation metadata with token position (0-based whitespace-token index in the formal query), original token, edited token, operation type, and 0-based character position within the original token. Applying the inverse edits to the typo query MUST deterministically recover the frozen formal anchor.

**Examples of operation types (illustrative only; not benchmark data):** a substitution changes one Persian letter to a neighbouring/wrong Persian letter while keeping a non-word; a deletion drops one letter; an insertion adds one Persian letter; a transposition swaps two adjacent letters. The exact Persian strings and edit positions MUST come from the Stage 1 authoring record, not from this specification.

### 3.6 `english_mix` — formal Persian frame with natural English content spans

**Definition.** The formal Persian-script query with 1–3 natural English content spans replacing or glossing Persian content, as commonly occurs in Iranian online shopping/support chat.

**Source form.** Derived from the frozen `formal` query; changes only by adding 1–3 recorded English content spans (§3.1.1).

**Rules:**

1. **Base frame.** Outside the recorded English spans, the query MUST be the frozen formal anchor, unchanged in register, script, spelling, ZWNJ, punctuation (except local punctuation around an inserted gloss), and existing entities. No colloquial forms, Finglish, or typos may be added.
2. **Number of English spans.** There MUST be **at least 1 and at most 3** English spans beyond any proper names/codes/URLs/emails already present in formal. A multi-word English phrase counts as one span. The provisional token-share cap is stated in rule 6 below and tracked in OQ-C09.
3. **At least one substantive English span.** At least one span MUST be an English content word or phrase with an ordinary Persian counterpart that is not merely a proper noun, model code, URL, email, or established loanword already present in formal. Brand/model names alone do not satisfy the English-mix requirement.
4. **Mode.** Each English span MUST be either:
   - **replacement**: the English span substitutes for a Persian content span from formal, or
   - **gloss**: the English span is inserted adjacent to the corresponding Persian span, normally in parentheses, without deleting the Persian content.
   Both modes MUST be recorded with the English span, the formal Persian counterpart, and character offsets.
5. **Meaning and constraints.** The English span MUST be a natural translation-equivalent of the formal Persian span. It MUST NOT add a constraint, remove a constraint, change a brand/product/order detail, or introduce a different policy condition. Protected values MUST remain unchanged. The question frame and expected answer type MUST remain formal's (E1): for example, asking about the `شرایط` (conditions) of a policy MUST NOT become a `چطور` (how-to) question merely because English spans are inserted.
6. **No full English and no Finglish.** The query MUST NOT be entirely English or a full translation; the Persian-script frame MUST remain and carry the request. Latin-script Persian (Finglish) outside recorded English spans is forbidden. As a provisional cap, English content tokens MUST NOT exceed **40% of word tokens**, and no single English span may replace the whole main predicate/request. (Proposed, not decided.)
7. **English correctness.** English spans MUST be spelled and used correctly; deliberate English typos, transliterated Persian words, or nonsensical code-switching fail review.
8. **Naturalness.** Each mixed query MUST read like plausible Iranian support chat, not a word-by-word translation or an artificial "insert English word here" puzzle. At least one native reviewer MUST rate it natural in the intended register and confirm which span is English versus a pre-existing entity.
9. **Recorded spans.** Each English span MUST be recorded in evaluation metadata with start/end character offsets, English text, formal Persian counterpart, replacement/gloss mode, and whether it counts as the required substantive span.

**Boundary with Finglish.** Finglish encodes Persian words using Latin letters; English-mix keeps Persian script and inserts actual English content. An English-mix query MUST NOT contain Persian words written in Latin letters, and a Finglish query MUST NOT add an English translation/replacement span beyond entities already in formal.

### 3.7 Frozen orthography and annotation conventions

To keep surface axes separable, the release MUST freeze and document at least these conventions before data construction:

| Convention | Frozen requirement | Status |
|---|---|---|
| Persian letter forms in Persian-script variants | Use standard Persian `ی` (U+06CC) and `ک` (U+06A9); Arabic `ي`/`ك` are excluded from all five primary variants | Proposed |
| ZWNJ/space convention | Formal, typo, and English-mix use the frozen formal convention; colloquial may use conventional informal spellings only where validator-approved; finglish follows the colloquial spoken form in Latin script rather than Persian ZWNJ spelling; random ZWNJ noise is excluded from all five primary variants | Proposed |
| Digits in formal, colloquial, typo, English-mix | Use one frozen glyph convention consistently; numeric values are protected | Open (OQ-C03) |
| Digits/IDs in Finglish | Preserve value and identifiers; whether the colloquial source's Persian digits become ASCII digits is open | Open (OQ-C04) |
| Finglish romanization | One reviewed, release-wide Latin-script spelling convention; the frozen colloquial spelling is the base; no deliberate spelling noise | Open (OQ-C05) |
| Whitespace | One space between whitespace-delimited tokens; no leading/trailing whitespace; no newlines in query text; no repeated spaces outside protected canonical strings | Proposed |
| Unicode storage | Store exact UTF-8 text; the harness does not silently apply benchmark-side normalization; any generator normalization is recorded | Proposed |
| Quotation/punctuation | Use one frozen punctuation set for formal and derived variants; do not add decorative punctuation to change register | Proposed |

### 3.8 Cross-variant feature matrix

Legend: **Yes** = required or allowed as specified; **No** = forbidden; **Limited** = allowed only under the stated rule. This matrix is a normative design rule for v1; "relative to source" means relative to the variant's declared source form (§3.1.1).

| Surface feature | `formal` | `colloquial` | `finglish` | `typo` | `english_mix` |
|---|:---:|:---:|:---:|:---:|:---:|
| Source form (`derived_from`) | — (anchor) | `formal` | `colloquial` | `formal` | `formal` |
| Intent, question frame, and expected answer type preserved | — (anchor) | Yes | Yes (from `colloquial`) | Yes | Yes |
| Persian script outside protected entities | Yes | Yes | **No** (except protected entity strings) | Yes | Yes |
| Colloquial grammar/lexicon (relative to formal) | No | **Yes** (natural, validated) | **Yes** (inherited from `colloquial` source) | No | No |
| Persian words encoded in Latin script | No | No | **Yes** (all Persian content) | No | No |
| Added English content span | No | No | No | No | **Yes** (1–3; at least 1 substantive) |
| Deliberate character typo | No | No | No | **Yes** (1–3 documented) | No |
| Arabic `ي`/`ك`, random ZWNJ/digit-script noise | No | No | No | No | No |
| Protected values/entities preserved | Yes | Yes (identical surface) | Limited (value/ID preserved; digit glyph rule TBD) | Yes (identical surface) | Yes (identical surface) |
| Answer hints / gold-document phrases | No | No | No | No | No |

**Orthographic-noise diagnostic (not a sixth primary variant).** ganjeh's `spelling_variant()` treats Arabic `ي`/`ك`, no-ZWNJ, and digit-script variants as distinct spelling variants and reports very large BM25 changes under normalisation. [RW10] That precedent motivates a possible **separate diagnostic arm** for orthographic noise (for example, Arabic letter forms or ZWNJ/digit variants) because it is a real retrieval phenomenon. It MUST NOT be folded into `typo`, and adding it requires a separate specification and open-question decision. [RW10]

### 3.9 Cross-variant validator checklist

For every non-formal variant, a validator MUST confirm:

1. **Intent and answer type:** Can I state the same support need, speech act, question frame, and expected answer type as the variant's source form (formal for `colloquial`, `typo`, and `english_mix`; colloquial for `finglish`) and, transitively, as formal? For example, a request about conditions (`شرایط`) MUST NOT have become a how-to (`چطور`) request.
2. Are all protected values (entities, codes, prices, quantities, dates, URLs, negations) identical in value and unchanged in constraint effect?
3. Did the variant add, remove, strengthen, or weaken any condition?
4. Does the variant use only its permitted axis relative to its declared source form (§3.1.1), with no feature from another variant?
5. Is the form natural/interpretable for an ordinary Iranian Persian reader of the intended register?
6. Is there any copied distinctive phrasing from a gold document or any answer hint?
7. For `typo`: is it derived from the frozen formal query, does the inverse edit script recover the formal string exactly, and is every edited token a non-word in context?
8. For `english_mix`: are all English spans recorded, correctly spelled, translation-equivalent, and free of brand-new constraints or intent changes?
9. For `finglish`: is it a faithful romanization of the frozen `colloquial` query (same colloquial words/grammar, no formalized wording), is every Persian word rendered in Latin script, and is there no machine-garbled token, new English translation, or accidental typo left unflagged?
10. For `colloquial`: would a normal customer plausibly type this without it reading as caricature or as accidental noise, and does it preserve formal's intent and answer type?

A "no" answer on items 1–5, 7, 8, or 9 is a **MUST failure** and blocks the item until adjudicated or replaced. Item 6 is a leakage block until reviewed.

---

## 4. Data schema and file layout

### 4.1 Release layout

File names and JSON keys are **schema v1.0.0**, frozen with this specification.

```text
benchmark-vX.Y.Z/
  public/
    corpus.jsonl              # indexed retrieval units
    queries.jsonl             # opaque query_id + text only
    benchmark_card.md
    provenance.json
    CHECKSUMS.sha256
  evaluation/                 # hidden or released according to test policy
    needs.jsonl
    qrels.jsonl
    splits.json
    query_metadata.jsonl
    validation.jsonl
```

- For a **public release**, `evaluation/` may be published with test qrels. For a **hidden test**, it remains restricted to the evaluation maintainers and is released only under the chosen policy.
- The inference harness MUST read only `public/corpus.jsonl` and `public/queries.jsonl` when a system is being run. An optional `public/queries_dev.jsonl` or split filter MAY be provided for dev; test inputs remain blind.
- All files are UTF-8 JSON Lines unless otherwise stated; one valid JSON object per line; no blank lines; deterministic key ordering for checksums; all string values trimmed only where the schema says so.
- **All JSON/JSONL snippets in §4 are illustrative placeholders**, not benchmark data: IDs, Persian texts, ratings, licences, dates, and counts exist only to show how files join and must not be read as decisions or real records.

### 4.2 `corpus.jsonl`

One object per indexed retrieval unit. This is a proposed field set; the exact controlled vocabularies for `doc_type` and `category` remain open. Illustrative placeholder:

```json
{
  "doc_id": "d_4b91c2e7",
  "parent_doc_id": null,
  "title": "راهنمای بازگشت و تعویض کالا",
  "text": "متن کامل واحد بازیابی‌شده ...",
  "doc_type": "policy",
  "category": "returns",
  "source": "licensed",
  "source_ref": "store-policy-snapshot-2026-12",
  "license": "CC-BY-4.0",
  "snapshot_date": "2026-12-25",
  "is_synthetic": false,
  "language": "fa"
}
```

Field rules:

| Field | Type | Required | Rule |
|---|---|:---:|---|
| `doc_id` | string | Yes | Opaque, unique, immutable; no semantic suffix; lowercase prefix `d_` + random token |
| `parent_doc_id` | string or null | Yes | `null` unless the unit is a chunk of a larger source document; parent ID is provenance only and MUST NOT be used to infer relevance in inference |
| `title` | string | Yes | May be empty only if the source unit has no title; plain text; no HTML |
| `text` | string | Yes | Non-empty plain text; the retrieval unit's body; no HTML/scripts; exact stored form |
| `doc_type` | string enum | Yes | Proposed values: `policy`, `product`, `faq`, `guide`, `category`, `other` |
| `category` | string | Yes | Controlled support/product category; top-level taxonomy fixed before generation |
| `source` | string enum | Yes | Proposed values: `public_web`, `licensed`, `internal`, `synthetic`, `other`; `source_ref` gives provenance |
| `source_ref` | string | Yes | URL, licence/source handle, or internal artefact ID; no credentials or PII |
| `license` | string | Yes | SPDX identifier if known, or explicit `unknown`/`store-permission-...` note; no blank strings |
| `snapshot_date` | string | Yes | ISO `YYYY-MM-DD` for the capture/creation snapshot |
| `is_synthetic` | boolean | Yes | True if the document text was generated or materially rewritten for the benchmark |
| `language` | string | Yes | BCP-47-like code (`fa`, `en`, `mixed`, `other`) |

**Primary index-text rule (provisional):** unless an approved alternative is recorded, every system indexes `title + "\n" + text` when `title` is non-empty, and `text` otherwise. Any system that uses separate title/body fields, field boosts, or a different concatenation MUST declare that as part of its system definition and cannot silently differ across variants. Each passage is stored as one retrieval unit; chunking and overlapping windows are open decisions.

### 4.3 `needs.jsonl` (evaluation-only)

One object per need, including the formal link, constraints, and gold documents. Illustrative placeholder:

```json
{
  "need_id": "n_2f6d8a10",
  "split": "test",
  "scenario": "return_eligibility",
  "intent_category": "returns",
  "intent_type": "policy_conditions",
  "expected_answer_type": "conditions and eligibility criteria for returning an opened item",
  "formal_query_id": "q_8b1e0c44",
  "answerability": "answerable",
  "constraints": [
    {
      "constraint_id": "c1",
      "type": "product_attribute",
      "value": "سایز ۴۲",
      "protected_surface": "سایز ۴۲"
    }
  ],
  "gold_doc_ids": ["d_4b91c2e7"],
  "difficulty_tags": [],
  "provenance": {
    "author_id": "a_01",
    "authoring_method": "human",
    "created_at": "2026-12-25"
  }
}
```

Field rules:

| Field | Type | Required | Rule |
|---|---|:---:|---|
| `need_id` | string | Yes | Opaque, unique; primary grouping key |
| `split` | string enum | Yes | `train`, `dev`, or `test`; same value as every query for the need; exact split regime open |
| `scenario` | string | Yes | Controlled scenario label (for example, shipping delay, return eligibility, refund status, warranty repair, product compatibility, payment/instalments, discount/promo, account/privacy); final taxonomy open |
| `intent_category` | string | Yes | Higher-level category; controlled vocabulary shared with corpus `category` or a separately documented mapping |
| `intent_type` | string enum | Yes | What the query asks for, not just its topic; controlled vocabulary fixed before authoring. Proposed values: `policy_conditions`, `procedure_how_to`, `status_check`, `availability_check`, `eligibility_check`, `price_or_fee`, `product_compatibility`, `other`. Every variant MUST preserve this intent and the expected answer type (E1): for example, `policy_conditions` ("what are the conditions?") MUST NOT become `procedure_how_to` ("how do I?"). |
| `expected_answer_type` | string | Yes | Short plain-language description of what the gold evidence must provide (for example, "conditions and eligibility criteria for returning an opened item"); used by reviewers to detect intent/answer-type drift |
| `formal_query_id` | string | Yes | `query_id` of this need's `formal` query; cross-file integrity check |
| `answerability` | string enum | Yes | `answerable` or `unanswerable`; only `answerable` needs enter primary retrieval metrics |
| `constraints` | array of objects | Yes (may be empty only if no constraint exists) | Every protected fact and constraint, with stable `constraint_id`; type vocabulary proposed: `entity`, `product_attribute`, `order`, `number`, `date`, `policy`, `negation`, `other`; `protected_surface` records the formal surface span to verify preservation |
| `gold_doc_ids` | array of strings | Yes for `answerable`; empty for `unanswerable` | Non-empty, unique, all exist in `corpus.jsonl`; same set for all five variants |
| `difficulty_tags` | array of strings | No | Optional non-blocking analysis tags; MUST NOT be exposed to systems |
| `provenance` | object | Yes | Author and creation metadata, including `authoring_method` (`human`, `llm`, `hybrid`); no real personal data. `authoring_method` records how the need was written and is unrelated to a variant's source form (`derived_from`, §4.5) |

**Need authoring rule.** The need specification (scenario, `intent_type`, expected answer type, constraints, constraint values, protected spans, and formal query) MUST be fixed before query variants are written. The formal query SHOULD be authored from the need and domain materials, not copied from a gold passage. Gold IDs are attached through a documented relevance judgment procedure; variant writers MUST NOT need access to gold passage text to write variants. Variant authoring follows the source-form graph (§3.1.1): `formal` first, then `colloquial`, then `finglish`; `typo` and `english_mix` derive from `formal`. Every variant MUST preserve the fixed `intent_type` and expected answer type (E1).

### 4.4 `queries.jsonl` (system-visible input)

One object per query; **only two fields are exposed to inference**. Illustrative placeholder rows (the formal query and its typo sibling from §4.3/§4.5 are shown together only so the cross-file IDs can be checked; in the released file, rows are shuffled and siblings are not adjacent):

```json
{"query_id": "q_8b1e0c44", "text": "شرایط مرجوعی کالای سایز ۴۲ در صورت باز شدن بسته‌بندی چیست؟"}
{"query_id": "q_5d0a7f31", "text": "شرایط مرحوعی کالای سایز ۴۲ در صورت باز شدن بسته‌بندی چیست؟"}
```

| Field | Type | Required | Rule |
|---|---|:---:|---|
| `query_id` | string | Yes | Opaque, unique, random order; MUST NOT reveal need or variant |
| `text` | string | Yes | Exact query string for inference; non-empty; no leading/trailing whitespace; no newline |

The release process MUST verify that no extra keys, BOM, comments, label prefixes, or category suffixes leak into `queries.jsonl`. File order MUST be shuffled independently of need order and variant order before release. Any dev-only query file MUST use the same two-field schema.

### 4.5 `query_metadata.jsonl` (evaluation-only)

One object per query, joined by `query_id`; never passed to systems. Illustrative placeholder for the typo query of §4.4 (its formal sibling is `q_8b1e0c44`, the `formal_query_id` in §4.3):

```json
{
  "query_id": "q_5d0a7f31",
  "need_id": "n_2f6d8a10",
  "split": "test",
  "variant": "typo",
  "derived_from": "formal",
  "generator": {
    "method": "human",
    "model_id": null,
    "model_revision": null,
    "prompt_version": null
  },
  "edit_evidence": {
    "typo_ops": [
      {
        "token_index": 1,
        "original": "مرجوعی",
        "edited": "مرحوعی",
        "op": "substitute",
        "char_positions": [2]
      }
    ],
    "english_spans": [],
    "colloquial_markers": [],
    "finglish_notes": []
  },
  "whitespace_token_count": 11,
  "char_length": 58,
  "validation_status": "passed"
}
```

Field rules:

| Field | Type | Required | Rule |
|---|---|:---:|---|
| `query_id` | string | Yes | Must match one row in `queries.jsonl`; unique |
| `need_id`, `split`, `variant` | strings | Yes | Must match `needs.jsonl`; variant in the five-value vocabulary |
| `derived_from` | string or null | Yes | Declared source form (variant label): `null` for `formal`; `formal` for `colloquial`, `typo`, and `english_mix`; `colloquial` for `finglish` (§3.1.1). It names the source variant, not a `query_id`; the source query's `query_id` is the `query_metadata.jsonl` row with the same `need_id` and `variant = derived_from` (the formal parent is also recorded once per need as `formal_query_id` in `needs.jsonl`). Each variant is derived only from its declared source form, never from another variant |
| `generator` | object | Yes | `method` in `human`, `llm`, `hybrid`; if any LLM involved, record exact model ID, revision, and prompt version; null otherwise |
| `edit_evidence` | object | Yes | Variant-specific evidence object with all four sub-arrays present (empty where not applicable; all four empty for `formal`) |
| `edit_evidence.typo_ops` | array | Yes for `typo`; empty otherwise | One object per typo edit: `token_index` (0-based whitespace-token index in the formal query), `original`, `edited`, `op` (`substitute`/`delete`/`insert`/`transpose`), `char_positions` (one 0-based Unicode code-point offset within the **original token**: the substituted/deleted character, the insertion index in the original token, or the first character of a transposed pair); inverse application MUST yield the formal query exactly |
| `edit_evidence.english_spans` | array | Yes for `english_mix`; empty otherwise | Each item: `start_char`, `end_char` (0-based Unicode code-point offsets into the variant query string, end-exclusive), `english`, `persian_counterpart`, `mode` (`replace`/`gloss`), `substantive` (bool) |
| `edit_evidence.colloquial_markers` | array of objects/strings | Yes for `colloquial`; empty otherwise | Record at least the formal span → colloquial form pairs or a reviewer-approved annotation inventory |
| `edit_evidence.finglish_notes` | array of objects | Yes for `finglish`; empty otherwise | Record the token-level romanization mapping from the frozen `colloquial` source (`colloquial_token` → `finglish_token`), the spelling convention applied, ambiguous tokens, and whether every protected Latin entity was preserved |
| `whitespace_token_count` | integer | Yes | Number of space-separated whitespace tokens in the stored query text; diagnostic descriptor only, not a tokenizer definition |
| `char_length` | integer | Yes | Length of the stored query text in Unicode code points, including ZWNJ and punctuation |
| `validation_status` | string enum | Yes | `passed`, `adjudicated`, or `failed`; a `failed` query blocks the need from the frozen test set |

For the illustrative typo query, `derived_from: "formal"` points to the variant label of its parent, while the parent's actual `query_id` (`q_8b1e0c44`) is the `formal_query_id` in `needs.jsonl`. `colloquial` and `english_mix` also record `"derived_from": "formal"`; a `finglish` query records `"derived_from": "colloquial"`, pointing to its colloquial sibling (its source `query_id` is resolved by the `(need_id, variant)` join). For a `formal` query itself, `derived_from` is `null` and all four `edit_evidence` sub-arrays are empty.

### 4.6 `qrels.jsonl` (evaluation-only or released with qrels)

Illustrative placeholder:

```json
{"need_id": "n_2f6d8a10", "doc_id": "d_4b91c2e7", "relevance": 1}
```

- One row per `(need_id, doc_id)` pair; unique; `relevance` MUST be integer `1` in v1.
- Only positive judgments are listed. Every corpus document not listed for a need is treated as non-relevant for metric computation. The relevance-assessment procedure MUST document how positives were exhaustively identified (all corpus docs judged, pooled candidates, or a declared audit); unjudged-document assumptions MUST be listed in the benchmark card.
- `(need_id, doc_id)` MUST reference existing records; every answerable need MUST have at least one row; `gold_doc_ids` in `needs.jsonl` MUST equal the set of positive `doc_id`s.
- Graded relevance is out of scope for v1 and requires a separate schema/version.

### 4.7 `validation.jsonl` (evaluation-only)

One row per `(query_id, round, rater_id)` assessment. Rater IDs are pseudonymous; no real names or contact details are stored. Illustrative placeholder for the variant-only interpretability round of the typo query from §4.4–§4.5:

```json
{
  "query_id": "q_5d0a7f31",
  "round": 1,
  "rater_id": "r_07",
  "rater_background": "native_fa",
  "protocol": "interpretability_variant_only",
  "ratings": {
    "naturalness_1_5": null,
    "register_authenticity_1_5": null,
    "intent_preserved": null,
    "meaning_equivalence_1_5": null,
    "constraint_preservation": null,
    "typo_interpretability_1_5": 4,
    "typo_reads_accidental": true,
    "finglish_recoverability_1_5": null,
    "english_mix_naturalness_1_5": null
  },
  "error_flags": [],
  "accept": true,
  "notes": ""
}
```

The equivalence/constraint round for the same query is a separate row with `protocol` set to `equivalence_side_by_side` and with `intent_preserved` (binary), `meaning_equivalence_1_5`, and `constraint_preservation` filled in place of the typo-specific fields. `intent_preserved` asks whether the variant keeps the same intent, question frame, and expected answer type as its source form and formal (E1); a "conditions vs how-to" swap is `false`.

Requirements:

- `protocol` MUST distinguish at least (a) **equivalence/constraint review** (formal and variant side-by-side; formal visible) and (b) **naturalness/interpretability review** (variant only; formal hidden, or a documented variant-only prompt). Proposed protocol IDs: `equivalence_side_by_side` and `interpretability_variant_only`. The same rater MAY do both in separate, labelled rounds; no variant-label information beyond what the protocol requires may be shown.
- `ratings` may contain null for dimensions not applicable to a variant. Required dimensions are defined by the annotation protocol; `intent_preserved` is required in every equivalence/constraint round; naturalness is not applicable to typo as ordinary fluency, and typo interpretability/accidentalness replace it.
- `error_flags` uses a controlled vocabulary fixed before annotation; examples to define in Stage 1: `real_word_typo`, `protected_span_changed`, `intent_shift`, `answer_type_changed`, `constraint_added`, `constraint_removed`, `not_natural`, `still_contains_persian_script`, `unexpected_english`, `finglish_hard_to_read`, `copy_from_gold`, `pii`.
- Adjudication records (separate file or fields) MUST identify the adjudicator pseudonym, original disagreeing rows, final decision, and reason when initial ratings disagree or a flag is raised.
- A de-identified version MAY be released if annotator consent and privacy review allow it; otherwise it remains evaluation-only.

### 4.8 `splits.json`

Format (illustrative placeholder):

```json
{
  "version": "benchmark-vX.Y.Z",
  "group_key": "need_id",
  "seed": "recorded-seed",
  "splits": {
    "train": ["n_..."],
    "dev": ["n_..."],
    "test": ["n_..."]
  }
}
```

- Every need in `needs.jsonl` MUST appear in exactly one split list; no unknown IDs.
- All five queries of a need inherit the need's split; any mismatch is a release-blocking integrity error.
- Splits MUST be frozen before baseline test runs and MUST be stratified by scenario/category where sample size permits; exact stratification/ratio decisions are open.
- A `train` split is optional; if absent, only `dev` and `test` lists are required and the file still records empty/omitted `train` explicitly.

### 4.9 `provenance.json`, benchmark card, and checksums

`provenance.json` MUST at minimum record: benchmark name and semantic version; schema version; release date; corpus snapshot date/hash; list of source domains/licences; counts by split, variant, scenario, doc type; annotation protocol version; generator/judge model IDs/revisions/prompts (if any); validation summary and IAA; known limitations; tie-breaking/aggregation constants; checksum manifest of every released file. Do not include hidden test labels or qrels in public provenance when the test is hidden.

`benchmark_card.md` MUST explain intended use, out-of-scope uses, data construction, licences, annotation, contamination/leakage audits, baseline protocol, known gaps, and maintenance/contact process.

`CHECKSUMS.sha256` MUST list checksums for every file in the release. The evaluation harness MUST verify checksums before scoring.

---

## 5. Metrics and estimands

### 5.1 Notation

- `N` = number of answerable needs in the evaluated split.
- `D` = frozen corpus; `|D|` documents.
- `G_n` = gold set for need `n`; `G_n ⊆ D`, `G_n ≠ ∅`.
- `v ∈ V = {formal, colloquial, finglish, typo, english_mix}`.
- `src(v)` = declared source form of variant `v`: `src(colloquial) = src(typo) = src(english_mix) = formal`, and `src(finglish) = colloquial` (§3.1.1). `formal` is the anchor and has no source form.
- For system `m`, need `n`, variant `v`, let `L_{m,n,v} = (d_1, d_2, ..., d_{|D|})` be the complete ranking of all corpus documents produced from query `q_{n,v}`. The harness recomputes ranks from system scores; any submitted ranks are advisory only.
- `Top_k(m,n,v)` = first `min(k, |D|)` documents of `L_{m,n,v}`.
- `rank_{m,n,v}(d)` = 1-based position of `d` in `L_{m,n,v}`.

### 5.2 Per-query metrics

For each system `m`, need `n`, and variant `v`:

| Metric | Definition | Role |
|---|---|---|
| **Recall@k** | `R@k(m,n,v) = |Top_k(m,n,v) ∩ G_n| / |G_n|`, for `k ∈ {1,5}` | **Primary** for k=1 and k=5 |
| **Reciprocal rank** | `RR(m,n,v) = 1 / min_{d ∈ G_n} rank_{m,n,v}(d)`; `0` if no relevant document appears (not expected when all docs are ranked) | Component of primary MRR |
| **MRR** | Mean of `RR` over needs (defined in §5.3) | **Primary** |
| **Hit@k** | `1[Top_k(m,n,v) ∩ G_n ≠ ∅]` | Secondary diagnostic only (not a substitute for Recall@k) |
| **MRR@10** | Reciprocal rank of the first relevant document capped at rank 10; `0` if first relevant is below 10 | Secondary diagnostic only |

Notes:

- Recall@5 can be less than 1 even when a relevant document appears, because the denominator is the full gold set. For example, if `|G_n| = 2` and only one gold document is in the top 5, `Recall@5 = 0.5`. This is intentional: the metric penalises missing one of multiple required documents. The fraction of single-gold vs multi-gold needs MUST be reported.
- MRR is defined over the **complete corpus ranking** because the harness requires every system to submit a finite score for every corpus document. `MRR@10` is reported as a diagnostic for readers who want a top-10 view; it is not the primary MRR.
- The harness MUST use the exact stored query text after the system's declared prompt/prefix wrapper; it MUST NOT apply spell correction, transliteration, expansion, or benchmark-side normalization to compute the headline (`primary_native`) score. For `baseline_norm` and `baseline_rewrite` runs, the declared normalization/rewrite component is part of the system and is applied before the native wrapper; the harness records both the original and rewritten query text and scores the rewritten text.
- For BM25 and any system returning tied scores, the harness ranks by descending score, breaking exact ties by ascending `doc_id` string order (opaque, preassigned). Systems MUST NOT submit `NaN`/infinite scores; ties and their count SHOULD be recorded. A tie-aware metric is out of scope unless approved as a sensitivity analysis.

### 5.3 Aggregation across needs

For a metric `X` (`Recall@1`, `Recall@5`, or `RR`; when averaged over needs `RR` becomes `MRR`):

```text
X(m, v) = (1 / N) * Σ_{n=1..N} X(m, n, v)
```

- Each need has equal weight. Do not weight by the number of variants (always five) or by gold-set size beyond the per-need definition.
- `X(m, formal)` is the headline baseline. Report every variant's absolute score, the formal score, and each variant's source-form score (`colloquial` for `finglish`; `formal` for `colloquial`, `typo`, and `english_mix`), not only gaps.
- Macro-average across categories is computed by averaging need-level values within each category and weighting categories equally only as a clearly labelled secondary "macro category" diagnostic; the primary aggregate is always over needs.

### 5.4 Degradation gaps relative to formal and to source form

For metric `X` and non-formal variant `v`, define two paired gaps:

```text
Gap_X(m, v)       = X(m, formal) − X(m, v)          (formal-relative gap; headline)
SourceGap_X(m, v) = X(m, src(v)) − X(m, v)          (source-relative gap; required companion)
```

where `src(v)` is the declared source form from §3.1.1.

- **Formal-relative gaps (headline).** `Gap_X(m, colloquial)`, `Gap_X(m, finglish)`, `Gap_X(m, typo)`, and `Gap_X(m, english_mix)` use `formal` as the base and answer "how much worse is this variant than formal?". Positive = degradation relative to formal (higher is worse); zero = no aggregate change; negative = the variant scores higher than formal for system `m`.
- **Source-relative gaps (required companion).** `SourceGap_X(m, v)` uses the variant's declared source form as the base and answers "how much does this variant lose relative to the form it was derived from?".
  - For `colloquial`, `typo`, and `english_mix`, `src(v) = formal`, so `SourceGap_X(m, v) = Gap_X(m, v)` by definition. Every results table MUST still carry the source-relative column, showing the same value (or "= Gap").
  - For `finglish`, `src(finglish) = colloquial`, so `SourceGap_X(m, finglish) = X(m, colloquial) − X(m, finglish)`. This isolates the romanization/script step conditional on the colloquial source: positive = Finglish scores lower than its colloquial source; negative = Finglish scores higher; zero = no aggregate change. It is a companion to, not a substitute for, the formal-relative Finglish gap.
- **Exact decomposition for Finglish.** Because all variants share the same needs and `X` is a mean of need-level values:

```text
Gap_X(m, finglish) = Gap_X(m, colloquial) + SourceGap_X(m, finglish)
```

  Define `RegisterGap_X(m) = Gap_X(m, colloquial) = X(m, formal) − X(m, colloquial)` and `ScriptGap_X(m) = SourceGap_X(m, finglish) = X(m, colloquial) − X(m, finglish)`, so `Gap_X(m, finglish) = RegisterGap_X(m) + ScriptGap_X(m)`. Report both components whenever the formal-relative Finglish gap is reported. This decomposition is arithmetic, not a causal claim: register and romanization are measured on the same needs but are not experimentally manipulated independently.
- **Paired need-level definitions.** Because the same needs occur in every variant, both gaps equal the mean of paired need-level differences:

```text
Gap_X(m, v)       = (1 / N) * Σ_n [ X_n(m, formal) − X_n(m, v) ]
SourceGap_X(m, v) = (1 / N) * Σ_n [ X_n(m, src(v)) − X_n(m, v) ]
```

  and the Finglish decomposition holds at both the aggregate and the need level.

Summary gaps (formal-relative unless stated):

- **Per-variant gaps:** `Gap_X(m, colloquial)`, `Gap_X(m, finglish)`, `Gap_X(m, typo)`, `Gap_X(m, english_mix)`.
- **Per-variant source-relative gaps:** `SourceGap_X(m, v)` for every non-formal variant `v`; for `finglish` this is `ScriptGap_X(m)` (with `RegisterGap_X(m) = Gap_X(m, colloquial)`), and for the other three it equals the corresponding formal-relative gap.
- **Mean non-formal gap:** `MeanGap_X(m) = (1/4) * Σ_{v ∈ V\{formal}} Gap_X(m, v)`.
- **Worst-case gap:** `WorstGap_X(m) = max_{v ∈ V\{formal}} Gap_X(m, v)` (the largest degradation; a negative value means every non-formal variant exceeded formal on that metric).
- **Best-case gap** (diagnostic): `BestGap_X(m) = min_v Gap_X(m, v)`.
- **Relative gaps:** `RelGap_X(m, v) = 100 * Gap_X(m, v) / X(m, formal)` when `X(m, formal) > 0`; `RelSourceGap_X(m, v) = 100 * SourceGap_X(m, v) / X(m, src(v))` when `X(m, src(v)) > 0`; otherwise report `N/A`. Relative gaps are percentages, unclipped, and must be accompanied by the absolute gap because the base can be small. For `finglish`, the relative source gap divides by `X(m, colloquial)`, not `X(m, formal)`.
- Primary headline summaries are the per-variant formal-relative gaps plus `MeanGap` and `WorstGap` for each of the three primary metrics, with the per-variant `SourceGap` column and the Finglish `RegisterGap`/`ScriptGap` decomposition reported alongside. Do not average Recall and MRR together or collapse them into a single opaque composite score unless a separately approved leaderboard criterion exists.

**Worked hypothetical (not benchmark data).** Suppose `G_n = {A, B}`. Formal ranking puts `A` at rank 2 and `B` at rank 4, so `Recall@1 = 0`, `Recall@5 = 1`, `RR = 0.5`. A typo ranking puts `A` at rank 4 and no other gold doc in the top 5, so `Recall@1 = 0`, `Recall@5 = 0.5`, `RR = 0.25`. The paired need-level gaps are `0` for Recall@1, `+0.5` for Recall@5, and `+0.25` for RR. A positive number means the non-formal variant retrieved less of the gold evidence than formal. For the typo variant, `SourceGap = Gap` because its source form is formal.

**Worked source-form hypothetical (not benchmark data).** Suppose MRR is `0.80` for formal, `0.72` for colloquial, and `0.64` for finglish. Then `Gap(colloquial) = 0.80 − 0.72 = 0.08`, `SourceGap(finglish) = 0.72 − 0.64 = 0.08`, and `Gap(finglish) = 0.80 − 0.64 = 0.16 = 0.08 + 0.08`, with `RegisterGap = 0.08` and `ScriptGap = 0.08`. Reporting only `Gap(finglish)` would confound colloquial register with romanization; `SourceGap(finglish)` isolates the script step, while `Gap(finglish)` remains the headline formal-relative degradation.

### 5.5 Uncertainty, paired comparison, and reporting

The following are **Proposed (not decided)** defaults for analysis; exact resample counts and tests are in `open-questions.md`.

1. **Unit of resampling:** needs, not query variants. Because all five variants belong to one need, resample `N` need IDs with replacement and carry all five variant outcomes for each sampled need. This preserves within-need pairing and avoids treating 5N correlated queries as independent.
2. **Bootstrap CI:** report a 95% percentile bootstrap confidence interval for each variant score, each per-variant formal-relative gap, each per-variant source-relative gap (`SourceGap`, including `RegisterGap` and `ScriptGap` for Finglish), `MeanGap`, and `WorstGap`. Proposed resample count `B = 10,000`, with a fixed recorded seed and pre-generated resample indices shared across systems, variants, and metrics so comparisons are paired.
3. **Small-sample caveat:** when `N` is small, percentile intervals may be unstable; report `N`, `B`, seed, and the number of needs per category. A `BCa` or studentised interval MAY be added as a sensitivity check.
4. **Paired comparisons between systems:** compare systems on the same resampled needs using the paired difference in `Gap_X(m1, v) − Gap_X(m2, v)`, in `SourceGap_X(m1, v) − SourceGap_X(m2, v)` (including `ScriptGap` for Finglish), or in `MeanGap`/`WorstGap`, with a paired bootstrap CI. Do not use an unpaired test across variants.
5. **Significance and multiplicity:** if hypothesis tests are reported, correct for the number of systems × variants × metrics compared; exact procedure and family definition are open. CIs and effect sizes are primary; "significant/not significant" is not a substitute for them.
6. **WorstGap inference:** the bootstrap distribution of a maximum is sensitive to which variant is worst; report the full set of per-variant gaps alongside `WorstGap`, and do not present `WorstGap` as a stable winner without its CI.
7. **Missing/truncated data:** the harness MUST reject runs with missing corpus docs or non-finite scores. If a system cannot produce full rankings within hardware constraints, report it as incomplete rather than silently imputing zeros; an approved secondary top-K evaluation may be added later.
8. **Slices:** report per-scenario and per-category variant scores and gaps with counts and CIs when sample size allows; slice results are descriptive and MUST NOT replace the all-need headline.

### 5.6 Optional diagnostic metrics (not primary)

- **MRR@10**, **Hit@1**, **Hit@5** (secondary).
- **Gap rank / worst variant frequency:** how often each non-formal variant is the worst for a system.
- **Per-variant relative gap** when formal base > 0 (subject to small-base instability).
- **Exact-vs-ANN rank agreement** for approximate pipelines (e.g., Recall@k of ANN candidate set against exact scores).
- **System efficiency:** peak VRAM, query latency, index size (reported in run manifest; not used to rank retrieval quality unless a separate efficiency policy is approved).

No composite leaderboard score is defined in this specification.

---

## 6. Evaluation protocol and run harness

### 6.1 Tracks

| Track | ID | What is allowed | Role |
|---|---|---|---|
| **Primary (native as-shipped)** | `primary_native` | Frozen corpus and exact stored query text; the retriever's own required tokenizer, native prompt/prefix, pooling, similarity, BM25 analyser, and inference code. No benchmark-provided spell correction, transliteration, query expansion, translation, LLM rewriting, or variant-specific handling. | Headline table and gaps |
| **Shared normalization baseline** | `baseline_norm` | One deterministic, open, version-pinned normalization recipe limited to character/digit/ZWNJ/letter-form cleanup (no spell correction, transliteration, or expansion), applied identically to every query and every corpus document before the retriever's native wrapper. | Required baseline table; isolates how much shared cleanup changes gaps |
| **Blind query-rewriting baseline** | `baseline_rewrite` | `baseline_norm` plus one declared blind query rewriter applied identically to every query (for example deterministic transliteration, spell correction, or a fixed non-candidate LLM rewrite to formal Persian). No variant labels, sibling queries, or gold/qrels; rewriter model/prompt/lexicon pinned and logged. | Required baseline table; reports whether rewriting closes gaps and what it costs on formal |

- Only `primary_native` results belong in the headline leaderboard. `baseline_norm` and `baseline_rewrite` results MUST be reported in a separate baseline table and MUST NOT be mixed into the headline rows.
- The baseline tracks are a required part of the evaluation, not an optional extra: every release MUST report at least one `baseline_norm` row per headline retriever; `baseline_rewrite` rows are required when at least one approved rewriter is available, and the benchmark card MUST state which rewriters were run or why none was available.
- In `primary_native`, if a system's official usage requires a prompt/prefix (Yalda, Qwen, F2LLM, Diba, E5, Tooka V2, Jina) or manual prefix (Tooka V2), that wrapper is part of the system and MUST be applied identically to all variants. The exact literal wrapper from `models.md` §4 must be recorded. [M4]–[M18]
- In `primary_native`, a model-specific retrieval prompt is allowed because it is the model's native interface, but a **variant-specific prompt is forbidden**. If a custom task instruction is chosen (for example, Qwen recommends task-specific instructions [M5]), one exact closed instruction string MUST be used for all five variants and recorded.
- BM25's analyser is its native tokenizer/analyser and is therefore allowed in `primary_native`; because Lucene `PersianAnalyzer` itself normalizes ZWNJ, letter forms, digits, and stopwords, its configuration MUST be reported and not described as a raw-codepoint baseline. [M2]

### 6.1.1 Query normalization and rewriting baselines

**Purpose.** These baselines estimate how much of the formal-relative and source-relative gaps are recoverable by cleaning or rewriting the query before retrieval, and what that cleaning/rewriting costs on the formal anchor. They are reported alongside the headline, never inside it.

**B1 — Shared normalization (`baseline_norm`).**

1. The recipe is a single deterministic, open, version-pinned function limited to character/digit/ZWNJ/letter-form cleanup (for example Unicode normalization, Persian/Arabic letter-form unification, digit-script mapping, ZWNJ/space cleanup). It MUST NOT include spell correction, transliteration, query expansion, translation, or LLM rewriting.
2. It is applied identically to every query and every corpus document before the retriever's native wrapper. Document embeddings are computed once on normalized documents and reused across all queries and variants.
3. The recipe, implementation version, and checksum MUST be published. It is distinct from Lucene `PersianAnalyzer`: the BM25 analyser remains part of the BM25 system, while `baseline_norm` is an explicit shared pre-processing step applied to all systems.
4. `baseline_norm` is a baseline, not a replacement for `primary_native`; it isolates how much shared cleanup alone changes gaps.

**B2 — Blind query rewriting (`baseline_rewrite`).**

1. `baseline_rewrite` applies `baseline_norm` plus exactly one declared rewriter to every query. Allowed rewriter types are: (a) deterministic transliteration (for example Finglish→Persian), (b) deterministic spell correction, or (c) a fixed LLM rewrite/normalization to formal Persian. Each rewriter is a separate baseline row; do not combine multiple rewriters into one opaque "best" pipeline unless each component is separately ablated.
2. The rewriter MUST be blind to variant labels, need IDs, sibling queries, gold documents, qrels, and test scores. It MUST process each query independently (no cross-query context, no use of the other four variants).
3. The rewriter MUST NOT be an evaluated embedding model, its teacher, or a derivative (see L5). An LLM rewriter MUST be a fixed, disclosed non-candidate model with pinned model ID/revision, exact prompt, temperature 0 or a fixed seed, and logged outputs. The rewritten text used for scoring MUST be recorded in an evaluation-only log.
4. Rewriting MUST NOT be tuned on test qrels or per-variant. Any dev tuning follows §6.6. Rewriters that drop or alter protected entities or constraints are reported as rewrite failures, not silently repaired; report rewrite change rate, failure/empty-output rate, and a sample audit of protected-span preservation by variant.
5. Documents are not rewritten in `baseline_rewrite` (query-only) unless the run is explicitly declared as `baseline_norm` (which normalizes both sides) or a separate declared variant normalizes documents too. The manifest MUST state `applies_to: query|query+document`.
6. Report per-variant Recall@1, Recall@5, MRR, formal baseline (and `colloquial` baseline for the Finglish source-relative gap), per-variant formal-relative gaps, the source-relative gap for `finglish` (`SourceGap_X(m, finglish) = X(m, colloquial) − X(m, finglish)`, with its `RegisterGap`/`ScriptGap` decomposition), `MeanGap`, `WorstGap`, and 95% paired bootstrap CIs for each baseline row, plus the paired change in each gap (formal-relative, and source-relative for `finglish`) relative to the same retriever under `primary_native` (rewriting effect) and the formal-side change (rewrite cost). The headline remains `primary_native`.

### 6.2 Frozen inputs and system independence

1. Before running, the harness MUST verify `CHECKSUMS.sha256` and record the benchmark version and manifest.
2. Every system MUST use the same frozen corpus snapshot and `title`/`text` data. Document embeddings MUST be computed once per system/configuration and reused across all queries and variants. Re-indexing per variant is forbidden.
3. Query inference MUST be independent per query: a system MUST NOT see the other four variants of its need, other queries in the batch as context, need labels, variant labels, gold IDs, category tags, or validation metadata. Standard batched inference is allowed only when each query's representation is mathematically independent of other queries in the batch (ordinary transformer self-attention per sequence with padding masks satisfies this; cross-query attention, query-dependent batch normalization, clustering, nearest-neighbour smoothing across queries, and use of other variants do not).
4. Query order MUST be a fixed shuffle independent of need/variant order. Systems MUST NOT be given variant labels or asked to output a variant classification as part of the run.
5. A system MUST apply one frozen configuration to every query in the benchmark. Per-variant prompt selection, per-variant thresholds, per-variant reranking rules, or test-time tuning on variant labels is forbidden.
6. The inference harness MUST pass only `query_id` and `text` from `queries.jsonl` to the system, plus the public corpus. It MUST keep `query_metadata.jsonl`, `needs.jsonl`, `qrels.jsonl`, and `splits.json` outside the system process or mounted read-only only for the evaluator, never for the model code.
7. **Baseline rewrite independence.** `baseline_norm`/`baseline_rewrite` components MUST process each query independently and MUST NOT see variant labels, sibling queries, need IDs, gold documents, qrels, or other test queries. Document normalization in `baseline_norm` is applied once to the frozen corpus and reused; `baseline_rewrite` is query-only unless a separate declared variant normalizes documents too.

### 6.3 Sequence length, truncation, and required wrappers

- For each system, the run manifest MUST state the tokenizer, `max_query_tokens`, `max_document_tokens`, truncation side, and whether prompt/prefix tokens count inside the cap. Token counts MUST count prompt and prefix tokens.
- **Proposed default (not decided):** primary table caps inputs at **512 tokens** after required prompt/prefix, with right truncation, for models whose documented maximum supports it. `paraphrase-multilingual-MiniLM-L12-v2` remains at its documented **128-token** configured maximum and is flagged for truncation. Long-context values above 512 (BGE-M3, GTE, Jina, Qwen/F2LLM/Diba native configs) MUST NOT be used in the primary table unless the reviewer changes this rule. This is a fairness/simplicity default, not a finding that 512 is optimal.
- If a final policy instead allows each model's native cap, every run manifest MUST record the exact cap and the primary table MUST either stratify or clearly flag systems with different caps; models must never be compared under unrecorded length/cap differences. Exact policy is OQ-E02.
- The literal query prompt string and document prompt/prefix string MUST be stored escaped in the manifest and checked against the pinned model config/card. For saved configs with invisible trailing spaces, compare byte-for-byte; do not rely on visual inspection. [M4]–[M18]

### 6.4 System definition and required manifest

A `run_manifest.json` MUST accompany every submitted run and contain at least:

```json
{
  "run_id": "string",
  "benchmark_version": "benchmark-vX.Y.Z",
  "system_id": "string",
  "system_family": "bm25|dense|hybrid|reranked|other",
  "tier": "off_the_shelf|prompt_or_config_tuned_on_dev|trained_on_benchmark_train",
  "track": "primary_native|baseline_norm|baseline_rewrite",
  "model_id": "exact Hugging Face ID or null for BM25",
  "model_revision": "full commit SHA or null",
  "weight_file": "name and SHA-256 or null",
  "tokenizer_id": "string or null",
  "tokenizer_revision": "full commit SHA or null",
  "code_commit": "full commit SHA",
  "license": "SPDX or explicit note",
  "pooling": "last_token|mean|cls|bm25|null",
  "similarity": "cosine|dot|bm25|null",
  "query_template": "exact escaped template",
  "document_template": "exact escaped template",
  "prompt_name": "query|null|other",
  "rewrite_component": {
    "type": "none|deterministic_norm|transliteration|spell_correction|llm_rewrite|composite",
    "version": "string or null",
    "applies_to": "query|query+document|none",
    "rules_or_lexicon_sha256": "string or null",
    "model_id": "string or null",
    "model_revision": "string or null",
    "prompt_template": "string or null",
    "temperature": null,
    "seed": null,
    "rewritten_text_log": "path or null"
  },
  "max_query_tokens": 512,
  "max_document_tokens": 512,
  "truncation_side": "right",
  "dtype": "float32|float16|bfloat16|other",
  "batch_size_query": 1,
  "batch_size_document": 16,
  "framework_versions": {"python": "...", "torch": "...", "transformers": "...", "sentence_transformers": "..."},
  "hardware": {"gpu": "...", "vram_gb": 8, "driver": "...", "cuda": "..."},
  "index": {"type": "exact|ann", "params": {}, "verified_ann_recall_at_5": null},
  "query_independence_attestation": true,
  "submission_date": "YYYY-MM-DD"
}
```

- For BM25, include analyser class/name, tokenizer/token-filter chain, `k1`, `b`, `discountOverlaps`, stopword set identifier, title/body indexing, and any field weights in place of neural fields.
- For `baseline_norm`/`baseline_rewrite`, include the normalization/rewrite function version, rules/lexicon/model hashes, exact prompt/temperature/seed, `applies_to`, and the path to the rewritten-text log; the manifest entry MUST explain which component touches the query and which touches documents. For `primary_native`, `rewrite_component.type` MUST be `none` and `applies_to` MUST be `none`.
- The manifest MUST be immutable for a scored run. Replacing the model revision, template, tokenizer, dtype, or index requires a new `run_id`.

### 6.5 Retrieval and ranking requirements

1. **Complete ranking.** For every query in the evaluated split, a valid run MUST provide one row for every corpus `doc_id` with a finite numeric score (or `rank` plus score), with no duplicates and no missing docs. The harness sorts rows by `(-score, doc_id)` to produce `L_{m,n,v}`. The full ranking is required for primary MRR and Recall metrics.
2. **Exact scoring preferred.** For dense systems with this corpus size, exhaustive exact similarity scoring is the reference. ANN/approximate indexes MAY be used only if declared; the run MUST report the system's ANN candidate recall relative to exact top-`k` on the evaluated queries and the harness MUST use exact exhaustive scoring for official results unless an approved ANN track exists. Coupled with full ranking, exact scoring avoids unmeasured approximation effects.
3. **BM25 index.** Build one index on the frozen corpus under the declared analyser/parameters; do not re-tune `k1`/`b` on test. Default Lucene `k1 = 1.2`, `b = 0.75`, `discountOverlaps = true` is the reference if no other pre-registered choice is approved. [M1]
4. **Query/doc embeddings.** Normalize embeddings as required by the model's native usage (for example, cosine similarity or L2-normalized dot product); use the model card's required pooling. Do not mix pooling or similarity functions across variants.
5. **Run files.** Proposed `rankings.jsonl` records: `run_id`, `query_id`, `doc_id`, `score`, `rank` (the harness recomputes and validates rank). Write one file per run; compress if needed; keep exact double-precision score strings where possible. `scores` must not be rounded in a way that changes ties/ranks.

### 6.6 Tuning, training, and submission classes

- **Dev-only tuning.** Any hyperparameter, prompt choice, truncation length, or threshold tuned on benchmark data MUST use only the `dev` split (or an officially released train split), never test qrels or test scores. Tuned systems MUST be labelled `prompt_or_config_tuned_on_dev`; off-the-shelf runs are `off_the_shelf`.
- **Benchmark-trained systems.** If a train split is released, systems trained on it MUST be labelled `trained_on_benchmark_train` and reported separately from off-the-shelf systems. Training on test needs/queries, test gold docs, or variant metadata is forbidden.
- **No test-time feedback.** For a hidden-test regime, systems receive no test qrels/scores before final submission; submission limits, code review, and a frozen leaderboard snapshot are proposed controls. For a public-test regime, the benchmark card MUST state that public test labels are open to overfitting and must report submission audit rules.
- **Fine-tuning fairness.** If benchmark-trained systems are allowed, the training setup MUST state which splits and variants were used; mixing only some variants into training is a separate system and cannot be compared as an equal-trained baseline. Exact policy is open.

### 6.7 Reporting and reproducibility

- The headline table MUST include, for every run: variant-level Recall@1, Recall@5, MRR; `formal` baseline values (and the `colloquial` baseline value used for the Finglish source-relative gap); per-variant formal-relative gaps; per-variant source-relative gaps (for `colloquial`, `typo`, and `english_mix` equal to the formal-relative gap; for `finglish`, `SourceGap = X(colloquial) − X(finglish)` with the `RegisterGap`/`ScriptGap` decomposition); `MeanGap`; `WorstGap`; 95% paired bootstrap CIs; `N`; and the run manifest ID.
- The baseline table MUST report `baseline_norm` and `baseline_rewrite` rows separately from the `primary_native` headline, with the same metrics, formal-relative and source-relative gaps (including the Finglish `RegisterGap`/`ScriptGap` decomposition), CIs, rewrite change/failure rates, protected-span audit results, and the paired gap change vs the same retriever without rewriting.
- Also report variant/category counts, single- vs multi-gold proportions, overall corpus size, mean/p95 sequence lengths before and after prompt/prefix, truncation counts by variant, tie counts, and any baseline-track differences.
- Report all submitted systems, including failures/incomplete runs, with reasons; do not omit a model because it performs poorly.
- A run is reproducible only if a clean environment using the manifest can regenerate the rankings/scores or exceed a pre-agreed exact-match tolerance and the harness reproduces every metric from the submitted rankings and qrels. The benchmark release MUST publish the scoring protocol and checksums; independent re-scoring is encouraged.

---

## 7. Leakage and contamination prevention

### 7.1 Threat model

Leakage means any information path that lets a system, variant writer, or leaderboard submission exploit the benchmark's construction or labels rather than genuine retrieval ability. Because all five variants share the same gold documents, the most important risks are (a) inferring/using variant or need grouping at inference, (b) variant writing that copies gold answers, and (c) training/test contamination.

### 7.2 Required controls

| # | Threat | Why it invalidates the benchmark | Required control | Verification evidence |
|---|---|---|---|---|
| **L1** | Variant or need labels exposed at inference | A system could group the five variants, share retrieved docs, or use variant-specific logic, inflating robustness | Public queries contain only `query_id` and `text`; IDs opaque/random; shuffled order; no `variant`, `need_id`, `split`, category in input; inference harness passes only those two fields | Schema/harness test; independent audit of query file keys and IDs; run logs showing system reads only public files |
| **L2** | Transductive use of other queries/variants | Retrieving for one variant with knowledge of its four siblings or other test queries is not independent per-query retrieval | Run one-query-independent inference; no cross-query attention/clustering/sharing; system manifest attestation; harness isolates queries or verifies single-vs-batched output equivalence | Code review/attestation; harness test comparing batched vs single-query outputs within tolerance; disqualify violations |
| **L3** | Gold-answer exposure while writing variants | Writers may copy distinctive gold phrases or write variants that only match the answer, making retrieval artificially easy | Variant writers author from the need specification, its `intent_type`/expected answer type, and the frozen source form (`formal`; `colloquial` for `finglish`), not gold passage text; gold IDs judged separately; copy/overlap audit against gold docs | Writer attestation/protocol log; n-gram overlap scan; manual review of flagged overlaps |
| **L4** | Formal anchor copies a gold passage | Even without variants, formal queries could be long passage extracts and let every variant inherit an easy lexical/semantic match | Author formal from a need spec; limit n-gram overlap with gold docs; review longest common substrings; if a brand/policy term is essential, mark it as a legitimate protected term | Automated overlap report and reviewer sign-off |
| **L5** | Candidate models used as generators/judges | Using an evaluated embedding model or its teacher to generate/validate variants can bake target-model preferences or scores into data | Evaluated embedding models and their derivatives MUST NOT be used as variant generators, validators, or LLM judges; if an LLM generator/validator is used, it must be recorded with ID/revision/prompt, and final acceptance is human | Generator/judge inventory; provenance log; human adjudication records |
| **L6** | Model-based validation bias | Raters shown model outputs/preferences may drift; model-assisted naturalness judgement may favour formal-ish text | Human raters blind to model identity and scores; variant-only naturalness protocol hides formal; equivalence protocol shows formal+variant but no model outputs; no model feedback in annotation UI | Protocol version, UI/export fields, rater attestation |
| **L7** | Training-data contamination of benchmark test items | If a model's training data includes the queries, needs, or gold pairs, zero-shot scores and gaps are contaminated | Audit released model training data and known source corpora for n-gram/semantic overlap; require training-data disclosure; if a train split exists, exclude test needs by need and near-duplicate; report audit limitations and label systems with disclosure status | Overlap audit report per model; source/training-data citations; benchmark card disclosure; flag unresolved contamination as `[Unverified]` |
| **L8** | Evaluation-set tuning / leaderboard overfitting | Repeatedly submitting to a public/hidden leaderboard can overfit test gaps | Freeze dev/test; tune only on dev; hidden test accepts limited submissions with final frozen run; public-test leaderboard labels overfitting risk; publish no per-query test diagnostics beyond approved aggregate outputs | Submission log, code/manifest check, hidden-test access controls, policy card |
| **L9** | Split leakage by need or near-duplicate need | Splitting variants of a need across train/test or near-duplicate needs across splits leaks gold answers and inflates scores | Group splits strictly by `need_id`; run near-duplicate need detection across splits; freeze split seed; stratify by scenario rather than random variant | `splits.json` integrity check: no need in two splits; all 5 variants same split; near-duplicate scan report |
| **L10** | Corpus-query circularity / synthetic-doc leakage | If synthetic corpus passages are generated directly from query text, retrieval becomes string matching and gaps shrink artificially | Prefer documents independent of queries; flag `is_synthetic=true`; never generate a corpus doc from the exact query or its variants; audit overlap; use independent need/document creation order | Corpus provenance and synthetic flags; document–query n-gram overlap report; source/licence log |
| **L11** | Benchmark boilerplate / stylistic tells | Repeated templates or variant-specific formatting can let a model exploit surface artifacts unrelated to real users | Use natural, varied wording; avoid shared prefixes/suffixes that identify needs or variants; inspect character/codepoint inventory; no hidden labels; human naturalness review | Surface-artifact audit (character set, length, repeated n-gram frequency by variant) reviewed before freeze |
| **L12** | Prompt/hyperparameter leakage across variants | Per-variant instructions or settings inflate one variant relative to formal | One exact prompt/prefix, rewrite/normalization recipe, and configuration per system for all variants; manifest equality check in harness; no custom prompts supplied with variant labels | Manifest verification and harness assertion that templates do not vary by query |
| **L13** | PII or real customer data leakage | Publishing realistic-looking queries with real names, order IDs, phones, or addresses violates privacy and could leak store data | Use synthetic identifiers; prohibit real personal data in annotation instructions; PII scan + human check; source only public/licensed policy/product text; publish takedown/removal policy | PII scan log; annotator attestation; licence/provenance review |
| **L14** | Evaluation harness peeking/mis-scoring | A system could be scored with the wrong queries, missing docs, or post-hoc metric changes | Public scoring code, immutable qrels/variant map, checksum verification, independent re-score, pre-registered metrics/tie rules, full run logs | Checksums, re-score report, code review; discrepancies block publication |
| **L15** | Licence/provenance leakage into release | Releasing store policies or model prompts without rights can force takedown and invalidate the benchmark | Record source/licence for every doc and query; exclude unclear-licence corpora; publish data licence and third-party notices; legal review before public release | Provenance manifest, licence audit sign-off, benchmark card |
| **L16** | Rewriter uses variant labels, sibling queries, or gold text | A normalization/rewriting baseline could peek at variant identity or gold passages, inflating its apparent gap closure | Rewriter is blind to variant/need/gold/qrels, processes each query independently, is not an evaluated embedding model, and is pinned/logged; rewritten text is audited for protected-span preservation | Manifest/code review; rewritten-text log; protected-span audit; harness test that the rewriter receives only `(query_id, text)` |

### 7.3 Specific leakage rules for this five-way design

1. **Do not let the five-query symmetry be visible to systems.** Keep query order shuffled; do not create a public file where five consecutive rows are the five variants. Query IDs MUST be random.
2. **Do not expose `needs.jsonl`, qrels, or metadata via model prompts.** The prompt wrapper is fixed per model and comes from the model's native format; it MUST NOT include need/variant/category hints.
3. **Gold-set symmetry is intentional but hidden.** Matching the same gold set is required for the paired estimand; exposing it at inference would permit transductive exploitation. Only the evaluator joins qrels after inference.
4. **Variant validation can reveal source text.** Naturalness/interpretability raters for Finglish and typo MUST see the variant alone, without its source form or formal, in the naturalness round; equivalence/constraint rounds compare the variant with its source form (formal for `colloquial`, `typo`, and `english_mix`; colloquial, with formal also visible, for `finglish`) and MUST be recorded under a distinct protocol.
5. **LLM-assisted construction is allowed only with human final control.** If an LLM drafts variants, its outputs MUST be treated as unvalidated drafts; every accepted query MUST pass human validation and adjudication, and the LLM's model/revision/prompt MUST be logged. Evaluated embedding models MUST NOT serve as those LLMs (L5).
6. **Contamination cannot be proven zero for undisclosed pretraining data.** The benchmark card MUST state which training-data audits were possible, which models remain `[Unverified]`, and avoid claiming a model is strictly zero-shot without evidence.

### 7.4 Pre-freeze leakage audit checklist

Before data freeze, the release manager MUST attach evidence for:

- [ ] All keys in `public/queries.jsonl` are exactly `query_id` and `text`; no IDs encode need/variant/relevance.
- [ ] Every need has five queries, one per variant, and all five have the same split and gold set.
- [ ] Every non-formal query's `derived_from` matches the source-form graph (`formal` for `colloquial`, `typo`, `english_mix`; `colloquial` for `finglish`); every need records `intent_type` and `expected_answer_type`; no variant changes the question frame or expected answer type (E1).
- [ ] No need appears in more than one split; no near-duplicate needs across splits (threshold/audit method to be fixed in OQ-H03).
- [ ] Variant-writer and formal-author attestations that gold passage text was not copied; n-gram overlap scan against gold docs is within the approved threshold.
- [ ] No benchmark queries or answer passages appear inside synthetic corpus documents; synthetic documents flagged.
- [ ] Human validation records are complete; all MUST failures are fixed or adjudicated; no `failed` query remains.
- [ ] Generator/judge inventory exists; no evaluated embedding model was used as generator/judge.
- [ ] `baseline_norm`/`baseline_rewrite` components are blind, pinned, and logged; rewritten-text logs and protected-span audit are attached; no evaluated embedding model is used as a rewriter.
- [ ] Corpus/query PII scan and manual spot-check complete; no real customer data.
- [ ] Character/codepoint inventory and repeated-phrase audit confirm no hidden labels, markup, or variant-identifying boilerplate.
- [ ] Model contamination audit reports are filed; unresolved models labelled `[Unverified]` for contamination.
- [ ] Checksums, provenance, benchmark card, and licence notices are complete.
- [ ] Independent re-score of at least one dummy/development run reproduces every metric from rankings + qrels.

---

## 8. Annotation, validation, and adjudication workflow

Exact rater counts, payment, consent, and IAA thresholds are open questions; this section defines the workflow shape.

### 8.1 Stages

1. **Need authoring.** Authors write single-turn support needs and formal anchors from a declared corpus/taxonomy without copying gold passage answers. A domain reviewer checks realism, answerability, and constraint encoding.
2. **Gold judgment.** A separate relevance pass selects `G_n` (binary, possibly multiple docs) against the full corpus using a documented procedure. Gold judgments are frozen before variant validation. The same `G_n` applies to all five variants.
3. **Variant authoring.** Writers receive the need's `intent_type`/expected answer type, constraints, style guide, and the frozen source form: `formal` for `colloquial`, `typo`, and `english_mix`, and the frozen `colloquial` query (with `formal` available) for `finglish`. They do NOT receive gold passage text. Authoring follows the derivation graph: `formal` is frozen first, then `colloquial`, then `finglish`; `typo` and `english_mix` derive from `formal` (§3.1.1). Each writer records edit evidence, including the `colloquial_token` → `finglish_token` mapping for Finglish. To avoid anchoring, at least one variant per need SHOULD be authored by a second writer when resources allow (open decision).
4. **Independent naturalness/interpretability review.** Raters see each non-formal variant alone in randomized order, without its source form, formal, labels beyond the named style they are evaluating, model outputs, or expected scores. They rate naturalness/register/interpretability and flag errors.
5. **Equivalence/intent/constraint review.** Raters see one variant side-by-side with its frozen source form (formal for `colloquial`, `typo`, and `english_mix`; colloquial, with formal also visible, for `finglish`), plus the need's `intent_type`/expected answer type and constraint list. They verify E1–E5, in particular that intent, question frame, and expected answer type are preserved (for example, a conditions request did not become a how-to request), and check protected spans. They do not see model scores.
6. **Automated audits.** Schema validation, source-form provenance checks (`derived_from` against §3.1.1), intent-field presence checks, deterministic edit-script inversion for typo, script/codepoint checks, protected-span preservation checks, n-gram overlap checks, five-variant completeness, split integrity, and duplicate checks.
7. **Adjudication.** All disagreements, MUST failures, and automated flags go to a blinded adjudicator (or panel) with final accept/reject and reason. Rejected items are revised and revalidated or removed with all five variants removed together; a need cannot remain with four variants.
8. **Freeze and checksum.** Only needs with exactly five passing variants and signed-off leakage audit enter the frozen release.

### 8.2 Proposed acceptance criteria (not decided)

| Criterion | Proposed threshold | Status |
|---|---|---|
| Structural integrity | 100% of answerable needs have exactly five unique variants, one per variant ID; 0 schema errors; 0 split/gold mismatches | Proposed |
| MUST-level intent, equivalence, and constraint preservation | 100% of released variants pass adjudicated intent-preservation (E1), equivalence, and constraint checks, including comparison against the declared source form; any residual disagreement is adjudicated and documented | Proposed |
| Blind meaning/acceptance rating | Per non-formal variant: at least 90% of released items accepted by pooled blind review, with a pre-specified lower confidence bound (for example, Wilson 95% lower bound ≥ 0.85); failed items fixed or dropped | Proposed |
| Naturalness / register (where applicable) | Mean ≥ 4.0/5 and no more than 5% of rated items ≤ 2/5 for `colloquial`, `finglish`, `english_mix`; typo: ≥ 90% interpretable and reads as accidental; thresholds may vary by variant after pilot | Proposed |
| Inter-rater agreement | Pre-register the statistic (e.g., Krippendorff's α or Gwet's AC1) and minimum acceptable agreement per rating dimension; do not freeze data below the agreed threshold | Open (OQ-D07) |
| Leakage overlap | 0 flagged copied gold passages; maximum n-gram overlap threshold fixed by OQ-H03 and applied uniformly; 0 PII hits after adjudication | Proposed |
| Size / precision | Pilot minimum and final test target N fixed from power analysis; proposed pilot ≥30 needs and final test ≥100 needs (500 test queries), with category coverage targets | Proposed (OQ-D01) |

### 8.3 Rater qualifications, consent, and data handling

- Raters MUST be adult Persian readers with documented Iranian Persian competence; `finglish` and `colloquial` raters MUST be fluent readers of those forms. Whether non-Iranian Persian speakers may rate is open.
- Raters MUST receive written guidelines, calibration examples, a short qualification task, and a channel to flag ambiguous cases. Calibration examples MUST NOT come from test gold data.
- Rater IDs MUST be pseudonymous; no real names, phone numbers, emails, or payment details in released validation files.
- Informed consent, fair compensation, and ethics/IRB review requirements are open and MUST be resolved before human annotation begins. If validation files are released, consent MUST cover de-identified release of ratings/notes.

---

## 9. Release, versioning, and change control

- Change log: **v1.0.0 (2026-12-25)** — initial frozen specification after reviewer sign-off of the source-form graph (§3.1.1), the intent invariant (E1 and associated schema/validation rules), and source-relative gaps (§5.4); records the accepted Finglish single-spelling-convention limitation (§3.4).
- Version format: `benchmark-vMAJOR.MINOR.PATCH`. A MAJOR change alters the corpus snapshot, need set, variant rules, gold judgments, or primary metric definitions; a MINOR change adds documentation/slices without changing scores; a PATCH change fixes metadata without changing any text, gold set, ranking, or score.
- Once any test qrels/scores are public, editing individual test items in place is forbidden; corrections require a new version and a changelog entry.
- The corpus snapshot, splits, qrels, schemas, prompts/protocol, and scoring code MUST be archived with persistent identifiers (for example, a Zenodo/OSF release and repository tag) once approved. Exact host/repository licence is open.
- The benchmark card MUST list known limitations, contamination status, licence terms of data and code, citation, contact, and takedown process.
- Deprecation of an old version MUST keep old files accessible for reproducibility unless a legal/privacy takedown requires removal; any takedown should be documented in the changelog.

---

## 10. Open decisions

Every unresolved choice is tracked in `docs/stage-0/open-questions.md` with an ID (`OQ-...`), options, a non-binding lean, and blocking status; that file also contains a pilot triage for the 30-need × 5-variant pilot. The most blocking items for Stage 1 are: corpus source/licence and scope; need count/pilot size; formal/Finglish/typo/English-mix boundary conventions (especially digits, protected spans, and typo counts); annotation protocol/IAA thresholds; prompt/format decisions for Diba, Qwen, and Tooka; the primary track and normalization/rewriting baseline policy (OQ-E01, OQ-E08, OQ-E09); sequence-length policy; model shortlist/licences; test visibility and contamination audit rules; and quality-gate thresholds.

---

## 11. Source references used in this specification

`[RW#]` references are listed in full in `docs/stage-0/related-work.md` §8; `[M#]` references are listed in full in `docs/stage-0/models.md` §9. All URLs were accessed on 2026-12-25.

- **[RW1]** FaMTEB, arXiv:2502.11571v2 — <https://arxiv.org/abs/2502.11571v2>
- **[RW3]** FaMTEB/MCINext Hugging Face organisation and dataset cards — <https://huggingface.co/MCINext>
- **[RW9]** ganjeh repository — <https://github.com/Abolfazlrwm/ganjeh>
- **[RW10]** ganjeh frozen benchmark README, commit `b8380bc05c260edd172d966e84badd7a9d0ef85e` — <https://github.com/Abolfazlrwm/ganjeh/blob/b8380bc05c260edd172d966e84badd7a9d0ef85e/eval/README.md>
- **[RW13]** MiLQ, arXiv:2505.16631v2 — <https://arxiv.org/abs/2505.16631>
- **[RW15]** CMR-IR, arXiv:2612.23682v1 — <https://arxiv.org/abs/2612.23682>
- **[RW29]** Ranjbar & Baghbani, Robust Multilingual RAG under Query Perturbations: An English-Persian Benchmark, JAIDM 14(4), 2026 — <https://jad.shahroodut.ac.ir/article_3856.html>
- **[M1]** Apache Lucene 9.12 `BM25Similarity` documentation — <https://lucene.apache.org/core/9_12_0/core/org/apache/lucene/search/similarities/BM25Similarity.html>
- **[M2]** Apache Lucene 9.12 `PersianAnalyzer` documentation — <https://lucene.apache.org/core/9_12_0/analysis/common/org/apache/lucene/analysis/fa/PersianAnalyzer.html>
- **[M4]** `Yaldat/Yalda-Embedding` model card and configs — <https://huggingface.co/Yaldat/Yalda-Embedding>
- **[M5]** `Qwen/Qwen3-Embedding-0.6B` model card and configs — <https://huggingface.co/Qwen/Qwen3-Embedding-0.6B>
- **[M6]** `codefuse-ai/F2LLM-v2-0.6B` model card and configs — <https://huggingface.co/codefuse-ai/F2LLM-v2-0.6B>
- **[M7]** `Dibachain/Diba-Embed` model card and configs — <https://huggingface.co/Dibachain/Diba-Embed>
- **[M8]** `BAAI/bge-m3` model card and configs — <https://huggingface.co/BAAI/bge-m3>
- **[M9]** `intfloat/multilingual-e5-small` model card and configs — <https://huggingface.co/intfloat/multilingual-e5-small>
- **[M10]** `intfloat/multilingual-e5-base` model card and configs — <https://huggingface.co/intfloat/multilingual-e5-base>
- **[M11]** `intfloat/multilingual-e5-large` model card and configs — <https://huggingface.co/intfloat/multilingual-e5-large>
- **[M12]** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` model card and configs — <https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2>
- **[M13]** `jinaai/jina-embeddings-v3` model card and configs — <https://huggingface.co/jinaai/jina-embeddings-v3>
- **[M14]** `Alibaba-NLP/gte-multilingual-base` model card and configs — <https://huggingface.co/Alibaba-NLP/gte-multilingual-base>
- **[M15]** `PartAI/Tooka-SBERT` model card and configs — <https://huggingface.co/PartAI/Tooka-SBERT>
- **[M16]** `PartAI/Tooka-SBERT-V2-Large` model card and configs — <https://huggingface.co/PartAI/Tooka-SBERT-V2-Large>
- **[M17]** `PartAI/Tooka-SBERT-V2-Small` model card and configs — <https://huggingface.co/PartAI/Tooka-SBERT-V2-Small>
- **[M18]** `heydariAI/persian-embeddings` model card and configs — <https://huggingface.co/heydariAI/persian-embeddings>
- **[M20]** `MCINext/Hakim` model card — <https://huggingface.co/MCINext/Hakim>
