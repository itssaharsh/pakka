"""Make one web page where a person can check 30 of our right answers against the photos in a few minutes.

  python scripts/make_label_check.py out.html

The 30 are drawn with a fixed seed from all scored answers in the final sets: 25 that are printed on the page and 5 that we say are not.
The page works offline. It shows the photo, our answer and two keys, and gives a small result file at the end.
"""
import base64, html, io, json, pathlib, random, sys

from PIL import Image

from pakka.data import ROOT, load_pages
from pakka.patram import open_photo, photo_of

SEED, PRINTED, NOT_PRINTED = 2026, 25, 5
ON_THEIR_SIDE = {"off-8000024400024-4": 90, "off-0072036726650-1": 270}  # photos taken sideways: how far to turn them back
NAMES = {"100g": "per 100 g or 100 ml", "serving": "per serving"}


def draw():
    pool = {True: [], False: []}
    for name in ("heldout", "bench_test", "india", "stress", "receipts"):
        file = "stress_base" if name == "stress" else name
        cells = {p["page"]: p["cells"] for p in map(json.loads, open(ROOT / f"data/sets/{file}.jsonl"))}
        for p in load_pages(name):
            if name == "stress" and p["kind"] != "clean":
                continue  # the damaged copies carry the same answers
            for c in p["cells"]:
                pool[p["truth"][c] is not None].append((p["page"], c, p["truth"][c], cells[p["page"].split("__")[0]]))
    rng = random.Random(SEED)
    picked = rng.sample(pool[True], PRINTED) + rng.sample(pool[False], NOT_PRINTED)
    rng.shuffle(picked)
    return picked, len(pool[True]), len(pool[False])


def picture(page, cells, cell):
    """The photo, cut down to its table when the print is small, and the box of our cell inside that picture. Boxes count from 0 to 1000."""
    image, boxes = open_photo(photo_of(page)), [c["box"] for c in cells.values() if c.get("box")]
    box = cells.get(cell, {}).get("box")
    small = boxes and sorted(min((b[2] - b[0]) * image.width, (b[3] - b[1]) * image.height) for b in boxes)[len(boxes) // 2] < 22 * max(image.size)
    if small:
        x0, y0 = max(0, min(b[0] for b in boxes) - 250), max(0, min(b[1] for b in boxes) - 120)
        x1, y1 = min(1000, max(b[2] for b in boxes) + 80), min(1000, max(b[3] for b in boxes) + 60)
        image = image.crop((round(x0 * image.width / 1000), round(y0 * image.height / 1000), round(x1 * image.width / 1000), round(y1 * image.height / 1000)))
        if box:
            wide, high = (x1 - x0) / 1000, (y1 - y0) / 1000
            box = [(box[0] - x0) / wide, (box[1] - y0) / high, (box[2] - x0) / wide, (box[3] - y0) / high]
    if page in ON_THEIR_SIDE:
        image = image.rotate(ON_THEIR_SIDE[page], expand=True)
        box = box and ([1000 - box[3], box[0], 1000 - box[1], box[2]] if ON_THEIR_SIDE[page] == 270 else [box[1], 1000 - box[2], box[3], 1000 - box[0]])
    image.thumbnail((1500, 1500), Image.LANCZOS)
    jpg = io.BytesIO()
    image.save(jpg, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(jpg.getvalue()).decode(), box


def says(value):
    if value is None:
        return "not printed on this page"
    if value.unit == "money":
        return f"{value.number:,.2f}".removesuffix(".00")
    if value.unit == "trace":
        return "trace"
    return f"{'less than ' if value.less_than else ''}{value.number:g} {'kJ' if value.unit == 'kj' else value.unit}"


def main(out):
    picked, printed, empty = draw()
    items = []
    for page, cell, value, cells in picked:
        photo, box = picture(page, cells, cell)
        name, _, column = cell.partition("|")
        items.append({"page": page, "cell": cell, "what": f"{name.replace('_', ' ').replace('energy ', 'energy in ').replace('kj', 'kJ')}{', ' + NAMES[column] if column else ''}",
                      "answer": says(value), "box": box, "photo": photo})
    template = pathlib.Path(__file__).with_name("label_check.html").read_text()
    pathlib.Path(out).write_text(template.replace("/*ITEMS*/[]", json.dumps(items).replace("</", "<\\/")).replace("SEED", str(SEED)))
    print(f"{len(items)} answers from {len({i['page'] for i in items})} pages, out of {printed} printed and {empty} not printed, in {out}")


if __name__ == "__main__":
    main(sys.argv[1])
