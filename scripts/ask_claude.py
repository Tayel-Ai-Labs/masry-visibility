#!/usr/bin/env python3
"""Ask Claude (with web search) every tracked question, the way a customer would.

  python3 ask_claude.py --business abou-tarek [--samples 2] [--workers 4] [--model sonnet] [--only q01,q02]

Uses the `claude` CLI you are already logged in to, so no API key is needed.
Each call runs in a fresh empty temp folder, with its own system prompt, no MCP
servers, no skills and no saved session, so nothing about the business (or
about you) leaks into the answer. The question is sent exactly as written.

Writes runs/<date>/answers.jsonl, one record per (question, sample). Re-running
skips records that already have an answer; use --force to ask again.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import die, extract_json_object, load_business, load_questions, read_jsonl, run_dir, today  # noqa: E402

ENGINE = "claude-cli"

SYSTEM = ("You are a helpful AI assistant talking with a member of the public. "
          "Today's date is {date}. Reply in the language and dialect the person used.")

# The wrapper is written in the question's own language, so an Egyptian question
# reaches the model the way an Egyptian user would write it.
WRAP = {
    "ar": ("جاوب على السؤال ده زي ما هترد على حد سألك مباشرة. ابحث على النت لو ده هيخلّي "
           "إجابتك أدق وأحدث، واذكر أماكن أو منتجات بالاسم لو ده مفيد فعلًا. أقل من 200 كلمة.\n"
           "رجّع JSON بس في سطر واحد، من غير أي كلام قبله أو بعده:\n"
           '{{"answer": "إجابتك كاملة", "citations": ["رابط اعتمدت عليه"]}}\n\n'
           "السؤال: {q}"),
    "en": ("Answer this the way you would for a person who asked you directly. Search the web "
           "if it makes your answer more accurate and current, and name specific places or "
           "products when that is genuinely useful. Under 200 words.\n"
           "Return ONLY one line of JSON, nothing before or after:\n"
           '{{"answer": "your full answer", "citations": ["url you relied on"]}}\n\n'
           "Question: {q}"),
}


def ask(q: dict, sample: int, model: str, timeout: int) -> dict:
    rec = {"id": f"{ENGINE}:{q['key']}:{sample}", "engine": ENGINE, "method": "claude -p + WebSearch",
           "model": model, "question_id": q["question_id"], "lang": q["lang"], "kind": q["kind"],
           "question": q["question"], "sample": sample,
           "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "answer": "", "citations": [], "error": ""}
    cmd = ["claude", "-p", "--model", model, "--no-session-persistence", "--output-format", "json",
           "--system-prompt", SYSTEM.format(date=today()),
           "--tools", "WebSearch", "--allowedTools", "WebSearch",
           "--strict-mcp-config", "--disable-slash-commands",
           WRAP[q["lang"]].format(q=q["question"])]
    with tempfile.TemporaryDirectory(prefix="masry-visibility-") as cwd:
        try:
            p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            rec["error"] = f"timeout after {timeout}s"
            return rec
    try:
        envelope = json.loads(p.stdout)
    except json.JSONDecodeError:
        rec["error"] = f"claude exited {p.returncode}: {(p.stderr or p.stdout)[:300]}"
        return rec
    if envelope.get("is_error"):
        rec["error"] = str(envelope.get("result", "claude reported an error"))[:300]
        return rec
    body = extract_json_object(envelope.get("result", ""))
    if not body or not isinstance(body.get("answer"), str):
        # Keep the raw reply: it is still an answer, just not in the shape we asked for.
        rec["answer"] = envelope.get("result", "")
        rec["error"] = "reply was not the requested JSON; raw text kept"
        return rec
    rec["answer"] = body["answer"]
    rec["citations"] = [c for c in body.get("citations", []) if isinstance(c, str) and c.startswith("http")]
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--business", required=True, help="business slug (folder name)")
    ap.add_argument("--samples", type=int, default=2, help="answers per question (default 2)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--only", default="", help="comma-separated question ids, e.g. q01,q03")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--date", default=today())
    ap.add_argument("--force", action="store_true", help="ask again even if an answer exists")
    a = ap.parse_args()

    load_business(a.business)  # validates the folder; nothing from it is sent
    qs = load_questions(a.business)
    if a.only:
        keep = {x.strip() for x in a.only.split(",")}
        qs = [q for q in qs if q["question_id"] in keep]
        if not qs:
            die(f"--only matched no questions: {a.only}")

    out = run_dir(a.business, a.date) / "answers.jsonl"
    done = {r["id"]: r for r in read_jsonl(out) if r.get("answer") and not r.get("error")}
    jobs = [(q, s) for q in qs for s in range(1, a.samples + 1)
            if a.force or f"{ENGINE}:{q['key']}:{s}" not in done]
    print(f"{len(jobs)} calls to make ({len(done)} already answered) -> {out}")

    results = dict(done)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        futs = {pool.submit(ask, q, s, a.model, a.timeout): (q, s) for q, s in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            r = f.result()
            results[r["id"]] = r
            flag = f"ERROR {r['error']}" if r["error"] else f"{len(r['citations'])} citations"
            print(f"  [{i}/{len(jobs)}] {r['id']}: {flag}")
            # rewrite after every answer so an interrupted run keeps what it got
            out.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n"
                                   for v in sorted(results.values(), key=lambda v: v["id"])), encoding="utf-8")
    errors = sum(1 for v in results.values() if v["error"])
    print(f"done: {len(results)} records, {errors} with errors")


if __name__ == "__main__":
    main()
