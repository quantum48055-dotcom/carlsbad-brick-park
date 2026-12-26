"""Author the fairground of 2026-12 into data/rides.json: fourteen new original rides, their brick forms, how they move, and
the boats, trains and cars that run on tracks. Read by the Blender build (build/fair.py), the Cycles films
(render/moving.py) and the viewer (web/fair.js), so all three show the same ride at the same second.

  forms    brick forms packed by build/brickify.py; "moving" ones become one mesh each, with the origin where the ride holds
           them, "static" ones stand in the park like every other set piece (colour "tint" = painted per copy)
  rides    centre, turn and movement; every moving form has a "chain" of moves and turns (build/ridemotion.py explains it)
  tracks   coaster, flume, canals and monorail: control points [x, y, height above ground]; the build samples them

  python3 scripts/gen_rides.py
Functions only; original designs only.
"""
import json
import math
import os

from gen_set_pieces import ROOT, box, cyl, ell, form

KITE = ["red", "yellow", "medium_blue", "lime"]
BRIGHT = ["red", "yellow", "medium_blue", "lime", "orange", "magenta", "azure", "coral"]


def gores(colours, count, offset=0.0):
    return {"colours": colours, "count": count, "offset_deg": offset}


def moving(fid, parts, rods=(), **kw):
    f = form(fid, None, (0.0, 0.0), parts, "", **{"tidy": True, "reach": 2, **kw})
    for k in ("zone", "centre", "note", "embed_m", "clearance_min_m"):
        f.pop(k)
    if rods:
        f["rods"] = [list(r) for r in rods]
    return f


def static(fid, zone, centre, parts, yaw=0.0, **kw):
    f = form(fid, zone, centre, parts, "New ride, 2026-12.", **{"tidy": True, "reach": 2, **kw})
    return dict(f, yaw_deg=yaw, trim=True)


def disc(name, colour, width, r, cz, pri, centre=(0.0, 0.0), yaw=0.0, **kw):
    return dict({"name": name, "shape": "disc", "colour": colour, "size_m": [width, 0.0], "radius_m": r, "centre_z_m": cz,
                 "priority": pri, "centre_m": list(centre), "yaw_deg": yaw}, **kw)


def carve(part):
    return dict(part, carve=True)


def ring(k, n, r, offset=0.0):
    a = math.radians(360.0 * k / n + offset)
    return r * math.cos(a), r * math.sin(a)


# ---------- the standing rides ----------

def horizon_wheel():
    """Observation wheel by the lagoon: two brick rims, sixteen cabins that stay level."""
    c, yaw, axle, r = (-31.0, -66.0), -62.0, 16.56, 13.6
    rim = [cyl("rim", "white", r, 0.0, 0.72, 1, seg=96, gores=gores(["white", "red"], 32)), carve(cyl("rim_hole", "white", r - 0.9, 0.0, 0.72, 2, seg=96)),
           cyl("ring", "white", 7.0, 0.0, 0.48, 3, seg=72), carve(cyl("ring_hole", "white", 6.4, 0.0, 0.48, 4, seg=72)),
           cyl("hub", "red", 1.7, 0.0, 0.96, 8, seg=40), cyl("hub_cap", "yellow", 0.9, 0.96, 1.2, 9, seg=28)]
    rim += [box("spoke_%d" % k, "light_grey", (2 * r - 0.8, 0.6), 0.0, 0.48, 5, yaw=22.5 * k) for k in range(8)]
    cabin = [cyl("floor", "dark_grey", 0.95, 0.0, 0.24, 1, seg=28), cyl("wall", "tint", 0.95, 0.24, 1.2, 2, top=1.15, seg=28),
             carve(cyl("room", "tint", 0.75, 0.48, 1.3, 3, seg=24)), cyl("top_ring", "white", 0.95, 2.16, 2.4, 7, seg=28), carve(cyl("sky", "white", 0.75, 2.16, 2.4, 8, seg=24))]
    cabin_roof = [cyl("roof", "tint", 1.2, 0.0, 0.72, 4, top=0.5, seg=28), cyl("knob", "white", 0.35, 0.72, 1.2, 5, seg=16)]
    cabin += [box("post_%d" % k, "white", (0.2, 0.2), 1.2, 2.4, 6, ring(k, 4, 0.92, 45.0)) for k in range(4)]
    legs = [box("base", "light_grey", (8.0, 13.6), 0.0, 0.48, 1), box("deck", "sand", (3.2, 7.2), 0.48, 0.96, 1)]
    for s in (-1, 1):
        for a in (-20.0, 20.0):
            legs.append(box("leg_%d_%d" % (s, a), "medium_blue", (0.8, 1.0), 0.24, axle + 0.5, 6, (s * 3.0, 0.0), roll_deg=a, pivot_m=[0.0, axle]))
        legs.append(box("tie_%d" % s, "white", (0.8, 6.0), 7.2, 7.68, 5, (s * 3.0, 0.0)))
        legs.append(disc("boss_%d" % s, "yellow", 1.2, 1.0, axle, 8, (s * 3.0, 0.0)))
    return {
        "id": "horizon_wheel", "name": "Horizon Wheel", "zone": "z04", "what": "Observation wheel, 31 m high", "centre": c, "yaw_deg": yaw, "clear_m": 16.5,
        "signals": {"spin": {"type": "turn", "period": 80.0}},
        "parts": [
            {"form": "wheel_rim", "chain": [["move", "x", 0, axle], ["turn", "x", ["spin"]], ["turn", "y", 90.0], ["move", 0, 0, -0.36]],
             "copies": [{"x": -1.7}, {"x": 1.7}]},
            {"form": "wheel_cabin", "chain": [["move", 0, 0, axle], ["turn", "x", ["spin", "a"]], ["move", 0, r - 0.4, 0], ["turn", "x", [["spin", -1.0], ["a", -1.0]]], ["move", 0, 0, -3.36]],
             "copies": [{"a": 22.5 * k, "tint": BRIGHT[k % 8]} for k in range(16)]},
            {"form": "wheel_cabin_roof", "chain": [["move", 0, 0, axle], ["turn", "x", ["spin", "a"]], ["move", 0, r - 0.4, 0], ["turn", "x", [["spin", -1.0], ["a", -1.0]]], ["move", 0, 0, -0.96]],
             "copies": [{"a": 22.5 * k, "tint": BRIGHT[k % 8]} for k in range(16)]}],
        "axle": {"from": [-3.4, 0, axle], "to": [3.4, 0, axle], "r": 0.35, "color": "dark_grey"},
        "seat": {"part": 1, "copy": 3, "eye": [0.0, 0.0, 1.75], "look_deg": 132.0},
    }, [moving("wheel_rim", rim), moving("wheel_cabin", cabin), moving("wheel_cabin_roof", cabin_roof, shell=3)], [static("z04_ride_wheel_legs", "z04", c, legs, yaw, reach=3)]


