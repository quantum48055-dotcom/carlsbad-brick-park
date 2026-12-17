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


def dist_to_poly_edge(x, y, poly):
    best = 1e18
    for i in range(len(poly)):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % len(poly)]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-12)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def poly_centroid(poly):
    a = cx = cy = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    a *= 0.5
    return (cx / (6.0 * a), cy / (6.0 * a)) if abs(a) > 1e-9 else poly[0]


_TERRACES = {}


def zone_terraces(data):
    """One flat terrace per zone (zones.json boundary): level = raw ground at the zone's area
    centroid, rounded to layout.terrain.terraces.round_m. Cached per data dict."""
    key = id(data)
    if key not in _TERRACES:
        layout = data["layout"]
        t = layout["terrain"]
        spec = t.get("terraces", {})
        rnd = spec.get("round_m", 0.5)
        out = []
        for z in data["zones"]["zones"]:
            b = z.get("boundary")
            if not b:
                continue
            cx, cy = poly_centroid(b)
            level = round(raw_height(t, layout, cx, cy) / rnd) * rnd
            xs, ys = [p[0] for p in b], [p[1] for p in b]
            out.append({"id": z["id"], "boundary": b, "level": level, "centroid": (cx, cy),
                        "bbox": (min(xs), min(ys), max(xs), max(ys))})
        _TERRACES[key] = out
    return _TERRACES[key]


def terrace_weight(data, x, y):
    """(terrace, w): w = 1 deep inside a zone, easing to 0 at its boundary over terraces.blend_m."""
    blend = data["layout"]["terrain"].get("terraces", {}).get("blend_m", 12.0)
    for tz in zone_terraces(data):
        x0, y0, x1, y1 = tz["bbox"]
        if x0 <= x <= x1 and y0 <= y <= y1 and point_in_poly(x, y, tz["boundary"]):
            d = dist_to_poly_edge(x, y, tz["boundary"])
            return tz, (1.0 if d >= blend else _smooth(d / blend))
    return None, 0.0


def terraced_height(data, x, y):
    layout = data["layout"]
    h = raw_height(layout["terrain"], layout, x, y)
    tz, w = terrace_weight(data, x, y)
    if tz is not None:
        h += (tz["level"] - h) * w
    return h


def height_at(data, x, y):
    """Final ground height: raw field graded into zone terraces, pads (flat disc + smooth blend),
    lagoon basin."""
    layout = data["layout"]
    t = layout["terrain"]
    h = terraced_height(data, x, y)
    for pad in t.get("pads", []):
        cx, cy = pad["centre"]
        d = math.hypot(x - cx, y - cy)
        if d < pad["radius"] + pad["blend"]:
            target = terraced_height(data, cx, cy) + pad.get("offset", 0.0)
            w = 1.0 if d <= pad["radius"] else 1.0 - _smooth((d - pad["radius"]) / pad["blend"])
            h = h + (target - h) * w
    lagoon = layout["water"].get("lagoon")
    if lagoon and point_in_poly(x, y, lagoon["outline"]):
        h -= lagoon["depth_m"]
    return h


def grid_height(data, x, y):
    """Height of the built site tile (bilinear over its grid nodes), for draping ribbons on it."""
    layout = data["layout"]
    hx, hy = layout["extent_m"]["half_x"], layout["extent_m"]["half_y"]
    n = int(round(2 * hx / layout["terrain"]["grid_m"]))
    gx, gy = 2 * hx / n, 2 * hy / n
    fi, fj = (x + hx) / gx, (y + hy) / gy
    i, j = max(0, min(n - 1, math.floor(fi))), max(0, min(n - 1, math.floor(fj)))
    tx, ty = fi - i, fj - j
    x0, y0 = -hx + i * gx, -hy + j * gy
    a, b = height_at(data, x0, y0), height_at(data, x0 + gx, y0)
    c, d = height_at(data, x0, y0 + gy), height_at(data, x0 + gx, y0 + gy)
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


# ---------- meshes ----------

def _grid_mesh(name, xs, ys, zfun, colfun, skirt=0.0, hide=None, cut=None):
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
             for j in range(ny - 1) for i in range(nx - 1)
             if not (cut and cut(0.5 * (xs[i] + xs[i + 1]), 0.5 * (ys[j] + ys[j + 1])))]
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


def _outward_nodes(lo, hi, far_lo, far_hi, first, growth):
    """Grid nodes that hit the inner rectangle edges exactly and grow geometrically outward."""
    nodes = [lo, hi]
    for start, end, sgn in ((lo, far_lo, -1.0), (hi, far_hi, 1.0)):
        v, cell = start, first
        while (end - v) * sgn > 1e-6:
            v = v + sgn * cell if (end - (v + sgn * cell)) * sgn > cell * 0.3 else end
            nodes.append(v)
            cell *= growth
    return sorted(set(round(n, 3) for n in nodes))


