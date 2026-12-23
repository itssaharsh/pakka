from pakka.data import after_second_look, load_pages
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
    names = ["fit", "line", "line2", "heldout", "bench_test", "india_tune", "india", "stress_tune", "stress"]
    barcodes = [{p["page"].replace("india-", "off-").split("-")[1].split("_")[0].lstrip("0") for p in load_pages(n)} for n in names]
    assert sum(map(len, barcodes)) == len(set().union(*barcodes))
