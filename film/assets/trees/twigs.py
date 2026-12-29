"""Stage 1 of trees.py: builds real twigs needle by needle / leaf by leaf, renders them from above into one shared 4096 x 2048 atlas
(colour + alpha, camera-space normal), and paints four tiling bark textures (RGB colour, A = relief height). All original, nothing downloaded."""
import bpy, math, numpy as np, os, sys, time, addon_utils
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = HERE+'/tex/'; TMP = HERE+'/tex/tiles/'; os.makedirs(TMP, exist_ok=True)
TW, TH = 1024, 512                                      # one tile, always 2:1, base of the twig at the left, tip at the right
LAYOUT = [['spA', 'spB', 'spC', 'spCurt'], ['boA', 'boB', 'boC', 'dead'], ['biA', 'biB', 'biCl', 'fern'], ['piA', 'piB', 'piCl', 'jun']]
SIZE = dict(spA=.5, spB=.5, spC=.5, spCurt=2., boA=2.2, boB=2.2, boC=1.5, dead=.8, biA=.5, biB=.5, biCl=1.1, fern=.8, piA=.46, piB=.46, piCl=1.0, jun=.4)
TILES = {k: (c/4, 1-(r+1)/4, (c+1)/4, 1-r/4) for r, row in enumerate(LAYOUT) for c, k in enumerate(row)}      # u0, v0, u1, v1
nrm = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

class Geo:
    """vertex/triangle soup with a colour per vertex"""
    def __init__(s): s.v = []; s.f = []; s.c = []; s.n = 0
    def add(s, v, f, c): v = np.asarray(v, float).reshape(-1, 3); s.v.append(v); s.f.append(np.asarray(f, int).reshape(-1, 3)+s.n); s.c.append(np.broadcast_to(c, (len(v), 3))); s.n += len(v)
    def mesh(s, name):
        v, f, c = np.concatenate(s.v).astype(np.float32), np.concatenate(s.f).astype(np.int32), np.concatenate(s.c); me = bpy.data.meshes.new(name)
        me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32)*3); me.update(calc_edges=True)
        a = me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.clip(c, 0, 1), np.ones(len(c))].astype(np.float32).ravel()); me.shade_smooth(); return me
def spindles(g, P, D, L, W, col, tip=None, k=3, flat=1., base=.55):
    """needles: k-sided spindles from P along unit D, length L, width W; one colour each"""
    n = len(P); L = np.broadcast_to(L, n)[:, None]; W = np.broadcast_to(W, n)[:, None]; a = nrm(np.cross(D, np.array([.13, .21, .97]))); b = np.cross(D, a); V = []
    for t, w in ((0, base), (.45, 1.), (.85, .7)):
        for j in range(k): th = 2*math.pi*j/k+.5; V.append(P+D*L*t+(a*math.cos(th)+b*math.sin(th)*flat)*W*.5*w)
    V.append(P+D*L); V = np.stack(V, 1); m = 3*k+1; F = []
    for r in range(2):
        for j in range(k): p, q = r*k+j, r*k+(j+1) % k; F += [(p, q, q+k), (p, q+k, p+k)]
    F += [(2*k+j, 2*k+(j+1) % k, 3*k) for j in range(k)]; F = (np.array(F)[None]+np.arange(n)[:, None, None]*m).reshape(-1, 3)
    c = np.repeat(np.asarray(col)[:, None], m, 1); c = c.copy(); c[:, -1] = c[:, -1]*(1.25 if tip is None else tip); g.add(V.reshape(-1, 3), F, c.reshape(-1, 3))
def stick(g, pts, r, col, k=5):
    pts = np.asarray(pts, float); n = len(pts); r = np.broadcast_to(r, n); T = nrm(np.gradient(pts, axis=0)); a = nrm(np.cross(T, np.array([.1, .2, .97]))); b = np.cross(T, a); th = np.arange(k)*2*math.pi/k
    V = pts[:, None]+(a[:, None]*np.cos(th)[None, :, None]+b[:, None]*np.sin(th)[None, :, None])*r[:, None, None]; F = []
    for i in range(n-1):
        for j in range(k): p, q = i*k+j, i*k+(j+1) % k; F += [(p, q, q+k), (p, q+k, p+k)]
    g.add(V.reshape(-1, 3), F, col)
