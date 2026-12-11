<div align="center">

# masry-visibility

**Your customers ask AI in Egyptian Arabic. Does it name you?**

الزباين بقت بتسأل الـ AI بالمصري. هل بيرشّحك، ولا بيرشّح اللي جنبك؟

[![License: MIT](https://img.shields.io/badge/license-MIT-black.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-11%2F11-black.svg)](tests)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-black.svg)](#install)
[![No API key](https://img.shields.io/badge/API%20key-not%20needed-black.svg)](#install)
[![stdlib only](https://img.shields.io/badge/python-stdlib%20only-black.svg)](scripts)
[![HOL scan](https://img.shields.io/badge/HOL%20scan-100%2F100-black.svg)](.github/workflows/hol-plugin-scanner.yml)

</div>

---

## What the owner gets

A monthly report in Egyptian Arabic. This one is real, from
[experiment 01](experiments/01-control-abou-tarek/businesses/abou-tarek/runs/2026-12-11/report.md), not edited:

<table><tr><td dir="rtl">

**تقرير ظهورك في الذكاء الاصطناعي: أبو طارق**

سألنا الـ AI 8 أسئلة بالمصري، زي ما الزبون بيسأل. اسمك ظهر في **8 من 8**. ولما سألنا نفس الأسئلة بالإنجليزي، ظهر في **8 من 8**.

ومن دول، رشّحك فعلًا (مش مجرد ذكر اسمك) في 8 بالمصري و8 بالإنجليزي.

**مين بيتذكر في الإجابات المصري:** إنت 16، كشري التحرير 11، السيد حنفي 3، زووبا 2.

**المواقع اللي الـ AI بيقرا منها لما بيتسأل بالمصري:** happycow.net، yellowpages.com.eg، theculturetrip.com، cairo360.com ...

</td></tr></table>

Plus a technical `summary.md` for whoever does the fixing: every question,
every engine, the language gap, the third-party sites cited when the business
is missing, and what changed since last month.

## How it works

<p align="center"><img src="docs/how-it-works.svg" alt="Flowchart: question pairs, ask Claude with web search, is the name in the answer, judge or mark missing, score and language gap, owner report in Egyptian Arabic" width="620"></p>

1. **Questions come in pairs.** Each one is written twice, in Egyptian Arabic
   and in English, with the same meaning. The pair is what makes the language
   gap measurable: same question, two languages, compare.
2. **Claude answers like it would for a customer**, with web search, from an
   empty temp folder. It never sees the business name, the owner's facts or
   your projects. Two samples per question.
3. **Arabic-aware matching** finds the name in every spelling and form
   (see below).
4. **A judge separates "recommended" from "named".** Sitting in a list of ten
   is not a recommendation. The judge also compares what the answer claims
   (prices, hours, branches) with the owner's facts.
5. **`score.py` writes both reports.** Run it again next month and the changes
   show up on their own.

## Why Arabic needs its own matcher

A plain word-boundary regex (what English tools use) misses the ways a name
actually appears in Arabic text. `scripts/arabic.py` folds them:

| In the answer | Why a plain match fails |
|---|---|
| <div dir="rtl">ابو طارق، أبو طارق</div> | hamza variants |
| <div dir="rtl">كافيه النخله، كافيه النخلة</div> | ta marbuta |
| <div dir="rtl">وأبو طارق، بأبو طارق</div> | prefixes attached to the word |
| <div dir="rtl">للنخلة</div> | lam + al written as لل |
| <div dir="rtl">«أبو طارق»</div> | guillemets |
| <div dir="rtl">كَافِيه، كافيـــه</div> | diacritics, tatweel |
| ABOU-TAREK, Abu Tarek | case, hyphens, transliteration |

Every row is a [test](tests/test_arabic.py). Measured on 33 hand-written forms, a plain
matcher finds **12**; this one finds **33**, with no false alarms in either
([experiment 03](experiments/03-matcher-on-arabic-variants)). On Claude's own
answers both found every mention, because Claude writes names in standard form
([experiment 02](experiments/02-matcher-on-real-answers)). The difference shows up
in text written by people: reviews, posts, comments.

## Proven, not claimed

| What | Result |
|---|---|
| Tests (matcher + full scoring run on fixed data) | **11 / 11 pass** |
| Demo run: 10 question pairs, 2 samples, Claude Sonnet + web search | **40 / 40 answers, 0 errors** |
| Demo business recommended (buyer questions) | **8 / 8 Arabic, 8 / 8 English** |
| Same 40 answers, judged by Claude Opus | 36 yes, 4 no (the 4 are "what are its hours?", correctly not a recommendation) |
| Arabic name forms found, 33 hand-written cases | **33 / 33** (plain matcher: 12 / 33), 0 false alarms |
| Mentions found in the 40 real answers | 40 / 40 (plain matcher: 40 / 40, no difference) |

<sub>Demo business: Abou Tarek, the best-known koshary restaurant in Cairo. It is a
public business and not a client. It was picked as a <b>control</b>: if the tool
is honest, the most famous place in its category should score full marks. It did.
Run 2026-12-11. Setup, raw data and the command to reproduce each row: <a href="experiments">experiments/</a>.</sub>

## Install

**Claude Code**

```text
/plugin marketplace add Tayel-Ai-Labs/masry-visibility
/plugin install masry-visibility@masry-visibility
```

Then ask: *"set up masry-visibility for my cafe"*. The skill interviews you for
the names, pages, competitors and questions.

**Without the plugin:** clone the repo. You need Python 3.10+ and the
[`claude` CLI](https://claude.com/claude-code), logged in. No API key, no `pip install`.

## Run

```bash
python3 scripts/new_business.py --slug my-cafe        # once: creates business.json + questions.md
python3 scripts/ask_claude.py --business my-cafe      # asks every question, 2 samples
python3 scripts/judge.py --business my-cafe           # recommended or just named?
python3 scripts/score.py --business my-cafe           # writes report.md and summary.md
```

Data lives in `~/.masry-visibility/businesses/<slug>/`, outside the plugin.
Set `MASRY_VISIBILITY_HOME` to keep it somewhere else.

## Privacy

Each question is sent to Anthropic through your `claude` CLI. For answers that
name the business, the answer and the owner's facts are sent again for judging.
Nothing else leaves your machine. Details in [SECURITY.md](SECURITY.md).

## Known limits

- **One engine.** Claude with web search. Egyptians use ChatGPT more, and its
  answers can differ. That is the next engine on the list.
- **The language gap is measured, not yet seen.** Both businesses we have run
  so far scored the same in Arabic and English. The tool reports what it finds,
  and it hasn't found a gap yet.
- **The judge is a model**, not a person. Every verdict is a row in
  `judgments.csv` that you can override.
- **Two samples per question.** AI answers vary; read changes over months, not one run.

## Roadmap

| | Status |
|---|---|
| Claude engine, Arabic matcher, judge, Egyptian-Arabic report | ✅ v0.1 |
| ChatGPT engine (OpenAI API with web search) | Next |
| Gemini engine | Planned |
| HTML report to send on WhatsApp | Planned |

## Credits

Built on the scoring design of [seo-kingdom](https://github.com/moonbox3/seo-kingdom)
by Evan Mattson (MIT): the recommended / cited / named / missing scale, the
judging rubric and the best-of-samples rule. The Arabic matching, the language
pairs, the CLI engine and the Egyptian-Arabic report are new here.

---

<div align="center">

Built in Egypt by **[Tayel AI Labs](https://github.com/Tayel-Ai-Labs)**.
MIT licensed. Use it, fork it, ship it.

</div>
