"""Build the trading desk and render it with Cycles.

    blender -b --factory-startup -P intro-src/scene.py -- --cut desk
    blender -b --factory-startup -P intro-src/scene.py -- --cut desk --still 0 40 --samples 32
    blender -b --factory-startup -P intro-src/scene.py -- --cut desk --save-blend intro-src/desk.blend

Run intro-src/screens.py first. Frames go to intro-src/build/frames/<cut>/.
"""
import argparse
import random
import sys
from math import hypot, sin, cos
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout as L  # noqa: E402
import materials as M  # noqa: E402
import models  # noqa: E402

SCREENS = HERE / 'build' / 'screens'


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--cut', choices=sorted(L.CUTS), default='desk')
    parser.add_argument('--still', type=int, nargs='*', help='render only these frames')
    parser.add_argument('--samples', type=int, default=128)
    parser.add_argument('--out', type=Path, help='frame folder')
    parser.add_argument('--save-blend', type=Path, help='write the .blend and stop')
    return parser.parse_args(argv)


# --- camera -----------------------------------------------------------------

def screen_centre():
    """Middle of the left screen, where the camera ends up."""
    reach = L.BEZEL + L.SCREEN_W / 2
    return Vector((-cos(L.LEFT_YAW) * reach, -sin(L.LEFT_YAW) * reach, L.SCREEN_Z))


def view_direction(yaw, pitch):
    return Vector((sin(yaw) * cos(pitch), cos(yaw) * cos(pitch), sin(pitch)))


def basis(forward, roll):
    right = forward.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(forward)
    return right * cos(roll) + up * sin(roll), up * cos(roll) - right * sin(roll)


def end_position(cut):
    """Square on to the left screen, at the distance where it fills the frame."""
    width, height = cut['size']
    # Landscape: the screen spans the frame's width. Portrait: its height.
    distance = cut['f'] * (L.SCREEN_W / width if width > height else L.SCREEN_H / height)
    normal = Vector((sin(L.LEFT_YAW), -cos(L.LEFT_YAW), 0))
    return screen_centre() + normal * distance


def progress(cut, frame):
    t = min(1.0, max(0.0, (frame - L.MOVE_START) / (L.MOVE_END - L.MOVE_START)))
    return (t * t * (3 - 2 * t)) ** cut['ease']


def pose(cut, frame):
    """Camera position, forward vector, roll and move progress at a frame."""
    s = progress(cut, frame)
    start = Vector(cut['position'])
    aim_start = start + view_direction(cut['yaw'], cut['pitch']) * cut['look']
    position = start.lerp(end_position(cut), s)
    aim = aim_start.lerp(screen_centre(), s)
    return position, (aim - position).normalized(), cut['roll'] * (1 - s), s


def add_camera(cut):
    width, height = cut['size']
    data = bpy.data.cameras.new('camera')
    data.sensor_fit = 'HORIZONTAL' if width > height else 'VERTICAL'
    data.sensor_width = data.sensor_height = 36
    data.lens = cut['f'] * 36 / max(width, height)
    data.clip_start = 0.02
    data.dof.use_dof = True
    data.dof.aperture_blades = 9
    camera = bpy.data.objects.new('camera', data)
    bpy.context.collection.objects.link(camera)
    bpy.context.scene.camera = camera
    return camera


def animate(cut, camera, screens):
    """Key every frame so motion blur has a path to follow."""
    previous = None
    for frame in range(L.FRAMES):
        position, forward, roll, s = pose(cut, frame)
        right, up = basis(forward, roll)
        rotation = Matrix((right, up, -forward)).transposed()
        previous = rotation.to_euler('XYZ', previous) if previous else rotation.to_euler('XYZ')
        camera.location = position
        camera.rotation_euler = previous
        camera.keyframe_insert('location', frame=frame)
        camera.keyframe_insert('rotation_euler', frame=frame)
        camera.data.dof.focus_distance = (screen_centre() - position).dot(forward)
        camera.data.dof.keyframe_insert('focus_distance', frame=frame)
        # The lens stops down on approach, keeping both screens readable.
        camera.data.dof.aperture_fstop = camera.data.lens / (L.APERTURE * (1 - 0.6 * s) * 1000)
        camera.data.dof.keyframe_insert('aperture_fstop', frame=frame)
        # Glass reflections die away on approach so the last frame is the page itself.
        for material in screens:
            socket = material.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level']
            socket.default_value = 0.5 * (1 - s) ** 2
            socket.keyframe_insert('default_value', frame=frame)


# --- lights -----------------------------------------------------------------

