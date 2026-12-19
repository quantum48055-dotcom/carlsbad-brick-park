"""Brick engine, skeleton (loop 3): voxel form → hollow shell → greedy pack → stagger → colour jitter →
structure check → one vertex-coloured mesh. P2 grows this into per-zone instanced export with stud LOD.
Functions only; the test form is data-driven by layout.test_form and fully deterministic."""
import colorsys
import random
import time
from collections import deque

import bpy

from common import get_collection, hex_to_rgba
from materials import abs_plastic, object_color_material
import terrain

# (dx, dy) footprints in studs; plates come in P2
SHAPES_EVEN = [(4, 2), (2, 4), (2, 2), (4, 1), (1, 4), (2, 1), (1, 2), (1, 1)]
SHAPES_ODD = [(2, 4), (4, 2), (2, 2), (1, 4), (4, 1), (1, 2), (2, 1), (1, 1)]
KEY_BRICK_WEIGHT = 0.25
SEEDED_VARIANTS = 16       # extra seeded shape-priority variants per layer for wide packs  # wide packs (mesh forms): a stacked seam costs as much as two extra bricks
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
    far = (x + dx - 1, y + dy - 1)           # cheap reject: most misses fail at the far corner
    if far not in free or cells[far] != colour:
        return None
    out = []
    for i in range(dx):
        for j in range(dy):
            c = (x + i, y + j)
            if c not in free or cells[c] != colour:
                return None
            out.append(c)
    return out


def _bridge_joints(cells, free, below_owner, shapes):
    """Place bricks that straddle the joints of the layer below first (running bond on curved forms)."""
    out = []
    for (x, y), k in sorted(below_owner.items()):
        for dx, dy in ((1, 0), (0, 1)):
            o = (x + dx, y + dy)
            if below_owner.get(o, k) == k or (x, y) not in free or o not in free or cells[(x, y)] != cells[o]:
                continue
            for sx, sy in shapes:
                hit = None
                for ox in range(sx):
                    for oy in range(sy):
                        got = _fits(cells, x - ox, y - oy, sx, sy, cells[(x, y)], free)
                        if got and o in got:
                            hit = (x - ox, y - oy, sx, sy, got)
                            break
                    if hit:
                        break
                if hit:
                    free.difference_update(hit[4])
                    out.append(hit)
                    break
    return out


def pack_layer(cells, below, z, variant=None, below_owner=None):
    """Greedy pack one layer. cells: {(x, y): colour}. below: set of (x, y) occupied in layer z-1.
    Phase A covers unsupported cells first with a brick that also has a supported cell (bridges over
    openings and overhangs); phase B packs the rest in scan order with alternating orientation."""
    v = z % 2 if variant is None else variant
    seeded = v >= 16                        # seeded shape priority (fixed seed per variant and layer)
    bridge = v >= 8
    seed = v * 7919 + z
    v = v % 8
    shapes = SHAPES_EVEN if v % 2 == 0 else SHAPES_ODD
    if seeded:
        big, small = shapes[:4], shapes[4:]
        rng = random.Random(seed)
        shapes = rng.sample(big, len(big)) + rng.sample(small, len(small))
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
    if bridge and below_owner:
        bricks.extend(_bridge_joints(cells, free, below_owner, shapes))
    row_major = (v % 4 in (0, 3))
    order = sorted(free, key=(lambda c: (c[1], c[0])) if row_major else (lambda c: (c[0], c[1])),
                   reverse=v >= 4)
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


def _merge_candidates(cells, below_owner, any_joint=False):
    """Candidate joints for _merge_aligned in scan order: same-colour neighbours (cell, cell + x or y),
    on a joint below unless any_joint; plus, per cell, the first candidate index that involves it.
    Depends only on the layer's cells and the layer below, so a layer computes it once for all variants."""
    pairs = []
    for (x, y) in sorted(cells):
        col = cells[(x, y)]
        for dx, dy in ((1, 0), (0, 1)):
            o = (x + dx, y + dy)
            if o not in cells or cells[o] != col:
                continue
            if not any_joint and ((x, y) not in below_owner or o not in below_owner
                                  or below_owner[(x, y)] == below_owner[o]):
                continue
            pairs.append(((x, y), o))
    touch = {}
    for n, (c, o) in enumerate(pairs):
        touch.setdefault(c, n)
        touch.setdefault(o, n)
    return pairs, touch


