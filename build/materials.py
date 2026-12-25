"""Materials. P4 grows this into the ABS-plastic factory. Functions only."""
import bpy

from common import hex_to_rgba


def principled_material(name, hex_color, roughness=0.5, specular=0.5):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(hex_color)
    bsdf.inputs["Roughness"].default_value = roughness
    key = "Specular IOR Level" if "Specular IOR Level" in bsdf.inputs else "Specular"
    bsdf.inputs[key].default_value = specular
    mat.diffuse_color = hex_to_rgba(hex_color)
    return mat


def brick_material(palette, color_name):
    m = palette.get("material", {})
    return principled_material(f"brick_{color_name}", palette["colors"][color_name],
                               roughness=m.get("roughness", 0.2), specular=m.get("specular_ior_level", 0.5))


def vertex_color_material(name, roughness=0.5, specular=0.5, attr="Col"):
    """Base colour from the mesh colour attribute (exported as glTF COLOR_0; three.js vertexColors)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    node = nt.nodes.new("ShaderNodeVertexColor")
    node.layer_name = attr
    nt.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    key = "Specular IOR Level" if "Specular IOR Level" in bsdf.inputs else "Specular"
    bsdf.inputs[key].default_value = specular
    return mat


def _input(node, *names):
    """First input of `node` whose name is in `names` (Principled input names moved between 3.x and 4.x+)."""
    for n in names:
        if n in node.inputs:
            return node.inputs[n]
    return None


def abs_plastic(mat, spec):
    """ABS look on top of a Principled material (P4, loop 26), all numbers from palette.material:
    clear coat (coat, coat_roughness, coat_ior), bevel catch-light (Bevel node normal, radius bevel_m, on base
    and coat) and seam contact shadow (AO node over seam_ao.distance_m darkening the base colour by
    seam_ao.strength). web/abs.js draws the same three terms in three.js."""
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    coat = float(spec.get("coat", 0.0))
    w = _input(bsdf, "Coat Weight", "Clearcoat")
    if w is not None:
        w.default_value = coat
    r = _input(bsdf, "Coat Roughness", "Clearcoat Roughness")
    if r is not None:
        r.default_value = float(spec.get("coat_roughness", 0.05))
    ior = _input(bsdf, "Coat IOR")
    if ior is not None:
        ior.default_value = float(spec.get("coat_ior", 1.5))
    bevel_m = float(spec.get("bevel_m", 0.0))
    if bevel_m > 0:
        bev = nt.nodes.new("ShaderNodeBevel")
        bev.samples = int(spec.get("bevel_samples", 6))
        bev.inputs["Radius"].default_value = bevel_m
        nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
        cn = _input(bsdf, "Coat Normal", "Clearcoat Normal")
        if cn is not None:
            nt.links.new(bev.outputs["Normal"], cn)
    ao_spec = spec.get("seam_ao", {})
    strength = float(ao_spec.get("strength", 0.0))
    base = bsdf.inputs["Base Color"]
    if strength > 0 and base.is_linked:
        src = base.links[0].from_socket
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = int(ao_spec.get("samples", 4))
        ao.inputs["Distance"].default_value = float(ao_spec.get("distance_m", 0.05))
        fac = nt.nodes.new("ShaderNodeMapRange")          # AO 0..1 -> 1 - strength .. 1
        fac.inputs["To Min"].default_value = 1.0 - strength
        fac.inputs["To Max"].default_value = 1.0
        nt.links.new(ao.outputs["AO"], fac.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(src, mul.inputs["A"])
        nt.links.new(fac.outputs["Result"], mul.inputs["B"])
        nt.links.new(mul.outputs["Result"], base)
    return mat


def object_color_material(name, roughness=0.5, specular=0.5):
    """Base colour from the object's colour (Object Info), so linked-duplicate bricks share one mesh and
    one material yet keep their own colour in Cycles; the glTF export carries the same colour per
    instance (_COLOR_0, see scripts/instance_bricks.mjs)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    node = nt.nodes.new("ShaderNodeObjectInfo")
    nt.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    key = "Specular IOR Level" if "Specular IOR Level" in bsdf.inputs else "Specular"
    bsdf.inputs[key].default_value = specular
    return mat


def render_only_nodes():
    """Node setups glTF cannot carry, added after the GLB export and before the .blend is saved: a see-through
    brick hides only its front faces' share of light (back faces are fully clear), as the viewer draws it."""
    for name in ("scatter_abs",):                        # planting: per-object tint on the vertex colours
        m = bpy.data.materials.get(name)
        if m is not None:
            _tint_by_object(m)
    mat = bpy.data.materials.get("brick_trans")
    if mat is None:
        return
    nt = mat.node_tree
    alpha = nt.nodes.get("Principled BSDF").inputs["Alpha"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = "SUBTRACT"
    m.use_clamp = True
    m.inputs[0].default_value = alpha.default_value
    lp = nt.nodes.new("ShaderNodeLightPath")             # and glass throws no shadow (web/shadow.js)
    either = nt.nodes.new("ShaderNodeMath")
    either.operation = "MAXIMUM"
    nt.links.new(geo.outputs["Backfacing"], either.inputs[0])
    nt.links.new(lp.outputs["Is Shadow Ray"], either.inputs[1])
    nt.links.new(either.outputs[0], m.inputs[1])
    nt.links.new(m.outputs[0], alpha)


def _tint_by_object(mat):
    nt = mat.node_tree
    vc = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeVertexColor")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    out = [l.to_socket for l in vc.outputs["Color"].links]
    a, b = (next(s for s in mul.inputs if s.name == k and s.type == "RGBA") for k in ("A", "B"))
    res = next(s for s in mul.outputs if s.type == "RGBA")
    nt.links.new(vc.outputs["Color"], a)
    nt.links.new(info.outputs["Color"], b)
    for s in out:
        nt.links.new(res, s)
