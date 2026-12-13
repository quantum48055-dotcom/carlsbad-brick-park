"""Site terrain: procedural hillside from data/layout.json "terrain" (no elevation service reachable,
see state/BLOCKERS.md). Fine site tile with a skirt, a coarse surround falling to the Pacific, and the
ocean plane. Functions only; deterministic from terrain.seed."""
import math

import bpy

from common import get_collection, hex_to_rgba, link_object
from materials import principled_material, vertex_color_material


# ---------- height field (pure functions, also used by brickify / later zones) ----------

def _hash01(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def _smooth(t):
    return t * t * (3.0 - 2.0 * t)


def value_noise(x, y, scale, seed):
    """Seeded 2-octave value noise in [-1, 1]."""
    total, amp, norm = 0.0, 1.0, 0.0
    for octave in range(2):
        s = scale / (2 ** octave)
        fx, fy = x / s, y / s
        ix, iy = math.floor(fx), math.floor(fy)
        tx, ty = _smooth(fx - ix), _smooth(fy - iy)
        sd = seed + octave * 101
        a, b = _hash01(ix, iy, sd), _hash01(ix + 1, iy, sd)
        c, d = _hash01(ix, iy + 1, sd), _hash01(ix + 1, iy + 1, sd)
        v = (a + (b - a) * tx) + ((c + (d - c) * tx) - (a + (b - a) * tx)) * ty
        total += (v * 2.0 - 1.0) * amp
        norm += amp
        amp *= 0.5
    return total / norm


def point_in_poly(x, y, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def raw_height(t, layout, x, y):
    """Ramp (west→east, continued down to sea level at the coast) + hills + noise."""
    half_x = layout["extent_m"]["half_x"]
    coast_x = layout["water"]["ocean"]["edge_x"]
    if x >= -half_x:
        h = t["west_z"] + (t["east_z"] - t["west_z"]) * min(1.0, (x + half_x) / (2.0 * half_x))
        h += max(0.0, x - half_x) * t.get("east_rise", 0.02)
    else:
        k = max(0.0, (x - coast_x) / (-half_x - coast_x))
        h = t["west_z"] * (1.0 - (1.0 - min(1.0, k)) ** 2) if x >= coast_x else (x - coast_x) * 0.05
    coast_fade = _smooth(max(0.0, min(1.0, (x - coast_x) / 400.0)))
    for hill in t["hills"]:
        d2 = (x - hill["centre"][0]) ** 2 + (y - hill["centre"][1]) ** 2
        h += hill["height"] * math.exp(-d2 / (2.0 * (hill["radius"] * 0.5) ** 2)) * coast_fade
    h += t["noise_amp_m"] * value_noise(x, y, t["noise_scale_m"], t["seed"]) * coast_fade
    return h


def height_at(data, x, y):
    """Final ground height: raw field, graded pads (flat disc + smooth blend), lagoon basin."""
    layout = data["layout"]
    t = layout["terrain"]
    h = raw_height(t, layout, x, y)
    for pad in t.get("pads", []):
        cx, cy = pad["centre"]
        d = math.hypot(x - cx, y - cy)
        if d < pad["radius"] + pad["blend"]:
            target = raw_height(t, layout, cx, cy) + pad.get("offset", 0.0)
            w = 1.0 if d <= pad["radius"] else 1.0 - _smooth((d - pad["radius"]) / pad["blend"])
            h = h + (target - h) * w
    lagoon = layout["water"].get("lagoon")
    if lagoon and point_in_poly(x, y, lagoon["outline"]):
        h -= lagoon["depth_m"]
    return h


# ---------- meshes ----------

def _grid_mesh(name, xs, ys, zfun, colfun, skirt=0.0, hide=None):
    """Regular grid → mesh with a per-corner colour attribute. Optional skirt on the border and
    optional `hide(x, y)` that drops interior vertices below the fine tile."""
    verts, cols = [], []
    nx, ny = len(xs), len(ys)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            z = zfun(x, y)
            if hide and hide(x, y):
                z -= 4.0
            verts.append((x, y, z))
            cols.append(colfun(x, y, z))
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
             for j in range(ny - 1) for i in range(nx - 1)]
    if skirt > 0.0:
        ring = ([(i, 0) for i in range(nx)] + [(nx - 1, j) for j in range(1, ny)] +
                [(i, ny - 1) for i in range(nx - 2, -1, -1)] + [(0, j) for j in range(ny - 2, 0, -1)])
        base = len(verts)
        for (i, j) in ring:
            x, y, z = verts[j * nx + i]
            verts.append((x, y, z - skirt))
            cols.append(cols[j * nx + i])
        n = len(ring)
        for k in range(n):
            a, b = ring[k], ring[(k + 1) % n]
            ia, ib = a[1] * nx + a[0], b[1] * nx + b[0]
            faces.append((ia, base + k, base + (k + 1) % n, ib))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k, c in enumerate(cols):
        attr.data[k].color = c
    mesh.color_attributes.active_color = attr
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _ground_colour(data, seed):
    pal = data["palette"]["colors"]
    g = data["palette"].get("ground", {})
    base = hex_to_rgba(pal[g.get("grass", "green")])
    dry = hex_to_rgba(pal[g.get("dry", "tan")])
    shore = hex_to_rgba(pal[g.get("shore", "sand")])
    coast_x = data["layout"]["water"]["ocean"]["edge_x"]

    def colour(x, y, z):
        n = 0.5 + 0.5 * value_noise(x + 913.0, y - 377.0, 140.0, seed)
        k = 0.15 + 0.35 * n
        c = [base[i] + (dry[i] - base[i]) * k for i in range(3)]
        if x < coast_x + 140.0:
            s = _smooth(max(0.0, min(1.0, (coast_x + 140.0 - x) / 120.0)))
            c = [c[i] + (shore[i] - c[i]) * s for i in range(3)]
        return (c[0], c[1], c[2], 1.0)
    return colour


def build_terrain(data):
    layout = data["layout"]
    t = layout["terrain"]
    hx, hy = layout["extent_m"]["half_x"], layout["extent_m"]["half_y"]
    g = data["palette"].get("ground", {})
    mat = vertex_color_material("ground", roughness=g.get("roughness", 0.92), specular=g.get("specular", 0.2))
    coll = get_collection("terrain")
    colour = _ground_colour(data, t["seed"])
    zfun = lambda x, y: height_at(data, x, y)  # noqa: E731

    n = int(round(2 * hx / t["grid_m"]))
    xs = [-hx + 2 * hx * i / n for i in range(n + 1)]
    ys = [-hy + 2 * hy * j / n for j in range(n + 1)]
    tile = _grid_mesh("site_terrain", xs, ys, zfun, colour, skirt=t.get("skirt_m", 4.0))
    tile.data.materials.append(mat)
    link_object(tile, coll)

    s = t["surround"]
    sx = [s["min_x"] + s["cell_m"] * i for i in range(int((s["max_x"] - s["min_x"]) / s["cell_m"]) + 1)]
    sy = [s["min_y"] + s["cell_m"] * j for j in range(int((s["max_y"] - s["min_y"]) / s["cell_m"]) + 1)]
    hide = lambda x, y: -hx < x < hx and -hy < y < hy  # noqa: E731
    sur = _grid_mesh("surround_terrain", sx, sy, lambda x, y: raw_height(t, layout, x, y), colour, hide=hide)
    sur.data.materials.append(mat)
    link_object(sur, coll)

    tris = sum(2 * (len(o.data.polygons)) for o in (tile, sur))
    return {"objects": [tile.name, sur.name], "tris": tris, "grid_m": round(2 * hx / n, 3)}


def build_ocean(data):
    """Pacific backdrop plane west of the coast (layout.water.ocean)."""
    ocean = data["layout"]["water"]["ocean"]
    s = data["layout"]["terrain"]["surround"]
    coll = get_collection("water")
    x0, x1 = ocean.get("far_x", -12000.0), ocean["edge_x"] + 300.0
    y0, y1 = -12000.0, 12000.0
    z = ocean["level_z"]
    mesh = bpy.data.meshes.new("ocean")
    mesh.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    obj = bpy.data.objects.new("ocean", mesh)
    bpy.context.scene.collection.objects.link(obj)
    w = data["palette"].get("water", {})
    obj.data.materials.append(principled_material("ocean_water", data["palette"]["colors"][w.get("ocean", "dark_blue")],
                                                  roughness=w.get("roughness", 0.12), specular=0.5))
    link_object(obj, coll)
    return {"objects": [obj.name], "tris": 2, "surround_west_x": s["min_x"]}
