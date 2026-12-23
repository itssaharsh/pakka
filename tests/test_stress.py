import numpy as np
from PIL import Image, ImageDraw

from scripts.make_stress import KINDS, damage, overlaps, pick_patch, pixel_boxes


def big_page():
    """3000 x 2400, larger than the size pages are saved at, with a black bar where each value is printed."""
    im = Image.new("RGB", (3000, 2400), "white")
    cells = {f"n{i}|100g": {"value": [i, "g", False], "box": [600, 100 + 80 * i, 700, 130 + 80 * i]} for i in range(10)}
    page = {"page": "p", "cells": cells}
    for b in pixel_boxes(page, im.size).values():
        ImageDraw.Draw(im).rectangle(b, fill="black")
    return im, page


def bars(im):
    dark = (np.asarray(im.convert("L")) < 40).sum(1) > 60
    return int(((dark[1:] == 1) & (dark[:-1] == 0)).sum())


def test_lost_values_are_really_gone():
    im, page = big_page()
    before = im.tobytes()
    for kind in KINDS:
        out, lost = damage(im, page, kind)
        assert im.tobytes() == before, f"{kind} changed the original"
        if kind in ("stamped_over", "answer_missing"):
            assert lost and bars(out) == 10 - len(lost), kind
        if kind == "clean":
            assert not lost and bars(out) == 10


def test_patch_never_half_covers():
    import random
    _, page = big_page()
    boxes = pixel_boxes(page, (3000, 2400))
    for seed in range(50):
        patch, hit = pick_patch(boxes, random.Random(seed))
        for c, b in boxes.items():
            inside = patch[0] <= b[0] and patch[1] <= b[1] and patch[2] >= b[2] and patch[3] >= b[3]
            assert inside == (c in hit) == overlaps(patch, b)
