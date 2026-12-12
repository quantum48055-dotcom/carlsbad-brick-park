"""glTF export. P2 adds per-zone instanced meshes (EXT_mesh_gpu_instancing). Functions only."""
import os

import bpy


def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    kwargs = dict(filepath=path, export_format="GLB", export_apply=True, export_yup=True,
                  export_cameras=False, export_lights=False)
    if bpy.app.version >= (3, 6, 0):
        kwargs["export_gpu_instances"] = True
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
