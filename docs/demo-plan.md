# Public demo plan (no code) — Persian online-store support retrieval

**Status:** DRAFT for review, 2026-12-27. No demo code, commit, push or deployment yet. Limits and model sizes checked on 2026-12-27. This is an illustrative demo of the diagnostic results, not a benchmark release.

## Purpose and non-goals

Show one free-text query, the top-3 synthetic passages, and how the frozen Finglish-to-Persian rewrite changes (or does not change) retrieval. The demo gives no answer synthesis, no benchmark headline, no accounts, no leaderboard and no claim of confirmatory results.

## Page contents and flow

1. **Persistent notice (top and footer), Persian primary with a short English line:** «این یک فروشگاه خیالی است. قطعه‌های متنی ساختگی‌اند و نتایج این صفحه مقدماتی و بررسی‌نشده‌اند؛ این نمایش یک ارزیابی معیار نیست.» Also: «نتایج ممکن است نادرست باشند.»
2. **Query box:** one RTL free-text field (Persian or Finglish) and a «جست‌وجو» button; no history, no prefill, no account. Helper text: «فقط پرسش خود را بنویسید؛ لطفاً نام، شماره تماس، کد سفارش یا سایر اطلاعات شخصی را وارد نکنید.» A short caption names the single frozen model/revision and states that rewrite settings are fixed and outputs are not hand-corrected. Include 2–3 clickable example queries (one Finglish, one Persian-script) as optional conveniences.
3. **Route display:** follow the frozen wrapper exactly. ASCII-Latin-only input → show «پرسش شما (فینگلیش)» beside «بازنویسی خودکار (فارسی)». Persian-script input is pass-through: show one notice «ورودی فارسی است؛ بازنویسی تغییری نداد» and one result list. Mixed/unsupported input keeps the wrapper's pass-through/failure status and shows it plainly; never guess or edit the rewrite.
4. **Top-3 results:** for Finglish, show two clearly labelled columns/sections, «نتایج بدون بازنویسی» (raw query) and «نتایج با بازنویسی» (rewritten query), each with rank 1–3, passage title, full passage text and doc ID. On mobile the two lists stack. Persian-script queries show one top-3 list only. No scores or metric claims are needed on the page; if shown, label them diagnostic.
5. **«پاسخ اشتباه است» button:** one button under each top-3 list. Clicking it is **client-side only**: it marks the list locally and opens an optional feedback panel; it sends no request by default. The panel has an **unchecked** opt-in box («ذخیرهٔ این پرسش برای بهبود نمایش») and an «ارسال» button disabled until the box is checked. If the visitor closes the panel or leaves the box unchecked, nothing is sent or stored (not even the fact that the button was clicked). On opt-in send, store only the minimal record below in a private, maintainer-only store; confirm locally with «ثبت شد» (no identifier is kept, so individual deletion is not possible; delete-all is the retention control).
6. **About footer:** link to the repository README, licence/NOTICE and a short limits note: synthetic corpus, fictional store, unreviewed/preliminary rankings, single Finglish convention, untuned off-the-shelf rewrite with known mistransliterations.

## Privacy and data handling (default: no logging, no storage)

- **Normal query handling:** query and results stay in memory for the response only. No database write, no cookies, no localStorage/sessionStorage, no accounts, no analytics/pixels, no query in URLs, no third-party scripts or fonts that receive the query. The server must not print or log query text, rewritten text, payloads or exception bodies containing them; disable framework telemetry/analytics where configurable and use a generic error message.
- **Opt-in record whitelist:** original query text; rewritten text; route/mode; the two top-3 lists' doc IDs and ranks; which list/item was marked wrong; UTC date/time; a random record ID. Do **not** collect or store name, email, phone, order code, account/user ID, IP address, user-agent, cookies, referrer, or free-text comments. The UI warns users not to type personal identifiers into the query; records are kept separate from operational logs.
- **Platform caveat:** hosting providers may generate infrastructure access logs (often including IP addresses) outside application control. Check provider settings before launch, keep retention minimal where configurable, and disclose provider-level logging honestly in a short privacy note; do not claim that the platform keeps no logs.

