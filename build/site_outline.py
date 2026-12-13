"""Site outline (P1): the resort footprint and the theme-park boundary as their own objects.
A raised mid-green hedge traces layout.site_footprint. A low brick wall with a dark coping traces
layout.park_boundary, draped on the built ground; it stops (with end piers) wherever it meets a
massing footprint, and opens at the entrance into a gate (two piers and a plain lintel, no lettering)
with a paved forecourt running in to the entrance spoke. Schematic outlines only (see layout.site.note).
Specs live in layout.site_outline; defaults below. Functions only."""
import math

import bpy

from common import get_collection, hex_to_rgba, link_object
from materials import vertex_color_material
from paths import resample, ribbon_rows
from terrain import grid_height, height_at, point_in_poly

DEFAULTS = {
    "sample_m": 4.0,
    "hedge_width_m": 2.8, "hedge_height_m": 0.9, "hedge_color": "green", "hedge_side_color": "dark_green",
    "wall_height_m": 0.8, "wall_width_m": 1.0, "wall_color": "reddish_brown", "cap_color": "dark_grey",
    "massing_clear_m": 2.0, "pier_m": 1.4, "pier_extra_m": 0.4,
    "gate_width_m": 12.0, "gate_pier_m": 2.0, "gate_height_m": 4.2, "lintel_m": 0.9,
    "gate_color": "sand", "lintel_color": "medium_blue",
    "forecourt_width_m": 11.0, "forecourt_lift_m": 0.13, "forecourt_overlap_m": 2.0,
    "forecourt_color": "light_grey", "forecourt_edge_color": "sand",
}


def outline_spec(layout):
    return {**DEFAULTS, **(layout.get("site_outline") or {})}


def ground_lo(data, x, y):
    return min(grid_height(data, x, y), height_at(data, x, y))


def ground_hi(data, x, y):
    return max(grid_height(data, x, y), height_at(data, x, y))


def dist_to_poly(x, y, poly):
    best = 1e18
    for k in range(len(poly)):
        (ax, ay), (bx, by) = poly[k], poly[(k + 1) % len(poly)]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1.0)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def near_massing(x, y, layout, clear):
    for m in layout.get("massing", []):
        fp = m["footprint"]
        if point_in_poly(x, y, fp) or dist_to_poly(x, y, fp) <= clear:
            return True
    return False


def gate_point(layout, samples):
    """Where the entrance axis (entrance position along its facing) meets the wall line."""
    ent = layout.get("entrance")
    if not ent:
        return None, None
    ex, ey = ent["position"]
    a = math.radians(ent.get("facing_deg", -90.0))
    fx, fy = math.cos(a), math.sin(a)
    ahead = [(abs((x - ex) * fy - (y - ey) * fx), k) for k, (x, y) in enumerate(samples) if (x - ex) * fx + (y - ey) * fy > 0]
    if not ahead:
        return None, None
    _, k = min(ahead)
    # exact crossing on the segment through sample k
    best = None
    n = len(samples)
    for j in (k - 1, k):
        (ax, ay), (bx, by) = samples[j % n], samples[(j + 1) % n]
        den = (bx - ax) * fy - (by - ay) * fx
        if abs(den) < 1e-9:
            continue
        t = ((ex - ax) * fy - (ey - ay) * fx) / den
        if -1e-6 <= t <= 1 + 1e-6:
            best = (ax + (bx - ax) * t, ay + (by - ay) * t)
    return best or samples[k], (fx, fy)


def open_runs(samples, blocked):
    """Closed polyline samples → open runs of consecutive unblocked samples."""
    n = len(samples)
    if not any(blocked):
        return [samples + [samples[0]]], 0
    start = next(k for k in range(n) if blocked[k])
    runs, cur = [], []
    for i in range(1, n + 1):
        k = (start + i) % n
        if blocked[k]:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
        else:
            cur.append(samples[k])
    if len(cur) >= 2:
        runs.append(cur)
    return runs, sum(1 for k in range(n) if blocked[k] and not blocked[k - 1])


