"""Evaluator harness. Sees artifacts only (build log, metrics, GLB, web/, previews), never the
Student's reasoning. Writes out/eval/metrics.json and prints a one-line summary.

  python3 eval/run_eval.py [--loop N] [--visual state/eval_visual_NN.json]

Gates (any fail → score 0): G1 build, G2 viewer, G3 web budget, G4 IP, G5 WebGPU and rides.
Automatic sub-scores are conservative; the Evaluator may pass a visual review JSON
({"visual_quality": 0-25, "visual_ip_ok": bool, "notes": [...]}) to set visual quality and the
G4 visual check. Without it, visual quality is scored from previews existing only (unsure → low).
"""
import argparse
import ast
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "eval")

# What ships or produces shipped content; scanned for denylist text.
SCAN_TEXT_DIRS = ["web", "data", "build", "render", "colab"]
SCAN_TEXT_FILES = ["ASSETS.md"]
README_MAX_LINES = 1                        # README may name the reference site once (non-affiliation)
# Filenames are scanned repo-wide except internal planning/research areas.
FILENAME_SKIP = {".git", "node_modules", ".tools", "ref", "state"}
TEXT_EXT = {".py", ".js", ".mjs", ".json", ".html", ".css", ".md", ".txt", ".ipynb", ".sh", ".csv", ".gltf", ".svg"}

# Went up from 150 calls, 1.5 million triangles (400 000 on phones) with WebGPU and the fourteen moving rides (December 2026).
BUDGET = {"initial_mb": 10.0, "total_mb": 25.0, "draw_calls": 180, "tris": 1_650_000, "mobile_tris": 480_000}


def rel(p):
    return os.path.relpath(p, ROOT)


def load_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def load_denylist():
    path = os.path.join(ROOT, "state", "ip_denylist.txt")
    terms = []
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            t = line.split("#", 1)[0].strip().lower()
            if t:
                terms.append(t)
    return terms


def term_regex(terms):
    if not terms:
        return None
    return re.compile("|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)), re.IGNORECASE)


def walk_files(base, skip=()):
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in skip and not (dirpath == ROOT and d in skip)]
        for fn in filenames:
            yield os.path.join(dirpath, fn)


def glb_json_text(path):
    try:
        with open(path, "rb") as f:
            head = f.read(20)
            if head[:4] != b"glTF":
                return ""
            chunk_len = struct.unpack("<I", head[12:16])[0]
            return f.read(chunk_len).decode("utf-8", "ignore")
    except OSError:
        return ""


def ip_scan():
    terms = load_denylist()
    rx = term_regex(terms)
    hits = []
    if rx is None:
        return {"terms": 0, "hits": [], "note": "denylist empty"}
    for d in SCAN_TEXT_DIRS:
        for p in walk_files(os.path.join(ROOT, d)):
            ext = os.path.splitext(p)[1].lower()
            if "vendor" in p.split(os.sep):
                continue  # third-party library code (three.js), not our content
            text = ""
            if ext in TEXT_EXT:
                text = open(p, encoding="utf-8", errors="ignore").read()
            elif ext == ".glb":
                text = glb_json_text(p)
            for m in rx.finditer(text):
                hits.append({"file": rel(p), "kind": "text", "match": m.group(0)})
    for f in SCAN_TEXT_FILES:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            for m in rx.finditer(open(p, encoding="utf-8", errors="ignore").read()):
                hits.append({"file": f, "kind": "text", "match": m.group(0)})
    readme = os.path.join(ROOT, "README.md")
    if os.path.exists(readme):
        lines = [ln for ln in open(readme, encoding="utf-8") if rx.search(ln)]
        if len(lines) > README_MAX_LINES:
            hits.append({"file": "README.md", "kind": "readme", "match": f"{len(lines)} lines name the reference"})
    for p in walk_files(ROOT, skip=FILENAME_SKIP):
        if rx.search(rel(p)):
            hits.append({"file": rel(p), "kind": "filename", "match": rx.search(rel(p)).group(0)})
    assets_md = os.path.join(ROOT, "ASSETS.md")
    return {"terms": len(terms), "hits": hits, "assets_md": os.path.exists(assets_md)}


