"""Main scene, version 3: valley with real slope + assets appended from their own .blend files."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, numpy as np, time, addon_utils
from mathutils import Matrix, Vector
import scene as S, route as R, terrain3 as T
WIN = None    # (s0, s1): build only this stretch
def inwin(s, pad=0.): return np.ones(np.shape(s), bool) if WIN is None else (s > WIN[0]-pad) & (s < WIN[1]+pad)
from folders import F16; AS = os.path.dirname(os.path.abspath(__file__))+'/assets/'
FILES = dict(airframe=F16+'/airframe/F-16C Block 52 airframe.blend', cockpit=F16+'/cockpit/F-16 cockpit.blend', pilot=F16+'/pilot/Fighter pilot.blend', trees=AS+'trees/Valley trees.blend', rocks=AS+'rocks/River rocks.blend', river=AS+'river/River.blend')
TEX = AS+'rocks/tex/' if os.path.exists(AS+'rocks/tex/forest_floor_hgt.png') and not os.environ.get('PH') else os.path.dirname(os.path.abspath(__file__))+'/ph/'
BY, DECK, SB = S.BY, S.DECK, T.SB; X0 = float(S.cx(BY))

LAMPS = ()
# ------------------------------------------------------------------ appending
def append(path, names, link=True, parent=None):
    have = set(bpy.data.collections.keys())
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        miss = [n for n in names if n not in src.collections]; dst.collections = [n for n in names if n in src.collections]
    if miss: print('MISSING in', os.path.basename(path), miss, flush=True)
    out = {}
    for n, c in zip([n for n in names if n not in miss], dst.collections):
        out[n] = c
        if link: (parent or bpy.context.scene.collection).children.link(c)
    return out
def fold_haze(mat):
    """put the scene's distance haze between a material's surface shader and its output"""
    if mat.get('_haze') or not mat.node_tree: return
    t = mat.node_tree; outs = [n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output] or [n for n in t.nodes if n.type == 'OUTPUT_MATERIAL']
    if not outs or not outs[0].inputs[0].links: return
    src = outs[0].inputs[0].links[0].from_socket; dst = outs[0].inputs[0]
    if src.node.type == 'MIX_SHADER' and src.node.inputs[1].links and src.node.inputs[1].links[0].from_node.type == 'BSDF_TRANSPARENT' and src.node.inputs[2].links: dst = src.node.inputs[2]; src = dst.links[0].from_socket       # leaves cut out of see-through cards: haze only the leaf, or every clear layer adds a grey veil
    g = t.nodes.new('ShaderNodeGroup'); g.node_tree = haze_group(); t.links.new(src, g.inputs[0]); t.links.new(g.outputs[0], dst); mat['_haze'] = 1
def haze_group():
    g = bpy.data.node_groups.get('Valley haze')
    if g: return g
    g = bpy.data.node_groups.new('Valley haze', 'ShaderNodeTree'); g.interface.new_socket('Surface', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Surface', in_out='OUTPUT', socket_type='NodeSocketShader')
    class M: node_tree = g
    n = S.N(M); i = n('NodeGroupInput'); geo = n('ShaderNodeNewGeometry'); dot = n('ShaderNodeVectorMath', {0: geo.outputs['Incoming'], 1: tuple(-S.SUN)}, operation='DOT_PRODUCT').outputs['Value']
    gl = n.math('POWER', n.math('MAXIMUM', dot, 0.), 5.); p = n('ShaderNodeSeparateXYZ', {0: geo.outputs['Position']}); fl = n.math('MULTIPLY', n.math('SUBTRACT', BY, p.outputs[1]), T.K); z = n.math('MAXIMUM', n.math('SUBTRACT', p.outputs[2], fl), 0.)
    hf = n.math('ADD', .45, n.math('EXPONENT', n.math('MULTIPLY', z, -1/190.))); fac = n.math('SUBTRACT', 1., n.math('EXPONENT', n.math('MULTIPLY', n.math('MULTIPLY', n('ShaderNodeCameraData').outputs['View Distance'], hf), -1/S.HAZE_L)))
    fac = n.math('MULTIPLY', fac, n('ShaderNodeLightPath').outputs['Is Camera Ray']); col = n.mix(gl, (.42, .54, .70), (1.75, 1.22, .74)); em = n('ShaderNodeEmission', {'Color': col, 'Strength': .62})
    ms = n('ShaderNodeMixShader', {0: fac, 2: em.outputs[0]}); g.links.new(i.outputs[0], ms.inputs[1]); o = n('NodeGroupOutput'); g.links.new(ms.outputs[0], o.inputs[0]); return g

# ------------------------------------------------------------------ ground material: photographic-scale textures blended by slope, height and wetness
def ground_material():
    m = bpy.data.materials.new('Valley ground'); m.use_nodes = True; n = S.N(m); M = n.math; tx = TEX; geo = n('ShaderNodeNewGeometry'); P = geo.outputs['Position']; nz = M('ABSOLUTE', n('ShaderNodeSeparateXYZ', {0: geo.outputs['Normal']}).outputs[2])
    att = lambda a: n('ShaderNodeAttribute', attribute_name=a).outputs
    def tex(name, tile, box):
        v = n('ShaderNodeVectorMath', {0: P, 'Scale': 1/tile}, operation='SCALE').outputs[0]; o = []
        for suf in ('_col.jpg', '_rgh.jpg', '_hgt.png'):
            p = tx+name+suf; im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = 'sRGB' if 'col' in suf else 'Non-Color'
            o.append(n('ShaderNodeTexImage', {0: v}, image=im, projection='BOX' if box else 'FLAT', projection_blend=.25 if box else 0.).outputs[0])
        return o
    A = {k: tex(k, t, b) for k, t, b in (('gravel_bar', 6., False), ('riverbed', 6., False), ('scree', 8., True), ('cliff_rock', 12., True), ('forest_floor', 6., False))}
    # second, larger sample of the cliff so repeats never line up
    big = tex('cliff_rock', 47., True); nz1 = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .021, 'Detail': 6.}).outputs[0]; nz2 = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .11, 'Detail': 7., 'Roughness': .65}).outputs[0]
    w = att('Mask')[0]; sp = n('ShaderNodeSeparateColor', {0: w}); rock, bar, wet = sp.outputs[0], sp.outputs[1], sp.outputs[2]; tint = att('Col')[0]
    rng = lambda v, a, b: n('ShaderNodeMapRange', {0: v, 1: a, 2: b}).outputs[0]; edge = lambda f, k=.35: rng(M('ADD', f, M('MULTIPLY', M('SUBTRACT', nz2, .5), 1.4)), .5-k/2, .5+k/2)
    fr, fb, fw = edge(rock), edge(bar, .25), rng(wet, .3, .7); sc = edge(M('MULTIPLY', M('MULTIPLY', rock, M('SUBTRACT', 1., rock)), 3.4), .3)
    cr = n.mix(rng(nz1, .35, .65), A['cliff_rock'][0], big[0]); lay = lambda k: None
    def blend(i):
        c = A['cliff_rock'][i] if i else cr; x = n.mix(fr, A['forest_floor'][i], c); x = n.mix(sc, x, A['scree'][i]); x = n.mix(fb, x, A['gravel_bar'][i]); return n.mix(fw, x, A['riverbed'][i])
    col, rgh, hgt = blend(0), blend(1), blend(2); col = n.mix(1., col, tint, 'MULTIPLY'); var = n('ShaderNodeMapRange', {0: nz1, 1: .3, 2: .7, 3: .72, 4: 1.28}).outputs[0]; col = n('ShaderNodeVectorMath', {0: col, 'Scale': var}, operation='SCALE').outputs[0]
    damp = att('Damp')[2]; col = n('ShaderNodeVectorMath', {0: col, 'Scale': M('SUBTRACT', 1., M('MULTIPLY', damp, .34))}, operation='SCALE').outputs[0]; rg = M('MAXIMUM', M('SUBTRACT', n('ShaderNodeSeparateColor', {0: rgh}).outputs[0], M('MULTIPLY', damp, .5)), .12)
    H = M('ADD', M('MULTIPLY', n('ShaderNodeSeparateColor', {0: hgt}).outputs[0], .35), M('MULTIPLY', M('MULTIPLY', n('ShaderNodeSeparateColor', {0: big[2]}).outputs[0], fr), 2.2)); H = M('ADD', H, M('MULTIPLY', M('MULTIPLY', nz2, fr), 3.))
    S.finish(n, n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rg, 'Specular IOR Level': .3, 'Normal': n('ShaderNodeBump', {'Strength': .9, 'Distance': 1., 'Height': H}).outputs[0]}).outputs[0], False); return m

# ------------------------------------------------------------------ terrain
def relief(x, y):
    """extra large-scale peaks and side valleys beyond the walls, so the high ground isn't one texture"""
    f = S.fbm; return 230*f(x+4000, y-900, 1/2300., 4, True)+90*f(x-700, y, 1/900., 3)
