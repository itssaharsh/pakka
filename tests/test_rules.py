from pakka.rules import check
from pakka.values import parse

LABEL = {"energy_kj": ("2005 kJ", "802 kJ"), "energy_kcal": ("483 kcal", "193 kcal"), "fat": ("29.9g", "12.0g"), "saturated_fat": ("13.7g", "5.5g"),
         "carbohydrate": ("27.9g", "11.2g"), "sugars": ("19.4g", "7.8g"), "fibre": ("21.8g", "8.7g"), "protein": ("14.7g", "5.9g"), "salt": ("0.20g", "0.08g")}


def values(**changes):
    out = {}
    for n, (a, b) in LABEL.items():
        out[f"{n}|100g"], out[f"{n}|serving"] = parse(a, n), parse(b, n)
    for cell, text in changes.items():
        n, _, col = cell.rpartition("_")
        out[f"{n}|{'100g' if col == 'hundred' else col}"] = parse(text, n)
    return out


def test_a_real_label_backs_itself_up():  # figures from a packet in the public test half
    backed, broken = check(values())
    assert not broken
    assert all(backed.get(f"{n}|100g", 0) >= 1 for n in LABEL if n != "salt")


def test_lost_decimal_point_is_caught():
    _, broken = check(values(sugars_hundred="1.94g"))
    assert "the two columns do not match on this row" in broken["sugars|100g"]
    assert "protein|100g" not in broken


def test_wrong_column_adds_up_but_the_link_breaks():
    serving_as_100g = {c: v for c, v in values().items() if c.endswith("serving")}
    alone = {c.replace("serving", "100g"): v for c, v in serving_as_100g.items()}
    assert not check(alone)[1]                                    # every sum still works out
    mixed = values(protein_hundred="5.9g")
    assert "protein|100g" in check(mixed)[1]


def test_one_column_read_into_both_is_not_backed_up():
    copied = {c: v for n in LABEL for v in [values()[f"{n}|100g"]] for c in (f"{n}|100g", f"{n}|serving")}
    backed, broken = check(copied)
    assert set(broken) == {f"{n}|serving" for n in LABEL}
    assert backed["fat|100g"] == 1  # its own calories, and nothing from the copy


def test_a_table_of_zeros_can_stand_in_both_columns_too():
    zeros = {f"{n}|{c}": parse("0 g", n) for n in ("fat", "carbohydrate", "sugars", "protein") for c in ("100g", "serving")}
    assert not check(zeros)[1]  # versions 1 and 2
    assert set(check(zeros, zeros=True)[1]) == {c for c in zeros if c.endswith("serving")}
    assert not check({**zeros, "carbohydrate|serving": parse("0.4 g", "carbohydrate")}, zeros=True)[1]
    assert check(values(), zeros=True) == check(values())


def test_part_larger_than_whole():
    _, broken = check({"fat|100g": parse("3 g", "fat"), "saturated_fat|100g": parse("13 g", "saturated_fat")})
    assert "saturated_fat|100g" in broken


def test_salt_and_sodium():
    ok = {"salt|100g": parse("1.25 g", "salt"), "sodium|100g": parse("500 mg", "sodium")}
    assert check(ok)[0] == {"salt|100g": 1, "sodium|100g": 1}
    assert check({**ok, "sodium|100g": parse("50 mg", "sodium")})[1]


def test_nothing_read_is_fine():
    assert check({}) == ({}, {})
    assert check({"fat|100g": None}) == ({}, {})


def test_a_unit_that_cannot_be_right_goes_to_a_person():
    _, broken = check(values(fat_hundred="37 kcal"))
    assert broken["fat|100g"] == ["kcal is no unit for this row"] and "protein|100g" not in broken


def test_a_column_of_daily_amounts_is_not_the_food():
    day = {"energy_kj": "8400 kJ", "fat": "70 g", "saturated_fat": "20 g", "salt": "6 g"}
    _, broken = check({**values(), **{f"{n}|serving": parse(t, n) for n, t in day.items()}})
    assert all(any("daily amounts" in why for why in broken[f"{n}|serving"]) for n in day)
    assert not any("daily amounts" in why for c, whys in broken.items() if c.endswith("100g") for why in whys)
