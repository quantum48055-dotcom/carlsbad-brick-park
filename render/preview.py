"""CPU preview renders from the fixed cameras in data/layout.json and the ride cameras.
640×360, Cycles CPU, 16 spp + denoise, time_limit 120 s per camera.

  blender -b out/park.blend --python render/preview.py -- --outdir state/previews/latest
  python3 render/preview.py --blend out/park.blend --outdir state/previews/latest
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lawnstuds  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=os.path.join(ROOT, "out", "park.blend"))
    ap.add_argument("--outdir", default=os.path.join(ROOT, "state", "previews", "latest"))
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--time-limit", type=float, default=120.0)
    ap.add_argument("--preset", default=None, help="lighting preset (default: lighting.default)")
    ap.add_argument("--cams", default=None, help="comma-separated camera ids (default: all)")
    ap.add_argument("--percent", type=int, default=100, help="picture size in percent of 640x360")
    ap.add_argument("--prefix", default="", help="file name prefix, e.g. gh_")
    return ap.parse_args(argv)


def load_json(name):
    with open(os.path.join(ROOT, "data", name), "r", encoding="utf-8") as f:
        return json.load(f)


def setup_cycles(scene, samples, time_limit, quality="BALANCED"):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoising_quality"):
        scene.cycles.denoising_quality = quality      # BALANCED: same look, a third of the denoise time on a CPU
    scene.cycles.transparent_max_bounces = 48         # see-through bricks stack many faces
    if hasattr(scene.cycles, "time_limit"):
        scene.cycles.time_limit = time_limit
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"


def hex_lin(hex_str):
    h = hex_str.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]


def add_clouds(nt, coord, colour, clouds):
    """The cloud picture over a sky colour socket: azimuth and elevation of the view direction look it up."""
    new, link = nt.nodes.new, nt.links.new

    def math_node(op, *vals, clamp=False):
        m = new("ShaderNodeMath")
        m.operation, m.use_clamp = op, clamp
        for i, v in enumerate(vals):
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                link(v, m.inputs[i])
        return m.outputs[0]
    sep = new("ShaderNodeSeparateXYZ")
    link(coord.outputs["Generated"], sep.inputs[0])
    az = math_node("FRACT", math_node("DIVIDE", math_node("ARCTAN2", sep.outputs["Y"], sep.outputs["X"]), 2 * math.pi))
    el = math_node("DIVIDE", math_node("ARCSINE", sep.outputs["Z"]), math.radians(clouds["top_deg"]))
    uv = new("ShaderNodeCombineXYZ")
    link(az, uv.inputs[0])
    link(math_node("MULTIPLY_ADD", el, 1.0, 0.0, clamp=True), uv.inputs[1])
    tex = new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(ROOT, "web", clouds["file"]), check_existing=True)
    tex.image.colorspace_settings.name = "Non-Color"
    tex.extension = "EXTEND"
    link(uv.outputs[0], tex.inputs["Vector"])
    rg = new("ShaderNodeSeparateColor")
    link(tex.outputs["Color"], rg.inputs[0])

    def mix(fac, a, b):
        m = new("ShaderNodeMix")
        m.data_type = "RGBA"
        link(fac, m.inputs["Factor"])
        for sock, v in ((m.inputs["A"], a), (m.inputs["B"], b)):
            if isinstance(v, tuple):
                sock.default_value = v
            else:
                link(v, sock)
        return m.outputs["Result"]
    tone = lambda c: tuple(v * clouds["strength"] for v in hex_lin(c)) + (1.0,)  # noqa: E731
    return mix(rg.outputs["Red"], colour, mix(rg.outputs["Green"], tone(clouds["shade"]), tone(clouds["color"])))


def setup_world_sky(world, sky, clouds=None):
    """Vertical gradient (horizon → zenith by view elevation ** exponent), same formula as the
    three.js sky dome in web/main.js."""
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    clamp = nt.nodes.new("ShaderNodeMath")
    clamp.operation = "MAXIMUM"
    clamp.inputs[1].default_value = 0.0
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = sky["exponent"]
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*hex_lin(sky["horizon"]), 1.0)
    ramp.color_ramp.elements[1].color = (*hex_lin(sky["zenith"]), 1.0)
    nt.links.new(coord.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], clamp.inputs[0])
    nt.links.new(clamp.outputs[0], pw.inputs[0])
    nt.links.new(pw.outputs[0], ramp.inputs["Fac"])
    nt.links.new(add_clouds(nt, coord, ramp.outputs["Color"], clouds) if clouds else ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = sky["strength"]


def preset_sky(lighting, preset):
    """lighting.sky with the preset's own sky colours on top (loop 29; web/main.js does the same)."""
    sky = dict(lighting["sky"])
    sky.update(preset.get("sky", {}))
    return sky


