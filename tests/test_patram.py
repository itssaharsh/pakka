import json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from PIL import Image

import check
from pakka import bill, food, patram, receipt
from pakka.data import CALLS, load_pages, load_reads, parse_answers
from pakka.decide import FEATURES, decide, disputed, signals
from pakka.food import PROMPTS, look_prompt, meant, says
from pakka.patram import Server, collect, pieces, read_page
from pakka.score import NOT_PRINTED, REVIEW
from pakka.stub import answer
from pakka.values import CELLS, Value
from tests.test_rules import values

TRUTH = {c: values().get(c) for c in CELLS}
PHOTO = Image.new("RGB", (400, 600), "white")


def clean(prompt, truth=TRUTH):
    """The stub on a page where it makes no slip."""
    if prompt == PROMPTS["headings"]:
        return answer("", prompt, truth)
    call = "second" if prompt == PROMPTS["second"] else "first"
    asked = {c: v for c, v in truth.items() if f'"{c.split("|")[0]}"' in prompt}
    for i in range(500):
        out = answer(str(i), prompt, truth)
        read = parse_answers([{"call": call, **out}])[call]
        if all(read[c]["value"] == v for c, v in asked.items()):
            return out
    raise AssertionError("the stub slips on every page")


def test_both_questions_read_back_the_same_table():
    r = parse_answers([{"call": c, **clean(PROMPTS[c])} for c in CALLS])
    assert all(r[call][c]["value"] == TRUTH[c] for call in CALLS for c in CELLS)
    assert all(0 < r["second"][c]["probability"] < 1 for c in CELLS if TRUTH[c])


def test_second_question_runs_backwards_and_keeps_its_columns_apart():
    assert PROMPTS["second"].index('"sodium"') < PROMPTS["second"].index('"energy_kj"') and PROMPTS["second"].index("per_serving") < PROMPTS["second"].index("per_100g")
    said = '{"salt": {"per_serving": null, "per_100g": "unclear"}, "fat": {"per_serving": "2.1 g", "per_100g": "8 g"}}'
    r = parse_answers([{"call": "second", "text": said, "tokens": [[ch, -0.1] for ch in said]}])["second"]
    assert r["fat|serving"]["value"] == Value(2.1, "g") and r["fat|100g"]["value"] == Value(8, "g") and r["fat|100g"]["probability"] > 0.9
    assert r["salt|serving"]["value"] is None and not r["salt|serving"]["unclear"] and r["salt|100g"]["unclear"]


def test_a_lost_row_is_not_called_not_printed():
    lost = {c: None if c.startswith("salt") else v for c, v in TRUTH.items()}
    r = parse_answers([{"call": c, **clean(PROMPTS[c], lost)} for c in CALLS])
    answers = decide(r, {"weights": [0.0] * len(FEATURES), "line": 2})
    assert answers["salt|100g"]["status"] == REVIEW and answers["salt|100g"]["value"] is None
    assert signals(r)[1]["protein|100g"][0].startswith("a row nearly every table prints is missing")
    r = parse_answers([{"call": c, **clean(PROMPTS[c], {c: v if c.startswith("fat") else None for c, v in TRUTH.items()})} for c in CALLS])
    assert decide(r, {"weights": [0.0] * len(FEATURES), "line": 2})["salt|100g"]["reason"] == NOT_PRINTED  # two numbers are no table


def test_a_lone_serving_column_with_kj_goes_to_a_person():
    moved = {c: TRUTH[c.replace("serving", "100g")] if c.endswith("serving") else None for c in CELLS}
    r = parse_answers([{"call": c, **clean(PROMPTS[c], moved)} for c in CALLS])
    answers = decide(r, {"weights": [9.0] + [0.0] * (len(FEATURES) - 1), "line": 0.5})
    assert all(answers[c]["status"] == REVIEW and answers[c.replace("serving", "100g")]["status"] == REVIEW for c in CELLS if moved[c])
    r = parse_answers([{"call": c, **clean(PROMPTS[c], {**moved, "energy_kj|serving": None})} for c in CALLS])  # a US label prints no kJ and only a serving
    answers = decide(r, {"weights": [9.0] + [0.0] * (len(FEATURES) - 1), "line": 0.5})
    assert answers["fat|serving"]["status"] == "accept" and answers["fat|100g"]["reason"] == NOT_PRINTED


