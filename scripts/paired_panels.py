"""Replay the two panel checks on exact source bytes. No network access."""
import csv
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def crop(image, x, y, width, height):
    if x < 0 or y < 0 or x+width > image.shape[1] or y+height > image.shape[0]:
        raise ValueError("outside image")
    return image[y:y+height, x:x+width]


def score(a, b):
    if a.shape != b.shape or not a.std() or not b.std():
        raise ValueError("need nonconstant, comparable windows")
    return round(float(np.corrcoef(a.ravel(), b.ravel())[0, 1]), 6)


def grid(image, spec):
    """Compare all 32 by 32 pairs, also removing each horizontal row mean."""
    w, h = spec["size"]
    locations = [(f"{t}h/{name}", x, y)
                 for t, y in zip([0, 6, 12, 24], spec["y"], strict=True)
                 for name, x in zip(spec["labels"], spec["x"], strict=True)]
    for (a, x, y), (b, u, v) in itertools.product(locations, repeat=2):
        first = crop(image, x, y, w, h)
        second = crop(image, u, v + spec["dy"], w, h)
        detail = score(first-first.mean(axis=1, keepdims=True),
                       second-second.mean(axis=1, keepdims=True))
        yield ["DU145/"+a, "PC3/"+b, score(first, second), detail,
               int(np.array_equal(first, second))]


def mice(image, spec):
    """All cross-group contiguous triplets using the same window at both times."""
    w, h = spec["size"]
    for week, y in spec["weeks"].items():
        for left, right in itertools.combinations(spec["groups"], 2):
            def windows(group):
                return [(f"{week}/{group}/{i+1}-{i+3}",
                         crop(image, x, y+spec["offset"][group], w, h))
                        for i, x in enumerate(spec["groups"][group])]
            for (a, first), (b, second) in itertools.product(windows(left), windows(right)):
                yield [a, b, score(first, second), "", int(np.array_equal(first, second))]


def replay(receipt, folder):
    for name, spec in receipt["images"].items():
        path = folder/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != spec["sha256"]:
            raise ValueError("unreviewed version: "+name)
        with Image.open(path) as raw:
            image = np.asarray(raw.convert("L"), dtype=float)
        compare = {"grid": grid, "mice": mice}[spec["method"]]
        for row in compare(image, spec):
            yield [name, *row]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["file", "left", "right", "r", "row_centered_r", "identical"])
    writer.writerows(replay(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])))
