"""demo reach: bed, stand-in stones, water, spray, film sky and sun, cameras.   python demo.py build out.blend | render <blend> cam frame W spp out.png"""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys, bpy, math, numpy as np, time, addon_utils; HERE = ROOT_+'/assets/river'; sys.path[:0] = [HERE, ROOT_]
import terrain3 as T, scene as S, river as R, grid as G, importlib; from mathutils import Vector, Matrix
S0, S1 = 4725., 4985.
def level(d, s): return np.interp(s, d['level_s'], d['level'])
def bed_material():
    m = bpy.data.materials.new('Demo_Bed'); n = R.NT(m.node_tree); P = n('ShaderNodeNewGeometry').outputs['Position']; wet = n.attr('wet')
    w = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 2.2, 'Detail': 2.}).outputs[1]; q = n.v('ADD', P, n.v('SCALE', w, scale=.18)); hs = []; cols = []
    for sc, amp in ((3.2, .10), (7.5, .045), (19., .016)):
        v = n('ShaderNodeTexVoronoi', {'Vector': q, 'Scale': sc, 'Randomness': 1.}, feature='F1'); e = n('ShaderNodeTexVoronoi', {'Vector': q, 'Scale': sc, 'Randomness': 1.}, feature='DISTANCE_TO_EDGE').outputs[0]
        r = n('ShaderNodeSeparateColor', {0: v.outputs['Color']}); hs.append((n.mul(n.ss(e, 0., .35), amp), r.outputs[0], r.outputs[1], n.ss(e, 0., .10)))
    pick = n.ss(hs[0][1], .50, .54); pick2 = n.ss(hs[1][1], .35, .4); h = n.add(n.mul(hs[0][0], pick), n.mul(hs[1][0], n.sub(1., pick), pick2), n.mul(hs[2][0], n.sub(1., n.mul(pick, .8))))
    tone = n.add(n.mul(hs[0][2], pick), n.mul(hs[1][2], n.sub(1., pick))); gap = n.add(n.mul(hs[0][3], pick), n.mul(hs[1][3], n.sub(1., pick)))
    rp = n('ShaderNodeValToRGB', {0: tone}); e = rp.color_ramp.elements; e[0].color = (.085, .080, .072, 1); e[1].color = (.40, .375, .33, 1)
    for p, c in ((.3, (.19, .175, .15, 1)), (.55, (.27, .25, .215, 1)), (.75, (.22, .165, .125, 1))): e.new(p).color = c
    wf = n.ss(wet, -.02, .22, 1., 0.); dark = n.mul(n.add(.35, n.mul(gap, .65)), n.sub(1., n.mul(wf, .52))); col = n.v('SCALE', rp.outputs[0], scale=dark)
    n('ShaderNodeOutputMaterial', {0: n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': n.sub(.9, n.mul(wf, .55)), 'Normal': n('ShaderNodeBump', {'Height': h, 'Strength': 1., 'Distance': 1.}).outputs[0]}).outputs[0]}); return m
def rock_material():
    m = bpy.data.materials.new('Demo_Rock'); n = R.NT(m.node_tree); P = n('ShaderNodeNewGeometry').outputs['Position']; wet = n.attr('wet'); tone = n.attr('tone'); a = n.noise(P, 1.3, 8., .65); b = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 6., 'Detail': 9., 'Roughness': .7}).outputs[0]
    rp = n('ShaderNodeValToRGB', {0: n.add(n.mul(tone, .6), n.mul(b, .4))}); e = rp.color_ramp.elements; e[0].color = (.10, .095, .088, 1); e[1].color = (.42, .40, .36, 1); e.new(.5).color = (.23, .215, .19, 1)
    wf = n.ss(n.add(wet, n.mul(n.sub(b, .5), .25)), .02, .25, 1., 0.); col = n.v('SCALE', rp.outputs[0], scale=n.sub(1., n.mul(wf, .60)))
    n('ShaderNodeOutputMaterial', {0: n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': n.sub(.88, n.mul(wf, .60)), 'Normal': n('ShaderNodeBump', {'Height': b, 'Strength': .8, 'Distance': .10}).outputs[0]}).outputs[0]}); return m
def ico(k):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=k, radius=1); o = bpy.context.object; me = o.data; v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); f = np.empty(len(me.polygons)*3, np.int32); me.polygons.foreach_get('vertices', f); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return v.reshape(-1, 3), f.reshape(-1, 3)
def stones(k, seeds=8):
    v, f = ico(k); out = []
    for i in range(seeds):
        r = np.random.default_rng(i+40); q = v.copy()
        for _ in range(7):       # planes cut facets, then a soft wobble
            d = r.normal(size=3); d /= np.linalg.norm(d); c = r.uniform(.62, .88); t = q@d; q -= np.outer(np.maximum(t-c, 0)*.82, d)
        q *= 1+.10*S.perlin(q[:, 0]*1.7+i*9, q[:, 1]*1.7+q[:, 2]*2.3)[:, None]+.035*S.perlin(q[:, 0]*5+i, q[:, 1]*5+q[:, 2]*6)[:, None]; q *= np.array([1.18, .95, .78]); out.append(q)
    return out, f
