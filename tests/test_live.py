import calendar, http.client, io, json, pathlib, threading, time, urllib.error, urllib.request

import pytest
from PIL import Image

import check
from live import door as live
from pakka import receipt
from pakka.data import ROOT

PHOTO = (ROOT / "docs/img/india-89005637.jpg").read_bytes()


class Saved:
    """Gives the answers Patram gave to these questions about a page of reads/, whatever photo comes in."""
    def __init__(self, page):
        self.page, self.seen, (self.raw, self.form) = page, [], check.saved(page)
        self.looks = [a for a in self.raw if a["call"].startswith("look")]

    def answers(self):
        return True

    def ask(self, image, prompt):
        self.seen.append(image.size)
        for a in self.raw:
            if prompt == self.form.PROMPTS.get(a["call"]):
                return a
        if "enlarged part" in prompt:
            return self.looks.pop(0)
        return {"text": "Yes" if prompt == receipt.SURE else "Sorry, no such table.", "tokens": []}


@pytest.fixture
def start(monkeypatch):
    monkeypatch.setattr(live, "MONTHS", {time.strftime("%Y-%m", time.gmtime()): 1})
    servers = []

    def one(patram, store=None):
        server = live.door(patram, {} if store is None else store, port=0)
        servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def post(path, data=b"", origin=live.PAGE):
            request = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", data, {"Origin": origin})
            try:
                with urllib.request.urlopen(request, timeout=20) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                return e.code, json.load(e)
        post.port = server.server_port
        return post
    yield one
    for s in servers:
        s.shutdown()
        s.server_close()


@pytest.mark.parametrize("page", ["india-8906101090105", "india-8904004400601", "off-7613036177757-4", "cord-final-056"])
def test_the_door_gives_what_check_gives(start, page):
    status, out = start(Saved(page))("/read", PHOTO)
    wanted = check.check(*check.saved(page))
    assert status == 200 and out["page"] == check.saved(page)[1].NAME
    assert out["answers"] == {c: [a["status"], a["value"], a["reason"]] for c, a in wanted.items()}
    for status, words in {"accept": "<i>accept</i>", "review": "<i>send for review</i>"}.items():
        assert (words in out["html"]) == any(a["status"] == status for a in wanted.values())


def test_another_kind_of_page_is_an_abstain(start):
    patram = Saved("cord-final-056")
    patram.raw = []
    status, out = start(patram)("/read", PHOTO)
    assert status == 200 and out["page"] == "another kind of page" and "<i>abstain</i> for every value" in out["html"]


def test_words_from_the_photo_are_shown_as_words(start):
    patram = Saved("india-8906101090105")
    patram.raw = [{**a, "text": a["text"].replace("per 100", "<img src=x> per 100")} if a["call"] == "headings" else a for a in patram.raw]
    html = start(patram)("/read", PHOTO)[1]["html"]
    assert "&lt;img src=x&gt;" in html and "<img" not in html


def test_who_and_what_is_refused(start, capsys):
    patram = Saved("cord-final-056")
    post = start(patram)
    assert post("/wake") == (200, {"ready": True})
    for origin in ("https://example.org", "null"):
        assert post("/read", PHOTO, origin)[0] == post("/wake", b"", origin)[0] == 403
    assert post("/docs")[0] == 404 and post("/read")[0] == 413
    for data in (b"hello", b"%PDF-1.4 nothing", PHOTO[:900]):
        assert post("/read", data) == (415, {"say": "This file is not a photo or a PDF that can be opened."})
    line = http.client.HTTPConnection("127.0.0.1", post.port, timeout=10)
    line.putrequest("POST", "/read")
    for name, value in {"Origin": live.PAGE, "Content-Length": live.MOST_BYTES + 1}.items():
        line.putheader(name, str(value))
    line.endheaders()
    assert line.getresponse().status == 413 and not patram.seen
    patram.ask = lambda *_: {}["a word from the page"]
    assert post("/read", PHOTO)[0] == 502
    assert capsys.readouterr().err == "failed: KeyError\n"  # and not the word


