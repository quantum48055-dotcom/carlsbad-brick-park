"""Tracks of data/rides.json (looping coaster, log flume, monorail, canals, lagoon boats): smooth centre line, up vectors,
speed, and the built shape. The sampled lines go to out/ride_tracks.json for the moving cars. Functions only."""
import math

from common import hex_to_rgba
from massing import prism, shade
from rides import catmull_rom_closed, frame_box, frames, ground_low, ground_z, track_centres, tube

G = 9.81
sub = lambda a, b: [a[k] - b[k] for k in range(3)]  # noqa: E731
dot = lambda a, b: sum(p * q for p, q in zip(a, b))  # noqa: E731


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(v):
    n = math.sqrt(dot(v, v)) or 1.0
    return [c / n for c in v]


def loop_points(entry, fwd, spec, step=0.35):
    """Teardrop loop from entry, heading fwd (level): wide at the bottom, tight at the top, drifting side_m to the left.
    Returns [(point, up)]."""
    a, b = (spec["r_low_m"] + spec["r_high_m"]) / 2.0, (spec["r_low_m"] - spec["r_high_m"]) / 2.0
    left, n = cross([0.0, 0.0, 1.0], fwd), 400
    x = z = 0.0
    dense = []
    for i in range(n + 1):
        psi = 2 * math.pi * i / n
        u = i / n
        side = spec["side_m"] * u * u * (3 - 2 * u)
        dense.append(([entry[k] + fwd[k] * x + left[k] * side + (z if k == 2 else 0.0) for k in range(3)],
                      [-math.sin(psi) * fwd[0], -math.sin(psi) * fwd[1], math.cos(psi)]))
        rho = a + b * math.cos(psi + math.pi / n)
        x += rho * math.cos(psi + math.pi / n) * 2 * math.pi / n
        z += rho * math.sin(psi + math.pi / n) * 2 * math.pi / n
    out, run = [dense[0]], 0.0
    for p, q in zip(dense, dense[1:]):
        run += math.dist(p[0], q[0])
        if run >= step:
            out.append(q)
            run = 0.0
    return out


def open_spline(pts, before, after, step):
    """Centripetal curve through pts with given neighbours before the first and after the last point."""
    ring = [before] + pts + [after]
    out = catmull_rom_closed([tuple(p) for p in ring], step)
    # keep only the stretch from the first to the last real point
    i0 = min(range(len(out)), key=lambda i: math.dist(out[i], pts[0]))
    i1 = min(range(len(out)), key=lambda i: math.dist(out[i], pts[-1]))
    return [list(p) for p in out[i0:i1 + 1]]


def resample(rows, ds):
    """Rows (point, up or None, in_loop) of a closed line at an even spacing near ds. Returns (rows, exact spacing)."""
    ring = rows + [rows[0]]
    cum = [0.0]
    for a, b in zip(ring, ring[1:]):
        cum.append(cum[-1] + math.dist(a[0], b[0]))
    n = max(8, int(round(cum[-1] / ds)))
    out, j = [], 0
    for i in range(n):
        s = cum[-1] * i / n
        while cum[j + 1] < s:
            j += 1
        f = (s - cum[j]) / ((cum[j + 1] - cum[j]) or 1.0)
        a, b = ring[j], ring[j + 1]
        up = [a[1][k] + (b[1][k] - a[1][k]) * f for k in range(3)] if a[1] and b[1] else (a[1] or b[1])
        out.append(([a[0][k] + (b[0][k] - a[0][k]) * f for k in range(3)], up, a[2] and b[2]))
    return out, cum[-1] / n


def centre_line(data, tr, level, ds):
    """[(point, up or None, in_loop)], spacing. Heights are above the built ground (or above `level`)."""
    base = (lambda x, y: level) if level is not None else (lambda x, y: ground_z(data, x, y))
    pts = [[p[0], p[1], base(p[0], p[1]) + p[2]] for p in tr["points"]]
    loop = tr.get("loop")
    if not loop:
        return resample([(list(p), None, False) for p in catmull_rom_closed([tuple(p) for p in pts], 0.25)], ds)
    i = loop["after"]
    entry, fwd = pts[i], unit([pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1], 0.0])
    ring = loop_points(entry, fwd, loop)
    rest = pts[i + 1:] + pts[:i + 1]
    rest[0] = list(ring[-1][0])
    back = [rest[0][k] - 8.0 * fwd[k] for k in range(3)]
    on = [entry[k] + 8.0 * fwd[k] for k in range(3)]
    rows = [(p, None, False) for p in open_spline(rest, back, on, 0.25)]
    rows = rows[:-1] + [(p, u, True) for p, u in ring[:-1]]
    k0 = min(range(len(rows)), key=lambda k: math.dist(rows[k][0], pts[0]))      # start at the station
    return resample(rows[k0:] + rows[:k0], ds)


def speeds(line, ds, tr, spec):
    """Metres a second at every sample: constant, or by energy from the highest point with a little friction (web/ride.js)."""
    n = len(line)
    if spec["mode"] == "const":
        return [spec["mps"]] * n
    peak = max(range(n), key=lambda i: line[i][2])
    v, out = spec["lift_mps"], []
    for i in range(n):
        if i * ds <= tr.get("station_m", 0.0):
            v = 2.5
        elif i <= peak:
            v = min(spec["lift_mps"], v + 0.4)
        else:
            e = spec["lift_mps"] ** 2 + 2 * G * (line[peak][2] - line[i][2]) - 2 * spec["friction"] * G * (i - peak) * ds
            v = min(spec.get("cap_mps", 99.0), max(spec["floor_mps"], math.sqrt(max(0.0, e))))
        left = (n - i) * ds                                # brakes before the station
        out.append(min(v, 2.5 + max(0.0, left - 4.0) * 0.45))
    return out


def with_ups(rows, ds, v, bank_deg):
    """Forward and up at every sample; turns lean inward by the pull at that speed, evened out over a few metres."""
    n = len(rows)
    pts = [r[0] for r in rows]
    fwd = [unit(sub(pts[(i + 1) % n], pts[i - 1])) for i in range(n)]
    lean = []
    for i in range(n):
        if rows[i][2] or not bank_deg:
            lean.append(0.0)
            continue
        a, b = fwd[i - 3], fwd[(i + 3) % n]
        w = math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]) / (6 * ds)
        lean.append(max(-1.0, min(1.0, math.atan(v[i] ** 2 * w / G) * 0.85 / math.radians(bank_deg))) * math.radians(bank_deg))
    w = max(1, int(round(4.0 / ds)))
    for _ in range(2):
        lean = [sum(lean[(i + d) % n] for d in range(-w, w + 1)) / (2 * w + 1) for i in range(n)]
    ups = []
    for i in range(n):
        up = rows[i][1] or unit([(1.0 if k == 2 else 0.0) - fwd[i][2] * fwd[i][k] for k in range(3)])
        left = cross(up, fwd[i])
        c, s = math.cos(lean[i]), math.sin(lean[i])
        ups.append(unit([up[k] * c + left[k] * s for k in range(3)]))
    return fwd, ups


def table(pts, ups, v, ds):
    """The viewer's and the films' table: position + up per row, second per row; the last row closes the ring."""
    t = [0.0]
    for i in range(len(pts)):
        t.append(t[-1] + 2 * ds / (v[i] + v[(i + 1) % len(pts)]))
    rows = [[round(c, 3) for c in p] + [round(c, 4) for c in u] for p, u in zip(pts, ups)]
    return {"ds": round(ds, 6), "p": rows + [rows[0]], "t": [round(q, 3) for q in t]}


def sample_track(data, tr, level=None):
    ds = {"coaster": 0.5, "channel": 0.8, "beam": 1.4}.get(tr["kind"], 1.0)
    rows, ds = centre_line(data, tr, level, ds)
    v = speeds([r[0] for r in rows], ds, tr, tr["speed"])
    fwd, ups = with_ups(rows, ds, v, tr.get("bank_deg", 0.0))
    return {"rows": rows, "pts": [r[0] for r in rows], "fwd": fwd, "ups": ups, "v": v, "ds": ds}


def old_coaster_table(data, c):
    """Table of a coaster of splines.json on the very line its rails were swept on, with the speed model of web/ride.js."""
    line = [(list(p), None, False) for p in track_centres(data, c)]
    rows, ds = resample(line, 1.0)
    pts = [r[0] for r in rows]
    v = speeds(pts, ds, {"station_m": (c.get("station_m") or [0, 0])[1]}, {"mode": "gravity", "lift_mps": 3.0, "friction": 0.018, "floor_mps": 4.0})
    return table(pts, [f[2] for f in frames([tuple(p) for p in pts])], v, ds)


# ---------- built shapes ----------

def side_frames(tk):
    """(tangent, right, up) per sample, the order build/rides.py uses."""
    return [(f, cross(f, u), u) for f, u in zip(tk["fwd"], tk["ups"])]


def sweep(acc, pts, fr, profile, col, keep=None, tone=None):
    """Closed profile [(right, up), ...] swept along a closed line; keep(i) = draw the stretch i..i+1; tone(i) = shade."""
    verts, faces, cols = acc
    n, m = len(pts), len(profile)
    for i in range(n):
        if keep and not keep(i):
            continue
        j = (i + 1) % n
        c = shade(col, tone(i)) if tone else col
        b = len(verts)
        for q in (i, j):
            t, s, u = fr[q]
            verts.extend(tuple(pts[q][k] + s[k] * x + u[k] * y for k in range(3)) for x, y in profile)
            cols.extend([c] * m)
        faces.extend((b + k, b + (k + 1) % m, b + m + (k + 1) % m, b + m + k) for k in range(m))


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def studs_on(acc, pts, fr, right, up, col, ds, every=0.8, r=0.24, h=0.1, keep=None):
    verts, faces, cols = acc
    step, n = max(1, int(round(every / ds))), 6
    for i in range(0, len(pts), step):
        if keep and not keep(i):
            continue
        t, s, u = fr[i]
        b = len(verts)
        for hh in (0.0, h):
            for k in range(n):
                a = 2 * math.pi * k / n
                verts.append(tuple(pts[i][c] + s[c] * (right + r * math.cos(a)) + t[c] * r * math.sin(a) + u[c] * (up + hh) for c in range(3)))
                cols.append(col)
        faces.extend((b + k, b + n + k, b + n + (k + 1) % n, b + (k + 1) % n) for k in range(n))
        faces.append(tuple(b + n + k for k in reversed(range(n))))


def column(acc, data, x, y, top, r, col, sides=8, foot=True):
    lo, hi = ground_low(data, x, y) - 0.1, ground_z(data, x, y)
    ringp = lambda q: [(x + q * math.cos(2 * math.pi * k / sides), y + q * math.sin(2 * math.pi * k / sides)) for k in range(sides)]  # noqa: E731
    prism(acc, ringp(r), lo, top, col)
    if foot:
        sq = 2.0 * r
        prism(acc, [(x - sq, y - sq), (x + sq, y - sq), (x + sq, y + sq), (x - sq, y + sq)], lo, hi + 0.14, col)



def on_path(data, x, y, extra):
    for s in data["layout"]["paths"]["segments"]:
        pts, m = s["points"], len(s["points"])
        for k in range(m if s.get("closed") else m - 1):
            (ax, ay), (bx, by) = pts[k][:2], pts[(k + 1) % m][:2]
            dx, dy = bx - ax, by - ay
            q = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1e-9)))
            if math.hypot(x - ax - q * dx, y - ay - q * dy) < s["width_m"] / 2 + extra:
                return True
    return False


