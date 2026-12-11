# 03: Which Arabic name forms does each matcher find?

## Question

A business name appears in Arabic text in many forms: hamza dropped, ه for ة,
prefixes attached, diacritics, لل. Of those forms, how many does each matcher
find, and does either one raise false alarms?

## Setup

- [cases.jsonl](cases.jsonl): 41 sentences written by hand. 33 mention the
  business in one known form, 8 don't (longer words, other businesses, partial
  names). Each row has the names, the text and the expected answer.
- Same two matchers as [experiment 02](../02-matcher-on-real-answers).

## Result

[results.md](results.md):

| Matcher | Found | False alarms |
|---|---:|---:|
| seo-kingdom | **12 / 33** (36%) | 0 |
| masry-visibility | **33 / 33** (100%) | 0 |

The plain matcher finds the name only when it is written exactly as listed:
plain text, quotes, punctuation, Latin case. It misses every form below:

| Form | Example | seo-kingdom | masry-visibility |
|---|---|---:|---:|
| hamza | <span dir="rtl">ابو طارق</span> | 0 / 3 | 3 / 3 |
| ta marbuta | <span dir="rtl">النخله</span> | 0 / 2 | 2 / 2 |
| alef maqsura | <span dir="rtl">مقهي الهدي</span> | 0 / 2 | 2 / 2 |
| diacritics | <span dir="rtl">أَبُو طَارِق</span> | 0 / 2 | 2 / 2 |
| attached و ب ف ك | <span dir="rtl">وبأبو طارق</span> | 0 / 7 | 7 / 7 |
| لل | <span dir="rtl">للنخلة</span> | 0 / 3 | 3 / 3 |
| hyphen | Abou-Tarek | 0 / 1 | 1 / 1 |

## Run it again

```bash
python3 experiments/03-matcher-on-arabic-variants/run.py
```

## What this does not show

- **The cases were written by the same person who wrote the matcher.** 100%
  means it covers the forms we thought of, not every form that exists. Add a
  case it misses and open an issue.
- **How often these forms appear in real answers.** In experiment 02, Claude
  never used them. The matcher matters when the text comes from people
  (reviews, posts) or from models that write less standard Arabic.
