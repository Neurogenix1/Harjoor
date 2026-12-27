# Stage 1 passage review — A1 later judgement recorded; schema review still pending

A1's later passage judgement is recorded below and supersedes the earlier yes/partial table: the five gold passages answer their stated needs and the other 25 passages answer none. Only fields stated by that judgement are filled: `reviewer_id`, `answers_any_need`, and the later judgement in `notes` (which notes that the earlier table is superseded). Other review fields remain blank and no passage has been marked `accept`; R1 query ratings remain pending.

## The 5 needs and source rules

| Rule | Need | Scenario | Intent type | Expected answer type | Formal query |
|---|---|---|---|---|---|
| 1 | `n_7k2m9x` | `order_tracking` | `procedure_how_to` | Steps for checking order status (how to track an order) | چگونه می‌توانم وضعیت سفارش خود را پیگیری کنم؟ |
| 2 | `n_4p8q1v` | `return_eligibility` | `policy_conditions` | Conditions and eligibility criteria for returning a purchased item | برای بازگرداندن کالای خریداری‌شده چه شرایطی وجود دارد؟ |
| 3 | `n_9r3t6w` | `refund_timing` | `policy_conditions` | Timeframe for refunding the paid amount after return approval | پس از تأیید مرجوعی، مبلغ پرداختی چه زمانی به حساب من بازگردانده می‌شود؟ |
| 4 | `n_2h5n8c` | `shipping_fee` | `price_or_fee` | Shipping fee rule and amounts (free threshold vs. paid below threshold) | هزینه ارسال سفارش چگونه محاسبه می‌شود؟ |
| 5 | `n_6s1y4b` | `warranty_coverage` | `policy_conditions` | Whether electrical appliances have a warranty and the warranty duration | آیا لوازم برقی فروشگاه ضمانت‌نامه دارند و مدت اعتبار آن چقدر است؟ |

### Source rules (verbatim)

1. کد رهگیری حداکثر تا ۲۴ ساعت پس از ثبت سفارش پیامک می‌شود. وضعیت سفارش با واردکردن کد در صفحه‌ی پیگیری سایت دیده می‌شود.
2. تا ۷ روز پس از تحویل، در صورت سالم بودن محصول و حفظ بسته‌بندی اولیه.
3. حداکثر تا ۷ روز کاری پس از تأیید واحد بررسی، به حساب پرداخت‌کننده.
4. خرید ۲ میلیون تومان و بیشتر رایگان، کمتر از آن ۶۰ هزار تومان.
5. لوازم برقی ۱۸ ماه ضمانت تعمیر از تاریخ تحویل.

## 30 passages (review order)

### 1. `d_r4x8n1` — شرایط بازگرداندن کالا

- **doc_type:** `policy`
- **category:** `returns`
- **text:** مشتری می‌تواند تا ۷ روز پس از تحویل، درخواست عودت کالا را ثبت کند، به شرطی که محصول سالم باشد و بسته‌بندی اولیه‌ی آن حفظ شده باشد.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** true
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers need 2 (n_4p8q1v). Earlier yes/partial table superseded.

### 2. `d_v1r4x8` — بازگشت وجه کالای ناموجود

- **doc_type:** `policy`
- **category:** `payments`
- **text:** اگر کالای سفارش‌شده موجود نباشد، فروشگاه سفارش را لغو می‌کند و مبلغ را به حساب بانکی پرداخت‌کننده برمی‌گرداند.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 3. `d_j7t1n5` — انتقال ضمانت تعمیر به خریدار بعدی

- **doc_type:** `policy`
- **category:** `warranty`
- **text:** ضمانت تعمیر کالا فقط برای خریدار اول معتبر است و به خریدار بعدی منتقل نمی‌شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 4. `d_e5v1n8` — افزودن یا حذف کالا از سفارش

- **doc_type:** `policy`
- **category:** `orders`
- **text:** افزودن یا حذف کالا از سفارش ثبت‌شده تنها تا پیش از مرحله‌ی آماده‌سازی بسته امکان‌پذیر است.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 5. `d_y6b1q4` — ضمانت تعمیر لوازم برقی

- **doc_type:** `policy`
- **category:** `warranty`
- **text:** برای محصولات برقی، ۱۸ ماه ضمانت تعمیر از تاریخ تحویل در نظر گرفته شده است.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** true
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers need 5 (n_6s1y4b). Earlier yes/partial table superseded.

