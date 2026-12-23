from pakka.data import load_pages
from pakka.values import CELLS


def test_unreadable_values_are_not_scored_but_removed_ones_are():
    pages = {p["page"]: p for p in load_pages("heldout")}
    glare = pages["off-0055000134064-2"]  # the carbohydrate number sits under a reflection
    assert "carbohydrate|serving" not in glare["cells"] and len(glare["cells"]) == len(CELLS) - 1
    stress = load_pages("stress")
    lost = [(p, c) for p in stress if p["kind"] == "answer_missing" for c in p["cells"] if p["truth"][c] is None]
    assert len(lost) > len(CELLS)
