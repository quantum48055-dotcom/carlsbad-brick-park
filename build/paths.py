"""Path network (P1): draped ribbons from layout.paths, coloured per vertex (path deck, kerb edges,
bridge decks over water footprints). Functions only."""
import math

import bpy

from common import get_collection, hex_to_rgba, link_object
from materials import vertex_color_material
from terrain import grid_height, height_at, point_in_poly


def resample(points, closed, step):
    """Polyline → evenly spaced samples (metres)."""
    pts = list(points) + ([points[0]] if closed else [])
    out = []
    for k in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        n = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / step)))
        out += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def ribbon_rows(data, samples, closed, width, lift, colfun, across=4, us=None, ground=None):
    """Rows of vertices perpendicular to the polyline; z follows the built tile. `us` (offsets in
    [-0.5, 0.5] across the width; ground: height(x, y) of the finished surface to lie flat on) overrides the even `across` split, e.g. to fit a thin kerb band."""
    us = us or [i / across - 0.5 for i in range(across + 1)]
    rows = []
    n = len(samples)
    for k, (x, y) in enumerate(samples):
        a = samples[(k - 1) % n] if (closed or k > 0) else samples[k]
        b = samples[(k + 1) % n] if (closed or k < n - 1) else samples[k]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / L, tx / L
        row = []
        for u in us:
            px, py = x + nx * u * width, y + ny * u * width
            z = (ground(px, py) if ground else None) or max(grid_height(data, px, py), height_at(data, px, py))
            z += lift
            row.append(((px, py, z), colfun(x, y, u)))
        rows.append(row)
    return rows


def add_kerb(verts, cols, faces, rows, closed, depth, shade):
    """Kerb face down both sides (and across the ends of an open path) into the ground, so no edge floats over a dip.
    Own vertices: the deck keeps its flat shading."""
    n = len(rows)
    for side, flip in ((0, True), (-1, False)):
        base = len(verts)
        for row in rows:
            (x, y, z), c = row[side]
            verts += [(x, y, z), (x, y, z - depth)]
            cols += [tuple(v * shade for v in c[:3]) + (1.0,)] * 2
        for k in range(n if closed else n - 1):
            a, b = base + 2 * k, base + 2 * ((k + 1) % n)
            faces.append((a, b, b + 1, a + 1) if flip else (a, a + 1, b + 1, b))
    if not closed:
        for row, flip in ((rows[0], False), (rows[-1], True)):
            base, m = len(verts), len(row)
            for (x, y, z), c in row:
                verts += [(x, y, z), (x, y, z - depth)]
                cols += [tuple(v * shade for v in c[:3]) + (1.0,)] * 2
            for k in range(m - 1):
                a, b = base + 2 * k, base + 2 * k + 2
                faces.append((a, b, b + 1, a + 1) if flip else (a, a + 1, b + 1, b))


def rows_to_object(name, rows, closed, mat, kerb=None):
    verts, cols, faces = [], [], []
    m = len(rows[0])
    for row in rows:
        for p, c in row:
            verts.append(p)
            cols.append(c)
    nrow = len(rows)
    for k in range(nrow if closed else nrow - 1):
        a, b = k * m, ((k + 1) % nrow) * m
        faces += [(a + i, a + i + 1, b + i + 1, b + i) for i in range(m - 1)]
    mesh = bpy.data.meshes.new(name)
    if faces:  # keep normals up whatever the travel direction (back faces render dark / get culled)
        (x0, y0, _), (x1, y1, _), (x2, y2, _) = (verts[faces[0][0]], verts[faces[0][1]], verts[faces[0][2]])
        if (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0) < 0:
            faces = [tuple(reversed(f)) for f in faces]
            rows = [row[::-1] for row in rows]              # the kerb below keeps facing outward
    if kerb and faces:
        add_kerb(verts, cols, faces, rows, closed, *kerb)
    mesh.from_pydata(verts, [], faces)
    attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k, c in enumerate(cols):
        attr.data[k].color = c
    mesh.color_attributes.active_color = attr
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def join_objects(objs, name):
    if len(objs) == 1:
        objs[0].name = name
        return objs[0]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def build_paths(data):
    layout = data["layout"]
    spec = layout.get("paths")
    if not spec:
        return {"objects": [], "count": 0, "tris": 0}
    pal = data["palette"]["colors"]
    deck = hex_to_rgba(pal[spec.get("color", "light_grey")])
    edge = hex_to_rgba(pal[spec.get("edge_color", "sand")])
    bridge = hex_to_rgba(pal[spec.get("bridge_color", "reddish_brown")])
    water = [w["footprint"] for w in layout.get("water_rides", [])]
    lagoon = layout["water"].get("lagoon", {}).get("outline")
    mat = vertex_color_material("path_paving", roughness=spec.get("roughness", 0.75), specular=0.3)
    step = spec.get("sample_m", 3.0)
    stats = {"over_lagoon": 0, "bridge_samples": 0, "samples": 0, "length_m": 0.0}

    band = spec.get("edge_band", 0.06)          # kerb share of each half-width
    us = [-0.5, -0.5 + band / 2, -0.25, 0.0, 0.25, 0.5 - band / 2, 0.5]

    def colfun(x, y, u):
        if any(point_in_poly(x, y, p) for p in water):
            return bridge
        return edge if abs(u) > 0.5 - band / 2 + 1e-6 else deck

    lines = {s["id"]: (resample(s["points"], s.get("closed", False), 1.0), s.get("width_m", spec["width_m"]) / 2) for s in spec["segments"]}

    def crossing(sid, x, y):                    # inside the deck of another path: no kerb line across the junction
        return any((x - a) ** 2 + (y - b) ** 2 < (hw + 0.1) ** 2 for q, (line, hw) in lines.items() if q != sid for a, b in line)

    objs = []
    for seg in spec["segments"]:
        closed = seg.get("closed", False)
        samples = resample(seg["points"], closed, step)
        stats["samples"] += len(samples)
        stats["over_lagoon"] += sum(1 for x, y in samples if lagoon and point_in_poly(x, y, lagoon))
        stats["bridge_samples"] += sum(1 for x, y in samples if any(point_in_poly(x, y, p) for p in water))
        pts = seg["points"] + ([seg["points"][0]] if closed else [])
        stats["length_m"] += sum(math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) for k in range(len(pts) - 1))
        rows = ribbon_rows(data, samples, closed, seg.get("width_m", spec["width_m"]),
                           seg.get("lift_m", spec.get("lift_m", 0.12)), colfun, us=us)
        rows = [[(p, deck if c == edge and crossing(seg["id"], p[0], p[1]) else c) for p, c in row] for row in rows]
        objs.append(rows_to_object(f"path_{seg['id']}", rows, closed, mat, (spec.get("kerb_depth_m", 0.5), spec.get("kerb_shade", 0.7))))
    tris = sum(2 * len(o.data.polygons) for o in objs)
    obj = join_objects(objs, "paths")
    link_object(obj, get_collection("paths"))
    stats["length_m"] = round(stats["length_m"], 1)
    return {"objects": [obj.name], "count": len(spec["segments"]), "tris": tris,
            "lifts": sorted(s.get("lift_m", spec.get("lift_m", 0.12)) for s in spec["segments"]),
            "ring_closed": any(s.get("closed") for s in spec["segments"] if s["id"] == "ring"), **stats}
