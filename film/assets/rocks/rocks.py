"""Builds 'River rocks.blend'. Stages (each caches its result):
  shapes.py            eight boulders -> cache/raw_*.npz        stones.py   small stone library -> cache/lib.npz
  textures.py a,b,..   seamless grounds -> tex/                 patches.py  rigid-body cobble patches -> cache/patches.npz
  rocks.py build       everything into 'River rocks.blend'      rocks.py all   the lot
  rocks.py view NAME W SPP   test renders into wip/"""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys, os, subprocess, math, time, json; H = ROOT_+'/assets/rocks'; sys.path[:0] = [ROOT_, H]
import numpy as np
DROP = .62                                       # the demo bank is shown at low water, this many metres under the film's river level
BLEND = H+'/River rocks.blend'
if __name__ == '__main__' and sys.argv[1:] == ['all']:
    for a in (['shapes.py'], ['stones.py'], ['textures.py', 'gravel_bar,riverbed,scree,cliff_rock,forest_floor'], ['patches.py'], ['rocks.py', 'build']): subprocess.check_call([sys.executable, H+'/'+a[0], *a[1:]])
    sys.exit()
import bpy, addon_utils, scene as S, terrain3 as T, rockmat as RM; from mathutils import Vector, Matrix
from scipy.spatial import cKDTree
NAMES = ['river-worn, near round', 'river-worn, long', 'river-worn, low and broad', 'river-worn, split and spalled', 'river-worn, blocky', 'angular block, stepped breaks', 'angular block, long and cracked', 'flat slab, layered edges']
LV = dict(hi=34000, mid=3000, lo=300)
def coll(name, desc=None, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    if desc: c.asset_mark(); c.asset_data.description = desc
    return c
def fattr(me, name, a): b = me.attributes.new(name, 'FLOAT', 'POINT'); b.data.foreach_set('value', np.asarray(a, np.float32))
def mesh(name, v, t, mat, smooth=True, attrs=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); t = np.asarray(t, np.int32); k = t.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(t.size); me.loops.foreach_set('vertex_index', t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start', np.arange(0, t.size, k, dtype=np.int32)); me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    if mat: me.materials.append(mat)
    for a, b in (attrs or {}).items(): fattr(me, a, b)
    return me
def boulders(MT, root):
    from stones import dec; info = {}; wetroot = coll('Rocks wet', parent=root); dry = coll('Rocks dry', parent=root)
    for i in range(8):
        d = np.load(f'{H}/cache/raw_{i}.npz'); v, t, n = d['v'], d['t'], d['n']; tr = cKDTree(v); cav = np.clip(.5-d['cav']/(.040 if i > 4 else .024), 0, 1); cav = np.maximum(cav, d['cr']); info[i] = {}
        for l, k in LV.items():
            v2, t2 = dec(v, t, k); dd, j = tr.query(v2, k=4 if l == 'hi' else 24); h = cav[j].mean(1)
            nm = f'Rock_{i}_{l}'; me = mesh(nm, v2, t2, MT['Rock_Dry'], attrs=dict(hollow=h))
            if l != 'hi': q = n[j].mean(1); q /= np.linalg.norm(q, axis=1, keepdims=True); me.normals_split_custom_set_from_vertices(q.tolist())
            for pre, par, mt in (('Rock', dry, None), ('RockWet', wetroot, MT['Rock_Wet'])):
                nm = f'{pre}_{i}_{l}'; o = bpy.data.objects.new(nm, me); c = coll(nm, f'Boulder {i} ({NAMES[i]}), {l} detail, {"wet foot, algae" if mt else "dry"}. Mean radius 1 m, origin at the centre of mass.', par); c.objects.link(o); o['rest_z'] = float(-v2[:, 2].min()); o['kind'] = i
                if mt: o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mt
            info[i][l] = len(t2)
    return info
def patches(MT, root):
    d = np.load(H+'/cache/patches.npz'); par = coll('Cobble patches', parent=root); info = {}
    for nm in ('Cobble_Patch_a', 'Cobble_Patch_b', 'Cobble_Patch_c'):
        for l in ('', '_lo'):
            g = lambda a: d[f'{nm}{l}|{a}']; t, v, st, ho = g('t'), g('v'), g('stone'), g('hollow'); n = nm+l
            if l: K = 7300; cut = np.flatnonzero(np.abs(np.diff(st[t[:, 0]])) > 1e-6)+1; cut = cut[cut <= K][-1] if len(t) > K else len(t); t = t[:cut]; m = t.max()+1; v, st, ho = v[:m], st[:m], ho[:m]
            nv = len(v); q = np.concatenate([g('sq')[:, [0, 1, 2]], g('sq')[:, [0, 2, 3]]])+nv; sv = g('sv').copy(); sv[:, 2] += .024*T.S.sstep(0, .30, g('sand')); V = np.concatenate([v, sv]); TT = np.concatenate([t, q]); z = np.zeros(len(g('sv'))); me = mesh(n, V, TT, MT['Cobble_Stone'], attrs=dict(stone=np.r_[st, z], hollow=np.r_[ho, z], sand=np.r_[np.zeros(nv), g('sand')])); me.materials.append(MT['Cobble_Bed']); me.polygons.foreach_set('material_index', np.r_[np.zeros(len(t), np.int32), np.ones(len(q), np.int32)]); me.update()
            o = bpy.data.objects.new(n, me); c = coll(n, 'Settled river cobbles with sand, about 4 x 4 m, ragged outline. Origin on the ground; flow runs along local Y.', par); c.objects.link(o); info[n] = len(TT)
    return info
def samples(GM, root):
    c = coll('Ground_samples', 'Five ground materials on 6 x 6 m planes', root)
    for i, (k, m) in enumerate((k, m) for k, m in GM.items() if not k[0].isupper()):
        me = mesh('Ground sample '+k, [(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)] if k != 'cliff_rock' else [(-3, 0, 0), (3, 0, 0), (3, 0, 6), (-3, 0, 6)], [(0, 1, 2, 3)], m, False); o = bpy.data.objects.new(me.name, me); c.objects.link(o); o.location = ((i-2)*7., 14., 0)
def hsample(k, x, y):
    """height map of a ground in metres, mean removed, at world x, y"""
    from PIL import Image; from scipy.ndimage import map_coordinates as mc; M = json.load(open(H+'/tex/meta.json'))[k]; a = np.asarray(Image.open(f'{H}/tex/{k}_hgt.png'), np.float32)[::-1]/65535.; n = len(a); L = M['tile_m']; return (mc(a, [(y/L % 1)*n-.5, (x/L % 1)*n-.5], order=1, mode='grid-wrap')-M['height_mean'])*M['height_range_m']
def bank(MT, root):
    """30 x 16 m of the inner bank at s = 5150, n = 6 to 22, in the film's own coordinates"""
    c = coll('Riverbed_sample', 'Demo: 30 x 16 m of rocky bank at s = 5150, n = 6 to 22, in valley coordinates', root); st = .05; s = np.arange(5135, 5165+st/2, st); n = np.arange(6, 22+st/2, st); SS, NN = np.meshgrid(s, n); x, y, _, _ = T.frame(SS, T.centre(SS)+NN); ground = lambda S_, N_, X_, Y_: T.floor(X_, Y_)+T.bed(S_, N_); z = ground(SS, NN, x, y); hw = z-T.floor(x, y)+DROP; f = 1-T.S.sstep(-.18, .05, hw)
    z = z+hsample('gravel_bar', x, y)*(1-f)*.9+hsample('riverbed', x, y)*f*.9; m, k = SS.shape; I = np.arange(m*k).reshape(m, k); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], 2).reshape(-1, 4); org = np.array([x.mean(), y.mean(), 0]); me = mesh('Bank ground', np.stack([x, y, z], 2).reshape(-1, 3)-org, q, MT['Ground_river_bank']); o = bpy.data.objects.new('Bank ground', me); o.location = org; c.objects.link(o)
    if me.polygons[0].normal.z < 0: me.flip_normals()
    r = np.random.default_rng(9); B = T.boulders(); J = np.flatnonzero((np.abs(B['s']-5150) < 15) & (B['n'] > 6) & (B['n'] < 22)); R = [(B['s'][j], B['n'][j], B['r'][j], B['rot'][j], int(B['kind'][j]), 0) for j in J]
    cl = [(5141., 19.0), (5147., 14.2), (5156.5, 17.6), (5159., 11.0), (5139., 10.5)]                                   # extra mid-size stones in loose clusters: the shared list has only one boulder on this stretch
    for a, (cs, cn) in enumerate(cl):
        for b in range(15):
            rr = float(np.clip(.13*(1-r.random())**(-1/1.7), .13, [1.05, .8, .9, .6, .55][a])); rr = [.95, .72, .85, .55, .5][a] if b == 0 else rr; d = 0 if b == 0 else r.gamma(2., .75)+rr*.6; an = r.uniform(0, 6.283); R.append((cs+math.cos(an)*d*1.5, cn+math.sin(an)*d, rr, r.uniform(0, 6.283), int(r.choice([0, 1, 2, 3, 4, 5, 6, 7], p=[.2, .16, .2, .13, .15, .06, .05, .05])), 1))
    for b in range(70): R.append((r.uniform(5135.3, 5164.7), r.uniform(6.3, 21.7), float(np.clip(.10*(1-r.random())**(-1/2.6), .10, .42)), r.uniform(0, 6.283), int(r.integers(0, 6)), 1))
    placed = []; R.sort(key=lambda q: -q[2])
    for (s0, n0, rad, rot, kd, ex) in R:
        if not (5135.2 < s0 < 5164.8 and 6.2 < n0 < 21.8): continue
        X, Y, _, _ = (float(v) for v in T.frame(s0, T.centre(s0)+n0))
        if any(math.hypot(X-a, Y-b) < .80*(rad+c_) for a, b, c_ in placed): continue
        placed.append((X, Y, rad)); Z = float(ground(s0, n0, X, Y)); lv = 'hi' if rad > .45 else 'mid'; src = bpy.data.objects[f'RockWet_{kd}_{lv}']; o = bpy.data.objects.new(f'Bank rock {len(placed):03d}', src.data); c.objects.link(o); o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = MT['Rock_Wet']; o.rotation_euler = (r.normal(0, .12), r.normal(0, .12), rot); o.scale = (rad,)*3; o.location = (X, Y, Z+src['rest_z']*rad-rad*r.uniform(.16, .42))
    for b, (s0, n0) in enumerate([(5137.4, 19.8), (5140.2, 18.2), (5143.2, 18.9), (5146., 16.9), (5148.6, 16.2), (5151.6, 15.4), (5154., 16.6), (5157., 15.2), (5159.8, 16.1), (5162.3, 14.6), (5153.4, 19.9), (5160.6, 19.8), (5137.6, 13.2), (5140.3, 12.2), (5143.4, 12.9), (5146.6, 11.2), (5150.4, 11.6), (5155.6, 10.6), (5160.6, 10.2), (5145., 8.2), (5152.8, 8.)]):
        k = 'Cobble_Patch_'+'abc'[b % 3]; X, Y, tx, ty = (float(v) for v in T.frame(s0, T.centre(s0)+n0)); e = .6; zz = lambda a, b_: float(np.ravel(ground(s0+a, n0+b_, *T.frame(s0+a, T.centre(s0+a)+n0+b_)[:2]))[0]); N = Vector((ty, -tx, 0))*(zz(0, -e)-zz(0, e))/(2*e)+Vector((tx, ty, 0))*(zz(-e, 0)-zz(e, 0))/(2*e)+Vector((0, 0, 1)); o = bpy.data.objects.new(f'Bank cobbles {b:02d}', bpy.data.objects[k].data); c.objects.link(o); qm = N.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4(); o.matrix_world = Matrix.Translation((X, Y, np.mean([zz(a_, b_) for a_ in (-1, 0, 1) for b_ in (-1, 0, 1)])-.005))@qm@Matrix.Rotation(math.atan2(-tx, ty)+r.choice([0, math.pi])+r.normal(0, .3), 4, 'Z')
    for o in c.objects: o['water_drop'] = DROP
    print('bank: ground tris', 2*len(q), 'rocks', len(placed), flush=True); return c
