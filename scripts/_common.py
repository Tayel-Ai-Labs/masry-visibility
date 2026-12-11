"""Shared helpers for masry-visibility scripts (stdlib only)."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

CODE_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = CODE_ROOT / "templates"
# Per-business data lives outside the plugin, so updates never touch it.
DATA_HOME = Path(os.environ.get("MASRY_VISIBILITY_HOME") or Path.home() / ".masry-visibility").expanduser()
BUSINESSES = DATA_HOME / "businesses"

QUESTION_LINE = re.compile(r"^\s*-\s*\[([a-z]\d{2,3}):(ar|en)\]\s*(.+?)\s*$")


def die(msg: str, code: int = 1) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def today() -> str:
    return dt.date.today().isoformat()


def business_dir(slug: str) -> Path:
    d = BUSINESSES / slug
    if not d.is_dir():
        die(f"no business folder at {d}. Run: python3 scripts/new_business.py --slug {slug}")
    return d


def load_business(slug: str) -> dict:
    p = business_dir(slug) / "business.json"
    if not p.exists():
        die(f"missing {p}")
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg.setdefault("slug", slug)
    cfg.setdefault("names", [])
    cfg.setdefault("owned_urls", [])
    cfg.setdefault("competitors", {})
    cfg.setdefault("facts", "")
    if not cfg["names"]:
        die(f"{p}: 'names' is empty. List every spelling: Arabic, English, Franco.")
    return cfg


def load_questions(slug: str) -> list[dict]:
    """Lines like `- [q01:ar] question`. Same number, two languages = one pair.
    IDs starting with r are branded prompts (they name the business); the rest are buyer questions."""
    p = business_dir(slug) / "questions.md"
    if not p.exists():
        die(f"missing {p}")
    qs, seen = [], set()
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        m = QUESTION_LINE.match(line)
        if not m:
            continue
        qid, lang, text = m.groups()
        key = f"{qid}:{lang}"
        if key in seen:
            die(f"{p}:{n}: duplicate id [{key}]")
        seen.add(key)
        qs.append({"key": key, "question_id": qid, "lang": lang, "question": text,
                   "kind": "branded" if qid.startswith("r") else "buyer"})
    if not qs:
        die(f"{p}: no questions found. Format: - [q01:ar] سؤالك")
    return qs


def run_dir(slug: str, date: str | None = None) -> Path:
    d = business_dir(slug) / "runs" / (date or today())
    d.mkdir(parents=True, exist_ok=True)
    return d


def host_of(url: str) -> str:
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                die(f"{path}:{n}: bad JSON ({e})")
    return out


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def md_table(rows: list[dict], cols: list[str], headers: list[str] | None = None) -> str:
    if not rows:
        return "_none_\n"
    head = headers or cols
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")).replace("|", "/").replace("\n", " ") for c in cols) + " |")
    return "\n".join(out) + "\n"


def extract_json_object(text: str) -> dict | None:
    """The model is asked for one JSON object; tolerate code fences or stray prose around it."""
    text = text.strip()
    for candidate in (text, *re.findall(r"```(?:json)?\s*(.*?)```", text, re.S)):
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(text[start:end + 1])
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            return None
    return None
