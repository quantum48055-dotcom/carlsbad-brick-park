"""Viewer display LUT (P2/P4 colour match). Samples Blender's own view transform (lighting.json
view_transform and view_look, exposure 0) on a log2-shaped RGB grid and writes it as an RGBA8 3D LUT the
three.js viewer applies as its tone mapper (web/tonemap.js), so viewer and Cycles previews share one
display transform. Grid axis value u in [0, 1] stands for linear sRGB 2 ** (log2_min + u * log2_span),
red fastest. Run with Blender's Python (pip bpy or `blender -b --python`).
Usage: python3 scripts/gen_view_lut.py [--check]"""
import json
import os
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_lighting():
    with open(os.path.join(ROOT, "data", "lighting.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def lut_axis(spec):
    u = np.linspace(0.0, 1.0, spec["size"])
    return 2.0 ** (spec["log2_min"] + u * spec["log2_span"])


def view_transform(rgb, view, tmp_png, look="None"):
    """Blender display-referred sRGB (0..1) for linear sRGB scene values, through the scene's view."""
    n = len(rgb)
    img = bpy.data.images.new("view_lut_in", n, 1, float_buffer=True, alpha=False)
    px = np.ones((1, n, 4), np.float32)
    px[0, :, :3] = rgb
    img.pixels.foreach_set(px.ravel())
    sc = bpy.context.scene
    sc.view_settings.view_transform = view
    sc.view_settings.look = look
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.display_settings.display_device = "sRGB"
    s = sc.render.image_settings
    s.file_format, s.color_mode, s.color_depth = "PNG", "RGB", "16"
    img.save_render(tmp_png, scene=sc)
    out = bpy.data.images.load(tmp_png)
    out.colorspace_settings.name = "Non-Color"
    a = np.empty(n * 4, np.float32)
    out.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    bpy.data.images.remove(out)
    os.remove(tmp_png)
    return a.reshape(-1, 4)[:, :3].astype(np.float64)


def lut_lookup(lut, spec, rgb):
    """Trilinear lookup, same maths as the viewer shader (for --check)."""
    n = spec["size"]
    u = np.clip((np.log2(np.maximum(rgb, 2.0 ** spec["log2_min"])) - spec["log2_min"]) / spec["log2_span"], 0, 1) * (n - 1)
    i0 = np.minimum(np.floor(u).astype(int), n - 2)
    f = u - i0
    acc = 0.0
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = (f[:, 0] if dr else 1 - f[:, 0]) * (f[:, 1] if dg else 1 - f[:, 1]) * (f[:, 2] if db else 1 - f[:, 2])
                acc = acc + w[:, None] * lut[i0[:, 2] + db, i0[:, 1] + dg, i0[:, 0] + dr]
    return acc


def main(check):
    lighting = load_lighting()
    spec = lighting["viewer_lut"]
    view, look = lighting.get("view_transform", "AgX"), lighting.get("view_look", "None")
    ax = lut_axis(spec)
    b, g, r = np.meshgrid(ax, ax, ax, indexing="ij")          # red fastest in memory
    grid = np.stack([r, g, b], -1).reshape(-1, 3)
    tmp = os.path.join(ROOT, "out", "view_lut_tmp.png")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    disp = view_transform(grid, view, tmp, look)
    q = np.clip(np.round(disp * 255.0), 0, 255).astype(np.uint8)
    rgba = np.concatenate([q, np.full((len(q), 1), 255, np.uint8)], 1)
    path = os.path.join(ROOT, "web", spec["file"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(rgba.tobytes())
    report = {"view": view, "look": look, "blender": bpy.app.version_string, "size": spec["size"], "bytes": rgba.nbytes}
    if check:  # LUT vs Blender on random scene values (2^-10 … 2^3)
        rng = np.random.default_rng(15)
        test = 2.0 ** rng.uniform(-10, 3, (6000, 3))
        ref = view_transform(test, view, tmp, look)
        lut = (q.astype(np.float64) / 255.0).reshape(spec["size"], spec["size"], spec["size"], 3)
        d = np.abs(lut_lookup(lut, spec, test) - ref) * 255.0
        report.update(mean_abs_255=round(float(d.mean()), 3), p99_255=round(float(np.percentile(d, 99)), 2),
                      max_255=round(float(d.max()), 2))
    print("[view_lut]", json.dumps(report))
    return report


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main("--check" in argv)
