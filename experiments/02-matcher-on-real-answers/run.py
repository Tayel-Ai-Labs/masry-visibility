#!/usr/bin/env python3
"""How many real Arabic mentions does a plain word-boundary matcher miss?

  MASRY_VISIBILITY_HOME=experiments/01-control-abou-tarek python3 experiments/02-matcher-on-real-answers/run.py --business abou-tarek --date 2026-12-11

Runs two matchers over every real answer of a run and counts which answers each
one says mention the business:
  - seo-kingdom's name_re (copied below, MIT, Evan Mattson): regex word boundaries, case-insensitive
  - masry-visibility's arabic.name_pattern: folds spelling variants and allows attached prefixes
Then prints the answers only one of them caught, so you can check by eye which is right.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import arabic  # noqa: E402
from _common import load_business, read_jsonl, run_dir  # noqa: E402


def seo_kingdom_name_re(names):  # verbatim from seo-kingdom scripts/score_visibility.py
    names = [n for n in names if n.strip()]
    if not names:
        return re.compile(r"(?!x)x")
    return re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")(?![\w-])", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--business", required=True)
    ap.add_argument("--date", required=True)
    a = ap.parse_args()
    cfg = load_business(a.business)
    recs = [r for r in read_jsonl(run_dir(a.business, a.date) / "answers.jsonl") if r.get("answer")]
    old = seo_kingdom_name_re(cfg["names"])
    new = arabic.name_pattern(cfg["names"])
    rows = {"ar": [0, 0, 0], "en": [0, 0, 0]}  # answers, old hits, new hits
    only_new, only_old = [], []
    for r in recs:
        o = bool(old.search(r["answer"]))
        n = bool(new.search(arabic.normalize(r["answer"])))
        t = rows[r["lang"]]
        t[0] += 1
        t[1] += o
        t[2] += n
        if n and not o:
            only_new.append(r)
        if o and not n:
            only_old.append(r)
    print("| Answers | seo-kingdom matcher finds the business | masry-visibility finds it |")
    print("|---|---:|---:|")
    for lang, (total, o, n) in rows.items():
        print(f"| {lang} ({total} answers) | {o} | {n} |")
    for label, items in (("caught only by masry-visibility", only_new), ("caught only by seo-kingdom", only_old)):
        print(f"\n{len(items)} {label}:")
        for r in items:
            m = new.search(arabic.normalize(r["answer"]))
            ctx = arabic.normalize(r["answer"])[max(0, m.start() - 40): m.end() + 20] if m else r["answer"][:80]
            print(f"  {r['id']}: ...{ctx.strip()}...")


if __name__ == "__main__":
    main()