def alpine(x, y):
    f = S.fbm; return T.floor(x, y)+500+300*f(x+4000, y-900, 1/2300., 5, True, .46)+150*f(x-700, y, 1/800., 4, False, .45)+52*f(x, y+300, 1/270., 5, True, .45)+9*f(x, y, 1/40., 4)
def mountains(x, y, os_):
    o, s = os_; w = S.sstep(300, 760, np.abs(o)); return T.height(x, y, os_)*(1-w)+alpine(x, y)*w
def attributes(ob, X, Y, H, o, s, sl):
    d = np.abs(o); n = o-T.centre(s); w = T.halfwidth(s); rel = H-T.floor(X, Y); g = T.gentle(s, o); n1 = S.fbm(X, Y, 1/70., 4); n2 = S.fbm(X, Y, 1/260., 3); st = S.sstep
    rock = np.clip(st(.70, 1.15, sl+n1*.5+.10*n2)+.80*st(720, 900, rel+110*n1+60*n2), 0, 1); bar = (1-st(1.9, 3.3, rel+n1*1.3))*(1-st(w+8, w+30+20*g, np.abs(n)+6*n1)); wet = 1-st(-.55, .15, rel); mask = np.stack([rock, np.clip(bar, 0, 1), wet], -1)
    C = lambda *c: np.array(c); warm = np.clip(.5+n2*.9, 0, 1)[..., None]; grass = C(.66, .92, .60)*(1-warm)+C(.86, .92, .64)*warm; stone = C(1.05, 1.0, .95)*(1-warm)+C(1.20, 1.06, .90)*warm; tint = grass*(1-rock[..., None])+stone*rock[..., None]; tint = tint*(1-mask[..., 1:2])+C(1.12, 1.19, 1.25)*mask[..., 1:2]
    snow = (st(840, 980, rel+90*n1+40*n2)*(1-st(1.0, 1.6, sl)))[..., None]; tint = tint*(1-snow)+C(3.6, 3.8, 4.1)*snow; damp = (1-st(.05, .75, rel+.25*n1))*(np.abs(n) < w+14)
    return [np.concatenate([a.reshape(-1, 3), np.ones((a[..., 0].size, 1))], 1).astype(np.float32) for a in (mask, tint)]+[damp.ravel().astype(np.float32)]
