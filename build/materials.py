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
