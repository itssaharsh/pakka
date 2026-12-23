"""Turn Patram's readings of one page into accept, send for review, or abstain, with a reason a person can act on."""
import json, math, pathlib

from pakka.score import ABSTAIN, ACCEPT, NOT_PRINTED, REVIEW, UNREADABLE
from pakka.values import same

FROZEN = pathlib.Path(__file__).with_name("frozen.json")
FEATURES = ["bias", "token_probability", "second_reading_agrees", "backed_once", "backed_twice", "breaks_a_rule", "page_agreement", "look_agrees", "look_differs"]
UNCLEAR = "unclear"


def disputed(r):
    """Cells worth a second look: the packet's own sums fail there, or the two ways of asking disagree. Nothing else sets it off."""
    feats, broken, agree = signals(r)
    return [c for c in feats if c in broken or not agree[c]]


def signals(r):
    """r: {"first", "second", "look"}, each {cell: {"value": Value or None, "probability": float, "unclear": bool}}, and "check", the page's own sums, and "expected", the cells such a page nearly always fills.
    Returns {cell: feature list} for every cell the first reading has a number for."""
    first, second, look = r["first"], r["second"], r["look"]
    values = {c: first[c]["value"] for c in first if first[c]["value"] is not None}
    backed, broken = r["check"](values)
    agree = {c: same(first[c]["value"], second[c]["value"]) for c in first}
    seen = [c for c in first if first[c]["value"] is not None or second[c]["value"] is not None]
    page = sum(agree[c] for c in seen) / len(seen) if seen else 0.0
    out = {}
    for c in values:
        p = min(max(first[c]["probability"], 1e-4), 1 - 1e-4)
        out[c] = [1.0, math.log(p / (1 - p)), float(agree[c]), float(backed.get(c, 0) >= 1), float(backed.get(c, 0) >= 2),
                  float(c in broken), page, float(same(first[c]["value"], look[c]["value"])),
                  float(look[c]["value"] is not None and not same(first[c]["value"], look[c]["value"]))]
    return out, broken, agree


def trust(features, weights):
    return 1 / (1 + math.exp(-sum(f * w for f, w in zip(features, weights))))


def decide(r, frozen=None):
    """One answer per cell: {status, value, reason, trust}."""
    frozen = frozen or json.loads(FROZEN.read_text())
    feats, broken, agree = signals(r)
    answers = {}
    for c in r["first"]:
        a, b = r["first"][c], r["second"][c]
        if a["value"] is None:
            if a["unclear"] or b["unclear"]:
                answers[c] = {"status": ABSTAIN, "value": None, "reason": UNREADABLE, "trust": 0.0}
            elif b["value"] is None and c in r.get("expected", ()):
                answers[c] = {"status": REVIEW, "value": None, "reason": "nearly every page prints this, and neither reading found it", "trust": 0.0}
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