def valley(x0=-1950, x1=1950, y0=-6300, y1=5200, st=7., fine=True):
    x, y = np.arange(x0, x1+1, st), np.arange(y0, y1+1, st); Y, X = np.meshgrid(y, x, indexing='ij'); ny, nx = X.shape; os_ = T.locate(X, Y); H = mountains(X, Y, os_); i = np.arange((ny-1)*nx).reshape(ny-1, nx)[:, :-1]; near = np.abs(os_[0]) < 236
    cut = near[:-1, :-1] & near[1:, :-1] & near[:-1, 1:] & near[1:, 1:]; i = i[~cut]; gy, gx = np.gradient(H, st); A1 = attributes(None, X, Y, H, *os_, np.hypot(gx, gy))
    a = np.concatenate([np.arange(0, 48, 1.2 if fine else 2.), 48+np.cumsum(np.linspace(1.4, 6.2, 60) if fine else np.linspace(2., 9., 42))]); a = a[a < 258]; off = np.r_[-a[::-1], a[1:]]; ds = 3. if fine else 6.; q = np.arange(T.SMIN+5, T.SMAX-5, ds); q = q[inwin(q)]; Sg, O = np.meshgrid(q, off, indexing='ij'); xx, yy, _, _ = T.frame(Sg, O); Hs = mountains(xx, yy, (O, Sg))
    m1, m2 = xx.shape; k = np.arange((m1-1)*m2).reshape(m1-1, m2)[:, :-1].ravel(); go = np.gradient(Hs, axis=1)/np.gradient(off)[None]; gs = np.gradient(Hs, ds, axis=0); A2 = attributes(None, xx, yy, Hs, O, Sg, np.hypot(go, gs)); b = X.size
    v = np.r_[np.stack([X, Y, H], -1).reshape(-1, 3), np.stack([xx, yy, Hs], -1).reshape(-1, 3)]; f = np.r_[np.stack([i, i+1, i+nx+1, i+nx], 1), np.stack([k, k+1, k+m2+1, k+m2], 1)+b]; col = bpy.data.collections.new('Valley_Terrain'); bpy.context.scene.collection.children.link(col)
    ob = S.mesh_np('Valley terrain', v, f, ground_material(), col); ca = ob.data.color_attributes
    for nm, p, q_ in (('Mask', A1[0], A2[0]), ('Col', A1[1], A2[1])): ca.new(nm, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.r_[p, q_].ravel())
    ob.data.attributes.new('Damp', 'FLOAT', 'POINT').data.foreach_set('value', np.r_[A1[2], A2[2]]); print('terrain verts', len(v), flush=True); return ob

