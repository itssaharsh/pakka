"""Pages, their right answers, and Patram's saved raw answers."""
import csv, json, pathlib

from pakka import food, receipt
from pakka.reading import merge_looks, unread
from pakka.values import Value, parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
CALLS = ["plain", "first", "second"]  # plain: no way out offered. first and second: two ways of asking, "unclear" allowed.
FINAL = {"heldout": "Test packets, never used for tuning", "bench_test": "Public benchmark packets", "india": "Indian packets", "stress": "Stress set", "receipts": "Receipts"}  # closed until the line is frozen
NEW = {"india2": "New Indian packets", "new2": "Other new packets"}  # the test of version 2, closed until its line is frozen
LAST = {"india3": "Newest Indian packets"}  # the test of version 3


def form_of(name):
    """The kind of page in a set: which cells it has, how to ask for them, and which sums it must obey."""
    return receipt if name.startswith("receipts") else food


def load_pages(name):
    """[{page, kind, truth: {cell: Value or None}, cells: the ones we score}]. 'stress', 'india' and 'receipts' are their final parts; 'stress_tune' and so on are the parts for tuning.
    A value that is printed but that no person can read is not scored: nobody knows the right answer."""
    file, wanted = name.removesuffix("_tune"), "tune" if name.endswith("_tune") else "final"
    out = []
    for line in open(ROOT / f"data/sets/{file}.jsonl"):
        p = json.loads(line)
        if p.get("part", wanted) != wanted:
            continue
        truth, unknown = dict.fromkeys(form_of(name).CELLS), set()
        for c, v in p["cells"].items():
            v = v["value"] if isinstance(v, dict) else v
            truth[c] = Value(*v) if v else None
            if v is None and c not in p.get("lost", ()):
                unknown.add(c)
        out.append({"page": p["page"], "kind": p.get("kind", "photo"), "truth": truth, "cells": [c for c in truth if c not in unknown]})
    return out


def after_second_look(pages):
    """The same pages with the right answers that changed when we checked them again after the final run. '?' is not scored, and cell '*' leaves the page out."""
    changed = {}
    for r in csv.DictReader(open(ROOT / "data/sets/second_look.csv")):
        changed.setdefault(r["page"], {})[r["cell"]] = r["printed"]
    out = []
    for p in pages:
        new = changed.get(p["page"], {})
        if "*" not in new:
            truth = {**p["truth"], **{c: None if text == "?" else parse(text, c.split("|")[0]) for c, text in new.items()}}
            out.append({**p, "truth": truth, "cells": [c for c in p["cells"] if new.get(c) != "?"]})
    return out


def parse_answers(answers, form=food):
    """[{call, text, tokens}] for one page -> {call: reading}. A question that got no answer comes back as 'cannot be read'."""
    out, looks, said = dict.fromkeys(CALLS, unread(form.CELLS)), [], {}
    for a in answers:
        said[a["call"]] = a["text"]
        if a["call"] == "headings":  # not a reading of the table: food.py compares it with the columns we filled
            continue
        reading = form.parse_json_reading(a["text"], a["tokens"])
        if a["call"].startswith("look"):
            looks.append(reading)
        else:
            out[a["call"]] = reading
    found = {c: v["value"] for c, v in out["first"].items() if v["value"] is not None}
    return {**out, "look": merge_looks(looks, form.CELLS), "expected": form.expected(found, said), "to_a_person": form.to_a_person(found, said), "check": lambda values: form.check(values, said),
            "check3": lambda values: food.check(values, said, third=True)}


def load_reads(name, pages, folder=ROOT / "reads", skip=()):
    """{page: {call: reading}} for every page of the set, from one raw answer per line. A page with no answer still counts. skip: questions to leave out."""
    answers = {p["page"]: [] for p in pages}
    for line in open(folder / f"{name}.jsonl"):
        a = json.loads(line)
        if a["page"] in answers and a["call"] not in skip:
            answers[a["page"]].append(a)
    return {page: parse_answers(a, form_of(name)) for page, a in answers.items()}
