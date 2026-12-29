"""VALLEY TREES. Builds `Valley trees.blend`: Norway spruce x4, Scots pine x2, silver birch x2, snag and undergrowth, each as hi / mid / lo meshes that share one skeleton.
  python twigs.py            # textures (needle-by-needle twigs rendered to an atlas, bark)
  python trees.py save       # build everything and write the .blend
  python trees.py test <view> [width] [spp]     # look-dev renders
Import use: import trees; trees.build(['spruce_old'], ['mid'])  ->  {collection name: object}"""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, math, json, os, sys, time, numpy as np, addon_utils
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = HERE+'/tex/'
import twigs as TWG
TILES = TWG.TILES; AT = json.load(open(TEX+'atlas.json')) if os.path.exists(TEX+'atlas.json') else None
nrm = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
lerp = lambda a, b, t: a+(b-a)*t
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
UP = np.array([0, 0, 1.])
FOL, BSP, BPI, BBI, DEAD, LO = 'Tree foliage', 'Bark spruce', 'Bark pine', 'Bark birch', 'Dead wood', 'Tree lo'

# ================================================================= materials (6, shared by everything)
class N:
    def __init__(s, name): m = bpy.data.materials.new(name); s.m = m; s.t = m.node_tree; s.t.nodes.clear()
    def __call__(s, typ, _in=None, **kw):
        n = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            if hasattr(v, 'is_output'): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    def f(s, op, a, b=0., c=0., clamp=False): return s('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def vm(s, op, a, b): return s('ShaderNodeVectorMath', {0: a, ('Scale' if op == 'SCALE' else 1): b}, operation=op).outputs[0]
    def mix(s, f, a, b): return s('ShaderNodeMix', {0: f, 6: a if hasattr(a, 'is_output') else (*a, 1), 7: b if hasattr(b, 'is_output') else (*b, 1)}, data_type='RGBA').outputs[2]
def image(name, data=False):
    im = bpy.data.images.get(name) or bpy.data.images.load(TEX+name+'.png'); im.name = name; im.alpha_mode = 'CHANNEL_PACKED'; im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return im
def inst_colour(n, col, seed=0.):
    """each instance gets its own hue, value and a little drought yellow; identical in foliage and lo so an LOD switch keeps the colour"""
    r = n('ShaderNodeObjectInfo').outputs['Random']; r2 = n.f('FRACT', n.f('MULTIPLY', r, 7.137)); r3 = n.f('FRACT', n.f('MULTIPLY', r, 23.71))
    h = n('ShaderNodeHueSaturation', {'Hue': n.f('MULTIPLY_ADD', r, .040, .478), 'Saturation': n.f('MULTIPLY_ADD', r3, .30, .80), 'Value': n.f('MULTIPLY_ADD', r2, .62, .70), 'Fac': 1., 'Color': col}).outputs[0]
    return n.mix(n.f('MULTIPLY', n.f('POWER', r3, 9.), .55), h, n.vm('MULTIPLY', h, (2.1, 1.25, .75)))
def leafy(n, col, tr, rough, normal=None, spec=.0):
    """Principled front, translucent back: needles and leaves glow when the sun is behind them. tr 0..1"""
    p = n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': spec}); g = n('ShaderNodeCombineXYZ', {0: n.f('MULTIPLY_ADD', tr, 1.6, 1.65), 1: n.f('MULTIPLY_ADD', tr, 1.8, 1.60), 2: n.f('MULTIPLY_ADD', tr, .1, .72)}).outputs[0]
    t = n('ShaderNodeBsdfTranslucent', {0: n.vm('MULTIPLY', col, g)})
    if normal: n.t.links.new(normal, p.inputs['Normal']); n.t.links.new(normal, t.inputs['Normal'])
    return n('ShaderNodeMixShader', {0: tr, 1: p.outputs[0], 2: t.outputs[0]}).outputs[0]
def materials():
    M = {}
    n = N(FOL); uv = n('ShaderNodeUVMap', uv_map='UV').outputs[0]; tx = n('ShaderNodeTexImage', {0: uv}, image=image('foliage_colour'), interpolation='Linear'); ta = n('ShaderNodeAttribute', attribute_name='Tint'); at = n('ShaderNodeSeparateColor', {0: ta.outputs['Color']})
    c = n.vm('SCALE', tx.outputs[0], n.f('MULTIPLY', at.outputs[0], 2.9)); c = n.mix(at.outputs[1], c, n.vm('MULTIPLY', c, (1.9, 1.45, .75))); c = inst_colour(n, c)
    nm = n('ShaderNodeNormalMap', {'Strength': .9, 'Color': n('ShaderNodeTexImage', {0: uv}, image=image('foliage_normal', True)).outputs[0]}, uv_map='UV').outputs[0]
    # sheen (attribute alpha) only on hero needles: the big flat mid cards would flash white against the light
    al = n('ShaderNodeMapRange', {0: tx.outputs[1], 1: .25, 2: .65}).outputs[0]; lit = leafy(n, c, at.outputs[2], .58, nm, n.f('MULTIPLY', ta.outputs['Alpha'], .14)); mx = n('ShaderNodeMixShader', {0: al, 1: n('ShaderNodeBsdfTransparent').outputs[0], 2: lit}); mx.name = mx.label = 'Alpha cut'; n('ShaderNodeOutputMaterial', {0: mx.outputs[0]}); M[FOL] = n.m
    n = N(LO); at = n('ShaderNodeAttribute', attribute_name='Tint'); n('ShaderNodeOutputMaterial', {0: leafy(n, inst_colour(n, at.outputs['Color']), at.outputs['Alpha'], .9)}); M[LO] = n.m
    for k, im, dist, spec in ((BSP, 'bark_spruce', .012, .2), (BPI, 'bark_pine', .03, .2), (BBI, 'bark_birch', .012, .3), (DEAD, 'dead_wood', .010, .25)):
        n = N(k); uv = n('ShaderNodeUVMap', uv_map='UV').outputs[0]; tx = n('ShaderNodeTexImage', {0: uv}, image=image(im)); at = n('ShaderNodeSeparateColor', {0: n('ShaderNodeAttribute', attribute_name='Tint').outputs['Color']}); h = tx.outputs[1]; c = n.vm('SCALE', tx.outputs[0], n.f('MULTIPLY', at.outputs[0], 2.))
        ms = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeTexCoord').outputs['Object'], 'Scale': 9., 'Detail': 3.}).outputs[0]
        if k == BPI: c = n.mix(at.outputs[1], c, n.mix(h, (.17, .062, .022), (.47, .205, .078)))                      # fox-red upper stem of a Scots pine
        if k == BBI: c = n.mix(n('ShaderNodeMapRange', {0: n.f('ADD', at.outputs[1], n.f('ADD', n.f('MULTIPLY', h, -.55), n.f('MULTIPLY_ADD', ms, 2.2, -1.1))), 1: .16, 2: .30}).outputs[0], c, n.mix(h, (.022, .019, .017), (.16, .135, .115)))      # black, furrowed foot; brown twigs
        r = n('ShaderNodeObjectInfo').outputs['Random']; c = n.vm('SCALE', c, n.f('MULTIPLY_ADD', r, .4, .8))
        mf = n('ShaderNodeMapRange', {0: n.f('ADD', at.outputs[2], n.f('MULTIPLY_ADD', ms, 1.1, -.62)), 1: .22, 2: .55}).outputs[0]; c = n.mix(mf, c, n.mix(ms, (.030, .050, .008), (.135, .165, .028)))
        b = n('ShaderNodeBump', {'Height': h, 'Distance': dist, 'Strength': .9}).outputs[0]; n('ShaderNodeOutputMaterial', {0: n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': n.f('MULTIPLY_ADD', mf, .12, .80), 'Specular IOR Level': spec, 'Normal': b}).outputs[0]}); M[k] = n.m
    return M

# ================================================================= mesh builder
_H = {}
def hmap(name, u, v):
    if name not in _H: from PIL import Image; _H[name] = np.asarray(Image.open(TEX+name+'.png'))[::-1, :, 3].astype(np.float32)/255
    h = _H[name]; n = h.shape[0]; return h[(v*n).astype(int) % n, (u*n).astype(int) % n]
class Mesh:
    def __init__(s): s.v, s.uv, s.t, s.q, s.tr, s.mq, s.mt, s.mats, s.n = [], [], [], [], [], [], [], [], 0
    def slot(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s, v, uv, tint, quads=None, tris=None, mat=FOL):
        v = np.asarray(v, np.float32).reshape(-1, 3); m = s.slot(mat); s.v.append(v); s.uv.append(np.broadcast_to(np.asarray(uv, np.float32), (len(v), 2))); s.t.append(np.broadcast_to(np.asarray(tint, np.float32), (len(v), 4)))
        if quads is not None and len(quads): q = np.asarray(quads, np.int32).reshape(-1, 4)+s.n; s.q.append(q); s.mq.append(np.full(len(q), m, np.int32))
        if tris is not None and len(tris): q = np.asarray(tris, np.int32).reshape(-1, 3)+s.n; s.tr.append(q); s.mt.append(np.full(len(q), m, np.int32))
        s.n += len(v)
    def strips(s, C, S, W0, W1, Nn, tile, fold, tint, mat=FOL, flip=None):
        """leaf-card strips: C (M,K+1,3) centre line, S side vectors, W0/W1 half width on the - and + side (M,K+1), Nn normals; folded along the middle, UVs into `tile`"""
        M, K = C.shape[:2]; K -= 1; u0, v0, u1, v1 = TILES[tile]; a = np.linspace(0, 1, K+1); HW = W0['hw'][:, None]; b0, b1 = W0['b'], W1['b']; vc, hv = (v0+v1)/2, (v1-v0)/2
        L = C+S*(b0*HW)[..., None]-Nn*(np.abs(b0)*HW*fold)[..., None]; R = C+S*(b1*HW)[..., None]-Nn*(np.abs(b1)*HW*fold)[..., None]; V = np.stack([L, C, R], 2)
        fl = np.ones(M) if flip is None else flip; U = np.zeros((M, K+1, 3, 2)); U[..., 0] = (u0+(u1-u0)*np.clip(a, .004, .996))[None, :, None]; U[:, :, 0, 1] = vc+b0*hv; U[:, :, 1, 1] = vc; U[:, :, 2, 1] = vc+b1*hv
        i = np.arange(K)[:, None]*3; q = np.concatenate([np.c_[i, i+1, i+4, i+3], np.c_[i+1, i+2, i+5, i+4]]).reshape(-1, 4); Q = (q[None]+np.arange(M)[:, None, None]*(K+1)*3).reshape(-1, 4); s.add(V.reshape(-1, 3), U.reshape(-1, 2), np.broadcast_to(np.asarray(tint, np.float32)[:, None, None], (M, K+1, 3, 4)).reshape(-1, 4), quads=Q, mat=mat)
    def cards(s, P, D, Nn, L, tile, seg=2, ws=1., fold=.18, sag=.10, tint=None):
        """twig cards: base P, direction D, normal N, length L"""
        if not len(P): return
        P, D, Nn = np.asarray(P, float), nrm(np.asarray(D, float)), np.asarray(Nn, float); L = np.broadcast_to(np.asarray(L, float), len(P)); Nn = nrm(Nn-D*(Nn*D).sum(-1, keepdims=True)); S = np.cross(Nn, D); a = np.linspace(0, 1, seg+1); sag = np.broadcast_to(sag, len(P))
        C = P[:, None]+D[:, None]*(L[:, None]*a)[..., None]-UP*(sag[:, None]*L[:, None]*a**2)[..., None]; b0, b1 = bounds(tile, seg); one = np.ones((len(P), 1)); hw = L*.25*ws
        s.strips(C, np.repeat(S[:, None], seg+1, 1), dict(hw=hw, b=one*b0), dict(b=one*b1), np.repeat(Nn[:, None], seg+1, 1), tile, fold, tint)
    def tube(s, pts, r, k, mat, tint=(.5, 0, 0, 1), relief=None, tile=.45, cap=False, vscale=1., rough=0., rng=None, tint_fn=None):
        pts = np.asarray(pts, float); n = len(pts); r = np.broadcast_to(np.asarray(r, float), n); T = nrm(np.gradient(pts, axis=0)); a = np.zeros((n, 3)); a[0] = nrm(np.cross(T[0], np.array([.31, .95, .05])))
        for i in range(1, n): x = a[i-1]-T[i]*(a[i-1]@T[i]); a[i] = x/np.linalg.norm(x)
        b = np.cross(T, a); th = np.linspace(0, 2*math.pi, k+1); rep = max(1, round(2*math.pi*r.max()/tile)); size = 2*math.pi*r.max()/rep; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; U = np.linspace(0, rep, k+1)[None].repeat(n, 0); V = (d/size*vscale)[:, None].repeat(k+1, 1); R = r[:, None].repeat(k+1, 1)
        if relief: R = R+relief[1]*(hmap(relief[0], U % 1, V % 1)-.55)*np.clip(R/r.max()*1.2, 0, 1); 
        if callable(rough): R = R*rough(th[None].repeat(n, 0), pts[:, 2][:, None])
        X = pts[:, None]+(a[:, None]*np.cos(th)[None, :, None]+b[:, None]*np.sin(th)[None, :, None])*R[..., None]; i, j = np.meshgrid(np.arange(n-1), np.arange(k), indexing='ij'); p = (i*(k+1)+j).ravel(); q = np.c_[p, p+1, p+k+2, p+k+1]
        t = np.broadcast_to(np.asarray(tint, float), (n, k+1, 4)) if tint_fn is None else tint_fn(X, th)
        tr = [(( n-1)*(k+1)+0, (n-1)*(k+1)+j, (n-1)*(k+1)+j+1) for j in range(1, k-1)] if cap else None
        s.add(X.reshape(-1, 3), np.stack([U, V], -1).reshape(-1, 2), t.reshape(-1, 4), quads=q, tris=tr, mat=mat)
    def tris_n(s): return sum(len(q) for q in s.q)*2+sum(len(q) for q in s.tr)
    def object(s, name, M, smooth=True):
        v, uv, t = np.concatenate(s.v), np.concatenate(s.uv), np.concatenate(s.t); q = np.concatenate(s.q) if s.q else np.zeros((0, 4), np.int32); r = np.concatenate(s.tr) if s.tr else np.zeros((0, 3), np.int32); me = bpy.data.meshes.new(name); lv = np.r_[q.ravel(), r.ravel()]
        me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(len(lv)); me.loops.foreach_set('vertex_index', lv); me.polygons.add(len(q)+len(r)); me.polygons.foreach_set('loop_start', np.r_[np.arange(len(q))*4, len(q)*4+np.arange(len(r))*3].astype(np.int32))
        me.polygons.foreach_set('material_index', np.concatenate((s.mq or [])+(s.mt or []))); me.update(calc_edges=True); u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', uv[lv].ravel()); c = me.color_attributes.new('Tint', 'BYTE_COLOR', 'POINT'); c.data.foreach_set('color', np.clip(t, 0, 1).astype(np.float32).ravel())
        for m in s.mats: me.materials.append(M[m])
        me.validate()
        if smooth: me.shade_smooth()
        return bpy.data.objects.new(name, me)
def bounds(tile, seg):
    """half width of the painted part of a tile at seg+1 stations, so cards hug the twig and little transparent area is wasted"""
    lo, hi = (np.array(x) for x in AT['prof'][tile]); n = len(lo); a = []; b = []
    for i in range(seg+1): j0, j1 = max(0, int((i-.75)/seg*n)), min(n, int(math.ceil((i+.75)/seg*n))); a.append(min(lo[j0:j1].min(), -.04)); b.append(max(hi[j0:j1].max(), .04))
    return np.array(a), np.array(b)
SHEEN = [1.]
def T4(b, y=0., tr=.35, n=None): n = n or max(np.size(b), np.size(y), np.size(tr)); return np.stack([np.broadcast_to(np.asarray(q, float), n) for q in (b, y, tr, SHEEN[0])], -1)

# ================================================================= growth
def grow_line(p, az, L, el, K, rng, wob=.06):
    """integrate a limb from azimuth and an elevation profile el(t) (radians)"""
    t = (np.arange(K)+.5)/K; a = az+np.cumsum(rng.normal(0, wob, K))/math.sqrt(K)*2; e = el(t)+rng.normal(0, wob*.6, K); d = np.c_[np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)]*(L/K); return np.r_[[p], p+np.cumsum(d, 0)]
def at(q, t):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s = np.asarray(t, float)*d[-1]; P = np.stack([np.interp(s, d, q[:, i]) for i in range(3)], -1); G = np.gradient(q, axis=0); return P, nrm(np.stack([np.interp(s, d, G[:, i]) for i in range(3)], -1))
def stem(H, R, rng, sweep=.10, lean=0., K=60, top=.006, power=.9, wig=.0):
    z = np.linspace(0, H, K+1); f = z/H; a, b = rng.uniform(0, 6.28, 2); x = sweep*np.sin(f*math.pi*rng.uniform(.8, 1.7)+a)-sweep*math.sin(a)+wig*np.sin(f*9+b)*f+lean*f*z; y = sweep*.8*np.sin(f*math.pi*rng.uniform(.8, 1.7)+b)-sweep*.8*math.sin(b)+wig*np.cos(f*11+a)*f-wig*math.cos(a)*0
    return np.c_[x, y, z], np.maximum(R*(1-f)**power, top)
def spruce_skel(H, seed, zb, Lmax, dk, age, R, gaps=.0, asym=.2, inter=(.28, .46), sweep=.12, twin=False, rag=0.):
    """whorled branches; young growth points up, old limbs sag and turn up at the tip; one side can be starved by a neighbour"""
    rng = np.random.default_rng(seed); tr, rr = stem(H, R, rng, sweep, rng.normal(0, .006)); br = []; dead = []; z = H-.10-.035*H*.4; ph = 0.; sp = rng.uniform(0, 6.28); gz = np.cumsum(rng.normal(0, 1, 400)); hol = [(rng.uniform(.12, .95), rng.uniform(0, 6.28), rng.uniform(.03, .08), rng.uniform(.5, 1.1)) for _ in range(int(gaps*14))]
    def one(z, az, k):
        d = H-z; x = d/(H-zb); L = Lmax*(1-math.exp(-d/dk))*(1+asym*math.cos(az-sp))*k*(1-.38*ss(.72, 1.05, x)); L *= 1+rag*.55*math.sin(d*2.1+seed)*math.sin(d*.83+1)
        for hz, ha, hw, hs in hol:
            da = abs((az-ha+math.pi) % (2*math.pi)-math.pi)
            if abs(x-hz) < hw and da < hs: L *= rng.uniform(.15, .55)
        L = max(L, .10); p, _ = at(tr, [z/H]); e0 = math.radians(lerp(58, 12, ss(0, .30, x))-26*age*ss(.2, 1, x)+rng.normal(0, 6)); sag = math.radians(lerp(8, 12+30*age, ss(.05, .8, x))*min(1, .4+L*.35)); up = math.radians(lerp(6, 10+44*age, ss(.1, .8, x)))
        q = grow_line(p[0], az, L, lambda t: e0-sag*np.minimum(t*1.8, 1)+up*t**2.6, 8, rng); br.append(dict(q=q, L=L, x=x, d=d, r=min(.45*np.interp(z, tr[:, 2], rr), .0045+.0105*L), comb=age*ss(.12, .75, x)*rng.uniform(.65, 1.25), k=k))
    while z > zb:
        d = H-z; ph += rng.uniform(.5, 1.4); n = rng.integers(4, 7) if d > .7 else rng.integers(3, 6)
        for j in range(n):
            if rng.random() < .05+.10*rag: continue
            one(z+rng.normal(0, .03), ph+2*math.pi*j/n+rng.normal(0, .20), rng.uniform(.74, 1.10)*(1 if rng.random() > .12 else .6))
        st = rng.uniform(*inter)*(.62+.38*ss(0, 3, d))
        for j in range(rng.poisson(3.9)): one(z-st*rng.uniform(.15, .9), rng.uniform(0, 6.28), rng.uniform(.38, .80))
        z -= st
    for i in range(int((22+26*rag)*min(1.4, H/18))):                                                    # dead limbs under and just inside the crown
        z = rng.uniform(.35 if H > 8 else .1, zb+(H-zb)*.22); L = rng.uniform(.35, 1.)*min(1.9, .10*H)*(.5+.5*z/max(zb, 1)); p, _ = at(tr, [z/H]); q = grow_line(p[0], rng.uniform(0, 6.28), L, lambda t: math.radians(rng.normal(-6, 9))-math.radians(22)*t, 6, rng, .16); dead.append(dict(q=q, L=L, r=.004+.006*L))
    return dict(H=H, tr=tr, rr=rr, br=br, dead=dead, R=R, zb=zb, seed=seed, age=age)
def trunk(m, sk, lod, mat, relief, amp, tint_fn, flare=.55, k=None):
    """tapered stem, root flare with buttresses, real displaced bark on the lower part of the hero version"""
    tr, rr, H, R = sk['tr'], sk['rr'], sk['tr'][-1, 2], sk['R']; rng = np.random.default_rng(sk['seed']+5); nl = rng.integers(4, 7); a0 = rng.uniform(0, 6.28); f = lambda z: 1+flare*np.exp(-np.maximum(z, -.5*R)/(R*.85+.03))
    def lobes(th, z): return 1+.55*flare*np.exp(-np.maximum(z, 0)/(R*1.5+.04))*np.cos(nl*th+a0+z*2)+.025*np.cos(3*th+z*1.3+a0)
    def path(zs): zs = np.asarray(zs); P = np.stack([np.interp(zs, tr[:, 2], tr[:, i]) for i in range(3)], -1); P[:, 2] = zs; return P, np.interp(zs, tr[:, 2], rr)*f(zs)
    if lod == 'hi':
        zm = min(H*.32, 6.); a = np.r_[np.arange(-.45, .5, .03), np.arange(.5, zm, .034)]; P, r = path(a); m.tube(P, r, 44, mat, relief=(relief, amp), rough=lobes, tint_fn=tint_fn); b = np.arange(zm-.05, H, .22); b = np.r_[b, H]; P, r = path(b); m.tube(P, r*.985, 14, mat, relief=(relief, amp*.7), tint_fn=tint_fn)
    elif lod == 'mid': a = np.r_[-.4, 0, .25, .8, np.linspace(1.8, H, 13)]; P, r = path(a); m.tube(P, r, 7, mat, tint_fn=tint_fn)
def lo_trunk(m, sk, col, k=4, n=4, tint_fn=None):
    tr, rr, H = sk['tr'], sk['rr'], sk['tr'][-1, 2]; z = np.r_[-.4, .3, np.linspace(H*.25, H, n-1)]; P = np.stack([np.interp(z, tr[:, 2], tr[:, i]) for i in range(3)], -1); P[:, 2] = z; r = np.interp(z, tr[:, 2], rr)*np.r_[1.5, 1.1, np.ones(n-1)]; m.tube(P, r, k, LO, tint=(*col, 0), tint_fn=tint_fn)
def frame(T): S = nrm(np.cross(T, UP)); return S, np.cross(S, T)
def spruce_mesh(sk, lod, lok=None):
    m = Mesh(); rng = np.random.default_rng(sk['seed']+100); br, age, H, zb = sk['br'], sk['age'], sk['H'], sk['zb']
    def tf(X, th): z = X[..., 2]; g = np.zeros(X.shape[:2]+(4,)); g[..., 0] = .42-.14*ss(zb*.6, zb+.15*H, z); g[..., 2] = .55*np.exp(-np.maximum(z, 0)/.5)*(H > 3)+.16*(H > 8); g[..., 3] = 1; return g
    if lod != 'lo': trunk(m, sk, lod, BSP, 'bark_spruce', .016*min(1, sk['R']/.15), tf)
    if lod == 'hi':
        B = {k: [] for k in ('spA', 'spB', 'spC')}
        def put(P, D, Nn, L, sag, br_, y): k = ('spA', 'spB', 'spC')[rng.integers(0, 3)]; B[k].append((*P, *D, *Nn, L, sag, br_, y))
        for b in br:
            q, L, x, cb = b['q'], b['L'], b['x'], b['comb']; m.tube(q, np.linspace(b['r'], .0028, len(q)), 5 if L > 1 else 3, BSP, tint=(.38, 0, .10*age, 1), tile=.3); P, T = at(q, [.0, .8]); y0 = .16*(1-ss(0, .25, x))+.14*(1-age)**2; shade = lambda t: .41+.16*t-.05*x+.05*(1-age)
            if L < .42: put(P[0], T[1]*.4+T[0]*.6, UP+rng.normal(0, .3, 3), L*1.12+.05, .0, .5, y0+.1); 
            else:
                Pe, Te = at(q, [max(0, 1-.42/L)]); put(Pe[0], T[1], UP+rng.normal(0, .25, 3), min(.50, L*.8), .02, .56, y0+.16)
            if L < .22: continue
            ds = .088; t0 = lerp(.04, .30, age*ss(.2, .9, x)) if L > .6 else .05; wm = min(.80, .16+.27*L)
            for t in np.arange(t0, .97, ds/L*.5):
                sd = 1 if rng.random() < .5 else -1; p, T = at(q, [t]); T = T[0]; S, U = frame(T); w = (wm*min(1, .42+1.7*(t-t0))*(1-t**2.4)**.7+.07)*rng.uniform(.68, 1.15); a = math.radians(rng.uniform(46, 66)*(1-.35*t)); hang = cb*(.35+1.5*(1-t))*rng.uniform(.5, 1.3)
                D = nrm(T*math.cos(a)+S*sd*math.sin(a)-UP*hang); fl = min(1., hang); Nn = U*(1-.75*fl)+nrm(rng.normal(0, 1, 3))*(.22+.85*fl)+S*sd*.35*fl; put(p[0], D, Nn, max(w, .13), .10+.18*age, shade(t)*rng.uniform(.86, 1.14), y0+rng.uniform(0, .10))
                if cb > .45 and w > .3 and rng.random() < .55: p2 = p[0]+D*w*rng.uniform(.25, .7); put(p2, nrm(-UP+D*.25+rng.normal(0, .15, 3)), rng.normal(0, 1, 3), w*rng.uniform(.5, .85), 0., .42, 0.)       # combs hang from the comb
        for k, r in B.items(): r = np.array(r); m.cards(r[:, :3], r[:, 3:6], r[:, 6:9], r[:, 9], k, seg=2, ws=1.05, fold=.22, sag=r[:, 10], tint=T4(r[:, 11], r[:, 12], .36))
    elif lod == 'mid':
        G = {'boA': [], 'boB': [], 'boC': [], 'cu': [], 'sm': []}
        for b in br:
            if b['L'] < .5: G['sm'].append(b)
            else:
                G['boC' if b['L'] < 1.1 else ('boA' if rng.random() < .5 else 'boB')].append(b)
                G['cu'].append(b)
        r = np.array([np.r_[b['q'][0], b['q'][-1]-b['q'][0], UP+rng.normal(0, .35, 3), b['L']*1.15+.06, .5, .12*(1-ss(0, .25, b['x']))+.08] for b in G['sm']])
        if len(r):
            for i, k in enumerate(('spA', 'spB')): 
                for j in (0, 1): s = r[i::2]; pr = nrm(np.cross(s[:, 3:6], UP)); m.cards(s[:, :3], s[:, 3:6], s[:, 6:9] if j == 0 else pr+UP*.35, s[:, 9]*(1 if j == 0 else .92), k, seg=1, ws=1.35, fold=.3, sag=0., tint=T4(s[:, 10], s[:, 11], .32))
        for k in ('boA', 'boB', 'boC'):
            if not G[k]: continue
            K = 3 if k != 'boC' else 2; C = np.stack([at(b['q'], np.linspace(.02, 1, K+1))[0] for b in G[k]]); C[:, -1] += (C[:, -1]-C[:, -2])*.10; T = np.stack([at(b['q'], np.linspace(.02, 1, K+1))[1] for b in G[k]]); S, U = frame(T); cb = np.array([b['comb'] for b in G[k]]); L = np.array([b['L'] for b in G[k]]); x = np.array([b['x'] for b in G[k]]); tl = rng.normal(0, .22, (len(L), 1, 1)); S, U = S*np.cos(tl)+U*np.sin(tl), U*np.cos(tl)-S*np.sin(tl)
            b0, b1 = bounds(k, K); one = np.ones((len(L), 1)); hw = np.minimum(L*.26, .10+.20*L)*1.30; m.strips(C, S, dict(hw=hw, b=one*b0), dict(b=one*b1), U, k, (.25+.75*np.clip(cb, 0, 1.2))[:, None], T4(.48-.05*x, .12*(1-ss(0, .25, x))+.05, .30))
        if G['cu']:                                                                                     # hanging curtain under each old limb
            K = 2; t = np.linspace(.12, .97, K+1); C, T = [np.stack(z) for z in zip(*[at(b['q'], t) for b in G['cu']])]; cb = np.array([np.clip(b['comb'], .62, 1.1) for b in G['cu']]); L = np.array([b['L'] for b in G['cu']]); S, U = frame(T); W = np.minimum(.30*L, .62)*cb*1.15; u0, v0, u1, v1 = TILES['spCurt']; M = len(L); sw = rng.normal(0, .30, (M, 1, 1)); dn = nrm(-UP+S*sw+T*.12)
            V = np.stack([C+UP*.02, C+dn*(W[:, None]*np.array([.75, 1., .45]))[..., None]], 2); X = np.zeros((M, K+1, 2, 2)); X[..., 0] = (u0+(u1-u0)*np.linspace(.01, .99, K+1))[None, :, None]; X[:, :, 0, 1] = v1-.004; X[:, :, 1, 1] = v1-(v1-v0)*np.array([.75, .95, .55])
            i = np.arange(K)[:, None]*2; q = np.c_[i, i+1, i+3, i+2]; Q = (q[None]+np.arange(M)[:, None, None]*(K+1)*2).reshape(-1, 4); m.add(V.reshape(-1, 3), X.reshape(-1, 2), np.repeat(T4(.40, 0., .27, n=M), (K+1)*2, 0), quads=Q)
    else:                                                                                               # lo: opaque, jagged, V-folded boughs coloured with the average needle colour
        n = lok or 100; W = np.array([b['L']**.9+.12 for b in br]); o = np.argsort([-b['d']+0*b['L'] for b in br])[::-1]; cs = np.cumsum(W[o])/W.sum(); lo_trunk(m, sk, (.075, .060, .048), 3, 4); pick = []
        for i in range(n):
            j = o[(cs >= i/n) & (cs < (i+1)/n)]
            if len(j): pick.append((br[j[np.argmax([br[c]['L']*rng.uniform(.8, 1.2) for c in j])]], [br[c] for c in j]))
        spruce_lo(m, pick, rng, age, H)
    if lod != 'lo':
        for i, b in enumerate(sk['dead']):
            if lod == 'mid' and i % 2: continue
            m.tube(b['q'][::1 if lod == 'hi' else 3], np.linspace(b['r'], .002, len(b['q'][::1 if lod == 'hi' else 3])), 5 if lod == 'hi' else 3, DEAD, tint=(.36, 0, .1, 1), tile=.2)
        dd = [b for i, b in enumerate(sk['dead']) if lod == 'hi' or i % 3 == 0]
        if dd: P = np.stack([at(b['q'], [.28])[0][0] for b in dd]); D = np.stack([b['q'][-1]-b['q'][1] for b in dd]); m.cards(P, D, UP+rng.normal(0, .5, (len(dd), 3)), np.array([b['L'] for b in dd])*.85, 'dead', seg=2, tint=T4(.30, 0, .1, n=len(dd)))
    return m
NC = None
def tilecol(*k): return np.mean([AT['mean'][i][:3] for i in k], 0)
def spruce_lo(m, pick, rng, age, H, col=None, gain=1.30, wide=1.48):
    """each bough is five opaque fingers (two side twigs a side and the tip) that droop like the real comb twigs"""
    col = tilecol('spA', 'spB', 'spC')*np.array([1.09, 1.05, .97]) if col is None else col; V = []; F = []; C = []; n = 0
    for b, grp in pick:
        q, L, x, cb = b['q'], b['L'], b['x'], b['comb']; big = L > .5; P, T = at(q, [.06, .34, .46, .60, .76, 1.]); S, U = frame(T); w = min(.66, .15+.25*L)*(1+.20*(len(grp)-1))*wide; dr = (.30+.62*min(cb, 1.1))*w; g = gain*(.92-.12*x)*rng.uniform(.86, 1.14); P = P+U*rng.normal(0, .02, 6)[:, None]; tip = P[5]+T[5]*.02*L-UP*.05*L
        def tri(p0, p1, p2, c): V.extend([p0, p1, p2]); k = len(V)-3; F.append((k, k+1, k+2)); C.extend([col*g*c*.78, col*g*c*.92, col*g*c*1.16])
        for sd in (1, -1):
            j = rng.uniform(.70, 1.22, 4); o = S[2]*sd*w*j[0]*.98-UP*dr*j[1]; tri(P[0], P[2 if big else 3], P[2]+o+T[2]*.07*L, 1.)
            if big: tri(P[2]*.8+P[1]*.2, P[4], P[4]+S[4]*sd*w*.80*j[2]-UP*dr*.7*j[3]+T[4]*.05*L, 1.04)
        k = .24*w+.05; tri(P[3]+S[3]*k-UP*.05*L, P[3]-S[3]*k-UP*.05*L, tip, 1.06)
    C = np.array(C); m.add(np.array(V), (0, 0), np.c_[C, np.full(len(C), .36)], tris=F, mat=LO)

# ---------------- broadleaf and pine: free branching with foliage anchors
def limb(p, az, el, L, r, K, rng, wob, trop=0., order=1):
    """trop > 0 bends up (light), < 0 droops"""
    return dict(q=grow_line(p, az, L, lambda t: el+trop*t, K, rng, wob), L=L, r=r, o=order)
def pine_skel(H, seed, zb, Rc, R, flat, n1, sweep):
    """Scots pine: clear orange stem, a few heavy crooked limbs, foliage in separate clouds at the shoot ends"""
    rng = np.random.default_rng(seed); tr, rr = stem(H, R, rng, sweep, rng.normal(0, .012), top=.02, power=.72, wig=.05); limbs = []; anc = []; dead = []; az = 0.
    for i in range(n1):
        f = ((i+rng.uniform(0, .7))/n1)**.92; z = zb+(H*.985-zb)*f; az += 2.4+rng.normal(0, .5); prof = (math.sin(math.pi*min(1, (.22+.78*f)**1.15)))**.62 if not flat else (.72+.38*math.sin(math.pi*(f*.92+.06)))*(1-.62*f**6); L = Rc*prof*rng.uniform(.62, 1.12)*(1 if rng.random() > .13 else .5); L = max(L, .5)
        p, _ = at(tr, [z/H]); l = limb(p[0], az, math.radians(lerp(4, 52, f**1.5)+rng.normal(0, 9)), L, max(.012, .017*L+.008), 9, rng, .20, math.radians(rng.uniform(8, 34))); limbs.append(l)
        for j in range(int(2+L*2.4)):
            t = lerp(.30, .96, (j+rng.random())/int(2+L*2.4)); P, T = at(l['q'], [t]); a = math.atan2(T[0, 1], T[0, 0])+(1 if j % 2 else -1)*rng.uniform(.45, 1.15); l2 = limb(P[0], a, math.asin(np.clip(T[0, 2], -1, 1))+rng.uniform(-.15, .55), rng.uniform(.35, .75)*(.35+.30*L)*(1.15-.5*t), .3*l['r']+.004, 6, rng, .24, .35, 2); limbs.append(l2)
            for t3 in np.arange(.45, 1.01, .34/max(l2['L'], .34)): P, T = at(l2['q'], [min(t3, 1)]); anc.append((*(P[0]+rng.normal(0, .07, 3)), *(T[0]+UP*.55), rng.uniform(.80, 1.2), f))
        P, T = at(l['q'], [1.]); anc.append((*P[0], *(T[0]+UP*.5), 1.15, f))
    for i in range(int(6+H*.7)): z = rng.uniform(1.6, zb+1.5); p, _ = at(tr, [z/H]); L = rng.uniform(.15, 1.25)*(.3+.7*z/zb); dead.append(limb(p[0], rng.uniform(0, 6.28), rng.uniform(-.35, .35), L, .008+.009*L, 6, rng, .28, -.2))
    return dict(H=H, tr=tr, rr=rr, limbs=limbs, anc=np.array(anc), dead=dead, R=R, zb=zb, seed=seed, kind='pine')
def birch_skel(H, seed, zb, Rc, R, n1, sweep, weep):
    """silver birch: fine ascending limbs, then long threads of twigs that hang straight down"""
    rng = np.random.default_rng(seed); tr, rr = stem(H, R, rng, sweep, rng.normal(0, .03), top=.006, power=.95, wig=.09); limbs = []; anc = []; dead = []; az = rng.uniform(0, 6)
    for i in range(n1):
        f = ((i+rng.uniform(0, .8))/n1); z = zb+(H*.97-zb)*f; az += 2.4+rng.normal(0, .45); L = Rc*1.35*math.sin(math.pi*min(1, .16+.84*f**.85))**.65*rng.uniform(.65, 1.15); L = max(L, .35); p, _ = at(tr, [z/H]); l = limb(p[0], az, math.radians(rng.uniform(40, 58)+10*f), L, .011*L+.004, 9, rng, .16, -math.radians(rng.uniform(32, 62))*(1-.5*f)); limbs.append(l); n2 = int(3+L*4.2)
        for j in range(n2):
            t = lerp(.22, .98, (j+rng.random())/n2); P, T = at(l['q'], [t]); a = math.atan2(T[0, 1], T[0, 0])+(1 if j % 2 else -1)*rng.uniform(.4, 1.2); L2 = rng.uniform(.35, .85)*(.30+.30*L)*(1.2-.6*t); l2 = limb(P[0], a, math.asin(np.clip(T[0, 2], -1, 1))*.7+rng.uniform(-.2, .35), L2, .0045+.0025*L2, 6, rng, .2, -math.radians(70)*weep, 2); limbs.append(l2)
            for t3 in np.arange(.22, 1.01, .20/max(L2, .2)): P, T = at(l2['q'], [min(t3, 1)]); hang = weep*rng.uniform(.4, 1.3)*(.45+.75*t3); anc.append((*P[0], *nrm(T[0]*.8+np.r_[rng.normal(0, .35, 2), 0]-UP*hang), rng.uniform(.75, 1.25), f))
    for i in range(5): z = rng.uniform(1., zb); p, _ = at(tr, [z/H]); L = rng.uniform(.2, .8); dead.append(limb(p[0], rng.uniform(0, 6.28), .3, L, .006, 5, rng, .3, -.5))
    return dict(H=H, tr=tr, rr=rr, limbs=limbs, anc=np.array(anc), dead=dead, R=R, zb=zb, seed=seed, kind='birch')
def clusters(P, n, seed):
    """k-means"""
    from scipy.cluster.vq import kmeans2; r = np.random.default_rng(seed); c, l = kmeans2(P, P[r.choice(len(P), n, False)], iter=12, minit='matrix', seed=1); return [np.where(l == i)[0] for i in range(n) if (l == i).any()]
def dome(m, c, R, D, col, rng, k=6, tr=.3, flat=.55, lay=1):
    """ragged star-shaped tuft: opaque stand-in for a leaf or needle cloud, visible from the side and from above"""
    D = D/np.linalg.norm(D); a = np.cross(D, [.3, .2, .9]); a /= np.linalg.norm(a); b = np.cross(D, a); V = [c+D*R[2]*flat]; Cc = [col*1.12]; F = []; ph = rng.uniform(0, 6.28)
    for i in range(2*k): t = ph+math.pi*i/k; q = (rng.uniform(.82, 1.25) if i % 2 == 0 else rng.uniform(.38, .66)); V.append(c+a*math.cos(t)*R[0]*q+b*math.sin(t)*R[1]*q-D*R[2]*rng.uniform(.25, .75)*(1 if i % 2 == 0 else .4)); Cc.append(col*(rng.uniform(.82, 1.05) if i % 2 == 0 else .74))
    F = [(0, 1+i, 1+(i+1) % (2*k)) for i in range(2*k)]; Cc = np.array(Cc); m.add(np.array(V), (0, 0), np.c_[Cc, np.full(len(Cc), tr)], tris=F, mat=LO)
def free_mesh(sk, lod, lok=100):
    m = Mesh(); rng = np.random.default_rng(sk['seed']+100); pine = sk['kind'] == 'pine'; gain, size = (1.18, 1.48) if pine else (.95, 1.52); H, zb, A = sk['H'], sk['zb'], sk['anc']; mat, rel, amp = (BPI, 'bark_pine', .034) if pine else (BBI, 'bark_birch', .012); amp *= min(1, sk['R']/.15)
    def tf(X, th):
        z = X[..., 2]; g = np.zeros(X.shape[:2]+(4,)); g[..., 0] = .5; g[..., 3] = 1; g[..., 2] = .45*np.exp(-np.maximum(z, 0)/.45)
        g[..., 1] = ss(.22*H, .50*H, z+.6*np.sin(th*2+z)[...]) if pine else np.maximum(.95*np.exp(-np.maximum(z, 0)/(.09*H)), .75*ss(.72, .95, z/H)); return g
    if lod != 'lo':
        trunk(m, sk, lod, mat, rel, amp, tf, flare=.45)
        for l in sk['limbs']:
            if lod == 'mid' and (l['o'] > 1 or l['L'] < .8): continue
            q = l['q'] if lod == 'hi' else l['q'][::3]; k = (8 if l['r'] > .03 else 5 if l['o'] == 1 else 4) if lod == 'hi' else 3; g = (.95 if l['o'] == 1 else .7) if pine else (.30+.5*(l['r'] < .02) if l['o'] == 1 else .95); m.tube(q, np.linspace(l['r'], l['r']*.28, len(q)), k, mat, tint=(.42 if pine else .5, g, .05, 1), tile=.3)
        for l in sk['dead']: q = l['q'] if lod == 'hi' else l['q'][::3]; m.tube(q, np.linspace(l['r'], .003, len(q)), 5 if lod == 'hi' else 3, DEAD, tint=(.42, 0, .05, 1), tile=.2)
    P, D, sc, f = A[:, :3], nrm(A[:, 3:6]), A[:, 6], A[:, 7]
    if lod == 'hi':
        if pine:
            n = 9; i = np.repeat(np.arange(len(P)), n); r = rng.normal(0, 1, (len(i), 3)); d = nrm(D[i]*1.0+nrm(r)*rng.uniform(.4, 1.25, len(i))[:, None]); L = rng.uniform(.34, .58, len(i))*sc[i]; o = P[i]-d*(L*.35)[:, None]; t = T4(rng.uniform(.50, .68, len(i)), rng.uniform(0, .14, len(i)), .26)
            for j, k in enumerate(('piA', 'piB')): s = np.arange(len(i)) % 2 == j; m.cards(o[s], d[s], rng.normal(0, 1, (s.sum(), 3))+UP*.8, L[s], k, seg=2, ws=1.25, fold=.45, sag=-.12, tint=t[s])
        else:
            n = 3; i = np.repeat(np.arange(len(P)), n); d = nrm(D[i]+rng.normal(0, .30, (len(i), 3))); L = rng.uniform(.34, .62, len(i))*sc[i]; t = T4(rng.uniform(.30, .40, len(i)), rng.uniform(0, .20, len(i))*(.4+f[i]), .44)
            for j, k in enumerate(('biA', 'biB')): s = np.arange(len(i)) % 2 == j; m.cards(P[i][s]+rng.normal(0, .06, (s.sum(), 3)), d[s], rng.normal(0, 1, (s.sum(), 3))+UP*.35, L[s], k, seg=2, ws=1.2, fold=.2, sag=.30, tint=t[s])
    elif lod == 'mid':
        if pine:
            for g in clusters(P, min(len(P), int(len(P)*.55)), 3):
                c, d, s = P[g].mean(0), nrm(D[g].mean(0)), sc[g].mean()*(.85+.13*len(g))
                for j in range(3): dd = nrm(d*1.0+nrm(rng.normal(0, 1, 3))*.95); L = rng.uniform(.68, .93)*s; m.cards([c-dd*L*.42], [dd], [rng.normal(0, 1, 3)+UP], [L], 'piCl', seg=2, ws=1.12, fold=.45, sag=-.10, tint=T4(rng.uniform(.52, .66), .07, .26, n=1))
        else:
            for g in clusters(P, min(len(P), 430), 3):
                c, d = P[g].mean(0), nrm(D[g].mean(0)); 
                for j in range(2): dd = nrm(d+rng.normal(0, .35, 3)); L = rng.uniform(.75, 1.05)*(.75+.10*len(g))*min(1, H/11); m.cards([c-dd*L*.25], [dd], [rng.normal(0, 1, 3)+UP*.35], [L], 'biCl', seg=1, ws=1.25, fold=.25, sag=.22, tint=T4(rng.uniform(.30, .40), .08, .44, n=1))
    else:
        def tl(X, th): z = X[..., 2]; g = np.zeros(X.shape[:2]+(4,)); t = ss(.25*H, .5*H, z)[..., None] if pine else ss(.03*H, .16*H, z)[..., None]; g[..., :3] = lerp(np.array([.17, .115, .085]), np.array([.36, .165, .07]), t) if pine else lerp(np.array([.10, .085, .075]), np.array([.55, .52, .47]), t); return g
        lo_trunk(m, sk, (0, 0, 0), 4, 5, tint_fn=tl); col = tilecol('piA', 'piB') if pine else tilecol('biA', 'biB'); big = sorted([l for l in sk['limbs'] if l['o'] == 1], key=lambda l: -l['r'])[:14 if pine else 10]
        for l in big: m.tube(l['q'][::4] if len(l['q']) > 8 else l['q'][::3], np.array([l['r'], l['r']*.7, l['r']*.35])[:len(l['q'][::4])], 3, LO, tint=((.30, .14, .062) if pine else (.22, .19, .165))+(0,))
        for g in clusters(P, lok, 3):
            q = P[g]; c = q.mean(0); s = np.sqrt(q.var(0)+(.21 if pine else .20)**2)*1.42*size; h = (s[0]+s[1])/2; d = nrm(D[g].mean(0)*(.4 if pine else -.0)+UP*(1. if pine else .75)+nrm(np.r_[c[:2]-sk['tr'][0, :2], 0])*.8+rng.normal(0, .3, 3)); dome(m, c, (h, h*rng.uniform(.8, 1.1), s[2]*(1.15 if pine else 1.75)), d, col*gain*rng.uniform(.88, 1.12), rng, 3, .26 if pine else .42, .55)
    return m
# ---------------- snag, log, undergrowth
def snag_skel(H, seed):
    rng = np.random.default_rng(seed); tr, rr = stem(H*1.45, .24, rng, .18, .02, K=80); k = tr[:, 2] <= H; tr, rr = tr[k], rr[k]; br = []
    for i in range(92): z = H*rng.uniform(.13, .985); L = min(2.0, (H*1.45-z)*.15+.2)*rng.uniform(.25, 1.)**1.2+.12; p, _ = at(tr, [z/H]); br.append(limb(p[0], rng.uniform(0, 6.28), math.radians(rng.normal(-4, 10)), L, .007+.013*L, 7, rng, .24, -math.radians(rng.uniform(10, 45))))
    return dict(H=H, tr=tr, rr=rr, br=br, R=.24, seed=seed)
def snag_mesh(sk, lod):
    m = Mesh(); rng = np.random.default_rng(sk['seed']); H = sk['tr'][-1, 2]
    def tf(X, th): g = np.zeros(X.shape[:2]+(4,)); z = X[..., 2]; g[..., 0] = .34-.08*ss(0, 1, np.sin(z*1.7+th*2)); g[..., 2] = .55*np.exp(-np.maximum(z, 0)/.5); g[..., 3] = 1; return g
    if lod == 'lo':
        lo_trunk(m, sk, (.18, .165, .145), 4, 4)
        for b in sorted(sk['br'], key=lambda b: -b['L'])[:50]: m.tube(b['q'][[0, 3, 7]], np.array([b['r'], b['r']*.7, .004])*1.15, 3, LO, tint=(.17, .155, .135, 0))
    else:
        trunk(m, sk, lod, DEAD, 'dead_wood', .010, tf)
        for i in range(9): a = i/9*6.28+rng.normal(0, .2); c = sk['tr'][-1]; r = sk['rr'][-1]*.8; p = c+[r*math.cos(a), r*math.sin(a), -.15]; m.tube([p, p+[0, 0, .15+rng.uniform(.0, .25)], p+[rng.normal(0, .03), rng.normal(0, .03), rng.uniform(.45, .95)]], [.035, .026, .002], 4 if lod == 'hi' else 3, DEAD, tint=(.62, 0, 0, 1))
        for b in sk['br']: q = b['q'] if lod == 'hi' else b['q'][[0, 3, 7]]; m.tube(q, np.linspace(b['r'], .003, len(q)), 6 if lod == 'hi' else 3, DEAD, tint=(.46, 0, .08, 1), tile=.2)
        bb = [b for b in sk['br'] if b['L'] > .4]; n = 3 if lod == 'hi' else 1
        for j in range(n): P, T = [np.stack(z) for z in zip(*[(lambda r: (r[0][0], r[1][0]))(at(b['q'], [(.2, .45, .65)[j] if n > 1 else .3])) for b in bb])]; D = T+rng.normal(0, .5 if n > 1 else .15, T.shape)-UP*.3; m.cards(P, D, UP+rng.normal(0, .6, T.shape), np.array([b['L'] for b in bb])*(.5 if n > 1 else .8), 'dead', seg=2 if lod == 'hi' else 1, tint=T4(.5, 0, .1, n=len(bb)))
    return m
def log_mesh(lod):
    rng = np.random.default_rng(77); L = 6.8; n = 150 if lod == 'hi' else 6; x = np.linspace(-L/2, L/2, n+1); f = x/L+.5; r = .215-.095*f; P = np.c_[x, .10*np.sin(f*3.3), r*.80+.02*np.sin(f*6)]; m = Mesh()
    def tf(X, th):
        g = np.zeros(X.shape[:2]+(4,)); up = (X[..., 2]-P[:, None, 2])/r[:, None]; g[..., 0] = .47; g[..., 3] = 1; g[..., 2] = np.clip(.10+.62*ss(-.1, .9, up)*(.55+.45*np.sin(X[..., 0]*2.3+1)), 0, 1); return g
    if lod == 'lo': 
        c = np.array([.115, .105, .055]); m.tube(P, r, 7, LO, tint=(*c, 0), cap=True); m.tube([P[0]-[.02, 0, 0], P[0]+[.01, 0, 0]], [.01, r[0]], 7, LO, tint=(.27, .20, .13, 0))
    else:
        i = 100; m.tube(P[:i+1], r[:i+1], 40, BSP, relief=('bark_spruce', .020), tint_fn=lambda X, th: tf2(X, th, P[:i+1], r[:i+1])); m.tube(P[i-1:], r[i-1:]*.965, 36, DEAD, relief=('dead_wood', .018), tint_fn=lambda X, th: tf2(X, th, P[i-1:], r[i-1:]), cap=True)     # bark sloughed off the upper third
        c = P[0]; rr = np.linspace(r[0]*.99, .004, 7); m.tube([c+[.012*math.sin(q*2.2)-.0*q, 0, 0] for q in range(7)], rr, 40, DEAD, tint=(.62, 0, .12, 1), tile=.3)
        for a in rng.uniform(0, 6.28, 11): q = r[0]*rng.uniform(.25, .88); p = c+[0, q*math.cos(a), q*math.sin(a)]; m.tube([p+[.05, 0, 0], p-[rng.uniform(.01, .05), 0, 0], p-[rng.uniform(.05, .20)**1.3, 0, .01]], [.034, .026, .004], 5, DEAD, tint=(.64, 0, .05, 1))
    st = []
    for i in range(15 if lod == 'hi' else 6): t = rng.uniform(.12, .97); p, _ = at(P, [t]); a = rng.uniform(-.3, math.pi+.3); l = rng.uniform(.12, .75); d = np.array([rng.uniform(.0, .5), math.cos(a), max(-.1, math.sin(a))]); q = np.array([p[0], p[0]+d*(.1+l*.5), p[0]+d*(.1+l)+rng.normal(0, .05, 3)]); st.append(q); m.tube(q, [.024, .017, .006], 6 if lod == 'hi' else 3, DEAD if lod == 'hi' else LO, tint=(.5, 0, .1, 1) if lod == 'hi' else (.2, .18, .15, 0), cap=lod == 'hi')
    if lod == 'hi':                                                                                     # moss cushions and a few seedlings / ferns on the log
        t = rng.uniform(.03, .8, 1500); p, _ = at(P, t); a = rng.normal(math.pi/2, .62, 1500); R = np.interp(t, f, r)+.004; o = p+np.c_[np.zeros(1500), np.cos(a)*R, np.sin(a)*R]; keep = np.sin(o[:, 0]*2.3+1)+rng.normal(0, .35, 1500) > -.25; o, a = o[keep], a[keep]; d = np.c_[rng.normal(0, .5, len(o)), np.cos(a), np.sin(a)]
        blades(m, o, d, rng.uniform(.018, .05, len(o)), .008, np.array([.075, .110, .016]), rng, .3, 2)
        for q in st[:7]: m.cards([q[1]], [q[2]-q[1]], [UP], [.35], 'dead', tint=T4(.45, 0, .1, n=1))
    return m
def tf2(X, th, P, r):
    g = np.zeros(X.shape[:2]+(4,)); up = (X[..., 2]-P[:, None, 2])/r[:, None]; g[..., 0] = .47; g[..., 3] = 1; g[..., 2] = np.clip(.08+.66*ss(-.1, .9, up)*(.55+.45*np.sin(X[..., 0]*2.3+1)), 0, 1); return g
def blades(m, P, D, L, W, col, rng, tr=.35, seg=3, bend=.9, tipcol=None):
    """grass / moss blades: tapered opaque strips"""
    n = len(P); D = nrm(np.asarray(D, float)); L = np.broadcast_to(L, n); W = np.broadcast_to(W, n); S = nrm(np.cross(D, UP+rng.normal(0, .4, (n, 3)))); a = np.linspace(0, 1, seg+1); h = nrm(D*[1, 1, 0]+1e-4); C = P[:, None]+D[:, None]*(L[:, None]*a)[..., None]+(h[:, None]*.55-UP*.55)*(L[:, None]*bend*np.abs(rng.normal(.45, .28, (n, 1)))*a**2.2)[..., None]; w = (W[:, None]*(1-a**1.7)*.5+.0004)[..., None]
    V = np.stack([C-S[:, None]*w, C+S[:, None]*w], 2); i = np.arange(seg)[:, None]*2; q = np.c_[i, i+1, i+3, i+2]; Q = (q[None]+np.arange(n)[:, None, None]*(seg+1)*2).reshape(-1, 4); c0 = np.asarray(col)*rng.uniform(.7, 1.3, (n, 1)); c1 = c0*1.15 if tipcol is None else lerp(c0, np.asarray(tipcol), rng.uniform(0, 1, (n, 1))); c = c0[:, None]*(1-a[None, :, None])*(.55+.45*a[None, :, None])+c1[:, None]*a[None, :, None]; c = np.repeat(c[:, :, None], 2, 2)
    m.add(V.reshape(-1, 3), (0, 0), np.concatenate([c, np.full(c.shape[:3]+(1,), tr)], -1).reshape(-1, 4), quads=Q, mat=LO)
def grass_mesh(lod):
    rng = np.random.default_rng(88); m = Mesh(); n = 620 if lod == 'hi' else 54; r = .17*np.sqrt(rng.random(n)); a = rng.uniform(0, 6.28, n); P = np.c_[r*np.cos(a), r*np.sin(a), np.full(n, -.03)]; tilt = r/.17*.75+rng.normal(0, .16, n); D = np.c_[np.cos(a)*np.sin(tilt), np.sin(a)*np.sin(tilt), np.cos(tilt)]
    blades(m, P, D, rng.uniform(.26, .66, n), .0055 if lod == 'hi' else .017, (.078, .112, .026), rng, .38, 5 if lod == 'hi' else 2, tipcol=(.27, .215, .085)); k = 26 if lod == 'hi' else 5; a = rng.uniform(0, 6.28, k); P = np.c_[.09*np.cos(a), .09*np.sin(a), np.zeros(k)]; D = np.c_[np.cos(a)*.28, np.sin(a)*.28, np.ones(k)]; blades(m, P, D, rng.uniform(.65, .95, k), .003 if lod == 'hi' else .008, (.20, .17, .07), rng, .3, 4, .35, (.30, .22, .11))     # flowering stalks
    return m
def fern_mesh(lod):
    rng = np.random.default_rng(99); m = Mesh(); n = 21 if lod == 'hi' else 10; K = 7 if lod == 'hi' else 2; Cs, Ss, Us, L_ = [], [], [], []
    for i in range(n): L = rng.uniform(.62, .98)*(1 if i < n*.7 else .6); az = i*2.4+rng.normal(0, .2); e = math.radians(rng.uniform(58, 74)+(8 if i >= n*.7 else 0)); q = grow_line(np.array([.03*math.cos(az), .03*math.sin(az), -.01]), az, L, lambda t: e-math.radians(rng.uniform(70, 100))*t**1.4, 12, rng, .04); C, T = at(q, np.linspace(0, 1, K+1)); S, U = frame(T); r = rng.normal(0, .25); S, U = S*math.cos(r)+U*math.sin(r), U*math.cos(r)-S*math.sin(r); Cs.append(C); Ss.append(S); Us.append(U); L_.append(L)
    C, S, U, L = map(np.array, (Cs, Ss, Us, L_))
    if lod == 'hi': b0, b1 = bounds('fern', K); one = np.ones((n, 1)); m.strips(C, S, dict(hw=L*.25, b=one*b0), dict(b=one*b1), U, 'fern', .22, T4(rng.uniform(.27, .38, n), rng.uniform(0, .25, n), .42))
    else:
        col = tilecol('fern')
        for i in range(n):
            w = L[i]*.15; c = C[i]; V = [c[0], c[1], c[2]]; F = []
            for s in (1, -1): k = len(V); V += [c[0]*.45+c[1]*.55+S[i, 1]*s*w-U[i, 1]*.04, c[0]*.2+c[1]*.8+S[i, 1]*s*w*.5, c[1]*.7+c[2]*.3+S[i, 1]*s*w*.95-U[i, 1]*.03]; F += [(0, k, 1), (1, k, k+1), (1, k+1, k+2), (1, k+2, 2)]
            m.add(np.array(V), (0, 0), (*(col*rng.uniform(.85, 1.1)), .42), tris=F, mat=LO)
    return m
def juniper_mesh(seed, H, W, spread, lod):
    """a: upright pointed bush, b: low spreading mat"""
    rng = np.random.default_rng(seed); m = Mesh(); n = 46; st = []; tilt0 = .22 if not spread else 1.15
    for i in range(n): a = i*2.4+rng.normal(0, .3); f = math.sqrt((i+.5)/n); t = tilt0*f*rng.uniform(.7, 1.25)+.05; L = (H*(1-.35*f) if not spread else W*.62*(.5+.5*f))*rng.uniform(.75, 1.12); st.append(dict(q=grow_line(np.array([.10*f*math.cos(a), .10*f*math.sin(a), -.03]), a, L, lambda u: math.pi/2-t-(.35 if spread else -.05)*u+(.5*u**2 if spread else 0), 8, rng, .14), L=L, r=.012, f=f))
    col = tilecol('jun')
    if lod == 'hi':
        R = []
        for s in st:
            m.tube(s['q'], np.linspace(s['r'], .003, 9), 4, BSP, tint=(.45, 0, .1, 1), tile=.2)
            for t in np.arange(.08, 1.0, .042/s['L']): P, T = at(s['q'], [t]); D = nrm(T[0]*.75+nrm(rng.normal(0, 1, 3))*.85+UP*.35); L = rng.uniform(.20, .36)*(1.05-.35*t)*min(1, H+.25 if not spread else .95); R.append((*P[0], *D, *rng.normal(0, 1, 3), L, rng.uniform(.38, .55)))
            P, T = at(s['q'], [.9]); R.append((*P[0], *T[0], *rng.normal(0, 1, 3), .25, .55))
        R = np.array(R); m.cards(R[:, :3], R[:, 3:6], R[:, 6:9], R[:, 9], 'jun', seg=2, ws=1.1, fold=.4, sag=-.06, tint=T4(R[:, 10], .05, .24))
    else:
        for s in st[::2]:
            for t in ((.42, .92) if not spread else (.5, .95)): P, T = at(s['q'], [t]); w = (.15 if not spread else .22)*(1.15-.35*t); dome(m, P[0], (w, w, .30*(1 if not spread else .45)), T[0]*.7+UP*.5+rng.normal(0, .25, 3), col*rng.uniform(.85, 1.1), rng, 3, .24, .9)
    return m

# ================================================================= catalogue
SK = {}
def skel(k):
    if k not in SK:
        SK[k] = dict(spruce_young=lambda: spruce_skel(5.0, 11, .14, 1.55, 2.9, .12, .060, asym=.12, inter=(.17, .27), sweep=.05), spruce_mid=lambda: spruce_skel(14., 24, 1.0, 2.45, 6.4, .55, .150, gaps=.25, asym=.16, inter=(.25, .40)),
            spruce_old=lambda: spruce_skel(24., 37, 3.2, 3.05, 9.5, 1.0, .250, gaps=.45, asym=.20, inter=(.30, .48), sweep=.22), spruce_ragged=lambda: spruce_skel(27., 45, 6.0, 2.75, 9.0, 1.1, .270, gaps=1.4, asym=.30, inter=(.36, .60), sweep=.35, rag=.8),
            pine_a=lambda: pine_skel(15., 52, 4.6, 2.75, .165, False, 36, .22), pine_b=lambda: pine_skel(21., 63, 11.2, 3.7, .235, True, 34, .50), birch_a=lambda: birch_skel(9., 71, 1.9, 1.75, .075, 25, .28, .75), birch_b=lambda: birch_skel(14., 83, 3.4, 2.6, .125, 34, .42, 1.1),
            snag=lambda: snag_skel(16.5, 91), sapling=lambda: spruce_skel(1.35, 15, .05, .55, .95, .0, .016, asym=.12, inter=(.085, .14), sweep=.02))[k]()
    return SK[k]
LOK = dict(spruce_young=110, spruce_mid=160, spruce_old=172, spruce_ragged=172, sapling=52, pine_a=96, pine_b=100, birch_a=122, birch_b=124)
DESC = dict(spruce_young='Norway spruce, 5 m, open-grown, green to the ground', spruce_mid='Norway spruce, 14 m', spruce_old='Norway spruce, 24 m, sagging comb limbs', spruce_ragged='Norway spruce, 27 m, storm-worn with gaps and dead limbs', pine_a='Scots pine, 15 m', pine_b='Scots pine, 21 m, clear orange stem, flat crown', birch_a='Silver birch, 9 m', birch_b='Silver birch, 14 m, weeping', snag='Dead standing spruce, 16.5 m, broken top',
    sapling='Spruce sapling, 1.35 m', juniper_a='Juniper, upright, 1.8 m', juniper_b='Juniper, low and spreading', fern='Fern, 0.7 m', grass='Grass tussock, 0.6 m', log='Fallen spruce log, 6.8 m, mossy')
TREES = [k for k in DESC if k.split('_')[0] in ('spruce', 'pine', 'birch', 'snag')]; UNDER = [k for k in DESC if k not in TREES]
def make(k, lod):
    SHEEN[0] = float(lod == 'hi')
    if k.startswith('spruce') or k == 'sapling': return spruce_mesh(skel(k), lod, LOK[k])
    if k.startswith(('pine', 'birch')): return free_mesh(skel(k), lod, LOK[k])
    return {'snag': lambda: snag_mesh(skel(k), lod), 'log': lambda: log_mesh(lod), 'grass': lambda: grass_mesh(lod), 'fern': lambda: fern_mesh(lod), 'juniper_a': lambda: juniper_mesh(5, 1.8, .7, False, lod), 'juniper_b': lambda: juniper_mesh(6, .8, 1.9, True, lod)}[k]()
def cname(k, lod): return ('Tree_' if k in TREES else 'Under_')+k+'_'+lod
def build(kinds=None, lods=('hi', 'mid', 'lo'), M=None, verbose=True):
    """-> {collection name: object}; the collections are created but not linked to a scene"""
    M = M or ({m: bpy.data.materials[m] for m in (FOL, BSP, BPI, BBI, DEAD, LO)} if FOL in bpy.data.materials else materials()); out = {}
    for k in kinds or TREES+UNDER:
        for l in lods:
            if k in UNDER and l == 'mid': continue
            m = make(k, l); n = cname(k, l); o = m.object(n, M, smooth=True); c = bpy.data.collections.new(n); c.objects.link(o); out[n] = o
            if verbose: print(f'{n:28s} {m.tris_n():7d} tris  {o.dimensions.x:.1f} x {o.dimensions.y:.1f} x {o.dimensions.z:.1f}', flush=True)
    return out

# ================================================================= look-dev
def stage(front=False, exposure=0., sky=True):
    """the film's own sun (azimuth 11 deg, elevation 29 deg) and sky; front=True turns the sun behind the camera"""
    sys.dont_write_bytecode = True; sys.path.insert(0, ROOT_); bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene; import scene as S; S.HAZE_L = 1e9; S.build_world()
    if front: o = bpy.data.objects['Sun']; o.rotation_euler = Vector((-.62, -.60, .50)).to_track_quat('Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.diffuse_bounces = 3; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = exposure; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; return sc
def camera(sc, p, t, lens=50, ortho=None):
    cd = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', cd); sc.collection.objects.link(o); d = Vector(t)-Vector(p); o.location = p; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_end = 9000; cd.clip_start = .05
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    sc.camera = o; return o
def render(sc, path, w, h, spp): sc.render.resolution_x, sc.render.resolution_y = w, h; sc.cycles.samples = spp; sc.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); print(os.path.basename(path), 'render', round(time.time()-t, 1), 's', flush=True)
def ground(sc, fn=None, r=120., n=160, col=(.055, .060, .022)):
    g = np.linspace(-r, r, n); X, Y = np.meshgrid(g, g); Z = fn(X, Y) if fn else X*0; i = np.arange((n-1)*n).reshape(n-1, n)[:, :-1].ravel(); me = bpy.data.meshes.new('ground'); me.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], np.stack([i, i+1, i+n+1, i+n], 1).tolist()); me.shade_smooth()
    n_ = N('ground'); nz = n_('ShaderNodeTexNoise', {'Vector': n_('ShaderNodeNewGeometry').outputs['Position'], 'Scale': .35, 'Detail': 8.}).outputs[0]; n_('ShaderNodeOutputMaterial', {0: n_('ShaderNodeBsdfPrincipled', {'Base Color': n_.mix(n_('ShaderNodeMapRange', {0: nz, 1: .38, 2: .62}).outputs[0], col, (.13, .10, .058)), 'Roughness': 1.}).outputs[0]}); me.materials.append(n_.m); o = bpy.data.objects.new('ground', me); sc.collection.objects.link(o); return o
