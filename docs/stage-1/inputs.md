# Stage 1 mini-set — supplied inputs and approved conventions

**Recorded:** 2026-12-26 (plan approved with limits; see `docs/stage-1/plan.md`).  
**Status:** Supplied inputs, verbatim. Not yet transcribed into dataset files; no passages or query variants written yet. Spec stays frozen at v1.0.0.

## Fictional store rules (source of truth)

1. tracking: کد رهگیری حداکثر تا ۲۴ ساعت پس از ثبت سفارش پیامک می‌شود.
   وضعیت سفارش با واردکردن کد در صفحه‌ی پیگیری سایت دیده می‌شود.
2. returns: تا ۷ روز پس از تحویل، در صورت سالم بودن محصول و حفظ بسته‌بندی اولیه.
3. refund: حداکثر تا ۷ روز کاری پس از تأیید واحد بررسی، به حساب پرداخت‌کننده.
4. shipping: خرید ۲ میلیون تومان و بیشتر رایگان، کمتر از آن ۶۰ هزار تومان.
5. warranty: لوازم برقی ۱۸ ماه ضمانت تعمیر از تاریخ تحویل.

## Human-written queries (formal | colloquial), verbatim

| # | topic | formal | colloquial |
|---|---|---|---|
| 1 | tracking | چگونه می‌توانم وضعیت سفارش خود را پیگیری کنم؟ | سفارش دادم، الان از کجا ببینم به کجا رسیده؟ |
| 2 | returns | برای بازگرداندن کالای خریداری‌شده چه شرایطی وجود دارد؟ | اگه بخوام جنسی که خریدم رو پس بدم، چه شرایطی داره؟ |
| 3 | refund | پس از تأیید مرجوعی، مبلغ پرداختی چه زمانی به حساب من بازگردانده می‌شود؟ | مرجوعیم تأیید شده، پولم کی برمی‌گرده به حسابم؟ |
| 4 | shipping | هزینه ارسال سفارش چگونه محاسبه می‌شود؟ | هزینه ارسال سفارش رو چجوری حساب می‌کنین؟ |
| 5 | warranty | آیا لوازم برقی فروشگاه ضمانت‌نامه دارند و مدت اعتبار آن چقدر است؟ | لوازم برقی‌تون گارانتی دارن؟ چند وقته؟ |

## Authorship split

- Human: formal and colloquial queries above; `typo`, `english_mix`, and `finglish` variants (to be written after template/validator review).
- Agent: draft ~30 synthetic passages only after reviewer accepts Phase 0 (templates + validator) and directs the next step; each passage reviewed one by one by a human.

## Approved limits (2026-12-26)

- **PII scan and checksums:** skipped until scaling to 30 needs; the validator reports them as deferred.
- **Mini-set purpose:** process testing only; no go/no-go conclusions and no scaling decision from this mini-set.
- **Finglish romanization convention:** `ch, sh, kh, zh, gh (ق/غ), a (َ/آ), e, o, i, u; drop ع and hamza`.
- **Digits:** Persian-script variants (`formal`, `colloquial`, `typo`, `english_mix`) keep Persian digits; ASCII digits are forbidden there outside protected entities.
