"""Renders the demo flight.

In vehicles/kc135r, with the Python of .venv (the second step needs ffmpeg):
  python blender/render_flight.py -- [--shots A,B,C] [--test] [--size 1280x720]
  python -m kc135.composite export/flight export/kc135r_flight.mp4

Two passes per shot: the aircraft with a transparent background, and the soft sky and
cloud deck at half size. composite.py layers and encodes them. Frames that already
exist are skipped, so an interrupted render resumes. The aircraft stays at the
origin; the cloud deck streams past at 210 m/s."""
import argparse
import math
import os
import sys
import time
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kc_blender as K  # noqa: E402
from kc135 import clouds  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--out', default=os.path.join(K.REPO, 'export', 'flight'))
ap.add_argument('--shots', default='A,B,C')
ap.add_argument('--size', default='1280x720')
ap.add_argument('--samples', type=int, default=24)
ap.add_argument('--layers', default='sky,aircraft')
ap.add_argument('--test', action='store_true', help='three frames per shot only')
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
FPS, SPEED, DECK_Z, TILE = 30, 210.0, -1500.0, 12000.0
LENGTH = {'A': 120, 'B': 150, 'C': 105}

K.clear_scene()
S = bpy.context.scene
arm, mesh = K.aircraft(0)
K.gear(arm, False)


def image(name, arr, is_float):
    """arr: H x W x 3 linear, row 0 at the bottom."""
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=is_float)
    im.colorspace_settings.name = 'Non-Color' if is_float else 'sRGB'
    if not is_float:
        c = np.clip(arr, 0, 1)
        arr = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = arr
    im.pixels.foreach_set(px.ravel())
    im.update()
    return im


