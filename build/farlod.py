"""Far view of the set pieces (P5, loop 40): per zone one light mesh bricksfar_zNN, the outer faces of every form on a grid
twice as coarse as the bricks, merged into rectangles per colour. The viewer's low quality tier (phones) draws it in place
of the bricks beyond layout.stud_lod.far_hull_m; it is hidden in Cycles. Functions only; deterministic."""
import bpy

import brickify
from common import get_collection
from materials import abs_plastic, vertex_color_material
from scatter import _finish, hull_faces


def build_far_lod(data):
    layout, palette = data["layout"], data["palette"]
    pitch, height = layout["stud_pitch_m"], layout["brick_height_m"]
    mat = vertex_color_material("bricks_far", roughness=0.4, specular=0.4)
    abs_plastic(mat, dict(palette.get("material", {}), bevel_m=0.0, coat=0.0, roughness=0.4))
    coll, zones, tris = get_collection("far_lod"), {}, 0
    for zone, bricks, origin, turn in brickify.PLACED:
        verts, faces, cols = hull_faces([b for b in bricks if not brickify.is_trans(b["colour"])], pitch, height, palette, coarse=True)
        acc = zones.setdefault(zone, ([], [], []))
        base = len(acc[0])
        for (x, y, z) in verts:
            p = (origin[0] + x, origin[1] + y, origin[2] + z)
            acc[0].append(brickify.turn_point(p, turn) if turn else p)
        acc[1].extend(tuple(base + i for i in f) for f in faces)
        acc[2].extend(cols)
    names = []
    for zone in sorted(zones):
        obj = bpy.data.objects.new("bricksfar_" + zone, _finish("bricksfar_" + zone, *zones[zone], mat))
        obj.hide_render = True
        coll.objects.link(obj)
        names.append(obj.name)
        tris += 2 * len(zones[zone][1])
    return {"objects": names, "count": len(names), "tris": tris}