def _merge_aligned(cells, bricks, below_owner, any_joint=False, cand=None):
    """Merge two same-colour bricks that meet on a joint sitting on a joint below (any joint with
    any_joint=True), when their union is a legal brick (e.g. 1x2 + 1x2 → 2x2 or 1x4). Removes stacked
    seams and stray small bricks without touching any other layer.
    Scans the candidate joints (_merge_candidates) in sorted cell order and always merges the first legal
    pair. After a merge only pairs that touch the merged brick can have changed, so the scan resumes at
    the first of those instead of restarting (same result as a full restart, in far fewer steps)."""
    legal = set(SHAPES_EVEN)
    live = dict(enumerate(bricks))
    own = _owner_map(bricks)
    pairs, touch = cand if cand is not None else _merge_candidates(cells, below_owner, any_joint)
    i = 0
    while i < len(pairs):
        c, o = pairs[i]
        k, j = own[c], own[o]
        if j == k:
            i += 1
            continue
        a, b = live[k], live[j]
        x0, y0 = min(a[0], b[0]), min(a[1], b[1])
        x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
        if (x1 - x0, y1 - y0) not in legal or (x1 - x0) * (y1 - y0) != a[2] * a[3] + b[2] * b[3]:
            i += 1
            continue
        merged = (x0, y0, x1 - x0, y1 - y0, a[4] + b[4])
        live[k] = merged
        del live[j]
        for cc in b[4]:
            own[cc] = k
        i = min([i] + [touch[cc] for cc in merged[4] if cc in touch])
    return [live[k] for k in sorted(live)]


def pack(shell, wide=False, memo=None, grounded_first=False):
    """Pack layer by layer. Each layer tries 4 variants (orientation preference × scan order) and keeps
    the one with the fewest joints sitting on a joint below (running bond), then fewest bricks.
    wide=True (mesh forms) also tries the 4 reversed scan orders; the loop 3 tower keeps the 4.
    memo (a dict kept across calls) caches each layer's choice on its exact inputs (layer cells, cells
    below, ownership of the packed layer below), so a repack after a few support cells were added only
    redoes the layers those cells touch and the ones above; the output is identical with or without it."""
    layers = {}
    for (x, y, z), v in shell.items():
        layers.setdefault(z, {})[(x, y)] = v
    bricks, below_owner = [], {}
    grounded = set()                  # (x, y) of the layer below that belong to grounded bricks
    for z in sorted(layers):
        below = set(layers.get(z - 1, {}))
        gbelow = grounded if z - 1 in layers else set()
        mkey = None
        if memo is not None:
            mkey = (z, wide, grounded_first, frozenset(layers[z].items()), frozenset(below), frozenset(gbelow),
                    frozenset(below_owner.items()))
            hit = memo.get(mkey)
        if memo is not None and hit is not None:
            layer_bricks = hit
            below_owner = _owner_map(layer_bricks) if z + 1 in layers else {}
            grounded = _grounded_cells(layer_bricks, gbelow, z)
            for (x, y, dx, dy, got) in layer_bricks:
                bricks.append({"x": x, "y": y, "z": z, "dx": dx, "dy": dy, "colour": layers[z][(x, y)],
                               "cells": {(cx, cy, z) for (cx, cy) in got}})
            continue
        best = None
        base = (z % 2, (z + 1) % 2, 2 + z % 2, 2 + (z + 1) % 2)
        extra = tuple(4 + b for b in base) + tuple(8 + b for b in base) + tuple(12 + b for b in base)
        extra += tuple(range(16, 16 + SEEDED_VARIANTS))
        if wide:
            m_on = _merge_candidates(layers[z], below_owner)
            m_any = _merge_candidates(layers[z], below_owner, True)
        for variant in base + (extra if wide else ()):
            cand = pack_layer(layers[z], below, z, variant, below_owner)
            if wide:
                cand = _merge_aligned(layers[z], _merge_aligned(layers[z], cand, below_owner, cand=m_on),
                                      below_owner, True, cand=m_any)
            al = _aligned_with(below_owner, cand)
            key = (al + KEY_BRICK_WEIGHT * len(cand), al) if wide else (al, len(cand))
            if grounded_first:                                # a variant that grounds every brick wins
                key = (_ungrounded(cand, gbelow, z),) + key
            if best is None or key < best[0]:
                best = (key, cand)
        layer_bricks = best[1]
        if mkey is not None:
            memo[mkey] = layer_bricks
        below_owner = _owner_map(layer_bricks) if z + 1 in layers else {}
        grounded = _grounded_cells(layer_bricks, gbelow, z)
        for (x, y, dx, dy, got) in layer_bricks:
            bricks.append({"x": x, "y": y, "z": z, "dx": dx, "dy": dy, "colour": layers[z][(x, y)],
                           "cells": {(cx, cy, z) for (cx, cy) in got}})
    return bricks


