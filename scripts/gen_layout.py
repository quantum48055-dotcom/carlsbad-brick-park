"""Author the coarse site schematic into data/layout.json, data/zones.json and data/splines.json.

Run once when the schematic changes: python3 scripts/gen_layout.py
After that the JSON files are the source of truth for Blender and three.js. Functions only,
fixed seed, no network. Geometry is a hand-placed schematic (see ref/, never shipped): zones are
wedges clockwise from the south entrance around a central lagoon. Units: metres, +X east, +Y north.
Spline and hotspot points are [x, y, h] with h = height above terrain.
"""
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 2002
ACRE_M2 = 4046.8564

# Lagoon (central water) and zone ring radii
LAGOON = {"cx": 0.0, "cy": 20.0, "a": 55.0, "b": 40.5}       # ellipse semi-axes → ~7000 m²
CORE_R = 118.0                                                # inner ring holding the lagoon zone
SITE_ELLIPSE = {"a": 450.0, "b": 366.0}                       # ≈ 128 acres

# Zone table: id, wedge centre angle (deg, maths convention: 0 = east, CCW), outer radius, name,
# theme, palette accents. Wedges run clockwise from the south entrance; z04 is the core ring.
ZONES = [
    ("z01", -90, 300, "Arrival Terrace", "Tiled arcade plaza with a brick sundial clock tower, fountains and shaded benches.", ["white", "sand", "azure"]),
    ("z02", -126, 285, "Citrus Grove Village", "Orchard village of whitewashed packing houses, giant brick oranges and lemon trees.", ["orange", "yellow", "white", "green"]),
    ("z03", -162, 250, "Kite Meadow", "Windy hilltop meadow with kite towers, pinwheels and ribbon swings.", ["lime", "red", "medium_blue", "yellow"]),
    ("z04", None, None, "Mosaic Lagoon", "Lagoon ringed by giant brick mosaic tiles, tiered fountains and a rowboat pond.", ["medium_blue", "yellow", "white", "magenta"]),
    ("z05", 162, 255, "Lantern Night Market", "Market lanes of paper-lantern stalls under string lights with food carts.", ["red", "orange", "dark_blue", "yellow"]),
    ("z06", 126, 290, "Canyon Railroad", "Red mesas and switchback trestles with an ore-cart coaster and a mine flume.", ["reddish_brown", "tan", "dark_grey", "orange"]),
    ("z07", 90, 285, "Glasshouse Gardens", "Trans-clear conservatory domes with oversized flowers and a looping garden coaster.", ["trans_clear", "green", "pink", "lavender"]),
    ("z08", 54, 280, "Alpine Cable Village", "Steep-roofed chalets on a ridge linked by a gondola, cowbell clock and pine forest.", ["dark_green", "brown", "white", "red"]),
    ("z09", 18, 305, "Balloon Fair", "Festival field of tethered hot-air balloons, striped tents and a balloon-basket wheel.", ["yellow", "magenta", "medium_blue", "orange"]),
    ("z10", -18, 300, "Windmill Polder", "Canals and tulip strips with spinning windmills and a spinning-car coaster.", ["blue", "red", "white", "yellow"]),
    ("z11", -54, 295, "Frost Hollow", "Snow-roofed winter village with a toboggan coaster, skating rink and ice-floe drift.", ["white", "medium_blue", "azure", "red"]),
]
WEDGE_DEG = 36.0

# Coasters: (zone, name, length factor, peak h) — original rides on the real coaster footprints
COASTERS = [("z06", "Ore-Cart Runaway", 1.0, 16.0), ("z07", "Garden Loop", 0.9, 14.0),
            ("z10", "Polder Spinner", 0.8, 10.0), ("z11", "Toboggan Run", 0.85, 12.0)]
# Water-ride footprints: (zone, name, kind, radial t 0..1, angular offset deg, w, d)
WATER_RIDES = [
    ("z04", "Mosaic Rowboats", "boat_loop", None, None, None, None),
    ("z04", "Fountain Paddle Pond", "paddle_pond", None, None, 34, 22),
    ("z05", "Lantern Canal Glide", "boat_channel", 0.45, -6, 70, 26),
    ("z05", "Market Splash Court", "splash_pad", 0.80, 8, 36, 30),
    ("z03", "Puddle Jumpers", "splash_pad", 0.55, 10, 32, 28),
    ("z06", "Canyon Flume", "log_flume", 0.55, -11, 60, 20),
    ("z07", "Lily Pad Rafts", "raft_pool", 0.40, 10, 40, 30),
    ("z11", "Icefloe Drift", "river_drift", 0.6, 12, 70, 22),
]


def polar(cx, cy, r, deg):
    return [round(cx + r * math.cos(math.radians(deg)), 2), round(cy + r * math.sin(math.radians(deg)), 2)]


