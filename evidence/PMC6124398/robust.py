"""Search the same translation range for every unordered pair in a receipt."""
import csv
import json
import sys
from pathlib import Path
from cell import compare, Image, np, itertools


def scan(path, spec):
    list(compare(path, spec))  # validate source and window bounds
    with Image.open(path) as image:
        x = np.array(image.convert("RGB"), dtype=float)[:, :, 1]
    w, h = spec["size"]
    border = 3*w//86
    for a, b in itertools.combinations(spec["origins"], 2):
        def patch(label, dx=0, dy=0):
            i, j = spec["origins"][label]
            v = x[j+border+dy:j+h-border+dy, i+border+dx:i+w-border+dx]
            return v-v.mean()
        u = patch(a)
        def score(dx, dy):
            v = patch(b, dx, dy)
            den = np.sqrt((u*u).sum()*(v*v).sum())
            if not den:
                raise ValueError("constant window")
            return (float((u*v).sum()/den), dx, dy)
        shifts = range(-border, border+1)
        r, dx, dy = max(score(i, j) for i in shifts for j in shifts)
        yield path.name, a, b, round(r, 7), dx, dy


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["file", "left", "right", "best_r", "dx", "dy"])
    for name, spec in json.loads(Path(sys.argv[1]).read_text())["images"].items():
        writer.writerows(scan(Path(sys.argv[2])/name, spec))
