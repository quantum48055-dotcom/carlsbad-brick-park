"""Viewer ↔ Cycles colour match on fixed regions (P2/P4). Compares a viewer screenshot with the Cycles
preview of the same camera: mean sRGB, dark-pixel share (luma < 60) and mean abs diff per region.
Usage: python3 eval/colour_match.py <viewer_dir> <cycles_dir> [out.json]"""
import json
import os
import sys

import numpy as np
from PIL import Image

REGIONS = [  # (name, image stem, x0, y0, x1, y1) in 640x360 pixels
    ("orange", "detail_orange", 240, 120, 400, 210),
    ("tower", "cam2", 240, 130, 410, 330),
    ("ocean", "cam1", 250, 15, 640, 55),   # Pacific band above the coast (loop 16)
]


# Cast-shadow rows (loop 17): lawn pixels the Cycles preview shows in shadow (dark green below the
# horizon band), compared at the same pixels in the viewer screenshot.
SHADOW_STEMS = ["cam2", "detail_orange", "detail_tower_mid"]


def shadow_mask(c):
    luma = c @ np.array([0.2126, 0.7152, 0.0722])
    rows = np.arange(c.shape[0])[:, None]
    return (luma < 85) & (rows > 200) & (c[..., 1] > c[..., 0] + 15)


def load(path):
    im = Image.open(path).convert("RGB")
    if im.size != (640, 360):
        im = im.resize((640, 360), Image.LANCZOS)
    return np.asarray(im, dtype=np.float64)


def stats(a):
    luma = a @ np.array([0.2126, 0.7152, 0.0722])
    return {"mean_rgb": [round(v, 1) for v in a.reshape(-1, 3).mean(0)], "dark_share": round(float((luma < 60).mean()), 3)}


def compare(viewer_dir, cycles_dir):
    out = {}
    for name, stem, x0, y0, x1, y1 in REGIONS:
        v = os.path.join(viewer_dir, "viewer_%s.png" % stem)
        c = os.path.join(cycles_dir, "%s.png" % stem)
        if not (os.path.exists(v) and os.path.exists(c)):
            continue
        va, ca = load(v)[y0:y1, x0:x1], load(c)[y0:y1, x0:x1]
        sv, sc = stats(va), stats(ca)
        out[name] = {"viewer": sv, "cycles": sc,
                     "mean_delta": [round(a - b, 1) for a, b in zip(sv["mean_rgb"], sc["mean_rgb"])],
                     "mean_abs_diff": round(float(np.abs(va - ca).mean()), 2)}
    for stem in SHADOW_STEMS:
        v = os.path.join(viewer_dir, "viewer_%s.png" % stem)
        c = os.path.join(cycles_dir, "%s.png" % stem)
        if not (os.path.exists(v) and os.path.exists(c)):
            continue
        va, ca = load(v), load(c)
        m = shadow_mask(ca)
        if m.sum() < 200:
            continue
        sv, sc = va[m].mean(0), ca[m].mean(0)
        out["shadow_" + stem] = {"pixels": int(m.sum()), "viewer": [round(x, 1) for x in sv], "cycles": [round(x, 1) for x in sc],
                                 "mean_delta": [round(a - b, 1) for a, b in zip(sv, sc)],
                                 "mean_abs_diff": round(float(np.abs(va[m] - ca[m]).mean()), 2)}
    return out


if __name__ == "__main__":
    res = compare(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    print(json.dumps(res))
