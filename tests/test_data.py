import csv, json

from pakka.data import NEW, ROOT, after_second_look, load_pages
from pakka.values import CELLS, Value


def test_unreadable_values_are_not_scored_but_removed_ones_are():
    pages = {p["page"]: p for p in load_pages("heldout")}
    glare = pages["off-0055000134064-2"]  # the carbohydrate number sits under a reflection
    assert "carbohydrate|serving" not in glare["cells"] and len(glare["cells"]) == len(CELLS) - 1
    stress = load_pages("stress")
    lost = [(p, c) for p in stress if p["kind"] == "answer_missing" for c in p["cells"] if p["truth"][c] is None]
    assert len(lost) > len(CELLS)


def test_indian_packets_are_split_and_unread_values_are_left_out():
    tune, final = load_pages("india_tune"), load_pages("india")
    assert (len(tune), len(final)) == (52, 106) and not {p["page"] for p in tune} & {p["page"] for p in final}
    milk = next(p for p in tune + final if p["page"] == "india-8901542011702")  # its only sugar row says "sucrose", so sugars is not scored
    assert milk["truth"]["carbohydrate|serving"] == Value(31.5, "g") and "sugars|100g" not in milk["cells"]
    assert "salt|100g" in milk["cells"] and milk["truth"]["salt|100g"] is None  # not printed, and that is scored


def test_second_look_changes_only_what_it_lists():
    before = {p["page"]: p for p in load_pages("heldout")}
    after = {p["page"]: p for p in after_second_look(list(before.values()))}
    assert set(before) - set(after) == {"off-3760184322172-2", "off-3700798004767-2", "off-5034444115452-3"}  # they do not say what amount the numbers are for
    pot = after["off-20961749-2"]
    assert pot["truth"]["energy_kcal|serving"] == Value(236.0, "kcal") and "fat|serving" not in pot["cells"]
    assert sum(after[n] != before[n] for n in after) == 2


def test_no_packet_sits_in_two_sets():
    names = ["fit", "line", "line2", "heldout", "bench_test", "india_tune", "india", "stress_tune", "stress", "india2", "new2", "india3"]
    barcodes = [{p["page"].replace("india-", "off-").split("-")[1].split("_")[0].lstrip("0") for p in load_pages(n)} for n in names]
    assert sum(map(len, barcodes)) == len(set().union(*barcodes))


def picks(name):
    with open(ROOT / f"data/sets/{name}_picks.csv", newline="") as f:
        return list(csv.DictReader(f))


def test_version_two_is_tested_on_packets_nobody_had_looked_at():
    looked_at = {r["barcode"].lstrip("0") for name in ("line2", "india") for r in picks(name)}
    new = [r for name in NEW for r in picks(name)]
    assert not looked_at & {r["barcode"].lstrip("0") for r in new} and len(new) == len({r["barcode"].lstrip("0") for r in new}) == 248 + 215
    without_an_amount = {r["barcode"] for r in new if r["note"]}
    assert without_an_amount == {p["page"].split("-")[1] for name in NEW for p in load_pages(name) if len(p["cells"]) == len(CELLS) and not any(p["truth"].values())}


def test_the_two_indian_tests_add_up_to_the_pooled_numbers():
    r = json.loads((ROOT / "results/results.json").read_text())
    first, second, both = (r[name]["Pakka, version 2"] for name in ("india2", "india3", "india2+india3"))
    assert all(first[k] + second[k] == both[k] for k in ("cells", "printed", "accepted", "silent", "wrong_accept", "person"))
    assert (both["silent"], both["alone"] - both["empty_ok"]) == (44, 1495)
