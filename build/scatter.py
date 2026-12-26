"""Planting over the whole park (P3, loop 35): layout.scatter_species packed once into bricks, joined into one
mesh per species, and placed as linked duplicates from data/scatter.json. Two meshes per species: scatter_<name>
(every brick with its studs) and scatter_<name>_lo (merged outer faces, no studs) for the viewer's far view; the
_lo set is hidden in Cycles. Functions only; deterministic."""
import math
import random

import bpy

import brickify
from common import get_collection
from materials import abs_plastic, vertex_color_material
from terrain import built_surface

SIDES = (((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))), ((-1, 0, 0), ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1))),
         ((0, 1, 0), ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1))), ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
         ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))), ((0, 0, -1), ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0))))


def _brick(x, y, z, dx, dy, colour):
    return {"x": x, "y": y, "z": z, "dx": dx, "dy": dy, "colour": colour,
            "cells": {(x + i, y + j, z) for i in range(dx) for j in range(dy)}}


def palm_bricks(spec):
    """Palm laid brick by brick: a 2x2 ringed trunk, then eight fronds that climb and lean outward, each brick
    sharing studs with the one below it."""
    n = spec["trunk_layers"]
    out = [_brick(-1, -1, z, 2, 2, "reddish_brown" if z % 4 == 3 else "tan") for z in range(n)]
    out.append(_brick(-2, -1, n, 4, 2, "green"))
    out += [_brick(-2, -2, n + 1, 2, 4, "green"), _brick(0, -2, n + 1, 2, 4, "green")]
    for tier in range(spec["tiers"]):
        z0 = n + 2 + 2 * tier
        out.append(_brick(-1, -1, z0 + 1, 2, 2, "green"))     # heart: carries the next tier or closes the crown
        for k, s in enumerate((0, 2, 4, 7) if tier == 0 else (0, 1, 3, 6)):   # axis fronds: first stud of each brick
            for dx, dy, x, y in ((4, 1, s, -1), (4, 1, -s - 4, 0), (1, 4, 0, s), (1, 4, -1, -s - 4)):
                out.append(_brick(x, y, z0 + k, dx, dy, "green" if tier == 0 else "lime"))
        for k, s in enumerate((1, 2, 3, 4) if tier == 0 else ()):             # diagonal fronds: 2x2 steps
            for x in (s, -s - 2):
                for y in (s, -s - 2):
                    out.append(_brick(x, y, z0 + k, 2, 2, "lime"))
    return out


def brick_mesh(name, bricks, pitch, height, palette, mat, gap):
    return _finish(name, *brick_faces(bricks, pitch, height, palette, gap)[:3], mat)


def open_air(cells):
    """The empty cells around a set of filled ones that are joined to the outside: what cannot be seen from there is left out."""
    lo = [min(c[k] for c in cells) - 1 for k in range(3)]
    hi = [max(c[k] for c in cells) + 1 for k in range(3)]
    air, todo = {tuple(lo)}, [tuple(lo)]
    while todo:
        x, y, z = todo.pop()
        for n in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if n not in air and n not in cells and all(lo[k] <= n[k] <= hi[k] for k in range(3)):
                air.add(n)
                todo.append(n)
    return air


