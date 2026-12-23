import pytest

from evaluate import stub_reads
from pakka.data import load_pages
from pakka.decide import decide
from pakka.fit import PROMISE, binomial_upper, freeze
from pakka.score import judge, rates
from pakka.values import CELLS


def test_binomial_upper_matches_the_rule_of_three():
    assert binomial_upper(0, 300) == pytest.approx(0.00994, abs=1e-4)
    assert binomial_upper(5, 5) == 1.0


def test_line_keeps_its_promise_on_other_pages():
    """With the make-believe reader the promise should roughly hold on pages the line never saw."""
    fit, line, other = load_pages("fit"), load_pages("line"), load_pages("heldout")
    frozen = freeze(fit, stub_reads(fit), line, stub_reads(line))
    assert frozen["upper_limit"] <= PROMISE
    reads = stub_reads(other)
    r = rates([judge(a[c], p["truth"][c]) for p in other for a in [decide(reads[p["page"]]["first"], reads[p["page"]]["second"], frozen)] for c in CELLS])
    assert r["accepted_share"] > 0.3 and r["wrong_among_accepted"] < 2 * PROMISE
