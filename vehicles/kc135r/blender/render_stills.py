"""Orthographic and perspective check renders.  <venv python> vehicles/kc135r/blender/render_stills.py [-- outdir [views]]"""
import math
import os
import sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kc_blender as K  # noqa: E402
from mathutils import Vector  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = os.path.abspath(args[0] if args else os.path.join(K.REPO, 'export', 'stills'))
want = args[1].split(',') if len(args) > 1 else None

# name: (camera position, target, ortho scale or None, lens, boom (el, az, ft), gear down, size)
VIEWS = {
    'side': ((-2.4, 80, 2), (-2.4, 0, 2), 45, 0, (-11, 0, 0), True, (1600, 640)),
    'top': ((-2.4, 0, 80), (-2.4, 0, 0), 44.5, 0, (-11, 0, 0), False, (1400, 1400)),
    'bottom': ((-2.4, 0, -80), (-2.4, 0, 0), 44.5, 0, (-11, 0, 0), False, (1400, 1400)),
    'front': ((80, 0, 2), (0, 0, 2), 43, 0, (-11, 0, 0), True, (1600, 620)),
    'hero': ((38, 33, 9), (-2.5, 1, 0.8), None, 40, (-11, 0, 0), False, (1600, 900)),
    'nose': ((27, 9, 2.2), (15, 0, 0.3), None, 45, (-11, 0, 0), True, (1400, 900)),
    'boom': ((-32, 15, -3), (-19, 0, -1.5), None, 38, (30, 0, 12.2), False, (1600, 900)),
    'receiver': ((-39, 0, -13.0), (-6, 0, 0.5), None, 30, (30, 0, 12.2), False, (1600, 900)),
    'engines': ((20, 19, 3.0), (3, 9, -1.0), None, 45, (-11, 0, 0), False, (1400, 900)),
}


def studio():
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 24, False, 4
    s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format, s.render.image_settings.quality = 'JPEG', 90
    w = bpy.data.worlds.new('W')
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.36, 0.46, 0.60, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.75
    for rot, e in (((math.radians(42), 0, math.radians(-128)), 3.0), ((math.radians(150), 0, math.radians(40)), 0.7)):
        l = bpy.data.lights.new('sun', 'SUN')
        l.energy, l.angle = e, 0.02
        o = bpy.data.objects.new('sun', l)
        o.rotation_euler = rot
        s.collection.objects.link(o)


K.clear_scene()
arm, mesh = K.aircraft(0)
studio()
s = bpy.context.scene
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
s.collection.objects.link(cam)
s.camera = cam
cam.data.clip_end = 1000
os.makedirs(out, exist_ok=True)
for n, (p, t, scale, lens, boom, gear, size) in VIEWS.items():
    if want and n not in want:
        continue
    cam.location = p
    d = Vector(t) - Vector(p)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if n in ('top', 'bottom'):
        cam.rotation_euler = (0, 0, math.radians(-90)) if n == 'top' else (math.pi, 0, math.radians(-90))
    cam.data.type = 'ORTHO' if scale else 'PERSP'
    if scale:
        cam.data.ortho_scale = scale
    else:
        cam.data.lens = lens
    K.set_boom(arm, *boom)
    K.gear(arm, gear)
    s.render.resolution_x, s.render.resolution_y = size
    s.render.filepath = os.path.join(out, n + '.jpg')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', n)
