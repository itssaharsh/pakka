"""A use of Pakka, not a test of it: compare the numbers it accepts with what volunteers typed on Open Food Facts for the same barcode.

  python scripts/database_check.py          print what was compared, what was left out and why, and every wrong entry
  python scripts/database_check.py --ask    ask the site again, one packet every 4.3 seconds (it allows 15 a minute), into data/cache/typed_today.jsonl

data/database/typed.jsonl    what the site held on the date in each line. Open Food Facts contributors, Open Database License
data/database/verdicts.csv   one line for every difference: what the packet prints in the site's own nutrition photo (read twice, blind), and why the two differ
data/database/author_check.csv  what the author of the entry read in the photo, one value on each packet with a wrong entry, and ten of the test's right answers; seven were asked twice
Nothing was changed or posted on the site. Left out: kJ, and every number the site works out itself. Only the same column is compared.
"""
import argparse, csv, json, time, urllib.error, urllib.request
from collections import Counter, defaultdict

from pakka.data import ROOT, load_pages, load_reads
from pakka.decide import FROZEN2, decide
from pakka.values import Value, same

HERE = ROOT / "data/database"
NAMES = {"energy_kcal": "energy-kcal", "fat": "fat", "saturated_fat": "saturated-fat", "carbohydrate": "carbohydrates", "sugars": "sugars", "fibre": "fiber", "protein": "proteins", "salt": "salt", "sodium": "sodium"}
UNITS = {"g": 1.0, "mg": 1e-3, "µg": 1e-6, "kcal": 1.0}
SETS = ["india_tune", "india", "india2", "line2", "new2"]  # the packets whose photos come from the live site
FIELDS = "code,product_name,quantity,serving_size,nutrition,last_modified_t,image_nutrition_url,data_quality_tags"
WRONG = "wrong entry"


def typed(product):
    """{cell: (number as typed, unit)} for the packet as it is sold. A number the site only estimated has no value_string or another source."""
    out = {}
    for s in (product.get("nutrition") or {}).get("input_sets") or []:
        column = {"100g": "100g", "100ml": "100g", "serving": "serving"}.get(s.get("per"))
        if column and s.get("source") == "packaging" and s.get("preparation") == "as_sold":
            for ours, theirs in NAMES.items():
                n = (s.get("nutrients") or {}).get(theirs) or {}
                if n.get("value_string") not in (None, "") and (n.get("unit") or "g") in UNITS:
                    out[f"{ours}|{column}"] = (str(n["value_string"]), n.get("unit") or "g")
    return out


def short(line):
    """What we keep of one answer of the site."""
    p = line["answer"].get("product") or {}
    return {"page": line["page"], "asked": line["asked"], "name": p.get("product_name"), "serving_size": p.get("serving_size"), "photo": (p.get("image_nutrition_url") or "").replace(".400.jpg", ".full.jpg"),
            "typed": typed(p), "flagged": [t for t in p.get("data_quality_tags") or [] if t.startswith("en:nutrition-") and not t.startswith("en:nutrition-data-") and not t.endswith(("completed", "selected"))]}  # flagged: the site itself says that a number may be wrong


def step(text, unit):
    """Half of the last digit that is written down, in grams or kcal."""
    decimals = len(text.partition(".")[2].rstrip("0"))
    return 0.5 * 10.0 ** -decimals * UNITS[unit]


def agrees(printed: Value, text, unit):
    """The same number, allowing for rounding by whoever typed it."""
    if printed.unit == "trace":
        return float(text) == 0
    a, b = printed.number * UNITS[printed.unit], float(text) * UNITS[unit]
    if printed.less_than and b <= a:
        return True
    return abs(a - b) <= max(step(f"{printed.number:f}".rstrip("0"), printed.unit), step(text, unit)) * (1 + 1e-6)


def pakka(r, frozen=json.loads(FROZEN2.read_text())):
    return {c: Value(*a["value"]) for c, a in decide(r, frozen).items() if a["status"] == "accept"}


def patram_alone(r):
    """Every number Patram gives to the plain question. The 17 packets of india_tune were never asked it: there, the first question."""
    asked = r["first"] if all(a["unclear"] for a in r["plain"].values()) else r["plain"]
    return {c: a["value"] for c, a in asked.items() if a["value"]}


def differences(there, who=pakka):
    """there: {page: {cell: (text, unit)}}. who: whose numbers to compare. Returns [(page, cell, its number, typed text, typed unit)] and what was counted on the way,
    with "misread": its number is not what our own label says that the photo it read prints. Where we have no label for that value, it is not counted."""
    out, n = [], Counter()
    for name in SETS:
        pages = [p for p in load_pages(name) if p["page"] in there]
        labels = {p["page"]: p for p in pages}
        for page, r in load_reads(name, pages).items():
            n["packets"] += 1
            accepted = {c: v for c, v in who(r).items() if not c.startswith("energy_kj")}
            both = [c for c in accepted if c in there[page]]
            n.update(accepted=len(accepted), compared=len(both), packets_compared=bool(both))
            apart = [c for c in both if not agrees(accepted[c], *there[page][c])]
            out += [(page, c, accepted[c], *there[page][c]) for c in apart]
            n["misread"] += sum(c in labels[page]["cells"] and not same(accepted[c], labels[page]["truth"][c]) for c in apart)
    return out, n