def build_coaster_track(data, tr, tk, pal, detail):
    acc, spec, col = ([], [], []), tr["track"], lambda k: hex_to_rgba(pal[tr["colors"][k]])
    pts, fr, ds, n = tk["pts"], side_frames(tk), tk["ds"], len(tk["pts"])
    off = lambda right, up: [tuple(p[c] + s[c] * right + u[c] * up for c in range(3)) for p, (t, s, u) in zip(pts, fr)]  # noqa: E731
    for side in (-1, 1):
        tube(acc, off(side * spec["gauge_m"] / 2, 0.0), fr, spec["rail_r_m"], 8, col("rail"))
    tube(acc, off(0.0, -spec["spine_drop_m"]), fr, spec["spine_r_m"], 6, col("spine"))
    smooth = len(acc[1])
    dark = hex_to_rgba(pal["dark_grey"])
    for i in range(0, n, max(1, int(round(spec["tie_every_m"] / ds)))):
        frame_box(acc, pts[i], fr[i], spec["gauge_m"] + 0.3, 0.22, -spec["rail_r_m"] - 0.12, -spec["rail_r_m"] + 0.02, dark)
    supports, step = 0, max(1, int(round(spec["support_every_m"] / ds)))
    for i in range(0, n, step):
        (x, y, z), loop = pts[i], tk["rows"][i][2]
        if loop or tk["ups"][i][2] < 0.5 or z - ground_z(data, x, y) < 1.0:
            continue
        top = z - spec["spine_drop_m"] - 0.1
        if any(math.hypot(q[0] - x, q[1] - y) < 1.9 and q[2] < top - 0.5 and min(abs(i - k), n - abs(i - k)) * ds > 6.0 for k, q in enumerate(pts)) or on_path(data, x, y, 0.6):
            continue                                       # another stretch of track passes under here
        column(acc, data, x, y, top, spec["support_r_m"], col("support"))
        supports += 1
    crown = [i for i in range(n) if tk["rows"][i][2]]
    if crown:                                              # a frame beside the loop holds its top
        i = max(crown, key=lambda k: pts[k][2])
        t, s, u = fr[i]
        top = pts[i][2] + 1.3
        ends = [(pts[i][0] + s[0] * q, pts[i][1] + s[1] * q) for q in (-3.6, 3.6)]
        for x, y in ends:
            column(acc, data, x, y, top, 0.3, col("support"))
        mid = [(ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2, top]
        frame_box(acc, mid, ([-s[1], s[0], 0.0], [s[0], s[1], 0.0], [0.0, 0.0, 1.0]), 7.8, 0.6, -0.5, 0.1, col("support"))
        frame_box(acc, mid, ([-s[1], s[0], 0.0], [s[0], s[1], 0.0], [0.0, 0.0, 1.0]), 0.4, 0.4, -1.1, -0.4, col("spine"))
    m = int(tr["station_m"] / ds)                          # platform along the station straight, studded
    a, b = pts[2], pts[m]
    t = unit(sub(b, a))
    s = cross(t, [0.0, 0.0, 1.0])
    L, g = math.dist(a, b), min(ground_low(data, *p[:2]) for p in pts[2:m]) - 0.05
    c = [(a[k] + b[k]) / 2 + s[k] * 2.35 for k in range(2)]
    poly = [(c[0] + t[0] * p * L / 2 + s[0] * q * 1.4, c[1] + t[1] * p * L / 2 + s[1] * q * 1.4) for p, q in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    prism(acc, poly, g, a[2] - 0.2, hex_to_rgba(pal["light_grey"]))
    line = [[c[0] + t[0] * (0.8 * k + 0.4 - L / 2), c[1] + t[1] * (0.8 * k + 0.4 - L / 2), a[2] - 0.2] for k in range(int(L / 0.8))]
    flat = [(t, s, [0.0, 0.0, 1.0])] * len(line)
    for q in (-0.8, 0.0, 0.8):
        studs_on(detail, line, flat, q, 0.0, hex_to_rgba(pal["light_grey"]), 0.8)
    return acc, smooth, {"supports": supports, "loop_top_m": round(max(pts[i][2] for i in crown) - pts[crown[0]][2], 1) if crown else 0.0}


def build_channel(data, tr, tk, pal, detail, water):
    """Trough with block walls and a strip of water; on columns where it runs high. water = the shared water mesh, detail = the
    shared mesh of small studs, which phones leave out."""
    spec, acc = tr["channel"], ([], [], [])
    pts, fr, ds, n = tk["pts"], side_frames(tk), tk["ds"], len(tk["pts"])
    pool, half, top = tr.get("pool"), spec["width_m"] / 2, spec["wall_m"] * 0.45
    if pool:
        ca, sa = math.cos(math.radians(pool["yaw_deg"])), math.sin(math.radians(pool["yaw_deg"]))

    def dry(i, grow=0.0):
        if not pool:
            return True
        dx, dy = pts[i][0] - pool["at"][0], pts[i][1] - pool["at"][1]
        return not (abs(dx * ca + dy * sa) < pool["half"][0] + grow and abs(dy * ca - dx * sa) < pool["half"][1] and pts[i][2] < ground_z(data, *pts[i][:2]) + pool["level_m"] + 0.35)
    keep = lambda i: dry(i) and dry((i + 1) % n)  # noqa: E731
    block = max(1, int(round(1.2 / ds)))
    tone = lambda i: 1.0 + 0.09 * math.sin(12.9898 * (i // block) + 4.1)  # noqa: E731
    wall, floor = hex_to_rgba(pal[spec["wall_color"]]), hex_to_rgba(pal[spec["floor_color"]])
    low = -0.75 if tr.get("ground") else -0.4
    for s in (-1, 1):
        sweep(acc, pts, fr, rect(s * (half + 0.14) - 0.14, s * (half + 0.14) + 0.14, low, top), wall, keep, tone)
        studs_on(detail, pts, fr, s * (half + 0.14), top, wall, ds, r=0.1, h=0.08, keep=keep)
    sweep(acc, pts, fr, rect(-half, half, low, -0.12 if tr.get("ground") else -0.28), floor, keep)
    sweep(water, pts, fr, rect(-half, half, -0.2, 0.0), (1.0, 1.0, 1.0, 1.0), keep)
    supports = 0
    if spec.get("support_every_m"):
        col = hex_to_rgba(pal[spec["support_color"]])
        for i in range(0, n, max(1, int(round(spec["support_every_m"] / ds)))):
            x, y, z = pts[i]
            if z - 0.4 - ground_z(data, x, y) < 0.5 or not dry(i):
                continue
            s = fr[i][1]
            for q in (-1, 1):
                column(acc, data, x + s[0] * q * half, y + s[1] * q * half, z - 0.4 + (0.0 if abs(fr[i][0][2]) < 0.2 else -0.2), 0.16, col)
            supports += 1
    if pool:
        g = ground_z(data, *pool["at"])
        out = [[(pool["at"][0] + (x * (pool["half"][0] + e)) * ca - (y * (pool["half"][1] + e)) * sa, pool["at"][1] + (x * (pool["half"][0] + e)) * sa + (y * (pool["half"][1] + e)) * ca)
                for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e in (0.0, 0.0)]
        inner = out[0]
        rim, z1 = hex_to_rgba(pal[pool["rim_color"]]), g + pool["level_m"] + 0.25
        for k in range(4):                                 # four walls as boxes
            (ax, ay), (bx, by) = inner[k], inner[(k + 1) % 4]
            L = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / L, (by - ay) / L
            nx, ny = uy, -ux
            quad = [(ax - ux * 0.4 + nx * 0.4, ay - uy * 0.4 + ny * 0.4), (bx + ux * 0.4 + nx * 0.4, by + uy * 0.4 + ny * 0.4), (bx + ux * 0.4, by + uy * 0.4), (ax - ux * 0.4, ay - uy * 0.4)]
            gap = 1.0 + spec["width_m"] if k in (1, 3) else 0.0       # the trough comes in and goes out at the short ends
            cuts = [(0.0, 1.0)] if not gap else [(0.0, 0.5 - gap / 2 / L), (0.5 + gap / 2 / L, 1.0)]
            for u0, u1 in cuts:
                lerp = lambda p, q, u: (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)  # noqa: E731
                prism(acc, [lerp(quad[0], quad[1], u0), lerp(quad[0], quad[1], u1), lerp(quad[3], quad[2], u1), lerp(quad[3], quad[2], u0)], g - 0.4, z1, shade(rim, 1.0 - 0.05 * (k % 2)))
        b = len(water[0])
        water[0].extend((x, y, g + pool["level_m"]) for x, y in inner)
        water[2].extend([(1.0, 1.0, 1.0, 1.0)] * 4)
        water[1].append((b, b + 1, b + 2, b + 3))
    return acc, 0, {"supports": supports}


def build_beam(data, tr, tk, pal, _):
    spec, acc = tr["beam"], ([], [], [])
    pts, fr, ds, n = tk["pts"], side_frames(tk), tk["ds"], len(tk["pts"])
    w, h = spec["width_m"] / 2, spec["height_m"]
    joint = max(1, int(round(3.2 / ds)))
    sweep(acc, pts, fr, rect(-w, w, -h, 0.0), hex_to_rgba(pal[spec["color"]]), None, lambda i: 1.0 + 0.05 * math.sin(7.7 * (i // joint)))
    col, supports, step = hex_to_rgba(pal[spec["support_color"]]), 0, max(1, int(round(spec["support_every_m"] / ds)))
    for i in range(0, n, step):
        i = next((i + d for d in (0, 3, -3, 5, -5) if not on_path(data, *pts[(i + d) % n][:2], 1.0)), None)
        if i is None:
            continue
        x, y, z = pts[i % n]
        column(acc, data, x, y, z - h - 0.5, spec["support_r_m"], col, 10)
        frame_box(acc, (x, y, z), fr[i % n], 1.8, 1.0, -h - 0.5, -h, col)
        supports += 1
    return acc, 0, {"supports": supports}
