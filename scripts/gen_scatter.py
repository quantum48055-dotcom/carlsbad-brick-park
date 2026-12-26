"""Place the park's planting, visitors and street furniture into data/scatter.json: palms along the paths, trees in
groups on the lawns and along the zone edges, a belt outside the park wall, visitors on the paths, lamps and
benches. Keeps clear of paths, water, coaster tracks, buildings, set pieces, hotspots and camera sight lines.
Seeded and deterministic; functions only.

  python3 -I scripts/gen_scatter.py
"""
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 3507


PROMENADE_WALKERS = ((202.4, 40.4, 96.0, "walker", "azure", "tan", 2, 1), (201.6, 40.6, 92.0, "dress", "coral", "dark_blue", 0, 2),
                     (203.6, 43.0, 101.0, "child", "yellow", "dark_blue", 3, 0), (200.4, 48.0, 281.0, "dress", "magenta", "white", 4, 3),
                     (199.6, 48.3, 276.0, "walker", "lime", "dark_grey", 1, 0))   # x, y, heading, kind, top, bottom, skin, hair
TOUR_STILLS = (0.3, 0.97)                                 # the tour stops eval/probe.js photographs
SIZE = {"palm_tall": (1.9, 8.2), "palm_small": (1.9, 5.0), "tree_round": (1.5, 4.9), "tree_lime": (1.3, 3.7), "tree_blossom": (1.4, 4.4),
        "shrub": (1.0, 1.3), "shrub_flower": (1.0, 1.0)}    # crown radius, height in metres
TOUR_CLEAR = 11.0                                         # metres a tall palm keeps from the guided-tour line


def load(name):
    with open(os.path.join(ROOT, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def in_poly(x, y, p):
    inside = False
    for i in range(len(p)):
        (x1, y1), (x2, y2) = p[i][:2], p[(i + 1) % len(p)][:2]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / ((dx * dx + dy * dy) or 1e-9)))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def segments(pts, closed):
    return [(pts[i - 1], pts[i]) for i in (range(len(pts)) if closed else range(1, len(pts)))]


def line_dist(x, y, segs):
    return min((seg_dist(x, y, a, b) for a, b in segs), default=1e9)


def poly_dist(x, y, poly):
    """0 inside, else distance to the outline."""
    return 0.0 if in_poly(x, y, poly) else line_dist(x, y, segments(poly, True))


def form_reach(form):
    r = 0.0
    for p in form["parts"]:
        cx, cy = p.get("centre_m", [0.0, 0.0])
        ext = max(p["radii_m"][:2]) if "radii_m" in p else max(p.get("radius_m", 0.0), p.get("radius_top_m", 0.0),
                                                               math.hypot(*p["size_m"]) / 2 if "size_m" in p else 0.0)
        r = max(r, math.hypot(cx, cy) + ext)
    return r


def site_model():
    layout, zones, splines = load("layout"), load("zones")["zones"], load("splines")
    paths = [(segments(s["points"], s.get("closed", False)), s.get("width_m", 6.0) / 2.0) for s in layout["paths"]["segments"]]
    water = [w["footprint"] for w in layout["water_rides"]] + [layout["water"]["lagoon"]["outline"]]
    solid = [m["footprint"] for m in layout["massing"]]
    for p in layout.get("props", []):
        if p["kind"] == "sheet":
            c, s = math.cos(math.radians(p.get("yaw_deg", 0.0))), math.sin(math.radians(p.get("yaw_deg", 0.0)))
            w, d = p.get("rect", [2 * p.get("radius_m", 0.0)] * 2)
            solid.append([(p["centre"][0] + x * c - y * s, p["centre"][1] + x * s + y * c)
                          for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])
    ropes = [(p["from"][:2], p["to"][:2]) for p in layout.get("props", []) if p["kind"] == "cable"]
    forms = [(f["centre"], form_reach(f)) for f in layout["brick_forms"]] + [(layout["test_form"]["centre"], 3.6)]
    views = [(c["location"][:2], c["target"][:2]) for c in layout["detail_cameras"] + layout["preview_cameras"][1:2] if c["id"] != "detail_promenade"]
    height = terrain_height()
    return {"layout": layout, "height": height, "pictures": picture_views(layout, splines, height), "zones": zones, "paths": paths, "water": water, "solid": solid, "forms": forms, "ropes": ropes,
            "track": [s for c in splines["coasters"] for s in segments([p[:2] for p in c["points"]], True)],
            "tour": segments([q[:2] for q in splines["tour"]["points"]], False), "views": views, "hot": [z["hotspot"][:2] for z in zones if z.get("hotspot")]}


