import pytest
from pakka.score import curve, judge, rates, with_ranges
from pakka.values import Value

FAT = Value(3.6, "g")


def acc(n): return {"status": "accept", "value": [n, "g", False]}


@pytest.mark.parametrize("answer,truth,silent,person", [
    (acc(3.6), FAT, False, False),
    (acc(36), FAT, True, False),
    (acc(3.6), None, True, False),                                             # invented: nothing is printed there
    ({"status": "review", "value": [36, "g", False]}, FAT, False, True),
    ({"status": "abstain", "reason": "cannot be read"}, FAT, False, True),
    ({"status": "abstain", "reason": "not printed"}, FAT, True, False),        # a quiet miss is a silent error too
    ({"status": "abstain", "reason": "not printed"}, None, False, False),
])
def test_judge(answer, truth, silent, person):
    j = judge(answer, truth)
    assert (j["silent"], j["person"]) == (silent, person)


def test_bad_answers_are_refused():
    for a in ({"status": "ok"}, {"status": "accept"}, {"status": "abstain"}):
        with pytest.raises(ValueError):
            judge(a, FAT)


def test_empty_cells_do_not_flatter():
    judged = [judge(acc(36), FAT), judge(acc(3.6), FAT)] + [judge({"status": "abstain", "reason": "not printed"}, None)] * 98
    r = rates(judged)
    assert r["wrong_among_accepted"] == 0.5 and r["accepted_share"] == 1 and r["sent_to_person"] == 0


def test_ranges_hold_the_middle():
    pages = {str(i): [judge(acc(36 if i == 0 else 3.6), FAT)] * 5 for i in range(20)}
    r = with_ranges(pages, rounds=300)
    lo, hi = r["wrong_among_accepted_range"]
    assert lo <= r["wrong_among_accepted"] == 0.05 <= hi


def test_curve():
    cells = [(0.9, False, True), (0.9, True, True), (0.1, False, True)]
    assert [(round(a, 2), round(w, 2)) for a, w, _ in curve(cells, 4)] == [(0.5, 0.5), (0.75, 0.33)]
    assert [round(w, 2) for _, w, _ in curve(cells, 4, missed=1)] == [0.67, 0.5]  # a printed value called "not printed" counts at every cut-off
