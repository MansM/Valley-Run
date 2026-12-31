"""Builds 'Fighter pilot.blend'. python pilot.py [--fresh] [--views a,b,c --width 700 --spp 16 --out name] [--save]"""
import sys, os, pickle, subprocess, argparse, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); A_ = argparse.ArgumentParser(); [A_.add_argument('--'+k, action='store_true') for k in ('fresh', 'save')]; A_.add_argument('--views', default=''); A_.add_argument('--width', type=int, default=700); A_.add_argument('--spp', type=int, default=16); A_.add_argument('--cols', type=int, default=2); A_.add_argument('--out', default='p'); A_.add_argument('--turn', default=''); A_.add_argument('--exp', type=float, default=0.); a = A_.parse_args()
CA = HERE+'/cache/'
if a.fresh or not all(os.path.exists(CA+f) for f in ('suit.npz', 'hands.pkl', 'head.pkl', 'gear.pkl', 'gsuit.npz')):
    for s in ('tex', 'body', 'suit', 'hands', 'head', 'build1'): subprocess.check_call([sys.executable, HERE+'/'+s+'.py'])
import bpy, numpy as np; from look import *; from sdf import *; import mats, gear, tex, body, arms; from mathutils import Vector, Matrix, Euler
HEAD_C = Vector((0, 2.47, .885)); PIV = Vector((0, 2.488, .715))
def make(name, v, F, mat, col, uv=None, atlas=None, sharp=None, attrs=None):
    v = np.asarray(v, np.float32); F = np.asarray(F, np.int32); me = bpy.data.meshes.new(name); tri = F.shape[1] == 4 and (F[:, 2] == F[:, 3]).any(); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    if tri: k = np.where(F[:, 2] == F[:, 3], 3, 4); mask = np.ones(F.shape, bool); mask[:, 3] = k == 4; li = F[mask]; st = np.r_[0, np.cumsum(k)[:-1]]
    else: li = F.ravel(); st = np.arange(len(F))*F.shape[1]; mask = np.ones(F.shape, bool)
    me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', st.astype(np.int32)); me.update(calc_edges=True); me.shade_smooth()
    for n, u in (('UV', uv), ('Atlas', atlas)):
        if u is not None: me.uv_layers.new(name=n).data.foreach_set('uv', np.asarray(u, np.float32).reshape(-1, 2)[mask.ravel()].ravel())
    for n, q in (attrs or {}).items(): me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(q, np.float32))
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    me.materials.append(mat); o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def join(P):
    """merge parts of one material and group into arrays (all as quads, triangles repeat the last corner)"""
    k = 0; V, F, U, X, W = [], [], [], [], []; at = any('atlas' in p for p in P); names = sorted({n for p in P for n in p['attrs']}); AT = {n: [] for n in names}
    for p in P:
        f = p['F']; n = len(f); q = f if f.shape[1] == 4 else np.c_[f, f[:, 2]]; u = p['uv'] if p['uv'] is not None else np.zeros((f.size, 2)); u = u.reshape(n, f.shape[1], 2); u = u if f.shape[1] == 4 else np.concatenate([u, u[:, 2:]], 1); x = p.get('atlas'); x = np.zeros((n, 4, 2)) if x is None else np.asarray(x).reshape(n, f.shape[1], 2); x = x if x.shape[1] == 4 else np.concatenate([x, x[:, 2:]], 1); V.append(p['v']); F.append(q+k); U.append(u); X.append(x); W.append(np.ones(len(p['v'])) if p['w'] is None else p['w']); [AT[m].append(np.asarray(p['attrs'].get(m, np.full(len(p['v']), .5)))) for m in names]; k += len(p['v'])
    return np.vstack(V), np.vstack(F), np.concatenate(U).reshape(-1, 2), np.concatenate(X).reshape(-1, 2) if at else None, np.concatenate(W), {m: np.concatenate(AT[m]) for m in names}
