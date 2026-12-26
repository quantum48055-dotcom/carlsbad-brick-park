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


def _seated_normal(nt, colour, tilt):
    """Surface normal leaning a hair differently for every brick (its jittered colour is the seed): no two bricks sit
    perfectly flat, so neighbours catch the sky and the sun a little differently (loop 46; web/abs.js does the same)."""
    def vec(op, a, b=None, scale=None):
        n = nt.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        nt.links.new(a, n.inputs[0])
        if b is not None:
            nt.links.new(b, n.inputs[1]) if hasattr(b, "links") else setattr(n.inputs[1], "default_value", b)
        if scale is not None:
            n.inputs["Scale"].default_value = scale
        return n.outputs[0]
    noise = nt.nodes.new("ShaderNodeTexWhiteNoise")
    noise.noise_dimensions = "3D"
    nt.links.new(vec("SCALE", colour, scale=997.0), noise.inputs["Vector"])
    lean = vec("SCALE", vec("SUBTRACT", noise.outputs["Color"], (0.5, 0.5, 0.5)), scale=2.0 * tilt)
    return vec("NORMALIZE", vec("ADD", nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], lean))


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
        if spec.get("tilt", 0.0) > 0 and bsdf.inputs["Base Color"].is_linked:
            nt.links.new(_seated_normal(nt, bsdf.inputs["Base Color"].links[0].from_socket, float(spec["tilt"])), bev.inputs["Normal"])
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


def base_plate(mat, spec, ext):
    """Lawns as studded base plates (loop 43; web/lawn.js draws the same): rows of round studs as a bump, a joint every
    plate_m and a slightly different tone per plate, all from the position in site metres and only on the site tile."""
    nt = mat.node_tree
    bsdf, new = nt.nodes.get("Principled BSDF"), nt.nodes.new

    def math(op, a, b=0.0, c=0.0, clamp=False):
        m = new("ShaderNodeMath")
        m.operation, m.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                nt.links.new(v, m.inputs[i])
        return m.outputs[0]

    def ramp(v, lo, hi):                                   # 0 below lo, 1 above hi, smooth between
        r = new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        nt.links.new(v, r.inputs["Value"])
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = lo, hi
        return r.outputs["Result"]

    sep = new("ShaderNodeSeparateXYZ")
    nt.links.new(new("ShaderNodeNewGeometry").outputs["Position"], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    pitch, plate = spec["pitch_m"], spec["plate_m"]
    frac = lambda v, p: math("MULTIPLY", math("SUBTRACT", math("FRACT", math("DIVIDE", v, p)), 0.5), p)  # noqa: E731
    cx, cy = frac(x, pitch), frac(y, pitch)
    r = math("SQRT", math("ADD", math("MULTIPLY", cx, cx), math("MULTIPLY", cy, cy)))
    inside = math("MULTIPLY", math("LESS_THAN", math("ABSOLUTE", x), ext["half_x"]), math("LESS_THAN", math("ABSOLUTE", y), ext["half_y"]))
    base = bsdf.inputs["Base Color"]
    colour = base.links[0].from_socket
    rgb = new("ShaderNodeSeparateColor")
    nt.links.new(colour, rgb.inputs[0])
    inside = math("MULTIPLY", inside, ramp(math("SUBTRACT", rgb.outputs["Green"], rgb.outputs["Red"]), 0.0, 0.04))   # grass only, not sand
    far = new("ShaderNodeCameraData")
    near = math("MULTIPLY", inside, math("SUBTRACT", 1.0, ramp(far.outputs["View Distance"], spec["fade_m"][0], spec["fade_m"][1])))
    half = spec["edge_m"]
    top = math("SUBTRACT", 1.0, ramp(r, spec["radius_m"] - half, spec["radius_m"] + half))
    bump = new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = spec["height_m"]
    nt.links.new(near, bump.inputs["Strength"])
    nt.links.new(top, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    rim = math("MULTIPLY", near, math("SUBTRACT", 1.0, ramp(math("ABSOLUTE", math("SUBTRACT", r, spec["radius_m"] + 0.5 * half)), 0.0, 1.5 * half)))
    edge = lambda v: math("SUBTRACT", plate / 2.0, math("ABSOLUTE", frac(v, plate)))  # noqa: E731
    seam = math("MULTIPLY", inside, math("SUBTRACT", 1.0, ramp(math("MINIMUM", edge(x), edge(y)), 0.0, spec["seam_m"])))
    cell = new("ShaderNodeCombineXYZ")
    nt.links.new(math("FLOOR", math("DIVIDE", x, plate)), cell.inputs[0])
    nt.links.new(math("FLOOR", math("DIVIDE", y, plate)), cell.inputs[1])
    noise = new("ShaderNodeTexWhiteNoise")
    noise.noise_dimensions = "2D"
    nt.links.new(cell.outputs[0], noise.inputs["Vector"])
    tone = math("MULTIPLY_ADD", math("MULTIPLY", inside, math("SUBTRACT", noise.outputs["Value"], 0.5)), 2.0 * spec["tone"], 1.0)
    tone = math("MULTIPLY", tone, math("MULTIPLY_ADD", math("MULTIPLY", near, top), spec["top"], 1.0))
    k = math("MULTIPLY", tone, math("MULTIPLY", math("SUBTRACT", 1.0, math("MULTIPLY", rim, spec["ring"])),
                                    math("SUBTRACT", 1.0, math("MULTIPLY", seam, 0.45))))
    mul = new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    nt.links.new(colour, mul.inputs[0])
    nt.links.new(k, mul.inputs["Scale"])
    nt.links.new(mul.outputs[0], base)
    return mat


def render_only_nodes(data=None):
    """Node setups glTF cannot carry, added after the GLB export and before the .blend is saved: a see-through
    brick hides only its front faces' share of light (back faces are fully clear), as the viewer draws it."""
    for name in ("scatter_abs",):                        # planting: per-object tint on the vertex colours
        m = bpy.data.materials.get(name)
        if m is not None:
            _tint_by_object(m)
    for name in ("ride_abs", "ride_far"):                # moving rides: only the bricks marked _TINT take the copy's paint
        m = bpy.data.materials.get(name)
        if m is not None:
            _tint_by_object(m, "_TINT")
    ground, studs = bpy.data.materials.get("ground"), (data or {}).get("palette", {}).get("ground_studs")
    if ground is not None and studs:
        base_plate(ground, studs, data["layout"]["extent_m"])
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


def _tint_by_object(mat, where=None):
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
    if where:
        only = nt.nodes.new("ShaderNodeAttribute")
        only.attribute_name = where
        nt.links.new(only.outputs["Fac"], next(s for s in mul.inputs if s.name == "Factor" and s.type == "VALUE"))
    for s in out:
        nt.links.new(res, s)
