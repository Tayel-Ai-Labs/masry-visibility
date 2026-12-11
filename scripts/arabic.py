"""Find a business name inside an AI answer, in Arabic or Latin script (stdlib only).

Plain regex word matching misses most Arabic mentions:
  - spelling varies: أبو / ابو, كافيه / كافية, ى / ي, diacritics, tatweel (ـ)
  - prefixes stick to the word: وأبو طارق, بأبو طارق, لكافيه النخلة, للنخلة
  - names come wrapped in «guillemets» or "quotes"
  - Latin names vary in case and hyphens: Abou-Tarek, ABOU TAREK

normalize() folds all of that, and name_pattern() allows the prefixes.
"""
from __future__ import annotations

import re

_DIACRITICS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭ]")
_TATWEEL = "ـ"
_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ئ": "ي",
    "ة": "ه",
    "ؤ": "و",
    # Arabic-Indic digits -> ASCII, so "٩٥ جنيه" matches "95 جنيه"
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})
_SEPARATORS = re.compile(r"[\s\-_‐-―«»\"'“”‘’()\[\]{}.,،؛;:!?؟/|*#]+")

# Clitics that attach to the front of an Arabic word: و / ف (and), then ب / ل / ك (with, for, like).
_PREFIX = "(?:[وف])?(?:[بلك])?"


def normalize(text: str) -> str:
    """Fold Arabic spelling variants and punctuation so the same name compares equal."""
    text = _DIACRITICS.sub("", text.replace(_TATWEEL, ""))
    text = text.translate(_FOLD).lower()
    return " " + _SEPARATORS.sub(" ", text).strip() + " "


def _is_arabic(s: str) -> bool:
    return any("؀" <= ch <= "ۿ" for ch in s)


def name_pattern(names: list[str]) -> re.Pattern:
    """One regex that finds any of `names` in normalize()d text."""
    alts = []
    for raw in names:
        n = normalize(raw).strip()
        if not n:
            continue
        body = re.escape(n).replace(r"\ ", " ")
        if _is_arabic(n):
            if n.startswith("ال"):
                # ل + ال is written لل: "للنخله" means "for al-Nakhla"
                alts.append(f"{_PREFIX}{body}")
                alts.append(f"(?:[وف])?لل{re.escape(n[2:])}")
            else:
                alts.append(f"{_PREFIX}{body}")
        else:
            alts.append(body)
    if not alts:
        return re.compile(r"(?!x)x")
    alts.sort(key=len, reverse=True)
    return re.compile(r"(?<=\s)(?:" + "|".join(alts) + r")(?=\s)")


def find(names: list[str], text: str) -> int | None:
    """Position of the first mention of any of `names` in `text` (normalized), or None."""
    m = name_pattern(names).search(normalize(text))
    return m.start() if m else None