def test_what_a_heading_means():
    for heading, kind in {"PER 100 ml": "100g", "Typical values per 100g": "100g", "Amount per serving": "serving", "Per 1/2 pack (175g)": "serving", "15 g": "serving", "Daily dose (1 amp.)": "serving",
                          "Reference Intake": "daily", "Average adult": "daily", "% Daily Value*": None, "100 g (1 teaspoon (0,5 g) - RI*)": None, "Pour/per/pro": None, "Energy": None, None: None}.items():
        assert meant(heading) == kind, heading


def headed(*columns):
    return {"call": "headings", "text": json.dumps({"columns": [{"heading": h, "energy": e, "fat": f} for h, e, f in columns]}), "tokens": []}


def test_a_column_with_the_wrong_heading_goes_to_a_person():
    frozen = {"weights": [9.0] + [0.0] * (len(FEATURES) - 1), "line": 0.5}
    kcal = {c: str(TRUTH[f"energy_kcal|{c}"].number) + " kcal" for c in ("100g", "serving")}
    both = [{"call": c, **clean(PROMPTS[c])} for c in CALLS]
    right = decide(parse_answers(both + [headed(("Per 100 g", kcal["100g"], None), ("Per bar (30 g)", kcal["serving"], None))]), frozen)
    assert right == decide(parse_answers(both), frozen) and right["fat|serving"]["status"] == "accept"
    daily = decide(parse_answers(both + [headed(("Per 100 g", kcal["100g"], None), ("Reference intake", kcal["serving"], None))]), frozen)
    assert daily["fat|serving"]["status"] == REVIEW and "'Reference intake'" in daily["fat|serving"]["reason"] and daily["fat|100g"]["status"] == "accept"
    moved = {c: TRUTH[c.replace("serving", "100g")] if c.endswith("serving") and c != "energy_kj|serving" else None for c in CELLS}
    alone = [{"call": c, **clean(PROMPTS[c], moved)} for c in CALLS]
    answers = decide(parse_answers(alone + [headed(("PER 100 ml", kcal["100g"], None))]), frozen)
    assert answers["fat|serving"]["status"] == answers["fat|100g"]["status"] == REVIEW  # the per 100 column exists, so it is not "not printed"
    stray = parse_answers(alone + [headed(("PER 100 ml", "9 kcal", None))])  # the only heading is per 100, whatever number stands under it
    assert decide(stray, frozen)["fat|serving"]["status"] == REVIEW
    for useless in ([headed(("Energy", kcal["100g"], None))], [{"call": "headings", "text": "Sorry", "tokens": []}], []):
        assert decide(parse_answers(alone + useless), frozen)["fat|serving"]["status"] == "accept"


def test_version_two_wants_an_amount_for_every_column():
    first = {"weights": [9.0] + [0.0] * (len(FEATURES) - 1), "line": 0.5}
    second = {**first, "version": 2}
    kcal = {c: str(TRUTH[f"energy_kcal|{c}"].number) + " kcal" for c in ("100g", "serving")}
    both = [{"call": c, **clean(PROMPTS[c])} for c in CALLS]
    named = headed(("Per 100 g", kcal["100g"], None), ("Per bar (30 g)", kcal["serving"], None))
    bare = {**named, "text": json.dumps(json.loads(named["text"])["columns"])}  # the same answer as a bare list
    for heads in (named, bare):
        r = parse_answers(both + [heads])
        assert decide(r, second) == decide(r, first)
    percent = parse_answers(both + [headed(("Per 100 g", kcal["100g"], None), ("% RDA per serve", "5%", None))])
    assert decide(percent, first)["fat|serving"]["status"] == "accept" and decide(percent, second)["fat|serving"]["status"] == REVIEW and decide(percent, second)["fat|100g"]["status"] == "accept"
    one = {c: v if c.endswith("100g") else None for c, v in TRUTH.items()}
    rice = parse_answers([{"call": c, **clean(PROMPTS[c], one)} for c in CALLS] + [headed(("Energy", kcal["100g"], None), ("Protein", "8.8 g", None))])
    assert decide(rice, first)["fat|serving"]["reason"] == NOT_PRINTED and {decide(rice, second)[c]["status"] for c in ("fat|100g", "fat|serving")} == {REVIEW}
    assert says("serving", "% Daily Value*") and not says("serving", "%RDA per serve") and not says("100g", "Amount")