def _grounded_cells(layer_bricks, grounded_below, z):
    """(x, y) cells of this layer whose brick rests on a grounded cell below (every brick on layer 0)."""
    return {c for b in layer_bricks if z == 0 or any(g in grounded_below for g in b[4]) for c in b[4]}


def _ungrounded(layer_bricks, grounded_below, z):
    return 0 if z == 0 else sum(1 for b in layer_bricks if not any(g in grounded_below for g in b[4]))


def count_floating_bricks(bricks):
    """A brick is grounded if it sits on layer 0, or rests (shares an (x, y) cell) on a grounded brick
    in the layer below. Grounding propagates upward only, so a brick that hangs from the underside of
    a grounded brick with nothing beneath it counts as floating. Returns the floating count."""
    return len(floating_indices(bricks))


def floating_indices(bricks):
    """Indices of bricks with no upward-only chain of stud overlaps to layer 0 (see count_floating_bricks)."""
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
    return set(range(len(bricks))) - grounded


def _corbel_colour(c, cells, fallback):
    """A corbel cell takes the colour of the part it leans on in its own layer (the most common colour of
    its 4-neighbours that are already filled), so a step under an overhang reads as part of the body
    below it, not as a stripe of the overhang's colour; the brick's own colour when it touches nothing."""
    x, y, z = c
    near = [cells[n] for n in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z)) if n in cells]
    for r in (1, 2, 3):                    # no 4-neighbour: nearest filled cell in this layer (a step
        if near:                           # beside a trunk reads as its foot, not the canopy's colour)
            break
        near = [cells[(x + i, y + j, z)] for i in range(-r, r + 1) for j in range(-r, r + 1)
                if max(abs(i), abs(j)) == r and (x + i, y + j, z) in cells]
    return max(sorted(set(near)), key=near.count) if near else fallback


def support_and_pack(shell, solid, max_iter=40, wide=False, lean=False, max_corbel_run=2):
    """Pack the shell; while any brick floats, add a cell directly under each of its cells that has
    nothing below (a cell inside the solid first, so the outside look is unchanged; an exterior
    'corbel' cell coloured like the part it leans on only when no solid cell lies below), then repack. A no-op when
    nothing floats, so forms that already pack clean (the loop 3 tower) stay identical.
    Inward thickening of the layer comes before any corbel. lean=True (form key lean_support, loop 19)
    packs each layer preferring variants that ground every brick, and caps an exterior corbel column at
    max_corbel_run cells, after which the support steps inward toward the ground footprint (a staircase
    to the trunk, not a stilt to the lawn). Returns (bricks, cells, report)."""
    cells = dict(shell)
    added_in = added_out = 0
    run = {}                                   # exterior corbel cell → length of its column so far
    foot = [c for c in solid if c[2] == 0] or list(solid)
    ax = round(sum(c[0] for c in foot) / len(foot))
    ay = round(sum(c[1] for c in foot) / len(foot))
    memo = {}
    bricks = pack(cells, wide, memo, lean)
    it = 0
    for it in range(1, max_iter + 1):
        bad = floating_indices(bricks)
        if not bad:
            it -= 1
            break
        grow = {}
        for i in bad:
            b = bricks[i]
            for (x, y, z) in b["cells"]:
                c = (x, y, z - 1)
                if z == 0 or c in cells:
                    continue
                if c in solid:
                    grow[c] = solid[c]
            if not any((x, y, z - 1) in grow or (x, y, z - 1) in cells for (x, y, z) in b["cells"] if z > 0):
                # nothing solid below: thicken the shell inward in this layer so a wider brick can
                # reach a supported column (keeps the outside look); exterior corbel only as a last step
                inward = {}
                for (x, y, z) in b["cells"]:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        c = (x + dx, y + dy, z)
                        if c in solid and c not in cells:
                            inward[c] = solid[c]
                if inward:
                    grow.update(inward)
                    continue
                for (x, y, z) in b["cells"]:          # stepped exterior corbel, capped at max_corbel_run
                    c = (x, y, z - 1)
                    if z == 0 or c in cells:
                        continue
                    if not lean or run.get((x, y, z), 0) < max_corbel_run:
                        grow[c] = _corbel_colour(c, cells, b["colour"])
                        run[c] = run.get((x, y, z), 0) + 1
                        continue
                    # column long enough: step inward toward the form's ground footprint instead (one
                    # cell beside this one in its own layer plus the cell under that), so the support
                    # leans in as a staircase to the trunk/core rather than a stilt to the lawn
                    sx = (ax > x) - (ax < x)
                    sy = (ay > y) - (ay < y)
                    if abs(ax - x) < abs(ay - y):
                        sx = 0
                    else:
                        sy = 0
                    for n in ((x + sx, y + sy, z), (x + sx, y + sy, z - 1)):
                        if n not in cells:
                            grow[n] = cells[(x, y, z)]
                            run[n] = run.get((x, y, z), 0)
        if not grow:
            break
        for c, v in grow.items():
            if c in solid:
                added_in += 1
            else:
                added_out += 1
            cells[c] = v
        bricks = pack(cells, wide, memo, lean)
    return bricks, cells, {"support_iters": it, "support_cells_interior": added_in,
                           "support_cells_corbel": added_out, "corbel_max_run": corbel_max_run(cells, solid)}


