#!/usr/bin/env python3
"""Score every answer, measure the Arabic/English gap, and write the owner's report.

  python3 score.py --business abou-tarek [--date YYYY-MM-DD]

Status of one answer, best first:
  recommended  the judge said it steers the reader to the business (judgments.csv)
  cited        it cites a page the business owns (website, Facebook, Instagram, Maps, ...)
  named        it mentions the business by any spelling in business.json "names"
  missing      none of the above

A question's status is its best answer across samples. Questions come in pairs
(same id, :ar and :en), so the gap between languages is measured on the same
question, not on two different question sets.

Writes runs/<date>/scored.csv, summary.md (English, for us) and report.md
(Egyptian Arabic, for the owner). Adapted from seo-kingdom's score_visibility.py
(MIT, Evan Mattson); Arabic matching and the language gap are ours.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import arabic  # noqa: E402
from _common import business_dir, die, host_of, load_business, load_questions, md_table, read_jsonl, run_dir, today, write_csv  # noqa: E402

RANK = {"missing": 0, "named": 1, "cited": 2, "recommended": 3}

# --- owner report strings (customer-facing Egyptian Arabic; keep all Arabic here) ---
AR = {
    "title": "تقرير ظهورك في الذكاء الاصطناعي: {name}",
    "date": "تاريخ الفحص: {date}. المحرّك: {engines}.",
    "headline": "سألنا الـ AI {n} بالمصري، زي ما الزبون بيسأل. اسمك ظهر في **{ar_vis} من {ar_n}**. "
                "ولما سألنا نفس الأسئلة بالإنجليزي، ظهر في **{en_vis} من {en_n}**.",
    "rec": "ومن دول، رشّحك فعلًا (مش مجرد ذكر اسمك) في {ar_rec} بالمصري و{en_rec} بالإنجليزي.",
    "q_one": "سؤال واحد", "q_two": "سؤالين", "q_few": "{n} أسئلة", "q_many": "{n} سؤال",
    "none": "مفيش.",
    "gap_title": "## أسئلة بتظهر فيها بالإنجليزي بس",
    "gap_body": "دي نفس الأسئلة، بس لما اتسألت بالمصري اسمك اختفى:",
    "queue_title": "## الأسئلة اللي مش ظاهر فيها خالص (دي شغلتنا الجاية)",
    "who_title": "## مين بيتذكر في الإجابات المصري",
    "cited_title": "## المواقع اللي الـ AI بيقرا منها لما بيتسأل بالمصري",
    "cited_body": "دي المواقع اللي بيصدّقها. اتأكد إن اسمك ومعلوماتك مكتوبين فيها صح:",
    "who_you": "إنت",
    "sources_title": "## المواقع اللي الـ AI بيعتمد عليها لما مابيذكركش",
    "sources_body": "لو اسمك اتكتب صح في المواقع دي، فرصتك تظهر بتزيد:",
    "facts_title": "## معلومات غلط الـ AI بيقولها عنك",
    "facts_none": "مفيش معلومات غلط اتلقطت المرة دي.",
    "facts_unchecked": "ماقدرناش نراجع صحة المعلومات، لأن صاحب المكان مابعتش أسعاره ومواعيده وفروعه. "
                       "ابعتهالنا ونراجعها الشهر الجاي.",
    "changes_title": "## اتغير إيه من آخر فحص ({prev})",
    "changes_none": "مفيش تغيير.",
    "first_run": "ده أول فحص، فالمقارنة هتبدأ من الشهر الجاي.",
    "status": {"recommended": "رشّحك", "cited": "استشهد بصفحتك", "named": "ذكر اسمك", "missing": "مش موجود"},
    "col_q": "السؤال", "col_name": "الاسم", "col_n": "عدد الإجابات", "col_site": "الموقع",
    "col_times": "عدد المرات", "col_was": "كان", "col_now": "بقى", "col_err": "الغلط",
    "note": "ملحوظة: الإجابات دي من Claude وهو بيبحث على النت. اللي الناس بتشوفه على ChatGPT "
            "أو Gemini ممكن يختلف، فاعتبر الأرقام دي اتجاه بنتابعه كل شهر، مش حكم نهائي.",
}


def n_questions(n: int) -> str:
    """Egyptian number agreement: سؤال واحد، سؤالين، 3 أسئلة، 11 سؤال."""
    if n == 1:
        return AR["q_one"]
    if n == 2:
        return AR["q_two"]
    return (AR["q_few"] if 3 <= n % 100 <= 10 else AR["q_many"]).format(n=n)


def display_name(name: str, aliases: list[str]) -> str:
    """Show the owner a competitor's Arabic spelling when there is one."""
    return next((x for x in aliases if any("\u0600" <= ch <= "\u06ff" for ch in x)), name)