def ask(path):
    """Every packet once. Run it again and it goes on where it stopped."""
    done = {json.loads(line)["page"] for line in open(path)} if path.exists() else set()
    for page in (p["page"] for s in SETS for p in load_pages(s)):
        if page in done:
            continue
        url = f"https://world.openfoodfacts.org/api/v3.5/product/{page.split('-')[1]}.json?fields={FIELDS}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "nutrition-label-research/1.0"}), timeout=60) as r:
                answer = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            answer = {}
        with open(path, "a") as f:
            f.write(json.dumps(short({"page": page, "asked": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "answer": answer}), ensure_ascii=False) + "\n")
        time.sleep(4.3)


def load():
    entries = {e["page"]: e for e in map(json.loads, open(HERE / "typed.jsonl"))}
    return entries, {(r["page"], r["cell"]): r for r in csv.DictReader(open(HERE / "verdicts.csv"))}


def author_check():
    """How often the author read in the photo what we read, what is typed in the database, or could not tell: at the first look, and with the second look at seven of them."""
    rows = [r for r in csv.DictReader(open(HERE / "author_check.csv")) if r["kind"] == "find"]
    return [Counter("same" if said == r["we_read"] else "typed" if said == r["other_number"] else said for r, said in looks)
            for looks in ([(r, r["author_read"]) for r in rows], [(r, r["second_look"] or r["author_read"]) for r in rows])]


def main():
    entries, verdicts = load()
    there = {p: e["typed"] for p, e in entries.items()}
    found, n = differences(there)
    assert {(p, c) for p, c, *_ in found} == set(verdicts), "every difference needs a verdict, and every verdict a difference"
    dates = sorted(e["asked"][:10] for e in entries.values())
    print(f"Open Food Facts on {dates[0]}{'' if dates[0] == dates[-1] else ' to ' + dates[-1]}, against what Pakka version 2 accepts from Patram's saved answers")
    print(f"{n['packets']} packets, {n['accepted']} accepted values (kJ left out). For {n['compared']} of them, on {n['packets_compared']} packets, somebody typed a number for the same column.")
    print(f"{len(found)} differ by more than rounding, on {len({f[0] for f in found})} packets:")
    kinds, on = Counter(v["verdict"] for v in verdicts.values()), defaultdict(set)
    for (page, _), v in verdicts.items():
        on[v["verdict"]].add(page)
    for kind, k in kinds.most_common():
        print(f"  {kind:42s} {k:4d} values on {len(on[kind]):3d} packets")
    alone, m = differences(there, patram_alone)
    wrong = {k for k, v in verdicts.items() if v["verdict"] == WRONG}
    seen = {f[:2] for f in alone} & wrong
    print("\nThe same comparison with every number Patram gives to the plain question. A false alarm: it differs because the reader misread its photo, by our labels.")
    print(f"  Patram alone  {m['compared']} compared, {len(alone)} differ, at least {m['misread']} of them false alarms. It also sees {len(seen)} of the {len(wrong)} wrong entries, on {len({p for p, _ in seen})} of the {len(on[WRONG])} packets.")
    print(f"  Pakka         {n['compared']} compared, {len(found)} differ, {n['misread']} of them false alarms.")
    print("  Patram's other differences were not looked at one by one, so there may be more wrong entries among them.")
    flagged = [p for p in on[WRONG] if entries[p]["flagged"]]
    print(f"\nWrong entries, {kinds[WRONG]} values on {len(on[WRONG])} packets. The site's own checks doubt a number on {len(flagged)} of these packets, and on {len([1 for e in entries.values() if e['flagged']])} of all {len(entries)}.")
    one, two = author_check()
    print(f"The author of this entry read one value on each of the {sum(one.values())} packets from its photo. Our number, the typed one, could not tell: {one['same']}, {one['typed']}, {one['cannot tell']} at the first look; {two['same']}, {two['typed']}, {two['cannot tell']} after a second look at those that did not match. Notes in data/database/author_check.csv.")
    for (page, cell), v in verdicts.items():
        if v["verdict"] == WRONG:
            print(f"  {page.split('-')[1]:14s} {str(entries[page]['name'])[:34]:34s} {cell.replace('|', ' per '):26s} packet {v['printed']:>10s}   typed {float(v['typed']):g} {v['unit']:5s} {v['why']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ask", action="store_true")
    if ap.parse_args().ask:
        ask(ROOT / "data/cache/typed_today.jsonl")
    else:
        main()