## Free hosting comparison (checked 2026-12-27)

Local pinned snapshots: **bge-m3 = 2.29 GB** (weights file 2.27 GB); **multilingual-e5-small = 493 MB** (weights file 471 MB). Both are fp32 PyTorch snapshots; no quantized artifacts exist yet.

| Option | Current free limits | bge-m3 | multilingual-e5-small |
|---|---|---|---|
| **Hugging Face Spaces — Gradio on ZeroGPU** | Free for personal accounts in good standing (verified email, account older than 30 days), up to 2 ZeroGPU Spaces. Shared NVIDIA RTX PRO 6000 Blackwell: default half GPU = 48 GB VRAM (full 96 GB at 2× quota). Daily GPU quotas by visitor tier: unauthenticated 2 min, free HF account 5 min, PRO 40 min (reset 24 h after first use); queue priorities apply. Ephemeral disk; free hardware sleeps when unused. Gradio only; Python 3.12/3.10 and PyTorch 2.8+. Static Spaces are free; creating a non-ZeroGPU Gradio/Docker Space needs paid PRO ($9/mo; CPU Basic 2 vCPU/16 GB). | **Fits:** precompute the 30 passage vectors; encode only the query on GPU. Accept cold start, queue and visitor quota. | **Fits**, but has the same queue/quota and adds no benefit over Streamlit for this demo. |
| **Streamlit Community Cloud** | Free apps from a GitHub repo. Published resource limits (docs say as of Feb 2024, subject to change): 0.078–2 CPU cores, 690 MB–2.7 GB RAM, up to 50 GB storage. CPU only. Sleeps after 12 h without traffic; any visitor can wake it. | **Not viable:** weights alone leave <0.5 GB of the 2.7 GB maximum for Python/PyTorch/runtime, and there is no GPU. | **Likely fits, needs a pre-launch check:** precompute the 30 passage vectors; expected peak RSS below 2.7 GB, but measure it with pinned CPU wheels and a few concurrent sessions. Query encoding is CPU-only. |
| **Render Free web service** | 0.1 CPU, 512 MB RAM, 750 free instance hours/month; spins down after 15 min idle (~1 min cold start); ephemeral disk; single instance. Static sites are free but have no server runtime. | **Not viable** (needs >2 GB just for weights). | **Not viable with this snapshot:** the 471 MB weight file alone exceeds 512 MB RAM; would require a much smaller quantized artifact or different model (new work, not this plan). |

Sources: `huggingface.co/docs/hub/spaces-overview`, `.../spaces-zerogpu`, `.../spaces-gpus`, `.../spaces-storage`, `huggingface.co/pricing`; `docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app`; `render.com/docs/free`, `render.com/docs/compute-plans`. Google Cloud Run was not included in this pass: its pricing/free-tier pages returned HTTP 403 on 2026-12-27, and it needs a separate billing-enabled check if desired.

**Recommendation.** For a small, lowest-risk free launch, use **Streamlit Community Cloud with multilingual-e5-small**, conditional on a private staging memory/startup check. If showing **bge-m3** is required, the only free option checked that fits is **HF Spaces Gradio on ZeroGPU**, conditional on an eligible aged free HF account, accepting visitor GPU quotas, queueing and cold starts. Keep one model per first version; do not use bge-m3 on Streamlit Cloud or Render Free.

## Before public launch (after separate approval)

- Approve the model/host pair, the Persian page copy and the privacy/opt-in text; no code until then.
- Staging checks: peak RAM and cold start (Streamlit path) or ZeroGPU eligibility, quota and queue behaviour (bge-m3 path); verify the «پاسخ اشتباه است» button makes no request unless opt-in is checked; verify opt-in payload has only whitelisted fields; verify logs/telemetry contain no query text; check RTL/mobile layout and the fictional-store/preliminary notices.
- Confirm repository licence/NOTICE links and model attribution; then stop for deployment approval. No publish, push or deploy before that approval.