### 6. `d_z4h8q1` — ویرایش نشانی در حساب کاربری

- **doc_type:** `guide`
- **category:** `shipping`
- **text:** کاربر می‌تواند نشانی تحویل را در بخش «آدرس‌های من» از حساب کاربری ویرایش کند.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 7. `d_j1w6c9` — جایگزینی کالای اشتباه

- **doc_type:** `policy`
- **category:** `returns`
- **text:** اگر کالای اشتباهی برای مشتری ارسال شود، فروشگاه کالای صحیح را جایگزین می‌کند و کالای اشتباه را بازمی‌گرداند.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 8. `d_g4t8p2` — وضعیت درخواست بازگشت

- **doc_type:** `guide`
- **category:** `returns`
- **text:** وضعیت درخواست بازگشت ثبت‌شده در بخش «درخواست‌های من» نمایش داده می‌شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 9. `d_u5m7j3` — حساب بانکی بازگشت وجه سفارش لغوشده

- **doc_type:** `policy`
- **category:** `payments`
- **text:** بازگشت وجه بابت سفارش‌های لغوشده تنها به حساب بانکی پرداخت‌کننده انجام می‌شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 10. `d_c2q9x6` — جست‌وجو در سفارش‌های من

- **doc_type:** `guide`
- **category:** `orders`
- **text:** در صفحه‌ی «سفارش‌های من»، امکان جست‌وجو بر اساس تاریخ ثبت سفارش وجود دارد.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 11. `d_q8b2s5` — سابقه‌ی تراکنش‌ها

- **doc_type:** `guide`
- **category:** `payments`
- **text:** بخش «تراکنش‌ها» در حساب کاربری، سابقه‌ی پرداخت‌های انجام‌شده را نمایش می‌دهد.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 12. `d_m7k2p9` — پیگیری وضعیت سفارش

- **doc_type:** `policy`
- **category:** `orders`
- **text:** کد رهگیری حداکثر تا ۲۴ ساعت از زمان ثبت سفارش با پیامک ارسال می‌شود. مشتری می‌تواند با واردکردن این کد در صفحه‌ی پیگیری سایت، مرحله‌ی فعلی سفارش را ببیند.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** true
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers need 1 (n_7k2m9x). Earlier yes/partial table superseded.

### 13. `d_g8m2v7` — خدمات پس از فروش

- **doc_type:** `faq`
- **category:** `warranty`
- **text:** بخش «خدمات پس از فروش» در سایت، راهنمای تماس با پشتیبانی و پیگیری درخواست‌ها را ارائه می‌دهد.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 14. `d_b1s7m4` — روش‌های ارسال سفارش

- **doc_type:** `policy`
- **category:** `shipping`
- **text:** برای ارسال سفارش‌ها، فروشگاه از شرکت‌های پست و پیک استفاده می‌کند و مشتری می‌تواند روش ارسال را در مرحله‌ی ثبت سفارش انتخاب کند.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 15. `d_p6v4h8` — مشاهده‌ی سابقه‌ی خریدها

- **doc_type:** `guide`
- **category:** `returns`
- **text:** برای مشاهده‌ی سابقه‌ی خریدها، کاربر می‌تواند وارد بخش «سفارش‌های من» در حساب کاربری شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 16. `d_w9c6n2` — نگهداری رسید تراکنش

- **doc_type:** `guide`
- **category:** `payments`
- **text:** در راهنمای پرداخت سایت، نکاتی درباره‌ی نگهداری رسید تراکنش برای پیگیری‌های بعدی آمده است.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 17. `d_f5j1p4` — مشخصات فنی محصولات برقی

- **doc_type:** `product`
- **category:** `warranty`
- **text:** برچسب مشخصات فنی محصولات برقی شامل توان مصرفی و ولتاژ دستگاه در صفحه‌ی کالا درج شده است.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 18. `d_b8m4z5` — صفحه‌ی پرسش‌های متداول

- **doc_type:** `faq`
- **category:** `orders`
- **text:** صفحه‌ی پرسش‌های متداول، پاسخ پرسش‌های عمومی درباره‌ی حساب کاربری و سفارش‌ها را در چند دسته ارائه می‌کند.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 19. `d_t9c3v6` — زمان‌بندی بازگشت وجه پس از تأیید کالای بازگشتی

