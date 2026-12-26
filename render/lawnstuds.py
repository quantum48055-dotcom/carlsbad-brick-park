"""Real studs on the lawn near a camera (loop 44): the lawn material draws its studs as relief, which reads flat within
about 25 m. For Cycles stills and panoramas this adds one mesh of round studs around the eye, in the same rows, on the
grass only (nothing on paths, paving, snow or water). The blend file is not changed. Functions only."""
import json
import math
import os

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COVER = ("paths", "props_", "mass", "lagoon", "ride_water", "zone_edging", "furniture")
_cache = {}


def _spec():
    with open(os.path.join(ROOT, "data", "palette.json"), encoding="utf-8") as f:
        return json.load(f).get("ground_studs")


def _tree(ob):
    me = ob.data
    me.calc_loop_triangles()
    m = ob.matrix_world
    return BVHTree.FromPolygons([m @ v.co for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles])


def _surfaces():
    """(tree of the terrain, trees of what may lie on it), built once per file."""
    key = bpy.data.filepath
    if key not in _cache:                                  # another file: forget the last one
        _cache.clear()
        _cache[key] = (_tree(bpy.data.objects["site_terrain"]), [_tree(o) for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(COVER)])
    return _cache[key]


def _taken(land, p, r):
    """Stud cells cut by the wall of a brick building (the bricks_* meshes) where it meets the lawn, built once per file."""
    key = (bpy.data.filepath, "taken")
    if key not in _cache:
        cells, down, segs = set(), Vector((0, 0, -1)), set()
        for ob in bpy.context.scene.objects:
            if ob.type != "MESH" or not ob.name.startswith("bricks_") or "_brick_" not in ob.name:
                continue
            pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
            for f in ob.data.polygons:
                q = [pts[k] for k in f.vertices]
                a = min(q, key=lambda c: (round(c.x, 3), round(c.y, 3)))
                b = max(q, key=lambda c: (round(c.x, 3), round(c.y, 3)))
                if abs((ob.matrix_world.to_3x3() @ f.normal).z) < 0.3 and max(c.z for c in q) - min(c.z for c in q) > 0.05:
                    segs.add((round(a.x, 2), round(a.y, 2), round(b.x, 2), round(b.y, 2), round(min(c.z for c in q), 2), round(max(c.z for c in q), 2)))
        for ax, ay, bx, by, z0, z1 in segs:
            g = land.ray_cast(Vector(((ax + bx) / 2, (ay + by) / 2, 500.0)), down)[0]
            if g is None or z0 > g.z + 0.3 or z1 < g.z - 0.3:
                continue
            L2 = (bx - ax) ** 2 + (by - ay) ** 2
            for i in range(math.ceil((min(ax, bx) - r) / p - 0.5), math.ceil((max(ax, bx) + r) / p - 0.5)):
                for j in range(math.ceil((min(ay, by) - r) / p - 0.5), math.ceil((max(ay, by) + r) / p - 0.5)):
                    x, y = (i + 0.5) * p, (j + 0.5) * p
                    t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L2)) if L2 else 0.0
                    if math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)) < r:
                        cells.add((i, j))
        _cache[key] = cells
    return _cache[key]


def add_studs(eyes, radius=36.0, name="lawn_studs"):
    """One mesh of studs within radius (metres, in plan) of the eyes; returns the object or None."""
    spec, ground = _spec(), bpy.data.objects.get("site_terrain")
    if not spec or ground is None:
        return None
    land, cover = _surfaces()
    ground.data.calc_loop_triangles()
    cells, p, r, n = set(), spec["pitch_m"], spec["radius_m"], 14
    for ex, ey, _ in eyes:
        for i in range(int((ex - radius) // p), int((ex + radius) // p) + 1):
            for j in range(int((ey - radius) // p), int((ey + radius) // p) + 1):
                if math.hypot((i + 0.5) * p - ex, (j + 0.5) * p - ey) <= radius:
                    cells.add((i, j))
    cols = ground.data.color_attributes["Col"].data
    faces_v = [tuple(t.vertices) for t in ground.data.loop_triangles]
    down, verts, faces, tint, smooth = Vector((0, 0, -1)), [], [], [], []
    ring = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
    for i, j in sorted(cells - _taken(land, p, r)):
        x, y = (i + 0.5) * p, (j + 0.5) * p
        spots = [land.ray_cast(Vector((x + dx, y + dy, 500.0)), down) for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r))]
        if any(s[0] is None for s in spots):
            continue
        tri = faces_v[spots[0][2]]
        c = [sum(cols[v].color[k] for v in tri) / 3 for k in range(3)]
        if c[1] - c[0] < 0.03:                             # sand and dry ground stay smooth, as in the material
            continue
        hidden = False
        for tree in cover:
            for (dx, dy), s in zip(((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)), spots):
                q = tree.ray_cast(Vector((x + dx, y + dy, s[0].z + 0.6)), down, 0.62)[0]
                hidden = hidden or q is not None
            if hidden:
                break
        if hidden:
            continue
        far = min(math.hypot(x - ex, y - ey) for ex, ey, _ in eyes) / radius
        t = max(0.0, min(1.0, (far - 0.45) / 0.55))
        h = spec["height_m"] * (1.0 - t * t * (3 - 2 * t)) + 0.002    # lower and lower toward the edge, so no line shows
        z, nrm, b = spots[0][0].z, spots[0][1], len(verts)
        lift = lambda u, v: z - (nrm.x * u + nrm.y * v) / max(nrm.z, 0.3)  # noqa: E731
        bev = 0.18 * h
        for rad, up in ((r, -0.03), (r, h - bev), (r - bev, h)):
            verts.extend((x + rad * u, y + rad * v, lift(rad * u, rad * v) + up) for u, v in ring)
        for q in range(2):
            faces.extend((b + q * n + k, b + q * n + (k + 1) % n, b + (q + 1) * n + (k + 1) % n, b + (q + 1) * n + k) for k in range(n))
            smooth.extend([True] * n)
        faces.append(tuple(b + 2 * n + k for k in range(n)))
        smooth.append(False)
        tint.extend([(*c, 1.0)] * (3 * n))
    if not verts:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", smooth)
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", [v for c in tint for v in c])
    me.materials.append(ground.data.materials[0])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def remove(ob):
    if ob is not None:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
