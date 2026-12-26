"""The packet checks itself: the same facts are printed more than once, and parts cannot exceed the whole.

check() takes the values read from one page and says, for each cell, how many printed facts back it up and which ones it breaks.
"""
from collections import defaultdict

from pakka.values import COLUMNS, NUTRIENTS, WEIGHTS, Value, grams, same

PER_GRAM = {"fat": 9, "carbohydrate": 4, "protein": 4}

# What an adult should eat in a day. Many packets print these amounts in a column of their own, next to the food's.
DAILY = {
    "EU and UK": {"energy_kj": (8400,), "energy_kcal": (2000,), "fat": (70,), "saturated_fat": (20,), "carbohydrate": (260,), "sugars": (90,), "protein": (50,), "salt": (6,)},  # Regulation 1169/2011, Annex XIII, part B
    "US": {"energy_kcal": (2000,), "fat": (78, 65), "saturated_fat": (20,), "carbohydrate": (275, 300), "fibre": (28, 25), "protein": (50,), "sodium": (2300, 2400)},  # 21 CFR 101.9, now and before 2016
    "India": {"energy_kcal": (2000,), "fat": (67,), "saturated_fat": (22,), "salt": (5,), "sodium": (2000,)},  # FSSAI Labelling and Display Regulations 2020, regulation 5
}


def half_step(v: Value) -> float:
    """A printed 3.6 stands for anything from 3.55 to 3.65."""
    digits = f"{v.number:.10f}".rstrip("0").partition(".")[2]
    return 0.5 * 10 ** -len(digits)


def span(v: Value):
    if v.less_than:
        return 0.0, v.number
    return max(0.0, v.number - half_step(v)), v.number + half_step(v)


def check(values, zeros=False):
    """values: {cell: Value}. Returns ({cell: number of facts backing it}, {cell: [facts it breaks]}).
    zeros: a table of nothing but zeros can stand in both columns too. Versions 1 and 2 did not look for that, and their numbers must stay what they were."""
    backed, broken = defaultdict(int), defaultdict(list)
    values = {c: v for c, v in values.items() if v is not None and v.unit != "trace"}

    for c in [c for c, v in values.items() if not c.startswith("energy") and v.unit not in WEIGHTS]:
        broken[c].append(f"{values.pop(c).unit} is no unit for this row")

    def result(ok, cells, why):
        for c in cells:
            if ok:
                backed[c] += 1
            else:
                broken[c].append(why)

    for column in COLUMNS:
        got = {n: values[f"{n}|{column}"] for n in NUTRIENTS if f"{n}|{column}" in values}
        key = lambda *names: [f"{n}|{column}" for n in names]
        if any(sum(n in got and got[n].number in amounts for n, amounts in day.items()) >= 3 for day in DAILY.values()):
            result(False, key(*got), "these are the daily amounts for an adult, not what is in the food")
        if "energy_kj" in got and "energy_kcal" in got and got["energy_kcal"].number > 0:
            lo, hi = span(got["energy_kcal"])
            klo, khi = span(got["energy_kj"])
            result(klo <= hi * 4.4 and khi >= lo * 4.0, key("energy_kj", "energy_kcal"), "kJ and kcal do not match")
        if "salt" in got and "sodium" in got and got["salt"].number > 0:
            slo, shi = (x * grams(Value(1, got["sodium"].unit)) for x in span(got["sodium"]))
            lo, hi = span(got["salt"])
            scale = grams(Value(1, got["salt"].unit))
            result(lo * scale <= shi * 2.6 and hi * scale >= slo * 2.4, key("salt", "sodium"), "salt is not 2.5 times sodium")
        for part, whole in (("saturated_fat", "fat"), ("sugars", "carbohydrate")):
            if part in got and whole in got and span(got[part])[0] * _g(got[part]) > span(got[whole])[1] * _g(got[whole]):
                result(False, key(part, whole), f"{part.replace('_', ' ')} is more than all {whole}")
        if set(PER_GRAM) <= set(got):
            energy = {n: got[n].number * _g(got[n]) * k for n, k in PER_GRAM.items()}
            if column == "100g" and sum(got[n].number * _g(got[n]) for n in PER_GRAM) > 102:
                result(False, key(*PER_GRAM), "more than 100 g of food in 100 g")
            printed = got["energy_kcal"].number if "energy_kcal" in got else got["energy_kj"].number / 4.184 if "energy_kj" in got else None
            if printed is not None:
                fibre = got["fibre"].number * _g(got["fibre"]) if "fibre" in got else 0
                low, high = sum(energy.values()) - 2 * fibre, sum(energy.values()) + 2 * fibre
                slack = 6 + 0.08 * printed + sum(half_step(got[n]) * k for n, k in PER_GRAM.items())
                ok = low - slack <= printed <= high + slack
                which = "energy_kcal" if "energy_kcal" in got else "energy_kj"
                # a food that is nearly all sugar says nothing about its 0.1 g of fat
                heavy = [n for n, e in energy.items() if e > 2 * slack] if ok else [n for n in energy]
                result(ok, key(*heavy, which) if heavy or not ok else [], "calories do not follow from fat, carbohydrate and protein")

    _columns_agree(values, backed, broken, zeros)
    return dict(backed), dict(broken)


def _g(v):
    return grams(Value(1, v.unit))


def _same_numbers_twice(values, zeros):
    """One column read into both places. It is the serving that is marked: the law in the EU and in India asks for the amounts per 100 g."""
    both = [(values[f"{n}|100g"], values[f"{n}|serving"]) for n in NUTRIENTS if f"{n}|100g" in values and f"{n}|serving" in values]
    if zeros and len(both) >= 3 and all(a.number == b.number == 0 for a, b in both):
        return True
    both = [same(a, b) for a, b in both if a.number > 0 and not a.less_than]
    return sum(both) >= 2 and sum(both) > len(both) / 2


def _columns_agree(values, backed, broken, zeros):
    """Per serving divided by per 100 g must be the same number on every row."""
    rows = {}
    for n in NUTRIENTS:
        a, b = values.get(f"{n}|100g"), values.get(f"{n}|serving")
        if a and b and a.number > 0 and b.number > 0 and not a.less_than and not b.less_than:
            scale = 1.0 if n.startswith("energy") else _g(b) / _g(a)
            (alo, ahi), (blo, bhi) = span(a), span(b)
            rows[n] = (blo / ahi * scale * 0.99, bhi / alo * scale * 1.01 if alo > 0 else float("inf"))
    if _same_numbers_twice(values, zeros):
        for n in NUTRIENTS:
            if f"{n}|serving" in values:
                broken[f"{n}|serving"].append("the same numbers stand in both columns, so the packet probably prints only one")
        return
    if len(rows) < 3:
        return
    best = max((lo for lo, _ in rows.values()), key=lambda f: sum(lo <= f <= hi for lo, hi in rows.values()))
    fits = [n for n, (lo, hi) in rows.items() if lo <= best <= hi]
    if len(fits) < 3 or len(fits) <= len(rows) / 2:
        return
    for n, (lo, hi) in rows.items():
        cells = (f"{n}|100g", f"{n}|serving")
        for c in cells:
            if n not in fits:
                broken[c].append("the two columns do not match on this row")
            elif hi < lo * 1.3:  # a loose range would back up almost any number
                backed[c] += 1
