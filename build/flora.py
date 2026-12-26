"""Flower-field beds on the backdrop hillside (layout.backdrop.flower_bands); palms and coastal planting
come in P3. Bands run east-west, stacked north over the field, draped on the built surround (upper
envelope, terrain.surround_height). Loop 28: each band is a bed of raised rows (crest over furrow,
foliage-dark furrows), band edges wander along x with seeded noise, soil strips separate the beds and a
north-south farm track cuts the field. Colours cycle through the data list with a seeded mottle.
Functions only; deterministic."""
import math
import random

from common import get_collection, hex_to_rgba, link_object
from massing import colored_mesh
from materials import vertex_color_material
from terrain import raw_height, smooth_shade, surround_height, value_noise


def band_count(spec):
    return int(math.ceil(spec["size"][1] / spec["band_width_m"]))


def warp(data, spec, verts, seed):
    """Bend the finished field sideways: two shears along slow waves, so its outline follows the hill and its area stays
    the same. Heights over the ground are kept."""
    amp, sc = spec.get("bend_m", 0.0), spec.get("bend_scale_m", 240.0)
    if not amp:
        return verts
    out = []
    for x, y, z in verts:
        nx = x + amp * value_noise(311.0, y, sc, seed + 61)
        ny = y + amp * value_noise(nx, 733.0, sc, seed + 67)
        out.append((nx, ny, z - surround_height(data, x, y) + surround_height(data, nx, ny)))
    return out


def band_edges(spec, seed):
    """Band edges across the field: the even band_width_m split with each width varied by width_jitter (0..1)."""
    nb, sy, jit = band_count(spec), spec["size"][1], spec.get("width_jitter", 0.0)
    rng = random.Random(seed + 101)
    w = [1.0 + jit * rng.uniform(-1.0, 1.0) for _ in range(nb)]
    out, acc = [0.0], 0.0
    for k in w:
        acc += k
        out.append(sy * acc / sum(w))
    return out


def bed_colours(spec, seed):
    """{(band, run): colour name}: every stretch between two tracks has its own colour, never the one beside or below it;
    fallow_frac of them lie green."""
    rng, out = random.Random(seed + 103), {}
    names = spec["colors"]
    for b in range(band_count(spec)):
        for r in range(len(x_columns(spec))):
            taken = {out.get((b - 1, r)), out.get((b, r - 1)), out.get((b - 1, r - 1))}
            out[(b, r)] = spec.get("fallow_color", "green") if rng.random() < spec.get("fallow_frac", 0.0) and "fallow" not in taken \
                else rng.choice([c for c in names if c not in taken])
    return out


def boundary_y(spec, b, x, seed):
    """y of the edge between band b-1 and band b at x: shared contour wobble + a smaller per-edge part.
    The outer edges (b = 0 and b = nb) stay straight so the field keeps its footprint."""
    oy, sy = spec["origin"][1], spec["size"][1]
    nb = band_count(spec)
    y = oy + min(sy, band_edges(spec, seed)[b])
    if b <= 0 or b >= nb:
        return y
    amp, sc = spec.get("jitter_m", 0.0), spec.get("jitter_scale_m", 110.0)
    return y + amp * (0.7 * value_noise(x, 11.0, sc, seed + 41) + 0.3 * value_noise(x, 97.0 * b, sc * 0.6, seed + 43))


def ridge_profile(spec):
    """Cross-section of one bed as (fraction across, lift over the band base, tone): furrow, shoulder,
    crest, shoulder per ridge, closing on a furrow."""
    n = spec.get("ridges_per_band", 3)
    lo, hi = spec.get("furrow_lift_m", 0.08), spec.get("crest_lift_m", 0.6)
    prof = []
    for r in range(n):
        for f, lift, tone in ((0.0, lo, "furrow"), (0.18, lo + 0.7 * (hi - lo), "shoulder"),
                              (0.5, hi, "crest"), (0.82, lo + 0.7 * (hi - lo), "shoulder")):
            prof.append(((r + f) / n, lift, tone))
    prof.append((1.0, lo, "furrow"))
    return prof


