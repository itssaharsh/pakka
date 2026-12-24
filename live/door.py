"""The door between the page and Patram. It takes one photo or PDF from a visitor, asks Patram about it with the code of check.py, and gives back the table the page shows.

The photo is held in memory while it is read and never on a disk. Neither the photo nor what stands on it is written to a log.
"""
import json, os, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import check
from pakka import show
from pakka.patram import Server, open_photo

PAGE = "https://itssaharsh.github.io"
MOST_BYTES = 20_000_000
MOST_SECONDS = 150  # for one photo; we measured 20 to 64
IDLE = 300  # seconds the card stays on after its last question
START = 300  # seconds it may need to wake up
A_DAY = 3 * 3600  # seconds the card may be on in one day, about 4 dollars
# Which card answers in a calendar month. A number: the sleeping one at Modal, for so many hours, about 25 dollars for 20. "box": one on AWS that is switched on for some hours, BOX_* in the secret.
MONTHS = {"2026-12": "box", "2027-01": 20}  # a month that is not here has no card


class Refused(Exception):
    """(HTTP status, one sentence for the visitor)"""


def count(store, now):
    """Count how long the card is on because of this call, or refuse it when the time of this day or month is used up. store: a dict that outlives this process.
    Days and months are those of UTC, like Modal's bill."""
    day, until = time.strftime("%Y-%m-%d", time.gmtime(now)), store.get("until", 0)
    hours, end = MONTHS.get(day[:7], 0), now + IDLE + (START if now > until else 0)
    if hours == "box":  # it ends itself, so there is nothing to count
        if now < float(os.environ.get("BOX_UNTIL", 0)):
            return
        raise Refused(429, "The live reader is switched off right now, and the saved packets below still work.")
    if hours and end <= until:
        return
    if sum(v for k, v in store.items() if k.startswith(day[:7])) >= hours * 3600:
        later = min((m for m, h in MONTHS.items() if m > day[:7] and h not in (0, "box")), default=None)
        back = f"; it is back on {time.strftime('1 %B %Y', time.strptime(later, '%Y-%m'))}" if later else ""
        raise Refused(429, f"The live reader has no time left on the graphics card this month{back}, and the saved packets below still work.")
    if store.get(day, 0) >= A_DAY:
        raise Refused(429, "The live reader has used up today's time on the graphics card; it is back at 5:30 in the morning in India, and the saved packets below still work.")
    store.update({day: store.get(day, 0) + end - max(until, now), "until": end})


def opened(data):
    with tempfile.NamedTemporaryFile(dir="/dev/shm") as f:  # memory, not a disk
        f.write(data)
        f.flush()
        try:
            return open_photo(f.name)
        except Exception:  # Pillow has many ways to fail on a broken file
            raise Refused(415, "This file is not a photo or a PDF that can be opened.") from None


def read(ask, photo):
    """The same questions, rules and accept line as check.py."""
    end = time.monotonic() + MOST_SECONDS

    def in_time(image, prompt):
        if time.monotonic() > end:
            raise Refused(504, "Reading this photo took too long. Try one that shows only the table.")
        return ask(image, prompt)
    answers, form = check.recognise(in_time, photo)
    if not form:
        return {"page": "another kind of page", "answers": {}, "html": f'<p class="abstain"><i>abstain</i> for every value. {check.OTHER}.</p>'}
    out = check.check(answers, form)
    return {"page": form.NAME, "answers": {c: [a["status"], a["value"], a["reason"]] for c, a in out.items()}, "html": show.answers(out, {c: a["readings"] for c, a in out.items()})}


class Door(BaseHTTPRequestHandler):
    timeout = 60  # for a visitor who stops sending

    def do_POST(self):
        try:
            if self.headers.get("Origin") != self.server.page:
                raise Refused(403, "This service answers the Pakka page only.")
            work = {"/wake": self.wake, "/read": self.read}.get(self.path)
            if not work:
                raise Refused(404, "There is nothing here.")
            self.say(200, work())
        except Refused as e:
            self.say(e.args[0], {"say": e.args[1]})
        except Exception as e:
            print("failed:", type(e).__name__, file=sys.stderr, flush=True)  # never the message: it could quote the page
            self.say(502, {"say": "Patram did not answer. Try again in a minute."})

    def awake(self):
        with self.server.counting:
            count(self.server.store, time.time())

    def wake(self):
        self.awake()
        return {"ready": self.server.patram.answers()}

    def read(self):
        size = self.headers.get("Content-Length", "")
        if not size.isdigit() or not 0 < int(size) <= MOST_BYTES:
            raise Refused(413, f"Send one photo or PDF of at most {MOST_BYTES // 1_000_000} MB.")
        data = self.rfile.read(int(size))
        with self.server.opening:  # one at a time: a photo needs much more memory open than closed
            photo = opened(data)
        if not self.server.reading.acquire(timeout=30):
            raise Refused(429, "Three photos are being read already. Try again in a minute.")
        try:
            self.awake()
            return read(self.server.patram.ask, photo)
        finally:
            self.server.reading.release()

    def say(self, status, answer):
        body = json.dumps(answer).encode()
        self.send_response(status)
        for name, value in {"Content-Type": "application/json", "Content-Length": len(body), "Access-Control-Allow-Origin": self.server.page, "Vary": "Origin", "Cache-Control": "no-store"}.items():
            self.send_header(name, str(value))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def door(patram, store, page=PAGE, port=8000):
    """patram: the server of pakka/patram.py, or anything with its ask and answers."""
    server = ThreadingHTTPServer(("0.0.0.0", port), Door)
    server.patram, server.store, server.page = patram, store, page
    server.counting, server.opening, server.reading = threading.Lock(), threading.Lock(), threading.Semaphore(Server.many)
    return server
