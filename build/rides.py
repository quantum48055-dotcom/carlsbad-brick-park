"""Original coasters on the zone footprints (P1 build, P3 grows the theming), driven by
splines.coasters (scripts/gen_coasters.py). Per coaster one object: a box-section spine, twin
tubular rails on the smooth ride curve (centripetal Catmull-Rom, as the viewer's ride camera), cross ties, column supports to the built ground, a plain station platform and a
short train of plain cars (no figures). Water rides stay as footprints for now.
Functions only; deterministic."""
import json
import math
import os
import random

from common import ROOT, get_collection, hex_to_rgba, link_object
from massing import colored_mesh, prism, roof_studs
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


def catmull_rom_closed(points, max_step):
    """Closed centripetal Catmull-Rom through 3D points (the same curve three.js CatmullRomCurve3
    'centripetal' builds for the ride camera), sampled every <= max_step metres."""
    n = len(points)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = points[i - 1], points[i], points[(i + 1) % n], points[(i + 2) % n]
        d = lambda a, b: sum((a[c] - b[c]) ** 2 for c in range(3)) ** 0.25  # noqa: E731
        dt0, dt1, dt2 = d(p0, p1), d(p1, p2), d(p2, p3)
        dt1 = dt1 if dt1 >= 1e-4 else 1.0
        dt0 = dt0 if dt0 >= 1e-4 else dt1
        dt2 = dt2 if dt2 >= 1e-4 else dt1
        coef = []
        for c in range(3):
            x0, x1, x2, x3 = p0[c], p1[c], p2[c], p3[c]
            t1 = ((x1 - x0) / dt0 - (x2 - x0) / (dt0 + dt1) + (x2 - x1) / dt1) * dt1
            t2 = ((x2 - x1) / dt1 - (x3 - x1) / (dt1 + dt2) + (x3 - x2) / dt2) * dt1
            coef.append((x1, t1, -3 * x1 + 3 * x2 - 2 * t1 - t2, 2 * x1 - 2 * x2 + t1 + t2))
        k = max(1, math.ceil(math.dist(p1, p2) / max_step))
        for j in range(k):
            w = j / k
            out.append(tuple(c0 + c1 * w + c2 * w * w + c3 * w * w * w for c0, c1, c2, c3 in coef))
    return out


def track_centres(data, coaster):
    """World-space track centre line (closed): ground + rail height at every control point, then
    the smooth ride curve through them at <= track.sample_max_m spacing (no crest kinks)."""
    ctrl = [(x, y, ground_z(data, x, y) + h) for x, y, h in coaster["points"]]
    tr = coaster.get("track", {})
    want, half = tr.get("sample_max_m", 1.0), tr.get("gauge_m", 1.1) / 2
    step = want
    for _ in range(6):                     # the outer rail on a curve is longer than the centre line:
        line = catmull_rom_closed(ctrl, step)   # tighten the centre step until both rails are <= want
        fr = frames(line)
        worst = max(max_ring_step(offset_line(line, fr, sd, 0.0)) for sd in (-half, half))
        if worst <= want:
            break
        step *= 0.85
    return line


def max_ring_step(line):
    return max(math.dist(line[i - 1], line[i]) for i in range(len(line)))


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


def frame_box(acc, centre, fr, width, length, z0, z1, col):
    """Box in the track frame: width along side, length along the tangent, z0..z1 along up (so a tie
    follows the slope and its top stays flush under both rails). Axes (side, tangent, up) are
    right-handed, so the face winding matches build/brickify.box."""
    t, sd, u = fr
    verts, faces, cols = acc
    b = len(verts)
    for z in (z0, z1):
        for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append(tuple(centre[k] + sd[k] * a * width / 2 + t[k] * c * length / 2 + u[k] * z for k in range(3)))
            cols.append(col)
    faces.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4),
                  (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])
    return b


