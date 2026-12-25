"""Cycles coaster ride-along, park flythrough and hero stills (P6), from data/cinematic.json on the shared splines.

  python3 render/cinematic.py --what ride --outdir out/cinematic --size 640x360 --samples 12 --shard 0/2
  python3 render/cinematic.py --what stills --outdir out/cinematic --size 1920x1080 --samples 96
  python3 render/cinematic.py --encode ride --outdir out/cinematic --size 640x360
  blender -b out/park.blend --python render/cinematic.py -- --what flythrough --device OPTIX --size 1920x1080 --samples 128 ...

Frames are written one file each and skipped when they exist, so a stopped render goes on where it was; --shard i/n
splits the frames over processes. Functions only."""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lawnstuds  # noqa: E402
import panos  # noqa: E402
import preview  # noqa: E402

ROOT = preview.ROOT
G = 9.81


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "out", "park.blend"))
    ap.add_argument("--outdir", default=os.path.join(ROOT, "out", "cinematic"))
    ap.add_argument("--what", default="ride", choices=("ride", "flythrough", "stills"))
    ap.add_argument("--encode", default=None, choices=("ride", "flythrough"), help="only join finished frames into an MP4")
    ap.add_argument("--size", default="640x360")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--step", type=int, default=1, help="render every n-th frame (dry runs)")
    ap.add_argument("--device", default="CPU", choices=("CPU", "OPTIX", "CUDA"))
    return ap.parse_args(argv)


# ---------- ride-along: the viewer's speed model (web/ride.js) on the built rail heights ----------

def ride_track(coaster, rail_z, eye):
    """Closed track as points 1 m or less apart (Catmull-Rom through the control points), eye height added."""
    pts = [Vector((p[0], p[1], z + eye)) for p, z in zip(coaster["points"], rail_z)]
    n, line = len(pts), []
    for i in range(n):
        a, b, c, d = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        m = max(1, int(math.ceil((c - b).length)))
        for k in range(m):
            t = k / m
            line.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    cum = [0.0]
    for i in range(1, len(line) + 1):
        cum.append(cum[-1] + (line[i % len(line)] - line[i - 1]).length)
    return line, cum


def at(line, cum, s):
    s, lo, hi = s % cum[-1], 0, len(cum) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if cum[mid] <= s else (lo, mid)
    f = (s - cum[lo]) / ((cum[hi] - cum[lo]) or 1.0)
    return line[lo % len(line)].lerp(line[hi % len(line)], f)


def ride_poses(spec, fps):
    splines = preview.load_json("splines.json")
    with open(os.path.join(ROOT, "web", "data", "ride_rails.json"), encoding="utf-8") as f:
        rails = json.load(f)["rail_z"]
    coaster = next(c for c in splines["coasters"] if c["id"] == spec["coaster"])
    line, cum = ride_track(coaster, rails[coaster["id"]], spec["eye_m"])
    peak = max(range(len(line)), key=lambda i: line[i].z)
    s, v_lift, mu, poses, look, roll = cum[peak] - spec["start_before_peak_m"], 3.0, 0.018, [], None, 0.0
    for _ in range(int(spec["seconds"] * fps)):
        here, ahead = at(line, cum, s), at(line, cum, s + spec["look_ahead_m"]) - Vector((0.0, 0.0, 1.0))
        run = s - cum[peak]
        v = v_lift if run <= 0 else max(4.0, math.sqrt(max(0.0, v_lift ** 2 + 2 * G * (line[peak].z - here.z) - 2 * mu * G * run)))
        look = ahead if look is None else look.lerp(ahead, min(1.0, 6.0 / fps))
        a, b = at(line, cum, s) - at(line, cum, s - 4.0), at(line, cum, s + 4.0) - at(line, cum, s)
        turn = math.atan2(a.x * b.y - a.y * b.x, a.x * b.x + a.y * b.y)
        lean = max(-0.12, min(0.12, 0.4 * math.atan(v * v * turn / 4.0 / G)))
        roll += (lean - roll) * min(1.0, 3.0 / fps)
        poses.append((here, look.copy(), spec["lens_mm"], roll))
        s += v / fps
    return poses