def corbel_max_run(cells, solid):
    """Longest vertical run of exterior (outside the solid) cells in any (x, y) column: a stilt under an
    overhang shows up as a long run. Measured on the packed cells."""
    best = 0
    for (x, y, z) in cells:
        below = (x, y, z - 1)
        if (x, y, z) in solid or (below in cells and below not in solid):
            continue                           # count each run once, from its lowest cell
        n = 0
        while (x, y, z + n) in cells and (x, y, z + n) not in solid:
            n += 1
        best = max(best, n)
    return best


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
    res["bench_unsupported_floating"] = count_floating_bricks(pack(hollow_shell(vox, 2)))
    t = time.time()
    packed, _, sup = support_and_pack(hollow_shell(vox, 2), vox)
    dt = max(time.time() - t, 1e-6)
    res["bench_bricks"], res["bench_bricks_per_s"] = len(packed), round(len(packed) / dt, 1)
    res["bench_floating"] = count_floating_bricks(packed)
    res.update({"bench_" + k: v for k, v in sup.items()})
    res["pass"] = (res["box_cells"] == res["box_expected"] and res["sphere_vol_err"] <= 0.05
                   and res["hanging_floating"] == 1 and res["bench_floating"] == 0)
    return res


# ---------- mesh ----------

def _shape_mesh(key, a, b, pitch, height, gap):
    """Shared body mesh of an a x b brick (a >= b, long side along x), centred in x/y, base at z = 0."""
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    x1, y1, z1 = a * pitch / 2.0 - gap, b * pitch / 2.0 - gap, height - gap * 0.5
    verts = [(-x1, -y1, 0.0), (x1, -y1, 0.0), (x1, y1, 0.0), (-x1, y1, 0.0),
             (-x1, -y1, z1), (x1, -y1, z1), (x1, y1, z1), (-x1, y1, z1)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(key)
    me.from_pydata(verts, [], faces)
    me.update()
    return me


def _stud_mesh(pitch, height, spec):
    """Shared stud mesh: open-bottom cylinder with a top cap, base at z = 0."""
    import math
    me = bpy.data.meshes.get("brick_stud")
    if me is not None:
        return me
    segs = spec["stud_segments"]
    sr, sh = spec["stud_radius_frac"] * pitch, spec["stud_height_frac"] * height
    ring = [(sr * math.cos(2 * math.pi * k / segs), sr * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
    verts = [(x, y, 0.0) for x, y in ring] + [(x, y, sh) for x, y in ring]
    faces = [(k, (k + 1) % segs, segs + (k + 1) % segs, segs + k) for k in range(segs)]
    faces.append(tuple(segs + k for k in range(segs)))
    me = bpy.data.meshes.new("brick_stud")
    me.from_pydata(verts, [], faces)
    # Loop 29: round wall (smooth), sharp cap edge, so the rim can catch the sun as a glint.
    for poly in me.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    if hasattr(me, "set_sharp_from_angle"):              # Blender 4.1+
        me.set_sharp_from_angle(angle=math.radians(45.0))
    elif hasattr(me, "use_auto_smooth"):                 # Blender <= 4.0
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(45.0)
    me.update()
    return me


def _zone_root(zone):
    """One empty per zone; brick instances are its children, so the glTF export step
    (scripts/instance_bricks.mjs) can turn each (zone, shape) group into one EXT_mesh_gpu_instancing node."""
    name = "bricks_" + zone
    obj = bpy.data.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, None)
        get_collection(name).objects.link(obj)
    return obj


def bricks_instances(name, zone, bricks, above, origin, pitch, height, palette, spec, mat):
    """Bricks as linked duplicates: one shared mesh per brick shape and one stud mesh, each object
    carrying its jittered colour (obj.color for Cycles via Object Info; custom prop brick_rgb → glTF
    extras → per-instance _COLOR_0). Studs only where the cell above is not in `above`.
    Returns (objects, studs, tris)."""
    import math
    gap = spec["seam_gap_m"]
    rng = random.Random(palette.get("seed", 0))
    jit = palette.get("jitter", {"hue": 0.0, "value": 0.0})
    ox, oy, oz = origin
    root = _zone_root(zone)
    coll = root.users_collection[0]
    stud_me = _stud_mesh(pitch, height, spec)
    if not len(stud_me.materials):
        stud_me.materials.append(mat)
    objs, studs, tris = [], 0, 0
    stud_tris = spec["stud_segments"] * 2 + (spec["stud_segments"] - 2)

    def place(me, nm, loc, rot_z, c):
        ob = bpy.data.objects.new(nm, me)
        ob.location = loc
        ob.rotation_euler = (0.0, 0.0, rot_z)
        ob.color = c
        ob["brick_rgb"] = [round(v, 6) for v in c[:3]]
        ob.parent = root
        coll.objects.link(ob)
        objs.append(ob)

    for k, br in enumerate(bricks):
        c = jitter_colour(palette["colors"][br["colour"]], rng, jit)
        a, b = max(br["dx"], br["dy"]), min(br["dx"], br["dy"])
        me = _shape_mesh("brick_%dx%d" % (a, b), a, b, pitch, height, gap)
        if not len(me.materials):
            me.materials.append(mat)
        x0, y0, z0 = ox + br["x"] * pitch, oy + br["y"] * pitch, oz + br["z"] * height
        rot = 0.0 if br["dx"] >= br["dy"] else math.pi / 2.0
        place(me, "%s_%04d" % (name, k), (x0 + br["dx"] * pitch / 2.0, y0 + br["dy"] * pitch / 2.0, z0), rot, c)
        tris += 12
        for (cx, cy, cz) in sorted(br["cells"]):
            if (cx, cy, cz + 1) not in above:            # studs only on exposed tops
                place(stud_me, "%s_%04d_s%d" % (name, k, studs),
                      (ox + (cx + 0.5) * pitch, oy + (cy + 0.5) * pitch, z0 + height - gap * 0.5), 0.0, c)
                studs += 1
                tris += stud_tris
    return objs, studs, tris


# ---------- mesh-built forms (P2): layout.brick_forms ----------

def _part_geometry(part):
    """(verts, faces) of one form part in form-local metres (x, y centred on the form, z up from its base)."""
    import math
    if part["shape"] == "cylinder":
        n, r, z0, z1 = part.get("segments", 24), part["radius_m"], part["z0_m"], part["z1_m"]
        rt = part.get("radius_top_m", r) / r          # frustum when the top radius differs
        ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        cx, cy = part.get("centre_m", [0.0, 0.0])      # optional offset from the form centre
        verts = ([(x + cx, y + cy, z0) for x, y in ring] +
                 [(x * rt + cx, y * rt + cy, z1) for x, y in ring])
        faces = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        faces += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        return verts, faces
    if part["shape"] in ("box", "gable", "diamond"):
        return _prism_geometry(part)
    rx, ry, rz = part["radii_m"]                       # ellipsoid: scale → pitch (about y) → yaw → move
    seg, rings = part.get("segments", 40), part.get("rings", 20)
    cx, cy = part.get("centre_m", [0.0, 0.0])
    cz = part["centre_z_m"]
    yaw, pit = math.radians(part.get("yaw_deg", 0.0)), math.radians(part.get("pitch_deg", 0.0))
    verts = [(0.0, 0.0, rz)]
    for j in range(1, rings):
        b = math.pi * j / rings
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((rx * math.sin(b) * math.cos(a), ry * math.sin(b) * math.sin(a), rz * math.cos(b)))
    verts.append((0.0, 0.0, -rz))
    out = []
    for (x, y, z) in verts:
        x, z = x * math.cos(pit) + z * math.sin(pit), -x * math.sin(pit) + z * math.cos(pit)
        x, y = x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw)
        out.append((x + cx, y + cy, z + cz))
    last = len(out) - 1
    faces = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    for j in range(rings - 2):
        a0, a1 = 1 + j * seg, 1 + (j + 1) * seg
        faces += [(a0 + i, a1 + i, a1 + (i + 1) % seg, a0 + (i + 1) % seg) for i in range(seg)]
    b0 = 1 + (rings - 2) * seg
    faces += [(b0 + (i + 1) % seg, b0 + i, last) for i in range(seg)]
    return out, faces


def _prism_geometry(part):
    """Closed box or gable prism (ridge along local x) in form-local metres: size_m [w, d], z0_m..z1_m,
    optional eave_m (gable: wall height where the roof starts, default z0), centre_m, yaw_deg.
    diamond: upright rhombus slab (points at z0 and z1, widest at mid_m, default halfway), size_m [thickness, width],
    optional roll_deg tilts it in its own plane about pivot_m [y, z] (default its lower point)."""
    import math
    w, d = part["size_m"]
    z0, z1 = part["z0_m"], part["z1_m"]
    cx, cy = part.get("centre_m", [0.0, 0.0])
    yaw = math.radians(part.get("yaw_deg", 0.0))
    hw, hd = w / 2.0, d / 2.0
    if part["shape"] == "box":
        prof = [(-hd, z0), (hd, z0), (hd, z1), (-hd, z1)]
    elif part["shape"] == "diamond":
        zm = part.get("mid_m", (z0 + z1) / 2.0)
        prof = [(0.0, z0), (hd, zm), (0.0, z1), (-hd, zm)]
        rl = math.radians(part.get("roll_deg", 0.0))   # optional tilt in its own plane about pivot_m [y, z]
        py, pz = part.get("pivot_m", [0.0, z0])
        prof = [(py + (y - py) * math.cos(rl) - (z - pz) * math.sin(rl),
                 pz + (y - py) * math.sin(rl) + (z - pz) * math.cos(rl)) for y, z in prof]
    else:
        ze = part.get("eave_m", z0)
        prof = [(-hd, z0), (hd, z0), (hd, ze), (0.0, z1), (-hd, ze)]
        prof = [p for i, p in enumerate(prof) if i == 0 or p != prof[i - 1]]
    n = len(prof)
    loc = [(-hw, y, z) for y, z in prof] + [(hw, y, z) for y, z in prof]
    verts = [(x * math.cos(yaw) - y * math.sin(yaw) + cx, x * math.sin(yaw) + y * math.cos(yaw) + cy, z)
             for x, y, z in loc]
    faces = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    faces += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    return verts, faces


def form_voxels(form, pitch, height):
    """Model each part as a bpy mesh object, read it back with mesh_triangles(), voxelize it, and merge
    the parts by priority. Returns ({(i, j, k): colour}, half_extent_m) with cell (0, 0, 0) at
    (-half, -half, 0) in form-local metres."""
    import math
    reach = 0.0
    geo = []
    for part in form["parts"]:
        v, f = _part_geometry(part)
        reach = max(reach, max(math.hypot(x, y) for x, y, _ in v))
        geo.append((part, v, f))
    half = math.ceil(reach / pitch + 1) * pitch
    vox, pri = {}, {}
    for part, v, f in geo:
        me = bpy.data.meshes.new("tmp_" + part["name"])
        me.from_pydata(v, [], f)
        me.update()
        ob = bpy.data.objects.new("tmp_" + part["name"], me)
        tris = mesh_triangles(ob)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        for c in voxelize_triangles(tris, (-half, -half, 0.0), pitch, height):
            if c[2] < 0 or (c[2] + 0.5) * height < part.get("z_min_m", -1.0):   # z_min_m clips a part from below
                continue
            if part["priority"] > pri.get(c, -1):
                vox[c], pri[c] = part["colour"], part["priority"]
    return vox, half


def _seg_dist(px, py, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / ((dx * dx + dy * dy) or 1e-9)))
    return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5