def tracks(spec):
    """Farm tracks across the field, west to east (tracks: a list; track: the single one of loop 28)."""
    return sorted(spec.get("tracks") or ([spec["track"]] if spec.get("track") else []), key=lambda t: t["x"])


def x_columns(spec):
    """Along-row sample x positions, split at the farm track (two runs, track gap left open)."""
    ox, sx = spec["origin"][0], spec["size"][0]
    step = spec.get("step_m", 6.0)
    runs, x0 = [], ox
    for tr in tracks(spec):
        runs.append((x0, tr["x"] - tr["width_m"] * 0.5))
        x0 = tr["x"] + tr["width_m"] * 0.5
    runs.append((x0, ox + sx))
    out = []
    for a, b in runs:
        n = max(1, int(round((b - a) / step)))
        out.append([a + (b - a) * i / n for i in range(n + 1)])
    return out


def _strip(data, verts, faces, cols, xs, y_lo, y_hi, lift, colour_at, across=1):
    """Quad strip draped on the surround between y_lo(x) and y_hi(x); lift is one height or one for each line across."""
    start = len(verts)
    for j in range(across + 1):
        for x in xs:
            y = y_lo(x) + (y_hi(x) - y_lo(x)) * j / across
            verts.append((x, y, surround_height(data, x, y) + (lift[j] if isinstance(lift, tuple) else lift)))
            cols.append(colour_at(x, y))
    nx = len(xs)
    for j in range(across):
        for i in range(nx - 1):
            a = start + j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))


def hedge(data, spec, acc, col):
    """A clipped hedge of long blocks round the field, with a gap at each farm track."""
    h, (ox, oy), (sx, sy) = spec["hedge"], spec["origin"], spec["size"]
    g, w, up, step = h.get("gap_m", 9.0), h.get("width_m", 4.0), h.get("height_m", 2.6), h.get("block_m", 12.0)
    x0, x1, y0, y1 = ox - g, ox + sx + g, oy - g - spec.get("jitter_m", 0.0), oy + sy + g + spec.get("jitter_m", 0.0)
    verts, faces, cols = acc
    rng = random.Random(11)
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L = math.hypot(bx - ax, by - ay)
        ux, uy, n = (bx - ax) / L, (by - ay) / L, max(1, int(round(L / step)))
        for i in range(n):
            s0, s1 = L * i / n + 0.15, L * (i + 1) / n - 0.15
            mx = ax + ux * (s0 + s1) / 2
            if uy == 0 and any(abs(mx - t["x"]) < step * 0.75 for t in tracks(spec)):
                continue
            tall, k, b = up * rng.choice((0.85, 1.0, 1.0, 1.15)), rng.uniform(0.85, 1.15), len(verts)
            for z_up, shade in ((-1.0, 0.7), (tall, 1.0)):
                for s, v in ((s0, -w / 2), (s1, -w / 2), (s1, w / 2), (s0, w / 2)):
                    x, y = ax + ux * s - uy * v, ay + uy * s + ux * v
                    verts.append((x, y, surround_height(data, x, y) + z_up))
                    cols.append(tuple(min(1.0, c * k * shade) for c in col[:3]) + (1.0,))
            faces.extend((b + q, b + (q + 1) % 4, b + 4 + (q + 1) % 4, b + 4 + q) for q in range(4))
            faces.append((b + 4, b + 5, b + 6, b + 7))