# ------------------------------------------------------------------ scatter
def emit(name, x, y, z, size, rot, src, col, tilt=None):
    """instance object `src` on points: one quad per instance, scale = quad size"""
    n = len(x)
    if not n: return None
    q = [np.stack([np.cos(rot+b)*size*.7071, np.sin(rot+b)*size*.7071, np.zeros(n)], -1) for b in (math.pi*.25, math.pi*.75, math.pi*1.25, math.pi*1.75)]
    if tilt is not None: q = [np.stack([c[:, 0], c[:, 1], c[:, 0]*tilt[0]+c[:, 1]*tilt[1]], -1) for c in q]
    v = (np.stack([x, y, z], -1)[:, None]+np.stack(q, 1)).reshape(-1, 3); em = S.mesh_np(name, v, np.arange(4*n).reshape(-1, 4), None, col, smooth=False); o = src.copy(); o.name = name+' source'; o.parent = em; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix(); col.objects.link(o)
    em.instance_type = 'FACES'; em.use_instance_faces_scale = True; em.instance_faces_scale = 1.; em.show_instancer_for_render = em.show_instancer_for_viewport = False; return em
SPECIES = [('spruce_young', 5.), ('spruce_mid', 14.), ('spruce_old', 24.), ('spruce_ragged', 27.), ('pine_a', 15.), ('pine_b', 21.), ('birch_a', 9.), ('birch_b', 14.), ('snag', 18.)]
UNDER = ['sapling', 'juniper_a', 'juniper_b', 'fern', 'grass', 'log']
def tree_points(count, seed=7, y0=-6200., y1=4700.):
    r = np.random.default_rng(seed); N = int(count*3.2); s = r.uniform(T.SMIN+10, T.SMAX-10, N); u = r.random(N); o = np.where(r.random(N) < .72, r.uniform(28, 560, N), 28+r.uniform(0, 1500, N))*r.choice([-1, 1], N); x, y, _, _ = T.frame(s, o); os_ = T.locate(x, y); ok = (np.abs(os_[0]-o) < 30) & (y > y0) & (y < y1); x, y = x[ok], y[ok]; o, s = os_[0][ok], os_[1][ok]
    M_ = lambda a, b: mountains(a, b, T.locate(a, b)); h = mountains(x, y, (o, s)); e = 3.; hx = M_(x+e, y); hy = M_(x, y+e); gx, gy = (hx-h)/e, (hy-h)/e; sl = np.hypot(gx, gy); rel = h-T.floor(x, y); g = T.gentle(s, o); n = np.abs(o-T.centre(s))-T.halfwidth(s)
    den = (.80+1.5*S.fbm(x, y, 1/150., 4)+.75*g)*(1-S.sstep(.90, 1.40, sl))*(1-S.sstep(560, 740, rel+150*S.fbm(x, y, 1/260., 3)))*S.sstep(7, 20, n+8*S.fbm(x, y, 1/30., 2))
    for p in S.PYL+[-214., 214.]: den *= np.hypot(x-(X0+p), y-BY) > 17
    k = (r.random(len(x)) < den) & inwin(s, -10); x, y, h, o, s, sl, rel, g, n, gx, gy = [a[k][:count] for a in (x, y, h, o, s, sl, rel, g, n, gx, gy)]; m = len(x)
    # species follow the site: birch and young trees by the river, old spruce on gentle ground, pine on dry steep rock
    w = np.stack([.10+.25*(n < 40), .34+.1*(1-g), .22+.45*g, .10+.12*g, .07+.35*S.sstep(.5, .9, sl), .05+.22*S.sstep(.5, .9, sl), .02+.45*(n < 55)*S.sstep(60, 10, rel), .02+.30*(n < 70)*S.sstep(60, 10, rel), np.full(m, .025)], 1)*(1+1.2*np.clip(np.stack([S.fbm(x+i*777, y, 1/90., 2) for i in range(9)], 1), -.7, 1)); c = np.cumsum(np.clip(w, .001, None), 1); kind = (r.random(m)[:, None]*c[:, -1:] > c).sum(1)
    sc = np.clip(r.normal(1, .17, m), .62, 1.5)*(1-.40*S.sstep(380, 640, rel)); return dict(x=x, y=y, z=h-.12, s=s, o=o, n=n, kind=kind, scale=sc, rot=r.uniform(0, 6.283, m), rel=rel, g=g)