def _line_dist(px, py, pts, closed):
    rng = range(len(pts)) if closed else range(1, len(pts))
    return min(_seg_dist(px, py, pts[i - 1], pts[i]) for i in rng)


def colour_leaks(form, cells, height):
    """Cells whose colour belongs to no part spanning that layer's height (e.g. a support column in the
    cap's colour running down the drum). Measured on the packed cells; 0 means every colour stays in
    its own part's height band."""
    bands = {}
    for part in form["parts"]:
        lo, hi = ((part["z0_m"], part["z1_m"]) if "z0_m" in part else
                  (part["centre_z_m"] - max(part["radii_m"]), part["centre_z_m"] + max(part["radii_m"])))
        bands.setdefault(part["colour"], []).append((lo - height, hi + height))
    return sum(1 for (i, j, k), col in cells.items()
               if not any(lo <= (k + 0.5) * height <= hi for lo, hi in bands.get(col, [])))


def form_clearance(data, form, cells, pitch, origin):
    """Measured from the packed cells' footprint: inside its zone, path-edge and tour-line clearance."""
    zone = next(z for z in data["zones"]["zones"] if z["id"] == form["zone"])
    ox, oy = origin[0], origin[1]
    foot = {(c[0], c[1]) for c in cells}
    corners = [(ox + (i + a) * pitch, oy + (j + b) * pitch) for (i, j) in foot for a in (0, 1) for b in (0, 1)]
    segs = data["layout"]["paths"]["segments"]
    width = data["layout"]["paths"].get("width_m", 6.0)
    path_edge = min(_line_dist(x, y, s["points"], s.get("closed", False)) - s.get("width_m", width) / 2.0
                    for (x, y) in corners for s in segs)
    tour = [p[:2] for p in data["splines"]["tour"]["points"]]
    tour_d = min(_line_dist(x, y, tour, True) for (x, y) in corners)
    inside = all(terrain.point_in_poly(x, y, zone["boundary"]) for (x, y) in corners)
    want = form.get("clearance_min_m", {})
    return {"in_zone": inside, "path_edge_m": round(path_edge, 2), "tour_m": round(tour_d, 2),
            "ok": inside and path_edge >= want.get("path_edge", 3.0) and tour_d >= want.get("tour", 6.0)}


