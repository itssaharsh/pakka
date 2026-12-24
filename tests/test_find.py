"""The comparison with the public database, and the page: small rules that decide what is counted."""
import csv
from html.parser import HTMLParser

import pytest

from pakka.data import ROOT
from pakka.values import Value
from scripts import database_check as db


@pytest.mark.parametrize("printed, text, unit, same", [
    (Value(2.7, "g"), "27", "g", False),       # the decimal point is lost
    (Value(2.7, "g"), "2.7", "g", True),
    (Value(12.6, "g"), "13", "g", True),       # rounded by whoever typed it
    (Value(12.6, "g"), "12", "g", False),
    (Value(233.0, "mg"), "0.233", "g", True),  # the same amount in another unit
    (Value(15.0, "mg"), "6.8", "g", False),
    (Value(0.5, "g", True), "0", "g", True),   # "less than 0.5 g" typed as 0
    (Value(0.0, "trace"), "0", "g", True),
])
def test_agrees(printed, text, unit, same):
    assert db.agrees(printed, text, unit) is same


def test_only_what_was_typed_from_the_packet_is_compared():
    def one(**change):
        return {"nutrition": {"input_sets": [{"per": "100g", "source": "packaging", "preparation": "as_sold", "nutrients": {"fat": {"value_string": "3", "unit": "g"}, "salt": {"value": 1.0, "unit": "g"}}} | change]}}
    assert db.typed(one()) == {"fat|100g": ("3", "g")}  # salt has no typed text: the site worked it out
    assert db.typed(one(source="estimate")) == {} and db.typed(one(preparation="prepared")) == {} and db.typed({}) == {}


def test_every_wrong_entry_was_read_the_same_by_both_readers():
    rows = [r for r in csv.DictReader(open(ROOT / "data/database/verdicts.csv")) if r["verdict"] == db.WRONG]
    assert rows and all(r["reader_a"] and r["reader_b"] and "?" not in r["reader_a"] + r["reader_b"] and r["why"] for r in rows)
    assert not any(r["cell"].startswith("energy_kj") for r in rows)


def test_author_checked_one_value_on_every_packet_with_a_wrong_entry():
    wrong = {(r["page"], r["cell"]): r["accepted"] for r in csv.DictReader(open(ROOT / "data/database/verdicts.csv")) if r["verdict"] == db.WRONG}
    rows = [r for r in csv.DictReader(open(ROOT / "data/database/author_check.csv")) if r["kind"] == "find"]
    assert sorted(r["page"] for r in rows) == sorted({page for page, _ in wrong}) and all(wrong[r["page"], r["cell"]] == r["we_read"] for r in rows)
    assert all(bool(r["photo_looked_at_again"]) == bool(r["second_look"]) == (r["author_read"] != r["we_read"]) for r in rows)
    assert [(c["same"], c["typed"], c["cannot tell"]) for c in db.author_check()] == [(23, 6, 1), (24, 5, 1)]  # both looks, as EVALUATION.md says


def test_page_needs_nothing_from_outside():
    class Links(HTMLParser):
        used, tags = [], set()

        def handle_starttag(self, tag, attrs):
            self.tags.add(tag)
            self.used += [v for k, v in attrs if k == "src" or k == "href" and v.startswith("img/")]
    page = Links()
    page.feed((ROOT / "docs/index.html").read_text())
    assert not page.tags & {"link", "iframe"}  # its one script, live.js, is a file of our own: the next line would not find another
    assert page.used and all((ROOT / "docs" / u).exists() for u in page.used)
