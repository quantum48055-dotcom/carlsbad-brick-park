"""Set-piece props that are not bricks (P3): layout.props, a list of plain data items on the zone terraces.
  cable  sagging rope between two points [x, y, z above ground], optional hanging cabins (colours) or bunting flags (colours)
  sheet  flat water or ice polygon with a rim (rect [w, d] or radius_m, yaw_deg)
One vertex-coloured mesh per zone (props_zNN) so each zone adds one draw call; water and ice sheets join it.
Functions only; deterministic."""
import math

from common import get_collection, hex_to_rgba, link_object
from massing import colored_mesh, prism
from materials import vertex_color_material
from terrain import height_at


def _tube(acc, pts, radius, col, sides=6):
    verts, faces, cols = acc
    base, n = len(verts), len(pts)
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty) or 1.0
        sx, sy = -ty / L, tx / L
        for k in range(sides):
            an = 2 * math.pi * k / sides
            ca, sa = math.cos(an) * radius, math.sin(an) * radius
            verts.append((p[0] + sx * ca, p[1] + sy * ca, p[2] + sa))
            cols.append(col)
    for i in range(n - 1):
        for k in range(sides):
            k1 = (k + 1) % sides
            faces.append((base + i * sides + k, base + i * sides + k1, base + (i + 1) * sides + k1, base + (i + 1) * sides + k))


def _oriented_rect(cx, cy, w, d, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def _cabin(acc, x, y, z, yaw, col, glass, trim):
    """Gondola cabin hanging from (x, y, z): hanger, roof, glazed band, body."""
    rect = lambda w, d: _oriented_rect(x, y, w, d, yaw)  # noqa: E731
    prism(acc, rect(0.1, 0.1), z - 0.9, z, trim)
    prism(acc, rect(1.9, 1.5), z - 1.05, z - 0.9, trim)
    prism(acc, rect(1.7, 1.3), z - 1.85, z - 1.05, glass)
    prism(acc, rect(1.8, 1.4), z - 2.75, z - 1.85, col)
    b = len(acc[0])                                      # underside
    acc[0].extend((px, py, z - 2.75) for px, py in rect(1.8, 1.4))
    acc[2].extend([col] * 4)
    acc[1].append((b + 3, b + 2, b + 1, b))


def _cable(acc, data, item, pal):
    p, q = item["from"], item["to"]
    za, zb = height_at(data, p[0], p[1]) + p[2], height_at(data, q[0], q[1]) + q[2]
    sag, n = item.get("sag_m", 1.0), 24
    at = lambda t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, za + (zb - za) * t - 4 * sag * t * (1 - t))  # noqa: E731
    _tube(acc, [at(i / n) for i in range(n + 1)], item.get("radius_m", 0.05), pal(item.get("color", "black")))
    yaw = math.atan2(q[1] - p[1], q[0] - p[0])
    flags = item.get("flags", [])                        # bunting: a small two-sided triangle every 0.8 m
    m = int(math.dist(p[:2], q[:2]) / 0.8) if flags else 0
    for k in range(m):
        a, b2 = at((k + 0.2) / m), at((k + 0.8) / m)
        c = ((a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2, (a[2] + b2[2]) / 2 - 0.5)
        for tri in ((a, b2, c), (b2, a, c)):
            i = len(acc[0])
            acc[0].extend(tri)
            acc[2].extend([pal(flags[k % len(flags)])] * 3)
            acc[1].append((i, i + 1, i + 2))
    cabins = item.get("cabins", [])
    for k, c in enumerate(cabins):
        _cabin(acc, *at((k + 0.5) / len(cabins)), yaw, pal(c), pal("dark_blue"), pal("light_grey"))


def _sheet(acc, data, item, pal):
    cx, cy = item["centre"]
    z = height_at(data, cx, cy)
    yaw = math.radians(item.get("yaw_deg", 0.0))
    if "radius_m" in item:
        shape = lambda e: [(cx + (item["radius_m"] + e) * math.cos(2 * math.pi * k / 40),  # noqa: E731
                            cy + (item["radius_m"] + e) * math.sin(2 * math.pi * k / 40)) for k in range(40)]
    else:
        w, d = item["rect"]
        shape = lambda e: _oriented_rect(cx, cy, w + 2 * e, d + 2 * e, yaw)  # noqa: E731
    rim = item.get("rim_m", 0.5)
    lift = item.get("lift_m", 0.12)
    up = item.get("rim_up_m", 0.12)
    outer, inner = shape(rim), shape(0.0)
    prism(acc, outer, z - 0.4, z + lift + up, pal(item.get("rim_color", "light_grey")), cap=False)
    b, m = len(acc[0]), len(outer)
    acc[0].extend([(x, y, z + lift + up) for x, y in outer] + [(x, y, z + lift + up) for x, y in inner])
    acc[2].extend([pal(item.get("rim_color", "light_grey"))] * (2 * m))
    acc[1].extend((b + i, b + (i + 1) % m, b + m + (i + 1) % m, b + m + i) for i in range(m))
    b = len(acc[0])
    acc[0].extend((x, y, z + lift) for x, y in inner)
    acc[2].extend([pal(item["color"])] * m)
    acc[1].append(tuple(b + i for i in range(m)))


def build_sculptures(data):
    items = data["layout"].get("props", [])
    pal = lambda name: hex_to_rgba(data["palette"]["colors"][name])  # noqa: E731
    makers = {"cable": _cable, "sheet": _sheet}
    zones, objs, tris = {}, [], 0
    for item in items:
        makers[item["kind"]](zones.setdefault(item["zone"], ([], [], [])), data, item, pal)
    mat = vertex_color_material("props", roughness=0.35, specular=0.5)
    for zone in sorted(zones):
        verts, faces, cols = zones[zone]
        obj = colored_mesh("props_" + zone, verts, faces, cols, mat)
        link_object(obj, get_collection("props"))
        objs.append(obj.name)
        tris += sum(len(f) - 2 for f in faces)
    return {"objects": objs, "count": len(items), "tris": tris}