def test_version_two_does_not_believe_an_empty_reading():
    first, nothing = {"weights": [9.0] + [0.0] * (len(FEATURES) - 1), "line": 0.5}, dict.fromkeys(CELLS)
    r = parse_answers([{"call": c, **clean(PROMPTS[c], nothing)} for c in CALLS] + [headed(("PER 100 ml", "47 kcal", None))])
    assert {a["reason"] for a in decide(r, first).values()} == {NOT_PRINTED}
    assert {a["status"] for a in decide(r, {**first, "version": 2}).values()} == {REVIEW}


def test_version_three_drops_a_kj_that_is_only_the_kcal_again():
    second = {"weights": [9.0] + [0.0] * (len(FEATURES) - 1), "line": 0.5, "version": 2}
    third = {**second, "version": 3}
    copied = {**TRUTH, "energy_kj|100g": Value(TRUTH["energy_kcal|100g"].number, "kj")}
    heads = headed(("Per 100 g", "483 kcal", None), ("Per bar (30 g)", "193 kcal", None))
    r = parse_answers([{"call": c, **clean(PROMPTS[c], copied)} for c in CALLS] + [heads])
    old, new = decide(r, second), decide(r, third)
    assert {old[c]["status"] for c in ("energy_kj|100g", "energy_kcal|100g")} == {REVIEW}
    assert new["energy_kj|100g"]["status"] == REVIEW and new["energy_kcal|100g"]["status"] == "accept"
    alone = {c: v for c, v in copied.items() if v and c.startswith("energy") and c.endswith("|100g")}
    assert "energy_kcal|100g" in food.check(alone, {}, third=True)[1]  # nothing else backs it up


def test_a_broken_answer_is_never_not_printed():
    for call in CALLS:
        for text in ("", '{"fat": {"per_100g": "3 g"', "[1, 2]", "{}", "Sorry, no table here."):
            assert all(c["unclear"] and c["value"] is None for c in parse_answers([{"call": call, "text": text, "tokens": []}])[call].values())


def test_only_sums_or_disagreement_set_off_a_second_look():
    asked = []

    def ask(image, prompt, first=TRUTH, second=TRUTH):
        asked.append(prompt)
        out = clean(prompt, second if prompt == PROMPTS["second"] else first)
        return {"text": out["text"], "tokens": [[t, -5.0] for t, _ in out["tokens"]]}  # very unsure of everything

    read_page(ask, PHOTO)
    assert len(asked) == 4 and asked[3] == PROMPTS["headings"]  # low token probability alone never does
    asked.clear()
    other = {**TRUTH, "protein|100g": TRUTH["protein|100g"]._replace(number=15.0)}
    answers = read_page(lambda i, p: ask(i, p, second=other), PHOTO)
    assert [a["call"] for a in answers[3:]] == ["look1", "look2", "look3", "headings"] and asked[3] == look_prompt(["protein|100g"])
    r = parse_answers(answers)
    assert disputed(r) == ["protein|100g"] and r["look"]["protein|100g"]["value"] == TRUTH["protein|100g"]


