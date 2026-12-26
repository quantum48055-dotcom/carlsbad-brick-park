"""Moves the rides in an opened park.blend: every copy of a ride part is one object (ridecopy_*), placed for any second by the
same maths as in the viewer (build/ridemotion.py). Functions only."""
import json
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import ridemotion  # noqa: E402


def load():
    """(rides.json, ride_tracks.json)"""
    out = []
    for name in ("rides.json", "ride_tracks.json"):
        with open(os.path.join(ROOT, "web", "data", name), encoding="utf-8") as f:
            out.append(json.load(f))
    return tuple(out)


def set_second(fair, t):
    """Every moving part to where it is at second t. Returns how many parts moved."""
    n = 0
    for key, _, _, pose in ridemotion.all_copies(*fair):
        ob = bpy.data.objects.get("ridecopy_" + key)
        if ob is not None:
            ob.matrix_world = Matrix(pose(t))
            n += 1
    return n


def seat(fair, rid, t, down=0.12):
    """(eye, rotation) of the rider of a ride: looking ahead and a little down, upright with the seat."""
    eye, fwd, up = (Vector(v) for v in ridemotion.seat_pose(fair[0], fair[1], rid, t))
    side = fwd.cross(up).normalized()
    up = side.cross(fwd).normalized()
    q = Matrix((side, up, -fwd)).transposed().to_quaternion()
    return eye, q @ Quaternion((1.0, 0.0, 0.0), -down)


def crest_second(fair, tid):
    """The second at which the first car of a track passes the highest point."""
    track = fair[1]["tracks"][tid]
    return track["t"][max(range(len(track["p"])), key=lambda i: track["p"][i][2])]
