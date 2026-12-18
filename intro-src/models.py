"""Geometry for the desk, monitors, stand, keyboard and mouse."""
from math import cos, pi, sin

import bmesh
import bpy
from mathutils import Matrix

import layout as L
import materials as M


def _link(name, mesh_data, material=None, parent=None, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, mesh_data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    if parent:
        obj.parent = parent
    if material and not mesh_data.materials:
        mesh_data.materials.append(material)
    return obj


def _bevel(obj, width, segments=3):
    modifier = obj.modifiers.new('bevel', 'BEVEL')
    modifier.width = width
    modifier.segments = segments
    modifier.limit_method = 'ANGLE'
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    modifier.harden_normals = False
    return obj


def box_mesh(name, size, taper=1.0):
    """A box centred on the origin; taper shrinks the top face."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        shrink = taper if v.co.z > 0 else 1.0
        v.co = (v.co.x * size[0] * shrink, v.co.y * size[1] * shrink, v.co.z * size[2])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def box(name, size, location, material, bevel=0.001, parent=None, taper=1.0):
    obj = _link(name, box_mesh(name, size, taper), material, parent, location)
    return _bevel(obj, bevel) if bevel else obj


def cylinder(name, radius, depth, location, material, bevel=0.001, parent=None, segments=128):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _bevel(_link(name, mesh, material, parent, location), bevel)


def quad(name, width, height, location, material, parent=None):
    """An upright rectangle facing -Y with 0..1 UVs."""
    w, h = width / 2, height / 2
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
    uvs = mesh.uv_layers.new(name='UVMap')
    for loop, uv in zip(uvs.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop.uv = uv
    return _link(name, mesh, material, parent, location)


def empty(name, location=(0, 0, 0), yaw=0.0):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (0, 0, yaw)
    return obj


def monitor(side, screen_material, shell, bezel):
    """One display. It hangs off the hinge at x=0; side is -1 (left) or 1 (right)."""
    yaw = L.LEFT_YAW if side < 0 else -L.RIGHT_YAW
    root = empty(f'monitor{side}', (0, 0, L.SCREEN_Z), yaw)
    width = L.SCREEN_W + 2 * L.BEZEL
    centre = side * width / 2
    top = L.SCREEN_H / 2 + L.BEZEL
    bottom = -(L.SCREEN_H / 2 + L.CHIN)
    quad('screen', L.SCREEN_W, L.SCREEN_H, (centre, 0, 0), screen_material, root)

    # Black inner bezel: four strips standing a millimetre proud of the panel.
    lip = 0.0014
    strips = (
        ((width - 0.002, lip, L.BEZEL - 0.001), (centre, -lip / 2, top - L.BEZEL / 2 - 0.0005)),
        ((width - 0.002, lip, L.CHIN - 0.001), (centre, -lip / 2, bottom + L.CHIN / 2 + 0.0005)),
        ((L.BEZEL - 0.001, lip, L.SCREEN_H), (centre - L.SCREEN_W / 2 - L.BEZEL / 2 + 0.0005, -lip / 2, 0)),
        ((L.BEZEL - 0.001, lip, L.SCREEN_H), (centre + L.SCREEN_W / 2 + L.BEZEL / 2 - 0.0005, -lip / 2, 0)),
    )
    for size, location in strips:
        box('bezel', size, location, bezel, bevel=0.0003, parent=root)

    # Aluminium housing behind, its rim just visible around the bezel.
    height = top - bottom
    middle = (top + bottom) / 2
    box('housing', (width, 0.016, height), (centre, 0.0085, middle), shell, bevel=0.0022, parent=root)
    box('bulge', (width * 0.62, 0.02, height * 0.6), (centre, 0.026, middle - 0.01), shell, bevel=0.008, parent=root)


def stand(metal, base_metal):
    # Closes the sliver of room showing between the two housings.
    box('hinge', (0.02, 0.014, L.SCREEN_H + L.BEZEL), (0, 0.016, L.SCREEN_Z - 0.004), metal, bevel=0.002)
    cylinder('base', L.STAND_RADIUS, 0.012, (0, L.STAND_Y, 0.0062), base_metal, bevel=0.0045, segments=192)
    cylinder('collar', 0.021, 0.012, (0, L.STAND_Y + 0.012, 0.018), metal, bevel=0.002)
    height = L.SCREEN_Z + 0.03
    cylinder('pole', 0.0128, height, (0, L.STAND_Y + 0.012, 0.012 + height / 2), metal, bevel=0.002)
    box('crossarm', (0.34, 0.018, 0.04), (0, 0.047, L.SCREEN_Z), metal, bevel=0.004)


def desk(material):
    depth = L.DESK_BACK + 3.0
    box('desk', (5.0, depth, 0.04), (0, L.DESK_BACK - depth / 2, -0.02), material, bevel=0.004)


# Keyboard rows from the back. One letter a key: r, y, g, b are colours, d dark.
KEY_ROWS = (
    'rryyyyyyygggggbbddd',
    'dddgggggggggddddddd',
    'ddddddddddddddddddd',
    'ddddddddddddddddddd',
    'ddddddddddddddddddd',
    'ddddddddddddddddddg',
)
KEY_LEGENDS = (
    ['CANCEL', 'CONN', 'GOVT', 'CORP', 'MTGE', 'M-MKT', 'MUNI', 'PFD', 'EQUITY', 'CMDTY', 'INDEX', 'CRNCY',
     'ALRT', 'MSG', 'PANEL', 'SRCH', 'INS', 'DEL', 'PGUP'],
    ['ESC', 'TAB', '~', 'HELP', 'MENU', 'PRINT', 'NEWS', 'BACK', 'FWD', 'TOP', 'END', 'MON', 'F1', 'F2', 'F3',
     'F4', 'HOME', 'END', 'PGDN'],
    list('`1234567890-=') + ['BKSP', '/', '*', '7', '8', '9'],
    ['TAB'] + list('QWERTYUIOP[]') + ['\\', '4', '5', '6', '+', '-'],
    ['CAPS'] + list("ASDFGHJKL;'") + ['ENTER', 'ENTER', '1', '2', '3', '.', '0'],
    ['SHIFT', 'CTRL'] + list('ZXCVBNM,./') + ['SHIFT', 'ALT', 'FN', '↑', '↓', '↔', 'GO'],
)


def _legend(text, size, location, material, parent):
    curve = bpy.data.curves.new('legend', 'FONT')
    curve.body = text
    curve.size = size
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.materials.append(material)
    return _link('legend', curve, None, parent, location)


def keyboard(shell):
    spec = L.KEYBOARD
    root = empty('keyboard', (spec['x'], spec['y'], 0), spec['yaw'])
    box('tray', (spec['width'], spec['depth'], 0.018), (0, 0, 0.009), shell, bevel=0.004, parent=root)
    colours = {
        'r': (0.72, 0.012, 0.008), 'y': (0.96, 0.62, 0.0), 'g': (0.012, 0.6, 0.09),
        'b': (0.01, 0.3, 0.9), 'd': (0.028, 0.029, 0.032),
    }
    caps = {}
    for key, colour in colours.items():
        caps[key] = M.plastic(f'key-{key}', colour, 0.42)
    light = M.surface('legend-light', (0.42, 0.43, 0.45), 0.6)
    dark = M.surface('legend-dark', (0.01, 0.01, 0.01), 0.6)

    columns, rows = len(KEY_ROWS[0]), len(KEY_ROWS)
    pitch_x = (spec['width'] - 0.014) / columns
    pitch_y = (spec['depth'] - 0.014) / rows
    size = (pitch_x - 0.0032, pitch_y - 0.0032, 0.011)
    meshes = {key: box_mesh(f'cap-{key}', size, taper=0.86) for key in colours}
    for key, mesh in meshes.items():
        mesh.materials.append(caps[key])
    for row, pattern in enumerate(KEY_ROWS):
        for column, key in enumerate(pattern):
            x = (column - (columns - 1) / 2) * pitch_x
            y = ((rows - 1) / 2 - row) * pitch_y
            _bevel(_link('cap', meshes[key], None, root, (x, y, 0.0225)), 0.0018)
            text = KEY_LEGENDS[row][column]
            height = 0.0072 if len(text) == 1 else min(0.0046, 0.0195 / len(text))
            _legend(text, height, (x, y, 0.02815), light if key in 'dr' else dark, root)


def mouse(pad_material, body_material, trim):
    spec = L.MOUSEPAD
    box('mousepad', (spec['width'], spec['depth'], 0.0035), (spec['x'], spec['y'], 0.0018),
        pad_material, bevel=0.0015)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1)
    for v in bm.verts:
        # An egg that is fuller at the palm, flat underneath.
        width = 0.028 * (1 - 0.14 * v.co.y)
        height = 0.031 * (1 - 0.22 * v.co.y)
        v.co = (v.co.x * width, v.co.y * 0.05, max(v.co.z * height, -0.002))
    mesh = bpy.data.meshes.new('mouse')
    bm.to_mesh(mesh)
    bm.free()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    body = _link('mouse', mesh, body_material, None, (spec['x'] + 0.022, spec['y'] - 0.006, 0.0056))
    body.rotation_euler = (0, 0, -0.18)
    wheel = cylinder('wheel', 0.008, 0.006, (0, 0.022, 0.0235), trim, bevel=0.001, parent=body, segments=48)
    wheel.rotation_euler = (0, pi / 2, 0)


def cable(name, points, radius, material):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(points) - 1)
    for point, co in zip(spline.bezier_points, points):
        point.co = co
        point.handle_left_type = point.handle_right_type = 'AUTO'
    curve.materials.append(material)
    return _link(name, curve, None)
