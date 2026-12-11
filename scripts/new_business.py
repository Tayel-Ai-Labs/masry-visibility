#!/usr/bin/env python3
"""Create the folder for a business to track.

  python3 new_business.py --slug el-nakhla-cafe

Copies templates/business.json and templates/questions.md into
$MASRY_VISIBILITY_HOME/businesses/<slug>/ (default ~/.masry-visibility).
Never overwrites an existing file.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import BUSINESSES, TEMPLATES, die  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slug", required=True, help="lowercase-with-dashes, e.g. el-nakhla-cafe")
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug):
        die("slug must be lowercase letters, digits and dashes")
    d = BUSINESSES / a.slug
    (d / "runs").mkdir(parents=True, exist_ok=True)
    for name in ("business.json", "questions.md"):
        dst = d / name
        if dst.exists():
            print(f"kept   {dst}")
            continue
        dst.write_text((TEMPLATES / name).read_text(encoding="utf-8").replace("{{slug}}", a.slug), encoding="utf-8")
        print(f"wrote  {dst}")


if __name__ == "__main__":
    main()