def add_strip(acc, data, pts, closed, width, height, side_col, top_col, end_caps=True):
    """Box section (outer face, top, inner face) along pts, base sunk into the lowest ground."""
    verts, faces, cols = acc
    n = len(pts)
    base_i = len(verts)
    for k, (x, y) in enumerate(pts):
        a = pts[k - 1] if (closed or k > 0) else pts[k]
        b = pts[(k + 1) % n] if (closed or k < n - 1) else pts[k]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / L, tx / L
        p0 = (x - nx * width / 2, y - ny * width / 2)
        p1 = (x + nx * width / 2, y + ny * width / 2)
        z0, z1 = ground_lo(data, *p0) - 0.05, ground_lo(data, *p1) - 0.05
        top = max(ground_hi(data, *p0), ground_hi(data, *p1), ground_hi(data, x, y)) + height
        verts += [(p0[0], p0[1], z0), (p0[0], p0[1], top), (p1[0], p1[1], top), (p1[0], p1[1], z1)]
        cols += [side_col, top_col, top_col, side_col]
    m = 4
    for k in range(n if closed else n - 1):
        a, b = base_i + k * m, base_i + ((k + 1) % n) * m
        faces += [(a + i, b + i, b + i + 1, a + i + 1) for i in range(m - 1)]
    if end_caps and not closed:
        faces.append((base_i + 3, base_i + 2, base_i + 1, base_i))
        e = base_i + (n - 1) * m
        faces.append((e, e + 1, e + 2, e + 3))


