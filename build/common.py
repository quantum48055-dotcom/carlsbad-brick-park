"""Shared helpers: data loading, scene reset, version guards. Functions only."""
import json
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_path(name):
    return os.path.join(ROOT, "data", name)


def load_json(name):
    with open(data_path(name), "r", encoding="utf-8") as f:
        return json.load(f)


def load_all_data():
    data = {key: load_json(f"{key}.json") for key in ("layout", "zones", "splines", "lighting", "palette", "scatter", "rides")}
    data["layout"]["brick_forms"] = data["layout"]["brick_forms"] + data["rides"]["static_forms"]   # packed and placed like any set piece
    return data


def blender_version():
    return tuple(bpy.app.version)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def get_collection(name, parent=None):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(coll)
    return coll


def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (lin[0], lin[1], lin[2], alpha)


def link_object(obj, coll):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj
