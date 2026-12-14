"""glTF export. Brick instancing is finished by scripts/instance_bricks.mjs. Functions only."""
import os

import bpy


def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    kwargs = dict(filepath=path, export_format="GLB", export_apply=True, export_yup=True,
                  export_cameras=False, export_lights=False, export_extras=True)
    # bricks leave as one node per brick under bricks_zNN (colour in extras); scripts/instance_bricks.mjs
    # folds them into EXT_mesh_gpu_instancing with per-instance colour, which Blender's own GPU-instance
    # export cannot carry
    bpy.ops.export_scene.gltf(**kwargs)
    return os.path.getsize(path)


def scene_triangle_count():
    total = 0
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.evaluated_get(deps).to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
        obj.evaluated_get(deps).to_mesh_clear()
    return total