def forest(count, focus=None, r_mid=140., r_hi=0., under=0):
    """focus: list of world points that cameras pass; trees near them use the better meshes"""
    src = append(FILES['trees'], [f'Tree_{k}_{l}' for k, _ in SPECIES for l in ('hi', 'mid', 'lo')]+[f'Under_{k}_{l}' for k in UNDER for l in ('hi', 'lo')], link=False); O = lambda n: next(o for o in src[n].objects if o.type == 'MESH'); col = bpy.data.collections.new('Forest'); bpy.context.scene.collection.children.link(col)
    p = tree_points(count); d = np.full(len(p['x']), 1e9)
    if focus is not None and len(focus):
        from scipy.spatial import cKDTree; d = cKDTree(np.array(focus)[:, :2]).query(np.c_[p['x'], p['y']])[0]
    lod = np.where(d < r_hi, 0, np.where(d < r_mid, 1, 2)); tot = {}
    for i, (k, h) in enumerate(SPECIES):
        for l, nm in enumerate(('hi', 'mid', 'lo')):
            q = (p['kind'] == i) & (lod == l)
            if q.any() and f'Tree_{k}_{nm}' in src: emit(f'Forest {k} {nm}', p['x'][q], p['y'][q], p['z'][q], p['scale'][q], p['rot'][q], O(f'Tree_{k}_{nm}'), col); tot[f'{k}_{nm}'] = int(q.sum())
    print('trees', len(p['x']), tot, flush=True)
    if under:
        r = np.random.default_rng(23); N = under*4; s = r.uniform(-400, 9700, N); o = r.uniform(24, 190, N)*r.choice([-1, 1], N); x, y, _, _ = T.frame(s, o); h = T.height(x, y, (o, s)); rel = h-T.floor(x, y); n = np.abs(o-T.centre(s))-T.halfwidth(s); k = inwin(s, -10) & (n > 7) & (rel < 120) & (r.random(N) < .45+1.2*S.fbm(x, y, 1/25., 3)); x, y, h, n = x[k][:under], y[k][:under], h[k][:under], n[k][:under]; kd = r.choice(6, len(x), p=[.16, .13, .12, .24, .32, .03])
        for i, k in enumerate(UNDER):
            q = kd == i; q2 = np.zeros(len(x), bool) if focus is None or not len(focus) else __import__('scipy.spatial', fromlist=['cKDTree']).cKDTree(np.array(focus)[:, :2]).query(np.c_[x, y])[0] < 45
            for l, sel in (('hi', q & q2), ('lo', q & ~q2)): emit(f'Under {k} {l}', x[sel], y[sel], h[sel]-.03, np.clip(r.normal(1, .25, sel.sum()), .5, 1.7), r.uniform(0, 6.283, sel.sum()), O(f'Under_{k}_{l}'), col)
    return p