def put(sc, o, p, rz=0., s=1., tilt=0.): q = bpy.data.objects.new(o.name, o.data); q.location = p; q.rotation_euler = (tilt, 0, rz); q.scale = (s,)*3; sc.collection.objects.link(q); return q
MIX = dict(spruce_young=.15, spruce_mid=.24, spruce_old=.22, spruce_ragged=.07, pine_a=.07, pine_b=.06, birch_a=.07, birch_b=.07, snag=.03)
def scatter(n, r, seed, dmin=2.6):
    """irregular stand: clumps, gaps, size classes; keeps crowns apart"""
    rng = np.random.default_rng(seed); P = []; K = []
    while len(P) < n:
        p = rng.uniform(-r, r, 2)
        if math.sin(p[0]*.07+1)*math.sin(p[1]*.09)+rng.normal(0, .35) < -.45: continue
        k = rng.choice(list(MIX), p=np.array(list(MIX.values()))/sum(MIX.values())); d = dmin*(.55 if k in ('spruce_young', 'birch_a', 'snag') else 1)
        if P and np.min(np.hypot(*(np.array(P)-p).T)) < d: continue
        P.append(p); K.append(k)
    return np.array(P), K, rng
def test(view, w=900, spp=24):
    v, *a = view.split(':'); t0 = time.time()
    if v == 'hero':
        k = a[0]; sc = stage(front=len(a) > 2 and a[2] == 'front'); O = build([k], [a[1] if len(a) > 1 else 'hi']); o = list(O.values())[0]; put(sc, o, (0, 0, 0), .4); ground(sc); camera(sc, (1.2, -6, 1.6), (0, 0, 2.5), 24); render(sc, f'{HERE}/t/hero_{k}.png', int(w*.8), w, spp)
    if v == 'whole':                                                                                    # one kind, three levels, side and top
        k = a[0]; back = len(a) > 1 and a[1] == 'back'; sc = stage(front=not back); O = build([k]); H = max(o.dimensions.z for o in O.values()); g = max(max(o.dimensions.x, o.dimensions.y) for o in O.values())*1.12; n = len(O)
        for i, o in enumerate(O.values()): put(sc, o, ((i-(n-1)/2)*g, 0, 0))
        ground(sc); camera(sc, (0, -90, H*.5+6), (0, 0, H*.49), ortho=max(g*n, H*1.08*1.3)*1.02); W = max(g*n, H*1.08*1.3)*1.02; render(sc, f'{HERE}/t/whole_{k}.png', w, int(w*H*1.10/W), spp); camera(sc, (0, -.01, 90), (0, 0, 0), ortho=g*n); render(sc, f'{HERE}/t/top_{k}.png', w, int(w/n), spp)
    if v == 'cal':                                                                                      # numbers: do mid and lo match hi in coverage and colour, lit from the front, the back and seen from above?
        res = {}; sc = stage(); sun = bpy.data.objects['Sun']; back = sun.rotation_euler.copy(); front = Vector((-.62, -.60, .50)).to_track_quat('Z', 'Y').to_euler(); sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.cycles.use_denoising = False; sc.render.image_settings.file_format = 'OPEN_EXR'; ks = a[0].split(',')
        for k in ks:
            O = build([k], ('hi', 'mid', 'lo') if 'nohi' not in a else ('mid', 'lo'))
            for m in (bpy.data.materials[FOL], bpy.data.materials[LO]):                                # switch the per-instance colour off, it would hide the differences
                for l in list(m.node_tree.links):
                    if l.to_node.type == 'HUE_SAT' and l.to_socket.name in ('Hue', 'Saturation', 'Value'): q = l.to_socket; m.node_tree.links.remove(l); q.default_value = dict(Hue=.498, Saturation=.95, Value=1.)[q.name]
                    elif l.from_node.type == 'MATH' and l.to_node.type == 'MIX' and l.to_socket.name == 'Factor' and l.to_node.inputs[6].links and l.to_node.inputs[6].links[0].from_node.type == 'HUE_SAT': q = l.to_socket; m.node_tree.links.remove(l); q.default_value = 0
            for nm, o in O.items():
                q = put(sc, o, (0, 0, 0)); H = o.dimensions.z; W = max(o.dimensions.x, o.dimensions.y)*1.05
                for light, vw in (('front', 'side'), ('back', 'side'), ('front', 'top')):
                    sun.rotation_euler = front if light == 'front' else back
                    if vw == 'side': camera(sc, (0, -90, H/2+3), (0, 0, H/2), ortho=max(H*1.04, W)); wh = (int(w*W/max(H*1.04, W)), w)
                    else: camera(sc, (0, -.01, 90), (0, 0, 0), ortho=W); wh = (w//2, w//2)
                    sc.render.resolution_x, sc.render.resolution_y = wh; sc.cycles.samples = spp; sc.render.filepath = HERE+'/t/cal.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(HERE+'/t/cal.exr'); px = np.array(im.pixels[:]).reshape(-1, 4); bpy.data.images.remove(im); al = px[:, 3].sum(); print(f'{nm:26s}{light:6s}{vw:5s} cover {al/len(px)*W:.3f}  rgb', np.round(px[:, :3].sum(0)/al, 4), flush=True)
                bpy.data.objects.remove(q)
    if v == 'line':
        lod = a[0]; ks = a[1].split(',') if len(a) > 1 else TREES; sc = stage(front=True); O = build(ks, [lod]); x = 0; H = max(o.dimensions.z for o in O.values())
        for o in O.values(): d = max(o.dimensions.x, o.dimensions.y); put(sc, o, (x+d/2, 0, 0)); x += d*1.06
        ground(sc); camera(sc, (x/2, -90, H*.5+5), (x/2, 0, H*.48), ortho=x*1.02); render(sc, f'{HERE}/t/line_{lod}.png', w, int(w*(H*1.12)/(x*1.02)), spp)
    if v in ('slope', 'above'):
        sc = stage(); O = build(TREES, ['mid', 'lo'], verbose=False); P, K, rng = scatter(400, 62, 5); hz = lambda x, y: (y+62)*.42+3.5*np.sin(x*.06+1)+2.*np.sin(y*.09+x*.03); ground(sc, lambda x, y: hz(x, y), 75, 90); cam = Vector((8, -112, 24)); q = 0
        for p, k in zip(P, K): z = float(hz(*p)); lod = 'mid' if (Vector((*p, z))-cam).length < 105 else 'lo'; q += lod == 'mid'; put(sc, O[cname(k, lod)], (*p, z), rng.uniform(0, 6.28), rng.gamma(30, 1/30.), rng.normal(0, .02))
        print('mid', q, 'of', len(P), 'setup', round(time.time()-t0, 1))
        if v == 'slope': camera(sc, cam, (0, 0, 24), 35); render(sc, f'{HERE}/t/slope.png', w, int(w*.62), spp)
        else: camera(sc, (0, -1, 200), (0, 0, 20), 50); render(sc, f'{HERE}/t/above.png', w, int(w*.75), spp)
    if v == 'grove':                                                                                    # speed check: 60 x 60 m, 150 lo trees
        sc = stage(); O = build(TREES, [a[0] if a else 'lo'], verbose=False); P, K, rng = scatter(150, 30, 8, 2.4); ground(sc, None, 60, 20)
        for p, k in zip(P, K): put(sc, O[cname(k, a[0] if a else 'lo')], (*p, 0), rng.uniform(0, 6.28), rng.gamma(30, 1/30.))
        camera(sc, (0, -110, 34), (0, 0, 9), 50); render(sc, f'{HERE}/t/grove.png', w, int(w*.6), spp)
    if v == 'under':
        sc = stage(front=len(a) > 0 and 'front' in a); l = 'lo' if 'lo' in a else 'hi'; O = build(UNDER, [l]); ground(sc); X = dict(sapling=(-3.6, .6), juniper_a=(-2.3, .9), juniper_b=(-.4, 1.6), fern=(1.2, -.5), grass=(2.1, -.9), log=(1.6, 1.1))
        for k, p in X.items(): put(sc, O[cname(k, l)], (*p, 0), .25 if k == 'log' else 0)
        camera(sc, (.0, -5.2, 1.5), (-.1, .6, .55), 30); render(sc, f'{HERE}/t/under_{l}.png', w, int(w*.5), spp)
# ================================================================= the deliverable
def haze_socket(mat):
    """where distance haze belongs: INSIDE the alpha cut-out for `Tree foliage` (otherwise the empty parts of the cards would glow), at the output for everything else"""
    n = mat.node_tree.nodes; return n['Alpha cut'].inputs[2] if 'Alpha cut' in n else next(q for q in n if q.type == 'OUTPUT_MATERIAL').inputs[0]
def studio(sc):
    """neutral light, floor and camera, all outside the asset collections"""
    c = bpy.data.collections.new('Studio (not part of the asset)'); sc.collection.children.link(c); w = bpy.data.worlds.new('Studio sky'); sc.world = w; b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value = (.55, .64, .76, 1); b.inputs[1].default_value = .9
    if not any(l.to_node.type == 'OUTPUT_WORLD' for l in w.node_tree.links): o = next((n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD'), None) or w.node_tree.nodes.new('ShaderNodeOutputWorld'); w.node_tree.links.new(b.outputs[0], o.inputs[0])
    L = bpy.data.lights.new('Key', 'SUN'); L.energy = 4.5; L.angle = .02; L.color = (1, .93, .84); o = bpy.data.objects.new('Key', L); o.rotation_euler = Vector((-.55, -.62, .56)).to_track_quat('Z', 'Y').to_euler(); c.objects.link(o)
    g = ground(sc, None, 90, 2, (.10, .10, .085)); sc.collection.objects.unlink(g); c.objects.link(g); g.name = 'Floor'; return c
def save(path=HERE+'/Valley trees.blend'):
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene; sc.name = 'Valley trees'; O = build(); st = studio(sc); lib = bpy.data.collections.new('Assets'); sc.collection.children.link(lib); tri = {}
    for n, o in O.items():
        c = o.users_collection[0]; lib.children.link(c); k, l = n.split('_', 1)[1].rsplit('_', 1); o.data.calc_loop_triangles(); tri[n] = len(o.data.loop_triangles); c.asset_mark(); c.asset_data.description = f"{DESC[k]}. {dict(hi='Hero version, for closer than about 40 m', mid='Mid version, about 40 to 150 m', lo='Low version, opaque, for 150 m and beyond')[l] if k in TREES else dict(hi='Hero version', lo='Low version, opaque')[l]}. {tri[n]:,} triangles."; c.asset_data.author = 'Valley run'; [c.asset_data.tags.new(t) for t in ('tree' if k in TREES else 'undergrowth', l)]
    bpy.context.view_layer.layer_collection.children['Assets'].exclude = True; x0 = {}
    for r, l in enumerate(('hi', 'mid', 'lo')):                                                         # showroom: linked instances in rows, hero trees in front
        x = -34.
        for k in TREES: o = O[cname(k, 'hi')]; d = max(o.dimensions.x, o.dimensions.y); e = bpy.data.objects.new(f'Show {cname(k, l)}', None); e.instance_type = 'COLLECTION'; e.instance_collection = O[cname(k, l)].users_collection[0]; e.location = (x+d/2, 14*r, 0); e.empty_display_size = .5; st.objects.link(e); x += d*1.25+1.
    for r, l in enumerate(('hi', 'lo')):
        x = -9.
        for k in UNDER: o = O[cname(k, 'hi')]; d = max(o.dimensions.x, .8); e = bpy.data.objects.new(f'Show {cname(k, l)}', None); e.instance_type = 'COLLECTION'; e.instance_collection = O[cname(k, l)].users_collection[0]; e.location = (x+d/2, -13-3*(1-r), 0); e.empty_display_size = .3; st.objects.link(e); x += d*1.2+.6
    cam = camera(sc, (0, -52, 9), (0, 0, 10.5), 26); sc.collection.objects.unlink(cam); st.objects.link(cam); cam.name = 'View'
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = 96; c.use_denoising = True; c.max_bounces = 6; c.transparent_max_bounces = 24; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    for im in bpy.data.images:
        if im.source == 'FILE' and not im.packed_file: im.pack()
    for m in list(bpy.data.materials):
        if m.name != 'ground' and not m.users: m.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True); json.dump(tri, open(HERE+'/t/tris.json', 'w'), indent=0); print('saved', round(os.path.getsize(path)/1e6, 1), 'MB', sum(tri.values()), 'tris in total', flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'save': save()
    if a[0] == 'test':
        for v in a[1].split('+'): test(v, *(int(x) for x in a[2:]))