# ---------- layout sanity checks (data/*.json) ----------
def point_in_poly(pt, poly):
    x, y = pt[0], pt[1]
    inside = False
    for i in range(len(poly)):
        x1, y1 = poly[i][:2]
        x2, y2 = poly[(i + 1) % len(poly)][:2]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def poly_area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2


def shrink(poly, k=0.98):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    return [[cx + (p[0] - cx) * k, cy + (p[1] - cy) * k] for p in poly]


def segs_cross(a, b, c, d):
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return orient(a, b, c) * orient(a, b, d) < 0 and orient(c, d, a) * orient(c, d, b) < 0


def polys_overlap(p, q):
    """Approximate: shrink both 2 % toward their vertex centroid, then test vertices and edges."""
    p, q = shrink(p), shrink(q)
    if any(point_in_poly(v, q) for v in p) or any(point_in_poly(v, p) for v in q):
        return True
    return any(segs_cross(p[i], p[(i + 1) % len(p)], q[j], q[(j + 1) % len(q)])
               for i in range(len(p)) for j in range(len(q)))


def self_intersects(poly):
    n = len(poly)
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if segs_cross(poly[i], poly[(i + 1) % n], poly[j], poly[(j + 1) % n]):
                return True
    return False


def resample_poly(points, closed, step):
    pts = [p[:2] for p in points] + ([points[0][:2]] if closed and points else [])
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    if pts and not closed:
        out.append(tuple(pts[-1]))
    return out


def dist_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy or 1.0
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def tour_on_paths(tour, closed, layout, step=2.0):
    """Tour samples every `step` m: inside the lagoon, on water footprints, and farther from every
    path centreline than half that path's width (+0.25 m tolerance)."""
    paths = (layout.get("paths") or {}).get("segments", [])
    lagoon = (layout.get("water", {}).get("lagoon") or {}).get("outline") or []
    water = [w.get("footprint", []) for w in layout.get("water_rides", [])]
    segs = []
    for s in paths:
        pts = [p[:2] for p in s["points"]] + ([s["points"][0][:2]] if s.get("closed") else [])
        segs += [(a, b, s.get("width_m", 6.0) / 2.0 + 0.25) for a, b in zip(pts, pts[1:])]
    samples = resample_poly(tour, closed, step) if tour else []
    off = sum(1 for p in samples if not any(dist_seg(p, a, b) <= h for a, b, h in segs)) if segs else len(samples)
    return {"samples": len(samples), "over_lagoon": sum(1 for p in samples if lagoon and point_in_poly(p, lagoon)),
            "on_water": sum(1 for p in samples if any(point_in_poly(p, w) for w in water)), "off_path": off}


