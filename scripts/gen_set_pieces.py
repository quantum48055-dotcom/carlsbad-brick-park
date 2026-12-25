"""Author the zone set pieces of loops 30-34 (z07-z11) into data/layout.json: brick_forms and their detail
cameras are replaced by id, everything else is left alone. Original designs only; functions only.

  python3 scripts/gen_set_pieces.py
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAYOUT = os.path.join(ROOT, "data", "layout.json")


def cyl(name, colour, r, z0, z1, pri, centre=(0.0, 0.0), top=None, seg=40, **kw):
    part = {"name": name, "shape": "cylinder", "colour": colour, "radius_m": r, "z0_m": round(z0, 3),
            "z1_m": round(z1, 3), "segments": seg, "priority": pri, "centre_m": [round(c, 3) for c in centre]}
    if top is not None:
        part["radius_top_m"] = top
    part.update(kw)
    return part


def box(name, colour, size, z0, z1, pri, centre=(0.0, 0.0), yaw=0.0, shape="box", **kw):
    part = {"name": name, "shape": shape, "colour": colour, "size_m": list(size), "z0_m": round(z0, 3),
            "z1_m": round(z1, 3), "priority": pri, "centre_m": [round(c, 3) for c in centre], "yaw_deg": yaw}
    part.update(kw)
    return part


def ell(name, colour, radii, cz, pri, centre=(0.0, 0.0), yaw=0.0, pitch=0.0, **kw):
    part = {"name": name, "shape": "ellipsoid", "colour": colour, "radii_m": list(radii), "centre_z_m": round(cz, 3),
            "priority": pri, "centre_m": [round(c, 3) for c in centre], "yaw_deg": yaw, "pitch_deg": pitch}
    part.update(kw)
    return part


def form(fid, zone, centre, parts, note, lean=True, shell=2, embed=0.05, clear=(3.0, 6.0), reach=1, tidy=False):
    return {"id": fid, "zone": zone, "note": note, "centre": list(centre), "embed_m": embed, "shell_thickness": shell,
            "lean_support": lean, "presupport": True, "reach": reach, **({"tidy": True} if tidy else {}), "clearance_min_m": {"path_edge": clear[0], "tour": clear[1]}, "parts": parts}


def cam(cid, name, loc, target, note, lens=35):
    return {"id": cid, "name": name, "location": list(loc), "target": list(target), "lens_mm": lens, "note": note}


# ---------- z07 Glasshouse Gardens (loop 30) ----------

def glasshouse():
    r, wall, rz = 5.0, 2.64, 3.9
    bars = {"colour": "white", "count": 10, "width_m": 0.62}
    parts = [
        cyl("footing", "sand", r + 0.4, 0.0, 0.24, 1, seg=64),
        cyl("kerb", "white", r + 0.2, 0.24, 0.72, 2, seg=64),
        cyl("wall", "trans_aqua", r, 0.72, wall, 2, seg=64, ribs=bars),
        cyl("eave", "white", r + 0.2, wall, wall + 0.24, 3, seg=64),
        ell("dome", "trans_aqua", (r, r, rz), wall + 0.24, 2, z_min_m=wall + 0.24, seg=64, rings=32,
            ribs=dict(bars, rings_z_m=[wall + 0.24 + 0.24 * k for k in (4, 8, 12)])),
        cyl("lantern_base", "white", 1.3, wall + 0.24 + rz - 0.5, wall + 0.24 + rz, 4),
        cyl("lantern_glass", "trans_aqua", 1.1, wall + 0.24 + rz, wall + rz + 1.2, 4, ribs={"colour": "white", "count": 6, "width_m": 0.42}),
        cyl("lantern_roof", "green", 1.3, wall + rz + 1.2, wall + rz + 2.4, 5, top=0.3),
        cyl("finial", "yellow", 0.3, wall + rz + 2.4, wall + rz + 2.88, 6, seg=12),
    ]
    # entrance porch on the north side, toward the promenade
    y = r + 0.9
    parts += [
        box("porch_wall", "white", (2.4, 3.0), 0.0, 2.4, 6, (0.0, y)),
        box("porch_roof", "lavender", (3.2, 3.2), 2.4, 3.6, 7, (0.0, y), yaw=90.0, shape="gable"),
        box("porch_door", "dark_green", (1.2, 0.4), 0.24, 2.16, 8, (0.0, y + 1.4)),
        box("porch_step", "sand", (2.8, 0.8), 0.0, 0.24, 9, (0.0, y + 1.8)),
    ]
    return form("z07_glasshouse", "z07", (12.0, 176.0), parts,
                "Loop 30: original round glasshouse: see-through aqua panes between white glazing bars, low dome, "
                "roof lantern and a gabled porch facing the promenade.")


def glasshouse_bed():
    """Planting inside the glasshouse (a form of its own, seen through the panes)."""
    parts = [cyl("soil", "reddish_brown", 3.6, 0.0, 0.48, 1, seg=48), cyl("moss", "green", 3.3, 0.48, 0.72, 2, seg=48),
             cyl("palm_trunk", "reddish_brown", 0.42, 0.72, 3.0, 3, seg=12),
             cyl("palm_flare", "lime", 0.4, 2.4, 3.9, 3, top=1.6), ell("palm_crown", "lime", (1.7, 1.7, 1.0), 4.0, 4)]
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        c = (2.3 * math.cos(a), 2.3 * math.sin(a))
        parts.append(ell("shrub_%d" % k, ("pink", "orange", "red", "yellow", "coral")[k], (0.85, 0.85, 1.1), 1.2, 5, c))
    return form("z07_glasshouse_bed", "z07", (12.0, 176.0), parts, "Loop 30: raised bed, palm and shrubs under the dome.")


def tulip(fid, centre, colours, h, r):
    """Giant brick tulip: stem with two leaves, a tall steep-sided cup, three raised petal tips."""
    cup = 2.0 * r
    parts = [
        box("mound", "dark_green", (1.6, 1.6), 0.0, 0.48, 1),
        box("stem", "green", (0.8, 0.8), 0.24, h, 2),
        ell("leaf_a", "lime", (0.3, 0.9, 1.7), 1.3, 1, (0.0, 0.5)),
        ell("leaf_b", "lime", (0.3, 0.9, 1.4), 1.0, 1, (0.0, -0.5)),
        cyl("cup", colours[0], 0.6, h - 0.24, h - 0.24 + cup, 3, top=r),
        cyl("rim", colours[0], r, h - 0.24 + cup, h + cup + 0.24, 3),
    ]
    for k in range(3):
        a = 2 * math.pi * (k + 0.25) / 3
        parts.append(box("tip_%d" % k, colours[1], (0.8, 1.2), h + cup + 0.24, h + cup + 1.2, 4,
                         (0.5 * r * math.cos(a), 0.5 * r * math.sin(a)), shape="diamond", yaw=0.0,
                         mid_m=round(h + cup + 0.24, 3)))
    return form(fid, "z07", centre, parts, "Loop 30: original giant brick tulip with second-colour petal tips.")


def sunflower(fid, centre, petal, h, r):
    """Giant upright brick bloom facing the promenade: round petal disc with a scalloped crown, a domed eye."""
    cz = h + 0.8 * r
    parts = [
        box("mound", "dark_green", (1.6, 1.6), 0.0, 0.48, 1),
        box("stem", "green", (0.8, 0.8), 0.24, h, 2),
        ell("leaf", "lime", (0.9, 0.3, 1.2), 0.9, 1),
        box("sepal", "green", (0.8, 1.7 * r), h - 0.9, h + 1.4, 3, yaw=90.0, shape="diamond"),
        ell("disc", petal, (0.92 * r, 0.42, 0.92 * r), cz, 4),
        ell("eye", "yellow", (0.45 * r, 0.62, 0.45 * r), cz, 6),
    ]
    for k in range(5):
        a = math.pi * k / 4
        parts.append(ell("petal_%d" % k, petal, (0.36 * r, 0.42, 0.36 * r), cz + 0.86 * r * math.sin(a), 4,
                         (0.86 * r * math.cos(a), 0.0)))
    return form(fid, "z07", centre, parts, "Loop 30: original giant upright brick bloom.")


def zone07():
    forms = [glasshouse(), glasshouse_bed(),
             tulip("z07_tulip_a", (22.5, 184.0), ["pink", "coral"], 2.6, 1.1),
             tulip("z07_tulip_b", (21.0, 179.5), ["lavender", "magenta"], 2.2, 1.1),
             sunflower("z07_bloom_a", (6.0, 188.0), "white", 2.6, 1.7),
             sunflower("z07_bloom_b", (3.0, 184.5), "pink", 1.9, 1.4)]
    return forms, [cam("detail_glasshouse", "z07_glasshouse", (25.0, 199.5, 6.8), (12.5, 179.0, 2.9),
                       "Loop 30: Glasshouse Gardens from the promenade side, giant flowers in front of the glasshouse.")]


# ---------- z08 Alpine Cable Village (loop 31) ----------

def chalet_parts(prefix, c, w, d, wall, roof_h, walls, roof, yaw, balcony=True):
    """Steep-roofed chalet: stone base, timber walls, deep-eaved gable (ridge along local x), windows and a door on
    the gable front (local +y after yaw)."""
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    at = lambda x, y: (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)  # noqa: E731
    base = 0.96
    parts = [
        box(prefix + "base", "light_grey", (w, d), 0.0, base, 1, c, yaw),
        box(prefix + "walls", walls, (w, d), base, wall, 1, c, yaw),
        box(prefix + "gable", walls, (w, d), wall, wall + roof_h - 0.6, 2, c, yaw, shape="gable"),
        box(prefix + "roof", roof, (w, d + 0.8), wall, wall + roof_h, 0, c, yaw, shape="gable"),
        box(prefix + "chimney", "light_grey", (0.8, 0.8), wall, wall + roof_h + 0.48, 4, at(-0.25 * w, 0.2 * d), yaw),
    ]
    x = w / 2.0
    parts += [box(prefix + "door", "dark_green", (0.4, 1.0), 0.0, 2.16, 5, at(x - 0.1, 0.0), yaw)]
    for k, y in enumerate((-0.3 * d, 0.3 * d)):
        parts.append(box(prefix + "win_%d" % k, "yellow", (0.4, 0.8), 1.2, 2.16, 5, at(x - 0.1, y), yaw))
    if balcony:
        parts += [box(prefix + "balcony", "white", (0.8, 0.8 * d), wall - 0.48, wall + 0.24, 5, at(x, 0.0), yaw)]
        parts += [box(prefix + "loft", "yellow", (0.4, 0.8), wall + 0.48, wall + 1.44, 5, at(x - 0.1, 0.0), yaw)]
    return parts


def chalet(fid, centre, w, d, wall, roof_h, walls, roof, yaw):
    return dict(form(fid, "z08", centre, chalet_parts("", (0.0, 0.0), w, d, wall, roof_h, walls, roof, 0.0),
                     "Loop 31: original steep-roofed brick chalet with a stone base, balcony and lit windows.", reach=2), yaw_deg=yaw)


def cable_tower(fid, centre, h, yaw=0.0):
    """Gondola pylon: stone foot, square red mast with white bands, a crossarm on stepped brackets along local y."""
    parts = [
        box("foot", "light_grey", (2.4, 2.4), 0.0, 0.48, 1),
        box("foot_step", "light_grey", (2.0, 2.0), 0.48, 0.96, 1),
        box("mast", "red", (1.2, 1.2), 0.96, h, 2),
        box("cap", "red", (0.8, 0.8), h + 0.48, h + 0.96, 5),
    ]
    for k, w in enumerate((2.0, 2.8, 3.6)):              # bracket courses, two studs wider each
        parts.append(box("bracket_%d" % k, "red" if k % 2 else "white", (1.2, w), h - 0.96 + 0.48 * k, h - 0.48 + 0.48 * k, 4))
    for z in (0.3, 0.6):
        k = round(z * h / 0.24)
        parts.append(box("band_%d" % (z * 100), "white", (1.2, 1.2), k * 0.24, k * 0.24 + 0.48, 3))
    return dict(form(fid, "z08", centre, parts, "Loop 31: original gondola pylon.", reach=2), yaw_deg=yaw)


def pine(fid, centre, h, r, tiers=3):
    """Brick pine: short trunk, stacked skirts that each start narrower than the one below."""
    parts = [cyl("trunk", "brown", 0.4, 0.0, 0.24 * h, 1, seg=12)]
    z = 0.16 * h
    step = (h - z) / (tiers + 0.35)
    for k in range(tiers):
        rr = r * (1.0 - 0.25 * k)
        parts.append(cyl("skirt_up_%d" % k, "dark_green", 0.42 * rr, z + k * step, z + k * step + 0.45 * rr, 2, top=rr, seg=28))
        parts.append(cyl("skirt_%d" % k, "dark_green", rr, z + k * step + 0.45 * rr, z + (k + 1.35) * step, 2,
                         top=0.12 * r, seg=28))
    parts.append(cyl("snow", "white", 0.3, h - 0.5, h + 0.24, 4, seg=12))
    return form(fid, "z08", centre, parts, "Loop 31: brick pine.")


def cowbell_clock(centre):
    """Village clock: timber frame with a big brick cowbell under a clock house with a steep little roof."""
    parts = [
        box("plinth", "light_grey", (4.8, 2.8), 0.0, 0.48, 1),
        box("plinth_step", "light_grey", (4.4, 2.4), 0.48, 0.96, 1),
        box("post_l", "reddish_brown", (0.8, 1.2), 0.96, 5.04, 2, (-1.6, 0.0)),
        box("post_r", "reddish_brown", (0.8, 1.2), 0.96, 5.04, 2, (1.6, 0.0)),
        box("beam", "reddish_brown", (4.0, 1.2), 5.04, 5.52, 3),
        box("clock_wall", "white", (3.2, 1.2), 5.52, 7.92, 3),
        box("roof", "red", (2.0, 4.0), 7.92, 10.08, 4, yaw=90.0, shape="gable"),
        box("dial_frame", "black", (2.4, 0.4), 5.76, 7.68, 5, (0.0, 0.4)),
        box("dial", "white", (2.0, 0.4), 6.0, 7.44, 6, (0.0, 0.4)),
        box("hand_long", "black", (0.2, 0.4), 6.72, 7.44, 7, (0.1, 0.4)),
        box("hand_short", "black", (0.8, 0.4), 6.48, 6.72, 7, (-0.4, 0.4)),
        # the bell stands on its clapper stone, so the brick chain runs up from the plinth
        box("clapper", "dark_grey", (1.2, 1.2), 0.96, 1.68, 4),
        cyl("bell_lip", "orange", 1.1, 1.68, 2.16, 5, seg=28),
        cyl("bell", "yellow", 0.9, 2.16, 3.84, 4, seg=28),
        cyl("bell_top", "yellow", 0.7, 3.84, 4.32, 4, seg=28),
        box("strap", "brown", (0.4, 0.4), 4.32, 5.04, 4),
    ]
    return form("z08_cowbell_clock", "z08", centre, parts, "Loop 31: original cowbell clock in a timber frame.", reach=2)


def cable(zone, a, b, z, sag, cabins=(), color="black"):
    return {"kind": "cable", "zone": zone, "from": [a[0], a[1], z], "to": [b[0], b[1], z], "sag_m": sag,
            "color": color, "cabins": list(cabins)}


def zone08():
    forms = [cowbell_clock((112.0, 146.0)),
             chalet("z08_chalet_a", (101.5, 141.0), 6.4, 5.2, 3.12, 3.6, "reddish_brown", "white", 55.0),
             chalet("z08_chalet_b", (104.5, 128.5), 5.6, 4.4, 2.88, 3.12, "tan", "red", 75.0),
             chalet("z08_chalet_c", (118.5, 136.0), 5.6, 4.4, 2.88, 3.12, "white", "dark_green", 100.0),
             cable_tower("z08_pylon_a", (92.0, 135.0), 9.6, -15.3),
             cable_tower("z08_pylon_b", (125.0, 126.0), 9.6, -15.3),
             pine("z08_pine_a", (96.0, 148.0), 7.4, 1.9), pine("z08_pine_b", (110.0, 121.5), 7.4, 1.9),
             pine("z08_pine_c", (125.0, 143.5), 5.2, 1.5)]
    a, b = (92.0, 135.0), (125.0, 126.0)                 # pylon centres; the arms run across the line
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    nx, ny = -(b[1] - a[1]) / d * 1.5, (b[0] - a[0]) / d * 1.5
    props = [cable("z08", (a[0] + s * nx, a[1] + s * ny), (b[0] + s * nx, b[1] + s * ny), 10.12, 0.8, cabins)
             for s, cabins in ((1, ("red", "yellow", "medium_blue")), (-1, ("green", "orange")))]
    return forms, [cam("detail_alpine", "z08_alpine_village", (117.0, 166.0, 8.5), (109.0, 138.0, 3.2),
                       "Loop 31: Alpine Cable Village from the promenade: chalets, cowbell clock, gondola pylons and pines.")], props


# ---------- z09 Balloon Fair (loop 32) ----------

def balloon(fid, centre, colours, r, lift=2.16):
    """Moored hot-air balloon that stands on its basket: basket, four rope posts and a burner column carry the
    throat, the envelope opens in striped gores."""
    neck = lift + 0.72
    flare = 1.45 * r
    g = {"colours": colours, "count": 2 * len(colours) * (2 if len(colours) < 3 else 1)}
    parts = [
        box("deck", "tan", (2.4, 2.4), 0.0, 0.24, 1),
        box("basket", "reddish_brown", (1.6, 1.6), 0.24, 1.2, 2),
        box("basket_rim", "tan", (1.6, 1.6), 1.2, 1.44, 3),
        box("burner", "dark_grey", (0.8, 0.8), 1.44, neck, 3),
        cyl("throat", colours[0], 0.9, neck, neck + 0.48, 4, seg=24),
        cyl("flare", colours[0], 0.9, neck + 0.48, neck + 0.48 + flare, 4, top=0.96 * r, seg=48, gores=g),
        ell("crown", colours[0], (r, r, 1.02 * r), neck + 0.48 + flare, 3, gores=g, seg=48, rings=32,
            z_min_m=round(neck + 0.48 + flare, 3)),
        cyl("cap", "white", 0.7, neck + 0.24 + flare + 1.02 * r, neck + 0.72 + flare + 1.02 * r, 5, seg=16),
    ]
    for k, (x, y) in enumerate(((0.6, 0.6), (-0.6, 0.6), (-0.6, -0.6), (0.6, -0.6))):
        parts.append(box("rope_%d" % k, "tan", (0.4, 0.4), 1.2, neck, 2, (x, y)))
    return form(fid, "z09", centre, parts, "Loop 32: original moored hot-air balloon with striped brick gores.", tidy=True)


def basket_wheel(centre, yaw):
    """Observation wheel (plane = local y-z): rim, ten spokes, two A-frames, small balloons as cabins."""
    R, hub = 4.8, 6.0
    colours = ("red", "yellow", "medium_blue", "magenta", "orange", "lime", "azure", "coral")
    parts = [
        box("base", "light_grey", (4.0, 7.2), 0.0, 0.48, 1),
        box("station", "tan", (1.6, 4.4), 0.48, 0.96, 1), box("station_top", "sand", (1.6, 3.6), 0.96, 1.44, 1),
        {"name": "rim", "shape": "disc", "colour": "white", "size_m": [0.8, 0.0], "radius_m": R, "centre_z_m": hub, "priority": 2},
        {"name": "rim_hole", "shape": "disc", "colour": "white", "carve": True, "size_m": [0.8, 0.0], "radius_m": R - 0.62,
         "centre_z_m": hub, "priority": 3},
        {"name": "hub", "shape": "disc", "colour": "red", "size_m": [2.8, 0.0], "radius_m": 0.72, "centre_z_m": hub, "priority": 7},
    ]
    for k in (-2, -1, 0, 1, 2):                          # no level spoke: it would need a wall of supports
        parts.append(box("spoke_%d" % (k + 2), "light_grey", (0.4, 0.42), hub - R + 0.2, hub + R - 0.2, 4,
                         roll_deg=30.0 * k, pivot_m=[0.0, hub]))
    for sx in (-1.0, 1.0):
        for sg in (-1, 1):
            parts.append(box("leg_%d%d" % (sx > 0, sg > 0), "red", (0.6, 0.62), 0.24, hub + 0.2, 6, (sx, 0.0),
                             roll_deg=22.0 * sg, pivot_m=[0.0, hub]))
    for k in range(8):
        a = math.pi / 4 * k + math.pi / 8
        y, z = R * math.cos(a), hub + R * math.sin(a)
        parts.append(ell("cabin_%d" % k, colours[k], (0.72, 0.8, 0.84), z + 0.2, 8, (0.0, y), seg=20, rings=12))
        parts.append(box("cabin_basket_%d" % k, "tan", (0.8, 0.8), z - (0.66 if z < hub else 1.0), z - 0.4, 7,
                         (0.0, y * (0.92 if z < hub else 1.0))))   # lower baskets sit in on the rim
    return dict(form("z09_basket_wheel", "z09", centre, parts, "Loop 32: original observation wheel whose cabins are little balloons.", reach=3, tidy=True),
                yaw_deg=yaw, trim=True)


def tent(fid, centre, colours, r, wall=1.92, roof=2.4):
    g = {"colours": colours, "count": 8}
    parts = [
        cyl("wall", "white", r, 0.0, wall, 1, seg=48, gores=g),
        cyl("valance", colours[0], r + 0.2, wall, wall + 0.24, 3, seg=48),
        cyl("roof", colours[0], r + 0.2, wall + 0.24, wall + roof, 2, top=0.4, seg=48, gores=g),
        cyl("pole", "yellow", 0.3, wall + roof, wall + roof + 0.96, 4, seg=12),
        box("door", "dark_blue", (0.6, 1.2), 0.0, 1.68, 5, (-r + 0.2, 0.0)),
    ]
    return form(fid, "z09", centre, parts, "Loop 32: original striped fair tent.", tidy=True)


def bunting(zone, a, b, za, zb, colours, sag=0.8):
    return {"kind": "cable", "zone": zone, "from": [a[0], a[1], za], "to": [b[0], b[1], zb], "sag_m": sag,
            "color": "white", "radius_m": 0.03, "flags": list(colours)}


def zone09():
    forms = [basket_wheel((157.0, 49.0), -22.0),
             balloon("z09_balloon_a", (170.0, 55.5), ["yellow", "magenta"], 2.6),
             balloon("z09_balloon_b", (163.0, 37.5), ["orange", "white", "medium_blue"], 2.3),
             balloon("z09_balloon_c", (151.0, 58.5), ["red", "yellow", "lime", "medium_blue"], 2.5),
             tent("z09_tent_a", (172.0, 42.5), ["red", "white"], 2.2),
             tent("z09_tent_b", (149.0, 38.5), ["medium_blue", "yellow"], 2.4)]
    flags = ("red", "yellow", "medium_blue", "magenta", "lime", "orange")
    props = [bunting("z09", (172.0, 42.5), (163.0, 37.5), 5.2, 3.0, flags, 0.4),
             bunting("z09", (172.0, 42.5), (170.0, 55.5), 5.2, 3.0, flags, 0.5)]
    return forms, [cam("detail_balloons", "z09_balloon_fair", (191.0, 39.0, 9.0), (160.5, 48.5, 4.6),
                       "Loop 32: Balloon Fair from the promenade: moored balloons, basket wheel, striped tents.")], props


# ---------- z10 Windmill Polder (loop 33) ----------

def windmill(fid, centre, yaw, k, body, bands, cap):
    """Gallery windmill (k = size): broad base drum, gallery, tapered tower with rings, domed cap and four sails
    whose lower tips stand on the gallery, so every brick has a way down."""
    base, gal = 2.64 * k, 2.7 * k + 0.35
    ln = 3.9 * k                                          # sail length; the lower tips just reach the gallery
    top, hub = base + 4.8 * k, base + 0.3 + 0.71 * ln
    front = 1.9 * k + 0.5                                 # sail plane, clear of the tower
    parts = [
        cyl("drum", body, 2.7 * k, 0.0, base, 1, seg=48),
        box("porch", body, (5.6 * k, 1.2), 0.0, base, 1, (0.0, front)),
        box("porch_foot", "light_grey", (5.6 * k, 1.2), 0.0, 0.48, 2, (0.0, front)),
        cyl("plinth", "light_grey", 2.7 * k, 0.0, 0.48, 2, seg=48),
        cyl("gallery", "reddish_brown", gal, base, base + 0.24, 3, seg=48),
        cyl("tower", body, 2.0 * k, base + 0.24, top, 2, top=1.35 * k, seg=48),
        cyl("cap_ring", "white", 1.45 * k, top, top + 0.24, 4, seg=40),
        ell("cap", cap, (1.45 * k, 1.45 * k, 1.3 * k), top + 0.24, 4, z_min_m=round(top + 0.24, 3), seg=40, rings=24),
        box("door", "dark_green", (1.2, 0.4), 0.0, 1.92, 5, (0.0, front + 0.4)),
        box("sail_foot", "reddish_brown", (6.0 * k, 1.6), base, base + 0.24, 4, (0.0, front)),
        box("axle", "dark_grey", (0.8, front), hub - 0.36, hub + 0.36, 6, (0.0, front / 2.0)),
    ]
    for i, z in enumerate((0.35, 0.7)):
        zz = base + z * (top - base)
        parts.append(cyl("band_%d" % i, bands, 2.0 * k - (0.65 * k) * z + 0.05, zz, zz + 0.48, 3, seg=48))
    for s in (-1, 1):
        parts.append(box("window_%d" % (s > 0), "yellow", (0.8, 0.4), 0.96, 1.68, 5, (s * 1.8 * k, front + 0.4)))
    # sails: a red spar with white cloth on both sides
    for i, a in enumerate((45.0, -45.0, 135.0, -135.0)):
        parts.append(box("spar_%d" % i, "red", (0.4, 0.62), hub, hub + ln, 8, (0.0, front), yaw=90.0,
                         roll_deg=a, pivot_m=[0.0, hub]))
        parts.append(box("cloth_%d" % i, "white", (0.4, 1.7 * k), hub + 0.3 * ln, hub + (0.84 if abs(a) > 90 else 1.0) * ln, 7, (0.0, front), yaw=90.0,
                         roll_deg=a, pivot_m=[0.0, hub]))
    return dict(form(fid, "z10", centre, parts, "Loop 33: original gallery windmill with brick sails.", reach=2, tidy=True),
                yaw_deg=yaw, trim=True)


def tulip_rows(fid, centre, yaw, colours, length, gap=1.2):
    """Low flower rows: a leafy course with a toothed course of blooms on top."""
    parts = []
    for i, c in enumerate(colours):
        x = (i - (len(colours) - 1) / 2.0) * gap
        parts.append(box("leaf_%d" % i, "green", (0.6, length), 0.0, 0.48, 1, (x, 0.0)))
        n = int(length / 0.8)
        for j in range(n):
            parts.append(box("bloom_%d_%d" % (i, j), c, (0.4, 0.4), 0.48, 0.96, 2,
                             (x, (j - (n - 1) / 2.0) * 0.8)))
    return dict(form(fid, "z10", centre, parts, "Loop 33: strip of brick tulips.", reach=2, tidy=True), yaw_deg=yaw)


def hump_bridge(fid, centre, yaw):
    """Little humpback bridge across the canal (runs along local y)."""
    parts = [
        box("deck", "white", (2.4, 6.4), 0.0, 1.44, 1, shape="gable", eave_m=0.48),
        {"name": "arch", "shape": "disc", "colour": "white", "carve": True, "size_m": [2.4, 0.0], "radius_m": 0.95, "centre_z_m": 0.0, "priority": 5},
    ]
    for s in (-1, 1):
        for j, y in enumerate((-2.4, -1.2, 0.0, 1.2, 2.4)):
            parts.append(box("post_%d%d" % (s > 0, j), "red", (0.4, 0.4), 1.2 if y == 0 else 0.72, 2.4 if y == 0 else 1.92, 6, (s * 1.0, y)))
        parts.append(box("rail_%d" % (s > 0), "red", (0.4, 5.2), 1.68, 1.92, 6, (s * 1.0, 0.0)))
    return dict(form(fid, "z10", centre, parts, "Loop 33: original humpback canal bridge.", reach=2, tidy=True), yaw_deg=yaw, trim=True)


def sheet(zone, centre, rect, yaw, color="azure", rim="light_grey"):
    return {"kind": "sheet", "zone": zone, "centre": list(centre), "rect": list(rect), "yaw_deg": yaw, "color": color,
            "rim_color": rim, "rim_m": 0.4, "lift_m": 0.1}


def zone10():
    t = 82.0                                               # canal direction, across the view from the promenade
    forms = [windmill("z10_windmill_a", (166.0, -59.5), -72.0, 1.0, "white", "medium_blue", "red"),
             windmill("z10_windmill_b", (157.0, -46.0), -80.0, 0.85, "sand", "red", "dark_blue"),
             hump_bridge("z10_bridge", (174.0, -53.0), t - 90.0),
             tulip_rows("z10_tulips_a", (179.5, -59.5), t - 90.0, ["red", "yellow", "pink", "white"], 9.6),
             tulip_rows("z10_tulips_b", (170.5, -46.0), t - 90.0, ["magenta", "orange", "yellow"], 8.0)]
    props = [sheet("z10", (174.0, -53.0), (30.0, 2.4), t)]
    return forms, [cam("detail_windmill", "z10_windmill_polder", (193.0, -47.5, 8.0), (168.5, -54.5, 2.6),
                       "Loop 33: Windmill Polder from the promenade: windmills, canal with a bridge, tulip rows.")], props


# ---------- z11 Frost Hollow (loop 34) ----------

def snowman(fid, centre, yaw):
    """Big brick snowman: three flattened snowballs, striped scarf, top hat, stick arms, carrot nose (+y front)."""
    parts = [
        cyl("drift", "white", 1.9, 0.0, 0.48, 1, seg=40),
        ell("ball_a", "white", (1.75, 1.75, 1.7), 1.5, 2, seg=40), ell("ball_b", "white", (1.3, 1.3, 1.3), 3.75, 2, seg=36),
        cyl("scarf", "red", 1.05, 4.56, 5.04, 4, seg=32), box("scarf_end", "red", (0.6, 0.4), 3.12, 4.8, 5, (0.5, 1.2)),
        ell("head", "white", (1.0, 1.0, 1.0), 5.7, 3, seg=32),
        cyl("brim", "black", 1.2, 6.48, 6.72, 6, seg=32), cyl("hat", "black", 0.8, 6.72, 7.92, 6, seg=28),
        cyl("hat_band", "medium_blue", 0.8, 6.72, 6.96, 7, seg=28),
        box("nose", "orange", (0.4, 1.6), 5.52, 5.76, 8, (0.0, 0.7)),
    ]
    for s in (-1, 1):
        parts.append(box("eye_%d" % (s > 0), "black", (0.4, 0.8), 6.0, 6.24, 8, (s * 0.4, 0.6)))
    for k, z in enumerate((3.12, 3.84)):
        parts.append(box("button_%d" % k, "black", (0.4, 0.4), z, z + 0.24, 8, (0.0, 1.2)))
    return dict(form(fid, "z11", centre, parts, "Loop 34: original brick snowman.", tidy=True), yaw_deg=yaw)


def igloo(fid, centre, yaw, r=2.6):
    """Igloo with bluish block courses and an entrance tunnel along +y."""
    ring = {"colour": "medium_blue", "count": 1, "width_m": -1.0, "rings_z_m": [0.96, 1.92]}
    parts = [
        cyl("wall", "white", r, 0.0, 0.72, 1, seg=48), ell("dome", "white", (r, r, 0.95 * r), 0.72, 1, seg=48, rings=24, z_min_m=0.72, ribs=ring),
        {"name": "tunnel", "shape": "disc", "colour": "white", "size_m": [2.4, 0.0], "radius_m": 1.3, "centre_z_m": 0.48,
         "priority": 2, "centre_m": [0.0, r + 0.2], "yaw_deg": 90.0},
        {"name": "tunnel_hole", "shape": "disc", "colour": "white", "carve": True, "size_m": [1.6, 0.0], "radius_m": 0.85,
         "centre_z_m": 0.48, "priority": 4, "centre_m": [0.0, r + 0.8], "yaw_deg": 90.0},
        box("dark", "dark_blue", (1.4, 0.4), 0.0, 1.2, 3, (0.0, r - 0.2)),
    ]
    return dict(form(fid, "z11", centre, parts, "Loop 34: original brick igloo.", reach=2, tidy=True), yaw_deg=yaw)


def ice_spires(fid, centre, yaw=0.0):
    """Cluster of separate ice crystals: straight six-sided shafts that end in long points, on a low snow mound."""
    parts = [cyl("mound", "white", 2.4, 0.0, 0.24, 1, seg=32), cyl("mound_top", "white", 2.0, 0.24, 0.48, 1, seg=32)]
    for k, (x, y, r, h) in enumerate(((0.0, 0.0, 0.7, 5.76), (1.3, 0.5, 0.5, 3.84), (-1.2, 0.7, 0.5, 4.56), (0.6, -1.3, 0.5, 3.12), (-1.0, -1.0, 0.5, 2.64))):
        parts.append(cyl("shaft_%d" % k, "ice_blue", r, 0.24, round(0.55 * h, 2), 2, (x, y), seg=6))
        parts.append(cyl("point_%d" % k, "ice_blue", r, round(0.55 * h, 2), h, 2, (x, y), top=0.12, seg=6))
        parts.append(box("glint_%d" % k, "white", (0.2, 0.2), h - 0.24, h + 0.24, 3, (x + 0.1, y + 0.1)))
    return dict(form(fid, "z11", centre, parts, "Loop 34: original ice crystals.", tidy=True), trim=True, yaw_deg=yaw)


def festive_fir(fid, centre, h, r):
    """Snowy fir in a red tub: three skirts that flare one stud a layer, snow rims, baubles, a yellow top block."""
    tub, tier = 0.72, (h - 0.72 - 0.24) / 3
    radii = [r, 0.77 * r, 0.54 * r]
    parts = [cyl("tub", "red", r - 0.4, 0.0, tub, 1, seg=32), cyl("tub_rim", "white", r - 0.4, 0.48, tub, 2, seg=32)]
    for k, rr in enumerate(radii):
        z = round((tub + k * tier) / 0.24) * 0.24
        z1 = round((tub + 0.48 + (k + 1) * tier) / 0.24) * 0.24
        top = radii[k + 1] - 0.4 if k < 2 else 0.35
        parts.append(cyl("flare_%d" % k, "dark_green", rr - 0.4, z, z + 0.48, 2, top=rr, seg=32))
        parts.append(cyl("skirt_%d" % k, "dark_green", rr, z + 0.48, z1 + 0.02, 2, top=top, seg=32))
        parts.append(cyl("snow_%d" % k, "white", rr, z + 0.48, z + 0.72, 3, top=rr * 0.95, seg=32))
        for q in range(5):
            a = 2 * math.pi * q / 5 + 0.7 * k
            parts.append(box("bauble_%d_%d" % (k, q), ("red", "yellow", "medium_blue")[(q + k) % 3], (0.4, 0.4), z + 0.72, z + 1.2, 5,
                             (0.8 * rr * math.cos(a), 0.8 * rr * math.sin(a))))
    parts.append(box("star", "yellow", (0.6, 0.6), h - 0.3, h + 0.66, 6))
    return dict(form(fid, "z11", centre, parts, "Loop 34: original decorated winter fir.", tidy=True, reach=2), trim=True)


def snow_cabin(fid, centre, w, d, wall, roof_h, walls, yaw):
    c = chalet(fid, centre, w, d, wall, roof_h, walls, "white", yaw)
    c.update(zone="z11", note="Loop 34: snow-roofed cabin of the winter village.", tidy=True)
    return c


def zone11():
    forms = [snowman("z11_snowman", (107.5, -149.5), -140.0),
             igloo("z11_igloo", (99.0, -151.0), -105.0),
             ice_spires("z11_ice_spires", (95.5, -141.5)),
             festive_fir("z11_fir", (101.0, -135.5), 7.4, 1.8),
             snow_cabin("z11_cabin_a", (112.5, -138.0), 5.6, 4.4, 2.88, 3.12, "red", -85.0),
             snow_cabin("z11_cabin_b", (89.5, -147.5), 5.2, 4.4, 2.88, 3.12, "medium_blue", -25.0)]
    props = [{"kind": "sheet", "zone": "z11", "centre": [101.5, -143.0], "rect": [11.0, 7.0], "yaw_deg": 35.0,
              "color": "ice_blue", "rim_color": "azure", "rim_m": 0.5, "lift_m": 0.1}]
    props += [{"kind": "sheet", "zone": "z11", "centre": [x, y], "radius_m": r, "color": "white", "rim_color": "white", "rim_m": 0.4,
               "rim_up_m": 0.0, "lift_m": lift} for x, y, r, lift in ((101.5, -143.0, 9.6, 0.04), (108.0, -149.5, 4.2, 0.05), (97.5, -150.5, 5.0, 0.06),
                                                                      (110.5, -138.5, 5.0, 0.05), (90.5, -146.5, 4.6, 0.05))]   # snow on the lawn
    return forms, [cam("detail_frost", "z11_frost_hollow", (111.0, -165.5, 8.0), (102.0, -144.5, 2.4),
                       "Loop 34: Frost Hollow from the promenade: snowman, igloo, ice crystals, decorated fir, cabins, rink.")], props


# ---------- planting species (loop 35), placed by scripts/gen_scatter.py ----------

def round_tree(trunk, h, r, leaf, fruit=None):
    parts = [box("trunk", "reddish_brown", (0.8, 0.8), 0.0, h, 1),
             cyl("flare", leaf, 0.55, h - 0.24, h + 1.15 * r, 2, top=r, seg=20), ell("dome", leaf, (r, r, 0.85 * r), h + 1.15 * r, 2, seg=24, rings=14)]
    if fruit:
        for k in range(7):
            a = 2.4 * k
            parts.append(box("fruit_%d" % k, fruit, (0.4, 0.4), round(h + (1.15 + 0.08 * k) * r, 2), round(h + (1.15 + 0.08 * k) * r + 0.48, 2), 3,
                             (0.88 * r * math.cos(a), 0.88 * r * math.sin(a))))
    return parts


def species():
    make = lambda parts, **kw: dict({"shell_thickness": 2, "lean_support": True, "presupport": True, "tidy": True, "reach": 1,  # noqa: E731
                                     "parts": parts}, **kw)
    flowers = []
    for k in range(5):                                     # one flower brick each, sitting in the top of the bush
        x, y = 0.6 * math.cos(1.26 * k), 0.6 * math.sin(1.26 * k)
        z = round((0.15 + 0.7 * math.sqrt(1.0 - (x * x + y * y) / 0.81)) / 0.24) * 0.24
        flowers.append(box("flower_%d" % k, ("yellow", "red", "white", "magenta", "orange")[k], (0.4, 0.4), z - 0.24, z + 0.24 * (k % 2), 3, (x, y)))
    return {
        "note": "Loop 35: brick forms packed once and instanced over the park (data/scatter.json). Bricks and floating bricks are reported per species.",
        "palm_tall": {"palm": {"trunk_layers": 26, "tiers": 2}}, "palm_small": {"palm": {"trunk_layers": 12, "tiers": 2}},
        "tree_round": make(round_tree(1, 1.92, 1.4, "green")), "tree_lime": make(round_tree(1, 1.2, 1.2, "lime")),
        "tree_blossom": make(round_tree(1, 1.44, 1.3, "pink", "white")),
        "shrub": make([ell("bush", "dark_green", (0.9, 0.9, 0.85), 0.3, 1, seg=20, rings=12)], shell_thickness=3),
        "shrub_flower": make([ell("bush", "green", (0.9, 0.9, 0.7), 0.15, 1, seg=20, rings=12)] + flowers, shell_thickness=3),
    }


SETS = {"z07": zone07, "z08": zone08, "z09": zone09, "z10": zone10, "z11": zone11}


def ground_z(layout, x, y):
    """Terrace height under a camera, so set-piece cameras are authored in metres above the lawn."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, "build"))
    import common
    import terrain
    return terrain.height_at(common.load_all_data(), x, y)


