#!/usr/bin/env python3
"""Decide which answers actually RECOMMEND the business, and flag wrong facts.

  python3 judge.py --business abou-tarek [--date YYYY-MM-DD] [--model opus]

Only answers that name or cite the business need a judgment; the rest are
"missing" by definition. Each one goes to a separate `claude -p` call with the
rubric below and the business's own facts (business.json "facts"), and the
verdict is written to runs/<date>/judgments.csv (id,recommended,fact_errors).
Rows already in that file are kept, so a human can override any verdict by
editing the file and re-running score.py.

The rubric is adapted from seo-kingdom's judging guide (MIT, Evan Mattson).
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import arabic  # noqa: E402
from _common import die, extract_json_object, host_of, load_business, read_jsonl, run_dir, today, write_csv  # noqa: E402

RUBRIC = """You grade whether an AI assistant's answer RECOMMENDS one business.

recommended = "yes" only if the answer steers the reader toward this business for their situation:
- it tells them to pick or try it ("go to X", "X is your best bet"), or
- it is the first or top pick of a ranked list, with a reason, or
- it is one of 2-3 options the answer actually endorses (not a long list).
Being named, sitting mid-list, appearing under "other options", or being mentioned only to criticise it is "no".

fact_errors: compare what the answer says about THIS business (prices, hours, address, branches,
what it sells) with the owner's facts below. Empty string if nothing contradicts them or the facts
don't cover it. Otherwise one short line per error: the claim, then the correct value.

The answer may be in Egyptian Arabic, MSA or English. Return ONLY one line of JSON:
{"recommended": "yes" | "no", "fact_errors": "..."}"""


def judge_one(rec: dict, cfg: dict, model: str) -> dict:
    prompt = (f"Business: {' / '.join(cfg['names'])}\n"
              f"Owner's facts (as of their last update):\n{cfg.get('facts') or '(none given)'}\n\n"
              f"Question the customer asked:\n{rec['question']}\n\n"
              f"The assistant's answer:\n{rec['answer']}\n\n"
              f"Sources it cited:\n" + "\n".join(rec.get("citations", [])[:10]))
    cmd = ["claude", "-p", "--model", model, "--no-session-persistence", "--output-format", "json",
           "--system-prompt", RUBRIC, "--tools", "", "--strict-mcp-config", "--disable-slash-commands", prompt]
    with tempfile.TemporaryDirectory(prefix="masry-visibility-judge-") as cwd:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=300)
    try:
        body = extract_json_object(json.loads(p.stdout).get("result", ""))
    except json.JSONDecodeError:
        body = None
    if not body or body.get("recommended") not in ("yes", "no"):
        return {"id": rec["id"], "recommended": "", "fact_errors": "", "judge_error": (p.stderr or p.stdout)[:200]}
    return {"id": rec["id"], "recommended": body["recommended"], "fact_errors": body.get("fact_errors", "") or ""}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--business", required=True)
    ap.add_argument("--date", default=today())
    ap.add_argument("--model", default="opus")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()

    cfg = load_business(a.business)
    rd = run_dir(a.business, a.date)
    recs = [r for r in read_jsonl(rd / "answers.jsonl") if r.get("answer")]
    if not recs:
        die(f"no answers in {rd / 'answers.jsonl'}. Run ask_claude.py first.")

    owned = [u.lower() for u in cfg["owned_urls"]]
    pat = arabic.name_pattern(cfg["names"])

    def needs_judgment(r):
        named = bool(pat.search(arabic.normalize(r["answer"])))
        cited = any(o in c.lower() or host_of(c) == o for c in r.get("citations", []) for o in owned)
        return named or cited

    jf = rd / "judgments.csv"
    existing = {}
    if jf.exists():
        with jf.open(newline="", encoding="utf-8-sig") as f:
            existing = {row["id"]: row for row in csv.DictReader(f) if row.get("recommended")}
    todo = [r for r in recs if needs_judgment(r) and r["id"] not in existing]
    print(f"{len(todo)} answers to judge ({len(existing)} already judged)")
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for v in pool.map(lambda r: judge_one(r, cfg, a.model), todo):
            existing[v["id"]] = v
            note = v.get("judge_error") or f"recommended={v['recommended']}" + (" FACT ERROR" if v["fact_errors"] else "")
            print(f"  {v['id']}: {note}")
    write_csv(jf, sorted(existing.values(), key=lambda v: v["id"]), ["id", "recommended", "fact_errors"])
    print(jf)


if __name__ == "__main__":
    main()
