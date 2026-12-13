"""Brick engine, skeleton (loop 3): voxel form → hollow shell → greedy pack → stagger → colour jitter →
structure check → one vertex-coloured mesh. P2 grows this into per-zone instanced export with stud LOD.
Functions only; the test form is data-driven by layout.test_form and fully deterministic."""
import colorsys
import random
from collections import deque

import bpy

from common import get_collection, hex_to_rgba, link_object
from materials import vertex_color_material
import terrain

# (dx, dy) footprints in studs; plates come in P2
SHAPES_EVEN = [(4, 2), (2, 4), (2, 2), (4, 1), (1, 4), (2, 1), (1, 2), (1, 1)]
SHAPES_ODD = [(2, 4), (4, 2), (2, 2), (1, 4), (4, 1), (1, 2), (2, 1), (1, 1)]
NEIGH6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


# ---------- voxel design (original clock-tower massing) ----------

def tower_voxels(spec):
    """Return {(x, y, z): colour_name} for a solid tower + stepped roof + finial; openings recessed."""
    w, walls, roof = spec["size_studs"], spec["wall_layers"], spec["roof_layers"]
    col = spec["colours"]
    vox = {}
    for z in range(walls):
        for x in range(w):
            for y in range(w):
                # quoins alternate long/short every layer (4 along x, then 4 along y) so colour
                # boundaries themselves follow a running bond
                qx, qy = (4, 2) if z % 2 == 0 else (2, 4)
                corner = (x < qx or x >= w - qx) and (y < qy or y >= w - qy)
                c = col["wall"]
                if z < spec["plinth_layers"]:
                    c = col["plinth"]
                elif z in spec["band_layers"]:
                    c = col["band"]
                elif corner:
                    c = col["quoin"]
                vox[(x, y, z)] = c
    door = spec["door"]
    d0 = w // 2 - door["width"] // 2
    for z in range(door["height"]):
        for x in range(d0, d0 + door["width"]):
            for y in range(door["depth"]):
                vox.pop((x, y, z), None)
    for z in range(spec["plinth_layers"], door["height"] + 2):   # white frame, alternating width
        f = 2 if z % 2 == 0 else 1
        for x in range(d0 - f, d0 + door["width"] + f):
            for y in range(2):
                if (x, y, z) in vox:
                    vox[(x, y, z)] = col["trim"]
    win = spec["window"]
    w0 = w // 2 - win["width"] // 2
    for z in range(win["z0"], win["z0"] + win["height"]):
        for k in range(w0, w0 + win["width"]):
            for d in range(win["depth"]):
                vox.pop((k, w - 1 - d, z), None)      # north
                vox.pop((d, k, z), None)              # west
                vox.pop((w - 1 - d, k, z), None)      # east
    clock = spec["clock"]                              # flat dial on the south face
    c0 = w // 2 - clock["size"] // 2
    for z in range(clock["z0"], clock["z0"] + clock["size"]):
        for x in range(c0, c0 + clock["size"]):
            edge = x in (c0, c0 + clock["size"] - 1) or z in (clock["z0"], clock["z0"] + clock["size"] - 1)
            centre = abs(x - (w - 1) / 2) < 1 and abs(z - (clock["z0"] + (clock["size"] - 1) / 2)) < 1
            vox[(x, 0, z)] = col["dial_rim"] if edge else (col["dial_hand"] if centre else col["dial"])
    for k in range(roof):
        lo, hi = k - spec["roof_overhang"], w - k + spec["roof_overhang"]
        if hi - lo < 2:
            break
        for x in range(lo, hi):
            for y in range(lo, hi):
                vox[(x, y, walls + k)] = col["roof"]
        top = walls + k
    fin = spec["finial_layers"]
    m = w // 2
    for z in range(top + 1, top + 1 + fin):
        for x in range(m - 1, m + 1):
            for y in range(m - 1, m + 1):
                vox[(x, y, z)] = col["finial"]
    return vox


