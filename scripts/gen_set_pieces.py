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


def form(fid, zone, centre, parts, note, lean=True, shell=2, embed=0.05, clear=(3.0, 6.0)):
    return {"id": fid, "zone": zone, "note": note, "centre": list(centre), "embed_m": embed, "shell_thickness": shell,
            "lean_support": lean, "presupport": True, "clearance_min_m": {"path_edge": clear[0], "tour": clear[1]}, "parts": parts}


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


SETS = {"z07": zone07}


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
        forms, cams = make()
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
    with open(LAYOUT, "w", encoding="utf-8") as f:
        f.write(dump_layout(layout))


if __name__ == "__main__":
    write_sets()
