# -*- coding: utf-8 -*-
"""Local preliminary demo — Persian online-store support retrieval (Harjoor).

This Gradio app follows docs/demo-plan.md for a local, non-deployed demo:
- single frozen model: BAAI/bge-m3 @ 5617a9f61b028005a4858fdac845db406aefb181
- frozen query pipeline: baseline_norm.normalize_text -> rewriter.rewrite_query
- raw frozen corpus; precomputed normalized passage vectors for the 30 passages
- top-3 exact cosine retrieval; tie-break score desc, doc_id asc
- Persian RTL UI with persistent fictional-store / preliminary / UNREVIEWED notices
- five supported topics with clickable example queries (one Finglish); other
  questions still return the nearest passages even when no answer exists

Privacy by default: no query logging, no storage, no accounts, no analytics.
The wrong-answer action is client-side only: it marks the list locally and
reveals a plain link to open a GitHub issue (public; no personal data).

ZeroGPU compatibility: when the `spaces` package is available and the Space
runtime reports ACCELERATOR=zero, the model is placed on CUDA at module level
and only query encoding is wrapped in @spaces.GPU. Local runs stay on CPU.
"""
from __future__ import annotations

import html
import os
import sys
from functools import partial
from pathlib import Path

# Disable framework telemetry before importing Gradio / Hugging Face libraries.
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")

DEMO_DIR = Path(__file__).resolve().parent
if str(DEMO_DIR) not in sys.path:
    sys.path.insert(0, str(DEMO_DIR))

import demo_core  # noqa: E402
import gradio as gr  # noqa: E402

try:  # Optional: only installed on Hugging Face Spaces / ZeroGPU runtimes.
    import spaces  # type: ignore
except Exception:  # pragma: no cover - local environment has no spaces package
    spaces = None


# ---------------------------------------------------------------------------
# Frozen model, corpus, and precomputed passage vectors
# ---------------------------------------------------------------------------

def _initial_device() -> str:
    if spaces is not None and os.environ.get("ACCELERATOR") == "zero":
        # HF ZeroGPU: models must be placed on CUDA at module level; PyTorch
        # CUDA emulation handles startup outside @spaces.GPU calls.
        return "cuda"
    return "cpu"


DOCS = demo_core.load_corpus()
PASSAGE_EMBEDDINGS = demo_core.load_passage_embeddings(DOCS)
DEVICE = _initial_device()
MODEL = demo_core.load_bge_m3(DEVICE)


def _encode_texts_local(texts: list[str]):
    """Encode 1-2 texts on CPU (or whatever device the local model uses)."""
    return [demo_core.encode_query(MODEL, text) for text in texts]


if spaces is not None:
    @spaces.GPU(duration=30)
    def encode_texts(texts: list[str]):
        return _encode_texts_local(texts)
else:
    def encode_texts(texts: list[str]):
        return _encode_texts_local(texts)


# ---------------------------------------------------------------------------
# Page copy
# ---------------------------------------------------------------------------

REPO_URL = "https://github.com/Neurogenix1/Harjoor"
README_URL = f"{REPO_URL}/blob/main/README.md"
LICENSE_URL = f"{REPO_URL}/blob/main/LICENSE"
NOTICE_URL = f"{REPO_URL}/blob/main/NOTICE"
ISSUE_URL = f"{REPO_URL}/issues/new"

# The frozen corpus has exactly five topics (six passages each). One example is
# Finglish; the other four are Persian-script pass-through queries.
TOPIC_EXAMPLES = (
    {
        "key": "orders",
        "title": "سفارش‌ها",
        "query": "چگونه می‌توانم وضعیت سفارش خود را پیگیری کنم؟",
        "latin": False,
    },
    {
        "key": "returns",
        "title": "بازگشت کالا",
        "query": "شرایط بازگرداندن کالا چیست؟",
        "latin": False,
    },
    {
        "key": "payments",
        "title": "پرداخت و بازگشت وجه",
        "query": "بازگشت وجه سفارش لغوشده چقدر طول می‌کشد؟",
        "latin": False,
    },
    {
        "key": "shipping",
        "title": "ارسال و تحویل",
        "query": "chejuri adres tahvile sefaresham ro avaz konam?",
        "latin": True,
    },
    {
        "key": "warranty",
        "title": "ضمانت و خدمات پس از فروش",
        "query": "ضمانت تعمیر لوازم برقی چند ماه است؟",
        "latin": False,
    },
)
EXAMPLE_FINGLISH = next(topic["query"] for topic in TOPIC_EXAMPLES if topic["latin"])
EXAMPLE_PERSIAN = TOPIC_EXAMPLES[0]["query"]

PERSIAN_NOTICE = (
    "این یک فروشگاه خیالی است. قطعه‌های متنی ساختگی‌اند و نتایج این صفحه "
    "مقدماتی و بررسی‌نشده‌اند؛ این نمایش یک ارزیابی معیار نیست."
)
PERSIAN_NOTICE_2 = "نتایج ممکن است نادرست باشند."
ENGLISH_NOTICE = (
    "This is a fictional store. Passages are synthetic; results are preliminary "
    "and unreviewed. This is not a benchmark evaluation. Results may be wrong."
)


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


TOP_BANNER_HTML = f"""
<div class="hj-top-banner" role="note" dir="rtl">
  <p class="hj-banner-fa"><strong>{_esc(PERSIAN_NOTICE)}</strong> {_esc(PERSIAN_NOTICE_2)}</p>
  <p class="hj-banner-en hj-en" dir="ltr" lang="en">{_esc(ENGLISH_NOTICE)}</p>
</div>
"""

HEADER_HTML = """
<header class="hj-header" dir="rtl">
  <div class="hj-kicker">نمایش مقدماتی — بررسی‌نشده</div>
  <h1 class="hj-title">جست‌وجوی پاسخ‌های پشتیبانی در یک فروشگاه خیالی</h1>
  <p class="hj-subtitle">یک پرسش فارسی یا فینگلیش بنویسید تا سه قطعهٔ برترِ بازیابی‌شده و اثر بازنویسی خودکار را ببینید. این صفحه پاسخ تولید نمی‌کند، حساب کاربری ندارد و رتبه‌بندی آن ارزیابی معیار نیست.</p>
</header>
"""

