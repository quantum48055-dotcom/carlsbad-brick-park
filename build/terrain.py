"""Site terrain. Loop 1: flat placeholder tile. P1 replaces with elevation data or procedural hillside."""
import bpy

from common import get_collection, link_object
from materials import principled_material


def build_terrain(data):
    ext = data["layout"]["extent_m"]
    coll = get_collection("terrain")
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.0))
    tile = bpy.context.active_object
    tile.name = "site_tile"
    tile.scale = (ext["half_x"] * 2.0, ext["half_y"] * 2.0, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    tile.data.materials.append(principled_material("ground_grass", data["palette"]["colors"]["green"], roughness=0.6))
    link_object(tile, coll)
    return {"objects": [tile.name], "tris": 2}


def build_north_marker(data):
    """Small brick-coloured block at the north edge so orientation is visible in previews."""
    coll = get_collection("markers")
    half_y = data["layout"]["extent_m"]["half_y"]
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, half_y - 20.0, 4.0))
    marker = bpy.context.active_object
    marker.name = "north_marker"
    marker.scale = (16.0, 8.0, 8.0)
    bpy.ops.object.transform_apply(scale=True)
    marker.data.materials.append(principled_material("brick_red", data["palette"]["colors"]["red"], roughness=0.18))
    link_object(marker, coll)
    return {"objects": [marker.name], "tris": 12}
