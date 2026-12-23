"""Receipts from CORD v2: its validation half for tuning, its test half for the final run.

Writes data/sets/receipts.jsonl and the photos. CORD's own labels are the draft; data/sets/receipts_corrections.csv says what the photo
really shows wherever a draft was wrong. An empty 'printed' means not on the page, '?' means printed but not scored.
The two source files go in data/cache/cord/ (they are fetched when missing).
"""
import csv, hashlib, io, json, pathlib, urllib.request

import duckdb
from PIL import Image, ImageOps

from pakka.receipt import CELLS, parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORD = ROOT / "data/cache/cord"
HUB = "https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/main/data/"
FILES = {"tune": "validation-00000-of-00001-cc3c5779fe22e8ca.parquet", "final": "test-00000-of-00001-9c204eb3f4e11791.parquet"}
FIELD = dict(zip(CELLS, ["subtotal_price", "discount_price", "service_price", "tax_price", "total_price", "cashprice", "changeprice"]))


def draft(label):
    said = {}
    for block in ("sub_total", "total"):
        for part in label[block] if isinstance(label.get(block), list) else [label.get(block, {})]:
            said.update(part)
    out = {}
    for cell, field in FIELD.items():
        text = said.get(field)
        text = text[0] if isinstance(text, list) else text
        if text is not None and parse(text):
            out[cell] = {"text": text, "value": list(parse(text))}
    return out


def main():
    with open(ROOT / "data/sets/receipts_corrections.csv", newline="") as f:
        fixes = list(csv.DictReader(f))
    CORD.mkdir(parents=True, exist_ok=True)
    (ROOT / "data/cache/images").mkdir(exist_ok=True)
    pages = {}
    for part, name in FILES.items():
        if not (CORD / name).exists():
            urllib.request.urlretrieve(HUB + name, CORD / name)
        for i, (label, raw) in enumerate(duckdb.sql(f"select ground_truth, image.bytes from read_parquet('{CORD / name}')").fetchall()):
            page = f"cord-{part}-{i:03d}"
            image = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
            image.save(ROOT / f"data/cache/images/{page}.jpg", quality=95)
            pages[page] = {"page": page, "part": part, "sha256": hashlib.sha256(raw).hexdigest(), "size": image.size, "cells": draft(json.loads(label)["gt_parse"])}
    for r in fixes:
        cells, value = pages[r["page"]]["cells"], parse(r["printed"])
        if value is None and r["printed"] not in ("", "?"):
            raise ValueError(f"cannot read the correction {r}")
        cells.pop(r["cell"], None)
        if r["printed"]:
            cells[r["cell"]] = {"text": r["printed"], "value": value and list(value), "corrected": True}
    with open(ROOT / "data/sets/receipts.jsonl", "w") as f:
        f.writelines(json.dumps(p) + "\n" for p in pages.values())
    print({part: sum(p["part"] == part for p in pages.values()) for part in FILES}, "receipts,", sum(len(p["cells"]) for p in pages.values()), "amounts")


if __name__ == "__main__":
    main()
