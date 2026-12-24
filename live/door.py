"""The door between the page and Patram. It takes one photo or PDF from a visitor, asks Patram about it with the code of check.py, and gives back the table the page shows.

The photo is held in memory while it is read and never on a disk. Neither the photo nor what stands on it is written to a log.
"""
import json, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import check
from pakka import show
from pakka.patram import Server, open_photo

PAGE = "https://itssaharsh.github.io"
MOST_BYTES = 20_000_000
MOST_SECONDS = 150  # for one photo; we measured 2 to 37
IDLE = 300  # seconds the card stays on after its last question
START = 300  # seconds it may need to wake up
A_DAY = 3 * 3600  # seconds the card may be on in one day, about 4 dollars


class Refused(Exception):
    """(HTTP status, one sentence for the visitor)"""


def may_run(store, now):
    """Count how long the card is on because of this call, and say whether today's time allows it. store: a dict that outlives this process."""
    day, until = time.strftime("%Y-%m-%d", time.gmtime(now + 19800)), store.get("until", 0)  # a day in India
    end = now + IDLE + (START if now > until else 0)
    if end > until:
        used = store.get(day, 0)
        if used >= A_DAY:
            return False
        store[day], store["until"] = used + end - max(until, now), end
    return True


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
            if not may_run(self.server.store, time.time()):
                raise Refused(429, "Today's time on the graphics card is used up; the live reader is back after midnight in India, and the saved packets below still work.")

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
