# 01: Control run on a business with a known answer

## Question

If the tool is honest, the most famous place in its category should score full
marks in both languages. Does the full pipeline (ask, match, judge, score) give
that answer, without errors?

## Setup

| | |
|---|---|
| Business | Abou Tarek (أبو طارق), the best-known koshary restaurant in downtown Cairo. Public business, not a client. No official website, so nothing can be "cited", only named or recommended |
| Questions | 8 buyer pairs + 2 branded pairs, Egyptian Arabic and English: [questions.md](businesses/abou-tarek/questions.md) |
| Competitors tracked | Koshary El Tahrir, Goha, Zooba, El Sayed Hanafy |
| Engine | `claude -p` (Claude Sonnet) with WebSearch, from an empty temp folder, 2 samples per question |
| Judge | Claude Opus, rubric in `scripts/judge.py` |
| Owner facts | None given, so wrong facts were not checked |

## Result

| | Arabic | English |
|---|---:|---:|
| Buyer questions where it was recommended | **8 / 8** | **8 / 8** |
| Answers returned | 20 / 20 | 20 / 20 |
| Errors | 0 | 0 |

Judge verdicts: 36 yes, 4 no. The 4 "no" are the two samples of "what are its
opening hours?" in each language, which name it but don't recommend it. That is
the correct call.

Who else the answers mention (buyer questions, out of 16 answers per language):

| | Arabic | English |
|---|---:|---:|
| Abou Tarek | 16 | 16 |
| Koshary El Tahrir | 11 | 15 |
| El Sayed Hanafy | 3 | 8 |
| Zooba | 2 | 1 |

Sites Claude read most when asked in Egyptian Arabic: happycow.net (12),
yellowpages.com.eg (10), theculturetrip.com (8), cairo360.com (6). Mostly
English-language sites, even for Arabic questions.

Raw data: [answers.jsonl](businesses/abou-tarek/runs/2026-12-11/answers.jsonl),
[judgments.csv](businesses/abou-tarek/runs/2026-12-11/judgments.csv).
Outputs: [report.md](businesses/abou-tarek/runs/2026-12-11/report.md) (for the owner),
[summary.md](businesses/abou-tarek/runs/2026-12-11/summary.md) (technical).

## Run it again

```bash
export MASRY_VISIBILITY_HOME=experiments/01-control-abou-tarek
python3 scripts/ask_claude.py --business abou-tarek --date 2026-12-11
python3 scripts/judge.py --business abou-tarek --date 2026-12-11
python3 scripts/score.py --business abou-tarek --date 2026-12-11
```

`ask_claude.py` skips questions that already have answers. Use a new `--date`
(or `--force`) to ask again; AI answers change, so expect different wording.

## What this does not show

- **No language gap**, because there wasn't one to find. A gap needs a business
  that is known in one language and not the other.
- One engine, one day, two samples. Not a statement about ChatGPT or Gemini.
