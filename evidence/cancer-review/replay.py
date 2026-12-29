"""Run in an empty directory. Requires Poppler pdfimages, Pillow, NumPy, opencv-python-headless."""
import hashlib
import subprocess
import urllib.request
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

root = "https://pmc-oa-opendata.s3.amazonaws.com/"


def fetch(name, key, digest):
    path = Path(name)
    if not path.exists():
        urllib.request.urlretrieve(root + key, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected version of {key}. Preserve and review separately.")


for name, pmc, first, end, digest in [
    ("orig", "4359229", 7, 9, "2b14e08651252f58a7a3d4a86f2fab3e2f1febfed88ffbb95ab536e145e6a89d"),
    ("cor", "6859923", 2, 3, "d769e16e1015874ba3a63cfa823521202f80f215d14fb92a7af3827fa127dc0c"),
]:
    key = f"PMC{pmc}.1"
    fetch(name+".pdf", f"{key}/{key}.pdf", digest)
    subprocess.run(["pdfimages", "-png", "-f", str(first), "-l", str(end), name+".pdf", name], check=True)

# Hand-selected centers and widths expressed at a common figure width of 680.
specs = [
    ("orig-000", [451, 531, 611], [342], 76),
    ("orig-002", [488, 579], [467, 558], 87),
    ("cor-000", [459, 545, 631], [349], 82),
    ("cor-001", [488, 590], [493, 594], 97),
]
cells = []
for f, xs, ys, w in specs:
    im = Image.open(f+".png").convert("L")
    for y in ys:
        for x in xs:
            box = tuple(round(i*im.width/680) for i in (x-w/2, y-w/2, x+w/2, y+w/2))
            cells.append(np.array(im.crop(box).resize((128, 128), Image.Resampling.BICUBIC), dtype="f"))

for start in (0, 7):
    for i in range(3):
        for j in range(4):
            template = cells[start+i][12:-12, 12:-12]
            scores = cv.matchTemplate(cells[start+3+j], template, cv.TM_CCOEFF_NORMED)
            print(start, i, j, round(float(scores.max()), 6))
            if (i, j) == (2, 0):
                assert abs(scores.max() - (0.9457 if not start else 0.3360)) < 0.001

# Independent fixed-coordinate comparison on the original repository JPEGs.
windows = []
for num, x, y, digest in [
    (5, 638, 334, "ae41fe6f6c96dac0b162fca8e0357111f19e1275e646675c026ffe020c41f241"),
    (7, 455, 425, "58f5113ce16c86351f10e659844df477af15af5d6b3794311e8d4c1c2da397d8")
]:
    filename = f"oncotarget-06-1231-g00{num}.jpg"
    fetch(filename, "PMC4359229.1/"+filename, digest)
    windows.append(np.array(Image.open(filename).convert("L"))[y:y+70, x:x+70].ravel())
print("JPEG", np.corrcoef(*windows)[0, 1])
