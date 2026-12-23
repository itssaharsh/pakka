"""Read Patram's raw text back into cells, keeping how sure it was of each number."""
import json, math, re

from pakka.values import CELLS, COLUMNS, NUTRIENTS, parse, same

KEYS = {"100g": "per_100g", "serving": "per_serving"}
ROW_NAMES = {n.replace("_", " "): n for n in reversed(NUTRIENTS)}  # the second question runs backwards: other order, other column first
UNCLEAR_WORDS = re.compile(r"unclear|illegible|unreadable|i don.?t know|cannot (?:be )?read", re.I)


def empty(cells=CELLS):
    return {c: {"value": None, "probability": 0.0, "unclear": False} for c in cells}


def unread(cells=CELLS):
    return {c: {"value": None, "probability": 0.0, "unclear": True} for c in cells}


def parse_json_reading(text, tokens):
    """text: Patram's answer. tokens: [[piece, log probability], ...] that join up to text.
    A broken or cut-short answer means 'cannot be read', never 'not printed'."""
    out = empty()
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start:end + 1])
    except ValueError:
        return unread()
    if not isinstance(data, dict) or not any(isinstance(data.get(n), dict) for n in NUTRIENTS):
        return unread()
    for n in NUTRIENTS:
        row = data.get(n)
        if not isinstance(row, dict):
            continue
        for column in COLUMNS:
            said = row.get(KEYS[column])
            if said is None or said == "":
                continue
            cell = out[f"{n}|{column}"]
            if UNCLEAR_WORDS.search(str(said)):
                cell["unclear"] = True
                continue
            cell["value"] = parse(said, n)
            cell["probability"] = _least_sure(text, tokens, n, KEYS[column], json.dumps(said, ensure_ascii=False))
    return out


def _least_sure(text, tokens, nutrient, column, written):
    """Probability of the least certain piece inside this value. 0 when we cannot find it, which never helps a value through."""
    m = re.search(rf'"{nutrient}"\s*:\s*\{{[^}}]*?"{column}"\s*:\s*({re.escape(written)})', text)
    return between(tokens, m.start(1), m.end(1)) if m else 0.0


def between(tokens, start, end):
    """Probability of the least certain piece between two places in the answer."""
    at, inside = 0, []
    for piece, logp in tokens:
        if at < end and at + len(piece) > start:
            inside.append(logp)
        at += len(piece)
    return math.exp(min(inside)) if inside else 0.0


def parse_rows_reading(text, tokens):
    """The second way of asking: lines of 'name | per serving | per 100 g'."""
    out, seen = empty(), set()
    for line in re.finditer(r"[^\n]+", text):
        parts = [(m.group().strip(" *`"), line.start() + m.start(), line.start() + m.end()) for m in re.finditer(r"[^|]+", line.group()) if m.group().strip()]
        n = ROW_NAMES.get(re.sub(r"[\s_]+", " ", parts[0][0].lower())) if len(parts) == 3 else None
        if n is None or n in seen:
            continue
        seen.add(n)
        for column, (said, a, b) in zip(("serving", "100g"), parts[1:]):
            cell = out[f"{n}|{column}"]
            if UNCLEAR_WORDS.search(said):
                cell["unclear"] = True
            elif said.lower() not in ("", "none", "null", "-"):
                cell["value"], cell["probability"] = parse(said, n), between(tokens, a, b)
    return out if seen else unread()


def merge_looks(looks, cells=CELLS):
    """One answer from the enlarged pieces. Two pieces that disagree make the cell unclear."""
    out = empty(cells)
    for c, cell in out.items():
        found = [r[c] for r in looks if r[c]["value"] is not None]
        if any(not same(f["value"], found[0]["value"]) for f in found):
            cell["unclear"] = True
        elif found:
            cell.update(max(found, key=lambda f: f["probability"]))
    return out
