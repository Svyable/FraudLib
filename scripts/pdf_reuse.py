"""Screen one PDF for repeated image objects. Optionally replay a reviewed case."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(listing, min_side):
    if min_side < 1:
        raise ValueError("positive pixel threshold required")
    lines = listing.splitlines()
    if len(lines) < 2 or "object ID" not in lines[0]:
        raise ValueError("unexpected pdfimages header")
    groups = defaultdict(list)
    excluded = {"mask": 0, "small": 0, "inline": 0}
    images = {}
    for line in lines[2:]:
        fields = line.split()
        if fields[2] in ("mask", "smask", "stencil"):
            excluded["mask"] += 1
            continue
        if fields[2] != "image":
            raise ValueError(line)
        width, height = map(int, fields[3:5])
        if min(width, height) < min_side:
            excluded["small"] += 1
            continue
        if fields[10] == "[inline]":
            excluded["inline"] += 1
            continue
        obj, generation = map(int, fields[10:12])
        number = int(fields[1])
        if obj <= 0 or number in images:
            raise ValueError(line)
        images[number] = dict(page=int(fields[0]), number=number, width=width,
                              height=height, encoding=fields[8], object_id=[obj, generation])
        groups[obj, generation].append(images[number])
    return dict(min_side=min_side, excluded=excluded, eligible=len(images),
                objects=len(groups), repeated=[v for v in groups.values() if len(v) > 1]), images


def poppler(data, *args):
    return subprocess.run(["pdfimages", *args], input=data, stdout=subprocess.PIPE,
                          check=True, timeout=120).stdout


def replay(data, images, receipt):
    # Only use manually mapped occurrences from the pinned document.
    records = {}
    with tempfile.TemporaryDirectory() as folder:
        prefix = Path(folder) / "img"
        poppler(data, "-j", "-", str(prefix))
        for label, expected in receipt["panels"].items():
            number = expected["number"]
            image = images[number]
            if image["encoding"] != "jpeg":
                raise ValueError("expected JPEG")
            raw = (Path(folder) / f"img-{number:03}.jpg").read_bytes()
            if not raw or dict(image, sha256=digest(raw)) != expected:
                raise ValueError("changed panel: " + label)
            records[label] = raw
    if len({v["number"] for v in receipt["panels"].values()}) != len(records):
        raise ValueError("duplicate mapping")
    for left, right, same in receipt["comparisons"]:
        a, b = (receipt["panels"][k] for k in (left, right))
        if (records[left] == records[right]) != same or (a["object_id"] == b["object_id"]) != same:
            raise ValueError(f"unexpected object or bytes: {left}, {right}")
    return receipt["comparisons"]


def screen(data, min_side=96, receipt=None):
    sha = digest(data)
    if receipt is not None and sha != receipt["pdf_sha256"]:
        raise ValueError("unreviewed PDF version")
    report, images = inventory(poppler(data, "-list", "-").decode(), min_side)
    report["pdf_sha256"] = sha
    if receipt is not None:
        report["verified_comparisons"] = replay(data, images, receipt)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--min-side", type=int, default=96)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    receipt = json.loads(args.receipt.read_text()) if args.receipt else None
    print(json.dumps(screen(args.pdf.read_bytes(), args.min_side, receipt), indent=2))
