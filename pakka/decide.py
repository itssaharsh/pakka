"""Turn Patram's readings of one page into accept, send for review, or abstain, with a reason a person can act on."""
import json, math, pathlib

from pakka.score import ABSTAIN, ACCEPT, NOT_PRINTED, REVIEW, UNREADABLE
from pakka.values import same

FROZEN = pathlib.Path(__file__).with_name("frozen.json")  # version 1
FROZEN2 = pathlib.Path(__file__).with_name("frozen2.json")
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
    version = frozen.get("version", 1)
    feats, broken, agree = signals({**r, "check": r["check3"]} if version >= 3 else r)
    rules = frozen.get("rules", True)  # off only when we measure what the packet's own rules are worth
    answers = {}
    for c in r["first"]:
        a, b = r["first"][c], r["second"][c]
        if a["value"] is None:
            if a["unclear"] or b["unclear"]:
                answers[c] = {"status": ABSTAIN, "value": None, "reason": UNREADABLE, "trust": 0.0}
            elif b["value"] is None and rules and c in r.get("expected", ()):
                answers[c] = {"status": REVIEW, "value": None, "reason": "nearly every page prints this, and neither reading found it", "trust": 0.0}
            elif b["value"] is None:
                answers[c] = {"status": ABSTAIN, "value": None, "reason": NOT_PRINTED, "trust": None}
            else:
                answers[c] = {"status": REVIEW, "value": list(b["value"]), "reason": "only one of two readings found it", "trust": 0.0}
            continue
        t = trust(feats[c], frozen["weights"])
        if t >= frozen["line"] and not b["unclear"] and not (rules and c in broken):  # a failed sum always goes to a person
            answers[c] = {"status": ACCEPT, "value": list(a["value"]), "reason": "", "trust": t}
        else:
            why = ("Patram says part of it is unclear" if b["unclear"] else broken[c][0] if c in broken
                   else "two readings differ" if not agree[c] else "not enough to back it up")
            answers[c] = {"status": REVIEW, "value": list(a["value"]), "reason": why, "trust": t}
    if version >= 2:
        for c, why in r["to_a_person"].items():
            if answers[c]["status"] == ACCEPT or answers[c]["reason"] == NOT_PRINTED:
                answers[c].update(status=REVIEW, reason=why, trust=0.0)
    return answers


def simple(first, accept):
    """A baseline: take the first reading, accept where accept(cell) says so, send the rest to a person."""
    out = {}
    for c in first:
        a = first[c]
        if a["value"] is None:
            out[c] = {"status": ABSTAIN, "value": None, "reason": UNREADABLE if a["unclear"] else NOT_PRINTED}
        else:
            out[c] = {"status": ACCEPT if accept(c) else REVIEW, "value": list(a["value"]), "reason": ""}
    return out


def by_token_probability(r, frozen):
    """The baseline with a dial: Patram's token probability and nothing else."""
    trusts = {c: trust(f, frozen["weights"]) for c, f in signals(r)[0].items()}
    out = simple(r["first"], lambda c: trusts[c] >= frozen["line"])
    for c, t in trusts.items():
        out[c]["trust"] = t
    return out
