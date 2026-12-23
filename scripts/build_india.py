"""Indian packets from Open Food Facts: fetch the photos and write data/sets/india.jsonl.

  python scripts/build_india.py                    fetch the photos named in data/sets/india_picks.csv and write the set
  python scripts/build_india.py <dump.csv> <n>     how the first n candidates were picked, before any Patram run

A packet counts as Indian when Open Food Facts lists India as its only country and the barcode starts with 890, India's prefix.
Candidates are taken in the order of a hash of the barcode. india_picks.csv has every one we looked at: why it was left out, or its
right answers as read from the photo, in the order of pakka.values.NUTRIENTS. '-' is not printed, '?' is printed but not scored.
"""
import csv, hashlib, json, pathlib, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageOps

from pakka.values import NUTRIENTS, parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEAD = {"User-Agent": "nutrition-label-research/1.0"}


def candidates(dump, how_many):
    csv.field_size_limit(10**9)
    with open(dump, newline="", encoding="utf8") as f:
        rows = {r["code"]: r["image_nutrition_url"] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
                if r["countries_tags"] == "en:india" and r["code"].startswith("890") and r["image_nutrition_url"]}
    order = sorted(rows, key=lambda c: hashlib.sha1(c.encode()).hexdigest())
    return [(c, rows[c].replace(".400.jpg", ".full.jpg")) for c in order[:how_many]]


def cells(pick):
    out = {}
    for column in ("100g", "serving"):
        printed = pick[f"per_{column}"].split()
        if printed and len(printed) != len(NUTRIENTS):
            raise ValueError(f"{pick['barcode']}: expected {len(NUTRIENTS)} values, got {printed}")
        for nutrient, text in zip(NUTRIENTS, printed):
            value = parse(text, nutrient)
            if text not in ("-", "?") and value is None:
                raise ValueError(f"{pick['barcode']}: cannot read {text!r}")
            if text != "-":
                out[f"{nutrient}|{column}"] = {"text": text, "value": value and list(value)}
    return out


def fetch(pick, prefix="india"):
    path = ROOT / f"data/cache/images/{prefix}-{pick['barcode']}.jpg"
    for wait in (1, 5, 0):
        if path.exists():
            return path
        try:
            path.write_bytes(urllib.request.urlopen(urllib.request.Request(pick["source"], headers=HEAD), timeout=60).read())
        except OSError as e:
            print(pick["barcode"], e)
            time.sleep(wait)
    raise SystemExit(f"could not fetch {pick['source']}")


def write_set(name, prefix, tuning=None):
    """From data/sets/<name>_picks.csv to data/sets/<name>.jsonl. tuning: how many of the first packets are for tuning; None when the set has one part."""
    with open(ROOT / f"data/sets/{name}_picks.csv", newline="") as f:
        kept = [p for p in csv.DictReader(f) if not p["left_out"]]
    (ROOT / "data/cache/images").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        photos = list(pool.map(lambda p: fetch(p, prefix), kept))
    with open(ROOT / f"data/sets/{name}.jsonl", "w") as f:
        for i, (pick, photo) in enumerate(zip(kept, photos)):
            part = {} if tuning is None else {"part": "tune" if i < tuning else "final"}
            f.write(json.dumps({"page": photo.stem, "barcode": pick["barcode"], **part, "source": pick["source"],
                                "sha256": hashlib.sha256(photo.read_bytes()).hexdigest(), "size": ImageOps.exif_transpose(Image.open(photo)).size,
                                "cells": cells(pick)}) + "\n")
    print(f"{name}: {len(kept)} packets")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        for code, url in candidates(sys.argv[1], int(sys.argv[2])):
            print(code, url)
    else:
        write_set("india", "india", tuning=52)  # the first third