def terrain_height():
    """height(x, y) from the build's own terrain module."""
    sys.path.insert(0, os.path.join(ROOT, "build"))
    import common
    import terrain
    data = common.load_all_data()
    return lambda x, y: terrain.height_at(data, x, y)


def along_route(points, s):
    for a, b in segments(points, False):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= L:
            return a[0] + (b[0] - a[0]) * s / (L or 1.0), a[1] + (b[1] - a[1]) * s / (L or 1.0)
        s -= L
    return points[-1][:2]


def picture_views(layout, splines, height):
    """Every still picture the project takes near the ground: [eye, heading, pitch, half fov x, half fov y, reach factor]."""
    out = []

    def add(eye, tgt, lens, reach=1.0):
        d = math.hypot(tgt[0] - eye[0], tgt[1] - eye[1])
        out.append((eye, math.atan2(tgt[1] - eye[1], tgt[0] - eye[0]), math.atan2(tgt[2] - eye[2], d), math.atan(18.0 / lens), math.atan(18.0 / lens * 9.0 / 16.0), reach))
    for c in layout["detail_cameras"] + layout["preview_cameras"][1:2]:
        add(c["location"], c["target"], c["lens_mm"])
    tour, cam = splines["tour"]["points"], splines["tour"]["camera"]
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segments(tour, False))
    for frac in TOUR_STILLS:
        p, q = along_route(tour, frac * total), along_route(tour, frac * total + cam["look_ahead_m"])
        zp, zq = height(*p) + cam["height_m"], height(*q) + cam["height_m"] - cam["look_down_m"]
        add((p[0], p[1], zp), (q[0], q[1], zq), 24.0, 3.0)      # seen from high up: look farther out
    return out


def cut_by_frame(site, x, y, r, h, reach=55.0):
    """True when the frame of a still picture would cut through something r wide and h tall at (x, y) near its camera."""
    for (ex, ey, ez), head, pitch, fx, fy, far in site["pictures"]:
        d = math.hypot(x - ex, y - ey)
        if d > reach * far or d < 0.5:
            continue
        az = abs(math.atan2(math.sin(math.atan2(y - ey, x - ex) - head), math.cos(math.atan2(y - ey, x - ex) - head)))
        if az > math.pi / 2:
            continue
        w = math.atan2(r + 0.4, d)
        if az > fx + w:
            continue
        z = site["height"](x, y)
        top, foot = math.atan2(z + h - ez, d), math.atan2(z - ez, d)
        lo, hi = pitch - fy, pitch + fy
        if top < lo or foot > hi:
            continue
        if az > fx - w or foot < lo or top > hi:
            return True
    return False


def path_gap(site, x, y):
    return min(line_dist(x, y, segs) - half for segs, half in site["paths"])


def clear(site, x, y, r, path_min):
    """Room for a plant of radius r at (x, y)?"""
    if path_gap(site, x, y) < path_min:
        return False
    if any(math.hypot(x - c[0], y - c[1]) < reach + r + 0.6 for c, reach in site["forms"]):
        return False
    if any(poly_dist(x, y, p) < r + 1.2 for p in site["water"] + site["solid"]):
        return False
    if line_dist(x, y, site["track"]) < r + 3.2 or line_dist(x, y, site["ropes"]) < r + 1.0:
        return False
    if any(math.hypot(x - h[0], y - h[1]) < 6.0 for h in site["hot"]):
        return False
    for a, b in site["views"]:                            # keep detail cameras' views open, a widening corridor
        L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        along, side = (x - a[0]) * ux + (y - a[1]) * uy, abs((x - a[0]) * uy - (y - a[1]) * ux)
        if -3.0 < along < min(L, 60.0) + 4.0 and side < 3.0 + 0.5 * max(0.0, along):
            return False
    return True


def walk(segs, step, start=0.0):
    """(x, y, heading) every step metres along a list of segments."""
    s = start
    for a, b in segs:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1e-6:
            continue
        while s <= L:
            t = s / L
            yield a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, math.atan2(b[1] - a[1], b[0] - a[0])
            s += step
        s -= L


def far_from(items, x, y, d):
    return all(math.hypot(x - i[1], y - i[2]) >= d for i in items)