def test_a_sideways_photo_and_a_pdf(start):
    photo, turned, page = Image.new("RGB", (400, 300), "white"), io.BytesIO(), io.BytesIO()
    how = photo.getexif()
    how[0x0112] = 6  # a phone held upright: the picture is stored lying on its side
    photo.save(turned, "JPEG", exif=how)
    photo.save(page, "PDF", resolution=72)
    for data, size in ((turned.getvalue(), (300, 400)), (page.getvalue(), (1112, 834))):
        patram = Saved("cord-final-056")
        assert start(patram)("/read", data)[0] == 200
        assert patram.seen[0] == pytest.approx(size, abs=2)


def test_the_card_has_a_limit_for_each_day_and_month(monkeypatch):
    monkeypatch.setattr(live, "MONTHS", {"2027-01": 5, "2027-02": 0, "2027-03": 1, "2027-04": 0, "2027-05": "box"})
    store, now = {}, calendar.timegm((2027, 1, 10, 6, 0, 0))
    live.count(store, now)
    live.count(store, now + 5)
    assert store["2027-01-10"] == live.START + live.IDLE  # looking again while it wakes up costs nothing more
    live.count(store, now + 500)
    assert store["2027-01-10"] == 500 + live.IDLE
    live.count(store, now + 10_000)
    assert store["2027-01-10"] == 500 + live.START + 2 * live.IDLE
    store["2027-01-10"] = live.A_DAY
    with pytest.raises(live.Refused, match="today's time.*5:30"):
        live.count(store, now + 10_500)
    live.count(store, now + 86_400)
    store["2027-01-11"] = 2 * 3600
    for days, words in ((2, "back on 1 March 2027"), (25, "back on 1 March 2027"), (90, "this month, and the saved")):
        before = dict(store)
        with pytest.raises(live.Refused, match=words):
            live.count(store, now + days * 86_400)
        assert store == before
    live.count(store, now + 55 * 86_400)


def test_no_card_wakes_in_a_month_without_hours(start, monkeypatch):
    monkeypatch.setattr(live, "MONTHS", {})
    patram = Saved("cord-final-056")
    patram.answers = lambda: pytest.fail("the card was called")
    post = start(patram, {"until": time.time() + 500})  # not even when it is still on
    assert post("/wake")[0] == post("/read", PHOTO)[0] == 429 and not patram.seen


def test_the_box_answers_only_while_it_is_switched_on(start, monkeypatch):
    monkeypatch.setattr(live, "MONTHS", {time.strftime("%Y-%m", time.gmtime()): "box"})
    patram, book = Saved("cord-final-056"), {}
    post = start(patram, book)
    monkeypatch.setenv("BOX_UNTIL", str(time.time() + 60))
    assert post("/wake") == (200, {"ready": True}) and post("/read", PHOTO)[0] == 200 and not book
    patram.answers, patram.ask = (lambda *_: pytest.fail("the box was called"),) * 2
    for until in ("0", str(time.time() - 1), None):
        monkeypatch.setenv("BOX_UNTIL", until) if until else monkeypatch.delenv("BOX_UNTIL")
        for status, answer in (post("/wake"), post("/read", PHOTO)):
            assert status == 429 and "switched off right now" in answer["say"]


def test_the_service_starts_patram_as_the_script_does():
    script, service = (pathlib.Path(ROOT, f).read_text() for f in ("scripts/start_patram.sh", "live/service.py"))
    for setting in ("02bef1fe7f87ee19288aacca852a7314567e3d96", "--max-model-len 6000 --max-num-batched-tokens 4096 --max-num-seqs 4", "--gpu-memory-utilization 0.92", "expandable_segments:True"):
        assert setting in script and setting in service
    pinned = (ROOT / "requirements.txt").read_text()
    assert all(p in pinned and p in service for p in ("pillow==13.0.0", "pypdfium2==5.16.0"))
