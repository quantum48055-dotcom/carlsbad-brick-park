"""Generic building massing (P1): hotels, aquarium and water park from data/layout.json "massing".
Plain blocks only (no theming, no signage): body, storey glazing bands, roof slab; the water park is
a deck with inset pools and slide towers. Colours come from data/palette.json "massing".
Functions only; deterministic."""
import math
import random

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


def shade(col, k):
    return tuple(min(1.0, c * k) for c in col[:3]) + (1.0,)


def brick_wall(acc, poly, z0, z1, col, spec, rng, floor=None):
    """Large wall bricks (length_m x course_m, half-brick bond) just proud of a plain wall: each brick has its own tone and a
    darker rim where the joint is. floor(x, y): bricks wholly below it are left out (buried in the slope)."""
    verts, faces, cols = acc
    L0, H, out, rim = spec["length_m"], spec["course_m"], spec.get("proud_m", 0.04), spec.get("joint_m", 0.09)
    ring = offset_poly(poly, out)
    n, rows = len(ring), max(1, int(round((z1 - z0) / H)))
    h = (z1 - z0) / rows
    for i in range(n):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]
        L = math.hypot(bx - ax, by - ay)
        m = max(1, int(round(L / L0)))
        w = L / m
        ux, uy = (bx - ax) / L, (by - ay) / L
        for r in range(rows):
            zb, zt = z0 + r * h, z0 + (r + 1) * h
            cuts = [k * w for k in range(m + 1)] if r % 2 == 0 else [0.0] + [(k + 0.5) * w for k in range(m)] + [L]
            for s0, s1 in zip(cuts, cuts[1:]):
                k = 1.0 + spec.get("tone", 0.06) * rng.uniform(-1.0, 1.0)
                if floor and all(floor(ax + ux * s, ay + uy * s) > zt for s in (s0, (s0 + s1) / 2, s1)):
                    continue
                face, edge = shade(col, k), shade(col, k * spec.get("joint_shade", 0.7))
                base = len(verts)
                for d, c in ((0.0, edge), (rim, face)):
                    verts += [(ax + ux * s, ay + uy * s, z) for s, z in ((s0 + d, zb + d), (s1 - d, zb + d), (s1 - d, zt - d), (s0 + d, zt - d))]
                    cols += [c] * 4
                faces += [(base + q, base + (q + 1) % 4, base + 4 + (q + 1) % 4, base + 4 + q) for q in range(4)]
                faces.append((base + 4, base + 5, base + 6, base + 7))


def roof_studs(acc, poly, z, col, spec, rng, hole=None):
    """Rows of big round studs on a flat roof, square to its first edge; none inside hole (the storey standing on it)."""
    from terrain import point_in_poly
    p, r, h, k = spec["stud_pitch_m"], spec["stud_radius_m"], spec["stud_height_m"], 8
    inner = offset_poly(poly, -(r + spec.get("stud_margin_m", 0.5)))
    (ax, ay), (bx, by) = inner[0], inner[1]
    L = math.hypot(bx - ax, by - ay) or 1.0
    ux, uy = (bx - ax) / L, (by - ay) / L
    cx, cy = poly_centroid(inner)
    span = int(max(math.dist((cx, cy), q) for q in inner) / p) + 1
    verts, faces, cols = acc
    for i in range(-span, span + 1):
        for j in range(-span, span + 1):
            x, y = cx + (i + 0.5) * p * ux - (j + 0.5) * p * uy, cy + (i + 0.5) * p * uy + (j + 0.5) * p * ux
            if not point_in_poly(x, y, inner) or (hole and point_in_poly(x, y, hole)):
                continue
            c, base = shade(col, 1.0 + 0.5 * spec.get("tone", 0.06) * rng.uniform(-1.0, 1.0)), len(verts)
            for zz, cc in ((z - 0.02, shade(c, 0.8)), (z + h, c)):
                verts += [(x + r * math.cos(2 * math.pi * q / k), y + r * math.sin(2 * math.pi * q / k), zz) for q in range(k)]
                cols += [cc] * k
            faces += [(base + q, base + (q + 1) % k, base + k + (q + 1) % k, base + k + q) for q in range(k)]
            faces.append(tuple(base + k + q for q in range(k)))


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


def face_toward(poly, target):
    """Index i of the footprint edge (poly[i], poly[i+1]) whose midpoint is nearest the target point."""
    n = len(poly)
    mids = [((poly[i][0] + poly[(i + 1) % n][0]) / 2, (poly[i][1] + poly[(i + 1) % n][1]) / 2) for i in range(n)]
    return min(range(n), key=lambda i: math.dist(mids[i], target))


