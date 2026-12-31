"""Offline Figure 2a / Figure 6c panel comparison for evidence/PMC5870584.

Inputs must match the reviewed receipt (SHA-256 checked). Usage:
    python check.py receipt.json INPUT
INPUT holds fig2.jpg and fig6.jpg (the publisher PDF's embedded page-5 and
page-10 images, extracted without resampling) and bao_fig2.jpg (the PMC
rendering of Figure 2 of PMC11803397, the cross-paper control canvas).

For every comparison frozen in the receipt, the panel's signal channel
(the colour channel with the highest mean intensity in the crop) is
rotated by a multiple of 90 degrees, resampled by the recorded scale with
Pillow LANCZOS, placed at the recorded location in the source photo's
signal channel, and scored with Pearson r, uniform-window SSIM (7x7),
equal-pixel fraction, high-pass and gradient correlations, and the source
region's standard deviation (a near-zero value marks a near-empty region,
where correlation coefficients are not evidence of a match).
Prints one JSON object; it must equal comparisons.json.
Descriptive computation only; no calibrated probability is produced.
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
        return 0.0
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


def gradient_mag(a):
    gy, gx = np.gradient(a)
    return np.hypot(gx, gy)


def signal_channel(rgb):
    ch = int(np.argmax(rgb.reshape(-1, 3).mean(axis=0)))
    return rgb[:, :, ch], "RGB"[ch]


def crop(img, box):
    return img[box[1]:box[3] + 1, box[0]:box[2] + 1]


def build_template(panel_sig, angle_cw, scale):
    k = ((360 - angle_cw) // 90) % 4
    t = np.rot90(panel_sig, k)
    h, w = t.shape
    pil = Image.fromarray(np.clip(t, 0, 255).astype(np.uint8))
    pil = pil.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    return np.asarray(pil).astype(np.float64)


def main():
    receipt = json.loads(Path(sys.argv[1]).read_text())
    root = Path(sys.argv[2])
    images = {}
    for name, spec in receipt["images"].items():
        data = (root / name).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != spec["sha256"]:
            raise SystemExit(f"sha256 mismatch for {name}: {digest}")
        images[name] = np.asarray(Image.open(root / name).convert("RGB")).astype(np.float64)
    out = {}
    for comp in receipt["comparisons"]:
        pimg = images[comp["panel_image"]]
        simg = images[comp["source_image"]]
        panel, pch = signal_channel(crop(pimg, receipt["images"][comp["panel_image"]]["windows"][comp["panel"]]))
        source, sch = signal_channel(crop(simg, receipt["images"][comp["source_image"]]["windows"][comp["source"]]))
        tmpl = build_template(panel, comp["angle_cw_deg"], comp["scale_panel_to_source"])
        x, y = comp["loc_xy"]
        region = source[y:y + tmpl.shape[0], x:x + tmpl.shape[1]]
        if region.shape != tmpl.shape:
            raise SystemExit(f"region shape mismatch in {comp['name']}")
        out[comp["name"]] = {
            "panel_channel": pch,
            "source_channel": sch,
            "pearson_r": round(pearson(tmpl, region), 6),
            "ssim": round(ssim(tmpl, region), 6),
            "equal_fraction": round(float((np.clip(tmpl, 0, 255).astype(np.uint8)
                                           == np.clip(region, 0, 255).astype(np.uint8)).mean()), 4),
            "highpass_r": round(pearson(tmpl - box_blur(tmpl), region - box_blur(region)), 6),
            "gradient_r": round(pearson(gradient_mag(tmpl), gradient_mag(region)), 6),
            "region_std": round(float(region.std()), 1),
            "template_std": round(float(tmpl.std()), 1),
            "pixels": int(tmpl.size),
        }
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