QUERY_META_HTML = f"""
<div class="hj-query-meta" dir="rtl">
  <p class="hj-helper">فقط پرسش خود را بنویسید؛ لطفاً نام، شماره تماس، کد سفارش یا سایر اطلاعات شخصی را وارد نکنید.</p>
  <p class="hj-caption">مدل ثابت: <code dir="ltr">BAAI/bge-m3</code> با بازبینی <code dir="ltr">5617a9f61b028005a4858fdac845db406aefb181</code>؛ تنظیمات بازنویسی ثابت است و خروجی‌های بازنویسی به‌صورت دستی اصلاح نمی‌شوند.</p>
</div>
"""

EXAMPLES_LABEL_HTML = """
<div class="hj-examples-label" dir="rtl">پنج موضوع پشتیبانی‌شده — برای دیدن نتیجه‌ها روی نمونه‌پرسش هر موضوع کلیک کنید (یک نمونه فینگلیش):</div>
"""

TOPICS_NOTE_HTML = """
<div class="hj-topics-note" role="note" dir="rtl"><strong>توجه:</strong> پرسش‌های خارج از این پنج موضوع هم همچنان سه قطعهٔ نزدیک‌تر را برمی‌گردانند، حتی اگر پاسخ مناسبی در پیکره وجود نداشته باشد. این صفحه پاسخ تولید نمی‌کند و نتیجه‌ها ممکن است نادرست باشند.</div>
"""

INITIAL_RESULTS_HTML = """
<div class="hj-placeholder" dir="rtl" role="status">
  <p>برای شروع، پرسش خود را در کادر بالا بنویسید و «جست‌وجو» را بزنید، یا یکی از نمونه‌پرسش‌های پنج موضوع پشتیبانی‌شده را انتخاب کنید.</p>
  <p class="hj-placeholder-small">برای ورودی فینگلیش، پرسش شما و بازنویسی خودکار آن کنار هم نمایش داده می‌شوند و هر کدام فهرست سه‌تایی جداگانه دارد. برای ورودی فارسی، فقط یک فهرست سه‌تایی نمایش داده می‌شود.</p>
  <p class="hj-placeholder-small">پرسش‌های خارج از این پنج موضوع هم سه قطعهٔ نزدیک‌تر را برمی‌گردانند، حتی اگر پاسخ مناسبی در پیکره وجود نداشته باشد.</p>
</div>
"""

EMPTY_QUERY_HTML = """
<div class="hj-message" dir="rtl" role="status">لطفاً یک پرسش بنویسید.</div>
"""

GENERIC_ERROR_HTML = """
<div class="hj-error" dir="rtl" role="alert"><strong>خطایی رخ داد.</strong> پرسش شما پردازش نشد. لطفاً دوباره تلاش کنید. هیچ اطلاعاتی از پرسش شما ذخیره یا ثبت نشد.</div>
"""

FOOTER_HTML = f"""
<footer class="hj-footer" id="hj-about" dir="rtl">
  <div class="hj-footer-notice" role="note">
    <p><strong>یادآوری:</strong> {_esc(PERSIAN_NOTICE)} {_esc(PERSIAN_NOTICE_2)}</p>
    <p class="hj-en" dir="ltr" lang="en">{_esc(ENGLISH_NOTICE)}</p>
  </div>
  <div class="hj-footer-grid">
    <section>
      <h4>دربارهٔ این نمایش</h4>
      <p>این صفحه یک نمایش مقدماتی از بازیابی پاسخ‌های پشتیبانی برای یک فروشگاه اینترنتی <strong>خیالی</strong> است. پیکرهٔ نمایش از ۳۰ قطعهٔ متنی <strong>ساختگی</strong> (CC0-1.0) تشکیل شده و رتبه‌بندی‌های آن مقدماتی و بررسی‌نشده‌اند؛ بنابراین ارزیابی معیار یا نتیجهٔ تأییدشده نیستند. این صفحه پاسخ تولید نمی‌کند، امتیاز معیار نشان نمی‌دهد و جدول امتیاز یا حساب کاربری ندارد.</p>
    </section>
    <section>
      <h4>محدودیت‌ها</h4>
      <ul>
        <li>پیکرهٔ ساختگی و فروشگاه خیالی؛ رتبه‌بندی‌ها مقدماتی و بررسی‌نشده‌اند.</li>
        <li>فقط پنج موضوع (سفارش‌ها، بازگشت کالا، پرداخت، ارسال، ضمانت) در پیکره پوشش داده شده‌اند؛ پرسش‌های خارج از این پنج موضوع هم سه قطعهٔ نزدیک‌تر را برمی‌گردانند، حتی اگر پاسخ مناسبی وجود نداشته باشد.</li>
        <li>فقط یک قرارداد نگارش فینگلیش پوشش داده می‌شود.</li>
        <li>بازنویسی با ابزار آمادهٔ <span dir="ltr">elektito/finglish</span> (نسخهٔ 1.5.1، کامیت <code dir="ltr">b7125029</code>) و بدون تنظیم یا آموزش انجام می‌شود؛ خطاهای نویسه‌گردانی شناخته‌شده دارد و خروجی‌ها دستی اصلاح نمی‌شوند.</li>
        <li>مدل <span dir="ltr">BAAI/bge-m3</span> (مجوز MIT) در بازبینی ثابت <code dir="ltr">5617a9f61b02</code> فقط برای بردارسازی یک پرسش در هر درخواست به کار می‌رود؛ بردار ۳۰ قطعه از پیش محاسبه شده است.</li>
      </ul>
    </section>
    <section>
      <h4>حریم خصوصی</h4>
      <p>پرسش‌ها فقط در حافظه و برای پاسخ همین درخواست پردازش می‌شوند؛ این برنامه پرسش، بازنویسی یا نتیجه‌ها را در پایگاه‌داده یا لاگ‌های برنامه ذخیره یا چاپ نمی‌کند، از حساب کاربری، کوکی، ذخیره‌سازی محلی مرورگر، تحلیل بازدید یا اسکریپت و قلم شخص ثالث برای پرسش‌ها استفاده نمی‌کند و پرسش را در نشانی صفحه قرار نمی‌دهد. در صورت استقرار روی میزبان، ممکن است میزبان لاگ‌های دسترسی زیرساختی (مانند نشانی IP) تولید کند که خارج از کنترل برنامه است. دکمهٔ «پاسخ اشتباه است» فقط همان فهرست را در همین صفحه علامت می‌زند و هیچ داده‌ای ذخیره یا ارسال نمی‌کند؛ پیوند «ثبت Issue در GitHub» یک پیوند معمولی به GitHub است. Issues در GitHub عمومی است و همه می‌توانند آن را ببینند؛ لطفاً نام، شماره تماس، کد سفارش یا هیچ اطلاعات شخصی دیگری در آن قرار ندهید.</p>
    </section>
  </div>
  <div class="hj-footer-links" dir="rtl">
    <h4>پیوندها و مجوزها</h4>
    <ul>
      <li><a href="{_esc(README_URL)}" target="_blank" rel="noopener noreferrer">README مخزن</a></li>
      <li><a href="{_esc(LICENSE_URL)}" target="_blank" rel="noopener noreferrer">مجوز کد (LICENSE — MIT)</a></li>
      <li><a href="{_esc(NOTICE_URL)}" target="_blank" rel="noopener noreferrer">NOTICE — مجوزها و انتساب‌ها</a></li>
      <li><a href="{_esc(REPO_URL)}" target="_blank" rel="noopener noreferrer">مخزن Harjoor در GitHub</a></li>
    </ul>
  </div>
  <p class="hj-footer-sign">نسخهٔ نمایشی محلی و مقدماتی (UNREVIEWED) — منتشر یا مستقر نشده است. پرسش‌های آزمون مخزن آلوده و غیرتأییدی‌اند و هیچ نتیجه‌ای در این صفحه ادعای معیار نیست.</p>
</footer>
"""


