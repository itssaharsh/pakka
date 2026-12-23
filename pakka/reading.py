"""Read Patram's raw text back into cells, keeping how sure it was of each number."""
import json, math, re

from pakka.values import CELLS, COLUMNS, NUTRIENTS, parse

KEYS = {"100g": "per_100g", "serving": "per_serving"}
_UNCLEAR = re.compile(r"unclear|illegible|unreadable|i don.?t know|cannot (?:be )?read", re.I)


def empty():
    return {c: {"value": None, "probability": 0.0, "unclear": False} for c in CELLS}


def parse_json_reading(text, tokens):
    """text: Patram's answer. tokens: [[piece, log probability], ...] that join up to text.
    Broken JSON gives an empty reading, so nothing can be accepted from it."""
    out = empty()
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start:end + 1])
    except ValueError:
        if _UNCLEAR.search(text):
            for c in out.values():
                c["unclear"] = True
        return out
    if not isinstance(data, dict):
        return out
    for n in NUTRIENTS:
        row = data.get(n)
        if not isinstance(row, dict):
            continue
        for column in COLUMNS:
            said = row.get(KEYS[column])
            if said is None or said == "":
                continue
            cell = out[f"{n}|{column}"]
            if _UNCLEAR.search(str(said)):
                cell["unclear"] = True
                continue
            cell["value"] = parse(said, n)
            cell["probability"] = _least_sure(text, tokens, n, KEYS[column], json.dumps(said, ensure_ascii=False))
    return out


def _least_sure(text, tokens, nutrient, column, written):
    """Probability of the least certain piece inside this value. 0 when we cannot find it, which never helps a value through."""
    m = re.search(rf'"{nutrient}"\s*:\s*\{{[^}}]*?"{column}"\s*:\s*({re.escape(written)})', text)
    if not m or not tokens:
        return 0.0
    at, worst = 0, 0.0
    for piece, logp in tokens:
        if at < m.end(1) and at + len(piece) > m.start(1):
            worst = min(worst, logp)
        at += len(piece)
    return math.exp(worst)