def build_form(data, form, mat, palette, spec):
    pitch, height = data["layout"]["stud_pitch_m"], data["layout"]["brick_height_m"]
    t0 = time.time()
    solid, half = form_voxels(form, pitch, height)
    shell = hollow_shell(solid, form.get("shell_thickness", 2))
    bricks, cells, sup = support_and_pack(shell, solid, wide=True, lean=form.get("lean_support", False))
    engine_s = time.time() - t0
    cx, cy = form["centre"]
    base_z = terrain.height_at(data, cx, cy) - form.get("embed_m", 0.0)
    origin = (cx - half, cy - half, base_z)
    # studs only where the cell above lies outside the solid (truly exposed tops)
    objs, studs, tris = bricks_instances(form["id"], form["zone"], bricks, solid, origin, pitch, height,
                                         palette, spec, mat)
    total_s = time.time() - t0
    ratio, joints = seam_alignment(bricks)
    rep = {"id": form["id"], "engine_s": round(engine_s, 3), "total_s": round(total_s, 3), "objects": len(objs), "bricks": len(bricks),
           "floating_bricks": count_floating_bricks(bricks), "solid_cells": len(solid),
           "shell_cells": len(shell), "studs": studs, "tris": tris, "aligned_seam_ratio": round(ratio, 3),
           "joints": joints, "staggered": bool(joints) and ratio <= spec.get("max_aligned_seam_ratio", 0.3),
           "height_m": round((max(c[2] for c in cells) + 1) * height, 2), "base_z": round(base_z, 2)}
    rep.update(sup)
    rep["colour_leak_cells"] = colour_leaks(form, cells, height)
    rep.update(form_clearance(data, form, cells, pitch, origin))
    return rep


