"""Cycles 360-degree equirectangular panorama per zone viewpoint (P6), from data/panos.json.

  python3 render/panos.py --blend out/park.blend --outdir web/assets/panos --width 3072 --samples 32
  blender -b out/park.blend --python render/panos.py -- --outdir ... --device OPTIX --width 8192 --samples 256

Resumable: a panorama whose file exists is skipped (--force renders it again). The picture centre faces the zone's
view target; the viewer reads that heading from data/panos.json. Functions only."""
import argparse
import json
import math
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lawnstuds  # noqa: E402
import preview  # noqa: E402

ROOT = preview.ROOT


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "out", "park.blend"))
    ap.add_argument("--outdir", default=os.path.join(ROOT, "web", "assets", "panos"))
    ap.add_argument("--width", type=int, default=3072)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--quality", type=int, default=82, help="WebP quality")
    ap.add_argument("--zones", default=None, help="comma-separated zone ids (default: all)")
    ap.add_argument("--preset", default=None)
    ap.add_argument("--device", default="CPU", choices=("CPU", "OPTIX", "CUDA"))
    ap.add_argument("--force", action="store_true")
    return ap.parse_args(argv)


def use_device(scene, device):
    """CPU, or every GPU of the wanted type (Colab L4: OPTIX). Returns the device names in use."""
    if device == "CPU":
        scene.cycles.device = "CPU"
        return ["CPU"]
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = device
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == device
    names = [d.name for d in prefs.devices if d.use]
    if not names:
        raise RuntimeError("no %s device found" % device)
    scene.cycles.device = "GPU"
    return names


def strip_webp_profile(path):
    """Drop the colour profile Blender writes into WebP files (see preview.strip_profile): the pixels are display sRGB."""
    with open(path, "rb") as f:
        d = f.read()
    out, i = [], 12
    while i + 8 <= len(d):
        tag, n = d[i:i + 4], int.from_bytes(d[i + 4:i + 8], "little")
        body = d[i + 8:i + 8 + n + (n & 1)]
        if tag == b"VP8X":
            body = bytes([body[0] & ~0x2C]) + body[1:]                # flags: no ICC, EXIF or XMP chunk any more
        if tag not in (b"ICCP", b"EXIF", b"XMP "):
            out.append(tag + n.to_bytes(4, "little") + body)
        i += 8 + n + (n & 1)
    data = b"WEBP" + b"".join(out)
    with open(path, "wb") as f:
        f.write(b"RIFF" + len(data).to_bytes(4, "little") + data)


def ground_at(x, y):
    """Height of the built ground or path under (x, y): first hit of a ray from above that is not planting or a figure."""
    deps = bpy.context.evaluated_depsgraph_get()
    z = 400.0
    for _ in range(40):
        ok, loc, _n, _i, ob, _m = bpy.context.scene.ray_cast(deps, (x, y, z), (0.0, 0.0, -1.0))
        if not ok:
            return 0.0
        if ob.name.startswith(("terrain", "paths", "zone", "site")):
            return loc.z
        z = loc.z - 0.01
    return z


def pano_camera(scene, spec):
    data = bpy.data.cameras.new("pano")
    data.type = "PANO"
    owner = data if hasattr(data, "panorama_type") else data.cycles      # moved from Cycles to the camera in Blender 5
    owner.panorama_type = "EQUIRECTANGULAR"
    data.clip_start, data.clip_end = 0.05, 80000.0
    cam = bpy.data.objects.new("pano", data)
    scene.collection.objects.link(cam)
    (x, y), look = spec["eye"], spec["look"]
    cam.location = (x, y, ground_at(x, y) + spec["height_m"])
    cam.rotation_euler = (math.pi / 2.0, 0.0, math.atan2(look[1] - y, look[0] - x) - math.pi / 2.0)
    return cam


def render_panos(args):
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene
    preview.setup_cycles(scene, args.samples, 0.0, "HIGH")
    names = use_device(scene, args.device)
    preview.setup_sky_and_sun(scene, preview.load_json("lighting.json"), args.preset)
    r = scene.render
    r.resolution_x, r.resolution_y = args.width, args.width // 2
    r.image_settings.file_format = "WEBP"
    r.image_settings.quality = args.quality
    os.makedirs(args.outdir, exist_ok=True)
    only, written = set(args.zones.split(",")) if args.zones else None, []
    for zid, spec in preview.load_json("panos.json")["zones"].items():
        path = os.path.join(args.outdir, "%s.webp" % zid)
        if (only and zid not in only) or (os.path.exists(path) and not args.force):
            continue
        t = time.time()
        scene.camera = pano_camera(scene, spec)
        r.filepath = path + ".part.webp"                   # a stopped render never leaves a half-written panorama behind
        studs = lawnstuds.add_studs([tuple(scene.camera.location)])
        bpy.ops.render.render(write_still=True)
        lawnstuds.remove(studs)
        strip_webp_profile(r.filepath)
        os.replace(r.filepath, path)
        written.append(path)
        print("[panos] %s %dx%d %.1fs on %s" % (zid, args.width, args.width // 2, time.time() - t, ", ".join(names)), flush=True)
    return written


if __name__ == "__main__":
    render_panos(parse_args())