def setup_sky_and_sun(scene, lighting, preset_name=None):
    preset = lighting["presets"][preset_name or lighting["default"]]
    world = scene.world or bpy.data.worlds.new("world")
    scene.world = world
    clouds = lighting.get("clouds")
    setup_world_sky(world, preset_sky(lighting, preset), clouds and {**clouds, **preset.get("clouds", {})})
    scene.view_settings.exposure = lighting.get("exposure", 0.0)
    try:                                                  # the viewer's LUT is sampled with the same look (scripts/gen_view_lut.py)
        scene.view_settings.look = lighting.get("view_look", "None")
    except TypeError:
        print("[preview] look not available:", lighting.get("view_look"))
    sun_data = bpy.data.lights.new("sun", type="SUN")
    sun_data.energy = preset["sun_strength"]
    h = preset["sun_color"].lstrip("#")
    sun_data.color = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    if "sun_angle_deg" in preset:                         # sun disc size: soft shadow edge, glint size on studs
        sun_data.angle = math.radians(preset["sun_angle_deg"])
    sun = bpy.data.objects.new("sun", sun_data)
    scene.collection.objects.link(sun)
    el = math.radians(preset["sun_elevation_deg"])
    az = math.radians(preset["sun_azimuth_deg"])
    sun.rotation_euler = (math.pi / 2 - el, 0.0, math.pi - az)  # azimuth clockwise from north
    return sun


def make_camera(scene, spec):
    cam_data = bpy.data.cameras.new(spec["id"])
    cam_data.lens = spec["lens_mm"]
    cam_data.clip_end = 80000.0
    cam_data.clip_start = 0.1
    cam = bpy.data.objects.new(spec["id"], cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector(spec["location"])
    direction = Vector(spec["target"]) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam


def strip_profile(path):
    """Drop the colour-profile chunks Blender 5 writes (iCCP/cICP/gAMA/cHRM). Pixel values are display sRGB
    already; with the profile, colour-managed viewers show the stills darker than the web viewer's."""
    with open(path, "rb") as f:
        d = f.read()
    out, i = [d[:8]], 8
    while i < len(d):
        n = int.from_bytes(d[i:i + 4], "big")
        if d[i + 4:i + 8] not in (b"iCCP", b"cICP", b"gAMA", b"cHRM", b"tEXt", b"eXIf"):
            out.append(d[i:i + 12 + n])
        i += 12 + n
    with open(path, "wb") as f:
        f.write(b"".join(out))


def all_cameras():
    """Fixed cameras of the layout plus one per new ride (web/data/ride_tracks.json, written by the build)."""
    layout = load_json("layout.json")
    with open(os.path.join(ROOT, "web", "data", "ride_tracks.json"), "r", encoding="utf-8") as f:
        return layout["preview_cameras"] + layout.get("detail_cameras", []) + json.load(f)["cameras"]


def render_previews(args):
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene
    setup_cycles(scene, args.samples, args.time_limit)
    scene.render.resolution_percentage = args.percent
    setup_sky_and_sun(scene, load_json("lighting.json"), args.preset)
    os.makedirs(args.outdir, exist_ok=True)
    written = []
    only = set(args.cams.split(",")) if args.cams else None
    for spec in all_cameras():
        if only is not None and spec["id"] not in only:
            continue
        scene.camera = make_camera(scene, spec)
        studs = lawnstuds.add_studs([spec["location"]])
        scene.render.filepath = os.path.join(args.outdir, f"{args.prefix}{spec['id']}.png")
        bpy.ops.render.render(write_still=True)
        lawnstuds.remove(studs)
        strip_profile(scene.render.filepath)
        written.append(scene.render.filepath)
    print("[preview] wrote " + ", ".join(written))
    return written


if __name__ == "__main__":
    render_previews(parse_args())