# ---------------------------------------------------------------------------
# HTML rendering (pure helpers)
# ---------------------------------------------------------------------------

def _status_chips(route: str, status: str) -> str:
    return (
        '<div class="hj-status-row" dir="rtl">'
        f'<span class="hj-chip" dir="ltr">route: {_esc(route)}</span>'
        f'<span class="hj-chip" dir="ltr">status: {_esc(status)}</span>'
        "</div>"
    )


def _notice_box(text: str, kind: str = "info", title: str = "", sub: str = "") -> str:
    parts = [f'<div class="hj-route-notice hj-notice-{_esc(kind)}" role="status" dir="rtl">']
    if title:
        parts.append(f'<p class="hj-notice-title">{_esc(title)}</p>')
    parts.append(f'<p class="hj-notice-text">{_esc(text)}</p>')
    if sub:
        parts.append(f'<p class="hj-notice-sub">{_esc(sub)}</p>')
    parts.append("</div>")
    return "".join(parts)


def _query_card(label: str, text: str, extra_class: str = "") -> str:
    classes = "hj-query-card" + (f" {extra_class}" if extra_class else "")
    return (
        f'<div class="{classes}">'
        f'<div class="hj-query-card-label">{_esc(label)}</div>'
        f'<div class="hj-query-card-text" dir="auto">{_esc(text)}</div>'
        "</div>"
    )


def _compare_grid(raw_text: str, rewritten_text: str) -> str:
    return (
        '<div class="hj-compare-grid">'
        + _query_card("پرسش شما (فینگلیش)", raw_text)
        + _query_card("بازنویسی خودکار (فارسی)", rewritten_text, "hj-query-rewritten")
        + "</div>"
    )


def _doc_card(item: dict) -> str:
    rank = int(item["rank"])
    return (
        '<li class="hj-result-card">'
        '<div class="hj-result-top">'
        f'<span class="hj-rank">رتبهٔ <bdi dir="ltr">{rank}</bdi></span>'
        '<span class="hj-docid-wrap">شناسهٔ قطعه: '
        f'<code class="hj-docid" dir="ltr">{_esc(item["doc_id"])}</code></span>'
        "</div>"
        f'<h4 class="hj-result-title">{_esc(item["title"])}</h4>'
        f'<p class="hj-result-text">{_esc(item["text"])}</p>'
        "</li>"
    )


def _wrong_followup(list_id: str) -> str:
    followup_id = f"hj-wrong-followup-{list_id}"
    return (
        f'<div class="hj-wrong-followup" id="{followup_id}" data-wrong-followup="{_esc(list_id)}" hidden>'
        '<p class="hj-wrong-followup-text"><strong>گزارش پاسخ اشتباه:</strong> می‌توانید یک Issue جدید در GitHub ثبت کنید. '
        '<strong>هشدار:</strong> Issues در GitHub عمومی است و همه می‌توانند آن را ببینند؛ لطفاً نام، شماره تماس، کد سفارش، نشانی یا هیچ اطلاعات شخصی دیگری را در آن قرار ندهید.</p>'
        f'<a class="hj-issue-link" href="{_esc(ISSUE_URL)}" target="_blank" rel="noopener noreferrer">ثبت Issue در GitHub (در زبانهٔ جدید)</a>'
        "</div>"
    )


def _result_section(
    list_id: str,
    heading: str,
    subheading: str,
    items: list[dict],
    section_class: str,
) -> str:
    followup_id = f"hj-wrong-followup-{list_id}"
    cards = "".join(_doc_card(item) for item in items)
    return (
        f'<section class="hj-result-section {_esc(section_class)}" data-result-section="{_esc(list_id)}">'
        '<div class="hj-section-head">'
        f"<h3>{_esc(heading)}</h3>"
        f'<span class="hj-section-sub">{_esc(subheading)}</span>'
        '<span class="hj-marked-badge" data-wrong-badge hidden>علامت‌گذاری‌شده به‌عنوان پاسخ اشتباه (فقط محلی)</span>'
        "</div>"
        f'<ol class="hj-results" data-results-list="{_esc(list_id)}">{cards}</ol>'
        '<div class="hj-wrong-area">'
        f'<button type="button" class="hj-wrong-btn" data-wrong-answer="{_esc(list_id)}" '
        f'aria-controls="{followup_id}" aria-expanded="false" aria-pressed="false">پاسخ اشتباه است</button>'
        '<span class="hj-wrong-status" data-wrong-status hidden>فقط در همین صفحه علامت‌گذاری شد؛ چیزی ارسال یا ذخیره نشد.</span>'
        "</div>"
        f"{_wrong_followup(list_id)}"
        "</section>"
    )


