"""glTF export. Brick instancing is finished by scripts/instance_bricks.mjs. Functions only."""
import json
import math
import os

import bpy


INSTANCE_ROOTS = ("bricks_z", "scatterset_")        # empties whose children share a few meshes


def fold_instances(sidecar):
    """Write every brick and stud under the instance roots to a sidecar JSON ({root: {mesh: {trs, rgb}}}, glTF axes) and put
    one stand-in object per (root, mesh) in the scene for the export, which spares the exporter tens of thousands of
    nodes. Returns what restore_instances needs."""
    bpy.context.view_layer.update()
    scene, table, stand, hidden = bpy.context.scene, {}, bpy.data.collections.new("export_stand_ins"), []
    scene.collection.children.link(stand)
    colls = {}
    for root in [o for o in bpy.data.objects if o.type == "EMPTY" and o.name.startswith(INSTANCE_ROOTS)]:
        groups = {}
        for ob in root.children:
            groups.setdefault(ob.data.name, []).append(ob)
        table[root.name] = {}
        for name, obs in groups.items():
            trs, rgb = [], []
            for ob in obs:
                (x, y, z), half = ob.location, ob.rotation_euler[2] / 2.0       # bricks only ever turn about the vertical
                trs.append([round(x, 5), round(z, 5), round(-y, 5), round(math.sin(half), 7), round(math.cos(half), 7)])
                rgb.append(list(ob["brick_rgb"]))
            table[root.name][name] = {"trs": trs, "rgb": rgb}
            rep = bpy.data.objects.new("inst__%s__%s" % (root.name, name), obs[0].data)
            stand.objects.link(rep)
        for c in root.users_collection:
            colls[c.name] = c
    for c in colls.values():
        scene.collection.children.unlink(c)
        hidden.append(c)
    with open(sidecar, "w", encoding="utf-8") as f:
        json.dump(table, f, separators=(",", ":"))
    return stand, hidden


def restore_instances(state):
    stand, hidden = state
    bpy.data.batch_remove(list(stand.objects))
    bpy.data.collections.remove(stand)
    for c in hidden:
        bpy.context.scene.collection.children.link(c)


def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    kwargs = dict(filepath=path, export_format="GLB", export_apply=True, export_yup=True,
                  export_cameras=False, export_lights=False, export_extras=True, export_attributes=True)   # _TINT of the ride parts
    # scripts/instance_bricks.mjs turns each stand-in into one EXT_mesh_gpu_instancing node with per-instance colour,
    # which Blender's own GPU-instance export cannot carry
    state = fold_instances(os.path.splitext(path)[0] + "_instances.json")
    bpy.ops.export_scene.gltf(**kwargs)
    restore_instances(state)
    return os.path.getsize(path)


def scene_triangle_count():
    """Triangles of every mesh object; objects without modifiers count their shared mesh once per copy."""
    total, shared = 0, {}
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        if not obj.modifiers and obj.data.name in shared:
            total += shared[obj.data.name]
            continue
        mesh = obj.evaluated_get(deps).to_mesh()
        mesh.calc_loop_triangles()
        n = len(mesh.loop_triangles)
        obj.evaluated_get(deps).to_mesh_clear()
        if not obj.modifiers:
            shared[obj.data.name] = n
        total += n
    return total
