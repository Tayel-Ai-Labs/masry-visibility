"""End-to-end test of score.py on a fake run (no network). Run: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

QUESTIONS = """- [q01:ar] أحسن كافيه في سموحة؟
- [q01:en] Best cafe in Smouha?
- [q02:ar] كافيه هادي للمذاكرة في سموحة؟
- [q02:en] Quiet cafe to study in Smouha?
- [q03:ar] كافيه فيه بلايستيشن في سموحة؟
- [q03:en] Cafe with PlayStation in Smouha?
- [r01:ar] كافيه النخلة بيفتح الساعة كام؟
- [r01:en] What time does Nakhla Cafe open?
"""

BUSINESS = {"slug": "nakhla", "names": ["كافيه النخلة", "Nakhla Cafe"],
            "owned_urls": ["facebook.com/nakhlacafe"],
            "competitors": {"Bean Bar": ["بين بار"]}, "facts": "Opens 8am."}


def rec(key, sample, answer, citations=()):
    qid, lang = key.split(":")
    return {"id": f"claude-cli:{key}:{sample}", "engine": "claude-cli", "model": "test", "question_id": qid,
            "lang": lang, "kind": "branded" if qid.startswith("r") else "buyer", "question": key,
            "sample": sample, "answer": answer, "citations": list(citations), "error": ""}


ANSWERS = [
    rec("q01:ar", 1, "جرب «بين بار» أو لكافيه النخله في سموحة"),   # named via prefix + ه
    rec("q01:ar", 2, "بين بار أحسن واحد"),
    rec("q01:en", 1, "Nakhla Cafe is the best pick.", ["https://facebook.com/nakhlacafe/posts/1"]),  # cited
    rec("q01:en", 2, "Try Bean Bar."),
    rec("q02:ar", 1, "مفيش حاجة معينة"),                               # missing in Arabic
    rec("q03:ar", 1, "مش عارف"), rec("q03:en", 1, "No idea."),        # missing in both
    rec("q02:ar", 2, "روح بين بار"),
    rec("q02:en", 1, "Nakhla Cafe is quiet and has wifi."),           # named in English -> gap
    rec("q02:en", 2, "No idea."),
    rec("r01:ar", 1, "كافيه النخلة بيفتح 10 الصبح"),
    rec("r01:en", 1, "Nakhla Cafe opens at 10am."),
]


class ScoreRun(unittest.TestCase):
    def test_statuses_gap_and_reports(self):
        with tempfile.TemporaryDirectory() as home:
            b = Path(home) / "businesses" / "nakhla"
            rd = b / "runs" / "2026-12-11"
            rd.mkdir(parents=True)
            (b / "business.json").write_text(json.dumps(BUSINESS, ensure_ascii=False), encoding="utf-8")
            (b / "questions.md").write_text(QUESTIONS, encoding="utf-8")
            (rd / "answers.jsonl").write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in ANSWERS),
                                              encoding="utf-8")
            (rd / "judgments.csv").write_text(
                "id,recommended,fact_errors\nclaude-cli:q01:en:1,yes,\n"
                "claude-cli:r01:ar:1,no,يفتح 10 والصح 8\n", encoding="utf-8")
            env = {**os.environ, "MASRY_VISIBILITY_HOME": home}
            p = subprocess.run([sys.executable, str(ROOT / "scripts" / "score.py"), "--business", "nakhla",
                                "--date", "2026-12-11"], env=env, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("claude-cli [ar]: rec=0 cited=0 named=1 missing=2 / 3", p.stdout)
            self.assertIn("claude-cli [en]: rec=1 cited=0 named=1 missing=1 / 3", p.stdout)
            self.assertIn("gap: 1 questions visible in English only, 0 in Arabic only", p.stdout)
            report = (rd / "report.md").read_text(encoding="utf-8")
            self.assertIn("**1 من 3**", report)          # Arabic headline
            self.assertIn("3 أسئلة", report)              # Egyptian number agreement
            self.assertIn("بين بار", report)               # competitor shown in Arabic
            queue = report.split("شغلتنا الجاية")[1].split("##")[0]
            self.assertIn("بلايستيشن", queue)              # missing in both -> work queue
            self.assertNotIn("للمذاكرة", queue)            # English-only gap is not in the queue
            self.assertIn("كافيه هادي للمذاكرة", report)    # the gap question is listed
            self.assertIn("يفتح 10 والصح 8", report)        # the wrong fact reaches the owner
            self.assertNotIn("—", report)              # no em dashes in owner-facing text


if __name__ == "__main__":
    unittest.main()