def ride_car(cam, colour):
    """The front of a plain car round the eye, parented to the camera (same boxes as web/ride.js makeRideCar)."""
    def material(name, col):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*preview.hex_lin(col), 1.0)
        b.inputs["Roughness"].default_value = 0.25
        return m
    body, trim, top = material("ride_body", colour), material("ride_trim", "#1B2A34"), -0.82
    boxes = [((1.5, 0.75, 1.1), (0, top - 0.375, -2.35), body), ((1.42, 0.06, 0.08), (0, top + 0.02, -1.82), trim),
             ((1.1, 0.07, 0.07), (0, top + 0.38, -1.15), trim)]
    for s in (-1, 1):
        boxes += [((0.1, 0.75, 2.9), (s * 0.7, top - 0.375, -0.95), body), ((0.12, 0.05, 2.9), (s * 0.7, top + 0.02, -0.95), trim),
                  ((0.06, 0.42, 0.06), (s * 0.52, top + 0.17, -1.15), trim)]
    for k, ((w, h, d), loc, mat) in enumerate(boxes):
        me = bpy.data.meshes.new("ride_part_%d" % k)
        v = [(x * w / 2, y * h / 2, z * d / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        ob.location, ob.parent = loc, cam
        bevel = ob.modifiers.new("bevel", "BEVEL")
        bevel.width, bevel.segments = 0.015, 2
        bpy.context.scene.collection.objects.link(ob)


# ---------- flythrough ----------

def ease(t):
    return t * t * (3 - 2 * t)


def cameras():
    layout = preview.load_json("layout.json")
    return {c["id"]: c for c in layout["preview_cameras"] + layout["detail_cameras"]}


def fly_poses(shots, fps):
    cams, poses = cameras(), []
    for shot in shots:
        n = int(round(shot["seconds"] * fps))
        for i in range(n):
            u = i / max(1, n - 1)
            if "camera" in shot:
                c = cams[shot["camera"]]
                tgt, eye = Vector(c["target"]), Vector(c["location"])
                a = math.radians(shot["arc_deg"]) * (u - 0.5)
                d = eye - tgt
                here = tgt + Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z + shot["rise_m"] * u))
                poses.append((here, tgt, c["lens_mm"], 0.0))
            else:
                e = ease(u)
                poses.append((Vector(shot["from"]["location"]).lerp(Vector(shot["to"]["location"]), e),
                              Vector(shot["from"]["target"]).lerp(Vector(shot["to"]["target"]), e), shot["lens_mm"], 0.0))
    return poses


# ---------- rendering ----------

def aim(cam, pose):
    eye, look, lens, roll = pose
    cam.location = eye
    q = (look - eye).to_track_quat("-Z", "Y")
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = q @ Quaternion((0.0, 0.0, 1.0), roll)
    cam.data.lens = lens


def open_scene(args, preset=None):
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene
    preview.setup_cycles(scene, args.samples, 0.0, "HIGH" if args.what == "stills" else "BALANCED")
    names = panos.use_device(scene, args.device)
    preview.setup_sky_and_sun(scene, preview.load_json("lighting.json"), preset)
    scene.render.resolution_x, scene.render.resolution_y = (int(v) for v in args.size.split("x"))
    scene.cycles.use_animated_seed = True
    scene.render.use_persistent_data = True               # only the camera moves: keep the scene loaded between frames
    return scene, names


