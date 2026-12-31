import os as _os; _H = _os.path.dirname(_os.path.abspath(__file__)); ROOT_ = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_H))), 'film')
import sys, bpy, math, addon_utils, numpy as np; sys.path.insert(0, ROOT_)
from mathutils import Vector, Matrix
V = dict(face=((.10, 3.07, .855), (0, 2.5, .82), 25), osh=((.245, 2.285, 1.035), (0, 3.30, .62), 17), panel=((0, 3.12, .44), (0, 2.52, .60), 16), full=((1.35, 4.15, 1.15), (0, 2.95, .40), 45), side=((3.0, 2.9, .55), (0, 2.95, .42), 60), left=((-1.5, 3.5, 1.2), (0, 2.75, .5), 50), back=((.9, 1.5, 1.3), (0, 2.6, .6), 50), top=((0, 2.7, 3.2), (0, 2.75, .4), 60), rh=((.02, 3.14, .62), (.28, 2.74, .40), 45), lh=((-.02, 3.10, .60), (-.28, 2.70, .40), 45), rh2=((.62, 3.05, .62), (.29, 2.76, .40), 50), head34=((.42, 2.98, .98), (0, 2.49, .86), 48), headside=((.95, 2.52, .90), (0, 2.49, .87), 58), headback=((-.45, 1.95, 1.1), (0, 2.47, .87), 45), mask=((.18, 2.98, .76), (0, 2.58, .78), 55))
def look(p, t): p, t = Vector(p), Vector(t); d = (p-t).normalized(); x = Vector((0, 0, 1)).cross(d).normalized(); y = d.cross(x); return Matrix((x, y, d)).transposed().to_4x4().copy() if False else Matrix.Translation(p) @ Matrix((x, y, d)).transposed().to_4x4()
def scene(strength=1.):
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); return setup(strength)
def setup(strength=1.):
    sc = bpy.context.scene; w = bpy.data.worlds.new('Studio'); sc.world = w; t = w.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
    tc, sp, rp, bg, ou = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeValToRGB'), N('ShaderNodeBackground'), N('ShaderNodeOutputWorld'); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; L(tc.outputs['Generated'], sp.inputs[0]); L(sp.outputs[2], mr.inputs[0]); L(mr.outputs[0], rp.inputs[0]); L(rp.outputs[0], bg.inputs[0]); L(bg.outputs[0], ou.inputs[0]); bg.inputs[1].default_value = .9*strength
    e = rp.color_ramp.elements; e[0].position = .0; e[0].color = (.06, .055, .05, 1); e[1].position = 1; e[1].color = (.30, .45, .75, 1)
    for p, c in ((.44, (.10, .10, .085, 1)), (.497, (.16, .15, .12, 1)), (.51, (.80, .80, .80, 1)), (.62, (.58, .70, .90, 1))): q = e.new(p); q.color = c
    l = bpy.data.lights.new('Key', 'SUN'); l.energy = 3.6*strength; l.angle = .02; l.color = (1, .93, .84); o = bpy.data.objects.new('Key', l); sc.collection.objects.link(o); o.rotation_euler = Vector((.42, .55, .62)).to_track_quat('Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.sample_clamp_indirect = 4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; return sc
def cam(sc, k, v=None):
    p, t, l = v or V[k]; cd = bpy.data.cameras.new('View '+k); cd.lens = l; cd.clip_start = .01; o = bpy.data.objects.new('View '+k, cd); sc.collection.objects.link(o); o.matrix_world = look(p, t); return o
def shoot(sc, ks, W=700, spp=16, asp=.5625, pre='', exp=0.):
    for k in ks: sc.camera = cam(sc, k); sc.render.resolution_x = W; sc.render.resolution_y = int(W*asp); sc.cycles.samples = spp; sc.view_settings.exposure = exp; sc.render.filepath = f'{_H}/cache/{pre}{k}.png'; bpy.ops.render.render(write_still=True)
def clay(name, v, F, col=(.35, .36, .33), rough=.75):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F))*F.shape[1]); me.update(calc_edges=True); me.shade_smooth(); me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def sheet(ks, out, cols=2, pre=''):
    from PIL import Image
    I = [Image.open(f'{_H}/cache/{pre}{k}.png').convert('RGB') for k in ks]; w, h = I[0].size; r = -(-len(I)//cols); S = Image.new('RGB', (w*cols, h*r))
    for i, m in enumerate(I): S.paste(m.resize((w, h)), (i % cols*w, i//cols*h))
    S.save(out)