def add_area(name, location, target, size, energy, colour):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'RECTANGLE'
    data.size, data.size_y = size
    data.energy = energy
    data.color = colour
    light = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(light)
    light.location = location
    light.rotation_euler = (Vector(target) - Vector(location)).to_track_quat('-Z', 'Y').to_euler()
    light.visible_camera = False
    return light


def link_light(light, prefixes):
    """Let a light fall on the named parts only."""
    receivers = bpy.data.collections.new(f'{light.name}-receivers')
    for obj in bpy.context.collection.objects:
        if obj.name.startswith(prefixes):
            receivers.objects.link(obj)
    light.light_linking.receiver_collection = receivers


def lights():
    add_area('key', (-1.1, -0.9, 1.5), (0, -0.2, 0.1), (0.9, 0.9), 16.0, (0.86, 0.9, 1.0))
    add_area('fill', (1.6, -0.6, 0.7), (0, 0, 0.3), (0.5, 0.9), 6.0, (0.72, 0.82, 1.0))
    add_area('rim', (0.9, 0.85, 0.95), (0, 0, 0.25), (1.2, 0.18), 9.0, (0.7, 0.82, 1.0))
    # Picks out the monitors' top bevels.
    edge = add_area('edge', (0.0, 0.2, 0.92), (0, 0, 0.4), (1.5, 0.07), 3.5, (0.85, 0.9, 1.0))
    link_light(edge, ('housing', 'bulge', 'bezel'))
    # A soft window of light for the screen glass to reflect.
    glass = add_area('glass', (-0.72, -2.0, 0.42), screen_centre(), (0.22, 1.1), 0.16, (0.7, 0.8, 1.0))
    link_light(glass, ('screen',))
    # A tall narrow strip for the polished pole and base to mirror.
    strip = add_area('strip', (-0.7, -0.35, 0.45), (0, 0.02, 0.2), (0.05, 0.9), 2.0, (1.0, 0.96, 0.9))
    link_light(strip, ('pole', 'base', 'collar'))
    # Lifts the coloured keys without adding a patch to the desk's reflection.
    keys = add_area('keys', (-0.25, -0.95, 0.75), (-0.06, -0.38, 0.0), (0.45, 0.3), 3.0, (1.0, 0.97, 0.93))
    link_light(keys, ('cap', 'tray', 'legend', 'mouse', 'wheel'))


def ray_through(cut, u, v):
    """World ray through pixel (u, v) of the first frame."""
    width, height = cut['size']
    position, forward, roll, _ = pose(cut, 0)
    right, up = basis(forward, roll)
    direction = forward * cut['f'] + right * (u - width / 2) + up * (height / 2 - v)
    return position, direction.normalized()


def add_orb(location, radius, material):
    bm_mesh = bpy.data.meshes.new('orb')
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=radius)
    bm.to_mesh(bm_mesh)
    bm.free()
    bm_mesh.materials.append(material)
    orb = bpy.data.objects.new('orb', bm_mesh)
    bpy.context.collection.objects.link(orb)
    orb.location = location
    return orb


def background_lights(name, cut):
    """Small far-off lamps; the lens turns them into bokeh."""
    rng = random.Random(11)
    focus = (screen_centre() - Vector(cut['position'])).length
    for u, v, diameter, colour in L.BOKEH[name]:
        origin, direction = ray_through(cut, u, v)
        depth_y = rng.uniform(3.2, 5.2)
        distance = (depth_y - origin.y) / direction.y
        blur = cut['f'] * L.APERTURE * (1 / focus - 1 / distance)
        core = max(diameter - blur, diameter * 0.25)
        radius = core * distance / (2 * cut['f'])
        strength = min(60.0, 1.15 * (diameter / core) ** 2)
        material = M.glow(f'bokeh-{u}-{v}', L.LIGHT_COLOURS[colour], strength)
        orb = add_orb(origin + direction * distance, radius, material)
        orb.visible_diffuse = False


def desk_glints(name, cut):
    """Lamps seen only in the desk's reflection."""
    rng = random.Random(23)
    for u, v, colour in L.DESK_GLINTS[name]:
        origin, direction = ray_through(cut, u, v)
        if direction.z >= 0:
            continue
        hit = origin + direction * (-origin.z / direction.z)
        mirrored = Vector((direction.x, direction.y, -direction.z))
        distance = (rng.uniform(2.6, 4.0) - hit.y) / mirrored.y
        material = M.glow(f'glint-{u}-{v}', L.LIGHT_COLOURS[colour], rng.uniform(30, 80))
        orb = add_orb(hit + mirrored * distance, rng.uniform(0.012, 0.022), material)
        orb.visible_camera = False
        orb.visible_diffuse = False