def orchard_carousel():
    """Carousel whose mounts are oranges, lemons, limes and apples."""
    c = (-95.0, -162.0)
    top = [cyl("platform", "sand", 5.8, 0.0, 0.48, 1, seg=64, gores=gores(["sand", "tan"], 24)), cyl("drum", "white", 1.4, 0.48, 4.8, 2, seg=36, gores=gores(["white", "orange"], 12))]
    # the roof is a form of its own that rests on drum and poles, so its bricks need no props from the floor
    roof = [cyl("eave", "white", 6.0, 0.0, 0.24, 3, seg=64), cyl("roof", "orange", 6.0, 0.24, 2.64, 3, top=0.7, seg=64, gores=gores(["orange", "white", "lime", "white"], 16)),
            ell("orange", "orange", (0.8, 0.8, 0.75), 3.2, 4, seg=24, rings=14), box("leaf", "green", (0.8, 0.4), 3.84, 4.08, 5, (0.3, 0.0))]
    top += [box("pole_%d" % k, "yellow", (0.2, 0.2), 0.48, 4.8, 6, ring(k, 12, 4.7)) for k in range(12)]
    top += [box("inner_pole_%d" % k, "yellow", (0.2, 0.2), 0.48, 4.8, 6, ring(k, 6, 2.9, 30.0)) for k in range(6)]
    fruit = [ell("fruit", "tint", (0.66, 0.66, 0.62), 0.62, 1, seg=28, rings=16), carve(box("saddle", "tint", (0.6, 1.4), 0.84, 1.5, 2, (0.05, 0.0))),
             box("stalk", "reddish_brown", (0.2, 0.2), 0.72, 1.44, 3, (0.4, 0.0)), box("leaf", "green", (0.4, 0.4), 1.2, 1.44, 3, (0.5, 0.2))]
    base = [cyl("step", "light_grey", 6.8, 0.0, 0.24, 1, seg=72), cyl("ring", "reddish_brown", 6.2, 0.24, 0.48, 1, seg=72), carve(cyl("under", "white", 4.8, 0.0, 0.48, 2, seg=64))]   # nothing under the platform
    chain = [["move", 0, 0, 0.53], ["turn", "z", ["spin", "a"]], ["move", "r", 0, 0.45], ["move", 0, 0, [["bob", 0.32]]], ["turn", "z", 90.0], ["move", 0, 0, 0]]
    fruits = ["orange", "yellow", "lime", "red"]
    return {
        "id": "orchard_carousel", "name": "Orchard Carousel", "zone": "z02", "what": "Carousel of giant fruit", "centre": c, "yaw_deg": 0.0, "clear_m": 9.0,
        "signals": {"spin": {"type": "turn", "period": 18.0}, "bob": {"type": "sine", "period": 3.0, "phase": "p"}},
        "parts": [{"form": "carousel_top", "chain": [["move", 0, 0, 0.5], ["turn", "z", ["spin"]]], "copies": [{}]},
                  {"form": "carousel_fruit", "chain": chain,
                   "copies": [{"a": 30.0 * k, "r": 4.7, "p": 0.25 * (k % 4), "tint": fruits[k % 4]} for k in range(12)] +
                             [{"a": 60.0 * k + 30.0, "r": 2.9, "p": 0.5 * (k % 2), "tint": fruits[(k + 1) % 4]} for k in range(6)]},
                  {"form": "carousel_roof", "chain": [["move", 0, 0, 5.3], ["turn", "z", ["spin"]]], "copies": [{}]}],
        "seat": {"part": 1, "copy": 0, "eye": [0.0, 0.0, 1.75], "look_deg": 0.0},
    }, [moving("carousel_top", top, reach=3), moving("carousel_roof", roof), moving("carousel_fruit", fruit, shell=3)], [static("z02_ride_carousel_base", "z02", c, base)]


