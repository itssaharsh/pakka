"""Count what matters: wrong answers nobody was warned about, against how much a person still has to check."""
import random
from collections import Counter, defaultdict

from pakka.values import Value, same

ACCEPT, REVIEW, ABSTAIN = "accept", "review", "abstain"
NOT_PRINTED, UNREADABLE = "not printed", "cannot be read"


def judge(answer, truth):
    """answer: {status, value, reason}; truth: a Value, or None when the page shows no such number."""
    status, printed = answer["status"], truth is not None
    if status not in (ACCEPT, REVIEW, ABSTAIN):
        raise ValueError(f"unknown status {status!r}")
    if status == ABSTAIN and answer.get("reason") not in (NOT_PRINTED, UNREADABLE):
        raise ValueError("an abstain needs a reason")
    value = answer.get("value")
    if status == ACCEPT and value is None:
        raise ValueError("an accept needs a value")
    alone = status == ACCEPT or (status == ABSTAIN and answer["reason"] == NOT_PRINTED)  # no person will look
    right = same(Value(*value), truth) if status == ACCEPT else not printed
    return {"alone": alone, "silent": alone and not right, "printed": printed, "accepted": status == ACCEPT,
            "wrong_accept": status == ACCEPT and not right, "empty_ok": alone and status == ABSTAIN and right, "person": not alone}


def count(judged):
    n = Counter(cells=len(judged))
    for j in judged:
        n.update({k: int(v) for k, v in j.items()})
        n["printed_accepted"] += j["accepted"] and j["printed"]
    return n


def shares(n):
    shown = n["alone"] - n["empty_ok"]  # rightly empty cells are left out, or they would flatter every method
    asked = n["cells"] - n["empty_ok"]
    return {"wrong_among_accepted": n["silent"] / shown if shown else 0.0,
            "accepted_share": n["printed_accepted"] / n["printed"] if n["printed"] else 0.0,
            "sent_to_person": n["person"] / asked if asked else 0.0}


def rates(judged):
    n = count(judged)
    return {**n, **shares(n)}


def with_ranges(judged_by_page, rounds=2000, seed=0):
    """Rates, plus 95% ranges from redrawing whole pages: values on one page go wrong together."""
    pages = [count(judged_by_page[p]) for p in sorted(judged_by_page)]
    out = rates([j for p in judged_by_page.values() for j in p])
    keys = sorted(set().union(*pages))
    table = [[p[k] for k in keys] for p in pages]
    rng, draws = random.Random(seed), defaultdict(list)
    for _ in range(rounds):
        total = dict(zip(keys, map(sum, zip(*rng.choices(table, k=len(table))))))
        for k, v in shares(Counter(total)).items():
            draws[k].append(v)
    for k, v in draws.items():
        v.sort()
        out[k + "_range"] = (v[int(0.025 * rounds)], v[int(0.975 * rounds) - 1])
    return out


def curve(cells, printed_total, missed=0):
    """cells: (trust, wrong, printed) for each cell the method could accept. missed: printed values it called "not printed"; no cut-off changes those.
    Returns (accepted_share, wrong_among_accepted) as the cut-off falls; equal trust moves together."""
    cells = sorted(cells, key=lambda c: -c[0])
    points, wrong, printed = [], 0, 0
    for i, (trust, bad, is_printed) in enumerate(cells, 1):
        wrong += bad
        printed += is_printed
        if i == len(cells) or cells[i][0] != trust:
            points.append((printed / printed_total, (wrong + missed) / (i + missed), trust))
    return points
