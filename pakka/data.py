"""Pages, their right answers, and Patram's saved raw answers."""
import json, pathlib

from pakka.reading import merge_looks, parse_json_reading, parse_rows_reading, unread
from pakka.values import CELLS, Value

ROOT = pathlib.Path(__file__).resolve().parent.parent
CALLS = ["plain", "first", "second"]  # plain: no way out offered. first and second: two ways of asking, "unclear" allowed.
FINAL = {"heldout": "Held-out packets", "bench_test": "Benchmark test half", "india": "Indian packets", "stress": "Stress set"}  # closed until the line is frozen


def load_pages(name):
    """[{page, kind, truth: {cell: Value or None}, cells: the ones we score}]. 'stress' and 'india' are their final parts, 'stress_tune' and 'india_tune' the parts for tuning.
    A value that is printed but that no person can read is not scored: nobody knows the right answer."""
    file, wanted = name.removesuffix("_tune"), "tune" if name.endswith("_tune") else "final"
    out = []
    for line in open(ROOT / f"data/sets/{file}.jsonl"):
        p = json.loads(line)
        if p.get("part", wanted) != wanted:
            continue
        truth, unknown = dict.fromkeys(CELLS), set()
        for c, v in p["cells"].items():
            v = v["value"] if isinstance(v, dict) else v
            truth[c] = Value(*v) if v else None
            if v is None and c not in p.get("lost", ()):
                unknown.add(c)
        out.append({"page": p["page"], "kind": p.get("kind", "photo"), "truth": truth, "cells": [c for c in CELLS if c not in unknown]})
    return out


def parse_answers(answers):
    """[{call, text, tokens}] for one page -> {call: reading}. A question that got no answer comes back as 'cannot be read'."""
    out, looks = dict.fromkeys(CALLS, unread()), []
    for a in answers:
        reading = (parse_rows_reading if a["call"] == "second" else parse_json_reading)(a["text"], a["tokens"])
        if a["call"].startswith("look"):
            looks.append(reading)
        else:
            out[a["call"]] = reading
    return {**out, "look": merge_looks(looks)}


def load_reads(name, pages, folder=ROOT / "reads"):
    """{page: {call: reading}} for every page of the set, from one raw answer per line. A page with no answer still counts."""
    answers = {p["page"]: [] for p in pages}
    for line in open(folder / f"{name}.jsonl"):
        a = json.loads(line)
        if a["page"] in answers:
            answers[a["page"]].append(a)
    return {page: parse_answers(a) for page, a in answers.items()}
