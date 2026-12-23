"""A make-believe reader for testing the plumbing. It is NOT Patram and its numbers mean nothing."""
import json, math, random

from PIL import Image

from pakka.data import CALLS, parse_answers
from pakka.patram import PROMPTS, read_page
from pakka.reading import KEYS, ROW_NAMES
from pakka.values import NUTRIENTS, Value


def _print(v: Value):
    unit = {"kj": "kJ"}.get(v.unit, v.unit)
    return "traces" if v.unit == "trace" else f"{'<' if v.less_than else ''}{v.number:g} {unit}"


def answer(page, prompt, truth):
    """What a reader could say to this question about a page with these values, with slips put in on purpose."""
    rng = random.Random(f"{page}/{prompt}")
    hard = random.Random(page).random() < 0.2  # some pages are hard for every way of asking
    said, sure = {}, {}
    for c, v in truth.items():
        n, column = c.split("|")
        slip, other = rng.random() < (0.25 if hard else 0.03), truth.get(f"{n}|{'serving' if column == '100g' else '100g'}")
        if v is None:
            said[c] = "3 g" if slip and rng.random() < 0.3 else None
        elif not slip:
            said[c] = _print(v)
        else:
            said[c] = rng.choice([_print(v._replace(number=v.number * 10)), _print(v._replace(number=v.number + 1)), _print(other) if other else None, "unclear"])
        sure[c] = math.log(rng.betavariate(5, 2) if slip else rng.betavariate(30, 1))
    tokens = []
    if prompt == PROMPTS["second"]:
        for name, n in ROW_NAMES.items():
            tokens += [[f"{name} | ", 0.0], [said[f"{n}|serving"] or "none", sure[f"{n}|serving"]], [" | ", 0.0], [said[f"{n}|100g"] or "none", sure[f"{n}|100g"]], ["\n", 0.0]]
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
    blank = Image.new("RGB", (60, 90))
    return {p["page"]: parse_answers(read_page(lambda image, prompt: answer(p["page"], prompt, p["truth"]), blank, CALLS)) for p in pages}
