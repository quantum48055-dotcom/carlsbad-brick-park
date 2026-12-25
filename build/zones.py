"""Zone terraces (P1) and original zone themes (P3). The terrace grading itself lives in the height
field (terrain.zone_terraces); this step reports each terrace and lays a narrow hedge kerb just inside every
zone boundary in the neutral kerb tone (palette.ground.kerb), so zones read without looking like
debug outlines.
Functions only."""
from common import get_collection, hex_to_rgba, link_object
from materials import vertex_color_material
from paths import join_objects, resample, ribbon_rows, rows_to_object
from terrain import built_surface, _ground_colour, height_at, point_in_poly, zone_terraces


def inset_polygon(poly, d):
    """Move each vertex d metres toward the inside along its averaged edge normal (CCW or CW)."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    out = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        nx, ny = 0.0, 0.0
        for (px, py), (qx, qy) in (((ax, ay), (bx, by)), ((bx, by), (cx, cy))):
            ex, ey = qx - px, qy - py
            L = (ex * ex + ey * ey) ** 0.5 or 1.0
            nx += -ey / L * sgn
            ny += ex / L * sgn
        L = (nx * nx + ny * ny) ** 0.5 or 1.0
        out.append((bx + nx / L * d, by + ny / L * d))
    return out


def terrace_flatness(data, tz, step=10.0):
    """Max height spread over grid samples deeper than blend_m inside the zone."""
    blend = data["layout"]["terrain"].get("terraces", {}).get("blend_m", 12.0)
    from terrain import dist_to_poly_edge
    x0, y0, x1, y1 = tz["bbox"]
    hs = []
    lagoon = data["layout"]["water"].get("lagoon", {}).get("outline")
    pads = data["layout"]["terrain"].get("pads", [])
    xi = x0
    while xi <= x1:
        yi = y0
        while yi <= y1:
            if (point_in_poly(xi, yi, tz["boundary"]) and dist_to_poly_edge(xi, yi, tz["boundary"]) >= blend
                    and not (lagoon and point_in_poly(xi, yi, lagoon))
                    and all(((xi - p["centre"][0]) ** 2 + (yi - p["centre"][1]) ** 2) ** 0.5 > p["radius"] + p["blend"] for p in pads)):
                hs.append(height_at(data, xi, yi))
            yi += step
        xi += step
    return (max(hs) - min(hs)) if hs else None, len(hs)


def kerb_colfun(data):
    """Kerb colour per vertex. With palette.ground.kerb_shade the kerb is the lawn under it, darkened by that
    factor (a soft hedge line that follows the lawn feather); otherwise the flat palette.ground.kerb tone."""
    g = data["palette"].get("ground", {})
    shade = g.get("kerb_shade")
    if shade is None:
        col = hex_to_rgba(data["palette"]["colors"][g.get("kerb", "light_grey")])
        return lambda x, y, u: col
    ground = _ground_colour(data, data["layout"]["terrain"]["seed"])

    def colfun(x, y, u):
        c = ground(x, y, height_at(data, x, y))
        return (c[0] * shade, c[1] * shade, c[2] * shade, 1.0)
    return colfun


def build_zones(data):
    spec = data["layout"]["terrain"].get("terraces", {})
    mat = vertex_color_material("zone_edging", roughness=data["palette"].get("ground", {}).get("kerb_roughness", 0.5),
                                specular=0.2)
    objs, report = [], []
    colfun, ground = kerb_colfun(data), built_surface()    # a flat edging strip lying on the lawn
    for tz in zone_terraces(data):
        ring = inset_polygon(tz["boundary"], spec.get("edging_inset_m", 1.5))
        samples = resample([list(p) for p in ring], True, 4.0)
        rows = ribbon_rows(data, samples, True, spec.get("edging_width_m", 1.2), spec.get("edging_lift_m", 0.1),
                           colfun, across=1, ground=ground)
        objs.append(rows_to_object(f"{tz['id']}_edging", rows, True, mat))
        spread, n = terrace_flatness(data, tz)
        report.append({"id": tz["id"], "level": tz["level"], "flat_spread_m": None if spread is None else round(spread, 4),
                       "flat_samples": n})
    tris = sum(2 * len(o.data.polygons) for o in objs)
    obj = join_objects(objs, "zone_edging")
    link_object(obj, get_collection("zones"))
    flat_ok = all(r["flat_spread_m"] is not None and r["flat_spread_m"] <= 0.05 for r in report)
    return {"objects": [obj.name], "count": len(report), "tris": tris, "terraces": report, "flat_ok": flat_ok}