def ribbon_swings():
    """Chair swings under a kite-coloured canopy; the chairs lean out as the canopy speeds up."""
    c, h, rope = (-186.0, -30.0), 8.4, 5.2
    top = [cyl("flare", "white", 1.4, 0.0, 2.88, 1, top=2.4, seg=48, gores=gores(["white", "azure"], 16))]
    roof = [cyl("band", "white", 5.6, 0.0, 0.48, 2, seg=64, gores=gores(KITE, 16)), cyl("roof", "red", 5.6, 0.48, 2.4, 2, top=0.7, seg=64, gores=gores(KITE, 16)),
            cyl("knob", "white", 0.5, 2.4, 3.36, 3, seg=20)]
    chair = [box("seat", "tint", (0.8, 0.8), 0.0, 0.24, 1), box("back", "tint", (0.2, 0.8), 0.24, 0.96, 1, (-0.3, 0.0)), box("side_a", "white", (0.6, 0.2), 0.24, 0.48, 2, (0.1, 0.3)),
             box("side_b", "white", (0.6, 0.2), 0.24, 0.48, 2, (0.1, -0.3))]
    rods = [(x, y, 0.3, 0.0, y * 0.4, rope, 0.025, "dark_grey") for x in (-0.3, 0.3) for y in (-0.32, 0.32)]
    tower = [cyl("foot", "light_grey", 4.0, 0.0, 0.24, 1, seg=48), cyl("step", "sand", 2.4, 0.24, 0.72, 1, seg=40),
             cyl("tower", "white", 1.0, 0.72, h, 2, seg=32), cyl("collar", "yellow", 1.3, h - 0.48, h - 0.02, 3, seg=32)]
    tower += [cyl("band_%d" % k, "azure", 1.0, 1.44 + 1.44 * k, 2.16 + 1.44 * k, 3, seg=32) for k in range(5)]
    spin = {"type": "keys", "period": 60.0, "keys": [[0, 0, 0], [15, 405, 54], [40, 1755, 54], [55, 2160, 0], [60, 2160, 0]]}
    lean = {"type": "keys", "period": 60.0, "keys": [[0, 0, 0], [4, 2, 1.2], [15, 36, 0], [40, 36, 0], [51, 2, -1.2], [55, 0, 0], [60, 0, 0]]}
    return {
        "id": "ribbon_swings", "name": "Ribbon Swings", "zone": "z03", "what": "Flying chair swings", "centre": c, "yaw_deg": 0.0, "clear_m": 12.0,
        "signals": {"spin": spin, "lean": lean}, "still_s": 27.0,
        "parts": [{"form": "swing_top", "chain": [["move", 0, 0, h], ["turn", "z", ["spin"]]], "copies": [{}]},
                  {"form": "swing_chair", "chain": [["move", 0, 0, h], ["turn", "z", ["spin", "a"]], ["move", "r", 0, "z"], ["turn", "y", [["lean", -1.0]]], ["move", 0, 0, -rope], ["turn", "z", 90.0]],
                   "copies": [{"a": 22.5 * k, "r": 5.2, "z": 2.9, "tint": KITE[k % 4]} for k in range(16)] +
                             [{"a": 45.0 * k + 11.25, "r": 3.7, "z": 2.9, "tint": BRIGHT[4 + k % 4]} for k in range(8)]},
                  {"form": "swing_roof", "chain": [["move", 0, 0, h + 2.88], ["turn", "z", ["spin"]]], "copies": [{}]}],
        "seat": {"part": 1, "copy": 0, "eye": [0.1, 0.0, 1.05], "look_deg": 0.0},
    }, [moving("swing_top", top), moving("swing_roof", roof), moving("swing_chair", chair, rods)], [static("z03_ride_swing_tower", "z03", c, tower)]


def cowbell_drop():
    """Drop tower with a golden cowbell on top."""
    c, h = (141.0, 162.0), 30.24
    tower = [box("foot", "light_grey", (6.4, 6.4), 0.0, 0.48, 1), box("step", "sand", (4.8, 4.8), 0.48, 0.72, 1), box("core", "white", (1.6, 1.6), 0.72, h, 2)]
    tower += [box("band_%d" % k, "red", (1.6, 1.6), 3.12 + 4.8 * k, 5.52 + 4.8 * k, 3) for k in range(6)]
    tower += [box("top", "reddish_brown", (2.4, 2.4), h, h + 0.48, 4), cyl("bell", "yellow", 1.45, h + 0.48, h + 2.88, 5, top=1.0, seg=32), cyl("bell_lip", "orange", 1.55, h + 0.48, h + 0.72, 6, seg=32),
              cyl("bell_top", "yellow", 0.6, h + 2.88, h + 3.36, 5, seg=20)]
    car = [box("collar", "dark_blue", (3.2, 3.2), 0.0, 2.16, 1), carve(box("shaft", "dark_blue", (2.0, 2.0), 0.0, 2.16, 9)), box("trim", "yellow", (3.2, 3.2), 1.92, 2.16, 2)]
    for k in range(4):
        for j in (-1, 0, 1):
            a = math.radians(90.0 * k)
            at = lambda out: (round(out * math.cos(a) - j * math.sin(a), 3), round(out * math.sin(a) + j * math.cos(a), 3))  # noqa: E731
            car += [box("pan_%d%d" % (k, j), "tint", (0.8, 0.8), 0.24, 0.48, 3, at(1.9), yaw=90.0 * k), box("rest_%d%d" % (k, j), "white", (0.2, 0.8), 0.48, 1.68, 3, at(1.7), yaw=90.0 * k),
                    box("bar_%d%d" % (k, j), "red", (0.6, 0.2), 0.96, 1.2, 4, at(1.9), yaw=90.0 * k)]
    lift = {"type": "keys", "period": 42.0, "keys": [[0, 0.9, 0], [7, 0.9, 0], [24, 26.4, 0], [28, 26.4, 0], [29.83, 9.9, -18.0], [30.83, 0.9, 0], [42, 0.9, 0]]}
    return {
        "id": "cowbell_drop", "name": "Cowbell Drop", "zone": "z08", "what": "Drop tower, 34 m high", "centre": c, "yaw_deg": 0.0, "clear_m": 7.0,
        "signals": {"lift": lift}, "still_s": 21.0,
        "parts": [{"form": "drop_car", "chain": [["move", 0, 0, ["lift"]]], "copies": [{"tint": "yellow"}]}],
        "seat": {"part": 0, "copy": 0, "eye": [2.15, 0.0, 1.45], "look_deg": 0.0},
    }, [moving("drop_car", car)], [static("z08_ride_drop_tower", "z08", c, tower)]


