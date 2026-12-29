"""Offline figure comparison. Inputs must match the reviewed receipt."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def compare(a, b):
    if a.shape != b.shape or not a.size or not a.std() or not b.std():
        raise ValueError("need two equally sized, nonconstant regions")
    return dict(r=round(float(np.corrcoef(a.ravel(), b.ravel())[0, 1]), 6),
                equal_pixels=int((a == b).sum()), pixels=a.size,
                identical=bool(np.array_equal(a, b)))


def audit(path, spec):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != spec["sha256"]:
        raise ValueError("unreviewed version, preserve separately and inspect layout")
    from io import BytesIO
    with Image.open(BytesIO(data)) as image:
        x = np.asarray(image.convert("L"))
    w, h = spec["size"]
    areas = {}
    for name, (cx, cy) in spec["centers"].items():
        i, j = cx - w // 2, cy - h // 2
        if i < 0 or j < 0 or i+w > x.shape[1] or j+h > x.shape[0]:
            raise ValueError("region outside image")
        areas[name] = x[j:j+h, i:i+w]
    return [dict(pair=[a, b], **compare(areas[a], areas[b]))
            for a, b in itertools.combinations(areas, 2)]


if __name__ == "__main__":
    record = json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps({key: audit(Path(sys.argv[2]) / key, spec)
                      for key, spec in record["images"].items()}, indent=2))