def canopy_parts(acc, poly, m, spec, g_hi, pal, detail=None, bricks=None, rng=None):
    """Glazed entrance bay + flat projecting canopy on two posts, on the face toward spec["toward"] (or the
    access path start). Plain shapes, no signage."""
    n = len(poly)
    i = face_toward(poly, spec.get("toward") or (m.get("access") or [[0.0, 0.0]])[-1])
    (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
    L = math.hypot(bx - ax, by - ay) or 1.0
    tx, ty = (bx - ax) / L, (by - ay) / L
    cx, cy = poly_centroid(poly)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    nx, ny = -ty, tx
    if (mx - cx) * nx + (my - cy) * ny < 0:
        nx, ny = -nx, -ny
    half = L * spec.get("width_frac", 0.45) / 2
    depth, h, t = spec.get("depth_m", 4.0), spec.get("height_m", 4.5), spec.get("slab_m", 0.5)

    def quad(u0, u1, v0, v1):  # rectangle in face coordinates (u along the face, v outward)
        return [(mx + tx * u + nx * v, my + ty * u + ny * v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    prism(acc, quad(-half, half, 0.0, 0.12), g_hi, g_hi + h, hex_to_rgba(pal[spec.get("glass", "azure")]))
    prism(acc, quad(-half - 0.6, half + 0.6, -0.3, depth), g_hi + h, g_hi + h + t, hex_to_rgba(pal[spec.get("color", "white")]))
    if bricks:
        roof_studs(detail, quad(-half - 0.6, half + 0.6, 0.3, depth), g_hi + h + t, hex_to_rgba(pal[spec.get("color", "white")]), dict(bricks, stud_margin_m=0.2), rng)
    post = hex_to_rgba(pal[spec.get("post_color", spec.get("color", "white"))])
    r = spec.get("post_m", 0.35)
    for u in (-half + 0.4, half - 0.4):
        prism(acc, quad(u - r, u + r, depth - 0.4 - 2 * r, depth - 0.4), g_hi - 0.3, g_hi + h, post)
    return {"face": i, "width_m": round(2 * half, 2), "depth_m": depth}


def block_building(data, m, style, pal, detail=None, bricks=None, rng=None):
    """Body + one glazing band per storey + roof slab; base sunk below the lowest ground. Optional (style):
    apron (paved plinth m["apron_m"] round the footprint), tier (set-back upper block that takes the top
    tier.height_m of height_m), canopy (glazed entrance bay with a projecting slab)."""
    poly = [tuple(p) for p in m["footprint"]]
    g_lo, g_hi = ground_span(data, poly)
    fp_hi = g_hi
    base, top = g_lo - style.get("sink_m", 0.5), g_hi + m["height_m"]
    roof_t = style.get("roof_m", 1.0)
    body = hex_to_rgba(pal[style["body"]])
    glass = hex_to_rgba(pal[style["glass"]])
    roof = hex_to_rgba(pal[style["roof"]])
    acc = ([], [], [])
    extra = {}
    apron_m = m.get("apron_m", 0.0)
    if apron_m > 0:
        ap = style.get("apron", {})
        apoly = offset_poly(poly, apron_m)
        a_lo, a_hi = ground_span(data, apoly)
        a_top = a_hi + ap.get("lift_m", 0.2)
        prism(acc, offset_poly(apoly, ap.get("rim_m", 0.5)), a_lo - style.get("sink_m", 0.5), a_top - 0.06,
              hex_to_rgba(pal[ap.get("rim_color", "sand")]))
        prism(acc, apoly, a_lo - style.get("sink_m", 0.5), a_top, hex_to_rgba(pal[ap.get("color", "light_grey")]))
        base = min(base, a_lo - style.get("sink_m", 0.5))
        extra["apron"] = {"pad_m": apron_m, "top": round(a_top, 3), "ground_min": round(a_lo, 3),
                          "ground_max": round(a_hi, 3), "grounded": style.get("sink_m", 0.5) >= 0}
        g_hi = max(g_hi, a_top)        # floors start on the apron
    tier = style.get("tier")
    main_top = top - tier["height_m"] if tier else top
    prism(acc, poly, base, main_top - roof_t, body)
    storey_h = (main_top - roof_t - g_hi) / max(1, m["storeys"])
    band = offset_poly(poly, 0.08)
    panes = []
    for s in range(m["storeys"]):
        z = g_hi + s * storey_h + storey_h * 0.35
        panes.append((z, z + storey_h * style.get("glass_frac", 0.4)))
        prism(acc, band, *panes[-1], glass, cap=False)
    if bricks:
        edges = [base] + [z for pane in panes for z in pane] + [main_top - roof_t]
        for z0, z1 in zip(edges[::2], edges[1::2]):         # wall courses only between the glazing: nothing lies behind it
            brick_wall(detail, poly, z0, z1, body, bricks, rng, (lambda x, y: height_at(data, x, y)) if z0 == base else None)
        for z0, z1 in panes:                                # glazing as rows of long clear bricks
            brick_wall(detail, band, z0, z1, glass, dict(bricks, length_m=bricks["length_m"] * 1.5, course_m=z1 - z0, proud_m=0.1), rng)
        hole = offset_poly(poly, -(tier["inset_m"] - tier.get("roof_overhang_m", 0.5) - bricks["stud_radius_m"])) if tier else None
        roof_studs(detail, offset_poly(poly, style.get("roof_overhang_m", 0.6)), main_top, roof, bricks, rng, hole)
    prism(acc, offset_poly(poly, style.get("roof_overhang_m", 0.6)), main_top - roof_t, main_top, roof)
    if tier:
        tpoly = offset_poly(poly, -tier["inset_m"])
        t_roof = tier.get("roof_m", roof_t)
        prism(acc, tpoly, main_top - 0.1, top - t_roof, hex_to_rgba(pal[tier.get("body", style["body"])]))
        prism(acc, offset_poly(tpoly, 0.08), main_top + 0.8, top - t_roof - 0.6,
              hex_to_rgba(pal[tier.get("glass", style["glass"])]), cap=False)
        prism(acc, offset_poly(tpoly, tier.get("roof_overhang_m", 0.5)), top - t_roof, top,
              hex_to_rgba(pal[tier.get("roof", style["roof"])]))
        if bricks:
            t_body, t_glass = (hex_to_rgba(pal[tier.get(k, style[k])]) for k in ("body", "glass"))
            zg0, zg1, zt = main_top + 0.8, top - t_roof - 0.6, top - t_roof
            brick_wall(detail, offset_poly(tpoly, 0.08), zg0, zg1, t_glass, dict(bricks, length_m=bricks["length_m"] * 1.5, course_m=zg1 - zg0, proud_m=0.1), rng)
            for z0, z1 in ((main_top, zg0), (zg1, zt)):
                brick_wall(detail, tpoly, z0, z1, t_body, dict(bricks, course_m=z1 - z0), rng)
            roof_studs(detail, offset_poly(tpoly, tier.get("roof_overhang_m", 0.5)), top, hex_to_rgba(pal[tier.get("roof", style["roof"])]), bricks, rng)
        extra["tier"] = {"inset_m": tier["inset_m"], "height_m": tier["height_m"]}
    if style.get("canopy"):
        extra["canopy"] = canopy_parts(acc, poly, m, style["canopy"], g_hi, pal, detail, bricks, rng)
    return acc, base, top, g_lo, fp_hi, extra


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
    objs, report, detail, rng = [], [], ([], [], []), random.Random(data["palette"].get("seed", 1) + 42)
    bricks = styles.get("bricks")
    for m in entries:
        style = styles.get(m["kind"], styles.get("hotel"))
        out = water_park(data, m, style, pal) if m["kind"] == "water_park" else block_building(data, m, style, pal, detail, bricks, rng)
        (verts, faces, cols), base, top, g_lo, g_hi = out[:5]
        extra = out[5] if len(out) > 5 else {}
        objs.append(colored_mesh(f"mass_{m['id']}", verts, faces, cols, mat))
        report.append({"id": m["id"], "kind": m["kind"], "base": round(base, 3), "top": round(top, 3),
                       "ground_min": round(g_lo, 3), "ground_max": round(g_hi, 3),
                       "grounded": base <= g_lo + 0.1, "height_ok": abs(top - (g_hi + m["height_m"])) <= 0.5,
                       **extra})
    if detail[0]:                                          # wall bricks and roof studs of all buildings, one mesh; phones hide it
        objs.append(colored_mesh("massdetail", *detail, mat))
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    coll = get_collection("massing")
    names = []
    for o in objs:
        link_object(o, coll)
        names.append(o.name)
    return {"objects": names, "count": len(report), "tris": tris, "blocks": report,
            "all_ok": all(r["grounded"] and r["height_ok"] for r in report),
            "pool_lift_m": styles.get("water_park", {}).get("pool_lift_m", 0.15)}