def ellipse_ring(cx, cy, a, b, n, rng=None, wobble=0.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1.0 + (rng.uniform(-wobble, wobble) if rng else 0.0)
        pts.append([round(cx + a * k * math.cos(t), 2), round(cy + b * k * math.sin(t), 2)])
    return pts


def wedge(centre_deg, r_in, r_out, rng, steps=8):
    """Annular sector clockwise→counter-clockwise; outer edge wobbles a little (seeded)."""
    a0, a1 = centre_deg - WEDGE_DEG / 2, centre_deg + WEDGE_DEG / 2
    outer = [polar(0, 0, r_out * (1 + rng.uniform(-0.04, 0.04)), a0 + (a1 - a0) * i / steps) for i in range(steps + 1)]
    inner = [polar(0, 0, r_in, a1 - (a1 - a0) * i / steps) for i in range(steps + 1)]
    return outer + inner


def polygon_area(pts):
    return abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))) / 2


def rect(cx, cy, w, d, deg=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[round(cx + x * c - y * s, 2), round(cy + x * s + y * c, 2)] for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def zone_by_id(zid):
    return next(z for z in ZONES if z[0] == zid)


def wedge_point(zid, t, dang):
    z = zone_by_id(zid)
    r = CORE_R + 12 + (z[2] - CORE_R - 30) * t
    return polar(0, 0, r, z[1] + dang)


def coaster_loop(zid, name, scale, peak, rng):
    z = zone_by_id(zid)
    cx, cy = wedge_point(zid, 0.5, 0)
    rad = (z[2] - CORE_R) * 0.5 * scale
    a, b = rad * 0.78, rad * 0.2
    rot = math.radians(z[1])                                       # long axis along the wedge (radial)
    pts = []
    n = 28
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = a * math.cos(t), b * math.sin(2 * t) * 1.4 + b * 0.4 * math.sin(t)   # figure-of-eight-ish
        h = 2.0 + (peak - 2.0) * max(0.0, math.cos(t - 0.6)) ** 2 + rng.uniform(0, 1.2)
        pts.append([round(cx + x * math.cos(rot) - y * math.sin(rot), 2), round(cy + x * math.sin(rot) + y * math.cos(rot), 2), round(h, 2)])
    return {"id": f"coaster_{zid}", "zone": zid, "name": name, "closed": True, "height_mode": "above_terrain", "points": pts}


def centreline(cid, water_rides, ride_name, n=7):
    """Open boat channel down the long axis of a rectangular water-ride footprint, gently curved."""
    wr = next(w for w in water_rides if w["name"] == ride_name)
    p0, p1, p2, p3 = wr["footprint"]
    pts = []
    for i in range(n):
        t = 0.08 + 0.84 * i / (n - 1)
        side = 0.5 + 0.18 * math.sin(math.pi * 2 * t)          # stay within the middle of the width
        a = [p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t]
        b = [p3[0] + (p2[0] - p3[0]) * t, p3[1] + (p2[1] - p3[1]) * t]
        pts.append([round(a[0] + (b[0] - a[0]) * side, 2), round(a[1] + (b[1] - a[1]) * side, 2), 0.0])
    return {"id": cid, "zone": wr["zone"], "ride": ride_name, "closed": False, "height_mode": "above_water", "points": pts}


def build():
    rng = random.Random(SEED)
    site = ellipse_ring(0, 0, SITE_ELLIPSE["a"], SITE_ELLIPSE["b"], 48, rng, 0.0)
    park = ellipse_ring(0, 0, 345, 340, 40, rng, 0.03)
    zones = []
    for zid, deg, r_out, name, theme, pal in ZONES:
        if deg is None:
            boundary = ellipse_ring(0, 0, CORE_R, CORE_R, 36)
            hotspot = [round(LAGOON["cx"], 2), round(LAGOON["cy"] - LAGOON["b"] - 14, 2), 1.7]
        else:
            boundary = wedge(deg, CORE_R, r_out, rng)
            hotspot = polar(0, 0, (CORE_R + r_out) / 2, deg) + [1.7]
        zones.append({"id": zid, "name": name, "theme": theme, "palette_accents": pal,
                      "boundary": boundary, "hotspot": hotspot,
                      "area_m2": round(polygon_area(boundary))})
    water_rides = []
    for zid, name, kind, t, dang, w, d in WATER_RIDES:
        if kind == "boat_loop":
            poly = ellipse_ring(LAGOON["cx"], LAGOON["cy"], LAGOON["a"] - 6, LAGOON["b"] - 6, 24)
        elif zid == "z04":
            poly = rect(70, -55, w, d, 20)
        else:
            cx, cy = wedge_point(zid, t, dang)
            poly = rect(cx, cy, w, d, zone_by_id(zid)[1])  # long side radial
        water_rides.append({"zone": zid, "name": name, "kind": kind, "footprint": poly})
    layout_path = os.path.join(ROOT, "data", "layout.json")
    layout = json.load(open(layout_path, encoding="utf-8"))
    layout["site"]["note"] = ("Site reference only. Coarse hand-placed schematic from public descriptions "
                              "(geometry services unreachable, see state/BLOCKERS.md); not traced from maps or imagery.")
    layout["site"]["source"] = "schematic_v1"
    layout["site_footprint"] = site
    layout["site_area_acres"] = round(polygon_area(site) / ACRE_M2, 1)
    layout["park_boundary"] = park
    layout["entrance"] = {"position": [0.0, -312.0], "facing_deg": -90}
    layout["terrain"] = {
        "mode": "procedural_hillside", "seed": 77, "grid_m": 8.0,
        "west_z": 28.0, "east_z": 72.0, "ramp_axis": "x",
        "hills": [{"centre": [260, 300], "radius": 260, "height": 22}, {"centre": [-120, 360], "radius": 200, "height": 12},
                  {"centre": [380, -260], "radius": 220, "height": 15}],
        "noise_amp_m": 2.5, "noise_scale_m": 90.0,
        "pad_flatten": "zones are graded to terraces; lagoon level = local ground - 1.2 m",
        "pads": [{"id": "z01_test_form", "centre": [0.0, -185.0], "radius": 16.0, "blend": 24.0, "offset": 0.0}],
        "skirt_m": 4.0, "east_rise": 0.02,
        "surround": {"min_x": -2500.0, "max_x": 1800.0, "min_y": -1800.0, "max_y": 1800.0, "cell_m": 50.0,
                     "note": "coarse terrain around the site tile, falling to sea level at ocean.edge_x; grid nodes land on the tile edge"},
    }
    layout["water"] = {
        "lagoon": {"zone": "z04", "outline": ellipse_ring(LAGOON["cx"], LAGOON["cy"], LAGOON["a"], LAGOON["b"], 32),
                   "area_m2": round(math.pi * LAGOON["a"] * LAGOON["b"]), "depth_m": 1.2},
        "ocean": {"edge_x": -2100.0, "level_z": 0.0, "far_x": -12000.0, "note": "Pacific backdrop plane west of the coast road"},
    }
    layout["water_rides"] = water_rides
    layout["massing"] = [
        {"id": "hotel_a", "kind": "hotel", "footprint": rect(70, 318, 120, 30, 4), "storeys": 5, "height_m": 18},
        {"id": "hotel_b", "kind": "hotel", "footprint": rect(-150, 300, 96, 36, -6), "storeys": 4, "height_m": 16},
        {"id": "aquarium", "kind": "aquarium", "footprint": rect(130, -305, 46, 37, 0), "storeys": 2, "height_m": 11},
        {"id": "water_park", "kind": "water_park", "footprint": rect(-345, -40, 150, 148, 0), "storeys": 1, "height_m": 14,
         "note": "pools, slide towers, lazy river; 5.5 acres"},
    ]
    layout["backdrop"] = {"flower_bands": {"origin": [-520, 620], "size": [460, 440], "band_width_m": 18, "slope_deg": 9,
                                           "colors": ["red", "yellow", "orange", "pink", "white", "magenta", "coral"]}}
    zones_doc = {"note": "11 zones z01..z11, original names and themes. Boundaries are closed polygons [x, y] (last point joins first). "
                         "Hotspot = [x, y, height above terrain].", "zones": zones}
    hot = {z["id"]: z["hotspot"] for z in zones}
    order = ["z01", "z02", "z03", "z05", "z06", "z07", "z08", "z09", "z10", "z11"]
    tour, visits = [hot["z01"]], ["z01"]
    for zid in order[1:]:
        tour.append(hot[zid])
        visits.append(zid)
        if zid in ("z05", "z10"):
            tour.append(hot["z04"])                                     # pass the lagoon zone twice
            visits.append("z04")
    splines = {
        "note": "Shared splines for Blender (cinematic) and three.js (tour + ride mode). Points [x, y, h], h = metres above terrain.",
        "tour": {"id": "tour", "closed": True, "height_mode": "above_terrain", "points": tour, "visits": visits},
        "coasters": [coaster_loop(zid, nm, sc, pk, rng) for zid, nm, sc, pk in COASTERS],
        "boat_channels": [
            {"id": "boat_z04", "zone": "z04", "closed": True, "height_mode": "above_water",
             "points": [p + [0.0] for p in ellipse_ring(LAGOON["cx"], LAGOON["cy"], LAGOON["a"] - 12, LAGOON["b"] - 10, 20)]},
            centreline("boat_z05", water_rides, "Lantern Canal Glide"),
            centreline("boat_z11", water_rides, "Icefloe Drift"),
        ],
    }
    for path, doc in ((layout_path, layout), (os.path.join(ROOT, "data", "zones.json"), zones_doc),
                      (os.path.join(ROOT, "data", "splines.json"), splines)):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
    print(f"[gen_layout] site {layout['site_area_acres']} acres, zones {len(zones)}, coasters {len(splines['coasters'])}, "
          f"water rides {len(water_rides)}, tour pts {len(tour)}")


if __name__ == "__main__":
    build()
