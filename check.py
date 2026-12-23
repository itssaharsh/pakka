"""Read the nutrition table on your own photo:  python check.py photo.jpg [--json]"""
import argparse, json

from pakka.data import CALLS, parse_answers
from pakka.decide import FROZEN2, decide
from pakka.patram import open_photo, read_page, reader
from pakka.values import CELLS, Value


def check(ask, photo, frozen):
    return decide(parse_answers(read_page(ask, photo, CALLS[1:])), frozen)


def table(answers):
    rows = []
    for c in CELLS:
        a, (nutrient, column) = answers[c], c.split("|")
        name = f"{nutrient.replace('_', ' ')}, {'per 100 g' if column == '100g' else 'per serving'}"
        rows.append(f"{name:28s} {str(Value(*a['value'])) if a['value'] else '-':>12s}  {a['status']:8s} {a['reason']}".rstrip())
    return "\n".join(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("photo")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    answers = check(reader().ask, open_photo(args.photo), json.loads(FROZEN2.read_text()))
    print(json.dumps(answers, indent=1) if args.json else table(answers))
