"""Turn Patram's readings of one page into accept, send for review, or abstain, with a reason a person can act on."""
import json, math, pathlib

from pakka.rules import check
from pakka.score import ABSTAIN, ACCEPT, NOT_PRINTED, REVIEW, UNREADABLE
from pakka.values import CELLS, same

FROZEN = pathlib.Path(__file__).with_name("frozen.json")
FEATURES = ["bias", "token_probability", "second_reading_agrees", "backed_once", "backed_twice", "breaks_a_rule", "page_agreement"]
UNCLEAR = "unclear"


def signals(first, second):
    """first, second: {cell: {"value": Value or None, "probability": float, "unclear": bool}} from two ways of asking.
    Returns {cell: feature list} for every cell the first reading has a number for."""
    values = {c: first[c]["value"] for c in CELLS if first[c]["value"] is not None}
    backed, broken = check(values)
    agree = {c: same(first[c]["value"], second[c]["value"]) for c in CELLS}
    seen = [c for c in CELLS if first[c]["value"] is not None or second[c]["value"] is not None]
    page = sum(agree[c] for c in seen) / len(seen) if seen else 0.0
    out = {}
    for c in values:
        p = min(max(first[c]["probability"], 1e-4), 1 - 1e-4)
        out[c] = [1.0, math.log(p / (1 - p)), float(agree[c]), float(backed.get(c, 0) >= 1), float(backed.get(c, 0) >= 2),
                  float(c in broken), page]
    return out, broken, agree


def trust(features, weights):
    return 1 / (1 + math.exp(-sum(f * w for f, w in zip(features, weights))))


def decide(first, second, frozen=None):
    """One answer per cell: {status, value, reason, trust}."""
    frozen = frozen or json.loads(FROZEN.read_text())
    feats, broken, agree = signals(first, second)
    answers = {}
    for c in CELLS:
        a, b = first[c], second[c]
        if a["value"] is None:
            if a["unclear"] or b["unclear"]:
                answers[c] = {"status": ABSTAIN, "value": None, "reason": UNREADABLE, "trust": 0.0}
            elif b["value"] is None:
                answers[c] = {"status": ABSTAIN, "value": None, "reason": NOT_PRINTED, "trust": None}
            else:
                answers[c] = {"status": REVIEW, "value": list(b["value"]), "reason": "only one of two readings found it", "trust": 0.0}
            continue
        t = trust(feats[c], frozen["weights"])
        if t >= frozen["line"] and not b["unclear"]:
            answers[c] = {"status": ACCEPT, "value": list(a["value"]), "reason": "", "trust": t}
        else:
            why = ("Patram says part of it is unclear" if b["unclear"] else broken[c][0] if c in broken
                   else "two readings differ" if not agree[c] else "not enough to back it up")
            answers[c] = {"status": REVIEW, "value": list(a["value"]), "reason": why, "trust": t}
    return answers