def studio():
    sc = bpy.context.scene; c = bpy.data.collections.new('Studio'); sc.collection.children.link(c); w = bpy.data.worlds.new('Studio sky'); sc.world = w; w.use_nodes = True; n = S.N(w); g = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]; rp = n('ShaderNodeValToRGB', {0: n.math('ADD', n.math('MULTIPLY', g, .5), .5)}); e = rp.color_ramp.elements; e[0].color = (.09, .085, .075, 1); e[0].position = .48; e[1].color = (.20, .33, .58, 1); e[1].position = .95; q = e.new(.52); q.color = (.62, .70, .80, 1)
    n('ShaderNodeOutputWorld', {0: n('ShaderNodeBackground', {0: rp.outputs[0], 1: .85}).outputs[0]}); L = bpy.data.lights.new('Low sun', 'SUN'); L.energy = 5.; L.angle = .0095; L.color = (1, .90, .76); o = bpy.data.objects.new('Low sun', L); c.objects.link(o); o.rotation_euler = S.SUN.to_track_quat('Z', 'Y').to_euler()
    def cam(nm, p, t, l=35, ortho=0):
        d = bpy.data.cameras.new(nm); d.lens = l; d.clip_start = .02; d.clip_end = 500; o = bpy.data.objects.new(nm, d); c.objects.link(o); v = Vector(t)-Vector(p); o.matrix_world = Matrix.Translation(p)@v.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        if ortho: d.type = 'ORTHO'; d.ortho_scale = ortho
        return o
    P = lambda s, n, h: (lambda x, y: (float(x), float(y), float(T.floor(x, y)+h)))(*T.frame(s, T.centre(s)+n)[:2])
    cam('Bank low', P(5135.5, 20.5, 1.45), P(5150, 14.2, -.45), 26); cam('Bank low 2', P(5163.5, 9.0, 1.0), P(5148, 17.5, -.2), 28); cam('Bank top', P(5150, 14, 20.), P(5150, 14.01, 0), 24); cam('Bank close', P(5142.4, 17.3, .75), P(5147.6, 17.0, -.25), 40)
    me = mesh('Studio floor', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], S.mat('Studio floor', (.20, .19, .175), .95), False); o = bpy.data.objects.new('Studio floor', me); c.objects.link(o); o.location.z = -.004
    s_ = np.linspace(5120, 5180, 13); a = T.frame(s_, T.centre(s_)-14.); b = T.frame(s_, T.centre(s_)+24.); v = [(float(p[0][i]), float(p[1][i]), float(T.floor(p[0][i], p[1][i])-DROP)) for i in range(13) for p in (a, b)]; wt = bpy.data.objects.new('Studio water', mesh('Studio water', v, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(12)], RM.water_mat(), False)); c.objects.link(wt)
    cam('Rocks', (0, -13.8, 3.9), (0, .6, .55), 44); cam('Rocks wet', (0, -22.8, 3.9), (0, -8.4, .55), 44); cam('Patches', (-1.4, -29., 2.4), (0, -22.2, .0), 32); cam('Patch top', (0, -22, 12), (0, -21.999, 0), 35, 14); cam('Grounds', (0, 14, 40), (0, 14.001, 0), 35, 36); cam('Ground low', (0, 9.6, 1.2), (0, 15, .0), 24); return c