- **doc_type:** `policy`
- **category:** `payments`
- **text:** زمان‌بندی بازگشت وجه از لحظه‌ای آغاز می‌شود که واحد بررسی، کالای بازگشتی را تأیید کند؛ وجه پرداخت‌شده حداکثر تا ۷ روز کاری به حساب پرداخت‌کننده واریز می‌شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** true
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers need 3 (n_9r3t6w). Earlier yes/partial table superseded.

### 20. `d_k9n3r5` — لغو درخواست بازگشت

- **doc_type:** `policy`
- **category:** `returns`
- **text:** درخواست بازگشت ثبت‌شده را می‌توان پیش از تحویل بسته به پست لغو کرد.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 21. `d_h4q9s3` — کالاهای غیربرقی و ضمانت تعمیر

- **doc_type:** `policy`
- **category:** `warranty`
- **text:** کالاهای غیربرقی مانند پوشاک و لوازم خانگی غیربرقی مشمول ضمانت تعمیر نیستند.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 22. `d_s3k9f1` — بازگشت وجه سفارش لغوشده

- **doc_type:** `policy`
- **category:** `payments`
- **text:** اگر سفارش پیش از ارسال لغو شود، مبلغ پرداختی حداکثر تا ۴۸ ساعت به حساب مشتری بازمی‌گردد.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 23. `d_f7s3k4` — ویرایش نشانی تحویل

- **doc_type:** `policy`
- **category:** `orders`
- **text:** تا پیش از ارسال بسته، مشتری می‌تواند نشانی تحویل را از بخش «سفارش‌های من» ویرایش کند.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 24. `d_l2x7m4` — پرسش و پاسخ محصول

- **doc_type:** `faq`
- **category:** `returns`
- **text:** در صفحه‌ی هر کالا، بخش «پرسش و پاسخ محصول» برای پرسش خریداران درباره‌ی ویژگی‌های کالا در نظر گرفته شده است.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 25. `d_h2w5s8` — هزینه‌ی ارسال سفارش

- **doc_type:** `policy`
- **category:** `shipping`
- **text:** ارسال سفارش‌های ۲ میلیون تومان و بیشتر رایگان است. برای خریدهای کمتر از ۲ میلیون تومان، هزینه‌ی ارسال ۶۰ هزار تومان است.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** true
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers need 4 (n_2h5n8c). Earlier yes/partial table superseded.

### 26. `d_e3r6x8` — تضمین اصالت کالاهای برقی

- **doc_type:** `policy`
- **category:** `warranty`
- **text:** فروشگاه اصالت کالاهای برقی را تضمین می‌کند و در صورت اثبات تقلبی بودن، مبلغ خرید بازگردانده می‌شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 27. `d_c9k2w6` — بسته‌بندی سفارش‌ها

- **doc_type:** `faq`
- **category:** `shipping`
- **text:** بسته‌بندی سفارش‌ها برای محافظت از کالا در برابر آسیب‌های احتمالی هنگام جابه‌جایی انجام می‌شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 28. `d_a6n3v9` — پوشش ارسال به شهرها

- **doc_type:** `policy`
- **category:** `shipping`
- **text:** ارسال سفارش به همه‌ی شهرهای کشور انجام می‌شود و محدودیتی برای نشانی تحویل وجود ندارد.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 29. `d_x2p5t7` — زمان تقریبی تحویل سفارش

- **doc_type:** `faq`
- **category:** `shipping`
- **text:** زمان تحویل سفارش به شهر مقصد بستگی دارد و در صفحه‌ی محصول به‌صورت تقریبی اعلام می‌شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

### 30. `d_a3f7j2` — لغو سفارش پیش از آماده‌سازی بسته

- **doc_type:** `policy`
- **category:** `orders`
- **text:** برای لغو سفارش، باید پیش از آماده‌سازی بسته از بخش «سفارش‌های من» درخواست لغو ثبت شود.
- **reviewer_id:** A1
- **rule_ids:** 
- **rule_fidelity:** 
- **no_rule_contradiction:** 
- **answers_any_need:** false
- **copies_query_wording:** 
- **decision:** 
- **notes:** A1 later judgement: answers none of the five needs. Earlier yes/partial table superseded.