def test_pieces_cover_the_whole_photo():
    assert [p.size for p in pieces(PHOTO)] == [(800, 540)] * 3
    assert all(p.height == 200 for p in pieces(Image.new("RGB", (1000, 100))))


@pytest.fixture
def server():
    seen = []

    class Fake(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            a = clean(body["messages"][0]["content"][1]["text"])
            reply = {"choices": [{"message": {"content": a["text"]}, "logprobs": {"content": [{"token": t, "logprob": p} for t, p in a["tokens"]]}}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield Server(f"http://127.0.0.1:{s.server_port}"), seen
    s.shutdown()


def test_collect_saves_goes_on_and_keeps_failures_visible(server, tmp_path, monkeypatch):
    ask, seen = server
    pages = load_pages("fit")[:3]
    monkeypatch.setattr(patram, "open_photo", lambda path: PHOTO)
    assert collect("fit", tmp_path, ask, pages[:2]) == [] and len(seen) == 6
    assert seen[0]["temperature"] == 0 and seen[0]["messages"][0]["content"][0]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    monkeypatch.setattr(patram, "open_photo", lambda path: 1 / 0)
    assert collect("fit", tmp_path, ask, pages) == [pages[2]["page"]]
    reads = load_reads("fit", pages, tmp_path)
    assert reads[pages[0]["page"]]["first"]["fat|100g"]["value"] == TRUTH["fat|100g"]
    assert all(c["unclear"] for c in reads[pages[2]["page"]]["first"].values())


def test_a_server_that_comes_back_is_asked_again(server, monkeypatch):
    ask, seen = server
    real, fails, slept = patram.urllib.request.urlopen, [ConnectionResetError(), patram.urllib.error.HTTPError("", 500, "", {}, None)], []
    monkeypatch.setattr(patram.time, "sleep", slept.append)
    monkeypatch.setattr(patram.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(fails.pop()) if fails else real(*a, **k))
    assert ask.ask(PHOTO, PROMPTS["first"])["text"] and len(seen) == 1 and slept == [10, 10]
    fails.append(patram.urllib.error.HTTPError("", 400, "", {}, None))
    with pytest.raises(patram.urllib.error.HTTPError):  # a question it refuses is not asked again
        ask.ask(PHOTO, PROMPTS["first"])


def test_final_sets_stay_closed_until_the_line_is_frozen(tmp_path, monkeypatch):
    monkeypatch.setattr(patram, "FROZEN", tmp_path / "frozen.json")
    monkeypatch.setattr(patram, "FROZEN2", tmp_path / "frozen2.json")
    for name in ("heldout", "india2"):
        with pytest.raises(SystemExit):
            collect(name, tmp_path, None)


def test_check_prints_a_status_for_every_cell_and_every_reading_for_a_person():
    answers = read_page(lambda image, prompt: clean(prompt), PHOTO)
    assert check.fits(answers, food)
    out = check.table(check.check(answers))
    assert sum(not line.startswith(" ") for line in out.splitlines()) == len(CELLS) and "accept" in out and "not printed" in out
    answers, form = check.saved("india-8904004400601")  # fat 31.63 g printed, 8.02 g read
    fat = check.check(answers, form)["fat|100g"]
    assert fat["status"] == "review" and {said for _, said, _ in fat["readings"]} == {"8.02 g", "31.63 g", "3.86 g"} and "31.63 g (from the bottom up)" in check.table({"fat|100g": fat})


NOTHING = {"nutrition": '{"fat": {"per_100g": null, "per_serving": null}}', "bill": '{"gstin": null, "taxable": null, "cgst": null, "sgst": null, "igst": null, "total": "450"}', "receipt": '{"items": ["20", "30"], "total": "450"}'}


def patram_that_says(**texts):
    """A reader that answers each form's questions with one text, and counts how often it was asked."""
    asked = []

    def ask(image, prompt):
        asked.append(prompt)
        text = next(v for k, v in {"one word": "Yes.", **NOTHING, **texts}.items() if k in prompt)
        return {"text": text, "tokens": [[t, -0.001] for t in text]}
    return ask, asked


@pytest.mark.parametrize("nutrition", [NOTHING["nutrition"], "This is a letter.", '{"energy_kcal": {"per_100g": "12 kcal"}, "fat": {"per_100g": "1 g"}}'])
def test_another_kind_of_page_is_an_abstain_for_every_value(nutrition):
    answers, form = check.recognise(patram_that_says(nutrition=nutrition)[0], PHOTO)  # a total alone, with line prices that do not add up to it, is no receipt
    out = check.check(answers, form)
    assert form is None and {a["status"] for a in out.values()} == {"abstain"} and set(food.CELLS + bill.CELLS + receipt.CELLS) == set(out)
    assert all("knows no sums" in a["reason"] for a in out.values())


def test_the_kind_of_page_is_found_without_being_told():
    bill_text = '{"gstin": "29AAAAA0000A1Z5", "taxable": "₹1,00,000.00", "cgst": "9,000.00", "sgst": "9,000.00", "igst": null, "total": "1,18,000.00"}'
    ask, asked = patram_that_says(bill=bill_text)
    answers, form = check.recognise(ask, PHOTO)
    out = check.check(answers, form)
    assert form is bill and len(asked) == len(set(asked)) == 4  # two questions about food, two about the bill, none twice
    assert [out[c]["status"] for c in bill.CELLS] == ["accept", "accept", "accept", "abstain", "accept"] and "118000" in check.table(out)
    paid = '{"items": [], "tax": "10", "total": "110"}'
    assert check.recognise(patram_that_says(receipt=paid)[0], PHOTO)[1] is receipt
    assert check.recognise(patram_that_says(receipt=paid, **{"one word": "No"})[0], PHOTO)[1] is None  # a marks sheet
    row = '{"energy_kcal": {"per_100g": "12 kcal"}, "fat": {"per_100g": "1 g"}, "protein": {"per_100g": "0 g"}}'
    ask, asked = patram_that_says(nutrition=row, bill=bill_text)
    assert check.recognise(ask, PHOTO)[1] is food and not any("bill" in prompt for prompt in asked)


def test_first_page_of_a_pdf(tmp_path, capsys):
    red, blue = Image.new("RGB", (200, 300), "red"), Image.new("RGB", (200, 300), "blue")
    red.save(tmp_path / "two.pdf", save_all=True, append_images=[blue])
    r, g, b = patram.open_photo(tmp_path / "two.pdf").resize((1, 1)).getpixel((0, 0))
    assert r > 200 and b < 60 and "first of 2 pages" in capsys.readouterr().err
    for name, data in {"broken.pdf": b"%PDF-1.4 nothing", "letter.txt": b"hello"}.items():
        (tmp_path / name).write_bytes(data)
        with pytest.raises(OSError):
            patram.open_photo(tmp_path / name)


def test_check_reads_receipts_with_their_own_sums():
    text = '{"items": ["20,000", "25,000"], "subtotal": "45,000", "discount": null, "service": null, "tax": "4,500", "total": "49,500", "cash": "50,000", "change": "500"}'
    out = check.check([{"call": c, "text": text, "tokens": [[t, -0.001] for t in text]} for c in CALLS[1:]], receipt)
    assert out["total"]["status"] == "accept" and out["discount"]["reason"] == NOT_PRINTED and "49500" in check.table(out)
    assert check.saved("cord-final-001")[1] is receipt


def test_a_missing_server_is_named_at_once(server, monkeypatch):
    monkeypatch.setenv("PATRAM_URL", "http://127.0.0.1:9")
    with pytest.raises(SystemExit, match="No Patram server answers at http://127.0.0.1:9"):
        patram.reader(now=True)
    monkeypatch.delenv("PATRAM_URL")
    monkeypatch.setattr(patram.importlib.util, "find_spec", lambda name: None)
    with pytest.raises(SystemExit, match="--saved"):
        patram.reader(now=True)