def uncover(v, F, r, v0):
    """drop flight-suit faces that lie well under the g-suit"""
    from scipy.spatial import cKDTree
    G = np.load(CA+'gsuit.npz'); g, H = G['v0'], G['F']; b = np.concatenate(loops(H)); d = cKDTree(g).query(v0)[0]; e = cKDTree(g[b]).query(v0)[0]; hid = (d < .013) & (e > .026); k = ~hid[F].all(1); u, i = np.unique(F[k], return_inverse=True); return v[u], i.reshape(-1, 3).astype(np.int32), r[u], v0[u]
def build(col):
    M = mats.full(HERE+'/tex/'); root = bpy.data.objects.new('Pilot_Root', None); root.empty_display_type = 'PLAIN_AXES'; root.empty_display_size = .3; col.objects.link(root); hd = bpy.data.objects.new('Pilot_Head', None); hd.empty_display_type = 'SPHERE'; hd.empty_display_size = .17; hd.location = PIV; hd.parent = root; hd.rotation_mode = 'XYZ'; hd.lock_location = (True,)*3; col.objects.link(hd); hd['use'] = 'Rotate to look around: X nod, Y tilt, Z turn. Keep within 15 degrees.'
    # flight suit and g-suit
    S = np.load(CA+'suit.npz'); v, F, r, v0 = S['v'], S['F'], S['r'], S['v0']; v, F, r, v0 = uncover(v, F, r, v0); suit = v.astype(float), F, r; uv, at = gear.recoord(v0, F, r); cav = gear.cavity(v, F); n0 = len(F); v2, F2 = gear.hem(v, F, .0016); e = np.zeros(((len(F2)-n0)*3, 2)); add_ = len(v2)-len(v); objs = [make('Flight suit', v2, F2, M['suit'], col, np.vstack([uv, e]), np.vstack([at, e]), None, {'cav': np.r_[cav, np.full(add_, .35)]})]
    G = np.load(CA+'gsuit.npz'); v, F, r, v0 = G['v'], G['F'], G['r'], G['v0']; uv, at = gear.recoord(v0, F, r); cav = gear.cavity(v, F, 10, 150.); n0 = len(F); v2, F2 = gear.hem(v, F, .0030); e = np.zeros(((len(F2)-n0)*3, 2)); objs.append(make('G-suit', v2, F2, M['gsuit'], col, np.vstack([uv, e]), np.vstack([at, e]), None, {'cav': np.r_[cav, np.full(len(v2)-len(v), .35)]}))
    H = pickle.load(open(CA+'hands.pkl', 'rb')); cuffs = {}
    for k, n in ((1, 'Right hand'), (-1, 'Left hand')): h = H[k]; v2, F2 = gear.hem(h['v'], h['F'], .0014); q = len(v2)-len(h['v']); objs.append(make(n, v2, F2, M['glove'], col, None, None, None, {'palm': np.r_[h['palm'], np.full(q, -.5)], 'cav': np.r_[gear.cavity(h['v'], h['F'], 8, 420.), np.full(q, .4)]})); cuffs[objs[-1]] = k, np.einsum('ij,j->i', v2-body.WR[k], arms.unit(body.EL[k]-body.WR[k]))
    P = pickle.load(open(CA+'head.pkl', 'rb'))+pickle.load(open(CA+'gear.pkl', 'rb')); grp = {}
    solo = {'Helmet shell', 'Visor housing', 'Visor lens', 'Edge roll', 'Facepiece', 'Mask shell', 'Life preserver', 'Oxygen hose', 'Comms cord', 'Neck', 'Boot', 'Name tape', 'Shoulder patch', 'Suit collar', 'Liner'}
    for p in P: key = (p['name'] if p['name'] in solo else M[p['mat']].name.replace('Pilot ', '').capitalize()+(' (head)' if p['group'] == 'head' else ' (hose)' if p['group'] == 'hose' else ''), p['mat'], p['group'], p['sharp'] or 0); grp.setdefault(key, []).append(p)
    for (nm, mt, g, sh), L in grp.items():
        v, F, uv, at, w, ats = join(L); o = make(nm, v, F, M[mt], col, uv, at, sh or None, ats)
        if g == 'head': o.location = HEAD_C-PIV; o.parent = hd
        else:
            objs.append(o)
            if g == 'hose':
                vg = o.vertex_groups.new(name='Follow head'); qz = np.round(np.clip(w, 0, 1)*200).astype(int)
                for z in np.unique(qz):
                    if z: vg.add(np.where(qz == z)[0].tolist(), z/200, 'REPLACE')
                m = o.modifiers.new('Follow head', 'HOOK'); m.object = hd; m.vertex_group = 'Follow head'; m.falloff_type = 'NONE'; m.strength = 1.; m.matrix_inverse = Matrix.Translation(-PIV)
        for nk, dl in ((q for p in L for q in p.get('keys', {}).items())): o.shape_key_add(name='Basis', from_mix=False); k = o.shape_key_add(name=nk, from_mix=False); k.data.foreach_set('co', (v+dl).astype(np.float32).ravel()); k.value = 0.
    for o in objs: o.parent = root
    arms.install(objs, *suit, cuffs)
    return root, hd
