# Local preliminary demo — Persian online-store support retrieval

**Status: PRELIMINARY / UNREVIEWED — local demo only; not deployed.**

This folder follows `docs/demo-plan.md` for the local demo of the Harjoor
retrieval diagnostics with **bge-m3** and a **Gradio** UI prepared for a future
Hugging Face **ZeroGPU** Space. It is an illustrative demo, **not** a benchmark
evaluation. The store is fictional, the 30 passages are synthetic (CC0-1.0),
and all rankings are preliminary and unreviewed.

## Run locally

Prerequisites already present in this workspace:

- Python 3.12 with PyTorch (CPU) / `sentence-transformers` available.
- Gradio installed in the ignored `.venv` (`--system-site-packages`):
  `.\.venv\Scripts\python.exe -m pip install "gradio==6.34.0"`.
- Local pinned bge-m3 snapshot under
  `stage-2/exploratory/models/bge_m3/` (revision
  `5617a9f61b028005a4858fdac845db406aefb181`).
- Local ignored rewriter vendor files under
  `stage-2/baseline_rewrite/vendor/elektito-finglish/` (restored by
  `stage-2/baseline_rewrite/setup_rewriter.py` if absent).

1. Precompute the static normalized passage vectors (already generated at
   `demo/data/passages_bge_m3.npz`, about 116 KB):

   ```powershell
   python -X utf8 demo/precompute_passages.py
   ```

2. Start the local app (loads the model once on CPU, ~12–17 s, ~2.3 GB RAM):

   ```powershell
   .\.venv\Scripts\python.exe -X utf8 demo/app.py
   ```

3. Open **http://127.0.0.1:7860** in a browser. Use `DEMO_PORT` or `DEMO_HOST`
   to override the local bind address. The server binds to `127.0.0.1` only and
   never creates a public share link.

## What the page does

- Persistent fictional-store / preliminary / UNREVIEWED notice at the top and
  in the footer, in Persian with a short English line, plus
  «نتایج ممکن است نادرست باشند.» and the site privacy/limits note.
- One RTL free-text query box («پرسش شما (فارسی یا فینگلیش)»), a «جست‌وجو»
  button, Enter-to-submit (a small client-side shortcut clicks the normal
  search button; Shift+Enter is not intercepted), no account, no history, and
  no prefill.
- **Five supported topics** — سفارش‌ها, بازگشت کالا, پرداخت و بازگشت وجه,
  ارسال و تحویل, and ضمانت و خدمات پس از فروش (six frozen passages each) —
  shown with one clickable example query per topic (four Persian-script, one
  Finglish). A visible note states that questions outside these five topics
  still return the nearest three passages even when no suitable answer exists.
- Query pipeline is the frozen one, unchanged:
  `baseline_norm.normalize_text` → `rewriter.rewrite_query` (baseline-norm-v1
  and elektito/finglish wrapper v1.5.1, commit `b7125029`, untuned off-the-shelf
  rewriter). Outputs are not hand-corrected.
- **ASCII-Latin-only (Finglish):** shows «پرسش شما (فینگلیش)» beside
  «بازنویسی خودکار (فارسی)», then two labelled top-3 lists («نتایج بدون
  بازنویسی» for the raw query and «نتایج با بازنویسی» for the rewritten query).
- **Persian-script pass-through:** shows «ورودی فارسی است؛ بازنویسی تغییری
  نداد» and one top-3 list. Mixed inputs containing Arabic-script letters
  follow the wrapper's `passthrough_arabic_script` route and show the status
  plainly.
- **Unsupported / failure:** follows the wrapper's `failure` status plainly and
  shows one list using the wrapper's unchanged normalized text as fallback;
  never guesses or edits a rewrite.
- Every top-3 item shows rank 1–3, full passage title, full passage text and
  doc ID. Scores are not shown on the page. The two lists stack on mobile.
- Under each list is a «پاسخ اشتباه است» button. Clicking it is **client-side
  only**: it marks that list locally and reveals a plain link to open a new
  GitHub issue (`https://github.com/Neurogenix1/Harjoor/issues/new`). There is
  no opt-in checkbox, send button, or feedback panel. The warning states that
  GitHub issues are public and must not contain names, phone numbers, order
  codes, addresses, or other personal data. The link contains no query text; it
  only leaves the app if the user clicks it, and nothing is sent or stored by
  the page.
- The API docs/footer links and Gradio run history are disabled
  (`footer_links=[]`, `run_history=False`, `pwa=False`, `mcp_server=False`,
  `enable_monitoring=False`).

## Frozen retrieval configuration