def brick_faces(bricks, pitch, height, palette, gap, air=None, tight=False, sides=6):
    """All bricks of a species in one mesh, undersides on other bricks left out, low studs on exposed tops, colour per brick.
    air (open_air) = for things seen from all sides: undersides stay, what faces a closed hollow goes. tight = sides that lean
    on other bricks go too and those joints close (big forms; the bricks still show by their tones). sides = corners of a stud.
    Returns (vertices, faces, vertex colours, brick of every vertex)."""
    rng = random.Random(palette.get("seed", 0))
    owner = {c: i for i, b in enumerate(bricks) for c in b["cells"]}
    verts, faces, cols, who = [], [], [], []
    for n, b in enumerate(bricks):
        c = brickify.jitter_colour(palette["colors"][b["colour"]], rng, palette.get("jitter", {"hue": 0, "value": 0}))
        inner = {d: tight and not any((x + d[0], y + d[1], z) in air for (x, y, z) in b["cells"]) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        gx, gy = [0.0 if inner[d] else gap for d in ((-1, 0), (1, 0))], [0.0 if inner[d] else gap for d in ((0, -1), (0, 1))]
        x0, y0, z0 = b["x"] * pitch + gx[0], b["y"] * pitch + gy[0], b["z"] * height
        sx, sy, sz = b["dx"] * pitch - gx[0] - gx[1], b["dy"] * pitch - gy[0] - gy[1], height - (0.0 if tight else gap)
        for (nx, ny, nz), corner in SIDES:
            # the seams between bricks are open, so only an underside that rests on other bricks can be left out
            if air is None:
                if nz == -1 and (b["z"] == 0 or all((x, y, z - 1) in owner for (x, y, z) in b["cells"])):
                    continue
            elif (nz or tight) and not any((x + nx, y + ny, z + nz) in air for (x, y, z) in b["cells"]):
                continue
            i = len(verts)
            verts += [(x0 + u * sx, y0 + v * sy, z0 + w * sz) for u, v, w in corner]
            cols += [c] * 4
            faces.append((i, i + 1, i + 2, i + 3))
        for (x, y, z) in sorted(b["cells"]):
            if (x, y, z + 1) in owner or (air is not None and (x, y, z + 1) not in air):
                continue
            i, cx, cy, zt = len(verts), (x + 0.5) * pitch, (y + 0.5) * pitch, z0 + sz
            ring = [(cx + 0.06 * math.cos(2 * math.pi * k / sides), cy + 0.06 * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
            verts += [(px, py, zt) for px, py in ring] + [(px, py, zt + 0.2 * height) for px, py in ring]
            cols += [c] * (2 * sides)
            faces += [(i + k, i + (k + 1) % sides, i + sides + (k + 1) % sides, i + sides + k) for k in range(sides)]
            faces.append(tuple(i + sides + k for k in range(sides)))
        who += [n] * (len(verts) - len(who))
    return verts, faces, cols, who


def _halve(cells):
    """Cells on a grid twice as coarse, kept where at least a quarter of the eight are filled; commonest colour."""
    groups = {}
    for (x, y, z), col in cells.items():
        groups.setdefault((x // 2, y // 2, z // 2), []).append(col)
    return {c: max(sorted(set(v)), key=v.count) for c, v in groups.items() if len(v) >= 2}


def hull_mesh(name, bricks, pitch, height, palette, mat, coarse=False):
    return _finish(name, *hull_faces(bricks, pitch, height, palette, coarse), mat)


def hull_faces(bricks, pitch, height, palette, coarse=False, air=None):
    """Outer faces only, merged into rectangles per layer and colour (far view); coarse halves the grid first.
    Returns (vertices, faces, vertex colours)."""
    cells = {c: b["colour"] for b in bricks for c in b["cells"]}
    if coarse:
        cells, pitch, height = _halve(cells), 2 * pitch, 2 * height
    verts, faces, cols = [], [], []
    for (nx, ny, nz), corner in SIDES:
        axis = 0 if nx else (1 if ny else 2)
        u, v = [a for a in (0, 1, 2) if a != axis]
        planes = {}
        for c, col in cells.items():
            n = (c[0] + nx, c[1] + ny, c[2] + nz)
            if (n in air) if air is not None else (n not in cells and not (nz == -1 and c[2] == 0)):
                planes.setdefault(c[axis], {})[(c[u], c[v])] = col
        for lvl, open_ in sorted(planes.items()):
            for start in sorted(open_):
                if start not in open_:
                    continue
                col, w, h = open_[start], 1, 1
                while open_.get((start[0] + w, start[1])) == col:
                    w += 1
                while all(open_.get((start[0] + i, start[1] + h)) == col for i in range(w)):
                    h += 1
                for i in range(w):
                    for j in range(h):
                        del open_[(start[0] + i, start[1] + j)]
                lo, size = [0, 0, 0], [1, 1, 1]
                lo[axis], lo[u], lo[v], size[u], size[v] = lvl, start[0], start[1], w, h
                k = len(verts)
                verts += [((lo[0] + a * size[0]) * pitch, (lo[1] + b * size[1]) * pitch, (lo[2] + d * size[2]) * height)
                          for a, b, d in corner]
                c = brickify.hex_to_rgba(palette["colors"][col])
                cols += [tuple(x * 0.94 for x in c[:3]) + (1.0,)] * 4
                faces.append((k, k + 1, k + 2, k + 3))
    return verts, faces, cols


def _finish(name, verts, faces, cols, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", [x for c in cols for x in c])
    me.color_attributes.active_color = attr
    me.materials.append(mat)
    me.update()
    return me


def species_bricks(layout):
    """{species: bricks}, packed by the brick engine (brick by brick for palms)."""
    spec = {k: v for k, v in layout["scatter_species"].items() if k != "note"}
    pitch, height = layout["stud_pitch_m"], layout["brick_height_m"]
    packed = [k for k in spec if "parts" in spec[k]]
    res = brickify.pack_forms([(brickify.form_voxels(spec[k], pitch, height)[0], spec[k]) for k in packed])
    out = {}
    for k, r in zip(packed, res):                              # recentre: the voxel origin is a corner
        half = brickify.form_voxels(dict(spec[k], parts=spec[k]["parts"]), pitch, height)[1]
        s = int(round(half / pitch))
        out[k] = [_brick(b["x"] - s, b["y"] - s, b["z"], b["dx"], b["dy"], b["colour"]) for b in r[1]]
    for k in spec:
        if "palm" in spec[k]:
            out[k] = palm_bricks(spec[k]["palm"])
    return out


def build_scatter(data):
    plants = (data.get("scatter") or {}).get("plants", [])
    if not plants:
        return {"objects": [], "count": 0, "tris": 0}
    layout, palette = data["layout"], data["palette"]
    pitch, height = layout["stud_pitch_m"], layout["brick_height_m"]
    m = palette.get("material", {})
    mat = vertex_color_material("scatter_abs", roughness=m.get("roughness", 0.2), specular=m.get("specular_ior_level", 0.5))
    flat = vertex_color_material("scatter_far", roughness=0.55, specular=0.3)
    abs_plastic(mat, dict(m, bevel_m=0.0))
    coll, ground = get_collection("scatter"), built_surface()
    rep, objs, tris = {}, [], 0
    for name, bricks in sorted(species_bricks(layout).items()):
        near = brick_mesh("scatter_" + name, bricks, pitch, height, palette, mat, layout["test_form"]["seam_gap_m"])
        far = hull_mesh("scatter_" + name + "_lo", bricks, pitch, height, palette, flat,
                        coarse="palm" not in layout["scatter_species"][name])
        spots = [p for p in plants if p[0] == name]
        for me, hide in ((near, False), (far, True)):
            root = bpy.data.objects.new("scatterset_" + me.name, None)
            coll.objects.link(root)
            for k, (_, x, y, yaw, tint) in enumerate(spots):
                ob = bpy.data.objects.new("%s_%04d" % (me.name, k), me)
                z = min(ground(x + a, y + b) for a in (-0.4, 0.4) for b in (-0.4, 0.4)) - 0.04   # on the built ground, downhill side
                ob.location, ob.rotation_euler = (x, y, z), (0.0, 0.0, math.radians(yaw))
                ob.color = (tint, tint, tint, 1.0)
                ob["brick_rgb"] = [tint] * 3
                ob.parent = root
                ob.hide_render = hide
                coll.objects.link(ob)
        near.calc_loop_triangles()
        far.calc_loop_triangles()
        nt, ft = len(near.loop_triangles), len(far.loop_triangles)
        seam = brickify.seam_alignment(bricks)[0]
        rep[name] = {"placed": len(spots), "bricks": len(bricks), "floating_bricks": brickify.count_floating_bricks(bricks),
                     "aligned_seam_ratio": round(seam, 3), "tris_near": nt, "tris_far": ft}
        tris += nt * len(spots)
        objs.append(near.name)
    return {"objects": objs, "count": len(plants), "tris": tris, "species": rep,
            "species_bricks": sum(r["bricks"] for r in rep.values()),
            "floating_bricks": sum(r["floating_bricks"] for r in rep.values())}
