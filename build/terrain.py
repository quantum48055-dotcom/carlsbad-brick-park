"""Site terrain: procedural hillside from data/layout.json "terrain" (no elevation service reachable,
see state/BLOCKERS.md). Fine site tile with a skirt, a coarse surround falling to the Pacific, and the
ocean plane. Functions only; deterministic from terrain.seed."""
import math
import random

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


def coast_line_x(layout, y):
    """Waterline x at y: ocean.edge_x plus a seeded wobble (ocean.beach.wobble_m / wobble_scale_m), so the
    coast is not a ruler line. Inside the site the coast is >1.5 km away, so park ground never depends on it."""
    ocean = layout["water"]["ocean"]
    b = ocean.get("beach") or {}
    amp = b.get("wobble_m", 0.0)
    if amp <= 0.0:
        return ocean["edge_x"]
    return ocean["edge_x"] + amp * value_noise(5003.0, y, b.get("wobble_scale_m", 450.0), b.get("seed", 31))


def dune_lift(layout, x, y, coast_x):
    """Low dune ridge parallel to the waterline (ocean.beach.dune_*), its height varying along the coast."""
    b = layout["water"]["ocean"].get("beach") or {}
    h = b.get("dune_h_m", 0.0)
    if h <= 0.0:
        return 0.0
    d = x - coast_x - b.get("dune_offset_m", 85.0)
    w = b.get("dune_width_m", 28.0)
    if abs(d) > 4.0 * w:
        return 0.0
    k = 0.75 + 0.25 * value_noise(7001.0, y, 220.0, b.get("seed", 31) + 3)
    return h * k * math.exp(-(d / w) ** 2)


def raw_height(t, layout, x, y):
    """Ramp (west→east, continued down to sea level at the coast) + dunes + hills + noise."""
    half_x = layout["extent_m"]["half_x"]
    coast_x = coast_line_x(layout, y) if x < -half_x else layout["water"]["ocean"]["edge_x"]
    if x >= -half_x:
        h = t["west_z"] + (t["east_z"] - t["west_z"]) * min(1.0, (x + half_x) / (2.0 * half_x))
        h += max(0.0, x - half_x) * t.get("east_rise", 0.02)
    else:
        k = max(0.0, (x - coast_x) / (-half_x - coast_x))
        h = t["west_z"] * (1.0 - (1.0 - min(1.0, k)) ** 2) if x >= coast_x else \
            (x - coast_x) * (layout["water"]["ocean"].get("beach") or {}).get("underwater_slope", 0.05)
        h += dune_lift(layout, x, y, coast_x)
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


def seam_height(data, x, y):
    """raw_height, eased over the last terrain.seam_m of the site tile onto the straight 50 m cells of the surround, so
    the fine tile and the coarse land beside it meet without a crease."""
    layout = data["layout"]
    t, ext, s = layout["terrain"], layout["extent_m"], layout["terrain"]["surround"]
    h = raw_height(t, layout, x, y)
    seam = t.get("seam_m", 0.0)
    d = min(ext["half_x"] - abs(x), ext["half_y"] - abs(y))
    if seam <= 0.0 or d >= seam or d < 0.0:
        return h
    cell = s["cell_m"]
    i, j = math.floor((x - s["min_x"]) / cell), math.floor((y - s["min_y"]) / cell)
    x0, y0 = s["min_x"] + i * cell, s["min_y"] + j * cell
    fx, fy = (x - x0) / cell, (y - y0) / cell
    q = lambda a, b: raw_height(t, layout, x0 + a * cell, y0 + b * cell)  # noqa: E731
    coarse = (q(0, 0) * (1 - fx) + q(1, 0) * fx) * (1 - fy) + (q(0, 1) * (1 - fx) + q(1, 1) * fx) * fy
    return coarse + (h - coarse) * _smooth(max(0.0, min(1.0, d / seam)))


def terraced_height(data, x, y):
    h = seam_height(data, x, y)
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


