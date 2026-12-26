"""Cycles films (on board a coaster, a flight over the park, the rides from outside) and hero stills, from data/cinematic.json. The rides
run in every film (render/moving.py).

  python3 render/cinematic.py --what ride --outdir out/cinematic --size 640x360 --samples 12 --shard 0/2
  python3 render/cinematic.py --what stills --outdir out/cinematic --size 1920x1080 --samples 96
  python3 render/cinematic.py --encode ride --outdir out/cinematic --size 640x360
  python3 render/cinematic.py --what rides ...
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
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lawnstuds  # noqa: E402
import moving  # noqa: E402
import panos  # noqa: E402
import preview  # noqa: E402

ROOT = preview.ROOT
FILMS = ("ride", "flythrough", "rides")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "out", "park.blend"))
    ap.add_argument("--outdir", default=os.path.join(ROOT, "out", "cinematic"))
    ap.add_argument("--what", default="ride", choices=FILMS + ("stills",))
    ap.add_argument("--encode", default=None, choices=FILMS, help="only join finished frames into an MP4")
    ap.add_argument("--size", default="640x360")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--step", type=int, default=1, help="render every n-th frame (dry runs)")
    ap.add_argument("--device", default="CPU", choices=("CPU", "OPTIX", "CUDA"))
    return ap.parse_args(argv)


# ---------- on board: the seat the viewer gives you, second by second ----------

def ride_poses(spec, fps, fair):
    t0 = moving.crest_second(fair, spec["track"]) - spec["start_before_crest_s"]
    out = []
    for i in range(int(spec["seconds"] * fps)):
        eye, q = moving.seat(fair, spec["track"], t0 + i / fps)
        out.append((eye, q, spec["lens_mm"], t0 + i / fps))
    return out


# ---------- flight and outside views ----------

def ease(t):
    return t * t * (3 - 2 * t)


def cameras():
    return {c["id"]: c for c in preview.all_cameras()}


def look(eye, target):
    return (target - eye).to_track_quat("-Z", "Y")


def shot_poses(shots, fps, start_s):
    """One pose a frame. The rides run on from shot to shot; a shot with start_s sets their clock."""
    cams, poses, clock = cameras(), [], start_s
    for shot in shots:
        n, clock = int(round(shot["seconds"] * fps)), shot.get("start_s", clock)
        for i in range(n):
            u = i / max(1, n - 1)
            if "camera" in shot:
                c = cams[shot["camera"]]
                tgt, eye = Vector(c["target"]), Vector(c["location"])
                a = math.radians(shot["arc_deg"]) * (u - 0.5)
                d = eye - tgt
                here = tgt + Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z + shot["rise_m"] * u))
                poses.append((here, look(here, tgt), shot.get("lens_mm", c["lens_mm"]), clock + i / fps))
            else:
                e = ease(u)
                here = Vector(shot["from"]["location"]).lerp(Vector(shot["to"]["location"]), e)
                poses.append((here, look(here, Vector(shot["from"]["target"]).lerp(Vector(shot["to"]["target"]), e)), shot["lens_mm"], clock + i / fps))
        clock += shot["seconds"]
    return poses


# ---------- rendering ----------

def aim(cam, pose):
    cam.location, cam.rotation_mode, cam.rotation_quaternion, cam.data.lens = pose[0], "QUATERNION", pose[1], pose[2]


def open_scene(args, preset=None):
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene
    preview.setup_cycles(scene, args.samples, 0.0, "HIGH" if args.what == "stills" else "BALANCED")
    names = panos.use_device(scene, args.device)
    preview.setup_sky_and_sun(scene, preview.load_json("lighting.json"), preset)
    scene.render.resolution_x, scene.render.resolution_y = (int(v) for v in args.size.split("x"))
    scene.cycles.use_animated_seed = True
    scene.render.use_persistent_data = True               # only the camera and the rides move: keep the rest loaded between frames
    return scene, names


def render_frames(args, spec):
    fair = moving.load()
    poses = ride_poses(spec["ride"], spec["fps"], fair) if args.what == "ride" else shot_poses(spec[args.what], spec["fps"], spec["rides_start_s"])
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
    # real studs where the shots pass low over the lawn
    lawnstuds.add_studs([tuple(p[0]) for p in poses[::24] if p[0].z < 130.0], 30.0)
    t, done = time.time(), []
    for i in todo:
        aim(cam, poses[i])
        moving.set_second(fair, poses[i][3])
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
