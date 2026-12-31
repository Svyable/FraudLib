"""Offline fixed-alignment comparison for evidence/PMC9530618.

Inputs must match the reviewed receipt (SHA-256 checked). Usage:
    python check.py receipt.json INPUT
For every fixed comparison in the receipt, the two panels are cropped,
panel B is optionally rotated / rescaled, placed at the fixed shift over
panel A, and the overlap is scored directly (no search): grayscale Pearson
r (channel-mean grayscale), high-pass and gradient-magnitude Pearson,
uniform-window SSIM, equal-pixel fraction and per-channel Pearson.
The fixed shifts were produced by search.py (exhaustive per-shift scan);
this script verifies them by direct computation. Descriptive computation
only; no calibrated probability is produced.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def pearson(a, b):
    a = a.ravel() - a.mean()
    b = b.ravel() - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    if not d:
        raise ValueError("constant region")
    return float((a * b).sum() / d)


def ssim(a, b, win=7):
    from numpy.lib.stride_tricks import sliding_window_view
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    pa = np.pad(a, win // 2, mode="reflect")
    pb = np.pad(b, win // 2, mode="reflect")
    wa = sliding_window_view(pa, (win, win))
    wb = sliding_window_view(pb, (win, win))
    mua, mub = wa.mean(axis=(-1, -2)), wb.mean(axis=(-1, -2))
    va, vb = wa.var(axis=(-1, -2)), wb.var(axis=(-1, -2))
    cov = ((wa - mua[..., None, None]) * (wb - mub[..., None, None])).mean(axis=(-1, -2))
    return float((((2 * mua * mub + C1) * (2 * cov + C2)) /
                  ((mua ** 2 + mub ** 2 + C1) * (va + vb + C2))).mean())


def box_blur(a, k=9):
    from scipy import ndimage
    return ndimage.uniform_filter(a, size=k, mode="reflect")


def grad_mag(a):
    gy, gx = np.gradient(a)
    return np.hypot(gx, gy)


def load_rgb(path, spec):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("unreviewed version, preserve separately and inspect layout")
    from io import BytesIO
    with Image.open(BytesIO(data)) as image:
        return np.asarray(image.convert("RGB")).astype(np.float64)


def panel(img, box):
    x0, x1, y0, y1 = box
    return img[y0:y1, x0:x1]


def compare(comp, images, specs):
    a = panel(images[comp["a_image"]], specs[comp["a_image"]]["panels"][comp["a_panel"]])
    b = panel(images[comp["b_image"]], specs[comp["b_image"]]["panels"][comp["b_panel"]])
    if comp.get("rotate_b"):
        b = np.rot90(b, comp["rotate_b"] // 90)
    if comp.get("scale_b", 1.0) != 1.0:
        s = comp["scale_b"]
        hb, wb = b.shape[:2]
        b = np.asarray(Image.fromarray(b.astype(np.uint8)).resize(
            (round(wb * s), round(hb * s)), Image.BILINEAR)).astype(np.float64)
    dx, dy = comp["shift"]
    ha, wa = a.shape[:2]
    hb, wb = b.shape[:2]
    oy0, oy1 = max(0, dy), min(ha, dy + hb)
    ox0, ox1 = max(0, dx), min(wa, dx + wb)
    oa = a[oy0:oy1, ox0:ox1]
    ob = b[oy0 - dy:oy1 - dy, ox0 - dx:ox1 - dx]
    ga, gb = oa.mean(axis=2), ob.mean(axis=2)
    mask = (ga < 200) | (gb < 200)
    return dict(
        pearson_r=round(pearson(ga, gb), 4),
        highpass_r=round(pearson(ga - box_blur(ga), gb - box_blur(gb)), 4),
        gradient_r=round(pearson(grad_mag(ga), grad_mag(gb)), 4),
        ssim=round(ssim(ga, gb), 4),
        equal_fraction=round(float((ga == gb).mean()), 4),
        chan_r=[round(pearson(oa[:, :, c], ob[:, :, c]), 4) for c in range(3)],
        signal_mask_r=round(pearson(ga[mask], gb[mask]), 4) if mask.sum() > 100 else None,
        overlap=[int(ox1 - ox0), int(oy1 - oy0)],
        frac_a=round((ox1 - ox0) * (oy1 - oy0) / (wa * ha), 3),
        frac_b=round((ox1 - ox0) * (oy1 - oy0) / (wb * hb), 3),
        a_window=[int(ox0), int(ox1), int(oy0), int(oy1)],
        b_window=[int(ox0 - dx), int(ox1 - dx), int(oy0 - dy), int(oy1 - dy)],
    )


if __name__ == "__main__":
    record = json.loads(Path(sys.argv[1]).read_text())
    specs = record["images"]
    images = {key: load_rgb(Path(sys.argv[2]) / key, spec) for key, spec in specs.items()}
    result = {comp["name"]: compare(comp, images, specs) for comp in record["comparisons"]}
    print(json.dumps(result, indent=2))
