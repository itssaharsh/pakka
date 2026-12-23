"""The test packets of version 2: data/sets/india2.jsonl and data/sets/new2.jsonl. Nobody had opened them before the rules of version 2 were frozen.

  python scripts/build_version2.py              fetch the photos named in the two picks files and write the sets
  python scripts/build_version2.py candidates   which packets were looked at: the next ones in the order of the earlier sets

A packet whose photo does not show what amount its numbers are for stays in, with nothing printed per 100 g and nothing per serving (EVALUATION.md, "Version 2, the plan").
"""
import csv, sys

import build_india, build_new_line
from build_sets import CACHE, ROOT

INDIA, OTHER = 136, 112


def candidates():
    """[(set, page, link)]. Needs data/cache/india.tsv, the part of the dump that build_india.py was given, and build_new_line.py candidates 880."""
    with open(ROOT / "data/sets/line2_picks.csv", newline="") as f:
        seen = {r["barcode"] for r in csv.DictReader(f)}
    indian = [(code, url) for code, url in build_india.candidates(CACHE / "india.tsv", 10**6)[180:] if code not in seen]
    out = [("india2", f"india-{code}", url) for code, url in indian[:INDIA]]
    with open(CACHE / "line2_candidates.csv", newline="") as f:
        english = [r for r in csv.DictReader(f) if r["english"] == "yes" and r["barcode"] not in seen and not r["barcode"].startswith("890")]
    return out + [("new2", f"new-{r['barcode']}", build_new_line.photo_url(r["barcode"], r["photo"]) + ".jpg") for r in english[:OTHER]]


if __name__ == "__main__":
    if sys.argv[1:] == ["candidates"]:
        for row in candidates():
            print(*row)
    else:
        build_india.write_set("india2", "india")
        build_india.write_set("new2", "new")
