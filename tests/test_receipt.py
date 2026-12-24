import json

from pakka import receipt
from pakka.data import form_of, load_pages, parse_answers
from pakka.decide import disputed
from pakka.receipt import CELLS, check, parse
from pakka.stub import answer
from pakka.values import Value

money = lambda n: Value(float(n), "money")
PAID = {"subtotal": money(50000), "service": money(2500), "tax": money(5250), "total": money(57750), "cash": money(100000), "change": money(42250)}


def test_amounts_are_read_however_they_are_printed():
    for text, n in {"Rp 45.000": 45000, "45,000.00": 45000, "(5,000)": 5000, "-60.000": 60000, "48982.68": 48982.68, "10% 4,500": 4500, ": 0": 0, "1.234.500": 1234500, "154 000": 154000}.items():
        assert parse(text) == money(n), text
    assert parse("Discount(0%)") is None and parse("none") is None


def test_a_receipt_backs_itself_up_or_gives_itself_away():
    items = {"first": json.dumps({"items": ["20,000", "30,000"]})}
    backed, broken = check(PAID, items)
    assert not broken and backed["subtotal"] == 2 and backed["total"] == 2 and backed["tax"] == 1
    backed, broken = check({**PAID, "total": money(5775)}, items)  # a lost digit
    assert set(broken) == {"subtotal", "service", "tax", "total", "cash", "change"}
    inside = {"subtotal": money(60000), "tax": money(5455), "total": money(60000)}  # tax already in the prices
    backed, broken = check(inside, {})
    assert not broken and "tax" not in backed and backed["total"] == 1


def test_a_small_receipt_may_not_be_off_by_much():
    paid = {"total": money(19.98), "cash": money(50), "change": money(30.02)}
    items = {"first": json.dumps({"items": ["€9.99", "€9.99"]})}
    assert check(paid, items) == ({"total": 2, "cash": 1, "change": 1}, {})
    backed, broken = check({**paid, "total": money(19.38)}, items)  # what Patram read in the live try, when up to 100 was allowed for every total
    assert not backed and set(broken) == {"total", "cash", "change"}
    assert check({**paid, "total": money(19.48)}, items)[1]  # a total with cents was not rounded
    assert not check({"subtotal": money(24530), "total": money(24500)}, {})[1]  # rupiah, rounded


def test_both_questions_read_back_the_same_receipt():
    truth = {c: PAID.get(c) for c in CELLS}
    for page in map(str, range(200)):
        r = parse_answers([{"call": c, **answer(page, receipt.PROMPTS[c], truth)} for c in ("first", "second")], receipt)
        if all(r[c][x]["value"] == truth[x] for c in ("first", "second") for x in CELLS):
            assert disputed(r) == [] and 0 < r["second"]["total"]["probability"] < 1
            return
    raise AssertionError("the stub slips on every page")


def test_broken_answers_cannot_be_read():
    for call in ("first", "second"):
        assert all(c["unclear"] for c in parse_answers([{"call": call, "text": "Sorry", "tokens": []}], receipt)[call].values())


def test_receipts_come_in_two_halves():
    tune, final = load_pages("receipts_tune"), load_pages("receipts")
    assert len(tune) == len(final) == 100 and form_of("receipts_tune") is receipt
    assert set(final[0]["truth"]) == set(CELLS)
