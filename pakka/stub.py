"""A make-believe reader for testing the plumbing. It is NOT Patram and its numbers mean nothing."""
import json, math, random

from pakka.reading import KEYS
from pakka.values import COLUMNS, NUTRIENTS, Value


def _print(v: Value):
    unit = {"kj": "kJ"}.get(v.unit, v.unit)
    return "traces" if v.unit == "trace" else f"{'<' if v.less_than else ''}{v.number:g} {unit}"


def read(page, call, truth):
    """truth: {cell: Value or None}. Returns {"text", "tokens"} the way a real reader would, with slips put in on purpose."""
    rng = random.Random(f"{page}/{call}")
    hard = random.Random(page).random() < 0.2  # some pages are hard for every way of asking
    data, slips = {}, {}
    for n in NUTRIENTS:
        data[n] = {}
        for column in COLUMNS:
            v, slip = truth.get(f"{n}|{column}"), rng.random() < (0.25 if hard else 0.03)
            other = truth.get(f"{n}|{'serving' if column == '100g' else '100g'}")
            if v is None:
                said = "3 g" if slip and rng.random() < 0.3 else None
            elif not slip:
                said = _print(v)
            else:
                said = rng.choice([_print(v._replace(number=v.number * 10)), _print(v._replace(number=v.number + 1)),
                                   _print(other) if other else None, "unclear"])
            data[n][KEYS[column]], slips[n, column] = said, slip
    text, tokens = json.dumps(data, ensure_ascii=False), []
    at = 0
    for n in NUTRIENTS:
        for column in COLUMNS:
            said = data[n][KEYS[column]]
            if said is None:
                continue
            i = text.index(json.dumps(said, ensure_ascii=False), text.index(f'"{KEYS[column]}"', text.index(f'"{n}"')))
            p = rng.betavariate(5, 2) if slips[n, column] else rng.betavariate(30, 1)
            tokens += [[text[at:i], 0.0], [text[i:i + len(said) + 2], math.log(p)]]
            at = i + len(said) + 2
    return {"text": text, "tokens": tokens + [[text[at:], 0.0]]}
