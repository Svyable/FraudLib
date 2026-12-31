"""Offline Figure 2F comparison for evidence/PMC11803397.

Inputs must match the reviewed receipt (SHA-256 checked). Usage:
    python check.py receipt.json INPUT
Prints one JSON object per rendering with fixed-window Pearson r,
uniform-window SSIM, equal-pixel fraction, a translation-searched r,
and fine-structure (high-pass / gradient / signal-mask) correlations.
Descriptive computation only; no calibrated probability is produced.
"""
import hashlib
import itertools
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
    def box1d(v, axis):
        pad = k // 2
        widths = [(0, 0)] * v.ndim
        widths[axis] = (pad, pad)
        p = np.pad(v, widths, mode="reflect")
        c = np.cumsum(p, axis=axis)
        zshape = list(c.shape)
        zshape[axis] = 1
        c = np.concatenate([np.zeros(zshape), c], axis=axis)
        hi = [slice(None)] * v.ndim
        lo = [slice(None)] * v.ndim
        hi[axis] = slice(k, k + v.shape[axis])
        lo[axis] = slice(0, v.shape[axis])
        return (c[tuple(hi)] - c[tuple(lo)]) / k
    return box1d(box1d(a, 0), 1)


def best_shift_r(a, b, s=6):
    best = (-2.0, 0, 0)
    h, w = a.shape
    core = a[s:h - s, s:w - s]
    for dy in range(-s, s + 1):
        for dx in range(-s, s + 1):
            r = pearson(core, b[s + dy:h - s + dy, s + dx:w - s + dx])
            if r > best[0]:
                best = (r, dx, dy)
    return best


def compare(a, b):
    if a.shape != b.shape or not a.size or not a.std() or not b.std():
        raise ValueError("need two equally sized, nonconstant regions")
    mask = (a < 200) | (b < 200)
    gy_a, gx_a = np.gradient(a)
    gy_b, gx_b = np.gradient(b)
    bs = best_shift_r(a, b)
    return dict(
        pearson_r=round(pearson(a, b), 6),
        ssim=round(ssim(a, b), 6),
        equal_fraction=round(float((a == b).mean()), 4),
        best_shift_r=round(bs[0], 6),
        best_shift=[bs[1], bs[2]],
        highpass_r=round(pearson(a - box_blur(a), b - box_blur(b)), 6),
        gradient_r=round(pearson(np.hypot(gx_a, gy_a), np.hypot(gx_b, gy_b)), 6),
        signal_mask_r=round(pearson(a[mask], b[mask]), 6) if mask.sum() > 100 else None,
        pixels=int(a.size),
    )


def windows(spec, key):
    img_spec = spec["images"][key]
    return img_spec["windows"]


def audit(path, spec):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("unreviewed version, preserve separately and inspect layout")
    from io import BytesIO
    with Image.open(BytesIO(data)) as image:
        x = np.asarray(image.convert("L")).astype(np.float64)
    out = {}
    win = spec["windows"]
    areas = {name: x[y0:y1, x0:x1] for name, (x0, x1, y0, y1) in win.items()}
    for a, b in spec["pairs"]:
        out[f"{a} vs {b}"] = compare(areas[a], areas[b])
    if "lane_pair" not in spec:
        return out
    # lane thirds of the two ubiquitin panels
    lm, lb = areas[spec["lane_pair"][0]], areas[spec["lane_pair"][1]]
    w = lm.shape[1]
    for i in range(3):
        x0 = i * w // 3
        x1 = (i + 1) * w // 3 if i < 2 else w
        out[f"ubiq lane {i + 1}"] = compare(lm[:, x0:x1], lb[:, x0:x1])
    return out


def load_gray(path, spec):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("unreviewed version, preserve separately and inspect layout")
    from io import BytesIO
    with Image.open(BytesIO(data)) as image:
        return np.asarray(image.convert("L")).astype(np.float64)


if __name__ == "__main__":
    record = json.loads(Path(sys.argv[1]).read_text())
    result = {key: audit(Path(sys.argv[2]) / key, spec)
              for key, spec in record["images"].items()}
    for cross in record.get("cross_pairs", []):
        sa, sb = record["images"][cross["a_image"]], record["images"][cross["b_image"]]
        xa = load_gray(Path(sys.argv[2]) / cross["a_image"], sa)
        xb = load_gray(Path(sys.argv[2]) / cross["b_image"], sb)
        wa = sa["windows"][cross["a_window"]]
        wb = sb["windows"][cross["b_window"]]
        a = xa[wa[2]:wa[3], wa[0]:wa[1]]
        b = xb[wb[2]:wb[3], wb[0]:wb[1]]
        if a.shape != b.shape:  # documented resize of the second window (bilinear)
            b = np.asarray(Image.fromarray(b.astype(np.uint8)).resize(
                (a.shape[1], a.shape[0]), Image.BILINEAR)).astype(np.float64)
        result.setdefault("cross", {})[cross["name"]] = compare(a, b)
    print(json.dumps(result, indent=2))
