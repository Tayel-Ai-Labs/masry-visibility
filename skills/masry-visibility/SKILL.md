---
name: masry-visibility
description: Measures whether AI assistants name or recommend an Egyptian business when customers ask in Egyptian Arabic, and compares it with the same questions in English. Asks Claude with web search each tracked question, matches the business name across Arabic spellings and attached prefixes, judges real recommendations, and writes a monthly report in Egyptian Arabic for the owner. Use when the user asks "does ChatGPT/AI recommend my cafe/clinic/shop", "AI visibility in Arabic", "are we showing up in AI answers in Egypt", or wants to set up or run masry-visibility for a business.
---

# masry-visibility

```bash
P="${CLAUDE_PLUGIN_ROOT}"   # plugin code. If empty, use the folder two levels above this SKILL.md
D="${MASRY_VISIBILITY_HOME:-$HOME/.masry-visibility}"
B="$D/businesses/<slug>"
```

## Set up a business (once)

1. `python3 $P/scripts/new_business.py --slug <slug>` creates `$B/business.json` and `$B/questions.md`.
2. Fill `business.json` with the owner:
   - `names`: **every** spelling customers and websites use: Arabic (with and without ال, أ/ا), English, Franco. Missing a spelling means missing mentions.
   - `owned_urls`: website if any, and the pages Egyptian businesses actually live on: Facebook, Instagram, Google Maps listing, Talabat, elmenus, Vezeeta. Host or URL fragments.
   - `competitors`: the 3-5 names customers compare them with, each with its spellings.
   - `facts`: prices, hours, branches, what they sell, with the date. Used only to catch wrong facts.
3. Write 10-30 question **pairs** in `questions.md`, following `$P/skills/masry-visibility/references/questions.md`. Never put the business name in a buyer question.
4. Show the owner the questions and get a yes before the first run. They are the questions the report is about.

## Run (monthly)

```bash
python3 $P/scripts/ask_claude.py --business <slug> --samples 2
python3 $P/scripts/judge.py --business <slug>
python3 $P/scripts/score.py --business <slug>
```

- `ask_claude.py` uses the logged-in `claude` CLI with web search, from an empty temp folder, so the answer knows nothing about the business. About 20-30 seconds per call; 4 run in parallel.
- `judge.py` decides "recommended" with a strict rubric (being listed is not being recommended) and flags wrong facts. A person can override any row in `judgments.csv`.
- `score.py` writes `summary.md` (English, technical) and `report.md` (Egyptian Arabic, for the owner).

## Report to the owner

Send `report.md` as it is, then add at most three actions, picked from it:
- questions missing in Arabic but visible in English: the owner's Arabic presence (Arabic name on Google Maps, Arabic posts, Arabic reviews) is the likely fix;
- the third-party sites cited when they're missing: get listed there with the right name;
- any wrong fact: fix it at the source the answer cited.

## Rules

- Questions go to the engine **exactly as written**. Never add the business name, the facts, or hints.
- Don't answer the tracked questions yourself in this conversation: you know the business, so your answer is biased.
- Every question is sent to Anthropic. Tell the owner that before the first run.
- Say in every report that these are Claude-with-web-search answers. ChatGPT and Gemini users may see different results. It is a monthly trend, not a verdict.