def zone_benchmark(rows):
    """P2 benchmark per zone: bricks, studs, triangles (instanced export geometry, studs included),
    engine seconds (voxelize → shell → support → pack) and total seconds (+ instancing), bricks/s."""
    out = {}
    for zone, bricks, studs, tris, engine_s, total_s in rows:
        z = out.setdefault(zone, {"bricks": 0, "studs": 0, "tris": 0, "engine_s": 0.0, "total_s": 0.0})
        z["bricks"] += bricks
        z["studs"] += studs
        z["tris"] += tris
        z["engine_s"] += engine_s
        z["total_s"] += total_s
    for z in out.values():
        z["engine_s"], z["total_s"] = round(z["engine_s"], 3), round(z["total_s"], 3)
        z["engine_bricks_per_s"] = round(z["bricks"] / max(z["engine_s"], 1e-6), 1)
        z["bricks_per_s"] = round(z["bricks"] / max(z["total_s"], 1e-6), 1)
        z["tris_per_brick"] = round(z["tris"] / max(z["bricks"], 1), 1)
    return out


def build_brickify(data):
    layout, palette = data["layout"], data["palette"]
    spec = layout["test_form"]
    pitch, height = layout["stud_pitch_m"], layout["brick_height_m"]
    t0 = time.time()
    shell = hollow_shell(tower_voxels(spec), spec["shell_thickness"])
    bricks = pack(shell)
    tower_engine_s = time.time() - t0
    floating = count_floating_bricks(bricks)
    ratio, joints = seam_alignment(bricks)
    cx, cy = spec["centre"]
    w = spec["size_studs"]
    base_z = terrain.height_at(data, cx, cy) - spec.get("embed_m", 0.0)
    origin = (cx - w * pitch / 2.0, cy - w * pitch / 2.0, base_z)
    m = palette.get("material", {})
    mat = object_color_material("brick_abs", roughness=m.get("roughness", 0.2), specular=m.get("specular_ior_level", 0.5))
    abs_plastic(mat, m)
    objs, studs, tris = bricks_instances("testform", "z01", bricks, shell, origin, pitch, height, palette, spec, mat)
    tower_total_s = time.time() - t0
    by_shape = {}
    for b in bricks:
        k = "%dx%d" % tuple(sorted((b["dx"], b["dy"])))
        by_shape[k] = by_shape.get(k, 0) + 1
    selftest = engine_selftest(pitch, height)
    forms = [build_form(data, form, mat, palette, spec) for form in layout.get("brick_forms", [])]
    by_zone = {}
    for zone, n in [("z01", len(objs))] + [(f["zone"], fr["objects"]) for f, fr in zip(layout.get("brick_forms", []), forms)]:
        by_zone[zone] = by_zone.get(zone, 0) + n
    zone_bench = zone_benchmark([("z01", len(bricks), studs, tris, tower_engine_s, tower_total_s)] +
                                [(f["zone"], fr["bricks"], fr["studs"], fr["tris"], fr["engine_s"], fr["total_s"])
                                 for f, fr in zip(layout.get("brick_forms", []), forms)])
    tower_staggered = bool(joints) and ratio <= spec.get("max_aligned_seam_ratio", 0.3)
    return {"instances_by_zone": by_zone, "zone_bench": zone_bench, "instance_shapes": sorted(m.name for m in bpy.data.meshes
                                                                    if m.name.startswith("brick_")),
            "tris": tris + sum(f["tris"] for f in forms),
            "bricks": len(bricks) + sum(f["bricks"] for f in forms),
            "floating_bricks": floating + sum(f["floating_bricks"] for f in forms),
            "selftest": selftest, "forms": forms,
            "tower": {"bricks": len(bricks), "floating_bricks": floating, "tris": tris},
            "shell_cells": len(shell), "studs": studs, "by_shape": by_shape,
            "aligned_seam_ratio": round(ratio, 3), "joints": joints,
            "staggered": tower_staggered and all(f["staggered"] for f in forms),
            "forms_placed_ok": all(f["ok"] for f in forms),
            "base_z": round(base_z, 2)}