# ---------- shell, packing, checks ----------

def hollow_shell(vox, thickness):
    """Keep solid cells within `thickness` (6-neighbour steps) of exterior air. Ground (z < 0) is not air,
    so sealed interiors and the slab under the roof are culled."""
    xs = [c[0] for c in vox]; ys = [c[1] for c in vox]; zs = [c[2] for c in vox]
    lo = (min(xs) - 1, min(ys) - 1, 0)
    hi = (max(xs) + 1, max(ys) + 1, max(zs) + 1)
    inb = lambda c: lo[0] <= c[0] <= hi[0] and lo[1] <= c[1] <= hi[1] and lo[2] <= c[2] <= hi[2]  # noqa: E731
    air = set()
    q = deque([lo, (hi[0], hi[1], hi[2])])
    for s in q:
        air.add(s)
    while q:
        c = q.popleft()
        for d in NEIGH6:
            n = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
            if inb(n) and n not in air and n not in vox:
                air.add(n)
                q.append(n)
    dist = {c: 0 for c in air}
    q = deque(air)
    while q:
        c = q.popleft()
        if dist[c] >= thickness:
            continue
        for d in NEIGH6:
            n = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
            if n in vox and n not in dist:
                dist[n] = dist[c] + 1
                q.append(n)
    return {c: v for c, v in vox.items() if c in dist}


def _fits(cells, x, y, dx, dy, colour, free):
    out = []
    for i in range(dx):
        for j in range(dy):
            c = (x + i, y + j)
            if c not in free or cells[c] != colour:
                return None
            out.append(c)
    return out


def pack_layer(cells, below, z, variant=None):
    """Greedy pack one layer. cells: {(x, y): colour}. below: set of (x, y) occupied in layer z-1.
    Phase A covers unsupported cells first with a brick that also has a supported cell (bridges over
    openings and overhangs); phase B packs the rest in scan order with alternating orientation."""
    v = z % 2 if variant is None else variant
    shapes = SHAPES_EVEN if v % 2 == 0 else SHAPES_ODD
    free = set(cells)
    sup = lambda c: z == 0 or c in below  # noqa: E731
    bricks = []
    for c in sorted(c for c in cells if not sup(c)):
        if c not in free:
            continue
        placed = None
        for dx, dy in shapes:
            for ox in range(dx):
                for oy in range(dy):
                    got = _fits(cells, c[0] - ox, c[1] - oy, dx, dy, cells[c], free)
                    if got and any(sup(g) for g in got):
                        placed = (c[0] - ox, c[1] - oy, dx, dy, got)
                        break
                if placed:
                    break
            if placed:
                break
        if placed is None:
            placed = (c[0], c[1], 1, 1, [c])
        free.difference_update(placed[4])
        bricks.append(placed)
    row_major = (v in (0, 3))
    order = sorted(free, key=(lambda c: (c[1], c[0])) if row_major else (lambda c: (c[0], c[1])))
    for c in order:
        if c not in free:
            continue
        for dx, dy in shapes:
            got = _fits(cells, c[0], c[1], dx, dy, cells[c], free)
            if got:
                free.difference_update(got)
                bricks.append((c[0], c[1], dx, dy, got))
                break
    return bricks


def _owner_map(bricks):
    return {c: k for k, b in enumerate(bricks) for c in b[4]}


def _aligned_with(below_owner, bricks):
    """Joints in this layer whose two cells are also split between two bricks in the layer below."""
    own = _owner_map(bricks)
    n = 0
    for (x, y), k in own.items():
        for dx, dy in ((1, 0), (0, 1)):
            o = (x + dx, y + dy)
            if o in own and own[o] != k and (x, y) in below_owner and o in below_owner:
                n += below_owner[(x, y)] != below_owner[o]
    return n


