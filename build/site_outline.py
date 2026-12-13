"""Site outline (P1): the resort footprint and the theme-park boundary as their own objects.
A thin hedge line traces layout.site_footprint; a low dark brick wall (with lighter coping) traces
layout.park_boundary, draped on the built ground. Schematic outlines only (see layout.site.note).
Functions only."""
import math

import bpy

from common import get_collection, hex_to_rgba, link_object
from materials import vertex_color_material
from paths import resample, ribbon_rows, rows_to_object
from terrain import grid_height, height_at


def wall_object(name, data, poly, height, width, step, base_col, cap_col, mat):
    """Closed low wall: a draped box section (outer face, coping, inner face) per sample."""
    samples = resample([list(p) for p in poly], True, step)
    n = len(samples)
    verts, cols, faces = [], [], []
    for k, (x, y) in enumerate(samples):
        ax, ay = samples[k - 1]
        bx, by = samples[(k + 1) % n]
        tx, ty = bx - ax, by - ay
        L = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / L, tx / L
        ring = []
        for u in (-0.5, 0.5):
            px, py = x + nx * u * width, y + ny * u * width
            ring.append((px, py, min(grid_height(data, px, py), height_at(data, px, py)) - 0.05))
        ground = max(grid_height(data, x, y), height_at(data, x, y))
        top = ground + height
        (p0, p1) = ring
        row = [p0, (p0[0], p0[1], top), (p1[0], p1[1], top), p1]
        rc = [base_col, cap_col, cap_col, base_col]
        verts += row
        cols += rc
    m = 4
    for k in range(n):
        a, b = k * m, ((k + 1) % n) * m
        faces += [(a + i, b + i, b + i + 1, a + i + 1) for i in range(m - 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k, c in enumerate(cols):
        attr.data[k].color = c
    mesh.color_attributes.active_color = attr
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj, n


def build_site(data):
    layout = data["layout"]
    spec = layout.get("site_outline", {})
    pal = data["palette"]["colors"]
    coll = get_collection("site")
    objs, report = [], {}
    foot = layout.get("site_footprint")
    if foot:
        hedge = hex_to_rgba(pal[spec.get("hedge_color", "dark_green")])
        mat = vertex_color_material("site_hedge", roughness=0.8, specular=0.2)
        samples = resample([list(p) for p in foot], True, spec.get("sample_m", 4.0))
        rows = ribbon_rows(data, samples, True, spec.get("hedge_width_m", 1.6), spec.get("hedge_lift_m", 0.1),
                           lambda x, y, u: hedge, across=1)
        o = rows_to_object("site_footprint_edge", rows, True, mat)
        objs.append(link_object(o, coll))
        report["footprint_samples"] = len(samples)
    pb = layout.get("park_boundary")
    if pb:
        mat = vertex_color_material("site_wall", roughness=0.35, specular=0.5)
        o, n = wall_object("park_boundary_wall", data, pb, spec.get("wall_height_m", 0.6), spec.get("wall_width_m", 0.8),
                           spec.get("sample_m", 4.0), hex_to_rgba(pal[spec.get("wall_color", "dark_grey")]),
                           hex_to_rgba(pal[spec.get("cap_color", "light_grey")]), mat)
        objs.append(link_object(o, coll))
        report["wall_samples"] = n
        report["wall_height_m"] = spec.get("wall_height_m", 0.6)
    tris = sum(2 * len(o.data.polygons) for o in objs)
    return {"objects": [o.name for o in objs], "count": len(objs), "tris": tris, **report}
