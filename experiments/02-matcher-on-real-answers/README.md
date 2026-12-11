# 02: Arabic matcher vs a plain matcher, on real answers

## Question

English visibility tools find a brand with a word-boundary regex. On real AI
answers in Egyptian Arabic, does that miss mentions that `scripts/arabic.py`
finds?

## Setup

- Data: the 40 real answers from [experiment 01](../01-control-abou-tarek)
  (20 Arabic, 20 English).
- Matcher A: `name_re` from [seo-kingdom](https://github.com/moonbox3/seo-kingdom)'s
  `score_visibility.py`, copied verbatim into [run.py](run.py) (MIT).
- Matcher B: `arabic.name_pattern` from this repo.
- Same name list for both: أبو طارق, كشري أبو طارق, Abou Tarek, Abu Tarek, Abou Tarek Koshary.

## Result

[results.md](results.md):

| Answers | seo-kingdom matcher | masry-visibility |
|---|---:|---:|
| Arabic (20) | 20 | 20 |
| English (20) | 20 | 20 |

**No difference.** Claude wrote the name in its standard form every time,
usually inside «guillemets», which both matchers handle.

## Run it again

```bash
MASRY_VISIBILITY_HOME=experiments/01-control-abou-tarek \
  python3 experiments/02-matcher-on-real-answers/run.py --business abou-tarek --date 2026-12-11
```

## What this does not show

One famous name, one model. Claude writes clean, standard Arabic. Customer
reviews, Facebook posts and other models write names with hamza dropped, ه for ة
and prefixes attached. Experiment 03 measures those forms directly. Until a real
run shows a difference, we don't claim the Arabic matcher changes results.