def built_surface(names=("site_terrain",)):
    """height(x, y) of the finished meshes themselves (highest hit of the named objects, None outside them). The grid's
    8 m triangles cut the corners of the terrace steps, so the height field can be a metre off the visible ground there."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    trees = []
    for name in names:
        me = bpy.data.objects[name].data
        me.calc_loop_triangles()                           # the very triangles Cycles and the GLB use (quads can split two ways)
        trees.append(BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles]))
    down = Vector((0.0, 0.0, -1.0))

    def height(x, y):
        hits = [t.ray_cast(Vector((x, y, 2000.0)), down)[0] for t in trees]
        return max((h.z for h in hits if h is not None), default=None)
    return height


# ---------- meshes ----------

def _grid_mesh(name, xs, ys, zfun, colfun, skirt=0.0, hide=None, cut=None, split=False):
    """Regular grid → mesh with a per-corner colour attribute. Optional skirt on the border and
    optional `hide(x, y)` that drops interior vertices below the fine tile."""
    verts, cols = [], []
    nx, ny = len(xs), len(ys)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            z = zfun(x, y)
            if hide and hide(x, y):
                z -= 15.0
            verts.append((x, y, z))
            cols.append(colfun(x, y, z))
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            if cut and cut(0.5 * (xs[i] + xs[i + 1]), 0.5 * (ys[j] + ys[j + 1])):
                continue
            a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i
            if not split:
                faces.append((a, b, c, d))
            elif abs(verts[a][2] - verts[c][2]) <= abs(verts[b][2] - verts[d][2]):   # cut each cell along its flatter
                faces += [(a, b, c), (a, c, d)]                                      # diagonal: terrace steps run
            else:                                                                    # clean instead of saw-toothed
                faces += [(a, b, d), (b, c, d)]
    if cut:  # drop the vertices no face uses (the hole), so the mesh carries only the ring
        used = sorted({v for f in faces for v in f})
        remap = {v: k for k, v in enumerate(used)}
        verts, cols = [verts[v] for v in used], [cols[v] for v in used]
        faces = [tuple(remap[v] for v in f) for f in faces]
    if skirt > 0.0:
        # the skirt has its own top corners: sharing them would tilt the border's smooth normals into a bright line
        ring = ([(i, 0) for i in range(nx)] + [(nx - 1, j) for j in range(1, ny)] +
                [(i, ny - 1) for i in range(nx - 2, -1, -1)] + [(0, j) for j in range(ny - 2, 0, -1)])
        base = len(verts)
        for (i, j) in ring:
            x, y, z = verts[j * nx + i]
            verts += [(x, y, z), (x, y, z - skirt)]
            cols += [cols[j * nx + i]] * 2
        n = len(ring)
        for k in range(n):
            a, b = base + 2 * k, base + 2 * ((k + 1) % n)
            faces.append((a, a + 1, b + 1, b))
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


def coast_nodes(layout, xs):
    """Add x nodes every ocean.beach.cell_m across the band the waterline, wet sand and dune wobble through,
    so the beach is resolved (the 50 m surround grid would blur it into one cell)."""
    b = layout["water"]["ocean"].get("beach") or {}
    cell = b.get("cell_m")
    if not cell:
        return xs
    e = layout["water"]["ocean"]["edge_x"]
    lo = e - b.get("wobble_m", 0.0) - 120.0
    hi = e + b.get("wobble_m", 0.0) + b.get("dune_offset_m", 85.0) + b.get("dry_past_dune_m", 35.0) + \
        b.get("grass_blend_m", 60.0) + 60.0
    lo, hi = max(lo, xs[0]), min(hi, xs[-1])
    n = int(math.ceil((hi - lo) / cell))
    return sorted(set(xs) | {round(lo + (hi - lo) * i / n, 3) for i in range(n + 1)})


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
    beach = data["layout"]["water"]["ocean"].get("beach") or {}
    wet = g.get("wet_sand_shade", [0.7, 0.66, 0.6])
    wet_m, wet_blend = beach.get("wet_m", 26.0), beach.get("wet_blend_m", 10.0)
    dry_end = beach.get("dune_offset_m", 85.0) + beach.get("dry_past_dune_m", 35.0)
    grass_blend = beach.get("grass_blend_m", 60.0)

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
        if x < coast_x + 400.0:  # beach: wet sand at the water, dry sand over the dune, ragged edge into the grass
            cx = coast_line_x(data["layout"], y)
            d = x - cx + beach.get("edge_jitter_m", 0.0) * value_noise(x + 3001.0, y, 70.0, seed + 13)
            s = _smooth(max(0.0, min(1.0, (dry_end + grass_blend - d) / grass_blend)))
            sand = shore
            if d < wet_m + wet_blend:
                w = _smooth(max(0.0, min(1.0, (wet_m + wet_blend - d) / wet_blend)))
                sand = [shore[i] + (shore[i] * wet[i] - shore[i]) * w for i in range(3)]
            c = [c[i] + (sand[i] - c[i]) * s for i in range(3)]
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
    tile = _grid_mesh("site_terrain", xs, ys, zfun, colour, skirt=t.get("skirt_m", 4.0), split=True)
    tile.data.materials.append(mat)
    smooth_shade(tile)
    link_object(tile, coll)

    s = t["surround"]
    sx = [s["min_x"] + s["cell_m"] * i for i in range(int((s["max_x"] - s["min_x"]) / s["cell_m"]) + 1)]
    sx = coast_nodes(layout, sx)
    sy = [s["min_y"] + s["cell_m"] * j for j in range(int((s["max_y"] - s["min_y"]) / s["cell_m"]) + 1)]
    hide = lambda x, y: -hx < x < hx and -hy < y < hy  # noqa: E731
    sur = _grid_mesh("surround_terrain", sx, sy, lambda x, y: raw_height(t, layout, x, y), colour, hide=hide)
    sur.data.materials.append(mat)
    smooth_shade(sur)  # shared vertices in the GLB (flat faces split every vertex) and no facet stripes on the beach
    link_object(sur, coll)

    objs = [tile, sur]
    far = t.get("far_ring")
    if far:  # coarse inland/coastal ring out to the horizon so no camera sees past the ground
        fx = _outward_nodes(s["min_x"], s["max_x"], far["min_x"], far["max_x"], far["first_cell_m"], far["growth"])
        fy = _outward_nodes(s["min_y"], s["max_y"], far["min_y"], far["max_y"], far["first_cell_m"], far["growth"])
        if far.get("fill_inner", False):  # reuse the surround's own edge nodes between its corners: no 4 km cells
            fx = sorted(set(fx) | {round(v, 3) for v in sx})  # north/south of it and no T-junction cracks on the
            fy = sorted(set(fy) | {round(v, 3) for v in sy})  # shared edge
        ov = s["cell_m"] if far.get("fill_inner", False) else 0.0  # one surround cell of overlap, tucked under it,
        inner = lambda x, y: s["min_x"] + ov < x < s["max_x"] - ov and s["min_y"] + ov < y < s["max_y"] - ov  # noqa: E731
        under = lambda x, y: s["min_x"] < x < s["max_x"] and s["min_y"] < y < s["max_y"]  # noqa: E731
        # so the viewer's per-mesh quantization can never open a sky crack on the shared edge
        ring = _grid_mesh("far_terrain", fx, fy, lambda x, y: raw_height(t, layout, x, y) - (4.0 if ov and under(x, y) else 0.0),
                          colour, cut=inner)
        ring.data.materials.append(mat)
        smooth_shade(ring)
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


def lagoon_kerb(data, lagoon, level, rim):
    """Kerb of long blocks round the lagoon, from below the water to just over the shore, so the water's edge is a clean
    curve whatever the 8 m ground triangles do beside it."""
    from massing import colored_mesh
    k, pts, col = lagoon["kerb"], lagoon["outline"], hex_to_rgba(data["palette"]["colors"][lagoon["kerb"]["color"]])
    n, cx, cy = len(pts), *poly_centroid(pts)
    curve = []                                             # Catmull-Rom through the outline, in small steps
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for q in range(12):
            t = q / 12
            curve.append(tuple(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                                      + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    cum = [0.0]
    for a, b in zip(curve, curve[1:] + curve[:1]):
        cum.append(cum[-1] + math.dist(a, b))
    m, rng = int(round(cum[-1] / k["block_m"])), random.Random(23)

    def at(s):
        i = min(len(curve) - 1, next(j for j in range(len(cum)) if cum[j + 1] >= s))
        f, a, b = (s - cum[i]) / (cum[i + 1] - cum[i]), curve[i], curve[(i + 1) % len(curve)]
        x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        r = math.hypot(x - cx, y - cy)
        return x, y, (x - cx) / r, (y - cy) / r
    verts, faces, cols, ground = [], [], [], built_surface()
    for i in range(m):
        ends = (at(cum[-1] * i / m + k["joint_m"] / 2), at(cum[-1] * (i + 1) / m - k["joint_m"] / 2))
        tone = 1.0 + k["tone"] * rng.uniform(-1.0, 1.0)
        top, w, step = rim + k["up_m"], k["width_m"], k["step_m"]
        low = [min(ground(x + nx * (w / 2 + step * q), y + ny * (w / 2 + step * q)) for x, y, nx, ny in ends) for q in range(1, 7)]
        rows = [(-w / 2, w / 2, top)]                       # the kerb, then steps down to wherever the lawn is
        for q, g in enumerate(low):
            if q and rows[-1][2] < low[q - 1] + 0.3:
                break
            rows.append((w / 2 + step * q, w / 2 + step * (q + 1), max(g + 0.12, top - k["drop_m"] * (q + 1))))
        for lo, hi, z in rows:
            b = len(verts)
            for x, y, nx, ny in ends:
                for off, zz, shade in ((lo, level - 1.4, 0.7), (lo, z, 1.0), (hi, z, 1.0), (hi, level - 1.4, 0.7)):
                    verts.append((x + nx * off, y + ny * off, zz))
                    cols.append(tuple(min(1.0, c * tone * shade) for c in col[:3]) + (1.0,))
            faces += [(b, b + 4, b + 5, b + 1), (b + 1, b + 5, b + 6, b + 2), (b + 2, b + 6, b + 7, b + 3)]
        b = len(verts)                                     # mortar: behind the joint, just under the top
        for s in (cum[-1] * (i + 1) / m - k["joint_m"], cum[-1] * (i + 1) / m + k["joint_m"]):
            x, y, nx, ny = at(s % cum[-1])
            for off, zz in ((-w / 2 + 0.05, level - 1.4), (-w / 2 + 0.05, top - 0.05), (w / 2, top - 0.05)):
                verts.append((x + nx * off, y + ny * off, zz))
                cols.append(tuple(c * 0.45 for c in col[:3]) + (1.0,))
        faces += [(b, b + 3, b + 4, b + 1), (b + 1, b + 4, b + 5, b + 2)]
    obj = colored_mesh("lagoon_kerb", verts, faces, cols, vertex_color_material("path_paving", roughness=0.75, specular=0.3))
    link_object(obj, get_collection("water"))
    return obj


def lagoon_level(data):
    lagoon = data["layout"]["water"]["lagoon"]
    return min(terraced_height(data, x, y) for x, y in lagoon["outline"]) - lagoon.get("surface_below_rim_m", 0.3)


def build_water(data):
    """Inland water bodies: the lagoon surface (layout.water.lagoon) sits water.surface_below_rim_m
    under the lowest rim ground, above the basin floor. Fan-triangulated outline."""
    lagoon = data["layout"]["water"].get("lagoon")
    if not lagoon:
        return {"objects": [], "count": 0, "tris": 0}
    outline = lagoon["outline"]
    rim = min(terraced_height(data, x, y) for x, y in outline)
    level = lagoon_level(data)
    cx, cy = poly_centroid(outline)
    floor = height_at(data, cx, cy)
    verts = [(cx, cy, level)] + [(x, y, level) for x, y in outline]
    n = len(outline)
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    mesh = bpy.data.meshes.new("lagoon_water")
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new("lagoon_water", mesh)
    bpy.context.scene.collection.objects.link(obj)
    rim_obj = lagoon_kerb(data, lagoon, level, rim) if lagoon.get("kerb") else None
    w = data["palette"].get("water", {})
    obj.data.materials.append(principled_material("lagoon_water", data["palette"]["colors"][w.get("lagoon", "azure")],
                                                  roughness=w.get("roughness", 0.12), specular=0.5))
    link_object(obj, get_collection("water"))
    return {"objects": [obj.name] + ([rim_obj.name] if rim_obj else []), "count": 1, "tris": n, "lagoon_level": round(level, 3),
            "lagoon_rim": round(rim, 3), "lagoon_floor": round(floor, 3),
            "level_ok": floor < level < rim}


def surround_height(data, x, y):
    """Upper envelope of the built surround mesh at (x, y): raw field at the 50 m grid nodes, max of
    both quad triangulations (the exporter may pick either diagonal), never below the raw field.
    Valid away from the coast band (coast_nodes refines x there)."""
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