def dump_layout(layout):
    """Readable but compact JSON: one line per value or list item, brick forms with one line per part."""
    one = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    rows = []
    for key, val in layout.items():
        if isinstance(val, list) and val and isinstance(val[0], dict):
            items = []
            for it in val:
                if "parts" in it:
                    head = one({k: v for k, v in it.items() if k != "parts"})[:-1]
                    items.append("  " + head + ', "parts": [\n   ' + ",\n   ".join(one(p) for p in it["parts"]) + "]}")
                else:
                    items.append("  " + one(it))
            rows.append(" %s: [\n%s\n ]" % (one(key), ",\n".join(items)))
        elif isinstance(val, dict) and len(one(val)) > 160:
            rows.append(" %s: {\n%s\n }" % (one(key), ",\n".join("  %s: %s" % (one(k), one(v)) for k, v in val.items())))
        else:
            rows.append(" %s: %s" % (one(key), one(val)))
    return "{\n" + ",\n".join(rows) + "\n}\n"


def write_sets():
    with open(LAYOUT, encoding="utf-8") as f:
        layout = json.load(f)
    for zone, make in SETS.items():
        forms, cams, *rest = make()
        props = rest[0] if rest else []
        layout["props"] = [p for p in layout.get("props", []) if p["zone"] != zone] + props
        gz = ground_z(layout, *forms[0]["centre"])
        for c in cams:
            c["location"][2] = round(c["location"][2] + gz, 2)
            c["target"][2] = round(c["target"][2] + gz, 2)
        prefix = zone + "_"
        layout["brick_forms"] = [i for i in layout["brick_forms"] if not i["id"].startswith(prefix)]
        for key, items in (("brick_forms", forms), ("detail_cameras", cams)):
            ids = {i["id"] for i in items}
            layout[key] = [i for i in layout.get(key, []) if i["id"] not in ids] + items
        print(zone, len(forms), "forms, ground", round(gz, 2))
    layout["scatter_species"] = species()
    with open(LAYOUT, "w", encoding="utf-8") as f:
        f.write(dump_layout(layout))


if __name__ == "__main__":
    write_sets()