def layout_checks():
    layout = load_json(os.path.join(ROOT, "data", "layout.json"), {})
    zones = load_json(os.path.join(ROOT, "data", "zones.json"), {}).get("zones", [])
    splines = load_json(os.path.join(ROOT, "data", "splines.json"), {})
    site = layout.get("site_footprint") or []
    problems = []
    if len(zones) != 11:
        problems.append(f"{len(zones)} zones, want 11")
    if site:
        acres = poly_area(site) / 4046.8564
        target = layout.get("site", {}).get("area_acres_approx", 128)
        if abs(acres - target) > 0.15 * target:
            problems.append(f"site area {acres:.0f} acres vs {target}")
    else:
        problems.append("no site_footprint")
    bounds = {}
    for z in zones:
        b = z.get("boundary") or []
        if not (z.get("name") and z.get("theme")):
            problems.append(f"{z.get('id')}: missing name/theme")
        if len(b) < 3:
            problems.append(f"{z.get('id')}: no boundary")
            continue
        bounds[z["id"]] = b
        if self_intersects(b):
            problems.append(f"{z['id']}: boundary self-intersects")
        if site and not all(point_in_poly(v, site) for v in shrink(b, 0.999)):
            problems.append(f"{z['id']}: boundary leaves the site footprint")
        hs = z.get("hotspot")
        if not hs or not point_in_poly(hs, b):
            problems.append(f"{z['id']}: hotspot missing or outside its zone")
    ids = sorted(bounds)
    lagoon_zone = (layout.get("water", {}).get("lagoon") or {}).get("zone")
    for i, a in enumerate(ids):
        for c in ids[i + 1:]:
            # the lagoon zone is a core ring; wedges start at its edge
            if polys_overlap(bounds[a], bounds[c]):
                problems.append(f"zones {a} and {c} overlap")
    for co in splines.get("coasters", []):
        b = bounds.get(co.get("zone"))
        if not b or not all(point_in_poly(p, b) for p in co.get("points", [])):
            problems.append(f"{co.get('id')}: leaves zone {co.get('zone')}")
    for wr in layout.get("water_rides", []):
        for co in splines.get("coasters", []):
            if any(point_in_poly(p, wr.get("footprint", [])) for p in co.get("points", [])):
                problems.append(f"{co.get('id')}: runs through water ride {wr.get('name')}")
        b = bounds.get(wr.get("zone"))
        if not b or not all(point_in_poly(p, b) for p in wr.get("footprint", [])):
            problems.append(f"water ride {wr.get('name')}: leaves zone {wr.get('zone')}")
    for m in layout.get("massing", []):
        if site and not all(point_in_poly(p, site) for p in m.get("footprint", [])):
            problems.append(f"massing {m.get('id')}: outside site")
        if any(point_in_poly(p, b) for p in m.get("footprint", []) for b in bounds.values()):
            problems.append(f"massing {m.get('id')}: inside a zone")
    water_polys = [w.get("footprint", []) for w in layout.get("water_rides", [])]
    lagoon = (layout.get("water", {}).get("lagoon") or {}).get("outline")
    if lagoon:
        water_polys.append(lagoon)
    for bc in splines.get("boat_channels", []):
        pts = bc.get("points", [])
        if not pts or not all(any(point_in_poly(p, w) for w in water_polys) for p in pts):
            problems.append(f"{bc.get('id')}: boat channel leaves the water")
    tour = splines.get("tour", {}).get("points", [])
    visited = {zid for zid, b in bounds.items() if any(point_in_poly(p, b) for p in tour)}
    if len(visited) < len(bounds):
        problems.append(f"tour misses zones {sorted(set(bounds) - visited)}")
    tour_stats = tour_on_paths(tour, splines.get("tour", {}).get("closed", False), layout)
    if tour_stats["over_lagoon"]:
        problems.append(f"tour crosses the lagoon ({tour_stats['over_lagoon']} samples)")
    if tour_stats["off_path"]:
        problems.append(f"tour leaves the paths ({tour_stats['off_path']} samples)")
    if lagoon_zone and lagoon_zone not in bounds:
        problems.append("lagoon zone unknown")
    counts = {"zones": len(zones), "coasters": len(splines.get("coasters", [])),
              "water_rides": len(layout.get("water_rides", [])), "boat_channels": len(splines.get("boat_channels", [])),
              "massing": len(layout.get("massing", [])), "tour_points": len(tour)}
    return {"pass": not problems, "problems": problems, "counts": counts, "tour": tour_stats}


def ride_checks(step=1.0):
    """The new rides on the plan: inside the park, clear of paths (standing rides), of each other and of the older coasters."""
    data, layout = load_json(os.path.join(ROOT, "data", "rides.json"), {}), load_json(os.path.join(ROOT, "data", "layout.json"), {})
    splines, park = load_json(os.path.join(ROOT, "data", "splines.json"), {}), (layout.get("park_boundary") or {})
    wall = park.get("points") or park.get("outline") or layout.get("site_footprint") if isinstance(park, dict) else park
    segs = []
    for s in (layout.get("paths") or {}).get("segments", []):
        pts = [p[:2] for p in s["points"]] + ([s["points"][0][:2]] if s.get("closed") else [])
        segs += [(a, b, s.get("width_m", 6.0) / 2.0) for a, b in zip(pts, pts[1:])]
    lines = {t["id"]: [p for p in resample_poly(t["points"], True, step)] for t in data.get("tracks", []) if t["kind"] != "lagoon"}
    old = {c["id"]: resample_poly(c["points"], True, step) for c in splines.get("coasters", [])}
    problems, near = [], {}
    for r in data.get("rides", []):
        c, room = r["centre"], r["clear_m"] - 1.0
        if wall and not point_in_poly(c, wall):
            problems.append(f"{r['id']}: outside the park")
        gap = min(dist_seg(c, a, b) - h for a, b, h in segs)
        others = [(k, min(math.dist(c, p) for p in pts)) for k, pts in {**lines, **old}.items()] + \
                 [(q["id"], math.dist(c, q["centre"]) - q["clear_m"] + 1.0) for q in data["rides"] if q is not r]
        k, d = min(others, key=lambda t: t[1])
        near[r["id"]] = {"path_m": round(gap - room, 1), "next": k, "next_m": round(d - room, 1)}
        if gap < room:
            problems.append(f"{r['id']}: over a path")
        if d < room:
            problems.append(f"{r['id']}: too close to {k}")
    for t in data.get("tracks", []):
        if wall and t["id"] in lines and not all(point_in_poly(p, wall) for p in lines[t["id"]]):
            problems.append(f"{t['id']}: leaves the park")
    return {"pass": not problems, "problems": problems, "near": near}