def path(p, az, L, rng, n=8, wob=.12, z=0., curl=0.):
    a = az+np.cumsum(rng.normal(0, wob/math.sqrt(n), n))+curl*np.linspace(0, 1, n); s = L/n; q = np.zeros((n+1, 3)); q[0] = p; q[1:, 0] = p[0]+np.cumsum(np.cos(a)*s); q[1:, 1] = p[1]+np.cumsum(np.sin(a)*s); q[1:, 2] = p[2]+np.linspace(0, 1, n)*z+np.cumsum(rng.normal(0, .02*s, n)); return q
def along(q, s):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s = np.asarray(s)*d[-1]; P = np.stack([np.interp(s, d, q[:, i]) for i in range(3)], -1); G = np.gradient(q, axis=0); T = nrm(np.stack([np.interp(s, d, G[:, i]) for i in range(3)], -1)); return P, T, d[-1]
def needles(g, q, rng, dens, L, W, col, ang=(35, 75), t0=0., var=.22, droop=0., updim=.6, forward=None):
    """clothe a shoot with needles all round, denser on top, pointing forward"""
    _, _, ln = along(q, [0.]); n = max(4, int(ln*(1-t0)*dens)); s = np.sort(rng.uniform(t0, 1, n)); P, T, _ = along(q, s); up = np.array([0, 0, 1.]); S = nrm(np.cross(T, up)); U = np.cross(S, T); ph = rng.uniform(0, 2*math.pi, n); ph = np.where((np.sin(ph) < -.3) & (rng.random(n) < .5), -ph, ph)
    a = np.radians(rng.uniform(ang[0], ang[1], n))*(1-.55*np.clip((s-.85)/.15, 0, 1)); D = nrm(T*np.cos(a)[:, None]+(S*np.cos(ph)[:, None]+U*(np.sin(ph)*updim)[:, None])*np.sin(a)[:, None]+np.array([0, 0, -droop])); l = L*rng.uniform(.72, 1.1, n)*np.clip(.55+(1-s)*6, 0, 1)*np.clip(.6+(s-t0)*8, 0, 1)
    c = np.asarray(col)*rng.uniform(1-var, 1+var, (n, 1))*(1+rng.normal(0, .06, (n, 3))); spindles(g, P, D, l, W, c)
BARK = np.array([.115, .070, .040])
def spruce_spray(rng, L=.5, dens=1500, wide=.115, old=0.):
    """flat lateral branchlet with 2nd and 3rd order shoots"""
    g = Geo(); ax = path((0, 0, 0), 0, L*.965, rng, 14, .10, curl=rng.uniform(-.08, .08)); stick(g, ax, np.linspace(.0024, .0008, len(ax)), BARK); G0, G1 = np.array([.030, .056, .017]), np.array([.066, .105, .026]); needles(g, ax, rng, dens*.9, .017, .0013, G0*1.05, t0=.10)
    ts = np.arange(.05, .93, .028/L*.5*1.05); side = 1
    for t in ts:
        side = -side; t = t+rng.normal(0, .006)
        if rng.random() < .05+old: continue
        P, T, _ = along(ax, [np.clip(t, .02, .96)]); l = (wide*(1-t**2.2)**.8*min(1, .50+t*2.2)+.014)*rng.uniform(.70, 1.16); az = math.atan2(T[0, 1], T[0, 0])+side*math.radians(rng.uniform(42, 60)); q = path(P[0]+[0, 0, rng.uniform(-.004, .006)], az, l, rng, 6, .14, z=rng.uniform(-.012, .008), curl=-side*.25)
        stick(g, q, np.linspace(.0012, .0006, len(q)), BARK*1.15, 4); y = rng.uniform(.0, .55); needles(g, q, rng, dens, .0155, .0013, G0*(1-y)+G1*y)
        if l > .055:
            for t2 in np.arange(.28, .82, .017/l):
                sd = rng.choice([-1, 1]); P2, T2, _ = along(q, [t2]); l2 = l*.42*(1-t2*.7)*rng.uniform(.6, 1.2)
                if l2 < .014: continue
                q2 = path(P2[0], math.atan2(T2[0, 1], T2[0, 0])+sd*math.radians(rng.uniform(38, 55)), l2, rng, 4, .1, z=rng.uniform(-.006, .006)); stick(g, q2, .0006, BARK*1.2, 3); y = rng.uniform(.25, 1.); needles(g, q2, rng, dens, .0135, .0012, G0*(1-y)+G1*y)
    return g
