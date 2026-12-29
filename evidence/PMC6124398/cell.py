"""Green-channel comparison of Figure 3C. Run on the two receipt files."""
import csv
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def compare(path, spec):
    if hashlib.sha256(path.read_bytes()).hexdigest() != spec["sha256"]:
        raise ValueError("unknown rendering")
    with Image.open(path) as image:
        rgb = np.array(image.convert("RGB"))
    w, h = spec["size"]
    groups = {}
    for name, (x, y) in spec["origins"].items():
        region = rgb[y:y+h, x:x+w]
        if x < 0 or y < 0 or region.shape != (h, w, 3):
            raise ValueError("invalid bounds")
        groups[name] = region
    for left, right in itertools.combinations(groups, 2):
        a, b = groups[left], groups[right]
        u, v = a[:, :, 1].astype(float), b[:, :, 1].astype(float)
        if not u.std() or not v.std():
            raise ValueError("constant green channel")
        r = np.corrcoef(u.ravel(), v.ravel())[0, 1]
        yield [path.name, left, right, round(float(r), 7),
               int((u == v).sum()), int((a == b).all(axis=2).sum()), w*h]


if __name__ == "__main__":
    receipt = json.loads(Path(sys.argv[1]).read_text())
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["file", "left", "right", "green_r", "green_equal", "rgb_equal", "pixels"])
    for name, spec in receipt["images"].items():
        writer.writerows(compare(Path(sys.argv[2])/name, spec))
