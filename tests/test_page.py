"""The page: every number it draws is the one in the result files, the marks stand on the printed numbers, and it names no product."""
import html, json, re
from collections import Counter

import check
from pakka.data import ROOT, load_pages
from scripts import database_check as db

PAGE = (ROOT / "docs/index.html").read_text()
INDIA = json.loads((ROOT / "results/results.json").read_text())["india2"]


def test_the_proof_draws_the_numbers_of_the_results():
    for name, m in (("Patram alone", INDIA["Patram alone, always accepted"]), ("Accepted by Pakka", INDIA["Pakka, version 2"])):
        sheet = PAGE.split(f"<h3>{name}</h3>")[1].split("</div></div>")[0]
        assert f'<p class="big">{m["wrong_accept"]}</p>' in sheet and f' {m["accepted"]} numbers are wrong' in sheet
        assert (sheet.count("<b></b>"), sheet.count("<b class=x></b>")) == (m["accepted"] - m["wrong_accept"], m["wrong_accept"])


def test_the_small_sheets_are_the_packets_of_the_test():
    whole, pad = INDIA["whole table wrong"], PAGE.split('<div class="pad"')[1].split("</div>")[0]
    assert (pad.count("<i"), pad.count('class="empty"'), pad.count('class="moved"')) == (len(load_pages("india2")), len(whole["empty"]), len(whole["in a column that is not printed"]))


def test_every_printed_number_of_the_packet_carries_its_answer():
    page = "india-8904004400601"
    out = check.check(*check.saved(page))
    truth = next(p for s in ("india", "india2") for p in load_pages(s) if p["page"] == page)["truth"]
    assert Counter(re.findall(r'<button class="m (\w+)"', PAGE)) == Counter(a["status"] for c, a in out.items() if truth[c])
    assert Counter(re.findall(r'<button class="chip (\w+)"', PAGE)) == Counter(a["status"] for c, a in out.items() if not truth[c])
    for c, a in out.items():
        slip = PAGE.split(f'id="p-{c.replace("|", "-")}"')[1].split("</div>")[0]
        assert f'<p class="{a["status"]}">' in slip and html.escape(a["reason"]) in slip and all(html.escape(value.replace(" money", "")) in slip for _, value, _ in a["readings"])


def test_every_touch_opens_a_slip_and_every_picture_is_there():
    slips = set(re.findall(r'<div popover id="([^"]+)"', PAGE))
    assert slips and set(re.findall(r'popovertarget="([^"]+)"', PAGE)) == slips
    assert all((ROOT / "docs" / u).exists() for u in re.findall(r"url\(([^)]+)\)", PAGE))


def test_the_page_names_no_product():
    entries, verdicts = db.load()
    names = {entries[page]["name"] for (page, _), v in verdicts.items() if v["verdict"] == db.WRONG and entries[page]["name"]}
    assert names and not [n for n in names if html.escape(n) in PAGE]
