"""Largest difference between the two versions of the ride maths (build/ridemotion.py for Blender, web/ridemotion.js for the
viewer) over every moving copy and rider, at a few seconds. Functions only."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import ridemotion  # noqa: E402

SECONDS = (0.0, 3.7, 12.0, 26.5, 47.3, 301.9)


def load(name):
    with open(os.path.join(ROOT, "web", "data", name), encoding="utf-8") as f:
        return json.load(f)


def largest_difference(seconds=SECONDS):
    """{"copies", "seconds", "max_m"}: matrix entries and rider poses, metres or unit-vector parts."""
    data, built = load("rides.json"), load("ride_tracks.json")
    js = json.loads(subprocess.run(["node", os.path.join(ROOT, "eval", "ride_poses.mjs")] + [str(t) for t in seconds],
                                   check=True, capture_output=True, text=True).stdout)
    copies, worst = ridemotion.all_copies(data, built), 0.0
    for t in seconds:
        there = js[str(t) if t % 1 else str(int(t))]
        for key, _, _, pose in copies:
            here = [v for row in pose(t)[:3] for v in row]
            worst = max(worst, max(abs(a - b) for a, b in zip(here, there.pop(key))))
        for key, vals in there.items():
            here = [v for part in ridemotion.seat_pose(data, built, key[5:], t) for v in part]
            worst = max(worst, max(abs(a - b) for a, b in zip(here, vals)))
    return {"copies": len(copies), "seconds": list(seconds), "max_m": round(worst, 6)}


if __name__ == "__main__":
    print(json.dumps(largest_difference()))
