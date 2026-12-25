"""Render-only merge (loop 33): after the GLB export the bricks and studs of a zone, thousands of linked objects,
become a few meshes with the same corners, normals and per-brick colour, so Cycles syncs a frame in a fraction
of the time. Only out/park.blend is touched; the web export keeps its instances. Functions only."""
import bpy
import numpy as np

import brickify
from common import get_collection


def _mesh_arrays(me):
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    loops = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loops)
    start = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", start)
    smooth = np.empty(len(me.polygons), bool)
    me.polygons.foreach_get("use_smooth", smooth)
    return co.reshape(-1, 3), loops, start, smooth


def merge_group(name, objs, coll):
    """One mesh from many objects that share a few source meshes and one material; object colour → BrickCol."""
    cos, loops, starts, smooths, cols = [], [], [], [], []
    nv = nl = 0
    by_mesh = {}
    for o in objs:
        by_mesh.setdefault(o.data.name, []).append(o)
    for key in sorted(by_mesh):
        group = by_mesh[key]
        co, lp, st, sm = _mesh_arrays(group[0].data)
        k, step = len(group), np.arange(len(group), dtype=np.int64)[:, None]
        mats = np.array([o.matrix_world for o in group], np.float32)
        cos.append((np.einsum("kij,vj->kvi", mats[:, :3, :3], co) + mats[:, None, :3, 3]).reshape(-1, 3))
        loops.append((lp[None, :] + step * len(co) + nv).reshape(-1))
        starts.append((st[None, :] + step * len(lp) + nl).reshape(-1))
        smooths.append(np.tile(sm, k))
        cols.append(np.repeat(np.array([o.color[:] for o in group], np.float32), len(co), axis=0))
        nv += k * len(co)
        nl += k * len(lp)
    me = bpy.data.meshes.new(name)
    me.vertices.add(nv)
    me.vertices.foreach_set("co", np.concatenate(cos).ravel())
    me.loops.add(nl)
    me.loops.foreach_set("vertex_index", np.concatenate(loops).astype(np.int32))
    start = np.concatenate(starts).astype(np.int32)
    me.polygons.add(len(start))
    me.polygons.foreach_set("loop_start", start)
    me.polygons.foreach_set("use_smooth", np.concatenate(smooths))
    me.update(calc_edges=True)
    if hasattr(me, "set_sharp_from_angle"):                # stud cap edges stay sharp, as in brickify._stud_mesh
        me.set_sharp_from_angle(angle=0.7853981)
    attr = me.color_attributes.new("BrickCol", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.concatenate(cols).ravel())
    me.materials.append(objs[0].data.materials[0])
    coll.objects.link(bpy.data.objects.new(name, me))


def merge_bricks():
    """Merge every bricks_zNN set per material and render group (touching bricks stay in different meshes); the brick materials then read BrickCol instead of the object
    colour, and the single bricks leave the scene (unlinked collections are not saved)."""
    bpy.context.view_layer.update()
    coll = get_collection("bricks_render")
    made = 0
    for root in [o for o in bpy.data.objects if o.name.startswith("bricks_z") and o.type == "EMPTY"]:
        groups = {}
        for o in root.children:
            groups.setdefault((o.data.materials[0].name, str(brickify.RENDER_GROUP.get(o.name, "studs"))), []).append(o)
        for (mat, part), objs in sorted(groups.items()):
            merge_group("%s_%s_%s" % (root.name, mat, part), objs, coll)
            made += 1
        bpy.context.scene.collection.children.unlink(bpy.data.collections[root.name])
    for name in ("brick_abs", "brick_trans"):
        mat = bpy.data.materials.get(name)
        if mat is None:
            continue
        nt = mat.node_tree
        info = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeObjectInfo")
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "BrickCol"
        for s in [link.to_socket for link in info.outputs["Color"].links]:
            nt.links.new(vc.outputs["Color"], s)
    return made
