# Writing the questions

The report is only as good as the questions. Write what a real customer types
into ChatGPT on their phone, not what the owner wishes they typed.

## Rules

1. **Egyptian, short, with the place.** `أحسن كافيه للمذاكرة في سموحة؟`, not
   `ما هو أفضل مقهى مناسب للدراسة في منطقة سموحة بالإسكندرية؟`.
2. **No business name in buyer questions.** Branded prompts (ids `r..`) are the
   only place the name appears.
3. **The English twin means exactly the same thing.** Same place, same need,
   same price level. Otherwise the gap you measure is between two different
   questions.
4. **Mix the intents** a buyer goes through:
   - best-of: `أحسن ... في ...`
   - a need: `مكان هادي أذاكر فيه وفيه واي فاي في ...`
   - price: `... رخيص وحلو جنب ...`
   - occasion: `مكان أحتفل فيه بعيد ميلاد في ...`
   - comparison: `... ولا ...، أنهي أحسن؟` (branded)
   - facts: `... بيفتح الساعة كام؟` / `... عنده توصيل؟` (branded)
5. **10 to 30 pairs.** Fewer is noise; more costs time every month.
6. **Keep the ids forever.** Month-over-month changes match on them.

## Starting points by business type

| Type | Buyer question examples (Egyptian) |
|---|---|
| Cafe | أحسن كافيه في سموحة؟ / كافيه هادي للمذاكرة في ...؟ / سبانش لاتيه حلو في ... فين؟ |
| Restaurant | أكل ... حلو في ... فين؟ / مطعم ينفع للعيلة في ...؟ / أرخص ... جنب ...؟ |
| Clinic | دكتور أسنان شاطر في ...؟ / عيادة جلدية سعرها معقول في ...؟ |
| Tutor / center | مدرس فيزيا كويس لتالتة ثانوي أونلاين؟ / سنتر كويس للباكالوريا في ...؟ |
| Clothing | محل هدوم oversized في مصر؟ / براند مصري تيشيرتات قطن حلوة؟ |
| Services | مطبعة استيكرز die cut في ...؟ / شركة تعمل موقع لمطعم في مصر؟ |
