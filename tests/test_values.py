import pytest
from pakka.values import Value, parse, same


@pytest.mark.parametrize("text,nutrient,want", [
    ("3,6 g", "fat", Value(3.6, "g")),
    ("<0,5 g-", "sugars", Value(0.5, "g", True)),
    ("less than 0.5g", "sugars", Value(0.5, "g", True)),
    ("1 546 kJ", "energy_kj", Value(1546, "kj")),
    ("1.546 kJ / 365 kcal", "energy_kj", Value(1546, "kj")),
    ("1546 kJ / 365 kcal", "energy_kcal", Value(365, "kcal")),
    ("260 Cal", "energy_kcal", Value(260, "kcal")),
    ("1,200 mg", "sodium", Value(1200, "mg")),
    ("0.125 g", "salt", Value(0.125, "g")),
    ("8.5", "protein", Value(8.5, "g")),
    ("62", "sodium", Value(62, "mg")),
    ("1546 kJ", "energy_kcal", None),
    ("0 gr", "fat", Value(0, "g")),
    ("65.6q", "carbohydrate", Value(65.6, "g")),  # a misread unit must not eat the last digit
    ("12.5gfat", "fat", Value(12.5, "g")),
    (".4g", "saturated_fat", Value(0.4, "g")),
    ("Salt....3 g", "salt", Value(3, "g")),  # a line of dots is not a decimal point
    ("Energy.3048 kJ", "energy_kj", Value(3048, "kj")),
    ("Traces", "salt", Value(0, "trace")),
    ("not printed", "fat", None),
    (None, "fat", None),
])
def test_parse(text, nutrient, want):
    assert parse(text, nutrient) == want


def test_same_is_strict():
    assert same(Value(500, "mg"), Value(0.5, "g"))
    assert not same(Value(2.3, "g"), Value(23, "g"))
    assert not same(Value(0.5, "g", True), Value(0.5, "g"))
    assert not same(Value(365, "kcal"), Value(365, "kj"))
    assert same(None, None) and not same(None, Value(0, "g"))