def world():
    w = bpy.data.worlds.new('Sky')
    S.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    out = n['World Output']
    n.remove(n['Background'])

    def env(name, pano, strength):
        # Blender reads longitude clockwise with +X in the centre column
        pano = np.roll(pano[:, ::-1], pano.shape[1] // 2, 1)[::-1]
        t, b = n.new('ShaderNodeTexEnvironment'), n.new('ShaderNodeBackground')
        t.image = image(name, pano, True)
        b.inputs[1].default_value = strength
        l.new(t.outputs[0], b.inputs[0])
        return b
    mix, path = n.new('ShaderNodeMixShader'), n.new('ShaderNodeLightPath')
    l.new(path.outputs['Is Camera Ray'], mix.inputs[0])
    l.new(env('light', clouds.sky(128, 64, True), 0.85).outputs[0], mix.inputs[1])
    l.new(env('sky', clouds.sky(), 1.0).outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    w.cycles.sampling_method, w.cycles.sample_map_resolution = 'MANUAL', 256
    sun = bpy.data.lights.new('Sun', 'SUN')
    sun.energy, sun.angle, sun.color = 3.9, 0.012, (1.0, 0.89, 0.74)
    o = bpy.data.objects.new('Sun', sun)
    o.rotation_euler = Vector(clouds.sun_dir().tolist()).to_track_quat('Z', 'Y').to_euler()
    S.collection.objects.link(o)


def deck():
    t0 = time.time()
    h, col = clouds.deck(4096, TILE)
    m = bpy.data.materials.new('CloudDeck')
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    tex = n.new('ShaderNodeTexImage')
    tex.image = image('deck', col * 0.80, False)
    # aerial perspective by distance from the camera
    cam = n.new('ShaderNodeCameraData')
    div = n.new('ShaderNodeMath'); div.operation = 'DIVIDE'; div.inputs[1].default_value = -15000.0
    ex = n.new('ShaderNodeMath'); ex.operation = 'EXPONENT'
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    em, out = n.new('ShaderNodeEmission'), n.new('ShaderNodeOutputMaterial')
    l.new(cam.outputs['View Distance'], div.inputs[0])
    l.new(div.outputs[0], ex.inputs[0])
    l.new(ex.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = (*clouds.HAZE.tolist(), 1)
    l.new(tex.outputs[0], mix.inputs[7])
    l.new(mix.outputs[2], em.inputs[0])
    l.new(em.outputs[0], out.inputs[0])
    N = 480
    k = np.linspace(0, 4096, N + 1).astype(int) % 4096
    z = h[np.ix_(k, k)]
    g = np.linspace(0, TILE, N + 1)
    X, Y = np.meshgrid(g, g)
    v = np.stack([X, Y, z], -1).reshape(-1, 3)
    i = np.arange(N * (N + 1)).reshape(N, N + 1)[:, :-1].ravel()
    f = np.stack([i, i + 1, i + N + 2, i + N + 1], 1)
    me = bpy.data.meshes.new('deck')
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4))
    me.polygons.foreach_set('loop_total', np.full(len(f), 4))
    uv = (v[f.ravel(), :2] / TILE).astype(np.float32)
    me.uv_layers.new(name='UV').data.foreach_set('uv', uv.ravel())
    me.update(calc_edges=True)
    me.materials.append(m)
    root = bpy.data.objects.new('DeckRoot', None)
    S.collection.objects.link(root)
    for ix in range(-4, 5):
        for iy in range(-4, 5):
            o = bpy.data.objects.new(f'deck{ix}{iy}', me)
            o.location = (ix * TILE, iy * TILE, 0)
            o.parent = root
            o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
            S.collection.objects.link(o)
    print('cloud deck built in %.0f s' % (time.time() - t0), flush=True)
    return root


ease = lambda t: t * t * (3 - 2 * t)
ramp = lambda t, a, b: ease(min(1, max(0, (t - a) / (b - a))))
lerp = lambda p, q, t: [x + (y - x) * t for x, y in zip(p, q)]


def shot(name, i):
    """Camera and aircraft state for frame i of a shot."""
    n = LENGTH[name]
    t, s = i / (n - 1), i / FPS
    att = [0.35 * math.sin(s * 0.9), 1.6 + 0.12 * math.sin(s * 0.7 + 1), 0.0]        # roll, pitch, yaw
    pos = [0, 0, 0.10 * math.sin(s * 0.8)]
    boom, pdl = (-11, 0, 0), None
    if name == 'A':                     # left front quarter, drifting aft along the wing
        q = ease(t) * 0.5 + t * 0.5
        eye, aim, lens = lerp((52, 40, 8.5), (24, 47, 4.5), q), lerp((1.5, 1, 0.8), (-3.0, 2, 0.8), q), 38
    elif name == 'B':                   # sliding into the receiver's position as the boom comes down
        q = ease(t)
        eye, aim, lens = lerp((-62, 25, -15), (-48, 7.5, -13.0), q), lerp((-14, 0, 0.6), (-14, 0.2, 2.6), q), 34 - 5 * q
        boom = (-11 + 41 * ramp(s, 0.2, 3.0), 1.2 * math.sin(s * 1.3) * ramp(s, 1, 3), 12.2 * ramp(s, 2.4, 4.4))
        pdl = s
    else:                               # high rear quarter, rolling into a left turn
        q = ease(t)
        eye, aim, lens = lerp((-44, 30, 21), (-14, 52, 24), q), lerp((-3, 1, 1), (-1, 3, -0.5), q), 34 - 5 * q
        att[0] = -24 * ramp(s, 0.3, 3.2)
    shake = [0.05 * math.sin(s * 5.1 + k) + 0.03 * math.sin(s * 9.7 + 2 * k) for k in range(3)]
    return [e + d for e, d in zip(eye, shake)], aim, lens, att, pos, boom, pdl


world()
root = deck()
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
cam.data.clip_start, cam.data.clip_end = 0.5, 200000
S.collection.objects.link(cam)
S.camera = cam
S.render.engine = 'CYCLES'
S.render.use_persistent_data = True
c = S.cycles
c.samples, c.use_denoising, c.use_adaptive_sampling = a.samples, False, True
c.adaptive_threshold, c.adaptive_min_samples = 0.03, 8
c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 3, 2, 2, 0
c.sample_clamp_indirect = 3.0
c.caustics_reflective = c.caustics_refractive = False
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = 0.0
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.compression = 15


def lamp(mat, v):
    m = bpy.data.materials.get(mat)
    if m:
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = v


W, H = map(int, a.size.split('x'))
SHOTS = a.shots.split(',')
for layer, name in [(l, n) for l in a.layers.split(',') for n in SHOTS]:
    fg = layer == 'aircraft'
    folder = os.path.abspath(os.path.join(a.out, f'{name}_{layer}'))
    os.makedirs(folder, exist_ok=True)
    mesh.hide_render = not fg
    for o in root.children:
        o.hide_render = fg
    S.render.film_transparent = fg
    S.render.image_settings.color_mode = 'RGBA' if fg else 'RGB'
    S.render.resolution_x, S.render.resolution_y = (W, H) if fg else (W // 2, H // 2)
    c.samples, c.use_adaptive_sampling = (a.samples, True) if fg else (4, False)
    n = LENGTH[name]
    base = {'A': 0, 'B': 900, 'C': 2300}[name]
    for i in ([0, n // 2, n - 1] if a.test else range(n)):
        path = os.path.join(folder, f'{i:04d}.png')
        if os.path.exists(path):
            continue
        t0 = time.time()
        eye, aim, lens, att, pos, boom, pdl = shot(name, i)
        arm.matrix_world = Matrix.Translation(pos) @ Matrix.Rotation(math.radians(att[2]), 4, 'Z') \
            @ Matrix.Rotation(math.radians(-att[1]), 4, 'Y') @ Matrix.Rotation(math.radians(att[0]), 4, 'X')
        K.set_boom(arm, *boom)
        K.pose(arm, 'ruddevator_l', 6 * math.sin(i * 0.11))
        K.pose(arm, 'ruddevator_r', 6 * math.sin(i * 0.13 + 1))
        roll = -6 if name == 'C' and 0.3 < i / FPS < 1.8 else 0
        K.pose(arm, 'aileron_ob_l', roll)
        K.pose(arm, 'aileron_ob_r', -roll)
        for e in (1, 2, 3, 4):
            K.pose(arm, f'fan_{e}', (i * 2.9 + e * 17) % 360)
        lamp('M_Light_Beacon', 14 if (i + 8) % 34 < 2 else 0.4)
        # director lights: full strip during the approach, centre lenses once in position
        for row, names in (('ELEV', K.spec.PDL_ELEV), ('TELE', K.spec.PDL_TELE)):
            for nm in names:
                lamp(f'M_PDL_{row}_{nm}', 2.2 if pdl is None or pdl < 4.5 or nm == 'CENTRE' else 0.03)
        root.location = (-(SPEED * i / FPS + base) - TILE / 2, -TILE / 2, DECK_Z)
        cam.location = eye
        cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        S.render.filepath = path[:-4] + '.part.png'          # rename when complete, so a stop leaves no half frame
        bpy.ops.render.render(write_still=True)
        os.replace(S.render.filepath, path)
        print(f'FRAME {layer} {name} {i + 1}/{n} {time.time() - t0:.1f}s', flush=True)