def scatter(name, d, s, n, r, z, rot, kind, k, mat, col, sink=.12):
    st, f = stones(k); V, F, W, Tn = [], [], [], []; b = 0; x, y, _, _ = T.frame(s, T.centre(s)+n); lv = T.floor(x, y)+level(d, s); g = np.random.default_rng(1); tn = g.random(len(s))
    for i in range(len(s)):
        c, q = math.cos(rot[i]), math.sin(rot[i]); v = st[kind[i]%8]*r[i]*1.12; v = np.c_[v[:, 0]*c-v[:, 1]*q+x[i], v[:, 0]*q+v[:, 1]*c+y[i], v[:, 2]+z[i]+sink*r[i]]; V.append(v); F.append(f+b); b += len(v); W.append(v[:, 2]-lv[i]); Tn.append(np.full(len(v), tn[i]))
    return R._mesh(name, np.concatenate(V), np.concatenate(F), dict(wet=np.concatenate(W), tone=np.concatenate(Tn)), mat, col)
def build(npz=None, spacing=.3, s0=S0, s1=S1, spray=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene; d = R.data(npz)
    cb, cr, cw, cx = [R._col(c) for c in ('River_Demo_Bed', 'River_Demo_Rocks', 'River_Reach', 'River_Demo_Backdrop')]; bm, rm = bed_material(), rock_material()
    def strip(name, a0, a1, ds, nn, col, mat, dz=0.):
        s = np.arange(a0, a1+.01, ds); SS, NN = np.meshgrid(s, nn, indexing='ij'); x, y, _, _ = T.frame(SS, T.centre(SS)+NN); w = T.halfwidth(SS); z = np.where(np.abs(NN) < w+4, T.floor(x, y)+T.bed(SS, NN), T.height(x, y, (T.centre(SS)+NN, SS))); lv = T.floor(x, y)+np.interp(s, d['level_s'], d['level'])[:, None]; z = z+dz
        return R._mesh(name, np.stack([x, y, z], -1).reshape(-1, 3), R.grid_tris(len(s), len(nn)), dict(wet=(z-lv).ravel()), mat, col)
    strip('Demo_Bed', s0-6, s1+6, .4, np.arange(-52, 52.1, .4), cb, bm); g = np.r_[-np.geomspace(700, 47., 90), np.linspace(-44, 44, 23), np.geomspace(47., 700, 90)]
    bank = S.mat('Demo_Slope', (.060, .070, .034), .95, bump=(.35, 1., 2.)); strip('Demo_Backdrop_up', s0-1100, s0+6, 7, g, cx, bank, -.6); strip('Demo_Backdrop_down', s1-6, s1+1600, 7, g, cx, bank, -.6)
    for q, gg in ((0, g[g <= -47]), (1, g[g >= 47])): strip('Demo_Backdrop_side%d' % q, s0-14, s1+14, 3, gg, cx, bank, -.05)
    b = T.boulders(); m = (b['s'] > s0-5) & (b['s'] < s1+5); big = m & (b['r'] > .9); sm = m & ~big; scatter('Demo_Boulders', d, *[b[k][big] for k in ('s', 'n', 'r', 'z', 'rot', 'kind')], 5, rm, cr); scatter('Demo_Stones', d, *[b[k][sm] for k in ('s', 'n', 'r', 'z', 'rot', 'kind')], 4, rm, cr)
    r_ = np.random.default_rng(9); N = 9000; s = r_.uniform(s0, s1, N); n = r_.uniform(-1.25, 1.25, N)*T.halfwidth(s); keep = r_.random(N) < np.clip(.45+1.4*S.fbm(s, n, 1/11., 2), .05, 1); s, n = s[keep], n[keep]; x, y, _, _ = T.frame(s, T.centre(s)+n); z = T.floor(x, y)+T.bed(s, n); r = np.clip(.10*(1-r_.random(len(s)))**(-1/2.6), .10, .42)
    scatter('Demo_Cobbles', d, s, n, r, z, r_.uniform(0, 6.28, len(s)), r_.integers(0, 8, len(s)), 2, rm, cr, .05)
    R.build_reach(s0, s1, 'River_Reach', spacing, npz)
    if spray and hasattr(R, 'build_spray'): R.build_spray(s0, s1, npz=npz)
    S.build_world(); sc.frame_start, sc.frame_end = 1, 120; sc.render.fps = 24; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = 32; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.diffuse_bounces = 2; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 12; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    cams(d, s0, s1); return sc
def finish_file():
    info = dict(River_Reach='Mountain river, simulated reach s 4725-4985, animated flow (frame/24 s)', River_Demo_Bed='Stand-in cobble bed and banks for the demo reach', River_Demo_Rocks='Stand-in boulders and cobbles for the demo reach', River_Spray='Droplets thrown up at the strongest whitewater, animated')
    for k, t in info.items():
        c = bpy.data.collections.get(k)
        if c: c.asset_mark(); c.asset_data.description = t
    m = bpy.data.materials['River_Water']; m.use_fake_user = True; m.asset_mark(); m.asset_data.description = 'Flowing river water; needs the vertex attributes written by river.py'; bpy.context.scene.frame_set(1); bpy.ops.file.pack_all()
def cams(d, s0, s1, extra=()):
    P = lambda s, n, up: Vector((lambda x, y: (float(x), float(y), float(T.floor(x, y)+level(d, s)+up)))(*T.frame(s, T.centre(s)+n)[:2])); q = s0-4725
    V = dict(low=(P(4912+q, 4, 1.2), P(4872+q, 0, -.3), 28), along=(P(4822+q, -8, 1.5), P(4870+q, 2, -.6), 28), high=(P(4945+q, 24, 40), P(4868+q, -2, 0), 30), down=(P(4860+q, 0, 230), P(4860+q, 0, 0), 38), down2=(P(4872+q, 0, 60), P(4872+q, 0, 0), 40), chute=(P(4922+q, 0, 60), P(4922+q, 0, 0), 40), jet=(P(4735+q, 6, 26), P(4870+q, 0, 0), 24), pool=(P(4775+q, -8, 2.2), P(4745+q, 6, -.6), 30))
    for k, (p, t, l) in V.items():
        cd = bpy.data.cameras.new('Cam '+k); cd.lens = l; cd.clip_end = 5000; o = bpy.data.objects.new('Cam '+k, cd); bpy.context.scene.collection.objects.link(o); up = Vector((0, 1, 0)) if k[:4] == 'down' or k == 'chute' else Vector((0, 0, 1)); z = (p-t).normalized(); x = up.cross(z).normalized(); y = z.cross(x); o.matrix_world = Matrix((x, y, z)).transposed().to_4x4(); o.location = p
    bpy.context.scene.camera = bpy.data.objects['Cam low']
def render(cam, frame, W, spp, out, asp=.5625):
    sc = bpy.context.scene; sc.camera = bpy.data.objects['Cam '+cam]; sc.frame_set(int(frame)); sc.render.resolution_x = int(W); sc.render.resolution_y = int(int(W)*asp); sc.render.resolution_percentage = 100; sc.cycles.samples = int(spp); sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.render.filepath = out; t = time.time(); bpy.ops.render.render(write_still=True); print(cam, frame, 'render', round(time.time()-t, 1), 's', flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'build': sc = build(sys.argv[3] if len(sys.argv) > 3 else None); print({o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}); finish_file(); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2], compress=True)
    else:
        bpy.ops.wm.open_mainfile(filepath=sys.argv[2]); addon_utils.enable('cycles')
        for j in sys.argv[3].split(';'): cam, fr, W, spp, out = j.split(','); render(cam, fr, W, spp, out)
