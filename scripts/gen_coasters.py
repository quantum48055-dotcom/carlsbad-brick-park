"""Rewrite splines.coasters: four original coaster layouts fitted to their zone wedges.

Each layout is a closed list of normalised waypoints (u radial, v tangential, both -1..1; h = rail
height above ground in m). They are mapped onto the free band of the zone wedge outside the
promenade ring, smoothed (closed Catmull-Rom) and resampled every SAMPLE_M. The fit shrinks until
the track stays in its zone (margin), clear of path edges and water rides. Only splines.coasters
changes; everything else in splines.json is kept. Deterministic, functions only.
Usage: python3 -I scripts/gen_coasters.py [--check]
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_M = 3.0
ZONE_MARGIN_M = 4.0
PATH_CLEAR_M = 11.0      # from a path edge
WATER_CLEAR_M = 5.0
WEDGE_HALF_DEG = 18.0
MIN_RADIUS_M = 6.5        # tightest turn in plan; tighter corners are rounded off (loop 42)

# Original layouts. kind is a plain description, never a real ride's name.
LAYOUTS = [
    {"id": "coaster_z06", "zone": "z06", "name": "Ore-Cart Runaway", "kind": "mine-train terrain coaster with a low helix",
     "theta_deg": 132.0, "station": [0, 1], "lift": [1, 4], "colors": {"rail": "orange", "spine": "reddish_brown", "support": "tan", "car": "dark_grey"},
     "points": [(-0.85, -0.6, 1.5), (-0.85, 0.1, 1.5), (-0.6, 0.72, 6.0), (0.0, 0.92, 11.0), (0.6, 0.8, 16.0),
                (0.92, 0.35, 12.0), (0.75, -0.05, 6.0), (0.35, 0.12, 4.0), (0.02, 0.48, 7.0), (-0.35, 0.32, 5.0),
                (-0.3, -0.15, 3.0), (0.15, -0.38, 6.0), (0.6, -0.5, 8.0), (0.88, -0.82, 5.0), (0.5, -1.0, 3.5),
                (0.1, -0.82, 3.0), (-0.3, -0.92, 2.5), (-0.7, -0.88, 2.0)]},
    {"id": "coaster_z07", "zone": "z07", "name": "Garden Loop", "kind": "out-and-back with camelbacks and a turnaround loop",
     "theta_deg": 90.0, "station": [0, 1], "lift": [1, 3], "colors": {"rail": "green", "spine": "white", "support": "dark_grey", "car": "pink"},
     "points": [(-0.6, -0.95, 1.5), (-0.6, -0.45, 1.5), (-0.6, -0.08, 7.0), (-0.6, 0.3, 14.0), (-0.42, 0.62, 9.0),
                (-0.05, 0.9, 5.0), (0.4, 1.0, 6.0), (0.78, 0.8, 8.0), (0.7, 0.52, 6.0), (0.6, 0.24, 10.0),
                (0.56, -0.02, 4.0), (0.6, -0.3, 8.0), (0.55, -0.6, 3.0), (0.3, -0.95, 4.0), (0.0, -1.05, 3.0),
                (-0.35, -1.05, 2.0)]},
    {"id": "coaster_z10", "zone": "z10", "name": "Polder Spinner", "kind": "spinning-car switchback coaster",
     "theta_deg": -18.0, "station": [0, 1], "lift": [1, 3], "colors": {"rail": "red", "spine": "white", "support": "dark_grey", "car": "yellow"},
     "points": [(-0.85, -0.5, 1.5), (-0.85, 0.0, 1.5), (-0.85, 0.55, 10.0), (-0.5, 0.85, 10.0), (0.0, 0.85, 9.6),
                (0.6, 0.85, 9.2), (0.86, 0.65, 9.0), (0.6, 0.45, 8.8), (0.0, 0.45, 8.5), (-0.4, 0.45, 8.3),
                (-0.62, 0.25, 8.0), (-0.4, 0.05, 7.6), (0.2, 0.05, 6.0), (0.6, 0.05, 7.0), (0.86, -0.15, 6.5),
                (0.6, -0.42, 4.0), (0.25, -0.55, 5.5), (0.15, -0.8, 4.0), (-0.1, -1.0, 2.8), (-0.5, -1.05, 2.0),
                (-0.82, -0.88, 1.6)]},
    {"id": "coaster_z11", "zone": "z11", "name": "Toboggan Run", "kind": "serpentine trough coaster",
     "theta_deg": -61.0, "station": [0, 1], "lift": [1, 3], "colors": {"rail": "medium_blue", "spine": "white", "support": "dark_grey", "car": "red"},
     "points": [(-0.85, -0.9, 1.5), (-0.85, -0.4, 1.5), (-0.8, 0.0, 6.0), (-0.7, 0.45, 12.0), (-0.35, 0.8, 11.0),
                (0.0, 0.5, 9.5), (0.3, 0.8, 8.5), (0.65, 0.55, 7.5), (0.86, 0.15, 6.5), (0.5, -0.05, 5.5),
                (0.2, 0.2, 5.0), (-0.15, -0.05, 4.5), (0.1, -0.35, 4.0), (0.55, -0.3, 3.5), (0.86, -0.6, 3.0),
                (0.5, -0.88, 2.5), (0.0, -0.78, 2.2), (-0.45, -0.95, 1.8)]},
]


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def point_in_poly(x, y, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        x1, y1 = poly[i][0], poly[i][1]
        x2, y2 = poly[j][0], poly[j][1]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
        j = i
    return inside


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def poly_dist(px, py, pts, closed):
    n = len(pts)
    m = n if closed else n - 1
    return min(seg_dist(px, py, pts[k][0], pts[k][1], pts[(k + 1) % n][0], pts[(k + 1) % n][1]) for k in range(m))


def catmull_rom_closed(pts, sample_m):
    """Closed centripetal-ish (uniform) Catmull-Rom through (x, y, h) points, resampled by arc length."""
    n = len(pts)
    dense = []
    for k in range(n):
        p0, p1, p2, p3 = pts[k - 1], pts[k], pts[(k + 1) % n], pts[(k + 2) % n]
        for i in range(24):
            t = i / 24
            t2, t3 = t * t, t * t * t
            dense.append(tuple(0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                      + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in range(3)))
    dense.append(dense[0])
    s = [0.0]
    for a, b in zip(dense, dense[1:]):
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = s[-1]
    count = max(8, int(round(total / sample_m)))
    out, j = [], 0
    for i in range(count):
        target = total * i / count
        while s[j + 1] < target:
            j += 1
        f = (target - s[j]) / ((s[j + 1] - s[j]) or 1.0)
        out.append([round(dense[j][c] + (dense[j + 1][c] - dense[j][c]) * f, 2) for c in range(3)])
    return out, total


def plan_radius(a, b, c):
    """Radius of the circle through three plan points (large when straight)."""
    ab, bc, ca = math.dist(a[:2], b[:2]), math.dist(b[:2], c[:2]), math.dist(c[:2], a[:2])
    area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    return ab * bc * ca / (2.0 * area2) if area2 > 1e-9 else 1e9


def round_corners(samples, ctrl, station_ctrl, sample_m):
    """Relax every corner tighter than MIN_RADIUS_M toward its neighbours, ease the heights a little, resample evenly.
    The station straight stays where it is."""
    a, b = ctrl[station_ctrl[0]], ctrl[station_ctrl[1]]
    pts = [list(p) for p in samples]
    n = len(pts)
    ease = 0.3 * math.dist(a[:2], b[:2])                   # the ends of the station may bend into the turns
    fixed = [seg_dist(p[0], p[1], a[0], a[1], b[0], b[1]) < 0.6 and min(math.dist(p[:2], a[:2]), math.dist(p[:2], b[:2])) > ease for p in pts]
    for _ in range(3000):
        tight = [i for i in range(n) if plan_radius(pts[i - 1], pts[i], pts[(i + 1) % n]) < MIN_RADIUS_M * 1.05]
        if not tight:
            break
        move = {i + d for i in tight for d in (-2, -1, 0, 1, 2)}
        old = [list(p) for p in pts]
        for i in {m % n for m in move}:
            if not fixed[i]:
                for c in (0, 1):
                    pts[i][c] += 0.35 * ((old[i - 1][c] + old[(i + 1) % n][c]) / 2 - old[i][c])
    for _ in range(4):
        hs = [p[2] for p in pts]
        for i in range(n):
            if not fixed[i]:
                pts[i][2] = 0.25 * hs[i - 1] + 0.5 * hs[i] + 0.25 * hs[(i + 1) % n]
    loop = pts + [pts[0]]
    s = [0.0]
    for p, q in zip(loop, loop[1:]):
        s.append(s[-1] + math.dist(p[:2], q[:2]))
    count, out, j = max(8, int(round(s[-1] / sample_m))), [], 0
    for i in range(count):
        t = s[-1] * i / count
        while s[j + 1] < t:
            j += 1
        f = (t - s[j]) / ((s[j + 1] - s[j]) or 1.0)
        out.append([round(loop[j][c] + (loop[j + 1][c] - loop[j][c]) * f, 2) for c in range(3)])
    return out, s[-1]


def flatten_station(samples, ctrl, station_ctrl):
    """Hold the station stretch (between the two station control points) at its height exactly."""
    a, b = ctrl[station_ctrl[0]], ctrl[station_ctrl[1]]
    h = a[2]
    for p in samples:
        if seg_dist(p[0], p[1], a[0], a[1], b[0], b[1]) < 0.6:
            p[2] = h
    return samples


def band(layout, zone, theta):
    """Free radial band in the wedge: from the promenade ring's outer edge + clearance to the zone's outer edge."""
    ring = next(s for s in layout["paths"]["segments"] if s["id"] == "ring")
    lo_deg, hi_deg = theta - WEDGE_HALF_DEG, theta + WEDGE_HALF_DEG

    def in_wedge(p):
        a = math.degrees(math.atan2(p[1], p[0]))
        d = (a - theta + 180) % 360 - 180
        return abs(d) <= WEDGE_HALF_DEG
    ring_r = max(math.hypot(p[0], p[1]) for p in ring["points"] if in_wedge(p))
    outer = [math.hypot(p[0], p[1]) for p in zone["boundary"] if in_wedge(p)]
    outer_r = min(r for r in outer if r > ring_r)
    r_lo = ring_r + ring["width_m"] / 2 + PATH_CLEAR_M + 1.0
    r_hi = outer_r - ZONE_MARGIN_M - 4.0
    return r_lo, r_hi, (lo_deg, hi_deg)


def place(spec, r_lo, r_hi, scale_u, scale_v, shift_u=0.0):
    r_mid, hb = (r_lo + r_hi) / 2, (r_hi - r_lo) / 2
    ha = math.radians(WEDGE_HALF_DEG) - (ZONE_MARGIN_M + 6.0) / r_lo
    th = math.radians(spec["theta_deg"])
    ctrl = []
    for u, v, h in spec["points"]:
        r = r_mid + (u * scale_u + shift_u) * hb
        a = th + v * scale_v * ha
        ctrl.append((r * math.cos(a), r * math.sin(a), h))
    return ctrl


def problems_for(samples, zone, layout):
    probs = []
    b = zone["boundary"]
    paths = layout["paths"]["segments"]
    waters = [w for w in layout.get("water_rides", [])]
    for x, y, h in samples:
        if not point_in_poly(x, y, b) or poly_dist(x, y, b, True) < ZONE_MARGIN_M:
            probs.append("zone")
            break
    for x, y, h in samples:
        if any(poly_dist(x, y, p["points"], p["closed"]) - p["width_m"] / 2 < PATH_CLEAR_M for p in paths):
            probs.append("path")
            break
    for x, y, h in samples:
        if any(point_in_poly(x, y, w["footprint"]) or poly_dist(x, y, w["footprint"], True) < WATER_CLEAR_M for w in waters):
            probs.append("water")
            break
    return probs


def self_clearance(samples, sample_m):
    """Smallest plan gap between non-adjacent track parts whose heights are within 4 m."""
    n = len(samples)
    skip = int(math.ceil(18.0 / sample_m))
    best = 1e9
    for i in range(n):
        for j in range(i + skip, n):
            if (i + n - j) < skip:
                continue
            a, b = samples[i], samples[j]
            if abs(a[2] - b[2]) >= 4.0:
                continue
            best = min(best, math.hypot(a[0] - b[0], a[1] - b[1]))
    return round(best, 2)


def fit(spec, layout, zones):
    zone = next(z for z in zones if z["id"] == spec["zone"])
    r_lo, r_hi, _ = band(layout, zone, spec["theta_deg"])
    for k in range(40):
        sc = 1.0 - 0.02 * k
        ctrl = place(spec, r_lo, r_hi, sc, sc)
        samples, total = catmull_rom_closed(ctrl, SAMPLE_M)
        samples, total = round_corners(samples, ctrl, spec["station"], SAMPLE_M)
        samples = flatten_station(samples, ctrl, spec["station"])
        probs = problems_for(samples, zone, layout)
        if not probs:
            return ctrl, samples, total, sc, (r_lo, r_hi)
    raise SystemExit(f"{spec['id']}: no fit ({probs})")


def shape_signature(samples, n=64):
    """Plan shape normalised to unit bbox, resampled to n points from the station start."""
    xs, ys = [p[0] for p in samples], [p[1] for p in samples]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    sx = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
    step = len(samples) / n
    return [((samples[int(i * step)][0] - cx) / sx, (samples[int(i * step)][1] - cy) / sx) for i in range(n)]


def hausdorff(a, b):
    d1 = max(min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in b) for p in a)
    d2 = max(min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in a) for p in b)
    return max(d1, d2)


def main():
    layout, zones, splines = load("layout.json"), load("zones.json")["zones"], load("splines.json")
    out, report = [], []
    for spec in LAYOUTS:
        ctrl, samples, total, sc, (r_lo, r_hi) = fit(spec, layout, zones)
        clear = self_clearance(samples, SAMPLE_M)
        hs = [p[2] for p in samples]
        out.append({"id": spec["id"], "zone": spec["zone"], "name": spec["name"], "kind": spec["kind"], "closed": True,
                    "height_mode": "above_terrain", "sample_m": SAMPLE_M,
                    "station_m": [0.0, round(math.dist(ctrl[spec["station"][0]][:2], ctrl[spec["station"][1]][:2]), 2)],
                    "lift_ctrl": spec["lift"], "colors": spec["colors"],
                    "track": {"gauge_m": 1.1, "rail_r_m": 0.09, "rail_sides": 10, "sample_max_m": 1.0, "spine_r_m": 0.24, "spine_drop_m": 0.45,
                              "support_every_m": 9.0, "support_r_m": 0.15, "tie_every_m": 3.0, "cars": 4, "car_len_m": 2.4},
                    "points": samples})
        report.append({"id": spec["id"], "samples": len(samples), "length_m": round(total, 1), "fit_scale": round(sc, 2),
                       "min_radius_m": round(min(plan_radius(samples[i - 1], samples[i], samples[(i + 1) % len(samples)]) for i in range(len(samples))), 1),
                       "band_m": [round(r_lo, 1), round(r_hi, 1)], "h_range": [min(hs), max(hs)], "self_clear_m": clear})
    sigs = [shape_signature(c["points"]) for c in out]
    hd = [[round(hausdorff(sigs[i], sigs[j]), 3) for j in range(len(sigs))] for i in range(len(sigs))]
    min_hd = min(hd[i][j] for i in range(len(sigs)) for j in range(len(sigs)) if i != j)
    if "--check" not in sys.argv:
        splines["coasters"] = out
        with open(os.path.join(ROOT, "data", "splines.json"), "w", encoding="utf-8") as f:
            json.dump(splines, f, indent=1)
            f.write("\n")
    print(json.dumps({"coasters": report, "min_shape_hausdorff": min_hd}, indent=1))


if __name__ == "__main__":
    main()
