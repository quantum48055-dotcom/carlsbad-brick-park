"""Top-down plan of the shared layout data as SVG (no dependencies), for the Evaluator to check
data/layout.json, zones.json and splines.json by eye. Writes out/eval/plan.svg.

  python3 eval/plan.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = 900
HALF = 470.0


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def xy(p):
    return f"{(p[0] + HALF) / (2 * HALF) * SIZE:.1f},{(HALF - p[1]) / (2 * HALF) * SIZE:.1f}"


def poly(pts, fill, stroke="#333", width=1.0, opacity=1.0, closed=True):
    tag = "polygon" if closed else "polyline"
    return (f'<{tag} points="{" ".join(xy(p) for p in pts)}" fill="{fill}" fill-opacity="{opacity}" '
            f'stroke="{stroke}" stroke-width="{width}"/>')


def label(p, text, size=12):
    x, y = xy(p).split(",")
    return f'<text x="{x}" y="{y}" font-size="{size}" font-family="sans-serif" text-anchor="middle">{text}</text>'


def plan_svg():
    layout, zones, splines = load("layout.json"), load("zones.json")["zones"], load("splines.json")
    palette = load("palette.json")["colors"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">',
           '<rect width="100%" height="100%" fill="#f4f1e8"/>']
    if layout.get("site_footprint"):
        out.append(poly(layout["site_footprint"], "#e3dcc8", "#8a7f63", 2))
    for z in zones:
        if z.get("boundary"):
            c = palette.get((z.get("palette_accents") or ["sand"])[0], "#cccccc")
            out.append(poly(z["boundary"], c, "#333", 1.2, 0.45))
    lagoon = layout.get("water", {}).get("lagoon")
    if lagoon:
        out.append(poly(lagoon["outline"], "#5aa9d6", "#2a6f97", 1.5))
    for wr in layout.get("water_rides", []):
        out.append(poly(wr["footprint"], "#7cc6e8", "#1d5f8a", 1.0, 0.9))
    for m in layout.get("massing", []):
        out.append(poly(m["footprint"], "#9a9a9a", "#222", 1.0))
        out.append(label(m["footprint"][0], m["id"], 10))
    for c in splines.get("coasters", []):
        out.append(poly(c["points"], "none", "#c0392b", 2.0, 1.0, c.get("closed", True)))
    for b in splines.get("boat_channels", []):
        out.append(poly(b["points"], "none", "#1f4e79", 1.5, 1.0, b.get("closed", False)))
    tour = splines.get("tour", {}).get("points", [])
    if tour:
        out.append(poly(tour, "none", "#222", 1.0, 1.0, True).replace("/>", ' stroke-dasharray="6 4"/>'))
    for z in zones:
        if z.get("hotspot"):
            x, y = xy(z["hotspot"]).split(",")
            out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#ffd400" stroke="#222"/>')
            out.append(label([z["hotspot"][0], z["hotspot"][1] - 14], f'{z["id"]} {z.get("name") or ""}', 11))
    if layout.get("entrance"):
        out.append(label(layout["entrance"]["position"], "ENTRANCE ▲", 12))
    out.append(label([-HALF + 40, HALF - 20], "N ↑", 14))
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    path = os.path.join(ROOT, "out", "eval", "plan.svg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(plan_svg())
    print(f"[plan] wrote {os.path.relpath(path, ROOT)}")