def _failure_label(reason: str | None) -> str:
    reason = reason or ""
    if reason.startswith("no_candidate"):
        return "واژهٔ لاتین برای بازنویسی در واژه‌نامه یافت نشد"
    if reason.startswith("empty_candidate") or reason.startswith("empty_output"):
        return "خروجی بازنویسی خالی بود"
    if reason.startswith("exception:"):
        return "خطای داخلی در بازنویسی"
    if reason == "unsupported_script_or_empty":
        return "خط یا قالب ورودی برای بازنویسی پشتیبانی نمی‌شود"
    return "بازنویسی خودکار ممکن نشد"


def _contains_non_arabic_letter(text: str) -> bool:
    for ch in text:
        if ch.isalpha() and not demo_core.rewriter.has_arabic_script_letter(ch):
            return True
    return False


# ---------------------------------------------------------------------------
# Search handler
# ---------------------------------------------------------------------------

def _run_search_inner(raw_query: str) -> str:
    raw = raw_query if isinstance(raw_query, str) else ""
    if raw.strip() == "":
        return EMPTY_QUERY_HTML

    pipe = demo_core.rewrite_pipeline(raw)
    raw_text = pipe["raw_query"]
    normalized_text = pipe["normalized_text"]
    rewritten_text = pipe["rewritten_text"]
    route = pipe["route"]
    status = pipe["status"]
    failure_reason = pipe["failure_reason"]
    chips = _status_chips(route, status)

    # ASCII-Latin-only Finglish route: before/after queries + two top-3 lists.
    if route == "transliterate_latin" and status in ("transliterated", "unchanged_latin_identical"):
        raw_vec, rewritten_vec = encode_texts([raw_text, rewritten_text])
        raw_top = demo_core.top_k(raw_vec, PASSAGE_EMBEDDINGS, DOCS, demo_core.TOP_K)
        rewritten_top = demo_core.top_k(rewritten_vec, PASSAGE_EMBEDDINGS, DOCS, demo_core.TOP_K)
        parts = [
            '<div class="hj-results-shell" dir="rtl">',
            chips,
            _compare_grid(raw_text, rewritten_text),
        ]
        if status == "unchanged_latin_identical":
            parts.append(
                _notice_box(
                    "بازنویسی خودکار متن پرسش را تغییر نداد؛ دو فهرست زیر با پرسش‌های یکسان نمایش داده می‌شوند.",
                    "info",
                )
            )
        parts.extend(
            [
                '<div class="hj-results-grid">',
                _result_section("raw", "نتایج بدون بازنویسی", "پرسش خام", raw_top, "hj-raw"),
                _result_section(
                    "rewritten",
                    "نتایج با بازنویسی",
                    "پرسش بازنویسی‌شده",
                    rewritten_top,
                    "hj-rewn",
                ),
                "</div>",
                "</div>",
            ]
        )
        return "".join(parts)

    # Wrapper failure/fallback paths: show status plainly and use the wrapper's
    # unchanged normalized text as the effective query (never guess a rewrite).
    if status == "failure":
        if route not in ("transliterate_latin", "unsupported"):
            raise RuntimeError("unexpected rewrite failure route")
        effective_text = rewritten_text
        if effective_text.strip() == "":
            return (
                '<div class="hj-results-shell" dir="rtl">'
                + chips
                + _notice_box("پرسش پس از نرمال‌سازی خالی شد؛ لطفاً پرسش دیگری بنویسید.", "warn")
                + "</div>"
            )
        (effective_vec,) = encode_texts([effective_text])
        top = demo_core.top_k(effective_vec, PASSAGE_EMBEDDINGS, DOCS, demo_core.TOP_K)
        label = _failure_label(failure_reason)
        if route == "unsupported":
            notice = _notice_box(
                "بازنویسی خودکار برای این ورودی پشتیبانی نمی‌شود (status: failure). نتیجه‌ها با متن نرمال‌شده و بدون بازنویسی نمایش داده می‌شوند.",
                "warn",
                "وضعیت بازنویسی: ناموفق",
                f"دلیل: {label}",
            )
        else:
            notice = _notice_box(
                "بازنویسی خودکار برای این ورودی ناموفق بود (status: failure). نتیجه‌ها با متن نرمال‌شده و بدون بازنویسی نمایش داده می‌شوند.",
                "warn",
                "وضعیت بازنویسی: ناموفق",
                f"دلیل: {label}",
            )
        return "".join(
            [
                '<div class="hj-results-shell" dir="rtl">',
                chips,
                notice,
                _query_card("پرسش مؤثر (متن نرمال‌شده، بدون بازنویسی)", effective_text),
                _result_section(
                    "single",
                    "نتایج بدون بازنویسی",
                    "متن نرمال‌شدهٔ پرسش",
                    top,
                    "hj-single",
                ),
                "</div>",
            ]
        )

    # Persian-script pass-through route: one notice and one top-3 list.
    if route == "passthrough_arabic_script" and status == "unchanged_arabic_script":
        effective_text = rewritten_text
        if effective_text.strip() == "":
            return (
                '<div class="hj-results-shell" dir="rtl">'
                + chips
                + _notice_box("پرسش پس از نرمال‌سازی خالی شد؛ لطفاً پرسش دیگری بنویسید.", "warn")
                + "</div>"
            )
        (effective_vec,) = encode_texts([effective_text])
        top = demo_core.top_k(effective_vec, PASSAGE_EMBEDDINGS, DOCS, demo_core.TOP_K)
        if _contains_non_arabic_letter(effective_text):
            notice = _notice_box(
                "ورودی حاوی حروف فارسی است؛ طبق تنظیمات ثابت بازنویسی، متن بدون تغییر ماند (pass-through). نتیجه‌ها با همان متن نرمال‌شده نمایش داده می‌شوند.",
                "info",
            )
        else:
            notice = _notice_box("ورودی فارسی است؛ بازنویسی تغییری نداد", "info")
        return "".join(
            [
                '<div class="hj-results-shell" dir="rtl">',
                chips,
                notice,
                _result_section(
                    "single",
                    "نتایج بازیابی",
                    "بدون بازنویسی — ورودی فارسی",
                    top,
                    "hj-single",
                ),
                "</div>",
            ]
        )

    raise RuntimeError("unexpected rewrite pipeline state")


