"""Score curve from state/loops.csv → SVG (kept loops solid, reverts hollow). Used at the loop 25
midpoint and the loop 50 release. Usage: python3 scripts/score_curve.py [out.svg]. Functions only."""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_rows(path):
    with open(path, newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("loop", "").strip().isdigit()]


def curve_svg(rows, budget=50, w=720, h=300):
    pl, pr, pt, pb = 48, 16, 20, 36
    sx = lambda n: pl + (w - pl - pr) * (n - 1) / (budget - 1)  # noqa: E731
    sy = lambda s: pt + (h - pt - pb) * (1 - s / 100.0)  # noqa: E731
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           'font-family="sans-serif" font-size="11"><rect width="100%" height="100%" fill="#fff"/>']
    for s in range(0, 101, 20):
        out.append(f'<line x1="{pl}" x2="{w - pr}" y1="{sy(s):.1f}" y2="{sy(s):.1f}" stroke="#e3e3e3"/>'
                   f'<text x="{pl - 6}" y="{sy(s) + 4:.1f}" text-anchor="end" fill="#666">{s}</text>')
    for n in (1, 10, 20, 25, 30, 40, 50):
        out.append(f'<text x="{sx(n):.1f}" y="{h - pb + 16}" text-anchor="middle" fill="#666">{n}</text>')
    out.append(f'<text x="{(w + pl) / 2:.0f}" y="{h - 4}" text-anchor="middle" fill="#444">loop</text>')
    kept = [(int(r["loop"]), float(r["score"])) for r in rows if r["decision"].strip().upper() == "KEEP"]
    if kept:
        pts = " ".join(f"{sx(n):.1f},{sy(s):.1f}" for n, s in kept)
        out.append(f'<polyline points="{pts}" fill="none" stroke="#1f6fb2" stroke-width="2"/>')
    for r in rows:
        n, s, keep = int(r["loop"]), float(r["score"]), r["decision"].strip().upper() == "KEEP"
        out.append(f'<circle cx="{sx(n):.1f}" cy="{sy(s):.1f}" r="3.5" '
                   f'fill="{"#1f6fb2" if keep else "#fff"}" stroke="#1f6fb2" stroke-width="1.5"/>')
    if kept:
        n, s = kept[-1]
        out.append(f'<text x="{sx(n) + 6:.1f}" y="{sy(s) - 6:.1f}" fill="#1f6fb2">{s:.0f}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main(argv):
    rows = read_rows(os.path.join(ROOT, "state", "loops.csv"))
    dst = argv[1] if len(argv) > 1 else os.path.join(ROOT, "state", "previews", "score_curve.svg")
    with open(dst, "w") as f:
        f.write(curve_svg(rows))
    print(f"[score_curve] {len(rows)} loops → {dst}")


if __name__ == "__main__":
    main(sys.argv)
