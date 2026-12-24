"""Read one page and say which numbers can be used without checking.

  python check.py page.jpg          a photo or a PDF (its first page). Pakka finds out by itself whether it is a nutrition table, a GST bill or a shop receipt
  python check.py page.jpg --json   the same, with a status for every value
  python check.py --saved off-0016000275294-2      a page from reads/, with the answers Patram gave then: needs no graphics card
"""
import argparse, json, pathlib, sys

from pakka import bill, food, receipt
from pakka.data import CALLS, ROOT, form_of, parse_answers
from pakka.decide import FROZEN, FROZEN2, decide
from pakka.patram import open_photo, read_page, reader
from pakka.values import Value

ASKED = {"plain": "asked plainly", "first": "first", "second": "from the bottom up", "look1": "enlarged, part 1", "look2": "enlarged, part 2", "look3": "enlarged, part 3"}

FORMS = [food, bill, receipt]  # tried in this order. A GST bill also has a total, so it comes before the receipt
OTHER = "Pakka knows no sums for this page: Patram found no nutrition table, no GST bill and no receipt with a sum on it, or could not read it"


def recognise(ask, photo):
    """(raw answers, kind of page): the first form whose own numbers come back from the page. None when no form fits."""
    known = {}

    def once(image, prompt):
        if image is not photo:
            return ask(image, prompt)
        if prompt not in known:
            known[prompt] = ask(image, prompt)
        return known[prompt]
    for form in FORMS:
        if fits([{"call": c, **once(photo, form.PROMPTS[c])} for c in CALLS[1:]], form) and (form is not receipt or "yes" in once(photo, receipt.SURE)["text"].lower()):
            return read_page(once, photo, CALLS[1:], form), form
    return [], None


def fits(answers, form):
    """Either way of asking is enough: Patram returns an empty table for some clear photos."""
    return any(form.fits({c: r["value"] for c, r in form.parse_json_reading(a["text"], a["tokens"]).items() if r["value"]}, a["text"]) for a in answers if a["call"] in CALLS[1:])


def check(answers, form=food):
    """Patram's raw answers for one page -> {cell: status, value, reason, trust, readings}. form None: another kind of page, so every value is an abstain.
    Only food packets have a version 2; receipts and bills keep the line of version 1."""
    if not form:
        return {c: {"status": "abstain", "value": None, "reason": OTHER, "trust": 0.0, "readings": []} for f in FORMS for c in f.CELLS}
    out = decide(parse_answers(answers, form), json.loads((FROZEN2 if form is food else FROZEN).read_text()))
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
    ap.add_argument("photo", nargs="?", help="photo or PDF")
    ap.add_argument("--saved", metavar="PAGE")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if bool(args.photo) == bool(args.saved):
        ap.error("give one photo, or --saved and the name of a page")
    if args.saved:
        answers, form = saved(args.saved)
        form = form if fits(answers, form) else None
    else:
        if not pathlib.Path(args.photo).is_file():
            sys.exit(f"There is no file {args.photo}")
        try:
            photo = open_photo(args.photo)
        except OSError:
            sys.exit(f"{args.photo} is not a photo or a PDF that can be opened.")
        answers, form = recognise(reader(now=True).ask, photo)
    kind, out = form.NAME if form else "another kind of page", check(answers, form)
    if args.json:
        print(json.dumps({"page": kind, "answers": out}, indent=1))
    else:
        print(f"This page: {kind}\n{table(out) if form else 'abstain, for every value. ' + OTHER + '.'}")