def pine_spray(rng, L=.46, shoots=6, spread=.9):
    """Scots pine: bare brown twig, long paired needles only on the last two or three years"""
    g = Geo(); ax = path((0, 0, 0), 0, L*.70, rng, 10, .16); stick(g, ax, np.linspace(.0042, .0024, len(ax)), BARK*1.2); ends = [(ax, .42, 1.)]
    for i in range(shoots):
        t = .35+.62*(i+.5)/shoots; P, T, _ = along(ax, [t]); sd = 1 if i % 2 else -1; l = L*rng.uniform(.20, .34)*(1.1-.35*t); q = path(P[0], math.atan2(T[0, 1], T[0, 0])+sd*rng.uniform(.45, .95)*spread, l, rng, 6, .15, z=rng.uniform(-.01, .02), curl=-sd*.35); stick(g, q, np.linspace(.0026, .0018, len(q)), BARK*1.35); ends.append((q, rng.uniform(.12, .3), 1.))
    for q, t0, d in ends:
        c = np.array([.046, .078, .036])*rng.uniform(.85, 1.2); needles(g, q, rng, 2000*d, .052, .00165, c, ang=(24, 62), t0=t0, updim=.75, droop=.05); needles(g, q[-3:], rng, 2600, .044, .0016, c*1.25, ang=(10, 38), updim=.8)
    return g
def leaf(g, P, D, N, L, col, rng):
    """birch leaf: triangular-ovate, toothed, folded along the midrib"""
    S = np.cross(N, D); a = np.array([0, .04, .13, .22, .31, .40, .50, .60, .70, .80, .90, 1.]); w = np.array([0, .16, .345, .415, .405, .375, .325, .265, .20, .13, .065, 0]); V = [P+D*L*t for t in a]; k = len(a)
    for sd in (1, -1):
        for i in range(1, k-1): z = 1.05 if i % 2 else .93; V.append(P+D*L*(a[i]+.02*z)+S*sd*w[i]*L*z+N*L*(.10*w[i]/.4-.06*a[i]))
    F = []
    for s in range(2):
        r = [0]+[k+s*(k-2)+i for i in range(k-2)]+[k-1]
        for i in range(k-1):
            q = [(i, i+1, r[i+1]), (i, r[i+1], r[i])]; F += [t if s else t[::-1] for t in q if len(set(t)) == 3]
    V = np.array(V); c = np.repeat(np.asarray(col)[None], len(V), 0); c[:k] *= 1.22; g.add(V, F, c)
def birch_spray(rng, L=.5, sub=7, step=.021, Lf=.047):
    g = Geo(); ax = path((0, 0, 0), 0, L*.93, rng, 14, .16); br = np.array([.085, .050, .035]); stick(g, ax, np.linspace(.0017, .0006, len(ax)), br); tw = [(ax, .06)]
    for i in range(sub):
        t = .06+.72*(i+rng.uniform(.1, .9))/sub; P, T, _ = along(ax, [t]); sd = 1 if i % 2 else -1; l = L*rng.uniform(.16, .36)*(1.15-t*.8); q = path(P[0], math.atan2(T[0, 1], T[0, 0])+sd*rng.uniform(.4, .85), l, rng, 7, .2, z=rng.uniform(-.05, .05), curl=-sd*rng.uniform(.1, .5)); stick(g, q, np.linspace(.001, .0005, len(q)), br, 4); tw.append((q, .1))
    for q, t0 in tw:
        ln = along(q, [0])[2]
        for j, t in enumerate(np.arange(t0, 1.0, step/ln)):
            P, T, _ = along(q, [min(t, 1)]); sd = 1 if j % 2 else -1; az = math.atan2(T[0, 1], T[0, 0])+sd*rng.uniform(.5, 1.25)*(1 if t < .95 else .1); D = nrm(np.array([math.cos(az), math.sin(az), rng.uniform(-.55, .25)])); l = Lf*rng.uniform(.62, 1.12); pe = l*.42; stick(g, [P[0], P[0]+D*pe], .0005, br*1.8, 3)
            N = nrm(np.array([rng.normal(0, .42), rng.normal(0, .42), 1.])); N = nrm(N-D*(N@D)); y = rng.uniform(0, 1); leaf(g, P[0]+D*pe, D, N, l, (np.array([.050, .098, .020])*(1-y)+np.array([.100, .150, .030])*y)*rng.uniform(.85, 1.15), rng)
    return g