- Model: `BAAI/bge-m3` @ `5617a9f61b028005a4858fdac845db406aefb181`, fp32.
- Documents: 30 raw frozen passages from
  `stage-1/templates/public/corpus.jsonl`; indexing text is `title + "\n" +
  text` (no rewrite, no document normalization); CLS pooling, L2-normalized
  float32 vectors of dimension 1024, `max_seq_length=512`, right padding,
  batch size 16, no query/document prefixes.
- Query encoding: one query (or two for the before/after Finglish view) per
  request, batch size 1, normalized; passage vectors are precomputed once into
  `demo/data/passages_bge_m3.npz` with corpus SHA-256, model ID and revision
  recorded inside.
- Top-3: exact cosine similarity (dot product of normalized vectors), ranked by
  score descending then `doc_id` ascending. No tuned retrieval parameters.
- Local sanity check against the frozen `runs/test_v1` bge-m3 after-rewrite
  rankings: all 25 queries produced identical top-3 doc IDs and matching
  pipeline route/status/rewritten text; maximum score difference `2.4e-7`.
  This checks implementation parity only; `test_v1` remains contaminated and
  non-confirmatory.

## Privacy and logging

- No query text, rewritten text, results, payload or exception body is printed
  or logged by the app. Unexpected errors return a generic HTML message; the
  exception is swallowed without a traceback.
- No database writes, no cookies, no `localStorage`/`sessionStorage` for
  queries, no accounts, no analytics/pixels, no query in URLs, no third-party
  scripts or fonts used by the app. `GRADIO_ANALYTICS_ENABLED=False`,
  `HF_HUB_DISABLE_TELEMETRY=1` and `DO_NOT_TRACK=1` are set before importing
  Gradio/Hugging Face libraries, and `analytics_enabled=False` is passed to
  `gr.Blocks`.
- Network requests only go to the local Gradio server; Gradio's built-in run
  history and footer/API links are disabled. The only external link in the
  results area is the optional GitHub issue link revealed by «پاسخ اشتباه است»;
  it is a normal user-initiated navigation to GitHub and carries no query data.
- Platform caveat: on a real host, infrastructure access logs (often including
  IP addresses) may be produced outside application control. The footer
  discloses this instead of claiming the platform keeps no logs.

## ZeroGPU readiness (not deployed)

`demo/app.py` is structured for a future HF Spaces Gradio ZeroGPU deployment
but **no Space has been created and nothing has been deployed**:

- `import spaces` is optional; local CPU runs work without the `spaces`
  package.
- When `spaces` is installed and the runtime reports `ACCELERATOR=zero`, the
  model is loaded on `cuda` at module level (as ZeroGPU requires) and only
  query encoding runs inside `@spaces.GPU(duration=30)`. Passage vectors are
  precomputed, so each request needs a single short GPU call (two query texts
  in the Finglish view are encoded in that one call).
- The frozen `baseline_norm.py`, `rewriter.py` and pinned vendor data, the
  frozen corpus, `demo/demo_core.py`, `demo/data/passages_bge_m3.npz` and
  `demo/app.py` must be included in a future Space; the 2.27 GB bge-m3 weights
  can be downloaded by `demo_core.load_bge_m3` from the pinned Hub revision at
  cold start if the local snapshot is absent. This has not been tested on a
  Space and is out of scope for this local run.
- ZeroGPU compatibility requires a Gradio SDK Space with ZeroGPU hardware,
  PyTorch 2.8+ and Python 3.12.12/3.10.13 per Hugging Face docs; account
  eligibility and quotas were not tested.

## Files

- `demo/app.py` — Gradio UI, five-topic examples, handlers, RTL CSS,
  client-side-only wrong-answer marking with a GitHub issue link, optional
  ZeroGPU wrapper.
- `demo/demo_core.py` — frozen corpus/model/pipeline/retrieval logic.
- `demo/precompute_passages.py` — offline script that generated
  `demo/data/passages_bge_m3.npz`.
- `demo/data/passages_bge_m3.npz` — precomputed normalized passage vectors with
  corpus SHA-256, model revision, sequence length and doc IDs.

## Out of scope / known limits

- This `demo/` folder is committed and pushed to `main` (preliminary); the
  previous release tag `v0.1.0` is unchanged. Not deployed: no public URL, no
  Space, no Share link, no feedback backend/storage; wrong-answer reports
  happen only if a user chooses to open a GitHub issue.
- Known blockers remain for any confirmatory claims: `test_v1` is contaminated
  and unreviewed, human validation is incomplete, and provenance/licence
  follow-ups in `NOTICE` remain open.
