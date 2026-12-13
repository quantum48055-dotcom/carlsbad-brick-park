"""Flower-field bands on the backdrop hillside (P1, layout.backdrop.flower_bands); palms and coastal
planting come in P3. Bands run east-west, stacked north over the field, each draped on the built
surround (upper envelope, terrain.surround_height) with a soil gap between bands. Colours cycle
through the data list with a seeded mottle. Functions only; deterministic."""
import math

from common import get_collection, hex_to_rgba, link_object
from massing import colored_mesh
from materials import vertex_color_material
from terrain import raw_height, surround_height, value_noise


def band_count(spec):
    return int(math.ceil(spec["size"][1] / spec["band_width_m"]))


def build_flora(data):
    spec = (data["layout"].get("backdrop") or {}).get("flower_bands")
    if not spec:
        return {"objects": [], "count": 0, "tris": 0}
    pal = data["palette"]["colors"]
    seed = data["palette"].get("seed", 1)
    ox, oy = spec["origin"]
    sx, sy = spec["size"]
    bw = spec["band_width_m"]
    gap = spec.get("gap_m", 2.0)
    lift = spec.get("lift_m", 0.25)
    step = spec.get("step_m", 10.0)
    across = spec.get("rows", 3)
    mat = vertex_color_material("flower_bands", roughness=0.8, specular=0.2)
    verts, faces, cols = [], [], []
    nb = band_count(spec)
    nx = int(round(sx / step))
    lifts = []
    used = set()
    for b in range(nb):
        name = spec["colors"][b % len(spec["colors"])]
        used.add(name)
        base = hex_to_rgba(pal[name])
        y0 = oy + b * bw + gap * 0.5
        y1 = min(oy + sy, oy + (b + 1) * bw - gap * 0.5)
        start = len(verts)
        for j in range(across + 1):
            y = y0 + (y1 - y0) * j / across
            for i in range(nx + 1):
                x = ox + sx * i / nx
                g = surround_height(data, x, y)
                verts.append((x, y, g + lift))
                lifts.append(g + lift - raw_height(data["layout"]["terrain"], data["layout"], x, y))
                k = 0.85 + 0.15 * value_noise(x + 37.0 * b, y, 25.0, seed)
                cols.append((base[0] * k, base[1] * k, base[2] * k, 1.0))
        for j in range(across):
            for i in range(nx):
                a = start + j * (nx + 1) + i
                faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    obj = colored_mesh("flower_bands", verts, faces, cols, mat)
    link_object(obj, get_collection("flora"))
    return {"objects": [obj.name], "count": nb, "tris": 2 * len(faces),
            "colors_used": sorted(used), "all_colors": len(used) == len(set(spec["colors"])),
            "lift_over_ground_m": lift, "lift_vs_raw_min": round(min(lifts), 3), "lift_vs_raw_max": round(max(lifts), 3)}
