import math

from pakka.decide import FEATURES, decide
from pakka.reading import empty, parse_json_reading
from pakka.rules import check
from pakka.score import judge
from pakka.stub import stub_reads
from pakka.values import CELLS, Value, same
from tests.test_rules import values

TRUST_ALL = {"weights": [5.0] + [0.0] * (len(FEATURES) - 1), "line": 0.5}
TRUST_NONE = {"weights": [-5.0] + [0.0] * (len(FEATURES) - 1), "line": 0.5}


def test_reading_keeps_the_least_sure_piece():
    text = '{"fat": {"per_100g": "3,6 g", "per_serving": null}, "sugars": {"per_100g": "unclear"}}'
    i = text.index("3,6")
    out = parse_json_reading(text, [[text[:i], 0.0], ["3,", math.log(0.9)], ["6", math.log(0.4)], [text[i + 3:], math.log(0.99)]])
    assert out["fat|100g"]["value"] == Value(3.6, "g") and abs(out["fat|100g"]["probability"] - 0.4) < 1e-9
    assert out["fat|serving"]["value"] is None and not out["fat|serving"]["unclear"]
    assert out["sugars|100g"]["unclear"]


def test_broken_or_odd_answers_never_become_values():
    for text in ("", "not json", '{"fat": ', "[1, 2]", '{"fat": "3 g"}', "I don't know"):
        assert all(c["value"] is None for c in parse_json_reading(text, []).values())
    assert parse_json_reading("I don't know", [])["fat|100g"]["unclear"]


def test_every_cell_gets_one_legal_answer():
    truth = {c: values().get(c) for c in CELLS}
    for r in stub_reads([{"page": str(i), "truth": truth} for i in range(40)]).values():
        for frozen in (TRUST_ALL, TRUST_NONE):
            answers = decide(r, frozen)
            assert set(answers) == set(CELLS)
            judged = [judge(answers[c], truth[c]) for c in CELLS]
            if frozen is TRUST_NONE:
                assert not any(j["accepted"] for j in judged)


def test_perfect_reading_is_accepted_whole():
    truth = {c: values().get(c) for c in CELLS}
    good = {c: {"value": v, "probability": 0.999, "unclear": False} for c, v in truth.items()}
    answers = decide({"first": good, "second": good, "look": empty(), "check": check}, TRUST_ALL)
    assert all((answers[c]["status"] == "accept") == (truth[c] is not None) for c in CELLS)
    assert all(same(Value(*answers[c]["value"]), truth[c]) for c in CELLS if truth[c])