_LAWN_EDGES = {}


def lawn_edges(data):
    """Exterior edges of the zone union (an edge whose outward side is in no other zone), cached.
    Internal zone-zone edges are left out so the lawn tone runs across them without a seam."""
    key = id(data)
    if key not in _LAWN_EDGES:
        tzs = zone_terraces(data)
        segs = []
        for tz in tzs:
            b = tz["boundary"]
            cx, cy = tz["centroid"]
            for i in range(len(b)):
                ax, ay = b[i]
                bx, by = b[(i + 1) % len(b)]
                mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)
                dx, dy = mx - cx, my - cy
                ln = math.hypot(dx, dy) or 1.0
                ox, oy = mx + 1.5 * dx / ln, my + 1.5 * dy / ln
                if not any(o is not tz and point_in_poly(ox, oy, o["boundary"]) for o in tzs):
                    segs.append((ax, ay, bx, by))
        _LAWN_EDGES[key] = segs
    return _LAWN_EDGES[key]


def lawn_weight(data, x, y, seed):
    """Lawn tone weight for the whole park: signed distance to the zone union's outer edge (+ inside),
    noise-jittered, eased from -feather_out_m (0) to +feather_in_m (1). One feather for the park,
    so zone boundaries draw no wedges and the rim draws no plate edge (layout.terrain.lawn)."""
    spec = data["layout"]["terrain"].get("lawn", {})
    f_in, f_out = spec.get("feather_in_m", 18.0), spec.get("feather_out_m", 42.0)
    d = 1e18
    for ax, ay, bx, by in lawn_edges(data):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-12)))
        d = min(d, math.hypot(x - ax - t * dx, y - ay - t * dy))
    inside = any(tz["bbox"][0] - 0.5 <= x <= tz["bbox"][2] + 0.5 and tz["bbox"][1] - 0.5 <= y <= tz["bbox"][3] + 0.5
                 and (point_in_poly(x, y, tz["boundary"]) or dist_to_poly_edge(x, y, tz["boundary"]) < 0.25)
                 for tz in zone_terraces(data))  # a point on a shared zone edge counts as inside
    if d > f_in + f_out + spec.get("jitter_m", 12.0) + 1.0:
        return 1.0 if inside else 0.0
    sd = (d if inside else -d) + spec.get("jitter_m", 12.0) * value_noise(x - 211.0, y + 587.0,
                                                                          spec.get("jitter_scale_m", 55.0), seed + 5)
    return _smooth(max(0.0, min(1.0, (sd + f_out) / (f_in + f_out))))


def _ground_colour(data, seed):
    pal = data["palette"]["colors"]
    g = data["palette"].get("ground", {})
    base = hex_to_rgba(pal[g.get("grass", "green")])
    dry = hex_to_rgba(pal[g.get("dry", "tan")])
    shore = hex_to_rgba(pal[g.get("shore", "sand")])
    lawn = hex_to_rgba(pal[g.get("lawn", "lime")])
    lawn_mix = g.get("lawn_mix", 0.22)
    patch = data["layout"]["terrain"].get("lawn", {}).get("patch", 0.35)
    coast_x = data["layout"]["water"]["ocean"]["edge_x"]
    lagoon = data["layout"]["water"].get("lagoon")

    def colour(x, y, z):
        n = 0.5 + 0.5 * value_noise(x + 913.0, y - 377.0, 140.0, seed)
        k = 0.15 + 0.35 * n
        c = [base[i] + (dry[i] - base[i]) * k for i in range(3)]
        w = lawn_weight(data, x, y, seed) if abs(x) < 460 and abs(y) < 460 else 0.0
        if w > 0.0:  # mown park lawn, one feather for the whole park; the hillside keeps the drier tone
            m = lawn_mix * (1.0 + patch * value_noise(x + 71.0, y - 433.0, 38.0, seed + 9))
            c = [c[i] + (lawn[i] - c[i]) * m * w for i in range(3)]
        if lagoon and point_in_poly(x, y, lagoon["outline"]):
            c = [shore[i] * 0.8 for i in range(3)]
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
    smooth_shade(tile)
    link_object(tile, coll)

    s = t["surround"]
    sx = [s["min_x"] + s["cell_m"] * i for i in range(int((s["max_x"] - s["min_x"]) / s["cell_m"]) + 1)]
    sy = [s["min_y"] + s["cell_m"] * j for j in range(int((s["max_y"] - s["min_y"]) / s["cell_m"]) + 1)]
    hide = lambda x, y: -hx < x < hx and -hy < y < hy  # noqa: E731
    sur = _grid_mesh("surround_terrain", sx, sy, lambda x, y: raw_height(t, layout, x, y), colour, hide=hide)
    sur.data.materials.append(mat)
    link_object(sur, coll)

    objs = [tile, sur]
    far = t.get("far_ring")
    if far:  # coarse inland/coastal ring out to the horizon so no camera sees past the ground
        fx = _outward_nodes(s["min_x"], s["max_x"], far["min_x"], far["max_x"], far["first_cell_m"], far["growth"])
        fy = _outward_nodes(s["min_y"], s["max_y"], far["min_y"], far["max_y"], far["first_cell_m"], far["growth"])
        inner = lambda x, y: s["min_x"] < x < s["max_x"] and s["min_y"] < y < s["max_y"]  # noqa: E731
        ring = _grid_mesh("far_terrain", fx, fy, lambda x, y: raw_height(t, layout, x, y), colour, cut=inner)
        ring.data.materials.append(mat)
        link_object(ring, coll)
        objs.append(ring)
    tris = sum(2 * (len(o.data.polygons)) for o in objs)
    return {"objects": [o.name for o in objs], "tris": tris, "grid_m": round(2 * hx / n, 3),
            "terraces": len(zone_terraces(data))}


