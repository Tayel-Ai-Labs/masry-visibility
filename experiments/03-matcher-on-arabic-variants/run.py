#!/usr/bin/env python3
"""Matcher coverage on hand-written Arabic and Latin variants.

  python3 experiments/03-matcher-on-arabic-variants/run.py

Runs seo-kingdom's name matcher and masry-visibility's on every case in
cases.jsonl (names, text, expected) and prints recall and precision overall and
per category. The cases were written by hand to cover the forms a name takes in
Arabic text, so this measures coverage of known forms, not how often each form
appears in real answers (experiment 02 measures that).
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
sys.path.insert(0, str(HERE.parent / "02-matcher-on-real-answers"))
import arabic  # noqa: E402
from run import seo_kingdom_name_re  # noqa: E402

MATCHERS = {
    "seo-kingdom": lambda names, text: bool(seo_kingdom_name_re(names).search(text)),
    "masry-visibility": lambda names, text: arabic.find(names, text) is not None,
}


def main():
    cases = [json.loads(l) for l in (HERE / "cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    stats = {m: defaultdict(lambda: [0, 0]) for m in MATCHERS}  # category -> [correct, total]
    tp = {m: 0 for m in MATCHERS}
    fp = {m: 0 for m in MATCHERS}
    pos = sum(c["expected"] for c in cases)
    wrong = []
    for c in cases:
        for m, f in MATCHERS.items():
            got = f(c["names"], c["text"])
            s = stats[m][c["category"]]
            s[0] += got == c["expected"]
            s[1] += 1
            tp[m] += got and c["expected"]
            fp[m] += got and not c["expected"]
            if got != c["expected"]:
                wrong.append((m, c["category"], c["text"], got))
    print(f"{len(cases)} cases ({pos} mention the business, {len(cases) - pos} don't)\n")
    print("| Matcher | Found (recall) | False alarms | Precision |")
    print("|---|---:|---:|---:|")
    for m in MATCHERS:
        prec = tp[m] / max(1, tp[m] + fp[m])
        print(f"| {m} | {tp[m]} / {pos} ({tp[m] / pos:.0%}) | {fp[m]} | {prec:.0%} |")
    cats = sorted({c["category"] for c in cases}, key=lambda k: (k.startswith("negative"), k))
    print("\n| Category | " + " | ".join(MATCHERS) + " |")
    print("|---|" + "---:|" * len(MATCHERS))
    for k in cats:
        cells = [f"{stats[m][k][0]}/{stats[m][k][1]}" for m in MATCHERS]
        print(f"| {k} | " + " | ".join(cells) + " |")
    print("\nMistakes:")
    for m, k, t, got in wrong:
        print(f"  {m:17} {k:24} {'found' if got else 'missed'}: {t}")


if __name__ == "__main__":
    main()
