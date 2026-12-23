import pytest

from evaluate import gate
from pakka.data import load_pages
from pakka.decide import FEATURES, decide
from pakka.fit import PROMISE, SIGNALS, binomial_upper, choose_line, freeze
from pakka.reading import empty
from pakka.score import judge, rates
from pakka.stub import stub_reads
from pakka.values import CELLS, Value


def test_binomial_upper_matches_the_rule_of_three():
    assert binomial_upper(0, 300) == pytest.approx(0.00994, abs=1e-4)
    assert binomial_upper(5, 5) == 1.0


def test_line_keeps_its_promise_on_other_pages():
    """With the make-believe reader the promise should roughly hold on pages the line never saw."""
    fit, line, other = load_pages("fit"), load_pages("line"), load_pages("heldout")
    frozen = freeze(fit, stub_reads(fit), line, stub_reads(line))
    assert frozen["upper_limit"] <= PROMISE
    reads = stub_reads(other)
    r = rates([judge(a[c], p["truth"][c]) for p in other for a in [decide(reads[p["page"]], frozen)] for c in p["cells"]])
    assert r["accepted_share"] > 0.3 and r["wrong_among_accepted"] < 2 * PROMISE


def test_a_signal_switched_off_has_no_weight():
    fit, line = load_pages("fit")[:80], load_pages("line")[:80]
    frozen = freeze(fit, stub_reads(fit), line, stub_reads(line))
    assert set(frozen["without"]) == set(SIGNALS)
    for name, f in frozen["without"].items():
        off = [w for feature, w in zip(FEATURES, f["weights"]) if feature in SIGNALS[name]]
        assert off and not any(off) and any(f["weights"])


def test_the_line_is_the_loosest_one_that_keeps_the_promise():
    """One early slip among few answers must not end the search: more right answers after it bring the limit back under the promise."""
    good = {"value": Value(5.0, "g"), "unclear": False}
    pages, reads = [], {}
    for i in range(60):
        first = {c: {**good, "probability": 0.99 if i < 5 else 0.9} for c in CELLS}
        if i == 0:
            first["fat|100g"] = {**first["fat|100g"], "value": Value(6.0, "g")}
        pages.append({"page": str(i), "truth": {c: good["value"] for c in CELLS}, "cells": CELLS})
        reads[str(i)] = {"first": first, "second": first, "look": empty(), "check": lambda values: ({}, {})}
    best = choose_line(pages, reads, [0.0, 1.0] + [0.0] * (len(FEATURES) - 2))
    assert best["wrong"] == 1 and best["answers"] == 1200 and best["upper_limit"] <= PROMISE


def test_when_one_percent_cannot_be_kept_the_smallest_limit_that_can_is_taken():
    """One value in fifty is wrong, both readings agree on it, and nothing on the packet gives it away."""
    good = {"value": Value(5.0, "g"), "unclear": False, "probability": 0.9}
    pages, reads = [], {}
    for i in range(100):
        first = dict.fromkeys(CELLS, good)
        if i % 5 == 0:
            first |= {c: {**good, "value": Value(6.0, "g")} for c in ("fat|100g", "salt|serving")}
        pages.append({"page": str(i), "truth": dict.fromkeys(CELLS, good["value"]), "cells": CELLS})
        reads[str(i)] = {"first": first, "second": first, "look": empty(), "check": lambda values: ({}, {})}
    frozen = freeze(pages, reads, pages, reads)
    assert frozen["promise"] == 0.03 and frozen["accepted_share"] == 1.0 and 0.02 < frozen["upper_limit"] <= 0.03


def test_the_gate_opens_only_when_pakka_keeps_the_promise_and_accepts_the_most():
    """Every fourth page has a wrong decimal that the second way of asking gives away. Only a line that looks at both ways keeps the promise."""
    good, bad = {"value": Value(5.0, "g"), "unclear": False, "probability": 0.9}, {"value": Value(50.0, "g"), "unclear": False, "probability": 0.9}
    pages, reads = [], {}
    for i in range(60):
        first, second = dict.fromkeys(CELLS, good), dict.fromkeys(CELLS, good)
        if i % 4 == 0:
            first = {**first, "fat|100g": bad}
        else:
            second = {**second, "salt|100g": bad}  # a needless alarm, so agreement alone accepts less
        pages.append({"page": str(i), "truth": dict.fromkeys(CELLS, good["value"]), "cells": CELLS})
        reads[str(i)] = {"plain": first, "first": first, "second": second, "look": {**empty(), "salt|100g": good}, "check": lambda values: ({}, {})}
    weights = [0.0 if f not in ("second_reading_agrees", "look_agrees") else 5.0 for f in FEATURES]
    ours, nothing = {"weights": weights, "line": 0.9}, {"weights": weights, "line": 1.01}
    assert gate(pages, reads, {**ours, "probability_only": nothing})
    assert not gate(pages, reads, {**nothing, "probability_only": nothing})
    assert not gate(pages, reads, {"weights": [5.0] + [0.0] * (len(FEATURES) - 1), "line": 0.9, "probability_only": nothing})  # accepts everything, wrong ones too
