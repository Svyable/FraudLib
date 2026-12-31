"""Exhaustive per-shift Pearson scan used to produce the fixed alignments
in receipt.json for evidence/PMC9530618.

For a panel pair at a fixed relative scale, every placement of panel B over
panel A is scored exactly: the cross term comes from an FFT cross-correlation
(corr[d] = sum a[y] * b[y + d], so placement d is read at index -d) and the
local sums from integral images. Reports the best Pearson r over all
placements (overall_best) and the best within an overlap-area band
(band_best, as a fraction of the smaller panel's area).

Usage:
    python search.py '{"a_file": "INPUT/gr6.jpg", "a_box": [x0, x1, y0, y1],
                       "b_file": "INPUT/gr9.jpg", "b_box": [x0, x1, y0, y1],
                       "scales": [1.0], "band": [0.30, 0.70]}'
Boxes are [x0, x1, y0, y1] in the named figure JPEG. Grayscale is the PIL
"L" conversion inside this search tool; check.py (channel-mean grayscale)
is the record's verifying computation and its values are the ones quoted.
Descriptive computation only.
"""
import json
import sys

import numpy as np
from PIL import Image


def integral(a):
    return np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)


def rect_sum(ii, y0, y1, x0, x1):
    return ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0]


def scan(a, b, band=(0.30, 0.70)):
    ha, wa = a.shape
    hb, wb = b.shape
    shape = (ha + hb, wa + wb)
    corr = np.fft.irfft2(np.conj(np.fft.rfft2(a, shape)) * np.fft.rfft2(b, shape), shape)
    ia, iaa = integral(a), integral(a * a)
    ib, ibb = integral(b), integral(b * b)
    amin = band[0] * min(ha * wa, hb * wb)
    amax = band[1] * min(ha * wa, hb * wb)
    best_band, best_all = None, None
    for dy in range(-(hb - 1), ha):
        oy0, oy1 = max(0, dy), min(ha, dy + hb)
        by0, by1 = oy0 - dy, oy1 - dy
        oh = oy1 - oy0
        if oh < 30:
            continue
        crow = corr[(-dy) % shape[0]]
        for dx in range(-(wb - 1), wa):
            ox0, ox1 = max(0, dx), min(wa, dx + wb)
            ow = ox1 - ox0
            if ow < 30:
                continue
            n = oh * ow
            bx0, bx1 = ox0 - dx, ox1 - dx
            sa = rect_sum(ia, oy0, oy1, ox0, ox1)
            saa = rect_sum(iaa, oy0, oy1, ox0, ox1)
            sb = rect_sum(ib, by0, by1, bx0, bx1)
            sbb = rect_sum(ibb, by0, by1, bx0, bx1)
            sab = crow[(-dx) % shape[1]]
            va = saa - sa * sa / n
            vb = sbb - sb * sb / n
            if va <= 0 or vb <= 0:
                continue
            r = (sab - sa * sb / n) / np.sqrt(va * vb)
            if best_all is None or r > best_all[0]:
                best_all = (float(r), dy, dx, ow, oh)
            if amin <= n <= amax and (best_band is None or r > best_band[0]):
                best_band = (float(r), dy, dx, ow, oh)
    return best_band, best_all


def resize(a, s):
    h, w = a.shape
    im = Image.fromarray(a.astype(np.uint8)).resize((round(w * s), round(h * s)), Image.BILINEAR)
    return np.asarray(im).astype(np.float64)


if __name__ == "__main__":
    spec = json.loads(sys.argv[1])
    img_a = np.asarray(Image.open(spec["a_file"]).convert("L")).astype(np.float64)
    img_b = np.asarray(Image.open(spec["b_file"]).convert("L")).astype(np.float64)
    a = img_a[spec["a_box"][2]:spec["a_box"][3], spec["a_box"][0]:spec["a_box"][1]]
    b = img_b[spec["b_box"][2]:spec["b_box"][3], spec["b_box"][0]:spec["b_box"][1]]
    if spec.get("rotate_b"):
        b = np.rot90(b, spec["rotate_b"] // 90)
    for s in spec["scales"]:
        bs = resize(b, s) if abs(s - 1.0) > 1e-9 else b
        band, allr = scan(a, bs, band=tuple(spec.get("band", [0.30, 0.70])))
        print(json.dumps(dict(scale=s, band_best=band, overall_best=allr)))
