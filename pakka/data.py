"""Pages, their right answers, and Patram's saved raw answers."""
import json, pathlib

from pakka.reading import empty, parse_json_reading
from pakka.values import CELLS, Value

ROOT = pathlib.Path(__file__).resolve().parent.parent
CALLS = ["plain", "first", "second"]  # plain: no way out offered. first and second: two ways of asking, "unclear" allowed.
NAMES = {"heldout": "Held-out packets", "bench_test": "Benchmark test half", "stress": "Stress set"}


def load_pages(name):
    """[{page, kind, truth: {cell: Value or None}, cells: the ones we score}]. 'stress' is its final part, 'stress_tune' the part for tuning.
    A value that is printed but that no person can read is not scored: nobody knows the right answer."""
    file = "stress" if name.startswith("stress") else name
    out = []
    for line in open(ROOT / f"data/sets/{file}.jsonl"):
        p = json.loads(line)
        if file == "stress" and p["part"] != ("tune" if name == "stress_tune" else "final"):
            continue
        truth, unknown = dict.fromkeys(CELLS), set()
        for c, v in p["cells"].items():
            v = v["value"] if isinstance(v, dict) else v
            truth[c] = Value(*v) if v else None
            if v is None and c not in p.get("lost", ()):
                unknown.add(c)
        out.append({"page": p["page"], "kind": p.get("kind", "photo"), "truth": truth, "cells": [c for c in CELLS if c not in unknown]})
    return out


def load_reads(name):
    """{page: {call: parsed reading}} from reads/<name>.jsonl, one raw answer per line."""
    out = {}
    for line in open(ROOT / f"reads/{name}.jsonl"):
        r = json.loads(line)
        out.setdefault(r["page"], {})[r["call"]] = parse_json_reading(r["text"], r["tokens"])
    return out


def complete(pages, reads):
    """A page Patram gave no answer for still counts: its cells come back as 'cannot be read'."""
    nothing = empty()
    for c in nothing.values():
        c["unclear"] = True
    return {p["page"]: {call: reads.get(p["page"], {}).get(call, nothing) for call in CALLS} for p in pages}