def gate_build():
    log_path = os.path.join(ROOT, "out", "build.log")
    log = open(log_path, encoding="utf-8", errors="ignore").read() if os.path.exists(log_path) else ""
    metrics = load_json(os.path.join(ROOT, "out", "build_metrics.json"), {})
    ok = bool(log) and "Traceback" not in log and "== build.sh ok" in log and os.path.exists(os.path.join(ROOT, "out", "park_raw.glb"))
    return {"pass": ok, "log_bytes": len(log), "traceback": "Traceback" in log, "metrics": metrics}


def gate_viewer(reuse=False):
    """Headless viewer probe. reuse=True (--reuse-probe) keeps the last probe when nothing under web/ or
    eval/probe.js is newer than it, so adding the visual review does not render every camera again."""
    versions = load_json(os.path.join(ROOT, "state", "versions.json"), {})
    chrome = versions.get("chromium_path", "")
    mode = versions.get("chromium_mode", "none")
    if mode == "none":
        return static_viewer_check()
    seen = os.path.join(OUT, "probe.json")
    if reuse and os.path.exists(seen):
        newest = max(os.path.getmtime(p) for p in list(walk_files(os.path.join(ROOT, "web"))) + [os.path.join(ROOT, "eval", "probe.js")])
        probe = load_json(seen, {})
        if os.path.getmtime(seen) > newest and (probe.get("metrics") or {}).get("ready") and not probe.get("console_errors"):
            return {"pass": True, "mode": mode, "probe": probe, "reused": True}
    try:
        proc = subprocess.run(["node", os.path.join(ROOT, "eval", "probe.js"), chrome, OUT],
                              cwd=ROOT, capture_output=True, text=True, timeout=1500)
    except subprocess.TimeoutExpired:
        return {"pass": False, "mode": mode, "error": "probe timeout"}
    probe = load_json(os.path.join(OUT, "probe.json"), {})
    latest = os.path.join(ROOT, "state", "previews", "latest")
    os.makedirs(latest, exist_ok=True)
    for shot in probe.get("screenshots", []):   # fixed cams, tour and ride stops: all recaptured every loop
        if os.path.exists(shot):
            shutil.copy2(shot, os.path.join(latest, os.path.basename(shot)))
    ok = proc.returncode == 0 and probe.get("metrics", {}) and probe["metrics"].get("ready") and not probe.get("console_errors")
    return {"pass": bool(ok), "mode": mode, "probe": probe, "stderr": proc.stderr[-800:]}


def gate_webgpu(viewer):
    """The page must really draw through WebGPU and say so, the forced WebGL path must work and say so too, and the viewer and
    the Blender films must agree where every ride is."""
    probe = viewer.get("probe") or {}
    main, fall = (probe.get("metrics") or {}).get("backend") or {}, probe.get("fallback") or {}
    runs = (probe.get("ride") or {}).get("runs") or {}
    try:
        from ride_sync import largest_difference
        sync = largest_difference()
    except (OSError, ValueError, ImportError, subprocess.CalledProcessError) as e:
        sync = {"error": str(e)[:200], "max_m": 1.0}
    checks = {"webgpu": main.get("webgpu") is True, "fallback": (fall.get("backend") or {}).get("webgpu") is False and "WebGL" in fall.get("badge", ""),
              "rides_run": runs.get("to", 0) > runs.get("from", 1e9), "rides_in_step": sync["max_m"] < 0.01}
    return {"pass": all(checks.values()) or viewer.get("mode") == "static", "checks": checks, "backend": main, "ride_sync": sync}


