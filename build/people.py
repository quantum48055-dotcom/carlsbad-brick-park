"""Original low-poly visitors and street furniture (P3, loop 35), placed from data/scatter.json. Visitors have
natural proportions (about 1.7 m, rounded limbs, hair, everyday clothes) and are not toy figures of any kind.
One smooth-shaded mesh for all visitors and one for lamps and benches. Functions only; deterministic."""
import math

from common import get_collection, hex_to_rgba, link_object
from massing import colored_mesh, prism
from materials import vertex_color_material
from terrain import grid_height, height_at, smooth_shade

SKIN = ("#F1C7A5", "#D9A17A", "#B97A52", "#8A5534", "#5C3823")
HAIR = ("#2B1D16", "#5A3A22", "#A8763E", "#8E8A86")


def _rings(acc, frame, rings, col, n=8):
    """Loft: rings = [(cx, cy, z, rx, ry)] in body space, closed at both ends; frame(x, y, z) -> world."""
    verts, faces, cols = acc
    base = len(verts)
    for cx, cy, z, rx, ry in rings:
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append(frame(cx + rx * math.cos(a), cy + ry * math.sin(a), z))
            cols.append(col)
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = base + i * n + k, base + i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(base + k for k in range(n - 1, -1, -1)))
    faces.append(tuple(base + (len(rings) - 1) * n + k for k in range(n)))


def _ball(acc, frame, c, r, col, n=8, m=5, z_from=0.0):
    """Ellipsoid as a loft (z_from > 0 keeps only the upper part, for hair)."""
    rings = []
    for i in range(m + 1):
        t = z_from + (1.0 - z_from) * i / m
        a = math.pi * t
        k = max(0.12, math.sin(a))
        rings.append((c[0], c[1], c[2] - r[2] * math.cos(a), r[0] * k, r[1] * k))
    _rings(acc, frame, rings, col, n)


def _person(acc, x, y, z, yaw, kind, top, bottom, skin, hair, step):
    s = 0.68 if kind == "child" else 1.0
    c, sn = math.cos(yaw), math.sin(yaw)                       # body +x = walking direction
    frame = lambda u, v, w: (x + (u * c - v * sn) * s, y + (u * sn + v * c) * s, z + w * s)  # noqa: E731
    shoe = tuple(v * 0.35 for v in bottom[:3]) + (1.0,)
    for side in (-1, 1):
        d = 0.16 * side * step                                 # stride
        leg = skin if kind == "dress" else bottom
        _rings(acc, frame, [(d, 0.09 * side, 0.03, 0.05, 0.045), (d * 0.6, 0.09 * side, 0.45, 0.06, 0.055),
                            (0.0, 0.085 * side, 0.86, 0.085, 0.08)], leg, 6)
        _rings(acc, frame, [(d + 0.05, 0.09 * side, 0.0, 0.13, 0.05), (d + 0.03, 0.09 * side, 0.08, 0.09, 0.045)], shoe, 6)
        _rings(acc, frame, [(-d * 0.9, 0.25 * side, 0.82, 0.032, 0.03), (-d * 0.4, 0.235 * side, 1.08, 0.04, 0.038),
                            (0.0, 0.19 * side, 1.38, 0.052, 0.05)], top, 6)
        _ball(acc, frame, (-d * 0.95, 0.25 * side, 0.78), (0.04, 0.03, 0.055), skin, 6, 3)
    if kind == "dress":
        _rings(acc, frame, [(0.0, 0.0, 0.5, 0.25, 0.29), (0.0, 0.0, 0.75, 0.18, 0.22), (0.0, 0.0, 1.02, 0.11, 0.145)], bottom)
    _rings(acc, frame, [(0.0, 0.0, 0.82, 0.12, 0.165), (0.0, 0.0, 1.03, 0.105, 0.145), (0.0, 0.0, 1.27, 0.125, 0.185),
                        (0.0, 0.0, 1.4, 0.09, 0.17), (0.0, 0.0, 1.46, 0.05, 0.07)], top)
    _rings(acc, frame, [(0.0, 0.0, 1.43, 0.045, 0.045), (0.01, 0.0, 1.54, 0.045, 0.045)], skin, 6)
    _ball(acc, frame, (0.015, 0.0, 1.63), (0.092, 0.078, 0.115), skin)
    _ball(acc, frame, (-0.012, 0.0, 1.65), (0.102, 0.09, 0.118), hair, z_from=0.45)
    if kind == "dress":                                        # longer hair at the back
        _ball(acc, frame, (-0.07, 0.0, 1.56), (0.05, 0.075, 0.15), hair, 6, 4)


def _lamp(acc, x, y, z, yaw, pal):
    ring = lambda r, n=8: [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]  # noqa: E731
    prism(acc, ring(0.2), z - 0.2, z + 0.35, pal("dark_green"))
    prism(acc, ring(0.07, 6), z + 0.35, z + 3.3, pal("dark_green"))
    prism(acc, ring(0.22), z + 3.3, z + 3.4, pal("dark_green"))
    prism(acc, ring(0.19), z + 3.4, z + 3.85, pal("yellow"))
    prism(acc, ring(0.27), z + 3.85, z + 3.95, pal("dark_green"))
    prism(acc, ring(0.12), z + 3.95, z + 4.1, pal("dark_green"))


def _bench(acc, x, y, z, yaw, pal):
    c, s = math.cos(yaw), math.sin(yaw)
    rect = lambda x0, x1, y0, y1: [(x + u * c - v * s, y + u * s + v * c) for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]  # noqa: E731
    for u in (-0.8, 0.66):
        prism(acc, rect(u, u + 0.14, -0.25, 0.25), z - 0.1, z + 0.42, pal("dark_grey"))
    prism(acc, rect(-1.0, 1.0, -0.28, 0.28), z + 0.42, z + 0.5, pal("reddish_brown"))
    prism(acc, rect(-1.0, 1.0, 0.24, 0.32), z + 0.6, z + 1.0, pal("reddish_brown"))


def build_people(data):
    sc = data.get("scatter") or {}
    pal = lambda n: hex_to_rgba(data["palette"]["colors"][n])  # noqa: E731
    lift = data["layout"]["paths"].get("lift_m", 0.12)
    ground = lambda x, y: max(grid_height(data, x, y), height_at(data, x, y))  # noqa: E731
    coll, objs, tris = get_collection("people"), [], 0
    folk, street = ([], [], []), ([], [], [])
    for i, (x, y, head, kind, top, bottom, skin, hair) in enumerate(sc.get("visitors", [])):
        _person(folk, x, y, ground(x, y) + lift + 0.02, math.radians(head), kind, pal(top), pal(bottom), hex_to_rgba(SKIN[skin]),
                hex_to_rgba(HAIR[hair]), 1.0 if i % 2 else -1.0)
    for kind, x, y, yaw in sc.get("furniture", []):
        (_lamp if kind == "lamp" else _bench)(street, x, y, ground(x, y), math.radians(yaw), pal)
    for name, acc, smooth in (("visitors", folk, True), ("furniture", street, False)):
        if not acc[0]:
            continue
        obj = colored_mesh(name, *acc, vertex_color_material(name, roughness=0.6 if smooth else 0.4, specular=0.3))
        if smooth:
            smooth_shade(obj)
        link_object(obj, coll)
        objs.append(obj.name)
        tris += sum(len(f) - 2 for f in acc[1])
    return {"objects": objs, "count": len(sc.get("visitors", [])), "furniture": len(sc.get("furniture", [])), "tris": tris}