def add_box(acc, data, cx, cy, ux, uy, half_u, half_v, z_lo, z_hi, side_col, top_col):
    """Oriented box: u axis (ux, uy), v axis perpendicular; bottom z_lo, top z_hi."""
    verts, faces, cols = acc
    vx, vy = -uy, ux
    corners = [(cx + su * half_u * ux + sv * half_v * vx, cy + su * half_u * uy + sv * half_v * vy)
               for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    b = len(verts)
    verts += [(x, y, z_lo) for x, y in corners] + [(x, y, z_hi) for x, y in corners]
    cols += [side_col] * 4 + [top_col] * 4
    faces += [(b + 0, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7)]
    for i in range(4):
        j = (i + 1) % 4
        faces.append((b + i, b + j, b + 4 + j, b + 4 + i))


def add_pier(acc, data, x, y, ux, uy, size, height, side_col, top_col):
    lo = min(ground_lo(data, x + dx, y + dy) for dx in (-size, size) for dy in (-size, size)) - 0.05
    hi = ground_hi(data, x, y) + height
    add_box(acc, data, x, y, ux, uy, size / 2, size / 2, lo, hi, side_col, top_col)


def add_ribbon(acc, rows):
    verts, faces, cols = acc
    m = len(rows[0])
    b = len(verts)
    for row in rows:
        for p, c in row:
            verts.append(p)
            cols.append(c)
    for k in range(len(rows) - 1):
        a, c = b + k * m, b + (k + 1) * m
        faces += [(a + i, a + i + 1, c + i + 1, c + i) for i in range(m - 1)]
    (x0, y0, _), (x1, y1, _), (x2, y2, _) = verts[faces[-1][0]], verts[faces[-1][1]], verts[faces[-1][2]]
    if (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0) < 0:  # keep the deck facing up
        nf = (len(rows) - 1) * (m - 1)
        faces[-nf:] = [tuple(reversed(f)) for f in faces[-nf:]]


def acc_object(name, acc, mat):
    verts, faces, cols = acc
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
    return obj


def wall_plan(layout, spec):
    """Pure plan (no bpy): wall samples, blocked flags, gate centre/axis. Shared with eval."""
    samples = resample([list(p) for p in layout["park_boundary"]], True, spec["sample_m"])
    gate, axis = gate_point(layout, samples)
    half_gap = spec["gate_width_m"] / 2 + spec["gate_pier_m"]
    blocked = []
    for x, y in samples:
        b = near_massing(x, y, layout, spec["massing_clear_m"])
        if gate and math.hypot(x - gate[0], y - gate[1]) < half_gap:
            b = True
        blocked.append(b)
    return samples, blocked, gate, axis


def build_site(data):
    layout = data["layout"]
    spec = outline_spec(layout)
    pal = data["palette"]["colors"]
    col = lambda key: hex_to_rgba(pal[spec[key]])  # noqa: E731
    coll = get_collection("site")
    objs, report = [], {}
    foot = layout.get("site_footprint")
    if foot:
        mat = vertex_color_material("site_hedge", roughness=0.85, specular=0.15)
        samples = resample([list(p) for p in foot], True, spec["sample_m"])
        blocked = [near_massing(x, y, layout, 0.5) for x, y in samples]
        runs, gaps = open_runs(samples, blocked)
        acc = ([], [], [])
        for run in runs:
            closed = gaps == 0
            add_strip(acc, data, run[:-1] if closed else run, closed, spec["hedge_width_m"], spec["hedge_height_m"],
                      col("hedge_side_color"), col("hedge_color"))
        objs.append(link_object(acc_object("site_footprint_hedge", acc, mat), coll))
        report.update(footprint_samples=len(samples), hedge_width_m=spec["hedge_width_m"],
                      hedge_height_m=spec["hedge_height_m"], hedge_gaps=gaps)
    if layout.get("park_boundary"):
        mat = vertex_color_material("site_wall", roughness=0.35, specular=0.5)
        samples, blocked, gate, axis = wall_plan(layout, spec)
        runs, gaps = open_runs(samples, blocked)
        body, cap = col("wall_color"), col("cap_color")
        acc = ([], [], [])
        h = spec["wall_height_m"]
        for run in runs:
            add_strip(acc, data, run, False, spec["wall_width_m"], h, body, cap)
            for (x, y), (x2, y2) in ((run[0], run[1]), (run[-1], run[-2])):
                L = math.hypot(x2 - x, y2 - y) or 1.0
                add_pier(acc, data, x, y, (x2 - x) / L, (y2 - y) / L, spec["pier_m"], h + spec["pier_extra_m"], body, cap)
        report.update(wall_samples=len(samples), wall_runs=len(runs), wall_gaps=gaps, wall_height_m=h,
                      wall_massing_hits=sum(1 for run in runs for x, y in run if near_massing(x, y, layout, spec["massing_clear_m"] - 0.01)))
        if gate:
            fx, fy = axis
            tx, ty = -fy, fx                       # along the wall (perpendicular to the entrance axis)
            g, gw, gp, gh = gate, spec["gate_width_m"], spec["gate_pier_m"], spec["gate_height_m"]
            piers = [(g[0] + s * (gw / 2 + gp / 2) * tx, g[1] + s * (gw / 2 + gp / 2) * ty) for s in (-1, 1)]
            gcol, lcol = col("gate_color"), col("lintel_color")
            for px, py in piers:
                add_pier(acc, data, px, py, tx, ty, gp, gh, gcol, cap)
            zg = max(ground_hi(data, px, py) for px, py in piers)
            add_box(acc, data, g[0], g[1], tx, ty, gw / 2 + gp, gp / 2 * 0.8, zg + gh - spec["lintel_m"],
                    zg + gh - 0.05, lcol, lcol)
            # forecourt: from just outside the gate to (and overlapping) the entrance spoke start
            spoke = next((s for s in (layout.get("paths") or {}).get("segments", []) if s["id"] == "entrance_spoke"), None)
            end = spoke["points"][0] if spoke else layout["entrance"]["position"]
            ov = spec["forecourt_overlap_m"]
            start = (g[0] + fx * 4.0, g[1] + fy * 4.0)
            stop = (end[0] - fx * ov, end[1] - fy * ov)
            pts = resample([list(start), list(stop)], False, 2.0)
            deck, edge = col("forecourt_color"), col("forecourt_edge_color")
            us = [-0.5, -0.47, -0.25, 0.0, 0.25, 0.47, 0.5]
            rows = ribbon_rows(data, pts, False, spec["forecourt_width_m"], spec["forecourt_lift_m"],
                               lambda x, y, u: edge if abs(u) > 0.47 + 1e-6 else deck, us=us)
            add_ribbon(acc, rows)
            report.update(gate=[round(g[0], 2), round(g[1], 2)], gate_width_m=gw, gate_height_m=gh,
                          forecourt_m=round(math.hypot(stop[0] - start[0], stop[1] - start[1]), 2),
                          forecourt_spoke_gap_m=0.0 if spoke else None)
        objs.append(link_object(acc_object("park_boundary_wall", acc, mat), coll))
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    # count = outline layers built (footprint hedge + park wall); gate and forecourt belong to the wall layer
    return {"objects": [o.name for o in objs], "count": len(objs), "tris": tris, **report}