def load_judgments(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        return {row["id"]: row for row in csv.DictReader(f)}


def best(rows: list[dict]) -> dict:
    out = {}
    for r in rows:
        k = (r["engine"], r["question_id"], r["lang"])
        if k not in out or RANK[r["status"]] > RANK[out[k]]:
            out[k] = r["status"]
    return out


def previous_run(slug: str, date: str) -> tuple[str | None, dict]:
    runs = business_dir(slug) / "runs"
    for d in sorted((p for p in runs.iterdir() if p.is_dir()), reverse=True):
        if d.name < date and (d / "scored.csv").exists():
            with (d / "scored.csv").open(newline="", encoding="utf-8") as f:
                return d.name, best(list(csv.DictReader(f)))
    return None, {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--business", required=True)
    ap.add_argument("--date", default=today())
    a = ap.parse_args()

    cfg = load_business(a.business)
    rd = run_dir(a.business, a.date)
    recs = read_jsonl(rd / "answers.jsonl")
    if not recs:
        die(f"no answers in {rd / 'answers.jsonl'}")
    judg = load_judgments(rd / "judgments.csv")

    owned = [u.lower() for u in cfg["owned_urls"]]
    biz = arabic.name_pattern(cfg["names"])
    comps = {name: arabic.name_pattern([name, *aliases]) for name, aliases in cfg["competitors"].items()}

    def is_own(url: str) -> bool:
        u = url.lower()
        return any(o in u or host_of(u) == o for o in owned)

    scored, pending = [], []
    for r in recs:
        text = arabic.normalize(r.get("answer") or "")
        named = bool(biz.search(text))
        cited = any(is_own(c) for c in r.get("citations", []))
        mentions = sorted(c for c, rx in comps.items() if rx.search(text))
        j = judg.get(r["id"], {})
        rec = (j.get("recommended") or "").lower() == "yes"
        status = "recommended" if rec else "cited" if cited else "named" if named else "missing"
        if not r.get("answer"):
            status = "missing"
        if (named or cited) and not j.get("recommended"):
            pending.append(r["id"])
        scored.append({**{k: r.get(k, "") for k in ("id", "engine", "model", "question_id", "lang", "kind",
                                                     "sample", "question")},
                       "status": status, "named": named, "cited": cited,
                       "competitors": ";".join(mentions), "n_citations": len(r.get("citations", [])),
                       "fact_errors": j.get("fact_errors", ""), "error": r.get("error", "")})
    write_csv(rd / "scored.csv", scored, list(scored[0].keys()))

    b = best(scored)
    engines = sorted({r["engine"] for r in scored})
    qtext = {(r["question_id"], r["lang"]): r["question"] for r in scored}
    # questions.md is the source of truth for wording (records keep what was sent)
    qtext.update({(q["question_id"], q["lang"]): q["question"] for q in load_questions(a.business)})
    buyer = sorted({r["question_id"] for r in scored if r["kind"] == "buyer"})

    # per engine and language: how many buyer questions show the business at all
    lang_rows = []
    for e in engines:
        for lang in ("ar", "en"):
            asked = [q for q in buyer if (e, q, lang) in b]
            c = Counter(b[(e, q, lang)] for q in asked)
            lang_rows.append({"engine": e, "lang": lang, **{k: c.get(k, 0) for k in RANK},
                              "total": len(asked),
                              "visible": f"{(len(asked) - c.get('missing', 0)) / max(1, len(asked)):.0%}"})

    # the gap: same question, visible in English, missing in Arabic (and the reverse)
    gap_en_only, gap_ar_only = [], []
    for e in engines:
        for q in buyer:
            ar, en = b.get((e, q, "ar")), b.get((e, q, "en"))
            if ar is None or en is None:
                continue
            if ar == "missing" and en != "missing":
                gap_en_only.append({"engine": e, "id": q, "en": en, "question": qtext[(q, "ar")]})
            if en == "missing" and ar != "missing":
                gap_ar_only.append({"engine": e, "id": q, "ar": ar, "question": qtext[(q, "en")]})

    # share of voice per language (buyer answers that mention each name)
    sov = {"ar": Counter(), "en": Counter()}
    for r in scored:
        if r["kind"] != "buyer":
            continue
        if r["named"]:
            sov[r["lang"]]["(you)"] += 1
        for c in filter(None, r["competitors"].split(";")):
            sov[r["lang"]][c] += 1
    sov_rows = [{"name": n, "ar": sov["ar"].get(n, 0), "en": sov["en"].get(n, 0)}
                for n in sorted(set(sov["ar"]) | set(sov["en"]), key=lambda n: -(sov["ar"][n] + sov["en"][n]))]

    missing_q = {(q, lang) for (e, q, lang), s in b.items() if s == "missing"}
    third_missing = Counter(host_of(c) for r in recs if (r["question_id"], r["lang"]) in missing_q
                            for c in r.get("citations", []) if not is_own(c))
    facts = [r for r in scored if r["fact_errors"]]
    prev_date, prev = previous_run(a.business, a.date)
    changes = [{"engine": e, "id": f"{q}:{lang}", "was": prev[(e, q, lang)], "now": s}
               for (e, q, lang), s in b.items() if (e, q, lang) in prev and prev[(e, q, lang)] != s]
    errors = [r for r in scored if r["error"]]
    samples = Counter((r["engine"], r["question_id"], r["lang"]) for r in scored)
    n_samples = sorted(set(samples.values()))

    # ---------- summary.md (English, for us) ----------
    md = [f"# AI visibility: {cfg['slug']} ({a.date})\n",
          f"Engines: {', '.join(engines)}. Samples per question: {', '.join(map(str, n_samples))}. "
          f"Previous run: {prev_date or 'none'}.\n",
          "## Buyer questions, best status per engine and language\n",
          md_table(lang_rows, ["engine", "lang", "recommended", "cited", "named", "missing", "total", "visible"]),
          f"## Language gap: visible in English, missing in Arabic ({len(gap_en_only)})\n",
          md_table(gap_en_only, ["engine", "id", "en", "question"]),
          f"## Visible in Arabic, missing in English ({len(gap_ar_only)})\n",
          md_table(gap_ar_only, ["engine", "id", "ar", "question"]),
          "## Share of voice (buyer answers that mention each)\n",
          md_table(sov_rows, ["name", "ar", "en"]),
          "## Third-party domains cited where the business is missing\n",
          md_table([{"domain": d, "citations": n} for d, n in third_missing.most_common(15)], ["domain", "citations"]),
          "## Wrong facts\n", md_table(facts, ["id", "fact_errors"]) if facts else "_none flagged_\n",
          "## Changes since last run\n", md_table(changes, ["engine", "id", "was", "now"])]
    if pending:
        md += [f"## Waiting for a judgment ({len(pending)})\n",
               "Named or cited but not judged yet. Run judge.py, then score.py again.\n",
               "\n".join(f"- {i}" for i in pending) + "\n"]
    if errors:
        md += ["## Errors\n", md_table(errors, ["id", "error"])]
    (rd / "summary.md").write_text("\n".join(md), encoding="utf-8")

    # ---------- report.md (Egyptian Arabic, for the owner) ----------
    def lr(lang):
        return next((r for r in lang_rows if r["lang"] == lang), {"total": 0, "missing": 0, "recommended": 0})
    ar, en = lr("ar"), lr("en")
    st = AR["status"]
    # missing in every language and engine: nothing to build on yet
    queue = [{"q": qtext[(q, "ar")]} for q in buyer if (q, "ar") in qtext
             and all(b.get((e, q, lang), "missing") == "missing" for e in engines for lang in ("ar", "en"))]
    rep = [f"# {AR['title'].format(name=cfg['names'][0])}\n",
           AR["date"].format(date=a.date, engines="، ".join(engines)) + "\n",
           AR["headline"].format(n=n_questions(ar["total"]), ar_vis=ar["total"] - ar["missing"], ar_n=ar["total"],
                                 en_vis=en["total"] - en["missing"], en_n=en["total"]) + "\n",
           AR["rec"].format(ar_rec=ar["recommended"], en_rec=en["recommended"]) + "\n"]
    if gap_en_only:
        rep += [AR["gap_title"] + "\n", AR["gap_body"] + "\n",
                md_table([{"q": g["question"]} for g in gap_en_only], ["q"], [AR["col_q"]])]
    shown = {n: display_name(n, al) for n, al in cfg["competitors"].items()}
    rep += [AR["queue_title"] + "\n", md_table(queue, ["q"], [AR["col_q"]]) if queue else AR["none"] + "\n",
            AR["who_title"] + "\n",
            md_table([{"name": AR["who_you"] if r["name"] == "(you)" else shown.get(r["name"], r["name"]), "n": r["ar"]}
                      for r in sov_rows if r["ar"]], ["name", "n"], [AR["col_name"], AR["col_n"]])]
    cited_ar = Counter(host_of(c) for r in recs if r["lang"] == "ar" for c in r.get("citations", []) if not is_own(c))
    if cited_ar:
        rep += [AR["cited_title"] + "\n", AR["cited_body"] + "\n",
                md_table([{"d": d, "n": n} for d, n in cited_ar.most_common(8)], ["d", "n"], [AR["col_site"], AR["col_times"]])]
    if third_missing:
        rep += [AR["sources_title"] + "\n", AR["sources_body"] + "\n",
                md_table([{"d": d} for d, _ in third_missing.most_common(8)], ["d"], [AR["col_site"]])]
    rep += [AR["facts_title"] + "\n",
            md_table([{"q": r["question"], "e": r["fact_errors"]} for r in facts], ["q", "e"],
                     [AR["col_q"], AR["col_err"]]) if facts
            else (AR["facts_none"] if cfg.get("facts") else AR["facts_unchecked"]) + "\n"]
    if prev_date:
        rep += [AR["changes_title"].format(prev=prev_date) + "\n",
                md_table([{"q": qtext.get(tuple(c["id"].split(":")), c["id"]), "was": st[c["was"]], "now": st[c["now"]]}
                          for c in changes], ["q", "was", "now"], [AR["col_q"], AR["col_was"], AR["col_now"]])
                if changes else AR["changes_none"] + "\n"]
    else:
        rep += [AR["first_run"] + "\n"]
    rep += ["---\n", AR["note"] + "\n"]
    (rd / "report.md").write_text("\n".join(rep), encoding="utf-8")

    print(rd / "summary.md")
    print(rd / "report.md")
    for r in lang_rows:
        print(f"  {r['engine']} [{r['lang']}]: rec={r['recommended']} cited={r['cited']} named={r['named']} "
              f"missing={r['missing']} / {r['total']}  visible={r['visible']}")
    print(f"  gap: {len(gap_en_only)} questions visible in English only, {len(gap_ar_only)} in Arabic only")
    if pending:
        print(f"  {len(pending)} answers waiting for judge.py")


if __name__ == "__main__":
    main()