def layout():
    """spread the contract objects out for viewing by means of instances in the studio only: the assets stay at the origin"""
    st = bpy.data.collections['Studio']; D = bpy.data
    def inst(cn, p, s=1., rz=0.): o = D.objects.new('Show '+cn, None); st.objects.link(o); o.instance_type = 'COLLECTION'; o.instance_collection = D.collections[cn]; o.location = p; o.scale = (s,)*3; o.rotation_euler.z = rz; o.empty_display_size = .1; return o
    for pre, y0 in (('Rock', 0), ('RockWet', -9.0)):
        for i in range(8): n = f'{pre}_{i}_hi'; z = D.objects[n]['rest_z']; inst(n, ((i % 4)*2.75-4.12, y0+(2.6 if i < 4 else 0), z-.06), 1., [.4, .2, 2.2, 3.5, 1., 5.0, .15, .35][i])
    for i, k in enumerate('abc'): inst('Cobble_Patch_'+k, ((i-1)*4.4, -22, 0), 1., 0)
def build():
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; root = bpy.data.collections.new('River rocks'); sc.collection.children.link(root)
    MT, RB, WL = RM.rock_mats(); GM = RM.ground_mats(WL); MT.update({k: m for k, m in GM.items() if k[0].isupper()}); info = boulders(MT, root); print(info, round(time.time()-t0, 1), flush=True); info.update(patches(MT, root)); samples(GM, root); bank(MT, root); studio(); layout()
    for m in bpy.data.materials: m.use_fake_user = True
    lc = bpy.context.view_layer.layer_collection.children['River rocks']                                               # the raw assets all sit at the origin: hidden here, shown through the studio's instances
    for n in ('Rocks dry', 'Rocks wet', 'Cobble patches'): lc.children[n].exclude = True
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = 64; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; c.sample_clamp_indirect = 4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.resolution_x, sc.render.resolution_y = 1400, 760; sc.camera = bpy.data.objects['Bank low']; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True); print('saved', round(os.path.getsize(BLEND)/1e6, 1), 'MB', round(time.time()-t0, 1), 's'); json.dump(info, open(H+'/cache/counts.json', 'w'), indent=1)
def view(names, W, spp, out='wip'):
    bpy.ops.wm.open_mainfile(filepath=BLEND); sc = bpy.context.scene; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; sc.cycles.samples = spp; sc.render.resolution_x = W
    for n in names: sc.camera = bpy.data.objects[n]; sc.render.resolution_y = int(W*{'Patch top': .36, 'Grounds': .24, 'Bank top': .62}.get(n, .52)); sc.render.filepath = f'{H}/{out}/{n.replace(" ", "_").lower()}.png'; t = time.time(); bpy.ops.render.render(write_still=True); print(n, round(time.time()-t, 1), 's', flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'build': build()
    if sys.argv[1] == 'view': view(sys.argv[2].split(','), int(sys.argv[3]), int(sys.argv[4]))