def lantern_whirl():
    """Twelve spinning lantern bowls on three turntables on one big one."""
    c = (-172.0, 24.0)
    deck = [cyl("deck", "dark_blue", 6.6, 0.0, 0.24, 1, seg=72, gores=gores(["dark_blue", "medium_blue"], 12)), cyl("stand", "reddish_brown", 0.7, 0.24, 1.92, 2, seg=24),
            ell("lantern", "orange", (1.15, 1.15, 1.3), 3.1, 3, seg=36, rings=20, gores=gores(["orange", "yellow", "red", "yellow"], 12)), cyl("cap", "dark_blue", 0.6, 4.32, 4.8, 4, seg=20)]
    plate = [cyl("plate", "white", 2.7, 0.0, 0.24, 1, seg=56, gores=gores(["white", "coral"], 12))]
    cup = [cyl("bowl", "tint", 0.62, 0.0, 0.96, 1, top=0.95, seg=28), cyl("rim", "white", 1.0, 0.96, 1.2, 2, seg=28), carve(cyl("inside", "tint", 0.7, 0.24, 1.3, 3, seg=24)),
           box("post", "dark_grey", (0.2, 0.2), 0.24, 0.96, 4), cyl("wheel", "yellow", 0.3, 0.96, 1.2, 5, seg=12)]
    base = [cyl("step", "light_grey", 7.4, 0.0, 0.24, 1, seg=72), cyl("ring", "red", 6.9, 0.24, 0.48, 1, seg=72), carve(cyl("under", "white", 5.4, 0.0, 0.48, 2, seg=64))]   # nothing under the deck
    return {
        "id": "lantern_whirl", "name": "Lantern Whirl", "zone": "z05", "what": "Spinning lantern bowls", "centre": c, "yaw_deg": 0.0, "clear_m": 9.0,
        "signals": {"deck": {"type": "turn", "period": 14.0}, "plate": {"type": "turn", "period": -7.0}, "cup": {"type": "turn", "period": 4.0}},
        "parts": [{"form": "whirl_deck", "chain": [["move", 0, 0, 0.5], ["turn", "z", ["deck"]]], "copies": [{}]},
                  {"form": "whirl_plate", "chain": [["move", 0, 0, 0.76], ["turn", "z", ["deck", "a"]], ["move", 3.7, 0, 0], ["turn", "z", ["plate"]]], "copies": [{"a": 120.0 * k} for k in range(3)]},
                  {"form": "whirl_cup", "chain": [["move", 0, 0, 1.02], ["turn", "z", ["deck", "a"]], ["move", 3.7, 0, 0], ["turn", "z", ["plate", "b"]], ["move", 1.6, 0, 0], ["turn", "z", ["cup"]]],
                   "copies": [{"a": 120.0 * (k // 4), "b": 90.0 * (k % 4), "tint": ["red", "orange", "yellow", "coral"][k % 4]} for k in range(12)]}],
        "seat": {"part": 2, "copy": 1, "eye": [-0.35, 0.0, 1.6], "look_deg": 0.0},
    }, [moving("whirl_deck", deck), moving("whirl_plate", plate), moving("whirl_cup", cup, shell=3)], [static("z05_ride_whirl_base", "z05", c, base)]


def tulip_hopper():
    """Eight tulip cups on long stems that hop up and down as they go round."""
    c, h, arm = (185.0, -28.0), 2.64, 5.4
    hub = [cyl("hub", "green", 1.5, 0.0, 0.96, 1, seg=36), cyl("stem", "lime", 0.6, 0.96, 1.92, 2, seg=20), cyl("bloom", "red", 0.7, 1.92, 4.32, 3, top=1.7, seg=36, gores=gores(["red", "coral"], 6)),
           cyl("heart", "yellow", 0.8, 4.32, 4.56, 4, seg=20)]
    hub += [box("petal_%d" % k, "red", (0.6, 0.8), 4.32, 4.8, 5, ring(k, 6, 1.35), yaw=60.0 * k) for k in range(6)]
    stem = [box("arm", "green", (arm, 0.4), 0.0, 0.48, 1, (arm / 2, 0.0)), box("clip", "yellow", (0.6, 0.6), 0.0, 0.48, 2, (arm - 0.3, 0.0))]
    cup = [cyl("foot", "green", 0.4, 0.0, 0.24, 1, top=0.6, seg=20), cyl("cup", "tint", 0.6, 0.24, 0.96, 2, top=0.95, seg=28), carve(cyl("inside", "tint", 0.65, 0.48, 1.6, 4, seg=24))]
    cup += [box("petal_%d" % k, "tint", (0.4, 0.6), 0.96, 1.2, 3, ring(k, 6, 0.8), yaw=60.0 * k) for k in range(6)]
    base = [cyl("step", "light_grey", 3.4, 0.0, 0.24, 1, seg=48), cyl("foot", "sand", 2.4, 0.24, 0.48, 1, seg=40), cyl("post", "white", 1.1, 0.48, h, 2, seg=32)]
    up = [["hop", 13.0], 17.0]
    return {
        "id": "tulip_hopper", "name": "Tulip Hopper", "zone": "z10", "what": "Hopping tulip cups", "centre": c, "yaw_deg": 0.0, "clear_m": 10.0,
        "signals": {"spin": {"type": "turn", "period": 11.0}, "hop": {"type": "sine", "period": 4.4, "phase": "p"}},
        "parts": [{"form": "hopper_hub", "chain": [["move", 0, 0, h], ["turn", "z", ["spin"]]], "copies": [{}]},
                  {"form": "hopper_stem", "chain": [["move", 0, 0, h + 0.5], ["turn", "z", ["spin", "a"]], ["move", 1.2, 0, 0], ["turn", "y", [["hop", -13.0], -17.0]], ["move", 0, 0, -0.24]],
                   "copies": [{"a": 45.0 * k, "p": 0.375 * k} for k in range(8)]},
                  {"form": "hopper_cup", "chain": [["move", 0, 0, h + 0.5], ["turn", "z", ["spin", "a"]], ["move", 1.2, 0, 0], ["turn", "y", [["hop", -13.0], -17.0]], ["move", arm - 0.3, 0, 0.24], ["turn", "y", up], ["turn", "z", 90.0]],
                   "copies": [{"a": 45.0 * k, "p": 0.375 * k, "tint": ["red", "yellow", "magenta", "orange"][k % 4]} for k in range(8)]}],
        "seat": {"part": 2, "copy": 0, "eye": [0.0, 0.0, 1.6], "look_deg": 0.0},
    }, [moving("hopper_hub", hub, reach=3), moving("hopper_stem", stem), moving("hopper_cup", cup, shell=3)], [static("z10_ride_hopper_base", "z10", c, base)]


def longsled_swing():
    """A long red sled that swings higher and higher between two frames."""
    c, yaw, axle, drop = (138.0, -171.0), 25.0, 9.12, 7.68
    sled = [box("runner_a", "sand", (0.4, 7.6), 0.0, 0.24, 1, (0.8, 0.0)), box("runner_b", "sand", (0.4, 7.6), 0.0, 0.24, 1, (-0.8, 0.0)),
            box("hull", "red", (2.4, 7.2), 0.24, 1.2, 2), carve(box("inside", "red", (1.6, 6.4), 0.48, 1.3, 3))]
    for s in (-1, 1):
        sled += [box("nose_%d_%d" % (s, k), "red", (2.4 - 0.4 * k, 0.6), 0.48 + 0.48 * k, 1.68 + 0.48 * k, 2, (0.0, s * (3.5 + 0.35 * k))) for k in range(3)]
        sled += [box("stay_%d_%d" % (s, x), "medium_blue", (0.4, 0.44), 0.96, drop, 5, (x * 1.0, 0.0), roll_deg=s * 17.0, pivot_m=[0.0, drop]) for x in (-1, 1)]
    sled += [box("bench_%d" % k, "white", (1.6, 0.4), 0.48, 0.96, 4, (0.0, -2.4 + 1.2 * k)) for k in range(5)]
    frame = [box("base", "light_grey", (7.6, 9.6), 0.0, 0.24, 1)]
    for s in (-1, 1):
        frame += [box("foot_%d" % s, "white", (1.2, 9.2), 0.24, 0.72, 2, (s * 2.7, 0.0)), disc("boss_%d" % s, "yellow", 1.0, 0.8, axle, 8, (s * 2.7, 0.0))]
        frame += [box("leg_%d_%d" % (s, a), "medium_blue", (0.6, 0.8), 0.48, axle + 0.4, 6, (s * 2.7, 0.0), roll_deg=a, pivot_m=[0.0, axle]) for a in (-24.0, 24.0)]
    swing = {"type": "wave", "period": 5.5, "cycle": 66.0, "keys": [[0, 0, 0], [26, 62, 0], [44, 62, 0], [61, 0, 0], [66, 0, 0]]}
    return {
        "id": "longsled_swing", "name": "Longsled Swing", "zone": "z11", "what": "Giant swinging sled", "centre": c, "yaw_deg": yaw, "clear_m": 12.0,
        "signals": {"swing": swing}, "still_s": 34.6,
        "parts": [{"form": "sled", "chain": [["move", 0, 0, axle], ["turn", "x", ["swing"]], ["move", 0, 0, -drop + 0.12]], "copies": [{}]}],
        "axle": {"from": [-3.0, 0, axle], "to": [3.0, 0, axle], "r": 0.22, "color": "dark_grey"},
        "seat": {"part": 0, "copy": 0, "eye": [0.0, -1.7, 2.0], "look_deg": 90.0},
    }, [moving("sled", sled, reach=3)], [static("z11_ride_sled_frame", "z11", c, frame, yaw, reach=3)]


# ---------- things that run on tracks ----------

def cars():
    """Coaster car, log, monorail car, boats: x forward, origin at the middle of the underside."""
    coaster = [box("floor", "dark_grey", (2.4, 1.2), 0.0, 0.24, 1), box("body", "tint", (2.4, 1.4), 0.24, 0.96, 2), carve(box("inside", "tint", (1.6, 1.0), 0.48, 1.0, 3)),
               box("nose", "white", (0.4, 1.0), 0.24, 0.72, 4, (1.2, 0.0)), box("seat_a", "black", (0.2, 1.0), 0.48, 1.44, 5, (-0.7, 0.0)), box("seat_b", "black", (0.2, 1.0), 0.48, 1.44, 5, (0.1, 0.0))]
    log = [disc("bark", "reddish_brown", 3.2, 0.72, 0.62, 1), disc("end_a", "tan", 0.4, 0.56, 0.62, 2, (1.45, 0.0)), disc("end_b", "tan", 0.4, 0.56, 0.62, 2, (-1.45, 0.0)),
           carve(box("inside", "brown", (2.4, 0.8), 0.48, 1.6, 3)), box("bench_a", "sand", (0.4, 0.8), 0.48, 0.72, 4, (-0.8, 0.0)), box("bench_b", "sand", (0.4, 0.8), 0.48, 0.72, 4, (0.2, 0.0))]
    mono = [box("skirt_a", "dark_grey", (5.2, 0.4), 0.0, 0.48, 1, (0.0, 0.8)), box("skirt_b", "dark_grey", (5.2, 0.4), 0.0, 0.48, 1, (0.0, -0.8)), box("floor", "dark_grey", (5.6, 2.0), 0.48, 0.72, 1),
            box("body", "tint", (5.6, 2.2), 0.72, 1.44, 2), box("glass", "dark_blue", (5.6, 2.2), 1.44, 2.4, 2), box("roof", "white", (5.6, 2.2), 2.4, 2.64, 2), box("roof_top", "tint", (4.8, 1.4), 2.64, 2.88, 2)]
    mono += [box("pillar_%d_%d" % (k, s), "white", (0.4, 0.2), 1.44, 2.4, 3, (-2.6 + 1.3 * k, s * 1.0)) for k in range(5) for s in (-1, 1)]
    hull = lambda col: [ell("hull", col, (1.7, 0.85, 0.8), 0.72, 1, z_min_m=0.0, seg=36, rings=20), carve(box("top", col, (4.0, 2.0), 0.72, 2.0, 2)),  # noqa: E731
                        carve(ell("inside", col, (1.4, 0.6, 0.55), 0.8, 3, seg=30, rings=16))]
    row = hull("tint") + [box("bench_a", "white", (0.4, 1.2), 0.48, 0.72, 4, (-0.6, 0.0)), box("bench_b", "white", (0.4, 1.2), 0.48, 0.72, 4, (0.5, 0.0))]
    lantern = hull("reddish_brown") + [box("bench", "sand", (0.4, 1.2), 0.48, 0.72, 4, (0.3, 0.0)), box("stern", "reddish_brown", (0.8, 1.2), 0.24, 0.96, 5, (-1.1, 0.0)),
                                       ell("lantern", "tint", (0.62, 0.62, 0.66), 1.5, 6, (-1.1, 0.0), seg=24, rings=14), box("cap", "yellow", (0.4, 0.4), 2.16, 2.4, 7, (-1.1, 0.0))]
    floe = [cyl("ice", "ice_blue", 1.5, 0.0, 0.24, 1, seg=7), cyl("snow", "white", 1.3, 0.24, 0.48, 1, seg=7), box("back", "tint", (0.4, 1.4), 0.48, 1.2, 2, (-0.8, 0.0)), box("seat", "tint", (0.8, 1.4), 0.48, 0.72, 2, (-0.4, 0.0))]
    lily = [cyl("leaf", "green", 1.6, 0.0, 0.24, 1, seg=40), carve(box("notch", "green", (1.0, 0.3), 0.0, 0.24, 2, (1.3, 0.0))), cyl("cup", "tint", 0.7, 0.24, 0.96, 3, top=1.05, seg=28),
            carve(cyl("inside", "tint", 0.75, 0.48, 1.3, 4, seg=24)), cyl("heart", "yellow", 0.5, 0.24, 0.48, 5, seg=16)]
    return [moving("coaster_car", coaster, shell=3), moving("log_boat", log, shell=3), moving("mono_car", mono), moving("row_boat", row, shell=3), moving("lantern_boat", lantern, shell=3),
            moving("ice_floe", floe), moving("lily_raft", lily, shell=3)]


def turned(points, centre, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[round(centre[0] + x * c - y * s, 2), round(centre[1] + x * s + y * c, 2), h] for x, y, h in points]


def oval(centre, half_l, half_w, deg, wobble=0.0, n=20):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x = math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)) * half_l
        y = math.sin(a) * half_w + wobble * math.sin(2 * math.pi * x / (1.3 * half_l))
        pts.append((x, y, 0.36))                          # water a hand above the lawn, so no stud of the grass shows through
    return turned(pts, centre, deg)


def tracks():
    chaser = [(-26, -33, 1.6), (-10, -33, 1.6), (4, -33, 1.6), (18, -31, 1.8), (28, -22, 2.4), (31, -10, 4.0), (31, 2, 11.5), (31, 14, 20.0), (30, 24, 24.4), (24, 33, 25.0), (13, 37, 24.2),
              (3, 37, 19.0), (-7, 37, 9.0), (-15, 37, 3.2), (-23, 37, 2.2), (-28.97, 34.2, 2.2), (-37, 33.5, 2.4), (-45, 27, 5.0), (-48, 17, 10.5), (-47, 5, 6.5), (-42, -6, 7.0), (-31, -13, 10.0), (-17, -14, 10.0),
              (-4, -9, 8.6), (5, 2, 7.0), (4, 15, 5.8), (-7, 22, 5.0), (-19, 18, 4.4), (-25, 7, 4.0), (-26, -5, 3.2), (-31, -16, 2.6), (-37, -23, 2.2), (-37, -31, 1.8), (-32, -33, 1.6)]
    flume = [(8, -14, 0.9), (18, -14, 0.9), (26, -11, 0.9), (30, -3, 0.9), (29, 6, 0.9), (23, 12, 0.9), (16, 14, 2.6), (8, 14, 6.6), (1, 14, 9.9), (-6, 13, 10.6), (-13, 10, 10.5), (-21, 9, 10.4), (-28, 5, 10.3),
             (-30, -4, 10.2), (-27, -11, 10.1), (-21, -14, 9.6), (-15, -14, 6.4), (-9.5, -14, 2.2), (-5, -14, 0.75), (1, -14, 0.8)]
    ring = [(round(106.0 * math.cos(a), 2), round(100.0 * math.sin(a), 2), 5.0) for a in (2 * math.pi * k / 28 for k in range(28))]
    lagoon = json.load(open(os.path.join(ROOT, "data", "splines.json"), encoding="utf-8"))["boat_channels"][0]["points"]
    gravity = {"mode": "gravity", "lift_mps": 3.2, "friction": 0.014, "floor_mps": 5.0}
    return [
        {"id": "balloon_chaser", "name": "Balloon Chaser", "zone": "z09", "what": "Looping coaster", "kind": "coaster", "points": turned(chaser, (243.0, 91.0), 0.0), "clear_m": 4.0,
         "loop": {"after": 14, "r_low_m": 9.0, "r_high_m": 5.2, "side_m": 2.8}, "bank_deg": 48.0, "station_m": 34.0, "speed": gravity,
         "colors": {"rail": "yellow", "spine": "magenta", "support": "white"}, "track": {"gauge_m": 1.1, "rail_r_m": 0.1, "spine_r_m": 0.28, "spine_drop_m": 0.5, "support_every_m": 9.0, "support_r_m": 0.2, "tie_every_m": 2.4},
         "train": {"form": "coaster_car", "cars": 5, "gap_m": 2.75, "trains": 1, "lift_m": 0.12, "tints": ["magenta", "yellow", "magenta", "yellow", "magenta"]}, "seat": {"eye": [0.15, 0.0, 1.55]}, "still_s": 45.2},
        {"id": "canyon_flume", "name": "Canyon Flume", "zone": "z06", "what": "Log flume with a 10 m drop", "kind": "channel", "points": turned(flume, (-101.0, 117.0), -139.0), "clear_m": 3.5,
         "channel": {"width_m": 1.7, "wall_m": 0.75, "wall_color": "tan", "floor_color": "reddish_brown", "support_every_m": 6.0, "support_color": "reddish_brown"},
         "pool": {"at": turned([(-2.5, -14.0, 0)], (-101.0, 117.0), -139.0)[0][:2], "half": [8.0, 4.0], "yaw_deg": -139.0, "level_m": 0.8, "rim_color": "sand"}, "speed": dict(gravity, lift_mps=1.8, friction=0.02, floor_mps=2.4, cap_mps=9.0),
         "train": {"form": "log_boat", "cars": 1, "gap_m": 0, "trains": 6, "lift_m": -0.12, "tints": ["white"]}, "seat": {"eye": [-0.2, 0.0, 1.5]}},
        {"id": "skyline_monorail", "name": "Skyline Monorail", "zone": "z04", "what": "Monorail round the lagoon", "kind": "beam", "points": [list(p) for p in ring], "clear_m": 3.0,
         "beam": {"width_m": 0.8, "height_m": 0.7, "color": "light_grey", "support_every_m": 14.0, "support_r_m": 0.45, "support_color": "white"}, "speed": {"mode": "const", "mps": 7.0},
         "train": {"form": "mono_car", "cars": 4, "gap_m": 5.9, "trains": 2, "lift_m": -0.48, "tints": ["red", "red", "red", "red", "medium_blue", "medium_blue", "medium_blue", "medium_blue"]}, "seat": {"eye": [2.6, 0.0, 2.0]}},
        {"id": "lantern_canal", "name": "Lantern Canal Glide", "zone": "z05", "what": "Quiet lantern boats", "kind": "channel", "points": oval((-162.7, 72.5), 30.0, 7.0, -18.0, 1.6), "clear_m": 2.5, "ground": True,
         "channel": {"width_m": 3.0, "wall_m": 0.45, "wall_color": "light_grey", "floor_color": "dark_blue"}, "speed": {"mode": "const", "mps": 1.5},
         "train": {"form": "lantern_boat", "cars": 1, "gap_m": 0, "trains": 9, "lift_m": -0.18, "tints": ["orange", "yellow", "red"]}, "seat": {"eye": [0.3, 0.0, 1.55]}},
        {"id": "icefloe_drift", "name": "Icefloe Drift", "zone": "z11", "what": "Drifting ice floes", "kind": "channel", "points": oval((162.0, -146.0), 28.0, 7.5, -54.0, 2.2), "clear_m": 2.5, "ground": True,
         "channel": {"width_m": 3.6, "wall_m": 0.45, "wall_color": "white", "floor_color": "medium_blue"}, "speed": {"mode": "const", "mps": 1.7},
         "train": {"form": "ice_floe", "cars": 1, "gap_m": 0, "trains": 9, "lift_m": -0.1, "tints": ["red", "medium_blue", "orange"], "spin_s": 21.0}, "seat": {"eye": [-0.3, 0.0, 1.6]}},
        {"id": "lily_rafts", "name": "Lily Pad Rafts", "zone": "z07", "what": "Slow lily pad rafts", "kind": "channel", "points": oval((-32.0, 182.0), 10.0, 14.0, 0.0), "clear_m": 2.5, "ground": True,
         "channel": {"width_m": 3.8, "wall_m": 0.45, "wall_color": "lime", "floor_color": "green"}, "speed": {"mode": "const", "mps": 1.2},
         "train": {"form": "lily_raft", "cars": 1, "gap_m": 0, "trains": 8, "lift_m": -0.08, "tints": ["pink", "coral", "white", "lavender"], "spin_s": 26.0}, "seat": {"eye": [0.0, 0.0, 1.6]}},
        {"id": "mosaic_rowboats", "name": "Mosaic Rowboats", "zone": "z04", "what": "Rowboats on the lagoon", "kind": "lagoon", "points": [[p[0], p[1], 0.0] for p in lagoon], "speed": {"mode": "const", "mps": 1.4},
         "train": {"form": "row_boat", "cars": 1, "gap_m": 0, "trains": 8, "lift_m": -0.22, "tints": ["red", "yellow", "medium_blue", "lime"]}, "seat": {"eye": [0.3, 0.0, 1.55]}},
    ]


def monorail_station():
    parts = [box("deck", "light_grey", (12.0, 3.2), 4.56, 5.04, 2, (0.0, 0.0)), box("edge", "yellow", (12.0, 0.4), 4.8, 5.04, 3, (0.0, 1.4))]
    for x in (-5.0, 0.0, 5.0):
        parts += [box("pier_%d" % x, "white", (1.2, 2.4), 0.0, 4.56, 1, (x, -0.2)), box("post_%d" % x, "red", (0.4, 0.4), 5.04, 7.92, 4, (x, -1.0))]
    parts += [box("roof", "red", (12.0, 3.2), 7.92, 8.16, 5, (0.0, -0.4)), box("roof_top", "white", (10.4, 1.6), 8.16, 8.4, 5, (0.0, -0.4))]
    parts += [box("stair_%d" % k, "sand", (0.8, 2.0), 0.0, round(0.48 * (k + 1), 2), 1, (13.2 - 0.76 * k, -0.4)) for k in range(10)]
    return static("z04_ride_monorail_station", "z04", (20.0, -95.2), parts, 191.0, reach=3)


def cameras():
    c = lambda cid, name, loc, tgt, lens=35: {"id": cid, "name": name, "location": list(loc), "target": list(tgt), "lens_mm": lens, "note": "New rides, 2026-12; z above the ground at the target."}  # noqa: E731
    return [c("ride_wheel", "horizon_wheel", (8.0, -88.0, 5.0), (-31.0, -66.0, 14.8), 22), c("ride_carousel", "orchard_carousel", (-82.0, -178.0, 6.0), (-95.0, -162.0, 3.8), 32),
            c("ride_swings", "ribbon_swings", (-168.0, -48.0, 5.0), (-186.0, -30.0, 6.5), 26), c("ride_drop", "cowbell_drop", (121.0, 186.0, 7.0), (141.0, 162.0, 14.0), 18),
            c("ride_whirl", "lantern_whirl", (-159.0, 9.0, 8.0), (-172.0, 24.0, 1.8), 32), c("ride_hopper", "tulip_hopper", (200.0, -44.0, 7.0), (185.0, -28.0, 3.2), 32),
            c("ride_sled", "longsled_swing", (160.0, -165.0, 6.0), (138.0, -171.0, 5.6), 32), c("ride_chaser", "balloon_chaser", (196.0, 146.0, 13.0), (232.0, 108.0, 9.0), 24),
            c("ride_flume", "canyon_flume", (-131.0, 152.0, 8.0), (-107.0, 121.0, 4.0), 26), c("ride_canal", "lantern_canal", (-139.0, 92.0, 8.0), (-160.0, 74.0, 0.8), 32),
            c("ride_floes", "icefloe_drift", (184.0, -134.0, 9.0), (163.0, -146.0, 0.8), 32), c("ride_lily", "lily_rafts", (-12.0, 160.0, 9.0), (-31.0, 181.0, 0.6), 30),
            c("ride_monorail", "skyline_monorail", (48.0, -118.0, 8.0), (24.0, -93.0, 5.6), 28)]


def write_rides():
    rides, forms, statics = [], [], [monorail_station()]
    for make in (horizon_wheel, orchard_carousel, ribbon_swings, cowbell_drop, lantern_whirl, tulip_hopper, longsled_swing):
        ride, fs, ss = make()
        ride["centre"] = list(ride["centre"])
        rides.append(ride)
        forms += fs
        statics += ss
    data = {"note": "Generated by scripts/gen_rides.py: the moving rides. Shared by build/fair.py, render/moving.py and web/fair.js. still_s = the second shown in still pictures.",
            "still_s": 12.0, "rides": rides, "tracks": tracks(), "forms": forms + cars(), "static_forms": statics, "cameras": cameras()}
    one = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    with open(os.path.join(ROOT, "data", "rides.json"), "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(" %s: %s" % (one(k), "[\n  " + ",\n  ".join(one(i) for i in v) + "\n ]" if isinstance(v, list) else one(v)) for k, v in data.items()) + "\n}\n")
    print("[rides] %d rides, %d tracks, %d moving forms, %d static forms" % (len(rides), len(data["tracks"]), len(data["forms"]), len(statics)))


if __name__ == "__main__":
    write_rides()
