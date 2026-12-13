"""Original coasters on the zone footprints (P1 build, P3 grows the theming), driven by
splines.coasters (scripts/gen_coasters.py). Per coaster one object: a box-section spine, twin
tubular rails, cross ties, column supports to the built ground, a plain station platform and a
short train of plain cars (no figures). Water rides stay as footprints for now.
Functions only; deterministic."""
import math

from common import get_collection, hex_to_rgba, link_object
from massing import colored_mesh, prism
from materials import vertex_color_material
from terrain import grid_height, height_at


def ground_z(data, x, y):
    """Top of the built ground: max of the analytic surface and the exported grid."""
    return max(grid_height(data, x, y), height_at(data, x, y))


def ground_low(data, x, y):
    return min(grid_height(data, x, y), height_at(data, x, y))


def upsample_closed(points, k=2):
    n = len(points)
    out = []
    for i in range(n):
        a, b = points[i], points[(i + 1) % n]
        for j in range(k):
            f = j / k
            out.append([a[c] + (b[c] - a[c]) * f for c in range(3)])
    return out


def track_centres(data, coaster):
    """World-space track centre line (closed): ground + rail height at every sample."""
    pts = upsample_closed(coaster["points"], 2)
    return [(x, y, ground_z(data, x, y) + h) for x, y, h in pts]


def frames(centres):
    """Per-sample (tangent, side, up) for a closed line; side is horizontal (no banking yet)."""
    n = len(centres)
    out = []
    for i in range(n):
        a, b = centres[i - 1], centres[(i + 1) % n]
        t = [b[c] - a[c] for c in range(3)]
        L = math.sqrt(sum(v * v for v in t)) or 1.0
        t = [v / L for v in t]
        s = [t[1], -t[0], 0.0]
        Ls = math.hypot(s[0], s[1]) or 1.0
        s = [s[0] / Ls, s[1] / Ls, 0.0]
        u = [s[1] * t[2] - s[2] * t[1], s[2] * t[0] - s[0] * t[2], s[0] * t[1] - s[1] * t[0]]
        out.append((t, s, u))
    return out


def tube(acc, line, fr, radius, sides, col, closed=True, square=False):
    """Swept tube (or square box section) along a line with precomputed frames."""
    verts, faces, cols = acc
    base = len(verts)
    n = len(line)
    angs = [math.pi / 4 + 2 * math.pi * k / 4 for k in range(4)] if square else [2 * math.pi * k / sides for k in range(sides)]
    m = len(angs)
    for p, (t, s, u) in zip(line, fr):
        for a in angs:
            ca, sa = math.cos(a) * radius, math.sin(a) * radius
            verts.append(tuple(p[c] + s[c] * ca + u[c] * sa for c in range(3)))
            cols.append(col)
    segs = n if closed else n - 1
    for i in range(segs):
        r0, r1 = base + i * m, base + ((i + 1) % n) * m
        for k in range(m):
            k1 = (k + 1) % m
            faces.append((r0 + k, r0 + k1, r1 + k1, r1 + k))
    return acc


def offset_line(line, fr, side, up):
    return [tuple(p[c] + s[c] * side + u[c] * up for c in range(3)) for p, (t, s, u) in zip(line, fr)]


def arc_lengths(line, closed=True):
    s = [0.0]
    n = len(line)
    for i in range(1, n + (1 if closed else 0)):
        a, b = line[i - 1], line[i % n]
        s.append(s[-1] + math.dist(a, b))
    return s