def static_viewer_check():
    """Fallback when no headless Chromium: syntax-check JS, verify config references exist."""
    problems = []
    web = os.path.join(ROOT, "web")
    for js in ("main.js",):
        r = subprocess.run(["node", "--check", os.path.join(web, js)], capture_output=True, text=True)
        if r.returncode:
            problems.append(f"{js}: {r.stderr.strip()[:200]}")
    cfg = load_json(os.path.join(web, "config.json"))
    if cfg is None:
        problems.append("config.json missing or invalid")
    else:
        for u in cfg.get("assets", {}).get("initial", []):
            if not os.path.exists(os.path.join(web, u)):
                problems.append(f"missing asset {u}")
    return {"pass": not problems, "mode": "static", "problems": problems}


def web_sizes():
    web = os.path.join(ROOT, "web")
    cfg = load_json(os.path.join(web, "config.json"), {})
    total = sum(os.path.getsize(p) for p in walk_files(web))
    zone_assets = set()
    for v in cfg.get("assets", {}).get("zones", {}).values():
        zone_assets.update(v if isinstance(v, list) else [v])
    panos = set(cfg.get("panos", {}).values()) if isinstance(cfg.get("panos"), dict) else set()
    lazy = 0
    for u in zone_assets | panos:
        p = os.path.join(web, u)
        if os.path.exists(p):
            lazy += os.path.getsize(p)
    return {"initial_mb": round((total - lazy) / 1e6, 3), "total_mb": round(total / 1e6, 3)}


def gate_budget(viewer):
    sizes = web_sizes()
    m = (viewer.get("probe") or {}).get("metrics") or {}
    calls, tris = m.get("calls"), m.get("triangles")
    phone = (viewer.get("probe") or {}).get("phone") or {}
    mobile = max((c["triangles"] for c in phone.get("cameras", {}).values()), default=None)
    checks = {
        "initial": sizes["initial_mb"] <= BUDGET["initial_mb"],
        "total": sizes["total_mb"] <= BUDGET["total_mb"],
        "draw_calls": calls is None or calls <= BUDGET["draw_calls"],
        "tris": tris is None or tris <= BUDGET["tris"],
        "mobile_tris": mobile is None or mobile <= BUDGET["mobile_tris"],
    }
    return {"pass": all(checks.values()), "checks": checks, **sizes, "draw_calls": calls, "tris": tris, "mobile_tris": mobile}