def rocks(focus=None, cobbles=True, r_hi=25., r_mid=120.):
    b = T.boulders(); b = {k: v[inwin(b['s'], -8)] for k, v in b.items()}; src = append(FILES['rocks'], [f'{w}_{i}_{l}' for w in ('Rock', 'RockWet') for i in range(8) for l in ('hi', 'mid', 'lo')]+[f'Cobble_Patch_{c}{l}' for c in 'abc' for l in ('', '_lo')], link=False); O = lambda n: next(o for o in src[n].objects if o.type == 'MESH'); col = bpy.data.collections.new('River_Rocks'); bpy.context.scene.collection.children.link(col)
    from scipy.spatial import cKDTree; F = cKDTree(np.array(focus)[:, :2]) if focus is not None and len(focus) else None; dist = lambda x, y: F.query(np.c_[x, y])[0] if F else np.full(len(x), 1e9)
    w = T.halfwidth(b['s']); wetq = np.abs(b['n']) < w+1.; d = dist(b['x'], b['y']); lod = np.where(d < r_hi, 0, np.where(d < r_mid, 1, 2))
    for i in range(8):
        for l, nm in enumerate(('hi', 'mid', 'lo')):
            for wt, pre in ((True, 'RockWet'), (False, 'Rock')):
                q = (b['kind'] == i) & (lod == l) & (wetq == wt); n = f'{pre}_{i}_{nm}'
                if q.any() and n in src: emit(f'Boulders {n}', b['x'][q], b['y'][q], b['z'][q]+b['r'][q]*.22, b['r'][q], b['rot'][q], O(n), col)
    # smaller loose stones on bars and banks, and scree under the steep outer cliffs
    r = np.random.default_rng(31); N = 90000; s = r.uniform(-500, 10400, N); sd = r.choice([-1, 1], N); n = T.halfwidth(s)+r.exponential(9, N)-5; o = T.centre(s)+sd*n; x, y, _, _ = T.frame(s, o); g = T.gentle(s, o); k = r.random(N) < np.clip(.35+.5*S.fbm(x, y, 1/18., 3)-.25*g*(n > T.halfwidth(s)+12), 0, 1); k &= inwin(s, -8); s, o, x, y, n = s[k], o[k], x[k], y[k], n[k]; h = T.height(x, y, (o, s)); sz = np.clip(.13*(1-r.random(len(x)))**(-1/2.1), .13, .8); kd = r.integers(0, 8, len(x)); wt = h-T.floor(x, y) < .1; d = dist(x, y); near = d < 60
    for i in range(8):
        for sel, nm in ((near & ~wt, 'Rock_%d_mid'), (~near & ~wt, 'Rock_%d_lo'), (near & wt, 'RockWet_%d_mid'), (~near & wt, 'RockWet_%d_lo')):
            q = sel & (kd == i); nn = nm % i
            if q.any() and nn in src: emit(f'Stones {nn}', x[q], y[q], h[q]+sz[q]*.15, sz[q], r.uniform(0, 6.283, q.sum()), O(nn), col)
    if cobbles:
        N = 26000; s = r.uniform(-400, 10300, N); sd = r.choice([-1, 1], N); n = T.halfwidth(s)+r.uniform(-4, 20, N); o = T.centre(s)+sd*n; x, y, _, _ = T.frame(s, o); h = T.height(x, y, (o, s)); rel = h-T.floor(x, y); e = 1.5; gx, gy = (T.height(x+e, y)-h)/e, (T.height(x, y+e)-h)/e; k = (rel < 2.3) & (np.hypot(gx, gy) < .5) & inwin(s, -8); x, y, h, gx, gy = x[k], y[k], h[k], gx[k], gy[k]; d = dist(x, y); kd = r.integers(0, 3, len(x)); keep = (d < 130) | (r.random(len(x)) < .55)
        for i, c in enumerate('abc'):
            for sel, l in ((d < 45, ''), (d >= 45, '_lo')):
                q = sel & (kd == i) & keep; nn = f'Cobble_Patch_{c}{l}'
                if q.any() and nn in src: emit(f'Cobbles {nn}', x[q], y[q], h[q]-.03, np.ones(q.sum()), r.uniform(0, 6.283, q.sum()), O(nn), col, (gx[q], gy[q]))
    print('rocks', len(b['r']), 'stones', len(sz), flush=True)
