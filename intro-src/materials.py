"""Surface materials for the desk scene."""
import bpy


def _new(name):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    return material, material.node_tree.nodes['Principled BSDF']


def surface(name, colour, roughness, metallic=0.0, **inputs):
    """A plain Principled material. Extra keyword inputs use '_' for spaces."""
    material, shader = _new(name)
    shader.inputs['Base Color'].default_value = (*colour, 1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metallic
    for key, value in inputs.items():
        shader.inputs[key.replace('_', ' ')].default_value = value
    return material


def _noise(tree, scale, stretch=(1, 1, 1), detail=4.0):
    coords = tree.nodes.new('ShaderNodeTexCoord')
    mapping = tree.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = stretch
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = detail
    tree.links.new(coords.outputs['Object'], mapping.inputs['Vector'])
    tree.links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    return noise.outputs['Fac']


def _remap(tree, source, low, high):
    node = tree.nodes.new('ShaderNodeMapRange')
    node.inputs['From Min'].default_value = 0.3
    node.inputs['From Max'].default_value = 0.7
    node.inputs['To Min'].default_value = low
    node.inputs['To Max'].default_value = high
    tree.links.new(source, node.inputs['Value'])
    return node.outputs['Result']


def _bump(tree, shader, height, distance, strength):
    node = tree.nodes.new('ShaderNodeBump')
    node.inputs['Distance'].default_value = distance
    node.inputs['Strength'].default_value = strength
    tree.links.new(height, node.inputs['Height'])
    tree.links.new(node.outputs['Normal'], shader.inputs['Normal'])


def brushed_aluminium(name, colour, roughness, tangent_axis='Z', grain=(1, 1, 60)):
    """Anisotropic metal with fine streaks in the roughness."""
    material, shader = _new(name)
    tree = material.node_tree
    shader.inputs['Base Color'].default_value = (*colour, 1)
    shader.inputs['Metallic'].default_value = 1.0
    shader.inputs['Anisotropic'].default_value = 0.75
    tangent = tree.nodes.new('ShaderNodeTangent')
    tangent.direction_type = 'RADIAL'
    tangent.axis = tangent_axis
    tree.links.new(tangent.outputs['Tangent'], shader.inputs['Tangent'])
    streaks = _noise(tree, 40, grain)
    tree.links.new(_remap(tree, streaks, roughness * 0.7, roughness * 1.35), shader.inputs['Roughness'])
    return material


def turned_aluminium(name, colour, roughness):
    """A lathe-finished disc: anisotropic, with fine concentric rings."""
    material, shader = _new(name)
    tree = material.node_tree
    shader.inputs['Base Color'].default_value = (*colour, 1)
    shader.inputs['Metallic'].default_value = 1.0
    shader.inputs['Anisotropic'].default_value = 0.8
    tangent = tree.nodes.new('ShaderNodeTangent')
    tangent.direction_type = 'RADIAL'
    tangent.axis = 'Z'
    tree.links.new(tangent.outputs['Tangent'], shader.inputs['Tangent'])
    coords = tree.nodes.new('ShaderNodeTexCoord')
    flat = tree.nodes.new('ShaderNodeVectorMath')
    flat.operation = 'MULTIPLY'
    flat.inputs[1].default_value = (1, 1, 0)
    radius = tree.nodes.new('ShaderNodeVectorMath')
    radius.operation = 'LENGTH'
    rings = tree.nodes.new('ShaderNodeTexNoise')
    rings.noise_dimensions = '1D'
    rings.inputs['Scale'].default_value = 700
    tree.links.new(coords.outputs['Object'], flat.inputs[0])
    tree.links.new(flat.outputs['Vector'], radius.inputs[0])
    tree.links.new(radius.outputs['Value'], rings.inputs['W'])
    tree.links.new(_remap(tree, rings.outputs['Fac'], roughness * 0.75, roughness * 1.3),
                   shader.inputs['Roughness'])
    return material


def desk_top():
    """Near-black satin laminate: soft mirror with faint smudges and grain."""
    material, shader = _new('desk')
    tree = material.node_tree
    shader.inputs['Base Color'].default_value = (0.017, 0.019, 0.023, 1)
    shader.inputs['IOR'].default_value = 1.5
    smudges = _noise(tree, 5, (1, 1.6, 1), detail=6)
    tree.links.new(_remap(tree, smudges, 0.055, 0.12), shader.inputs['Roughness'])
    _bump(tree, shader, _noise(tree, 900, (0.25, 1, 1)), distance=0.0002, strength=0.25)
    return material


def plastic(name, colour, roughness=0.55):
    """Matte moulded plastic with a fine pebbled texture."""
    material, shader = _new(name)
    tree = material.node_tree
    shader.inputs['Base Color'].default_value = (*colour, 1)
    shader.inputs['Roughness'].default_value = roughness
    _bump(tree, shader, _noise(tree, 1400), distance=0.00012, strength=0.3)
    return material


def cloth(name, colour):
    material, shader = _new(name)
    tree = material.node_tree
    shader.inputs['Base Color'].default_value = (*colour, 1)
    shader.inputs['Roughness'].default_value = 0.9
    shader.inputs['Specular IOR Level'].default_value = 0.2
    _bump(tree, shader, _noise(tree, 700), distance=0.0004, strength=0.6)
    return material


def screen(name, image_path):
    """A lit panel behind glass: exact image colours plus a faint reflection."""
    material, shader = _new(name)
    tree = material.node_tree
    texture = tree.nodes.new('ShaderNodeTexImage')
    texture.image = bpy.data.images.load(str(image_path), check_existing=True)
    texture.extension = 'EXTEND'
    tree.links.new(texture.outputs['Color'], shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value = 1.0
    shader.inputs['Base Color'].default_value = (0, 0, 0, 1)
    shader.inputs['Roughness'].default_value = 0.06
    shader.inputs['IOR'].default_value = 1.45
    return material


def glow(name, colour, strength):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.remove(tree.nodes['Principled BSDF'])
    emission = tree.nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (*colour, 1)
    emission.inputs['Strength'].default_value = strength
    tree.links.new(emission.outputs['Emission'], tree.nodes['Material Output'].inputs['Surface'])
    return material