def classes_in(dirs):
    found = []
    for d in dirs:
        for p in walk_files(os.path.join(ROOT, d)):
            if p.endswith(".py"):
                try:
                    tree = ast.parse(open(p, encoding="utf-8").read())
                except SyntaxError as e:
                    found.append(f"{rel(p)}: syntax error {e.lineno}")
                    continue
                found += [f"{rel(p)}:{n.lineno} class {n.name}" for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    return found


def expected_counts(layout, zones, splines):
    """What each site build step must report as `count` before the scorer credits it."""
    return {
        "site": (1 if layout.get("site_footprint") else 0) + (1 if layout.get("park_boundary") else 0),
        "zones": sum(1 for z in zones if z.get("boundary")),
        "paths": len((layout.get("paths") or {}).get("segments", [])),
        "water": 1 if layout.get("water", {}).get("lagoon") else 0,
        "rides": len(splines.get("coasters", [])),
        "massing": len(layout.get("massing", [])),
    }


def camera_coverage(layout, nx=32, ny=18, clip=80000.0):
    """Every below-horizon ray of each preview camera must land on built ground or ocean extents
    (tested on z = 0, the farthest a ray can reach before ground). Also: is the horizon in frame?"""
    t = layout.get("terrain", {})
    far = t.get("far_ring") or t.get("surround") or {}
    ocean = layout.get("water", {}).get("ocean", {})
    oy = ocean.get("half_y", 12000.0)
    out = {}
    for c in layout.get("preview_cameras", []):
        loc, tg = c["location"], c["target"]
        f = [tg[i] - loc[i] for i in range(3)]
        n = math.sqrt(sum(v * v for v in f))
        f = [v / n for v in f]
        r = [f[1], -f[0], 0.0]
        rn = math.hypot(r[0], r[1]) or 1.0
        r = [r[0] / rn, r[1] / rn, 0.0]
        u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
        tx = 18.0 / c["lens_mm"]
        ty = tx * 360.0 / 640.0  # 640×360 frames, horizontal sensor fit
        miss, below = 0, 0
        for j in range(ny):
            for i in range(nx):
                sx = (2 * (i + 0.5) / nx - 1) * tx
                sy = (1 - 2 * (j + 0.5) / ny) * ty
                d = [f[k] + sx * r[k] + sy * u[k] for k in range(3)]
                if d[2] >= -1e-6:
                    continue
                below += 1
                s_ = -loc[2] / d[2]
                x, y = loc[0] + d[0] * s_, loc[1] + d[1] * s_
                dist = s_ * math.sqrt(sum(v * v for v in d))
                on_ground = far.get("min_x", -1e9) <= x <= far.get("max_x", 1e9) and far.get("min_y", -1e9) <= y <= far.get("max_y", 1e9)
                on_ocean = ocean.get("far_x", -12000.0) <= x <= ocean.get("edge_x", 0) + 300.0 and -oy <= y <= oy
                if dist > clip or not (on_ground or on_ocean):
                    miss += 1
        pitch = math.degrees(math.asin(max(-1.0, min(1.0, f[2]))))
        out[c["id"]] = {"below_rays": below, "missed": miss, "coverage": round(1 - miss / below, 4) if below else 1.0,
                        "pitch_deg": round(pitch, 2), "horizon_in_frame": -pitch < math.degrees(math.atan(ty))}
    return out


def score(gates, build_m, ip, visual):
    """Conservative automatic rubric. Categories the build doesn't address yet score 0."""
    if not all(g["pass"] for g in gates.values()):
        return 0, {"note": "gate failed"}
    layout = load_json(os.path.join(ROOT, "data", "layout.json"), {})
    zones = load_json(os.path.join(ROOT, "data", "zones.json"), {}).get("zones", [])
    splines = load_json(os.path.join(ROOT, "data", "splines.json"), {})
    steps = build_m.get("steps", {})
    # Site fidelity (25): data presence + built geometry per layer
    site = 0
    lay_ok = layout_checks()["pass"]          # layout data must be sane before any site credit
    site_built = (lay_ok and bool(steps.get("site", {}).get("objects"))
                  and steps.get("site", {}).get("count") == expected_counts(layout, zones, splines).get("site"))
    site += 3 if layout.get("site_footprint") and site_built else 0
    site += 4 if steps.get("terrain", {}).get("tris", 0) > 1000 else 0          # real terrain, not a flat tile
    # Data alone earns nothing here: each layer must also be built (build step reports objects).
    # ... and only when the step's reported count matches what the data asks for.
    want = expected_counts(layout, zones, splines)
    built = lambda name: (lay_ok and bool(steps.get(name, {}).get("objects"))  # noqa: E731
                          and steps.get(name, {}).get("count") == want.get(name))
    site += 4 if sum(1 for z in zones if z.get("boundary")) >= 11 and built("zones") else 0
    site += 4 if built("paths") else 0
    site += 4 if layout.get("water") and built("water") else 0
    site += 3 if splines.get("coasters") and built("rides") else 0
    site += 3 if layout.get("massing") and built("massing") else 0
    # Brick craft (15)
    bricks, floating = build_m.get("bricks", 0), build_m.get("floating_bricks", 0)
    brick = 0 if bricks == 0 else (5 + (5 if floating == 0 else 0) + (5 if steps.get("brickify", {}).get("staggered") else 0))
    # Visual quality (25): only from an Evaluator review; otherwise capped low
    if visual and "visual_quality" in visual:
        vis = max(0, min(25, int(visual["visual_quality"])))
    else:
        vis = 2 if os.path.exists(os.path.join(ROOT, "state", "previews", "latest", "cam1.png")) else 0
    # Web experience (20)
    probe_m = (gates["G2"].get("probe") or {}).get("metrics") or {}
    web = 0
    web += 4 if probe_m.get("ready") and probe_m.get("load_ms", 1e9) < 5000 else 0
    # Viewer features count only when the viewer reports them in window.__metrics.features.
    feats = probe_m.get("features") or {}
    web += 4 if splines.get("tour", {}).get("points") and feats.get("tour") else 0
    web += 4 if splines.get("coasters") and feats.get("ride") else 0
    web += 4 if any(z.get("hotspot") for z in zones) and feats.get("hotspots") else 0
    web += 4 if load_json(os.path.join(ROOT, "web", "config.json"), {}).get("panos") and feats.get("panos") else 0
    # Code health (15)
    code = 0
    code += 5 if not classes_in(["build", "render", "eval"]) else 0
    code += 3 if os.path.exists(os.path.join(ROOT, "README.md")) else 0
    code += 3 if ip.get("assets_md") else 0
    code += 2 if os.path.exists(os.path.join(ROOT, "scripts", "bootstrap.sh")) else 0
    code += 2 if os.path.exists(os.path.join(ROOT, "state", "versions.json")) else 0
    parts = {"site_fidelity": site, "brick_craft": brick, "visual_quality": vis, "web_experience": web, "code_health": code}
    return sum(parts.values()), parts


def run(args):
    os.makedirs(OUT, exist_ok=True)
    visual = load_json(args.visual) if args.visual else None
    g1 = gate_build()
    g2 = gate_viewer(args.reuse_probe)
    g3 = gate_budget(g2)
    g5 = gate_webgpu(g2)
    ip = ip_scan()
    g4_ok = not ip["hits"] and (visual is None or visual.get("visual_ip_ok", True))
    gates = {"G1": g1, "G2": g2, "G3": g3, "G4": {"pass": g4_ok, **ip, "visual_checked": visual is not None}, "G5": g5}
    lay = layout_checks()
    total, parts = score(gates, g1.get("metrics", {}), ip, visual)
    bm = g1.get("metrics", {})
    glb = os.path.join(ROOT, "web", "assets", "park.glb")
    metrics = {
        "loop": args.loop,
        "score": total,
        "parts": parts,
        "gates": {k: v["pass"] for k, v in gates.items()},
        "glb_mb": round(os.path.getsize(glb) / 1e6, 3) if os.path.exists(glb) else None,
        "draw_calls": g3.get("draw_calls"),
        "tris": g3.get("tris"),
        "bricks": bm.get("bricks", 0),
        "floating_bricks": bm.get("floating_bricks", 0),
        "ip_hits": len(ip["hits"]),
        "rides": {"standing_and_tracks": len(load_json(os.path.join(ROOT, "data", "rides.json"), {}).get("rides", [])) + len(load_json(os.path.join(ROOT, "data", "rides.json"), {}).get("tracks", [])),
                  "built": bm.get("steps", {}).get("fair", {}).get("count"), "layout": ride_checks()},
        "build_s": bm.get("build_s"),
        "classes_found": classes_in(["build", "render", "eval"]),
        "layout_checks": lay,
        "camera_coverage": camera_coverage(load_json(os.path.join(ROOT, "data", "layout.json"), {})),
        "visual_review": visual,
        "detail": gates,
    }
    with open(os.path.join(OUT, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    gate_str = " ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in metrics["gates"].items())
    print(f"[eval] score={total} {gate_str} parts={parts} ip_hits={metrics['ip_hits']} layout={'ok' if lay['pass'] else lay['problems']}")
    return 0 if all(metrics["gates"].values()) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", type=int, default=None)
    ap.add_argument("--visual", default=None)
    ap.add_argument("--reuse-probe", action="store_true", help="keep the last viewer probe if web/ has not changed since")
    sys.path.insert(0, os.path.join(ROOT, "eval"))
    sys.exit(run(ap.parse_args()))
