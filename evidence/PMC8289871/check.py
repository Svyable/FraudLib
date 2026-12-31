"""Offline panel comparison for evidence/PMC8289871.

Inputs must match the reviewed receipt (SHA-256 checked). Usage:
    python check.py receipt.json INPUT
Prints one JSON object per recorded pair with, on the recorded window of
panel A's photo interior: Pearson r, uniform-window SSIM, high-pass r
(image minus Gaussian blur, sigma = 2), gradient-magnitude r, equal-pixel
fraction and overlap size, after warping panel B's interior into A's frame
with the warp stored in the receipt.

The warps were produced by the intake analysis (SIFT partial-affine
estimate followed by a Pearson-maximizing grid refinement over scale,
rotation and translation); this script recomputes the reported metrics
from those fixed warps with NumPy/Pillow only. Descriptive computation
only; no calibrated probability is produced.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pearson(a, b):
    a = a.ravel().astype(np.float64)
    b = b.ravel().astype(np.float64)
    a = a - a.mean()
    b = b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    if not d:
        raise ValueError("constant region")
    return float((a * b).sum() / d)


def ssim_masked(a, b, sel, win=7):
    from numpy.lib.stride_tricks import sliding_window_view
    ys, xs = np.where(sel)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    m = sel[y0:y1, x0:x1]
    aa = a[y0:y1, x0:x1].astype(np.float64)
    bb = b[y0:y1, x0:x1].astype(np.float64)
    mim = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(win))
    mi = np.asarray(mim) > 0
    if mi.sum() < 500:
        return float("nan")
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    pa = np.pad(aa, win // 2, mode="reflect")
    pb = np.pad(bb, win // 2, mode="reflect")
    wa = sliding_window_view(pa, (win, win))
    wb = sliding_window_view(pb, (win, win))
    mua, mub = wa.mean(axis=(-1, -2)), wb.mean(axis=(-1, -2))
    va, vb = wa.var(axis=(-1, -2)), wb.var(axis=(-1, -2))
    cov = ((wa - mua[..., None, None]) * (wb - mub[..., None, None])).mean(axis=(-1, -2))
    smap = ((2 * mua * mub + C1) * (2 * cov + C2)) / ((mua ** 2 + mub ** 2 + C1) * (va + vb + C2))
    return float(smap[mi].mean())


def gaussian_blur(a, sigma=2.0):
    radius = int(np.ceil(3 * sigma))
    x = np.arange(-radius, radius + 1)
    k = np.exp(-(x ** 2) / (2 * sigma ** 2))
    k = k / k.sum()
    p = np.pad(a, ((0, 0), (radius, radius)), mode="reflect")
    tmp = np.stack([np.convolve(row, k, mode="valid") for row in p])
    p2 = np.pad(tmp, ((radius, radius), (0, 0)), mode="reflect")
    return np.stack([np.convolve(col, k, mode="valid") for col in p2.T]).T


def gradient_mag(a):
    p = np.pad(a, 1, mode="reflect")
    gx = (-p[:-2, :-2] + p[:-2, 2:] - 2 * p[1:-1, :-2] + 2 * p[1:-1, 2:]
          - p[2:, :-2] + p[2:, 2:])
    gy = (-p[:-2, :-2] - 2 * p[:-2, 1:-1] - p[:-2, 2:]
          + p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:])
    return np.hypot(gx, gy)


def affine_inverse(W):
    (a, b, tx), (c, d, ty) = W
    det = a * d - b * c
    ia, ib, ic, id_ = d / det, -b / det, -c / det, a / det
    return np.array([[ia, ib, -(ia * tx + ib * ty)],
                     [ic, id_, -(ic * tx + id_ * ty)]])


def warp_sample(img, W, out_shape):
    """Reproduce cv2.warpAffine(img, W, (w, h)) sampling (bilinear).

    cv2 samples dst(x, y) = src(S (x, y)) with S = affine_inverse(W).
    Returns the sampled float image and the in-frame mask.
    """
    S = affine_inverse(np.asarray(W, dtype=np.float64))
    h, w = out_shape
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    sx = S[0, 0] * xs + S[0, 1] * ys + S[0, 2]
    sy = S[1, 0] * xs + S[1, 1] * ys + S[1, 2]
    ih, iw = img.shape
    valid = (sx >= 0) & (sx <= iw - 1) & (sy >= 0) & (sy <= ih - 1)
    x0 = np.clip(np.floor(sx).astype(int), 0, iw - 2)
    y0 = np.clip(np.floor(sy).astype(int), 0, ih - 2)
    fx = np.clip(sx - x0, 0, 1)
    fy = np.clip(sy - y0, 0, 1)
    f = img.astype(np.float64)
    out = ((1 - fx) * (1 - fy) * f[y0, x0] + fx * (1 - fy) * f[y0, x0 + 1]
           + (1 - fx) * fy * f[y0 + 1, x0] + fx * fy * f[y0 + 1, x0 + 1])
    return out, valid


def trim(img):
    """Photo interior: drop border rows/cols that are >92% white."""
    white = img > 248
    rows = np.where(white.mean(axis=1) <= 0.92)[0]
    cols = np.where(white.mean(axis=0) <= 0.92)[0]
    if len(rows) < 60 or len(cols) < 60:
        return img, (0, 0)
    return img[rows.min():rows.max() + 1, cols.min():cols.max() + 1], (int(cols.min()), int(rows.min()))


def erode9(sel):
    im = Image.fromarray((sel * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9))
    return np.asarray(im) > 0


def battery(A, Bw, valid, window):
    x0, y0, x1, y1 = window
    sel = np.zeros(A.shape, bool)
    sel[y0:y1, x0:x1] = valid[y0:y1, x0:x1]
    sel = erode9(sel)
    if sel.sum() < 2000:
        raise ValueError("overlap too small")
    a = A.astype(np.float64)
    hp_a = a - gaussian_blur(a)
    hp_b = Bw - gaussian_blur(Bw)
    ga = gradient_mag(a)
    gb = gradient_mag(Bw)
    return {
        "overlap_px": int(sel.sum()),
        "pearson_r": round(pearson(A[sel], Bw[sel]), 6),
        "ssim": round(ssim_masked(a, Bw, sel), 6),
        "highpass_r": round(pearson(hp_a[sel], hp_b[sel]), 6),
        "gradient_r": round(pearson(ga[sel], gb[sel]), 6),
        "equal_fraction": round(float((A[sel] == np.rint(Bw[sel])).mean()), 4),
    }


def main():
    receipt = json.loads(Path(sys.argv[1]).read_text())
    root = Path(sys.argv[2])
    interiors = {}
    meta = {}
    for fname, spec in receipt["images"].items():
        path = root / fname
        digest = sha256(path)
        if digest != spec["sha256"]:
            raise SystemExit(f"sha256 mismatch for {fname}: {digest}")
        img = np.asarray(Image.open(path).convert("L"))
        if list(img.shape[::-1]) != spec["size"]:
            raise SystemExit(f"size mismatch for {fname}: {img.shape}")
        for tname, tspec in spec.get("tiles", {}).items():
            x, y, w, h = tspec["bbox"]
            tile = img[y:y + h, x:x + w]
            inter, off = trim(tile)
            interiors[tname] = inter
            meta[tname] = {"interior_offset_in_tile": list(off),
                           "interior_shape": list(inter.shape)}
    for pair in receipt["pairs"]:
        A = interiors[pair["a"]]
        B = interiors[pair["b"]]
        Bw, valid = warp_sample(B, pair["warp_B_to_A"], A.shape)
        res = battery(A, Bw, valid, pair["window_A"])
        print(json.dumps({
            "pair": [pair["a"], pair["b"]],
            "group": pair["group"],
            "panels": [pair["panel_a"], pair["panel_b"]],
            "sift_inliers": pair["sift_inliers"],
            "warp_scale": pair["warp_scale"],
            "warp_angle_deg": pair["warp_angle_deg"],
            "window_A": pair["window_A"],
            **res,
        }, sort_keys=True))
    # cross-paper control: fixed identity alignment at 300x300
    cp = receipt["cross_paper_control"]
    A = interiors[cp["a"]]
    path = root / cp["image"]
    if sha256(path) != cp["sha256"]:
        raise SystemExit("sha256 mismatch for cross-paper control image")
    ext = np.asarray(Image.open(path).convert("L"))
    x0, y0, x1, y1 = cp["window"]
    crop = ext[y0:y1, x0:x1]
    A3 = np.asarray(Image.fromarray(A).resize((300, 300), Image.BILINEAR))
    B3 = np.asarray(Image.fromarray(crop).resize((300, 300), Image.BILINEAR))
    sel = np.zeros(A3.shape, bool)
    sel[4:-4, 4:-4] = True
    a = A3.astype(np.float64)
    hp_a = a - gaussian_blur(a)
    hp_b = B3.astype(np.float64) - gaussian_blur(B3.astype(np.float64))
    print(json.dumps({
        "pair": [cp["a"], "external:Bao2025-Fig2F-ubiq-MycCaP"],
        "group": "control-cross-paper",
        "panels": [cp["panel_a"], "Cancer Discovery 2025, Fig 2F (different article)"],
        "sift_inliers": 0,
        "warp_scale": None,
        "warp_angle_deg": None,
        "window_A": [0, 0, 300, 300],
        "overlap_px": int(sel.sum()),
        "pearson_r": round(pearson(A3[sel], B3[sel]), 6),
        "ssim": round(ssim_masked(a, B3.astype(np.float64), sel), 6),
        "highpass_r": round(pearson(hp_a[sel], hp_b[sel]), 6),
        "gradient_r": round(pearson(gradient_mag(a)[sel], gradient_mag(B3.astype(np.float64))[sel]), 6),
        "equal_fraction": round(float((A3[sel] == B3[sel]).mean()), 4),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