def run_search(raw_query: str) -> str:
    """UI entrypoint: always returns HTML; never logs query/rewrite/exceptions."""
    try:
        return _run_search_inner(raw_query)
    except Exception:
        # Deliberately no traceback/print/logging: exception bodies could embed
        # query text or rewritten text.
        return GENERIC_ERROR_HTML


def _example_pair(text: str) -> tuple[str, str]:
    return text, run_search(text)


def _validate_model_configuration() -> None:
    """Fail loudly at startup if the wrong model or dimensions are loaded."""
    if DEVICE == "cpu" and os.environ.get("ACCELERATOR") == "zero" and spaces is None:
        raise RuntimeError("ZeroGPU runtime detected but the spaces package is unavailable")
    getter = getattr(MODEL, "get_embedding_dimension", None) or getattr(
        MODEL, "get_sentence_embedding_dimension", None
    )
    dim = int(getter()) if getter is not None else -1
    if dim != demo_core.EMBEDDING_DIM:
        raise RuntimeError("unexpected bge-m3 embedding dimension")


_validate_model_configuration()


# ---------------------------------------------------------------------------
# CSS and client-side-only JavaScript
# ---------------------------------------------------------------------------

CSS = """
:root {
  --hj-bg: #f2f5f9;
  --hj-card: #ffffff;
  --hj-ink: #172033;
  --hj-muted: #5b6678;
  --hj-border: #d9e1eb;
  --hj-teal: #0f766e;
  --hj-teal-dark: #0b5c56;
  --hj-teal-soft: #e7f5f2;
  --hj-amber-soft: #fff7e8;
  --hj-amber-border: #f0c27b;
  --hj-amber-ink: #8a4b08;
  --hj-red-soft: #fff1ef;
  --hj-red-border: #f2b8ae;
  --hj-red-ink: #952c1f;
}
/* Force the light palette even when the OS/browser prefers dark mode.
   Gradio adds body.dark and swaps its CSS variables; this page is light-only. */
html { color-scheme: light; }
html, body, body.dark, gradio-app, .gradio-container, .dark {
  --body-background-fill: #f2f5f9 !important;
  --background-fill-primary: #ffffff !important;
  --background-fill-secondary: #f8fafc !important;
  --block-background-fill: #ffffff !important;
  --block-border-color: #d9e1eb !important;
  --block-border-width: 1px !important;
  --block-label-text-color: #263247 !important;
  --block-title-text-color: #101827 !important;
  --block-info-text-color: #5b6678 !important;
  --body-text-color: #172033 !important;
  --body-text-color-subdued: #5b6678 !important;
  --input-background-fill: #fbfcfe !important;
  --input-border-color: #cbd6e4 !important;
  --border-color-primary: #d9e1eb !important;
  --border-color-accent: #0f766e !important;
  --color-accent: #0f766e !important;
  --color-accent-soft: #e7f5f2 !important;
  --button-secondary-background-fill: #f8fafc !important;
  --button-secondary-text-color: #1e293b !important;
  --button-secondary-border-color: #cdd8e6 !important;
}
html, body, body.dark { direction: rtl; background: var(--hj-bg) !important; }
body { margin: 0; color: var(--hj-ink); }
gradio-app { display: block; background: var(--hj-bg) !important; color: var(--hj-ink) !important; }
[hidden] { display: none !important; }
.gradio-container {
  direction: rtl !important;
  max-width: 1120px !important;
  width: 100% !important;
  margin: 0 auto !important;
  /* Fluid side padding: Gradio scopes rules inside @media under .contain and
     drops the unscoped copy, so outer wrappers use clamp() at top level. */
  padding: 18px clamp(4px, calc((100vw - 640px) * 0.07 + 4px), 18px) 36px !important;
  background: transparent !important;
  color: var(--hj-ink) !important;
  font-family: "Vazirmatn", "Noto Sans Arabic", "Segoe UI", Tahoma, Arial, sans-serif !important;
}
.gradio-container .main.fillable {
  padding: 16px clamp(6px, calc((100vw - 640px) * 0.13 + 6px), 32px) !important;
}
.hj-en { direction: ltr; text-align: left; font-family: "Segoe UI", Arial, sans-serif; }
#hj-top-notice, #hj-header, #hj-query-meta, #hj-examples-label, #hj-results, #hj-about-footer,
#hj-topics-note-wrap, .hj-topic-label {
  padding: 0 !important;
  margin: 0 !important;
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
}
#hj-top-notice { margin-bottom: 14px !important; }
#hj-header { margin-bottom: 16px !important; }
#hj-results { margin-top: 16px !important; }
#hj-about-footer { margin-top: 24px !important; }

.hj-top-banner {
  background: linear-gradient(135deg, #fff6e8, #ffefe2);
  border: 1px solid var(--hj-amber-border);
  color: #4a2c08;
  border-radius: 16px;
  padding: 14px 18px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.hj-top-banner p { margin: 0; }
.hj-top-banner .hj-banner-fa { font-size: 1.02rem; line-height: 1.9; font-weight: 600; }
.hj-top-banner .hj-banner-en { margin-top: 6px; font-size: 0.84rem; line-height: 1.6; color: #6b4a1f; }

.hj-header { margin: 6px 0 16px; direction: rtl; text-align: right; }
.hj-kicker {
  display: inline-block;
  background: #e5ebf4;
  color: #334155;
  border-radius: 999px;
  padding: 4px 12px;
  font-size: 0.82rem;
  font-weight: 700;
  margin-bottom: 10px;
}
.hj-title {
  margin: 0 0 8px;
  font-size: clamp(1.45rem, 2.6vw, 2.05rem);
  line-height: 1.55;
  font-weight: 800;
  color: #101827;
}
.hj-subtitle {
  margin: 0;
  color: var(--hj-muted);
  line-height: 1.95;
  font-size: 0.98rem;
  max-width: 900px;
}

#hj-query-panel {
  background: var(--hj-card) !important;
  border: 1px solid var(--hj-border) !important;
  border-radius: 18px !important;
  padding: 20px 22px !important;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.05) !important;
  gap: 10px !important;
}
/* Gradio renders the Group as nested gr-group elements that both carry the
   elem_id; keep the card on the outer one only. */
#hj-query-panel #hj-query-panel {
  background: transparent !important;
  border: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  padding: 0 !important;
  gap: 10px !important;
}
#hj-query-panel .form, #hj-query-panel .styler {
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
  padding: 0 !important;
}
#hj-query {
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
  padding: 0 !important;
  margin: 0 !important;
}
#hj-query label, #hj-query .label-wrap {
  font-weight: 700 !important;
  font-size: 0.98rem !important;
  color: #263247 !important;
  direction: rtl;
  text-align: right;
}
#hj-query label.container {
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
  padding: 0 !important;
  gap: 8px !important;
}
#hj-query span[data-testid="block-info"] {
  direction: rtl !important;
  text-align: right !important;
  margin: 0 0 2px !important;
}
#hj-query textarea {
  direction: rtl;
  unicode-bidi: plaintext;
  text-align: right;
  font-family: inherit !important;
  font-size: 1.06rem !important;
  line-height: 1.95 !important;
  min-height: 80px !important;
  border-radius: 12px !important;
  background: #fbfcfe !important;
  color: #101827 !important;
  border: 1px solid #cbd6e4 !important;
}
#hj-query textarea:focus {
  border-color: var(--hj-teal) !important;
  box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.14) !important;
}
#hj-query .info { display: none !important; }

#hj-search-btn button, button#hj-search-btn {
  width: 100%;
  min-height: 48px;
  font-family: inherit !important;
  font-size: 1.05rem !important;
  font-weight: 800 !important;
  border-radius: 12px !important;
  background: var(--hj-teal) !important;
  color: #ffffff !important;
  border: 1px solid var(--hj-teal) !important;
  box-shadow: 0 4px 12px rgba(15, 118, 110, 0.22) !important;
  cursor: pointer;
}
#hj-search-btn button:hover, button#hj-search-btn:hover { background: var(--hj-teal-dark) !important; }

.hj-query-meta { margin-top: 2px; }
.hj-helper {
  margin: 0 0 7px;
  color: #7c3a0a;
  background: #fff8ed;
  border: 1px solid #f4d7a5;
  border-radius: 10px;
  padding: 8px 12px;
  line-height: 1.85;
  font-size: 0.92rem;
}
.hj-caption { margin: 0; color: var(--hj-muted); font-size: 0.88rem; line-height: 1.9; }
.hj-caption code, .hj-helper code, .hj-footer code {
  direction: ltr;
  unicode-bidi: isolate;
  font-family: ui-monospace, Consolas, "Courier New", monospace;
  background: #eef2f7;
  color: #334155;
  border-radius: 5px;
  padding: 1px 5px;
  font-size: 0.84em;
}

.hj-examples-label {
  margin: 8px 0 2px;
  font-size: 0.9rem;
  font-weight: 700;
  color: #334155;
  line-height: 1.8;
}
#hj-topics-row {
  display: grid !important;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 270px), 1fr));
  gap: 10px !important;
  align-items: stretch !important;
  width: 100% !important;
}
.hj-topic-card {
  background: #f8fafc !important;
  border: 1px solid #d9e1eb !important;
  border-radius: 13px !important;
  padding: 10px 12px 12px !important;
  gap: 6px !important;
  min-width: 0 !important;
}
.hj-topic-head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; direction: rtl; }
.hj-topic-name { font-size: 0.9rem; font-weight: 800; color: #0f4f49; line-height: 1.7; }
.hj-topic-tag {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 700;
  background: #e5ebf4;
  color: #334155;
  border-radius: 999px;
  padding: 1px 8px;
  line-height: 1.7;
}
.hj-topic-card .styler { width: 100%; }
.hj-topics-note {
  margin-top: 2px;
  background: #fff8ed;
  border: 1px solid #f4d7a5;
  border-radius: 10px;
  padding: 8px 12px;
  color: #7c3a0a;
  font-size: 0.86rem;
  line-height: 1.9;
}
.hj-example-btn button, button.hj-example-btn {
  white-space: normal !important;
  height: auto !important;
  min-height: 46px;
  padding: 10px 14px !important;
  border-radius: 12px !important;
  border: 1px solid #cdd8e6 !important;
  background: #f8fafc !important;
  color: #1e293b !important;
  font-family: inherit !important;
  font-size: 0.92rem !important;
  font-weight: 600 !important;
  line-height: 1.75 !important;
  text-align: right !important;
  justify-content: flex-end !important;
  direction: rtl;
  unicode-bidi: plaintext;
  box-shadow: none !important;
}
.hj-example-btn button:hover, button.hj-example-btn:hover {
  border-color: var(--hj-teal) !important;
  background: var(--hj-teal-soft) !important;
}
.hj-example-latin button, button.hj-example-latin {
  direction: ltr !important;
  text-align: right !important;
  justify-content: flex-end !important;
}

.hj-results-shell { display: flex; flex-direction: column; gap: 14px; direction: rtl; text-align: right; }
.hj-placeholder {
  background: var(--hj-card);
  border: 1px dashed #b9c6d8;
  border-radius: 16px;
  padding: 18px 20px;
  color: #334155;
  line-height: 1.95;
}
.hj-placeholder p { margin: 0 0 6px; }
.hj-placeholder-small { color: var(--hj-muted); font-size: 0.9rem; margin-bottom: 0 !important; }
.hj-message {
  background: var(--hj-card);
  border: 1px solid var(--hj-border);
  border-radius: 14px;
  padding: 14px 18px;
  line-height: 1.9;
  color: #334155;
}
.hj-error {
  background: var(--hj-red-soft);
  border: 1px solid var(--hj-red-border);
  color: var(--hj-red-ink);
  border-radius: 14px;
  padding: 14px 18px;
  line-height: 1.9;
}

.hj-status-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.hj-chip {
  direction: ltr;
  unicode-bidi: isolate;
  display: inline-block;
  font-family: ui-monospace, Consolas, monospace;
  font-size: 0.78rem;
  background: #e9eef5;
  color: #334155;
  border-radius: 7px;
  padding: 3px 8px;
  line-height: 1.6;
}
.hj-route-notice {
  border-radius: 14px;
  padding: 12px 16px;
  line-height: 1.9;
  border: 1px solid;
}
.hj-route-notice p { margin: 0; }
.hj-notice-info { background: #ecf8f5; border-color: #9ad7cd; color: #0b4f49; }
.hj-notice-warn { background: var(--hj-amber-soft); border-color: var(--hj-amber-border); color: #6b3b07; }
.hj-notice-title { font-weight: 800; margin-bottom: 4px !important; }
.hj-notice-sub { font-size: 0.9rem; opacity: 0.95; }

.hj-compare-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}
.hj-query-card {
  background: var(--hj-card);
  border: 1px solid var(--hj-border);
  border-radius: 14px;
  padding: 12px 16px 14px;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
  min-width: 0;
}
.hj-query-card.hj-query-rewritten { border-color: #9fd6cc; background: #f7fdfb; }
.hj-query-card-label {
  font-size: 0.82rem;
  color: var(--hj-muted);
  font-weight: 700;
  margin-bottom: 4px;
}
.hj-query-card-text {
  font-size: 1.08rem;
  font-weight: 700;
  line-height: 1.9;
  overflow-wrap: anywhere;
  unicode-bidi: plaintext;
  text-align: right;
}

.hj-results-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  align-items: start;
}
.hj-result-section {
  background: var(--hj-card);
  border: 1px solid var(--hj-border);
  border-radius: 16px;
  padding: 14px 14px 16px;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
  min-width: 0;
}
.hj-result-section.hj-raw { border-top: 3px solid #64748b; }
.hj-result-section.hj-rewn { border-top: 3px solid var(--hj-teal); }
.hj-result-section.hj-single { border-top: 3px solid var(--hj-teal); }
.hj-section-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 10px;
}
.hj-section-head h3 { margin: 0; font-size: 1.08rem; font-weight: 800; color: #101827; }
.hj-section-sub { font-size: 0.82rem; color: var(--hj-muted); }
.hj-marked-badge {
  display: inline-block;
  background: #fef3c7;
  color: #92400e;
  border: 1px solid #fcd34d;
  border-radius: 999px;
  padding: 2px 9px;
  font-size: 0.76rem;
  font-weight: 700;
}
.hj-results { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 10px; }
.hj-result-section.hj-marked .hj-results {
  outline: 2px solid #f59e0b;
  outline-offset: 4px;
  border-radius: 12px;
}
.hj-result-card {
  border: 1px solid #dde5ef;
  border-radius: 13px;
  padding: 12px 14px;
  background: #ffffff;
}
.hj-result-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.hj-rank {
  display: inline-block;
  background: var(--hj-teal-soft);
  color: #0b5c56;
  border-radius: 999px;
  padding: 2px 10px;
  font-size: 0.82rem;
  font-weight: 800;
}
.hj-docid-wrap { font-size: 0.78rem; color: var(--hj-muted); }
.hj-docid {
  direction: ltr;
  unicode-bidi: isolate;
  font-family: ui-monospace, Consolas, monospace;
  background: #eef2f7;
  color: #334155;
  border-radius: 6px;
  padding: 2px 7px;
  font-size: 0.8rem;
}
.hj-result-title { margin: 2px 0 6px; font-size: 1.01rem; font-weight: 800; line-height: 1.75; color: #172033; }
.hj-result-text { margin: 0; font-size: 0.95rem; line-height: 1.95; color: #334155; overflow-wrap: anywhere; }

.hj-wrong-area { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 12px; }
.hj-wrong-btn {
  appearance: none;
  background: #ffffff;
  color: #9a3412;
  border: 1px solid #e2a38b;
  border-radius: 10px;
  padding: 8px 14px;
  font-family: inherit;
  font-size: 0.9rem;
  font-weight: 700;
  cursor: pointer;
  line-height: 1.6;
}
.hj-wrong-btn:hover { background: #fff7ed; border-color: #c2410c; }
.hj-wrong-btn[aria-pressed="true"] { background: #ffedd5; border-color: #c2410c; }
.hj-wrong-status { font-size: 0.84rem; color: #92400e; line-height: 1.7; }
.hj-wrong-followup {
  margin-top: 10px;
  background: #fffbeb;
  border: 1px dashed #e5b567;
  border-radius: 12px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.hj-wrong-followup-text { margin: 0; font-size: 0.86rem; line-height: 1.9; color: #6b4a1f; }
.hj-issue-link {
  align-self: flex-start;
  display: inline-block;
  background: var(--hj-teal);
  color: #ffffff !important;
  border: 1px solid var(--hj-teal-dark);
  border-radius: 9px;
  padding: 7px 14px;
  font-size: 0.88rem;
  font-weight: 700;
  line-height: 1.6;
  text-decoration: none !important;
}
.hj-issue-link:hover { background: var(--hj-teal-dark); }

.hj-footer {
  background: var(--hj-card);
  border: 1px solid var(--hj-border);
  border-radius: 18px;
  padding: 18px 20px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
}
.hj-footer-notice {
  background: #fff6e8;
  border: 1px solid var(--hj-amber-border);
  border-radius: 12px;
  padding: 10px 14px;
  color: #4a2c08;
  margin-bottom: 14px;
}
.hj-footer-notice p { margin: 0; line-height: 1.85; font-size: 0.94rem; }
.hj-footer-notice .hj-en { margin-top: 4px; font-size: 0.8rem; color: #6b4a1f; }
.hj-footer-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.hj-footer-grid h4, .hj-footer-links h4 { margin: 0 0 6px; font-size: 0.95rem; color: #101827; }
.hj-footer-grid p, .hj-footer-grid li, .hj-footer-links li {
  font-size: 0.86rem;
  line-height: 1.9;
  color: #475569;
}
.hj-footer-grid p { margin: 0; }
.hj-footer-grid ul, .hj-footer-links ul { margin: 0; padding-right: 18px; }
.hj-footer-grid li, .hj-footer-links li { margin-bottom: 4px; }
.hj-footer a { color: var(--hj-teal-dark); text-decoration: underline; text-underline-offset: 3px; }
.hj-footer-links { margin-top: 14px; }
.hj-footer-sign {
  margin: 14px 0 0;
  padding-top: 10px;
  border-top: 1px solid #e7edf5;
  color: #64748b;
  font-size: 0.8rem;
  line-height: 1.8;
}

@media (max-width: 860px) {
  .hj-compare-grid, .hj-results-grid, .hj-footer-grid { grid-template-columns: 1fr; }
}
@media (max-width: 640px) {
  #hj-query-panel { padding: 12px 12px !important; border-radius: 14px !important; }
  .hj-top-banner, .hj-footer { padding: 12px 13px; border-radius: 14px; }
  .hj-result-section { padding: 12px 10px 14px; }
  .hj-result-card { padding: 11px 11px; }
}
"""