def build_ocean(data):
    """Pacific backdrop plane west of the coast (layout.water.ocean)."""
    ocean = data["layout"]["water"]["ocean"]
    s = data["layout"]["terrain"]["surround"]
    coll = get_collection("water")
    x0, x1 = ocean.get("far_x", -12000.0), ocean["edge_x"] + 300.0
    y0, y1 = -ocean.get("half_y", 12000.0), ocean.get("half_y", 12000.0)
    z = ocean["level_z"]
    mesh = bpy.data.meshes.new("ocean")
    mesh.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    obj = bpy.data.objects.new("ocean", mesh)
    bpy.context.scene.collection.objects.link(obj)
    w = data["palette"].get("water", {})
    obj.data.materials.append(principled_material("ocean_water", data["palette"]["colors"][w.get("ocean", "dark_blue")],
                                                  roughness=w.get("ocean_roughness", w.get("roughness", 0.12)),
                                                  specular=w.get("ocean_specular", 0.5)))
    link_object(obj, coll)
    return {"objects": [obj.name], "tris": 2, "surround_west_x": s["min_x"]}


def build_water(data):
    """Inland water bodies: the lagoon surface (layout.water.lagoon) sits water.surface_below_rim_m
    under the lowest rim ground, above the basin floor. Fan-triangulated outline."""
    lagoon = data["layout"]["water"].get("lagoon")
    if not lagoon:
        return {"objects": [], "count": 0, "tris": 0}
    outline = lagoon["outline"]
    rim = min(terraced_height(data, x, y) for x, y in outline)
    level = rim - lagoon.get("surface_below_rim_m", 0.3)
    cx, cy = poly_centroid(outline)
    floor = height_at(data, cx, cy)
    verts = [(cx, cy, level)] + [(x, y, level) for x, y in outline]
    n = len(outline)
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    mesh = bpy.data.meshes.new("lagoon_water")
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new("lagoon_water", mesh)
    bpy.context.scene.collection.objects.link(obj)
    w = data["palette"].get("water", {})
    obj.data.materials.append(principled_material("lagoon_water", data["palette"]["colors"][w.get("lagoon", "azure")],
                                                  roughness=w.get("roughness", 0.12), specular=0.5))
    link_object(obj, get_collection("water"))
    return {"objects": [obj.name], "count": 1, "tris": n, "lagoon_level": round(level, 3),
            "lagoon_rim": round(rim, 3), "lagoon_floor": round(floor, 3),
            "level_ok": floor < level < rim}


def surround_height(data, x, y):
    """Upper envelope of the built surround mesh at (x, y): raw field at the 50 m grid nodes, max of
    both quad triangulations (the exporter may pick either diagonal), never below the raw field."""
    layout = data["layout"]
    t = layout["terrain"]
    s = t["surround"]
    c = s["cell_m"]
    i, j = math.floor((x - s["min_x"]) / c), math.floor((y - s["min_y"]) / c)
    x0, y0 = s["min_x"] + i * c, s["min_y"] + j * c
    u, v = (x - x0) / c, (y - y0) / c
    a = raw_height(t, layout, x0, y0)
    b = raw_height(t, layout, x0 + c, y0)
    d = raw_height(t, layout, x0, y0 + c)
    e = raw_height(t, layout, x0 + c, y0 + c)
    tri1 = a + (b - a) * u + (d - a) * v if u + v <= 1 else e + (d - e) * (1 - u) + (b - e) * (1 - v)
    tri2 = a + (b - a) * u + (e - b) * v if u >= v else a + (e - d) * u + (d - a) * v
    return max(tri1, tri2, raw_height(t, layout, x, y))


def smooth_shade(obj):
    """Smooth-shade every face (works on Blender 4.x and 5.x; no operator context needed)."""
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()
    return obj