# --- scene ------------------------------------------------------------------

def build_objects(cut):
    left = M.screen('screen-left', SCREENS / cut['left_screen'])
    right = M.screen('screen-right', SCREENS / 'right.png')
    shell = M.surface('shell', (0.3, 0.31, 0.33), 0.34, metallic=1.0)
    bezel = M.plastic('bezel', (0.006, 0.006, 0.007), 0.5)
    pole = M.brushed_aluminium('pole', (0.62, 0.63, 0.65), 0.22, 'Z', grain=(60, 60, 1))
    base = M.turned_aluminium('base', (0.55, 0.56, 0.58), 0.24)
    models.desk(M.desk_top())
    models.monitor(-1, left, shell, bezel)
    models.monitor(1, right, shell, bezel)
    models.stand(pole, base)
    models.keyboard(M.brushed_aluminium('tray', (0.05, 0.052, 0.058), 0.38, 'Z', grain=(1, 60, 60)))
    models.mouse(
        M.cloth('mousepad', (0.12, 0.36, 0.015)),
        M.surface('mouse', (0.006, 0.006, 0.007), 0.22),
        M.plastic('wheel', (0.03, 0.03, 0.033), 0.7),
    )
    rubber = M.surface('rubber', (0.008, 0.008, 0.009), 0.45)
    models.cable('keyboard-cable', [(-0.05, -0.31, 0.008), (-0.09, -0.19, 0.003), (-0.2, 0.05, 0.003),
                                    (-0.16, 0.4, 0.003), (-0.2, 1.0, 0.0)], 0.0026, rubber)
    models.cable('monitor-cable', [(0.02, 0.055, L.SCREEN_Z - 0.04), (0.008, 0.052, 0.18), (0.006, 0.075, 0.02),
                                   (0.01, 0.2, 0.004), (0.02, 1.0, 0.0)], 0.0035, rubber)
    return left, right


def configure(cut, samples):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    preferences = bpy.context.preferences.addons['cycles'].preferences
    for backend in ('METAL', 'OPTIX', 'CUDA', 'HIP'):
        try:
            preferences.compute_device_type = backend
        except TypeError:
            continue
        preferences.get_devices()
        for device in preferences.devices:
            device.use = device.type == backend
        scene.cycles.device = 'GPU'
        break
    cycles = scene.cycles
    cycles.samples = samples
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.012
    cycles.use_denoising = True
    cycles.denoiser = 'OPENIMAGEDENOISE'
    cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    cycles.max_bounces = 6
    cycles.sample_clamp_indirect = 8
    cycles.seed = 4
    render = scene.render
    render.resolution_x, render.resolution_y = cut['size']
    render.resolution_percentage = 100
    render.fps = L.FPS
    render.use_persistent_data = True
    render.use_motion_blur = True
    render.motion_blur_shutter = 0.25
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.dither_intensity = 0.6
    scene.frame_start, scene.frame_end = 0, L.FRAMES - 1
    # Standard keeps the screens' colours exactly as the web page draws them.
    scene.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('room')
    world.use_nodes = True
    background = world.node_tree.nodes['Background']
    background.inputs['Color'].default_value = (0.0022, 0.0025, 0.003, 1)
    scene.world = world


def build(name, samples):
    cut = L.CUTS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure(cut, samples)
    screens = build_objects(cut)
    lights()
    background_lights(name, cut)
    desk_glints(name, cut)
    camera = add_camera(cut)
    animate(cut, camera, screens)


def frames_to_render(cut):
    """The resting frame once, then each frame that moves before the hold."""
    return [0] + [f for f in range(L.MOVE_START + 1, L.MOVE_END)]


def main():
    args = parse_args()
    missing = [n for n in ('right.png', L.CUTS[args.cut]['left_screen']) if not (SCREENS / n).exists()]
    if missing:
        raise SystemExit(f'Missing {missing}: run intro-src/screens.py first')
    build(args.cut, args.samples)
    if args.save_blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save_blend.resolve()), compress=True)
        return
    out = (args.out or HERE / 'build' / 'frames' / args.cut).resolve()
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    for frame in args.still if args.still is not None else frames_to_render(L.CUTS[args.cut]):
        scene.frame_set(frame)
        scene.render.filepath = str(out / f'{frame:03d}.png')
        bpy.ops.render.render(write_still=True)
        print(f'FRAME {args.cut} {frame} done', flush=True)


if __name__ == '__main__':
    main()