def render_frames(args, spec):
    poses = ride_poses(spec["ride"], spec["fps"]) if args.what == "ride" else fly_poses(spec["flythrough"], spec["fps"])
    shard, of = (int(v) for v in args.shard.split("/"))
    out = os.path.join(args.outdir, args.what)
    os.makedirs(out, exist_ok=True)
    todo = [i for i in range(0, len(poses), args.step) if (i // args.step) % of == shard and not os.path.exists(os.path.join(out, "%05d.png" % i))]
    print("[cinematic] %s: %d frames, %d to render in shard %s" % (args.what, len(poses), len(todo), args.shard), flush=True)
    if not todo:
        return []
    scene, _ = open_scene(args)
    cam = preview.make_camera(scene, {"id": "cine", "lens_mm": 18, "location": (0, 0, 0), "target": (0, 1, 0)})
    scene.camera = cam
    if args.what == "ride":
        c = next(c for c in preview.load_json("splines.json")["coasters"] if c["id"] == spec["ride"]["coaster"])
        ride_car(cam, preview.load_json("palette.json")["colors"][c.get("colors", {}).get("car", "yellow")])
    else:                                                # real studs where the shots pass low over the lawn
        lawnstuds.add_studs([tuple(p[0]) for p in poses[::24] if p[0].z < 130.0], 30.0)
    t, done = time.time(), []
    for i in todo:
        aim(cam, poses[i])
        path = os.path.join(out, "%05d.png" % i)
        scene.render.filepath = path + ".part.png"
        scene.frame_set(i + 1)
        bpy.ops.render.render(write_still=True)
        preview.strip_profile(scene.render.filepath)
        os.replace(scene.render.filepath, path)
        done.append(path)
        if len(done) % 20 == 0:
            print("[cinematic] %s %d/%d, %.1f s a frame" % (args.what, len(done), len(todo), (time.time() - t) / len(done)), flush=True)
    return done


def still_camera(cams, still):
    """A detail camera, optionally moved back along its view (pull), raised (up_m) and aimed higher or lower (aim_m), or its own pose."""
    c = dict(cams[still["camera"]]) if "camera" in still else {"id": still["id"], **still["pose"]}
    eye, tgt = Vector(c["location"]), Vector(c["target"])
    eye = tgt + (eye - tgt) * still.get("pull", 1.0) + Vector((0.0, 0.0, still.get("up_m", 0.0)))
    return {**c, "location": tuple(eye), "target": tuple(tgt + Vector((0.0, 0.0, still.get("aim_m", 0.0)))), "lens_mm": still.get("lens_mm", c["lens_mm"])}


def render_stills(args, spec):
    cams, done = cameras(), []
    os.makedirs(args.outdir, exist_ok=True)
    for still in spec["stills"]:
        path = os.path.join(args.outdir, still["id"] + ".png")
        if os.path.exists(path):
            continue
        scene, _ = open_scene(args, still.get("preset"))
        scene.camera = preview.make_camera(scene, still_camera(cams, still))
        lawnstuds.add_studs([tuple(scene.camera.location)])
        scene.render.filepath = path + ".part.png"
        t = time.time()
        bpy.ops.render.render(write_still=True)
        preview.strip_profile(scene.render.filepath)
        os.replace(scene.render.filepath, path)
        print("[cinematic] %s %s %.1fs" % (still["id"], args.size, time.time() - t), flush=True)
        done.append(path)
    return done


def encode(args, spec):
    """Join the finished frames with ffmpeg (H.264, plays in every browser)."""
    src, dst = os.path.join(args.outdir, args.encode, "%05d.png"), os.path.join(args.outdir, args.encode + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(spec["fps"]), "-i", src, "-c:v", "libx264", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst], check=True)
    print("[cinematic] wrote", dst)
    return [dst]


def render_cinematic(args):
    with open(os.path.join(ROOT, "data", "cinematic.json"), encoding="utf-8") as f:
        spec = json.load(f)
    if args.encode:
        return encode(args, spec)
    return render_stills(args, spec) if args.what == "stills" else render_frames(args, spec)


if __name__ == "__main__":
    render_cinematic(parse_args())
