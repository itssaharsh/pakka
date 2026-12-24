import json

from pakka import bill
from pakka.values import Value

money = lambda n: Value(float(n), "money")
HOME = {"taxable": money(4237.29), "cgst": money(381.36), "sgst": money(381.36), "total": money(5000)}  # 5000.01, rounded to the rupee
AWAY = {"taxable": money(12500), "igst": money(2250), "total": money(14750)}


def test_a_bill_backs_itself_up():
    backed, broken = bill.check(HOME, {})
    assert not broken and backed == {"taxable": 1, "cgst": 2, "sgst": 2, "total": 1}
    backed, broken = bill.check(AWAY, {})
    assert not broken and backed == {"taxable": 1, "igst": 1, "total": 1}
    assert not bill.check({**AWAY, "cgst": money(0), "sgst": money(0)}, {})[1]  # printed as 0.00


def test_a_bill_gives_itself_away():
    assert set(bill.check({**HOME, "total": money(500)}, {})[1]) == set(HOME)
    assert {"cgst", "sgst"} <= set(bill.check({**HOME, "sgst": money(318.36)}, {})[1])
    assert bill.check({**HOME, "total": money(4999.6)}, {})[1]  # a total with paise was not rounded
    assert set(bill.check({**HOME, "igst": money(762.72)}, {})[1]) == {*HOME, "igst"}
    for lost in ("taxable", "total"):  # no sum, nothing to go by
        assert set(bill.check({c: v for c, v in HOME.items() if c != lost}, {})[1]) == set(HOME) - {lost}
    assert set(bill.check({"taxable": money(500), "total": money(500)}, {})[1]) == {"taxable", "total"}


def test_what_a_bill_must_print():
    assert bill.expected(HOME, {}) == {"taxable", "total", "cgst", "sgst"} and bill.expected(AWAY, {}) == {"taxable", "total"}
    assert bill.expected({"total": money(5)}, {}) == set(bill.CELLS)


def test_a_bill_is_known_by_its_taxes():
    gstin = json.dumps({"gstin": "29 AAAAA0000A1Z5"})
    assert bill.fits(HOME, "{}") and bill.fits(AWAY, gstin)
    assert not bill.fits(AWAY, "{}") and not bill.fits({"total": money(5)}, gstin) and not bill.fits(AWAY, "Sorry")


def test_large_amounts_are_shown_whole():
    assert str(money(1234567.5)) == "1234567.5 money" and str(Value(0.5, "g", True)) == "<0.5 g"
