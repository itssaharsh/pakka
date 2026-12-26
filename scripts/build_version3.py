"""The test packets of version 3: data/sets/india3.jsonl. Nobody had opened them before the rules of version 3 were frozen.

  python scripts/build_version3.py              fetch the photos named in data/sets/india3_picks.csv and write the set
  python scripts/build_version3.py candidates   which packets were looked at: the next 215 Indian ones after those of version 2
"""
import csv, sys

import build_india
from build_sets import CACHE, ROOT
from build_version2 import INDIA

HOW_MANY = 215


def candidates():
    """[(page, link)]. Needs data/cache/india.tsv, the part of the dump that build_india.py was given."""
    with open(ROOT / "data/sets/line2_picks.csv", newline="") as f:
        seen = {r["barcode"] for r in csv.DictReader(f)}
    indian = [(code, url) for code, url in build_india.candidates(CACHE / "india.tsv", 10**6)[180:] if code not in seen]
    return [(f"india-{code}", url) for code, url in indian[INDIA:][:HOW_MANY]]


if __name__ == "__main__":
    if sys.argv[1:] == ["candidates"]:
        for row in candidates():
            print(*row)
    else:
        build_india.write_set("india3", "india")