if __name__ == '__main__':
    sc = scene(); col = bpy.data.collections.new('F16_Pilot'); sc.collection.children.link(col); root, hd = build(col); bpy.context.view_layer.update()
    tris = sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in col.objects if o.type == 'MESH'); print('TRIS', tris, 'objects', len(col.objects)); V.update(ha=((.02, 2.98, .55), (.29, 2.77, .40), 60), hb=((.56, 2.98, .60), (.30, 2.75, .40), 55), hd=((.0, 2.95, .55), (-.29, 2.74, .40), 60), chest=((.10, 3.15, .72), (0, 2.65, .60), 38), legs=((.55, 3.35, .85), (.05, 3.0, .28), 38), sh=((.55, 2.75, .85), (.17, 2.55, .60), 45), boots=((.55, 3.2, .25), (.05, 3.6, -.02), 45))
    if a.turn: hd.rotation_euler = [math.radians(float(q)) for q in a.turn.split(',')]
    st = bpy.data.collections.new('Studio'); sc.collection.children.link(st)
    for g, c, l in ((1, (.295, 2.80, .395), 6), (-1, (-.295, 2.76, .4), 10)): bpy.ops.mesh.primitive_cylinder_add(radius=.0225, depth=.12, location=c, rotation=(math.radians(-l), 0, 0)); o = bpy.context.object; o.name = 'Stand-in grip'; o.data.materials.append(bpy.data.materials['Pilot rubber']); [k.objects.unlink(o) for k in o.users_collection]; st.objects.link(o)
    if a.save:
        for o in list(sc.collection.objects): sc.collection.objects.unlink(o); st.objects.link(o)
        for k in ('full', 'face', 'osh', 'panel', 'ha', 'back'): o = cam(sc, k); sc.collection.objects.unlink(o); st.objects.link(o)
        sc.camera = bpy.data.objects['View full']; sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = 1920, 1080, 128; col.asset_mark(); col.asset_data.description = 'Seated F-16 pilot: HGU-55/P-type helmet, MBU-20/P-type mask, simulated flight suit, harness, g-suit, gloves. Turn the empty Pilot_Head (within 15 degrees) to move helmet, visor, mask and hose.'; col.asset_data.author = 'Valley run'; [col.asset_data.tags.new(t) for t in ('pilot', 'F-16', 'character')]
        bpy.ops.file.pack_all(); bpy.ops.outliner.orphans_purge(do_recursive=True); p = HERE+'/Fighter pilot.blend'; bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print('SAVED', os.path.getsize(p)//1024, 'KB')
    if a.views: ks = a.views.split(','); shoot(sc, ks, a.width, a.spp, exp=a.exp, pre=a.out+'_'); sheet(ks, CA+a.out+'.png', a.cols, a.out+'_')