def pack(shell):
    """Pack layer by layer. Each layer tries 4 variants (orientation preference × scan order) and keeps
    the one with the fewest joints sitting on a joint below (running bond), then fewest bricks."""
    layers = {}
    for (x, y, z), v in shell.items():
        layers.setdefault(z, {})[(x, y)] = v
    bricks, below_owner = [], {}
    for z in sorted(layers):
        below = set(layers.get(z - 1, {}))
        best = None
        for variant in (z % 2, (z + 1) % 2, 2 + z % 2, 2 + (z + 1) % 2):
            cand = pack_layer(layers[z], below, z, variant)
            key = (_aligned_with(below_owner, cand), len(cand))
            if best is None or key < best[0]:
                best = (key, cand)
        layer_bricks = best[1]
        below_owner = _owner_map(layer_bricks) if z + 1 in layers else {}
        for (x, y, dx, dy, got) in layer_bricks:
            bricks.append({"x": x, "y": y, "z": z, "dx": dx, "dy": dy, "colour": layers[z][(x, y)],
                           "cells": {(cx, cy, z) for (cx, cy) in got}})
    return bricks


def count_floating_bricks(bricks):
    """A brick is grounded if it sits on layer 0, or rests (shares an (x, y) cell) on a grounded brick
    in the layer below. Grounding propagates upward only, so a brick that hangs from the underside of
    a grounded brick with nothing beneath it counts as floating. Returns the floating count."""
    by_cell = {}
    for idx, b in enumerate(bricks):
        for cell in b["cells"]:
            by_cell[cell] = idx
    grounded = set(i for i, b in enumerate(bricks) if any(c[2] == 0 for c in b["cells"]))
    frontier = list(grounded)
    while frontier:
        i = frontier.pop()
        for (x, y, z) in bricks[i]["cells"]:
            j = by_cell.get((x, y, z + 1))
            if j is not None and j not in grounded:
                grounded.add(j)
                frontier.append(j)
    return len(bricks) - len(grounded)


def seam_alignment(bricks):
    """Fraction of vertical joints that line up with a joint in the layer above (lower = better bond)."""
    owner = {}
    for idx, b in enumerate(bricks):
        for c in b["cells"]:
            owner[c] = idx
    joints = aligned = 0
    for (x, y, z), i in owner.items():
        for dx, dy in ((1, 0), (0, 1)):
            n = (x + dx, y + dy, z)
            if n in owner and owner[n] != i:
                up_a, up_b = (x, y, z + 1), (n[0], n[1], z + 1)
                if up_a in owner and up_b in owner:
                    joints += 1
                    aligned += owner[up_a] != owner[up_b]
    return (aligned / joints) if joints else 0.0, joints


