"""Split the preview cameras into shards for scripts/build.sh. One line per shard: preset|prefix|cam,cam,...
The default preset covers every camera (N shards); each lighting.preview_presets entry adds its own shard.

  python3 scripts/preview_shards.py [N]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def shards(n):
    layout, lighting = load("layout.json"), load("lighting.json")
    cams = [c["id"] for c in layout["preview_cameras"] + layout.get("detail_cameras", []) + load("rides.json")["cameras"]]
    out = [("", "", cams[i::n]) for i in range(n)]
    for name, p in lighting.get("preview_presets", {}).items():
        if isinstance(p, dict):
            out.append((name, p["prefix"], p["cams"]))
    return out


if __name__ == "__main__":
    for preset, prefix, cams in shards(int(sys.argv[1]) if len(sys.argv) > 1 else 2):
        print("%s|%s|%s" % (preset, prefix, ",".join(cams)))
