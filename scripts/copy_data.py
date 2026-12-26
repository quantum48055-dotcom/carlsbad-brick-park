"""Copy the shared JSON files into web/data without whitespace (smaller download, same content).

  python3 scripts/copy_data.py data/*.json out/ride_tracks.json
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def copy_all(paths):
    out = os.path.join(ROOT, "web", "data")
    os.makedirs(out, exist_ok=True)
    for p in paths:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        with open(os.path.join(out, os.path.basename(p)), "w", encoding="utf-8") as f:
            json.dump(data, f, separators=(",", ":"), ensure_ascii=False)


if __name__ == "__main__":
    copy_all(sys.argv[1:])