def tie_seat_gap(verts, top0, rail_rings, rail_pts):
    """Largest vertical gap (m) between a rail's lowest ring vertex and the tie's top face under it,
    measured from the built vertices (positive = tie below the rail)."""
    a, b, c = (verts[top0 + k] for k in (0, 1, 2))
    n = [(b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
         (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
         (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])]
    worst = -1e9
    for ring, p in zip(rail_rings, rail_pts):
        z_top = a[2] - (n[0] * (p[0] - a[0]) + n[1] * (p[1] - a[1])) / (n[2] or 1e-9)
        worst = max(worst, min(v[2] for v in ring) - z_top)
    return worst


def build_coaster(data, coaster, pal):
    tr = coaster.get("track", {})
    colors = coaster.get("colors", {})
    c_rail = hex_to_rgba(pal[colors.get("rail", "red")])
    c_spine = hex_to_rgba(pal[colors.get("spine", "white")])
    c_sup = hex_to_rgba(pal[colors.get("support", "light_grey")])
    c_car = hex_to_rgba(pal[colors.get("car", "yellow")])
    c_tie = hex_to_rgba(pal["dark_grey"])
    c_plat = hex_to_rgba(pal["light_grey"])
    gauge, rail_r, spine_r = tr.get("gauge_m", 1.1), tr.get("rail_r_m", 0.09), tr.get("spine_r_m", 0.24)
    drop = tr.get("spine_drop_m", 0.45)
    acc = ([], [], [])
    line = track_centres(data, coaster)
    fr = frames(line)
    rails, rail_base = [], []
    sides = tr.get("rail_sides", 10)
    for side in (-gauge / 2, gauge / 2):
        rl = offset_line(line, fr, side, 0.0)
        rail_base.append(len(acc[0]))
        tube(acc, rl, fr, rail_r, sides, c_rail)
        rails.append(rl)
    rail_step = max(max_ring_step(rl) for rl in rails)
    spine = offset_line(line, fr, 0.0, -drop)
    tube(acc, spine, fr, spine_r, 4, c_spine, square=True)
    n_smooth = len(acc[1])                 # rails + spine are smooth-shaded; boxes stay flat
    s = arc_lengths(line)
    total = s[-1]
    # cross ties
    every = tr.get("tie_every_m", 3.0)
    nxt, ties, tie_gap = 0.0, 0, -1e9
    for i, p in enumerate(line):
        if s[i] + 1e-6 < nxt:
            continue
        tie_h = 0.14                        # tie top tucks 0.02 m into the rail bottoms, in the track frame
        b0 = frame_box(acc, p, fr[i], gauge + 0.3, 0.22, -(rail_r + tie_h - 0.02), -(rail_r - 0.02), c_tie)
        rings = [acc[0][rb + i * sides: rb + (i + 1) * sides] for rb in rail_base]
        tie_gap = max(tie_gap, tie_seat_gap(acc[0], b0 + 4, rings, [rl[i] for rl in rails]))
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
    at = [i for i in range(len(line)) if st0 <= s[i] <= st1]
    plat_from = at[0] if at else None
    if len(at) > 1:                                        # one block along the straight, studded like a base plate
        a, b, sd = line[at[0]], line[at[-1]], fr[at[len(at) // 2]][1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L, 0.0)
        n = (-t[1], t[0], 0.0) if -t[1] * sd[0] + t[0] * sd[1] > 0 else (t[1], -t[0], 0.0)
        g = min(ground_low(data, line[i][0], line[i][1]) for i in at) - 0.05
        off = gauge / 2 + 1.5
        c = ((a[0] + b[0]) / 2 + n[0] * off, (a[1] + b[1]) / 2 + n[1] * off, g)
        h = max(0.3, min(line[i][2] for i in at) - 0.55 - g)
        oriented_box(acc, c, t, n, L, 2.4, h, c_plat)
        rect = [(c[0] + t[0] * u * L / 2 + n[0] * v * 1.2, c[1] + t[1] * u * L / 2 + n[1] * v * 1.2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if n[0] * t[1] - n[1] * t[0] > 0:                  # keep the outline anticlockwise
            rect.reverse()
        roof_studs(acc, rect, g + h, c_plat, {"stud_pitch_m": 0.8, "stud_radius_m": 0.24, "stud_height_m": 0.1, "stud_margin_m": 0.1}, random.Random(len(line)))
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
    step = max(math.dist(line[i - 1], line[i]) for i in range(len(line)))
    info = {"id": coaster["id"], "length_m": round(total, 1), "ties": ties, "supports": supports, "cars": placed,
            "samples": len(line), "max_step_m": round(step, 3), "rail_max_step_m": round(rail_step, 3),
            "tie_max_gap_m": round(tie_gap, 4), "rail_sides": tr.get("rail_sides", 10), "rail_r_m": rail_r,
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
    # built rail height (world z) at every control point, so the viewer's ride camera follows the
    # exact curve the rails were swept on instead of re-deriving the ground by raycast
    heights = {c["id"]: [round(ground_z(data, x, y) + h, 3) for x, y, h in c["points"]]
               for c in data["splines"].get("coasters", [])}
    out = os.path.join(ROOT, "out", "ride_rails.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"note": "built rail z per splines.coasters control point (build/rides.py)", "rail_z": heights}, f)
    return {"objects": [o.name for o in objs], "count": len(objs), "tris": tris, "coasters": report,
            "rail_max_step_m": max(r["rail_max_step_m"] for r in report) if report else 0.0,
            "tie_max_gap_m": max(r["tie_max_gap_m"] for r in report) if report else 0.0,
            "all_ok": all(r["min_rail_clear_m"] >= 1.0 and r["support_base_err_m"] <= 0.3 and
                          r["rail_max_step_m"] <= 1.2 and r["tie_max_gap_m"] <= 0.03 for r in report)}
