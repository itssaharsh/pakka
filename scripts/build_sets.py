"""Pick the English pages of openfoodfacts/nutrient-detection-layout and split them, by barcode, before any model run.

Writes data/sets/<split>.jsonl with draft labels and copies the photos to data/cache/images/.
Drafts come from the dataset's own field labels; their text was machine-read, so every final-test value is checked by eye later.
"""
import csv, hashlib, io, json, pathlib, re, urllib.request

import duckdb
from PIL import Image, ImageOps

from pakka.values import parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / "data/cache"
ENGLISH = {"protein", "proteins", "carbohydrate", "carbohydrates", "fat", "sugars", "sugar", "saturates", "saturated",
           "fibre", "fiber", "salt", "sodium", "energy", "serving", "typical", "values", "per", "calories"}
HUB = "https://huggingface.co/datasets/openfoodfacts/nutrient-detection-layout/resolve/main/"
SOURCES = {"nutrient_readme.md": "README.md", "nutr_train0.parquet": "data/train-00000-of-00002.parquet",
           "nutr_train1.parquet": "data/train-00001-of-00002.parquet", "nutr_test.parquet": "data/test-00000-of-00001.parquet"}
TAGS = ("ENERGY_KJ ENERGY_KCAL FAT SATURATED_FAT CARBOHYDRATES SUGARS FIBER PROTEINS SALT SODIUM").split()
FIELD = dict(zip(TAGS, ["energy_kj", "energy_kcal", "fat", "saturated_fat", "carbohydrate", "sugars", "fibre", "protein", "salt", "sodium"]))
SPLITS = [("fit", 240), ("line", 240), ("stress_base", 44), ("heldout", 10**6)]  # of the train half, in hash order


def tag_names():
    readme = (CACHE / "nutrient_readme.md").read_text()
    return {int(i): name for i, name in re.findall(r"'(\d+)': (\S+)", readme)}


def entities(tokens, tags, boxes, names):
    out, cur = [], None
    for tok, tag, box in zip(tokens, tags, boxes):
        name = names[tag]
        if name == "O":
            cur = None
            continue
        start, field = name.split("-", 1)
        if start == "B" or cur is None or cur["field"] != field:
            cur = {"field": field, "text": "", "box": list(box)}
            out.append(cur)
        cur["text"] += tok
        cur["box"] = [min(cur["box"][0], box[0]), min(cur["box"][1], box[1]), max(cur["box"][2], box[2]), max(cur["box"][3], box[3])]
    return out


def draft_cells(ents):
    cells = {}
    for e in ents:
        nutrient, _, column = e["field"].rpartition("_")
        if nutrient not in FIELD:
            continue
        cell = f"{FIELD[nutrient]}|{column.lower()}"
        text = re.sub(r"^O(?=\s*m?g)", "0", e["text"].strip().lstrip(".… "), flags=re.I)
        if nutrient == "ENERGY_KJ":
            text = re.sub(r"(\d)\s*[kK](?![cC])[^\d\s/]?", r"\1 kJ", text)  # the machine text often says kl or k) for kJ
        value = parse(text, FIELD[nutrient])
        if cell not in cells:  # a page can print the table twice; the first one counts
            cells[cell] = {"text": text, "value": value and list(value), "box": e["box"]}
    for column in ("100g", "serving"):  # '1099kJ/266kcal' is often marked once, as kJ only
        kj, kcal = cells.get(f"energy_kj|{column}"), cells.get(f"energy_kcal|{column}")
        both = kj and re.search(r"(\d[\d ]*)\s*k?cal", kj["text"].split("/")[-1], re.I)
        if both and "/" in kj["text"] and (kcal is None or kcal["value"] is None):
            cells[f"energy_kcal|{column}"] = {"text": kj["text"], "value": list(parse(both[1] + " kcal", "energy_kcal")), "box": kj["box"]}
    return cells


def corrections():
    """What the photo really says, wherever the draft label had it wrong. An empty 'printed' means the value is not on the page,
    '?' means it is printed but nobody can read it (not scored), and cell '*' leaves the whole page out."""
    out = {}
    with open(ROOT / "data/sets/corrections.csv", newline="") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["page"], []).append(r)
    return out


def correct(page, fixes):
    for r in fixes:
        nutrient, cell = r["cell"].split("|")[0], r["cell"]
        if not r["printed"]:
            page["cells"].pop(cell)
            continue
        value = parse(r["printed"], nutrient)
        if value is None and r["printed"] != "?":
            raise ValueError(f"cannot read the correction {r}")
        old = page["cells"].get(cell) or page["cells"][r["box_of"]]  # a value nobody marked borrows a neighbour's box
        page["cells"][cell] = {"text": r["printed"], "value": value and list(value), "box": old["box"], "corrected": True}


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    for ours, theirs in SOURCES.items():
        if not (CACHE / ours).exists():
            urllib.request.urlretrieve(HUB + theirs, CACHE / ours)
    names = tag_names()
    pages = []
    for part in ("train0", "train1", "test"):
        rows = duckdb.sql(f"select tokens, ner_tags, bboxes, meta, image.bytes from read_parquet('{CACHE}/nutr_{part}.parquet')").fetchall()
        for tokens, tags, boxes, meta, raw in rows:
            words = set(re.findall(r"[a-z]+", " ".join(tokens).lower()))
            if len(words & ENGLISH) < 3 or meta["no_nutrition_table"] or not meta["checked"]:
                continue
            ents = entities(tokens, tags, boxes, names)
            pages.append({"page": f"off-{meta['barcode']}-{meta['image_id']}", "barcode": meta["barcode"], "half": meta["split"],
                          "source": meta["image_url"], "sha256": hashlib.sha256(raw).hexdigest(), "style": "us" if meta["usda_table"] else "other",
                          "serving_text": next((e["text"].strip() for e in ents if e["field"] == "SERVING_SIZE"), None),
                          "cells": draft_cells(ents), "raw": raw})
    pages.sort(key=lambda p: hashlib.sha1(p["barcode"].encode()).hexdigest())
    test = [p for p in pages if p["half"] == "test"]
    seen = {p["barcode"] for p in test}
    train, used = [], set(seen)
    for p in pages:
        if p["half"] == "train" and p["barcode"] not in used:
            used.add(p["barcode"])
            train.append(p)
    groups, at = {"bench_test": test}, 0
    for name, n in SPLITS:
        groups[name] = train[at:at + n]
        at += n
    fixes = corrections()
    unknown = set(fixes) - {p["page"] for g in groups.values() for p in g}
    if unknown:
        raise SystemExit(f"corrections for pages we do not have: {sorted(unknown)}")
    (CACHE / "images").mkdir(exist_ok=True)
    for name, group in groups.items():
        with open(ROOT / f"data/sets/{name}.jsonl", "w") as f:
            for p in group:
                if any(r["cell"] == "*" for r in fixes.get(p["page"], [])):
                    continue
                raw = p.pop("raw")
                correct(p, fixes.get(p["page"], []))
                image = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
                p["size"] = image.size
                image.save(CACHE / "images" / f"{p['page']}.jpg", quality=95)
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
        kept = [p for p in group if "size" in p]
        print(f"{name:12s} {len(kept):4d} pages  {sum(len(p['cells']) for p in kept):5d} values")


if __name__ == "__main__":
    main()