def fern_frond(rng, L=.8):
    g = Geo(); ax = path((0, 0, 0), 0, L*.98, rng, 20, .10); stick(g, ax, np.linspace(.0028, .0006, len(ax)), (.13, .12, .035)); n = 34
    for i in range(n):
        t = .10+.89*i/n; P, T, _ = along(ax, [t]); l = L*.165*math.sin(math.pi*min(1, (.10+.90*(1-t)**.85)))**.75*(1 if t > .2 else .55+2.2*(t-.0))*rng.uniform(.88, 1.08)+.004
        for sd in (1, -1):
            az = math.atan2(T[0, 1], T[0, 0])+sd*math.radians(70-14*t+rng.normal(0, 4)); q = path(P[0], az, l, rng, 6, .06, z=rng.uniform(-.03, .0), curl=-sd*.22); stick(g, q, .0005, (.11, .13, .03), 3); m = max(3, int(l/.0062)); s = np.linspace(.04, .97, m); Q, TT, _ = along(q, s); y = rng.uniform(.0, 1); c0 = np.array([.062, .120, .022])*(1-y*.6)+np.array([.115, .165, .035])*y*.6
            for s2 in (1, -1):
                S = np.cross(TT, [0, 0, 1.])*s2; D = nrm(S+TT*.45+np.array([0, 0, -.12])); ll = .0195*(1-s**1.6)*min(1, l/.09)+.0035; spindles(g, Q, D, ll, .0068*(1-s*.45), c0*rng.uniform(.8, 1.2, (m, 1)), tip=1., flat=.12, base=.95)
    return g
def juniper_spray(rng, L=.4):
    g = Geo(); ax = path((0, 0, 0), 0, L*.95, rng, 12, .14); stick(g, ax, np.linspace(.0028, .001, len(ax)), BARK*1.3); tw = [(ax, .15)]
    for i in range(17):
        t = .06+.86*i/17; P, T, _ = along(ax, [t]); sd = 1 if i % 2 else -1; l = L*rng.uniform(.18, .38)*(1.1-t*.75); q = path(P[0], math.atan2(T[0, 1], T[0, 0])+sd*rng.uniform(.4, .75), l, rng, 6, .12, z=rng.uniform(-.02, .03), curl=-sd*.4); stick(g, q, .001, BARK*1.4, 4); tw.append((q, .03))
    for q, t0 in tw: y = rng.uniform(0, 1); needles(g, q, rng, 1500, .0125, .0015, np.array([.052, .078, .044])*(1-y)+np.array([.090, .118, .062])*y, ang=(42, 80), t0=t0, updim=.85)
    return g
def dead_twig(rng, L=.8):
    g = Geo(); G = np.array([.21, .185, .155])
    def rec(p, az, l, r, o):
        q = path(p, az, l, rng, 9, .32, z=rng.uniform(-.03, .03)); stick(g, q, np.linspace(r, r*.4, len(q)), G*rng.uniform(.6, 1.1), 5)
        lc = rng.random(4) < .5                                                                          # beard lichen: pale hanging threads and crusts
        for t in rng.uniform(.1, 1, int(l*70)): P, T, _ = along(q, [t]); a = rng.uniform(0, 6.28); m = rng.integers(3, 8); P = np.repeat(P, m, 0); D = nrm(np.c_[np.cos(a+rng.normal(0, .8, m)), np.sin(a+rng.normal(0, .8, m)), rng.normal(0, .4, m)]); spindles(g, P, D, rng.uniform(.004, .016, m), .0016, np.array([.23, .27, .17])*rng.uniform(.7, 1.2, (m, 1)))
        if o < 3:
            n = {0: 13, 1: 5, 2: 3}[o]
            for i in range(n):
                t = .1+.86*(i+rng.random())/n; P, T, _ = along(q, [t]); rec(P[0], math.atan2(T[0, 1], T[0, 0])+rng.choice([-1, 1])*rng.uniform(.5, 1.15), l*rng.uniform(.20, .46)*(1.15-t*.6), r*.5, o+1)
    rec((0, 0, 0), 0, L*.93, .0042, 0); return g