JS = r"""
(function () {
  if (window.__harjoorLocalUiBound) { return; }
  window.__harjoorLocalUiBound = true;
  try {
    document.documentElement.lang = "fa";
    document.documentElement.dir = "rtl";
  } catch (e) {}

  // Enter submits the query (Shift+Enter is not intercepted). This only clicks
  // the normal search button; it makes no direct network or storage calls.
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) { return; }
    var el = event.target;
    if (!el || el.tagName !== "TEXTAREA" || !el.closest || !el.closest("#hj-query")) { return; }
    event.preventDefault();
    var btn = document.querySelector("button#hj-search-btn");
    if (btn) { btn.click(); }
  }, true);

  // Pure client-side interaction for the wrong-answer action: mark the list
  // locally and reveal a plain link to GitHub Issues. No fetch/XHR, no
  // localStorage/sessionStorage, no cookies, no URL changes.
  document.addEventListener("click", function (event) {
    var el = event.target;
    if (!el || !el.closest) { return; }

    var wrongBtn = el.closest("[data-wrong-answer]");
    if (wrongBtn) {
      event.preventDefault();
      var section = wrongBtn.closest(".hj-result-section");
      if (!section) { return; }
      var list = section.querySelector(".hj-results");
      if (list) { list.classList.add("hj-results-marked"); }
      section.classList.add("hj-marked");
      var status = section.querySelector("[data-wrong-status]");
      if (status) { status.hidden = false; }
      var badge = section.querySelector("[data-wrong-badge]");
      if (badge) { badge.hidden = false; }
      wrongBtn.setAttribute("aria-pressed", "true");
      wrongBtn.setAttribute("aria-expanded", "true");
      var followup = section.querySelector("[data-wrong-followup]");
      if (followup) { followup.hidden = false; }
    }
  }, true);
})();
"""


