"""Does the live service decide the same as the saved answers we measured?

  python -m live.compare https://address-of-the-door [seed]

Wakes the card, sends 14 pages of the test sets drawn by chance, and counts the values whose answer differs. Needs the photos in data/cache (the scripts/build_*.py fetch them).
"""
import json, random, sys, time, urllib.error, urllib.request

import check
from live.door import PAGE
from pakka.data import load_pages
from pakka.patram import photo_of

SETS = {"india2": 5, "new2": 4, "bench_test": 2, "receipts": 2, "stress": 1}


def ask(url, path, data=b""):
    with urllib.request.urlopen(urllib.request.Request(url.rstrip("/") + path, data, {"Origin": PAGE}), timeout=300) as r:
        return json.load(r)


def awake(url):
    try:
        return ask(url, "/wake")["ready"]
    except urllib.error.HTTPError as e:
        if e.code != 503:  # 503: the door itself is still starting
            raise


def main(url, seed="0"):
    start = time.time()
    while not awake(url):
        time.sleep(3)
    print(f"awake after {time.time() - start:.0f} s")
    draw, values, differ, accepted, other_accepts = random.Random(int(seed)), 0, 0, 0, 0
    for page in (p["page"] for name, n in SETS.items() for p in draw.sample(load_pages(name), n)):
        raw, form = check.saved(page)
        saved = {c: [a["status"], a["value"], a["reason"]] for c, a in check.check(raw, form).items()} if check.fits(raw, form) else {}
        start = time.time()
        live = ask(url, "/read", photo_of(page).read_bytes())["answers"]
        seconds, cells = time.time() - start, saved.keys() | live.keys()
        other = {c for c in cells if (saved.get(c) or [None] * 3)[:2] != (live.get(c) or [None] * 3)[:2]}  # another reason alone is no other answer
        values, differ, accepted = values + len(cells), differ + len(other), accepted + sum(a[0] == "accept" for a in saved.values())
        other_accepts += sum("accept" in ((saved.get(c) or [None])[0], (live.get(c) or [None])[0]) for c in other)
        print(f"{page}: {seconds:.0f} s, {len(other)} of {len(cells)} differ", *(f"\n    {c}: saved {saved.get(c)}, live {live.get(c)}" for c in sorted(other)))
    print(f"{differ} of {values} values get another answer. {accepted} were accepted before; {other_accepts} of the differences touch an accepted value.")


if __name__ == "__main__":
    main(*sys.argv[1:])