def plant(site, rng):
    out = []

    def put(kind, x, y, r, path_min, gap):
        if kind == "palm_tall" and line_dist(x, y, site["tour"]) < TOUR_CLEAR:     # its crown would fill the tour picture
            kind = "palm_small"
        if clear(site, x, y, r, path_min) and far_from(out, x, y, gap) and not cut_by_frame(site, x, y, *SIZE[kind]):
            out.append([kind, round(x, 2), round(y, 2), round(rng.uniform(0.0, 360.0) // 90 * 90), round(rng.uniform(0.86, 1.08), 3)])
            return True
        return False
    for segs, half in site["paths"]:                       # avenue palms, both sides, alternating heights
        for k, (x, y, h) in enumerate(walk(segs, 10.0, 4.0)):
            side = 1 if k % 2 else -1
            off = half + 2.3
            put("palm_tall" if k % 4 < 2 else "palm_small", x - math.sin(h) * off * side, y + math.cos(h) * off * side, 1.4, 1.6, 6.0)
    for z in site["zones"]:                                # clumps with uneven gaps on the zone edges, over the terrace steps
        for a, b in segments(z["boundary"], True):
            L, s = math.hypot(b[0] - a[0], b[1] - a[1]), rng.uniform(1.0, 9.0)
            ux, uy = (b[0] - a[0]) / (L or 1.0), (b[1] - a[1]) / (L or 1.0)
            while s < L:
                kinds = rng.choice((("shrub", "shrub", "tree_round"), ("tree_round", "tree_lime", "shrub"), ("shrub", "shrub_flower", "tree_lime"),
                                    ("tree_round", "tree_round", "shrub_flower")))
                shift = rng.uniform(-6.0, 6.0)               # some clumps stand well off the line
                for _ in range(rng.randint(4, 8)):
                    t, o = s + rng.gauss(0.0, 3.0), shift + rng.gauss(0.0, 3.0)
                    kind = rng.choice(kinds)
                    put(kind, a[0] + ux * t - uy * o, a[1] + uy * t + ux * o, 1.6, 3.0, 2.3 if kind.startswith("shrub") else 3.4)
                s += rng.uniform(15.0, 28.0)
    for z in site["zones"]:                                # groups on the lawns
        xs, ys = [p[0] for p in z["boundary"]], [p[1] for p in z["boundary"]]
        for _ in range(9):
            cx, cy = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
            if not in_poly(cx, cy, z["boundary"]):
                continue
            kinds = rng.choice((("tree_round", "tree_lime"), ("tree_round", "tree_blossom"), ("palm_tall", "palm_small"), ("tree_blossom", "shrub_flower")))
            for _ in range(rng.randint(3, 7)):
                x, y = cx + rng.gauss(0.0, 7.0), cy + rng.gauss(0.0, 7.0)
                if in_poly(x, y, z["boundary"]):
                    put(rng.choice(kinds), x, y, 1.8, 3.5, 4.6)
    park, foot = site["layout"]["park_boundary"], site["layout"]["site_footprint"]
    for _ in range(420):                                   # belt between the park wall and the site edge
        a, t = rng.uniform(0.0, 2 * math.pi), rng.uniform(1.03, 1.3)
        i = int(a / (2 * math.pi) * len(park)) % len(park)
        x, y = park[i][0] * t + rng.gauss(0.0, 5.0), park[i][1] * t + rng.gauss(0.0, 5.0)
        if in_poly(x, y, foot) and not in_poly(x, y, park) and line_dist(x, y, segments(park, True)) > 3.0:
            put(rng.choice(("tree_round", "tree_round", "tree_lime", "palm_tall")), x, y, 1.8, 3.5, 5.0)
    return out


def crowds_lens(site, x, y, keep=5.0, near=14.0):
    """Too close to a detail camera, or in the near part of its picture, where a visitor would be cut off by the frame."""
    for a, b in site["views"]:
        L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        along, side = (x - a[0]) * ux + (y - a[1]) * uy, abs((x - a[0]) * uy - (y - a[1]) * ux)
        if math.hypot(x - a[0], y - a[1]) < keep or (0.0 < along < near and side < 2.0 + 0.6 * along):
            return True
    return False


def people(site, rng, want=170):
    """Visitors in small groups on the paths: [x, y, heading, kind, top, bottom, skin, hair]."""
    out = [list(v) for v in PROMENADE_WALKERS]              # staged for the promenade picture
    tops = ("red", "yellow", "medium_blue", "lime", "coral", "white", "orange", "azure", "magenta", "lavender")
    legs = ("dark_blue", "tan", "dark_grey", "white", "brown", "sand")
    spots = []
    for segs, half in site["paths"]:
        spots += [(x, y, h, half) for x, y, h in walk(segs, 4.0, 2.0)]
    rng.shuffle(spots)
    for x, y, h, half in spots:
        if len(out) >= want:
            break
        side = rng.uniform(-half + 1.0, half - 1.0)
        heading = h + (math.pi if rng.random() < 0.5 else 0.0)
        for k in range(rng.choice((1, 2, 2, 3, 4))):
            px = x - math.sin(h) * side + rng.uniform(-0.2, 0.2) + math.cos(h) * 0.55 * (k // 2)
            py = y + math.cos(h) * side + rng.uniform(-0.2, 0.2) + math.sin(h) * 0.55 * (k // 2)
            px, py = px - math.sin(h) * 0.75 * (k % 2), py + math.cos(h) * 0.75 * (k % 2)
            if crowds_lens(site, px, py) or cut_by_frame(site, px, py, 0.4, 1.9, 40.0) or not all(math.hypot(px - o[0], py - o[1]) > 0.55 for o in out):
                continue
            kind = rng.choice(("walker", "walker", "dress", "child") if k else ("walker", "dress"))
            out.append([round(px, 2), round(py, 2), round(math.degrees(heading + rng.uniform(-0.3, 0.3)), 1), kind,
                        rng.choice(tops), rng.choice(legs), rng.randrange(5), rng.randrange(4)])
    return out


def furniture(site, plants, rng):
    out = []
    for segs, half in site["paths"]:
        for k, (x, y, h) in enumerate(walk(segs, 13.0, 6.5)):
            side = 1 if k % 2 else -1
            off = half + 0.7
            px, py = x - math.sin(h) * off * side, y + math.cos(h) * off * side
            if path_gap(site, px, py) < 0.4 or crowds_lens(site, px, py, 6.0, 12.0) or cut_by_frame(site, px, py, 0.4, 3.6, 40.0):
                continue
            out.append(["lamp", round(px, 2), round(py, 2), round(math.degrees(h), 1)])
            bx, by = px + math.cos(h) * 3.0, py + math.sin(h) * 3.0
            if k % 2 == 0 and path_gap(site, bx, by) > 0.35 and far_from(plants, bx, by, 2.2):
                out.append(["bench", round(bx, 2), round(by, 2), round(math.degrees(h) + (180.0 if side > 0 else 0.0), 1)])
    return out


def clear_of_rides(site):
    """Test for a spot: outside the moving rides and their tracks (data/rides.json) and not in front of their cameras. Applied
    after the planting is drawn, so everything elsewhere stays where it was."""
    rides, species = load("rides"), site["layout"]["scatter_species"]
    round_ = [(r["centre"], r["clear_m"]) for r in rides["rides"]] + [(f["centre"], form_reach(f) + 0.6) for f in rides["static_forms"]]
    round_ += [(t["pool"]["at"], 9.5) for t in rides["tracks"] if "pool" in t]
    lines = [(segments([p[:2] for p in t["points"]], True), t["clear_m"]) for t in rides["tracks"] if t["kind"] != "lagoon"]
    views = [(c["location"][:2], c["target"][:2]) for c in rides["cameras"]]

    def ok(x, y, r):
        if any(math.hypot(x - c[0], y - c[1]) < d + r for c, d in round_) or any(line_dist(x, y, s) < d + r for s, d in lines):
            return False
        for a, b in views:
            L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            along, side = (x - a[0]) * ux + (y - a[1]) * uy, abs((x - a[0]) * uy - (y - a[1]) * ux)
            if r and -3.0 < along < L and side < 1.5 + 0.45 * max(0.0, along):
                return False
        return True
    reach = lambda k: 1.6 if "palm" in species[k] else form_reach(dict(species[k], centre=[0, 0]))  # noqa: E731
    return ok, reach


def write(data):
    with open(os.path.join(ROOT, "data", "scatter.json"), "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(" %s: %s" % (json.dumps(k), json.dumps(v, ensure_ascii=False) if isinstance(v, str) else
                "[\n  " + ",\n  ".join(json.dumps(i) for i in v) + "\n ]") for k, v in data.items()) + "\n}\n")
    count = {}
    for p in data["plants"]:
        count[p[0]] = count.get(p[0], 0) + 1
    print("[scatter]", count, len(data["plants"]), "plants", len(data["visitors"]), "visitors", len(data["furniture"]), "furniture")


def main():
    """--keep: leave the committed planting as it is and only clear the rides' ground (what the rides of 2026-12 did)."""
    site = site_model()
    if "--keep" in sys.argv:
        data = load("scatter")
    else:
        rng = random.Random(SEED)
        plants = plant(site, rng)
        data = {"note": "Generated by scripts/gen_scatter.py (seeded). plants: [species, x, y, yaw_deg, tint]; visitors: [x, y, "
                        "heading_deg, kind, top, bottom, skin, hair]; furniture: [kind, x, y, yaw_deg]. Species are brick forms in layout.scatter_species.",
                "plants": plants, "visitors": people(site, rng), "furniture": furniture(site, plants, rng)}
    ok, reach = clear_of_rides(site)
    data["plants"] = [p for p in data["plants"] if ok(p[1], p[2], reach(p[0]))]
    data["visitors"] = [p for p in data["visitors"] if ok(p[0], p[1], 0.0)]
    data["furniture"] = [p for p in data["furniture"] if ok(p[1], p[2], 0.0)]
    write(data)


if __name__ == "__main__":
    main()