# ---------------------------------------------------------------------------
# Gradio UI
# ---------------------------------------------------------------------------

def _static_html(value: str, elem_id: str, elem_classes: list[str] | None = None) -> gr.HTML:
    return gr.HTML(
        value,
        elem_id=elem_id,
        elem_classes=elem_classes,
        js_on_load=None,
        apply_default_css=False,
    )


def build_app():
    with gr.Blocks(
        title="نمایش مقدماتی بازیابی پاسخ‌های پشتیبانی — فروشگاه خیالی",
        analytics_enabled=False,
    ) as demo:
        _static_html(TOP_BANNER_HTML, "hj-top-notice")
        _static_html(HEADER_HTML, "hj-header")

        with gr.Group(elem_id="hj-query-panel"):
            query_box = gr.Textbox(
                label="پرسش شما (فارسی یا فینگلیش)",
                lines=2,
                max_lines=6,
                show_label=True,
                container=True,
                interactive=True,
                placeholder="",
                rtl=True,
                text_align="right",
                elem_id="hj-query",
            )
            search_btn = gr.Button("جست‌وجو", variant="primary", elem_id="hj-search-btn")
            _static_html(QUERY_META_HTML, "hj-query-meta")
            _static_html(EXAMPLES_LABEL_HTML, "hj-examples-label")
            example_buttons: list[tuple[gr.Button, str]] = []
            with gr.Row(elem_id="hj-topics-row"):
                for topic in TOPIC_EXAMPLES:
                    with gr.Column(elem_classes=["hj-topic-card"]):
                        tag = '<span class="hj-topic-tag">فینگلیش</span>' if topic["latin"] else ""
                        _static_html(
                            f'<div class="hj-topic-head" dir="rtl"><span class="hj-topic-name">{_esc(topic["title"])}</span>{tag}</div>',
                            f"hj-topic-label-{topic['key']}",
                            ["hj-topic-label"],
                        )
                        example_btn = gr.Button(
                            topic["query"],
                            elem_classes=["hj-example-btn"] + (["hj-example-latin"] if topic["latin"] else []),
                            size="sm",
                        )
                        example_buttons.append((example_btn, topic["query"]))
            _static_html(TOPICS_NOTE_HTML, "hj-topics-note-wrap")

        results_html = gr.HTML(
            INITIAL_RESULTS_HTML,
            elem_id="hj-results",
            js_on_load=None,
            apply_default_css=False,
        )
        _static_html(FOOTER_HTML, "hj-about-footer")

        search_btn.click(
            fn=run_search,
            inputs=[query_box],
            outputs=[results_html],
            concurrency_limit=1,
            api_visibility="private",
        )
        query_box.submit(
            fn=run_search,
            inputs=[query_box],
            outputs=[results_html],
            concurrency_limit=1,
            api_visibility="private",
        )
        for example_btn, example_query in example_buttons:
            example_btn.click(
                fn=partial(_example_pair, example_query),
                inputs=None,
                outputs=[query_box, results_html],
                concurrency_limit=1,
                api_visibility="private",
            )

    return demo


def main() -> None:
    demo = build_app()
    launch_kwargs = dict(
        share=False,
        inbrowser=False,
        show_error=False,
        footer_links=[],
        run_history=False,
        pwa=False,
        mcp_server=False,
        enable_monitoring=False,
        theme=gr.themes.Base(),
        css=CSS,
        js=JS,
    )
    # On Hugging Face Spaces, let Gradio bind its default Spaces interface.
    # Local runs bind to localhost only; never expose a public share link.
    if not os.environ.get("SPACE_ID"):
        launch_kwargs["server_name"] = os.environ.get("DEMO_HOST", "127.0.0.1")
        launch_kwargs["server_port"] = int(os.environ.get("DEMO_PORT", "7860"))
    demo.queue(default_concurrency_limit=1).launch(**launch_kwargs)


if __name__ == "__main__":
    main()