def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = 24; c.use_denoising = False; c.max_bounces = 1; c.use_adaptive_sampling = False; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.2
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.render.resolution_x, sc.render.resolution_y = TW, TH; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '16'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
    m = {}
    for k in ('col', 'nor'):
        a = bpy.data.materials.new(k); t = a.node_tree; t.nodes.clear(); L = t.links.new; em = t.nodes.new('ShaderNodeEmission'); o = t.nodes.new('ShaderNodeOutputMaterial'); L(em.outputs[0], o.inputs[0])
        if k == 'col':
            at = t.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'C'; ao = t.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples = 4; ao.inputs['Distance'].default_value = .035; mx = t.nodes.new('ShaderNodeMapRange'); L(ao.outputs['AO'], mx.inputs[0]); mx.inputs[3].default_value = .52; mx.inputs[4].default_value = 1.10; vm = t.nodes.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L(at.outputs['Color'], vm.inputs[0]); L(mx.outputs[0], vm.inputs['Scale']); L(vm.outputs[0], em.inputs[0])
        else:
            ge = t.nodes.new('ShaderNodeNewGeometry'); vm = t.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'; L(ge.outputs['Normal'], vm.inputs[0]); vm.inputs[1].default_value = (.5,)*3; vm.inputs[2].default_value = (.5,)*3; L(vm.outputs[0], em.inputs[0])
        m[k] = a
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; o = bpy.data.objects.new('c', cd); sc.collection.objects.link(o); o.location = (0, 0, 5); sc.camera = o; return sc, m
def rd(path): im = bpy.data.images.load(path); a = np.array(im.pixels[:], np.float32).reshape(TH, TW, 4); bpy.data.images.remove(im); return a      # row 0 = bottom
def shoot(sc, mats, name, insts):
    """insts: list of (mesh, matrix)"""
    S = SIZE[name]; sc.camera.data.ortho_scale = S; sc.camera.location = (S/2, 0, 5); obs = []
    for me, M in insts: o = bpy.data.objects.new(name, me); o.matrix_world = M; sc.collection.objects.link(o); obs.append(o)
    out = {}
    for k, m in mats.items():
        for me in {i[0].name: i[0] for i in insts}.values(): me.materials.clear(); me.materials.append(m)
        sc.render.filepath = TMP+f'{name}_{k}.exr'; bpy.ops.render.render(write_still=True); out[k] = rd(sc.render.filepath); os.remove(sc.render.filepath)
    for o in obs: bpy.data.objects.remove(o)
    np.savez_compressed(TMP+name+'.npz', c=out['col'].astype(np.float16), n=out['nor'][..., :3].astype(np.float16)); print(name, 'alpha', round(float((out['col'][..., 3] > .5).mean()), 3), flush=True)
