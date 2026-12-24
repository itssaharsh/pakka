"""Turn a printed value such as '3,6 g', '<0.5g' or '1 546 kJ' into a number we can compare."""
import re
from typing import NamedTuple, Optional

NUTRIENTS = ["energy_kj", "energy_kcal", "fat", "saturated_fat", "carbohydrate", "sugars", "fibre", "protein", "salt", "sodium"]
COLUMNS = ["100g", "serving"]
CELLS = [f"{n}|{c}" for c in COLUMNS for n in NUTRIENTS]
DEFAULT_UNIT = {"energy_kj": "kj", "energy_kcal": "kcal", "sodium": "mg"}  # everything else is grams

_NUM = r"\d{1,3}(?:[ .,]\d{3})+(?!\d)|\d+(?:[.,]\d+)?|(?<![\w.,])[.,]\d+"  # some packets print '.4g'
_VAL = re.compile(rf"(?P<lt><|≤|less than)?\s*(?P<num>{_NUM})\s*(?:(?P<unit>kj|kcal|cal|mcg|µg|μg|ug|mg|gr|g|ml)(?![a-z]))?(?![.,]?\d)", re.I)


class Value(NamedTuple):
    number: float
    unit: str
    less_than: bool = False

    def __str__(self):
        return f"{'<' if self.less_than else ''}{self.number:.12g} {self.unit.replace('kj', 'kJ')}"


def _number(s: str, unit: str) -> float:
    grouped = re.fullmatch(r"\d{1,3}(?:[ .,]\d{3})+", s)
    # '1.546 kJ' and '1,200 mg' are thousands; '0.125 g' and '1,234 g' are decimals
    if grouped and (" " in s or (unit in ("kj", "kcal", "mg") and not s.startswith("0"))):
        return float(re.sub(r"[ .,]", "", s))
    return float(s.replace(" ", "").replace(",", "."))


def parse(text, nutrient: str) -> Optional[Value]:
    """None when there is no number. The unit falls back to the usual one for that nutrient."""
    if text is None:
        return None
    text = str(text).strip()
    default = DEFAULT_UNIT.get(nutrient, "g")
    found = list(_VAL.finditer(text))
    if not found:  # some labels print the word instead of a number
        return Value(0, "trace") if re.fullmatch(r"\W*(traces?|nil)\W*", text, re.I) else None
    if nutrient.startswith("energy"):  # '1546 kJ / 365 kcal' holds both: take the one with our unit
        units = {"energy_kj": ("kj",), "energy_kcal": ("kcal", "cal")}[nutrient]
        ours = [m for m in found if (m["unit"] or "").lower() in units]
        bare = [m for m in found if not m["unit"]]
        found = ours or bare
        if not found:
            return None
    m = found[0]
    unit = (m["unit"] or default).lower().replace("μ", "µ")
    unit = {"cal": "kcal", "ug": "µg", "mcg": "µg", "gr": "g"}.get(unit, unit)
    return Value(_number(m["num"], unit), unit, bool(m["lt"]))


WEIGHTS = {"g": 1.0, "mg": 1e-3, "µg": 1e-6}


def same(a: Optional[Value], b: Optional[Value]) -> bool:
    """Exact match of number, unit and any 'less than' sign. 500 mg equals 0.5 g."""
    if a is None or b is None:
        return a is b
    if a.less_than != b.less_than:
        return False
    if a.unit in WEIGHTS and b.unit in WEIGHTS:
        x, y = a.number * WEIGHTS[a.unit], b.number * WEIGHTS[b.unit]
    elif a.unit == b.unit:
        x, y = a.number, b.number
    else:
        return False
    return abs(x - y) <= 1e-9 * max(1, x, y)


def grams(v: Value) -> float:
    return v.number * WEIGHTS[v.unit]