def river():
    """water surface from the simulation, material from River.blend"""
    sys.path.insert(0, AS+'river'); import importlib; rv = importlib.import_module('river'); return rv
def finish_materials():
    for m in bpy.data.materials:
        fold_haze(m)
        if m.name not in LAMPS: m.cycles.emission_sampling = 'NONE'      # the haze glows for the camera only; without this every triangle is listed as a lamp and frames take 12 s
def gpu(sc):
    """use an OptiX/CUDA graphics card when VR_GPU=1, for this run only (preferences are never saved)"""
    if os.environ.get('VR_GPU') != '1': sc.cycles.device = 'CPU'; return
    bpy.context.preferences.use_preferences_save = False; p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try: p.compute_device_type = kind
        except TypeError: continue
        p.refresh_devices(); on = [d for d in p.devices if d.type == kind]
        if on:
            for d in p.devices: d.use = d.type == kind
            sc.cycles.device = 'GPU'; print('GPU', kind, [d.name for d in on], flush=True); return
    print('NO GPU FOUND, using the processor', flush=True); sc.cycles.device = 'CPU'
def base_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene; S.build_world(); sc.render.engine = 'CYCLES'; c = sc.cycles; gpu(sc); c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
    c.max_bounces = 7; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 9; c.caustics_reflective = c.caustics_refractive = False; sc.render.use_persistent_data = False; c.debug_use_compact_bvh = True; c.debug_use_spatial_splits = False; sc.render.use_simplify = os.environ.get('VR_GPU') != '1'; c.texture_limit_render = '2048'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; return sc

# ------------------------------------------------------------------ aircraft
def aircraft():
    """airframe + cockpit + seat + pilot appended from their own files, all driven by one empty"""
    sc = bpy.context.scene; root = bpy.data.objects.new('F-16 rig', None); sc.collection.objects.link(root); root.empty_display_size = 6; root.rotation_mode = 'QUATERNION'
    A = append(FILES['airframe'], ['F16_Airframe', 'F16_Canopy', 'F16_Missiles', 'F16_Burner']); C = append(FILES['cockpit'], ['F16_Cockpit', 'F16_Seat']); P = append(FILES['pilot'], ['F16_Pilot'])
    vap = bpy.data.collections.new('F16_Vapour'); lt = bpy.data.collections.new('F16_Cockpit_Lights'); [sc.collection.children.link(c) for c in (vap, lt)]; import f16; f16.vapour(vap); E = f16.E
    for o in vap.objects: o.data.transform(__import__('mathutils').Matrix.Translation((0, -.33, 0)))      # tips of the corrected airframe sit a little further aft
    for nm, p, w, sz, cl in (('Cockpit fill', E+Vector((-.22, .50, .40)), 1.5, .45, (1., .90, .78)), ('Cockpit sky', E+Vector((.28, -.33, .40)), 1.2, .4, (.70, .83, 1.))):
        L = bpy.data.lights.new(nm, 'AREA'); L.energy = w; L.size = sz; L.color = cl; o = bpy.data.objects.new(nm, L); lt.objects.link(o); o.location = p; o.rotation_euler = (p-(E+Vector((0, .15, -.15)))).to_track_quat('Z', 'Y').to_euler(); o.visible_glossy = False
    G = dict(ext=[A['F16_Airframe'], A['F16_Canopy'], A['F16_Missiles']], ck=[C['F16_Cockpit'], C['F16_Seat']], pilot=[P['F16_Pilot']], fx=[A['F16_Burner']], vap=[vap], lights=[lt])
    for cs in G.values():
        for c in cs:
            for o in c.objects:
                if o.parent is None: m = o.matrix_world.copy(); o.parent = root; o.matrix_local = m
    return root, {k: [o for c in cs for o in c.objects] for k, cs in G.items()}