def tiles(only=None):
    from mathutils import Matrix, Vector, Euler; sc, mats = scene(); I = Matrix.Identity(4); R = lambda s: np.random.default_rng(s); W = lambda k: only is None or k in only
    sp = [spruce_spray(R(1)).mesh('a'), spruce_spray(R(2), wide=.10).mesh('b'), spruce_spray(R(3), wide=.092, dens=1250, old=.10).mesh('c')]
    for k, me in zip(('spA', 'spB', 'spC'), sp):
        if W(k): shoot(sc, mats, k, [(me, I)])
    def T(p, az, s, tilt=0., roll=0.): return Matrix.Translation(p) @ Euler((roll, tilt, az)).to_matrix().to_4x4() @ Matrix.Scale(s, 4)
    def bough(rng, L, wmax, step, sc_=1.):
        g = Geo(); ax = path((0, 0, 0), 0, L*.90, rng, 16, .10); stick(g, ax, np.linspace(.013*sc_, .003, len(ax)), BARK*1.1, 6); l = [(g.mesh('ax'), I)]; sd = 1
        for t in np.arange(.05, 1., step):
            sd = -sd; P, D, _ = along(ax, [min(t, .995)]); ll = wmax*min(1, .42+t*1.7)*(1-t**2.4)**.75*rng.uniform(.72, 1.14)+.13; l.append((sp[rng.integers(0, 3)], T(P[0]+[0, 0, rng.uniform(-.05, .03)], math.atan2(D[0, 1], D[0, 0])+sd*math.radians(rng.uniform(46, 64)*(1-.45*t)), ll/.5, rng.uniform(.0, .30), rng.normal(0, .3))))
        l.append((sp[0], T(ax[-2], 0, .5, 0, 0))); return l
    if W('boA'): shoot(sc, mats, 'boA', bough(R(11), 2.2, .53, .038))
    if W('boB'): shoot(sc, mats, 'boB', bough(R(12), 2.2, .49, .044))
    if W('boC'): shoot(sc, mats, 'boC', bough(R(13), 1.5, .33, .042, .7))
    if W('spCurt'):                                                                                     # hanging comb twigs seen from the side; branch runs along the top edge
        rng = R(14); g = Geo(); ax = path((0, .455, 0), 0, 1.97, rng, 16, .03); stick(g, ax, np.linspace(.012, .004, len(ax)), BARK, 6); l = [(g.mesh('ax'), I)]
        for t in np.arange(.02, .99, .028): P, D, _ = along(ax, [t]); ll = (.16+.66*(math.sin(math.pi*min(1, .12+t*.88)**.8)**.7)*rng.uniform(.45, 1.05)); l.append((sp[rng.integers(0, 3)], T(P[0]+[0, 0, rng.uniform(-.1, .1)], -math.pi/2+rng.normal(.10, .16), ll/.5, 0, rng.uniform(-1.1, 1.1))))
        shoot(sc, mats, 'spCurt', l)
    if W('dead'): shoot(sc, mats, 'dead', [(dead_twig(R(20)).mesh('d'), I)])
    bi = [birch_spray(R(31)).mesh('biA'), birch_spray(R(32), sub=5, step=.024).mesh('biB')]
    for k, me in zip(('biA', 'biB'), bi):
        if W(k): shoot(sc, mats, k, [(me, I)])
    if W('biCl'):
        rng = R(33); g = Geo(); ax = path((0, 0, 0), 0, .92, rng, 14, .16); stick(g, ax, np.linspace(.004, .0012, len(ax)), (.085, .05, .035)); l = [(g.mesh('ax'), I)]
        for i, t in enumerate(np.linspace(.03, .93, 13)): P, D, _ = along(ax, [t]); sd = 1 if i % 2 else -1; l.append((bi[i % 2], T(P[0]+[0, 0, rng.uniform(-.05, .05)], sd*rng.uniform(.30, .75)*(1-t*.5), rng.uniform(.62, .95)*(1.15-t*.45), rng.uniform(-.2, .3), rng.normal(0, .4))))
        shoot(sc, mats, 'biCl', l)
    if W('fern'): shoot(sc, mats, 'fern', [(fern_frond(R(40)).mesh('f'), I)])
    pi = [pine_spray(R(51)).mesh('piA'), pine_spray(R(52), shoots=4, spread=1.1).mesh('piB')]
    for k, me in zip(('piA', 'piB'), pi):
        if W(k): shoot(sc, mats, k, [(me, I)])
    if W('piCl'):
        rng = R(53); g = Geo(); ax = path((0, 0, 0), 0, .72, rng, 12, .25); stick(g, ax, np.linspace(.010, .004, len(ax)), BARK*1.3); l = [(g.mesh('ax'), I)]
        for i, t in enumerate(np.linspace(.16, .98, 11)): P, D, _ = along(ax, [t]); sd = (1 if i % 2 else -1); l.append((pi[i % 2], T(P[0]+[0, 0, rng.uniform(-.05, .06)], sd*rng.uniform(.25, .95)*(1-t*.6), rng.uniform(.62, .95), rng.uniform(-.3, .3), rng.normal(0, .4))))
        shoot(sc, mats, 'piCl', l)
    if W('jun'): shoot(sc, mats, 'jun', [(juniper_spray(R(60)).mesh('j'), I)])
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x*12.92, 1.055*x**(1/2.4)-.055)
def atlas():
    from PIL import Image; from scipy import ndimage as nd; C = np.zeros((2048, 4096, 4), np.uint8); N = np.zeros((2048, 4096, 3), np.uint8); prof = {}; mean = {}
    for r, row in enumerate(LAYOUT):
        for c, k in enumerate(row):
            d = np.load(TMP+k+'.npz'); a = d['c'].astype(np.float32); n = d['n'].astype(np.float32); al = np.clip(a[..., 3], 0, 1); al[:2] = al[-2:] = 0; al[:, -2:] = 0; rgb = a[..., :3]/np.maximum(al, .02)[..., None]; n = n/np.maximum(al, .02)[..., None]
            i = nd.distance_transform_edt(al < .35, return_distances=False, return_indices=True); rgb = rgb[i[0], i[1]]; n = n[i[0], i[1]]; n = nrm(n*2-1)*.5+.5          # bleed colour into the empty parts
            al = np.clip((al-.18)/.55, 0, 1); m = al > .3; mean[k] = [float(x) for x in rgb[m].mean(0)]+[float(m.mean())]; Y = (np.arange(TH)+.5)/TH*2-1; lo, hi = [], []
            for j in range(16): b = m[:, j*TW//16:(j+1)*TW//16].any(1); lo.append(float(Y[b].min()) if b.any() else 0.); hi.append(float(Y[b].max()) if b.any() else 0.)
            prof[k] = [lo, hi]; C[r*TH:(r+1)*TH, c*TW:(c+1)*TW] = (np.dstack([srgb(rgb), al])*255+.5).astype(np.uint8)[::-1]; N[r*TH:(r+1)*TH, c*TW:(c+1)*TW] = (np.clip(n, 0, 1)*255+.5).astype(np.uint8)[::-1]
    Image.fromarray(C).save(TEX+'foliage_colour.png'); Image.fromarray(N).save(TEX+'foliage_normal.png'); import json; json.dump(dict(prof=prof, mean=mean), open(TEX+'atlas.json', 'w')); print({k: np.round(v, 3).tolist() for k, v in mean.items()})
    bg = np.array([.75, .75, .72]); im = C[..., :3]/255.; a = C[..., 3:]/255.; Image.fromarray(((im**.75*a+bg*(1-a))*255).astype(np.uint8)).resize((2048, 1024), Image.LANCZOS).save(HERE+'/t/atlas.png')

# ---------------------------------------------------------------- bark
def pnoise(n, f, seed, oct=5, ax=(1, 1), gain=.55):
    """tiling noise from random Fourier phases, base frequency f cycles per tile, stretched by ax"""
    r = np.random.default_rng(seed); ky = np.fft.fftfreq(n)[:, None]*n*ax[1]; kx = np.fft.rfftfreq(n)[None]*n*ax[0]; k = np.hypot(kx, ky); A = np.zeros_like(k); g = 1.
    for o in range(oct): A += g*np.exp(-((np.log2(np.maximum(k, .1))-math.log2(f*2**o))/.45)**2)/np.maximum(k, 1); g *= gain*2
    x = np.fft.irfft2(A*np.exp(2j*np.pi*r.random(k.shape))*r.rayleigh(1, k.shape), (n, n)); return x/x.std()
def cells(n, cnt, seed, ax=(1., 1.), warp=None):
    """tiling Worley noise: distance to edge between cells, cell id"""
    from scipy.spatial import cKDTree; r = np.random.default_rng(seed); p = r.random((cnt, 2)); q = np.concatenate([p+[i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]); ids = np.tile(np.arange(cnt), 9); s = np.array(ax); y, x = np.mgrid[0:n, 0:n]/n
    if warp is not None: x = x+warp[0]; y = y+warp[1]
    d, i = cKDTree(q*s).query(np.c_[x.ravel(), y.ravel()]*s, k=2); return ((d[:, 1]-d[:, 0])*math.sqrt(cnt)/math.sqrt(s[0]*s[1])).reshape(n, n), ids[i[:, 0]].reshape(n, n), r.random(cnt)
def bark():
    from PIL import Image; n = 1024; st = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); C = lambda *c: np.array(c, float)
    def save(k, col, h): h = (h-h.min())/(h.max()-h.min()); Image.fromarray((np.dstack([srgb(col), h])*255+.5).astype(np.uint8)[::-1]).save(TEX+k+'.png'); print(k, col.reshape(-1, 3).mean(0).round(3), flush=True)
    mix = lambda a, b, t: a*(1-t[..., None])+b*t[..., None]
    w = (pnoise(n, 5, 1)*.012, pnoise(n, 5, 2)*.012); f = pnoise(n, 24, 3); f2 = pnoise(n, 90, 4, 3)
    e, i, u = cells(n, 210, 5, (1., .62), w); e2, i2, u2 = cells(n, 900, 6, (1., .8), w); pl = st(.02, .26, e+.05*f); h = pl*(.55+.45*u[i])+.16*st(0, .3, e2)+.05*f+.03*f2                                # spruce: 2-4 cm scales
    col = mix(C(.058, .043, .034), C(.175, .135, .105), np.clip(pl*(.45+.6*u[i])+.06*f, 0, 1)); col = mix(col, C(.20, .115, .072), .5*st(.6, .9, u2[i2])*pl); li = st(.75, 1.7, pnoise(n, 7, 7)+.35*f2)*pl; col = mix(col, C(.27, .29, .22), .65*li); save('bark_spruce', col*(1+.07*f2)[..., None], h)
    w = (pnoise(n, 4, 11)*.016, pnoise(n, 4, 12)*.03); e, i, u = cells(n, 46, 13, (1., .36), w); e2, i2, u2 = cells(n, 420, 14, (1., .5), w); f = pnoise(n, 20, 15, ax=(1, .5)); f2 = pnoise(n, 90, 16, 3); pl = st(.05, .42, e+.05*f); h = pl*(.75+.25*u[i])+.17*st(0, .35, e2)*u2[i2]+.03*f2             # pine: big plates, deep furrows
    col = mix(C(.050, .032, .024), C(.215, .150, .112), np.clip(pl*(.55+.45*u2[i2])+.05*f, 0, 1)); col = mix(col, C(.32, .165, .088), .55*st(.55, .95, u2[i2])*pl); save('bark_pine', col*(1+.07*f2)[..., None], h)
    y, x = np.mgrid[0:n, 0:n]/n; f = pnoise(n, 6, 21, ax=(.35, 1.6)); f2 = pnoise(n, 60, 22, 3, ax=(.25, 1.)); g = pnoise(n, 9, 23); col = np.ones((n, n, 3))*C(.63, .60, .55); col = mix(col, C(.50, .38, .29), .45*st(.4, 2., f)); col = col*(1+.045*f2+.03*g)[..., None]; h = .5+.05*f+.02*f2; r = np.random.default_rng(24)     # birch: white, lenticels, black scars
    for _ in range(420):
        cx, cy, lx, ly = r.random(), r.random(), r.uniform(.008, .05), r.uniform(.0012, .0032); dx = (x-cx+.5) % 1-.5; dy = (y-cy+.5) % 1-.5; m = np.clip(1.6-((dx/lx)**2+(dy/ly)**2)*1.4, 0, 1); col = mix(col, C(.10, .075, .06), .85*m); h = h-.10*m
    for _ in range(9):
        cx, cy, s = r.random(), r.random(), r.uniform(.03, .07); dx = (x-cx+.5) % 1-.5; dy = (y-cy+.5) % 1-.5; m = st(.0, .35, 1-np.abs(dx)/s-np.abs(dy-.35*np.abs(dx))/(s*.42)+.18*g); col = mix(col, C(.030, .026, .024), m); h = h+.25*m*(1+.3*g)
    save('bark_birch', col, h)
    f = pnoise(n, 10, 31, ax=(1, .10)); f2 = pnoise(n, 60, 32, 3, ax=(1, .06)); g = pnoise(n, 5, 33); cr = np.exp(-(np.abs(pnoise(n, 7, 34, 3, ax=(1, .07)))/.10)**1.2); col = mix(C(.19, .165, .14), C(.36, .33, .295), np.clip(.5+.3*f+.12*f2, 0, 1)); col = mix(col, C(.045, .036, .03), .85*cr); li = st(1.0, 2.0, g+.5*pnoise(n, 40, 35, 3)); col = mix(col, C(.33, .37, .27), .6*li); save('dead_wood', col, .5+.10*f+.05*f2-.5*cr+.06*li)   # silvered, cracked
if __name__ == '__main__':
    t = time.time(); a = sys.argv[1:]
    if not a or 'tiles' in a[0]: tiles(a[1].split(',') if len(a) > 1 else None)
    if not a or 'bark' in a[0]: bark()
    atlas(); print('time', round(time.time()-t, 1))
