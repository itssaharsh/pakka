"""Read one page and say which numbers can be used without checking.

  python check.py photo.jpg               a nutrition table
  python check.py --receipt photo.jpg     a shop receipt
  python check.py --saved off-0016000275294-2      a page from reads/, with the answers Patram gave then: needs no graphics card
"""
import argparse, json, pathlib, sys

from pakka import food, receipt
from pakka.data import CALLS, ROOT, form_of, parse_answers
from pakka.decide import FROZEN, FROZEN2, decide
from pakka.patram import open_photo, read_page, reader
from pakka.values import Value

ASKED = {"plain": "asked plainly", "first": "first", "second": "from the bottom up", "look1": "enlarged, part 1", "look2": "enlarged, part 2", "look3": "enlarged, part 3"}


def check(answers, form=food):
    """Patram's raw answers for one page -> {cell: status, value, reason, trust, readings}. Receipts keep the line of version 1: version 2 changed nothing for them."""
    out = decide(parse_answers(answers, form), json.loads((FROZEN if form is receipt else FROZEN2).read_text()))
    read = readings(answers, form)
    return {c: {**a, "readings": read[c]} for c, a in out.items()}


def readings(answers, form):
    """{cell: [[which question, what Patram said, how sure it was]]}, every reading that gave a number or said "unclear"."""
    out = {c: [] for c in form.CELLS}
    for a in answers:
        if a["call"] in ASKED:
            for c, r in form.parse_json_reading(a["text"], a["tokens"]).items():
                if r["value"] or r["unclear"]:
                    out[c].append([ASKED[a["call"]], str(r["value"]) if r["value"] else "unclear", round(r["probability"], 3)])
    return out


def unknown(answers, form=food):
    """One plain line when Pakka has no sums for this page, else nothing."""
    found = {c.split("|")[0] for c, v in parse_answers(answers, form)["first"].items() if v["value"]}
    if form is receipt and "total" not in found:
        return "Nothing is accepted. Patram found no total here, and without one Pakka knows no sums for this page."
    if form is food and len(found) < 3:
        return ("Nothing is accepted. Patram found fewer than three rows of a nutrition table. Either it could not read the table, or this is another kind of page, "
                "and Pakka knows no sums for those. For a shop receipt add --receipt.")


def table(answers):
    rows = []
    for c, a in answers.items():
        nutrient, _, column = c.partition("|")
        name = nutrient.replace("_", " ") + {"100g": ", per 100 g", "serving": ", per serving", "": ""}[column]
        rows.append(f"{name:28s} {str(Value(*a['value'])).removesuffix(' money') if a['value'] else '-':>12s}  {a['status']:8s} {a['reason']}".rstrip())
        if a["status"] == "review" and a["readings"]:
            rows.append(" " * 43 + "Patram read " + "; ".join(f"{said.removesuffix(' money')} ({which})" for which, said, _ in a["readings"]))
    return "\n".join(rows)


def saved(page):
    """(raw answers, kind of page) for a page in reads/."""
    for f in sorted((ROOT / "reads").glob("*.jsonl")):
        answers = [a for a in map(json.loads, open(f)) if a["page"] == page]
        if answers:
            return answers, form_of(f.stem)
    raise SystemExit(f"{page} is not in reads/. The names of all pages are in data/sets/.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo", nargs="?")
    ap.add_argument("--saved", metavar="PAGE")
    ap.add_argument("--receipt", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if bool(args.photo) == bool(args.saved):
        ap.error("give one photo, or --saved and the name of a page")
    if args.saved:
        answers, form = saved(args.saved)
    else:
        form = receipt if args.receipt else food
        if not pathlib.Path(args.photo).is_file():
            sys.exit(f"There is no file {args.photo}")
        photo, patram = open_photo(args.photo), reader(now=True)
        answers = read_page(patram.ask, photo, CALLS[1:], form)
    why = unknown(answers, form)
    if args.json:
        print(json.dumps({"nothing_accepted": why} if why else check(answers, form), indent=1))
    else:
        print(why or table(check(answers, form)))
