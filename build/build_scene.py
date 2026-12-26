"""Headless park build. Single source of truth for the scene.

Run either way (Blender 5.2 Windows, 5.3 Colab, or pip bpy here):
  blender -b --python build/build_scene.py -- --out out/park_raw.glb [--blend out/park.blend]
  python3 build/build_scene.py --out out/park_raw.glb
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import common  # noqa: E402
import materials  # noqa: E402
import terrain  # noqa: E402
import paths  # noqa: E402
import site_outline  # noqa: E402
import zones  # noqa: E402
import massing  # noqa: E402
import brickify  # noqa: E402
import sculptures  # noqa: E402
import rides  # noqa: E402
import fair  # noqa: E402
import flora  # noqa: E402
import scatter  # noqa: E402
import farlod  # noqa: E402
import people  # noqa: E402
import bake  # noqa: E402
import export  # noqa: E402
import render_mesh  # noqa: E402


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(common.ROOT, "out", "park_raw.glb"))
    ap.add_argument("--blend", default=os.path.join(common.ROOT, "out", "park.blend"))
    ap.add_argument("--metrics", default=os.path.join(common.ROOT, "out", "build_metrics.json"))
    return ap.parse_args(argv)


def build_steps():
    return [
        ("terrain", terrain.build_terrain),
        ("ocean", terrain.build_ocean),
        ("water", terrain.build_water),
        ("site", site_outline.build_site),
        ("paths", paths.build_paths),
        ("zones", zones.build_zones),
        ("massing", massing.build_massing),
        ("brickify", brickify.build_brickify),
        ("sculptures", sculptures.build_sculptures),
        ("rides", rides.build_rides),
        ("fair", fair.build_fair),
        ("flora", flora.build_flora),
        ("scatter", scatter.build_scatter),
        ("farlod", farlod.build_far_lod),
        ("people", people.build_people),
        ("bake", bake.build_bake),
    ]


def run_build(args):
    t0 = time.time()
    data = common.load_all_data()
    common.reset_scene()
    step_report = {}
    for name, fn in build_steps():
        t = time.time()
        res = fn(data)
        res["seconds"] = round(time.time() - t, 3)
        step_report[name] = res
    tris = export.scene_triangle_count()
    glb_bytes = export.export_glb(args.out)
    materials.render_only_nodes(data)
    render_mesh.merge_bricks()
    fair.place_moving(data)
    os.makedirs(os.path.dirname(args.blend), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=args.blend)
    metrics = {
        "blender": bpy.app.version_string,
        "tris": tris,
        "bricks": sum(r.get("bricks", 0) for r in step_report.values()),
        "floating_bricks": sum(r.get("floating_bricks", 0) for r in step_report.values()),
        "glb_raw_bytes": glb_bytes,
        "build_s": round(time.time() - t0, 2),
        "steps": step_report,
    }
    with open(args.metrics, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"[build] ok tris={tris} glb={glb_bytes}B in {metrics['build_s']}s")
    return metrics


if __name__ == "__main__":
    run_build(parse_args())
