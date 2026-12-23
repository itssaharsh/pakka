"""A make-believe reader for testing the plumbing. It is NOT Patram and its numbers mean nothing."""
import json, math, random

from PIL import Image

from pakka import food, receipt
from pakka.data import CALLS, parse_answers
from pakka.patram import read_page
from pakka.reading import KEYS
from pakka.values import NUTRIENTS, Value


def _print(v: Value):
    if v.unit == "money":
        return f"{v.number:,.0f}"
    unit = {"kj": "kJ"}.get(v.unit, v.unit)
    return "traces" if v.unit == "trace" else f"{'<' if v.less_than else ''}{v.number:g} {unit}"


def answer(page, prompt, truth):
    """What a reader could say to this question about a page with these values, with slips put in on purpose."""
    if '"columns"' in prompt:
        columns = [{"heading": h, "energy": _print(truth[f"energy_kcal|{c}"])} for c, h in (("100g", "per 100 g"), ("serving", "per serving")) if truth.get(f"energy_kcal|{c}")]
        text = json.dumps({"columns": columns})
        return {"text": text, "tokens": [[text, 0.0]]}
    rng = random.Random(f"{page}/{prompt}")
    hard = random.Random(page).random() < 0.2  # some pages are hard for every way of asking
    said, sure = {}, {}
    for c, v in truth.items():
        n, _, column = c.partition("|")
        slip, other = rng.random() < (0.25 if hard else 0.03), truth.get(f"{n}|{'serving' if column == '100g' else '100g'}")
        if v is None:
            said[c] = _print(Value(3, "g" if column else "money")) if slip and rng.random() < 0.3 else None
        elif not slip:
            said[c] = _print(v)
        else:
            said[c] = rng.choice([_print(v._replace(number=v.number * 10)), _print(v._replace(number=v.number + 1)), _print(other) if other else None, "unclear"])
        sure[c] = math.log(rng.betavariate(5, 2) if slip else rng.betavariate(30, 1))
    tokens = []
    if "receipt" in prompt:
        for i, c in enumerate(c for c in receipt.CELLS if f'"{c}"' in prompt):
            tokens += [[("{" if i == 0 else ", ") + f'"{c}": ', 0.0], [json.dumps(said[c]), sure[c]]]
        tokens.append(["}", 0.0])
    else:
        asked = [n for n in NUTRIENTS if f'"{n}"' in prompt]
        for i, n in enumerate(asked):
            tokens.append([("{" if i == 0 else ", ") + f'"{n}": {{', 0.0])
            for j, (column, key) in enumerate(KEYS.items()):
                tokens += [[("" if j == 0 else ", ") + f'"{key}": ', 0.0], [json.dumps(said[f"{n}|{column}"]), sure[f"{n}|{column}"]]]
            tokens.append(["}", 0.0])
        tokens.append(["}", 0.0])
    return {"text": "".join(t for t, _ in tokens), "tokens": tokens}


def stub_reads(pages):
    """Goes through the same steps as the real reader, the second look included."""
    blank, out = Image.new("RGB", (60, 90)), {}
    for p in pages:
        form = receipt if "total" in p["truth"] else food
        out[p["page"]] = parse_answers(read_page(lambda image, prompt: answer(p["page"], prompt, p["truth"]), blank, CALLS, form), form)
    return out