def oriented_box(acc, centre, t, s, length, width, height, col):
    """Box with its long axis along the horizontal part of t, base at centre z."""
    hx, hy = t[0], t[1]
    L = math.hypot(hx, hy) or 1.0
    hx, hy = hx / L, hy / L
    sx, sy = -hy, hx
    cx, cy, cz = centre
    poly = [(cx + hx * a * length / 2 + sx * b * width / 2, cy + hy * a * length / 2 + sy * b * width / 2)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    prism(acc, poly, cz, cz + height, col, cap=True)
    return acc


def build_coaster(data, coaster, pal):
    tr = coaster.get("track", {})
    colors = coaster.get("colors", {})
    c_rail = hex_to_rgba(pal[colors.get("rail", "red")])
    c_spine = hex_to_rgba(pal[colors.get("spine", "white")])
    c_sup = hex_to_rgba(pal[colors.get("support", "light_grey")])
    c_car = hex_to_rgba(pal[colors.get("car", "yellow")])
    c_tie = hex_to_rgba(pal["dark_grey"])
    c_plat = hex_to_rgba(pal["light_grey"])
    gauge, rail_r, spine_r = tr.get("gauge_m", 1.1), tr.get("rail_r_m", 0.13), tr.get("spine_r_m", 0.24)
    drop = tr.get("spine_drop_m", 0.45)
    acc = ([], [], [])
    line = track_centres(data, coaster)
    fr = frames(line)
    for side in (-gauge / 2, gauge / 2):
        tube(acc, offset_line(line, fr, side, 0.0), fr, rail_r, 6, c_rail)
    spine = offset_line(line, fr, 0.0, -drop)
    tube(acc, spine, fr, spine_r, 4, c_spine, square=True)
    n_smooth = len(acc[1])                 # rails + spine are smooth-shaded; boxes stay flat
    s = arc_lengths(line)
    total = s[-1]
    # cross ties
    every = tr.get("tie_every_m", 3.0)
    nxt, ties = 0.0, 0
    for i, p in enumerate(line):
        if s[i] + 1e-6 < nxt:
            continue
        t, sd, u = fr[i]
        c = tuple(p[k] - u[k] * (rail_r + 0.12) for k in range(3))
        oriented_box(acc, c, t, sd, 0.22, gauge + 0.3, 0.14, c_tie)
        nxt += every
        ties += 1
    # supports: column from under the spine to just below the built ground
    every = tr.get("support_every_m", 7.5)
    sup_r = tr.get("support_r_m", 0.2)
    nxt, supports, base_err, min_clear = 0.0, 0, 0.0, 1e9
    for i, p in enumerate(line):
        x, y = p[0], p[1]
        g_hi, g_lo = ground_z(data, x, y), ground_low(data, x, y)
        min_clear = min(min_clear, p[2] - g_hi)
        if s[i] + 1e-6 < nxt:
            continue
        nxt += every
        top = spine[i][2] - spine_r * 0.7
        if top - g_hi < 0.5:
            continue
        base = g_lo - 0.1
        col_poly = [(x + sup_r * math.cos(2 * math.pi * k / 6), y + sup_r * math.sin(2 * math.pi * k / 6)) for k in range(6)]
        prism(acc, col_poly, base, top, c_sup, cap=False)
        foot = [(x + sup_r * 2.2 * a, y + sup_r * 2.2 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        prism(acc, foot, base, g_hi + 0.12, c_sup, cap=True)
        base_err = max(base_err, abs(base - g_lo))
        supports += 1
    # station platform beside the station stretch, and the train parked on it
    st0, st1 = coaster.get("station_m", [0.0, 0.0])
    plat_from = None
    for i in range(len(line)):
        if st0 <= s[i] <= st1:
            t, sd, u = fr[i]
            p = line[i]
            g = ground_low(data, p[0], p[1]) - 0.05
            c = (p[0] + sd[0] * (gauge / 2 + 1.5), p[1] + sd[1] * (gauge / 2 + 1.5), g)
            if plat_from is None:
                plat_from = i
            h = max(0.3, p[2] - 0.55 - g)
            oriented_box(acc, c, t, sd, max(1.0, 2 * (s[min(i + 1, len(s) - 1)] - s[i])), 2.4, h, c_plat)
    cars, car_len = tr.get("cars", 4), tr.get("car_len_m", 2.4)
    placed = 0
    for k in range(cars):
        want = st0 + 2.0 + k * (car_len + 0.4) + car_len / 2
        i = min(range(len(s) - 1), key=lambda j: abs(s[j] - want))
        t, sd, u = fr[i]
        p = line[i]
        oriented_box(acc, (p[0], p[1], p[2] + rail_r), t, sd, car_len, 1.5, 0.75, c_car)
        oriented_box(acc, (p[0] - t[0] * car_len * 0.3, p[1] - t[1] * car_len * 0.3, p[2] + rail_r + 0.75), t, sd,
                     0.35, 1.5, 0.35, c_tie)
        placed += 1
    verts, faces, cols = acc
    obj = colored_mesh(coaster["id"], verts, faces, cols, vertex_color_material("ride_track", roughness=0.3, specular=0.5))
    obj.data.polygons.foreach_set("use_smooth", [i < n_smooth for i in range(len(obj.data.polygons))])
    obj.data.update()
    info = {"id": coaster["id"], "length_m": round(total, 1), "ties": ties, "supports": supports, "cars": placed,
            "min_rail_clear_m": round(min_clear, 2), "support_base_err_m": round(base_err, 3),
            "max_rail_h_m": round(max(p[2] - ground_z(data, p[0], p[1]) for p in line), 2)}
    return obj, info


def build_rides(data):
    pal = data["palette"]["colors"]
    coll = get_collection("rides")
    objs, report = [], []
    for c in data["splines"].get("coasters", []):
        obj, info = build_coaster(data, c, pal)
        objs.append(link_object(obj, coll))
        report.append(info)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    return {"objects": [o.name for o in objs], "count": len(objs), "tris": tris, "coasters": report,
            "all_ok": all(r["min_rail_clear_m"] >= 1.0 and r["support_base_err_m"] <= 0.3 for r in report)}
