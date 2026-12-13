"""Generic building massing (P1): hotels, aquarium and water park from data/layout.json "massing".
Plain blocks only (no theming, no signage): body, storey glazing bands, roof slab; the water park is
a deck with inset pools and slide towers. Colours come from data/palette.json "massing".
Functions only; deterministic."""
import math

import bpy

from common import get_collection, hex_to_rgba, link_object
from materials import vertex_color_material
from terrain import height_at, poly_centroid


def colored_mesh(name, verts, faces, cols, mat):
    """Mesh with a per-vertex colour attribute "Col" (glTF COLOR_0)."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k, c in enumerate(cols):
        attr.data[k].color = c
    mesh.color_attributes.active_color = attr
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def scale_poly(poly, k, centre=None):
    cx, cy = centre or poly_centroid(poly)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in poly]


def offset_poly(poly, d):
    """Push each vertex d metres outward along the averaged edge normals (convex footprints)."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sgn = -1.0 if area > 0 else 1.0
    out = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        nx = ny = 0.0
        for (px, py), (qx, qy) in (((ax, ay), (bx, by)), ((bx, by), (cx, cy))):
            ex, ey = qx - px, qy - py
            L = math.hypot(ex, ey) or 1.0
            nx += -ey / L * sgn
            ny += ex / L * sgn
        L = math.hypot(nx, ny) or 1.0
        out.append((bx + nx / L * d, by + ny / L * d))
    return out


def prism(acc, poly, z0, z1, col, cap=True):
    """Append a vertical prism (sides + fan top cap) over a convex polygon to acc = (verts, faces, cols)."""
    verts, faces, cols = acc
    n = len(poly)
    base = len(verts)
    for x, y in poly:
        verts += [(x, y, z0), (x, y, z1)]
        cols += [col, col]
    for i in range(n):
        a, b = base + 2 * i, base + 2 * ((i + 1) % n)
        faces.append((a, b, b + 1, a + 1))
    if cap:
        faces.append(tuple(base + 2 * i + 1 for i in range(n)))
    return acc


def ground_span(data, poly, step=4.0):
    """(min, max) ground height over the footprint: vertices, centroid and an interior grid."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    pts = list(poly) + [poly_centroid(poly)]
    nx = max(2, int((max(xs) - min(xs)) / step))
    ny = max(2, int((max(ys) - min(ys)) / step))
    from terrain import point_in_poly
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = min(xs) + (max(xs) - min(xs)) * i / nx
            y = min(ys) + (max(ys) - min(ys)) * j / ny
            if point_in_poly(x, y, poly):
                pts.append((x, y))
    hs = [height_at(data, x, y) for x, y in pts]
    return min(hs), max(hs)


def block_building(data, m, style, pal):
    """Body + one glazing band per storey + roof slab; base sunk below the lowest ground."""
    poly = [tuple(p) for p in m["footprint"]]
    g_lo, g_hi = ground_span(data, poly)
    base, top = g_lo - style.get("sink_m", 0.5), g_hi + m["height_m"]
    roof_t = style.get("roof_m", 1.0)
    body = hex_to_rgba(pal[style["body"]])
    glass = hex_to_rgba(pal[style["glass"]])
    roof = hex_to_rgba(pal[style["roof"]])
    acc = ([], [], [])
    prism(acc, poly, base, top - roof_t, body)
    storey_h = (top - roof_t - g_hi) / max(1, m["storeys"])
    band = offset_poly(poly, 0.08)
    for s in range(m["storeys"]):
        z = g_hi + s * storey_h + storey_h * 0.35
        prism(acc, band, z, z + storey_h * style.get("glass_frac", 0.4), glass, cap=False)
    prism(acc, offset_poly(poly, style.get("roof_overhang_m", 0.6)), top - roof_t, top, roof)
    return acc, base, top, g_lo, g_hi


def water_park(data, m, style, pal):
    """Deck slab, two inset pools, slide towers to height_m above the highest ground."""
    poly = [tuple(p) for p in m["footprint"]]
    g_lo, g_hi = ground_span(data, poly)
    base = g_lo - style.get("sink_m", 0.5)
    deck_z = g_hi + style.get("deck_m", 0.6)
    acc = ([], [], [])
    prism(acc, poly, base, deck_z, hex_to_rgba(pal[style["deck"]]))
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = x1 - x0, y1 - y0
    pool = hex_to_rgba(pal[style["pool"]])
    for (fx0, fy0, fx1, fy1) in style.get("pools", [[0.08, 0.1, 0.55, 0.45], [0.1, 0.58, 0.5, 0.9]]):
        rect = [(x0 + w * fx0, y0 + h * fy0), (x0 + w * fx1, y0 + h * fy0),
                (x0 + w * fx1, y0 + h * fy1), (x0 + w * fx0, y0 + h * fy1)]
        # coping lip well above the deck so the pool water never shares depth with the deck top
        prism(acc, rect, deck_z, deck_z + style.get("pool_lift_m", 0.15), pool)
    top = g_hi + m["height_m"]
    cols = [hex_to_rgba(pal[c]) for c in style["towers"]]
    for k, (fx, fy) in enumerate(style.get("tower_at", [[0.75, 0.25], [0.8, 0.7], [0.65, 0.5]])):
        cx, cy = x0 + w * fx, y0 + h * fy
        r = style.get("tower_half_m", 3.0)
        sq = [(cx - r, cy - r), (cx + r, cy - r), (cx + r, cy + r), (cx - r, cy + r)]
        th = top - k * style.get("tower_step_m", 2.5)
        prism(acc, sq, deck_z, th, cols[k % len(cols)])
        prism(acc, offset_poly(sq, 0.8), th, th + 0.6, hex_to_rgba(pal[style.get("tower_roof", "white")]))
    return acc, base, top, g_lo, g_hi


def build_massing(data):
    entries = data["layout"].get("massing", [])
    pal = data["palette"]["colors"]
    styles = data["palette"].get("massing", {})
    mat = vertex_color_material("massing", roughness=styles.get("roughness", 0.35), specular=0.5)
    objs, report = [], []
    for m in entries:
        style = styles.get(m["kind"], styles.get("hotel"))
        fn = water_park if m["kind"] == "water_park" else block_building
        (verts, faces, cols), base, top, g_lo, g_hi = fn(data, m, style, pal)
        objs.append(colored_mesh(f"mass_{m['id']}", verts, faces, cols, mat))
        report.append({"id": m["id"], "kind": m["kind"], "base": round(base, 3), "top": round(top, 3),
                       "ground_min": round(g_lo, 3), "ground_max": round(g_hi, 3),
                       "grounded": base <= g_lo + 0.1, "height_ok": abs(top - (g_hi + m["height_m"])) <= 0.5})
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    coll = get_collection("massing")
    names = []
    for o in objs:
        link_object(o, coll)
        names.append(o.name)
    return {"objects": names, "count": len(report), "tris": tris, "blocks": report,
            "all_ok": all(r["grounded"] and r["height_ok"] for r in report),
            "pool_lift_m": styles.get("water_park", {}).get("pool_lift_m", 0.15)}