def jitter_colour(hex_str, rng, jit):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
    hh = (hh + rng.uniform(-jit["hue"], jit["hue"])) % 1.0
    vv = max(0.0, min(1.0, vv * (1.0 + rng.uniform(-jit["value"], jit["value"]))))
    r, g, b = colorsys.hsv_to_rgb(hh, ss, vv)
    return hex_to_rgba("#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255)))


# ---------- mesh voxelizer (P2) ----------

def mesh_triangles(obj):
    """World-space triangles [(a, b, c), ...] of a bpy mesh object."""
    mw = obj.matrix_world
    me = obj.data
    me.calc_loop_triangles()
    co = [mw @ v.co for v in me.vertices]
    return [tuple(tuple(co[k]) for k in lt.vertices) for lt in me.loop_triangles]


def voxelize_triangles(tris, origin, pitch, height):
    """Closed triangle mesh → set of (i, j, k) cells (pitch × pitch × height, cell (0, 0, 0) starting at
    origin). Each column casts a vertical ray through its cell centre; crossings sorted by z fill the
    cells whose centre lies inside (parity). Triangles are bucketed by column so cost ~ surface area."""
    ox, oy, oz = origin
    eps = 1e-7 * pitch                      # nudge the ray off shared edges and vertices
    buckets = {}
    for tri in tris:
        xs = [v[0] for v in tri]; ys = [v[1] for v in tri]
        for i in range(int((min(xs) - ox) // pitch), int((max(xs) - ox) // pitch) + 1):
            for j in range(int((min(ys) - oy) // pitch), int((max(ys) - oy) // pitch) + 1):
                buckets.setdefault((i, j), []).append(tri)
    cells = set()
    for (i, j), group in buckets.items():
        px, py = ox + (i + 0.5) * pitch + eps, oy + (j + 0.5) * pitch + 1.7 * eps
        hits = []
        for (a, b, c) in group:
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-12:
                continue                    # vertical triangle: the ray grazes it
            u = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / d
            v = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / d
            if u < 0 or v < 0 or u + v > 1:
                continue
            hits.append(a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]))
        hits.sort()
        for z0, z1 in zip(hits[0::2], hits[1::2]):
            k0 = int(-(-((z0 - oz) / height - 0.5) // 1))     # first centre at or above z0
            k1 = int(((z1 - oz) / height - 0.5) // 1)          # last centre at or below z1
            for k in range(k0, k1 + 1):
                cells.add((i, j, k))
    return cells


def _box_tris(x0, y0, z0, x1, y1, z1):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return [t for q in quads for t in ((v[q[0]], v[q[1]], v[q[2]]), (v[q[0]], v[q[2]], v[q[3]]))]


def _sphere_tris(r, seg=48, rings=24):
    import math
    pt = lambda a, b: (r * math.sin(b) * math.cos(a), r * math.sin(b) * math.sin(a), r * math.cos(b))  # noqa: E731
    out = []
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        for j in range(rings):
            b0, b1 = math.pi * j / rings, math.pi * (j + 1) / rings
            p00, p10, p01, p11 = pt(a0, b0), pt(a1, b0), pt(a0, b1), pt(a1, b1)
            if j > 0:
                out.append((p00, p01, p10))
            if j < rings - 1:
                out.append((p10, p01, p11))
    return out


def engine_selftest(pitch, height):
    """Deterministic checks of the P2 engine pieces; reported in build metrics (steps.brickify.selftest)."""
    import math
    import time
    res = {}
    box = voxelize_triangles(_box_tris(0.0, 0.0, 0.0, 2.0, 1.2, 4 * height), (0.0, 0.0, 0.0), pitch, height)
    res["box_cells"], res["box_expected"] = len(box), 10 * 6 * 4
    r = 2.0
    sph = voxelize_triangles(_sphere_tris(r), (-r, -r, -r), pitch, height)
    vol = len(sph) * pitch * pitch * height
    res["sphere_vol_err"] = round(abs(vol / (4.0 / 3.0 * math.pi * r ** 3) - 1.0), 4)
    hang = [{"cells": {(0, 0, 0)}}, {"cells": {(0, 0, 1)}},
            {"cells": {(0, 0, 2), (1, 0, 2), (2, 0, 2), (3, 0, 2)}}, {"cells": {(3, 0, 1)}}]
    res["hanging_floating"] = count_floating_bricks(hang)
    # benchmark: voxelize → shell → pack the sphere (bricks/s on this machine)
    t = time.time()
    vox = {c: "white" for c in voxelize_triangles(_sphere_tris(r), (-r, -r, -r), pitch, height)}
    lo = min(c[2] for c in vox)
    vox = {(c[0], c[1], c[2] - lo): v for c, v in vox.items()}
    packed = pack(hollow_shell(vox, 2))
    dt = max(time.time() - t, 1e-6)
    res["bench_bricks"], res["bench_bricks_per_s"] = len(packed), round(len(packed) / dt, 1)
    res["bench_floating"] = count_floating_bricks(packed)
    res["pass"] = (res["box_cells"] == res["box_expected"] and res["sphere_vol_err"] <= 0.05
                   and res["hanging_floating"] == 1)
    return res


# ---------- mesh ----------

def bricks_mesh(name, bricks, shell, origin, pitch, height, palette, spec):
    gap, segs = spec["seam_gap_m"], spec["stud_segments"]
    sr, sh = spec["stud_radius_frac"] * pitch, spec["stud_height_frac"] * height
    rng = random.Random(palette.get("seed", 0))
    ox, oy, oz = origin
    verts, faces, cols = [], [], []

    def box(x0, y0, z0, x1, y1, z1, c):
        b = len(verts)
        verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                      (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        cols.extend([c] * 8)
        faces.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4),
                      (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])

    import math
    ring = [(math.cos(2 * math.pi * k / segs), math.sin(2 * math.pi * k / segs)) for k in range(segs)]

    def stud(cx, cy, z0, c):
        b = len(verts)
        for (u, v) in ring:
            verts.append((cx + u * sr, cy + v * sr, z0))
        for (u, v) in ring:
            verts.append((cx + u * sr, cy + v * sr, z0 + sh))
        cols.extend([c] * (2 * segs))
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((b + k, b + k2, b + segs + k2, b + segs + k))
        faces.append(tuple(b + segs + k for k in range(segs)))

    studs = 0
    jit = palette.get("jitter", {"hue": 0.0, "value": 0.0})
    for br in bricks:
        c = jitter_colour(palette["colors"][br["colour"]], rng, jit)
        x0, y0, z0 = ox + br["x"] * pitch, oy + br["y"] * pitch, oz + br["z"] * height
        box(x0 + gap, y0 + gap, z0, x0 + br["dx"] * pitch - gap, y0 + br["dy"] * pitch - gap, z0 + height - gap * 0.5, c)
        for (cx, cy, cz) in br["cells"]:
            if (cx, cy, cz + 1) not in shell:            # studs only on exposed tops
                stud(ox + (cx + 0.5) * pitch, oy + (cy + 0.5) * pitch, z0 + height - gap * 0.5, c)
                studs += 1
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k, c in enumerate(cols):
        attr.data[k].color = c
    mesh.color_attributes.active_color = attr
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.calc_loop_triangles()
    return obj, studs, len(mesh.loop_triangles)


def build_brickify(data):
    layout, palette = data["layout"], data["palette"]
    spec = layout["test_form"]
    pitch, height = layout["stud_pitch_m"], layout["brick_height_m"]
    shell = hollow_shell(tower_voxels(spec), spec["shell_thickness"])
    bricks = pack(shell)
    floating = count_floating_bricks(bricks)
    ratio, joints = seam_alignment(bricks)
    cx, cy = spec["centre"]
    w = spec["size_studs"]
    base_z = terrain.height_at(data, cx, cy) - spec.get("embed_m", 0.0)
    origin = (cx - w * pitch / 2.0, cy - w * pitch / 2.0, base_z)
    m = palette.get("material", {})
    mat = vertex_color_material("brick_abs", roughness=m.get("roughness", 0.2), specular=m.get("specular_ior_level", 0.5))
    obj, studs, tris = bricks_mesh("testform_bricks", bricks, shell, origin, pitch, height, palette, spec)
    obj.data.materials.append(mat)
    link_object(obj, get_collection("bricks_z01"))
    by_shape = {}
    for b in bricks:
        k = "%dx%d" % tuple(sorted((b["dx"], b["dy"])))
        by_shape[k] = by_shape.get(k, 0) + 1
    selftest = engine_selftest(pitch, height)
    return {"objects": [obj.name], "tris": tris, "bricks": len(bricks), "floating_bricks": floating,
            "selftest": selftest,
            "shell_cells": len(shell), "studs": studs, "by_shape": by_shape,
            "aligned_seam_ratio": round(ratio, 3), "joints": joints,
            "staggered": bool(joints) and ratio <= spec.get("max_aligned_seam_ratio", 0.3),
            "base_z": round(base_z, 2)}
