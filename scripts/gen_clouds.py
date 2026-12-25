"""Soft fair-weather clouds for the sky (loop 44) → web/assets/clouds.png, one picture for Cycles (render/preview.py) and
the viewer (web/main.js skyDome). Red = cover, green = light (1 on top, darker at the flat base). Columns = azimuth from
east, anticlockwise; rows = elevation from 0 (bottom row) to lighting.clouds.top_deg. Numbers from lighting.clouds.
Usage: python3 scripts/gen_clouds.py. Deterministic. Functions only."""
import json
import math
import os
import random

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def puffs(spec):
    """Clouds as groups of round puffs (azimuth, elevation, radius in degrees; base elevation of the cloud)."""
    rng, out = random.Random(spec["seed"]), []
    for k in range(spec["count"]):
        az = 360.0 * (k + rng.uniform(-0.35, 0.35)) / spec["count"]
        el = spec["low_deg"] + (spec["high_deg"] - spec["low_deg"]) * rng.random() ** 1.6
        size = spec["size_deg"] * rng.uniform(0.6, 1.4) * (0.7 + 0.8 * el / spec["high_deg"])   # nearer ones overhead look larger
        n = rng.randint(6, 11)
        for i in range(n):
            t = (i + 0.5) / n * 2 - 1
            r = size * (0.24 + 0.24 * (1 - t * t)) * rng.uniform(0.75, 1.2)
            out.append((az + t * size * 1.25, el + r * rng.uniform(0.1, 0.7), r, el))
    return out


def picture(spec):
    w, h, top = spec["width"], spec["height"], spec["top_deg"]
    az = (np.arange(w) + 0.5) / w * 360.0
    el = (np.arange(h) + 0.5) / h * top
    A, E = np.meshgrid(az, el)
    cover, light = np.zeros((h, w)), np.zeros((h, w))
    noise = np.zeros((h, w))
    rng = random.Random(spec["seed"] + 1)
    for o in range(4):                                     # a little fluff on the edges, seamless in azimuth
        f, amp = 9 * 2 ** o, 0.5 ** o
        for _ in range(3):
            noise += amp * np.sin(np.radians(A) * rng.randint(f, 2 * f) + rng.uniform(0, 6.28) + 2.2 * np.sin(np.radians(E) * rng.uniform(f, 2 * f) + rng.uniform(0, 6.28)))
    noise /= np.abs(noise).max()
    for a, e, r, base in puffs(spec):
        d = (A - a + 180.0) % 360.0 - 180.0
        x, y = d * math.cos(math.radians(e)) / r, (E - e) / r
        q = 1.0 - x * x - y * y + 0.28 * noise
        q = np.where(E < base, q - ((base - E) / (0.35 * r)) ** 2, q)      # flat base
        c = np.clip(q * 2.2, 0.0, 1.0)
        c = c * c * (3 - 2 * c)
        shade = np.clip(0.62 + 0.42 * y + 0.1 * noise, 0.0, 1.0)
        light = light * (1 - c) + shade * c
        cover = cover + c * (1.0 - cover)
    fade = np.clip((E - spec["fade_deg"][0]) / (spec["fade_deg"][1] - spec["fade_deg"][0]), 0, 1) * np.clip((top - E) / 8.0, 0, 1)
    return cover * fade * spec["cover"], light


def write_png(path, cover, light):
    import struct
    import zlib
    h, w = cover.shape
    rgb = np.zeros((h, w, 3), np.uint8)
    rgb[..., 0], rgb[..., 1] = np.round(cover[::-1] * 255), np.round(np.clip(light[::-1], 0, 1) * 63) * 4   # top row first
    raw = b"".join(b"\x02" + np.uint8(rgb[y].astype(int) - (rgb[y - 1].astype(int) if y else 0)).tobytes() for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    with open(os.path.join(ROOT, "data", "lighting.json"), encoding="utf-8") as f:
        SPEC = json.load(f)["clouds"]
    write_png(os.path.join(ROOT, "web", SPEC["file"]), *picture(SPEC))
    print("[clouds]", SPEC["file"], os.path.getsize(os.path.join(ROOT, "web", SPEC["file"])))