def build_flora(data):
    spec = (data["layout"].get("backdrop") or {}).get("flower_bands")
    if not spec:
        return {"objects": [], "count": 0, "tris": 0}
    pal = data["palette"]["colors"]
    seed = data["palette"].get("seed", 1)
    gap = spec.get("gap_m", 2.0)
    lift = spec.get("lift_m", 0.25)
    soil_k = spec.get("soil_shade", 0.75)
    soil = [c * soil_k for c in hex_to_rgba(pal[spec.get("soil_color", "brown")])[:3]]
    leaf = hex_to_rgba(pal["dark_green"])
    mat = vertex_color_material("flower_bands", roughness=0.8, specular=0.2)
    verts, faces, cols = [], [], []
    nb = band_count(spec)
    prof = ridge_profile(spec)
    runs, beds = x_columns(spec), bed_colours(spec, seed)
    used, rng = set(), random.Random(seed + 107)           # every bed starts and ends a little earlier or later
    trim = [(rng.uniform(0.0, spec.get("end_jitter_m", 0.0)), rng.uniform(0.0, spec.get("end_jitter_m", 0.0))) for _ in range(nb)]
    lifts, jit = [], []
    for b in range(nb):
        for run, xs in enumerate(runs):
            name = beds[(b, run)]
            used.add(name)
            base = hex_to_rgba(pal[name])
            start = len(verts)
            west, east = (trim[b][0] if run == 0 else 0.0), (trim[b][1] if run == len(runs) - 1 else 0.0)
            xs = [xs[0] + west + (x - xs[0]) * (xs[-1] - xs[0] - west - east) / (xs[-1] - xs[0]) for x in xs]
            for f, dl, tone in prof:
                for x in xs:
                    y0 = boundary_y(spec, b, x, seed) + gap * 0.5
                    y1 = boundary_y(spec, b + 1, x, seed) - gap * 0.5
                    y = y0 + (y1 - y0) * f
                    g = surround_height(data, x, y)
                    verts.append((x, y, g + lift + dl))
                    lifts.append(g + lift - raw_height(data["layout"]["terrain"], data["layout"], x, y))
                    k = 0.85 + 0.15 * value_noise(x + 37.0 * b, y, 25.0, seed)
                    thin = max(0.0, value_noise(x - 911.0, y + 53.0 * b, spec.get("patch_scale_m", 45.0), seed + 11) - spec.get("patch_from", 2.0))
                    if tone == "crest":
                        c = [min(1.0, base[i] * k * 1.05) for i in range(3)]
                    elif tone == "shoulder":
                        c = [base[i] * k * 0.8 for i in range(3)]
                    else:  # furrow: foliage and soil between the rows
                        c = [(leaf[i] * 0.6 + soil[i] * 0.4) * k for i in range(3)]
                    p = min(0.75, thin * spec.get("patch_gain", 1.6))   # patches in leaf, not in flower yet
                    c = [c[i] + (leaf[i] * 1.6 - c[i]) * p for i in range(3)]
                    cols.append((c[0], c[1], c[2], 1.0))
            nx = len(xs)
            for j in range(len(prof) - 1):
                for i in range(nx - 1):
                    a = start + j * nx + i
                    faces.append((a, a + 1, a + nx + 1, a + nx))
            for i, left in ((0, True), (nx - 1, False)):       # close the bed ends down to the soil
                cap = len(verts)
                for j in range(len(prof)):
                    x, y, z = verts[start + j * nx + i]
                    verts += [(x, y, z), (x, y, surround_height(data, x, y) - 0.1)]
                    cols += [tuple(v * 0.8 for v in cols[start + j * nx + i][:3]) + (1.0,), (*soil, 1.0)]
                for j in range(len(prof) - 1):
                    a = cap + 2 * j
                    faces.append((a, a + 2, a + 3, a + 1) if left else (a, a + 1, a + 3, a + 2))
    # soil strips between beds and on the outer edges
    soil_col = lambda x, y: tuple(c * (0.9 + 0.1 * value_noise(x, y, 18.0, seed + 7)) for c in soil) + (1.0,)  # noqa: E731
    half = gap * 0.5 + 0.35                                # under the first and last row of the beds, so no gap shows
    for b in range(nb + 1):
        for xs in runs:
            jit.append(max(boundary_y(spec, b, x, seed) for x in xs) - min(boundary_y(spec, b, x, seed) for x in xs))
            _strip(data, verts, faces, cols, xs,
                   lambda x, b=b: boundary_y(spec, b, x, seed) - half,
                   lambda x, b=b: boundary_y(spec, b, x, seed) + half, lift * 0.6, soil_col)
            if b in (0, nb):                               # the outer edge folds down into the ground
                y0, d = boundary_y(spec, b, xs[0], seed) + (-half if b == 0 else half), -1.2 if b == 0 else 1.2
                _strip(data, verts, faces, cols, xs, lambda x: min(y0, y0 + d), lambda x: max(y0, y0 + d), (-0.3, lift * 0.6) if b == 0 else (lift * 0.6, -0.3), soil_col)
    for tr in tracks(spec):  # north-south farm tracks through the field
        tcol = [c * 0.92 for c in hex_to_rgba(pal[tr.get("color", "tan")])[:3]]
        y0, y1 = boundary_y(spec, 0, tr["x"], seed) - gap * 0.5, boundary_y(spec, nb, tr["x"], seed) + gap * 0.5
        ys = [y0 + (y1 - y0) * i / 90 for i in range(91)]
        start = len(verts)
        hw = tr["width_m"] * 0.5 + 0.6
        ys = [y0 - 1.2] + ys + [y1 + 1.2]                  # both ends fold down into the ground
        for y in ys:
            for x in (tr["x"] - hw, tr["x"] + hw):
                verts.append((x, y, surround_height(data, x, y) + (lift * 0.6 if y0 <= y <= y1 else -0.3)))
                cols.append((tcol[0], tcol[1], tcol[2], 1.0))
        for i in range(len(ys) - 1):
            a = start + 2 * i
            faces.append((a, a + 1, a + 3, a + 2))
    rounded = len(faces)
    for plot in spec.get("plots", []):                     # vegetable and fallow plots around the flowers
        (px, py), (w, h), row = plot["origin"], plot["size"], plot["row_m"]
        tones = [hex_to_rgba(pal[c]) for c in plot["colors"]]
        xs, n = [px + w * i / 7 for i in range(8)], int(round(h / row))
        for r in range(n):
            col = tuple(c * plot.get("shade", 1.0) for c in tones[r % len(tones)][:3]) + (1.0,)
            low = lift if 0 < r else -0.3                  # rows of a crop, the outermost folded down to the ground
            _strip(data, verts, faces, cols, xs, lambda x, r=r: py + h * r / n, lambda x, r=r: py + h * (r + 1) / n,
                   (low, lift + plot.get("rise_m", 0.7), lift if r < n - 1 else -0.3),
                   lambda x, y, col=col: tuple(c * (0.9 + 0.12 * value_noise(x, y, 40.0, seed + 19)) for c in col[:3]) + (1.0,), across=2)
    if spec.get("hedge"):
        hedge(data, spec, (verts, faces, cols), hex_to_rgba(pal[spec["hedge"].get("color", "dark_green")]))
    obj = colored_mesh("flower_bands", warp(data, spec, verts, seed), faces, cols, mat)
    smooth_shade(obj)
    obj.data.polygons.foreach_set("use_smooth", [i < rounded for i in range(len(faces))])  # hedge blocks stay square; rounded rows; shared vertices keep the GLB small
    link_object(obj, get_collection("flora"))
    return {"objects": [obj.name], "count": nb, "tris": 2 * len(faces),
            "colors_used": sorted(used), "all_colors": set(spec["colors"]) <= used,
            "lift_over_ground_m": lift, "lift_vs_raw_min": round(min(lifts), 3), "lift_vs_raw_max": round(max(lifts), 3),
            "crest_over_furrow_m": round(spec.get("crest_lift_m", 0.6) - spec.get("furrow_lift_m", 0.08), 3),
            "edge_jitter_pp_m": round(max(jit), 2), "verts": len(verts)}
