"""RIVER: Cycles water material + mesh builders driven by the shallow-water solution in river_full.npz.
   import river; river.build_full()                      whole river, ~1 m mesh, collection River_Full
                 river.build_reach(s0, s1, 'River_Near')  0.25-0.4 m mesh with real displaced waves for shots close to the water
                 river.build_spray(s0, s1)                droplets in River_Spray (animated)
   Everything moves with the scene frame at 24 fps (drivers use 'frame/24', no Python needed)."""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, numpy as np, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); NPZ = HERE+'/river_full.npz'; MAT = 'River_Water'; FPS = 24.
_D = {}
def data(path=None):
    p = path or NPZ
    if p not in _D: _D[p] = np.load(p)
    return _D[p]
# ------------------------------------------------------------------------------------------------ node helper
class NT:
    def __init__(s, tree): s.t = tree; s.t.nodes.clear(); s.x = 0
    def __call__(s, kind, ins=None, **props):
        n = s.t.nodes.new(kind); s.x += 1; n.location = (s.x%40*190, -(s.x//40)*330)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (ins or {}).items():
            if v is None: continue
            i = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = v
        return n
    def m(s, op, a, b=None, c=None, clamp=False):
        n = s('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op); n.use_clamp = clamp; return n.outputs[0]
    def add(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m('ADD', r, b)
        return r
    def mul(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m('MULTIPLY', r, b)
        return r
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def v(s, op, a, b=None, scale=None):
        n = s('ShaderNodeVectorMath', {0: a, 1: b}, operation=op)
        if scale is not None:
            if isinstance(scale, bpy.types.NodeSocket): s.t.links.new(scale, n.inputs['Scale'])
            else: n.inputs['Scale'].default_value = scale
        return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT') else n.outputs[0]
    def ss(s, x, a, b, lo=0., hi=1.):
        n = s('ShaderNodeMapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': lo, 'To Max': hi}, interpolation_type='SMOOTHSTEP'); return n.outputs[0]
    def attr(s, name, out='Fac'): return s('ShaderNodeAttribute', attribute_name=name).outputs[out]
    def noise(s, p, scale, detail=2., rough=.5, dist=0., out=0): return s('ShaderNodeTexNoise', {'Vector': p, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}, noise_dimensions='2D').outputs[out]
def flow_phases(n, P, V, t, T, seed, spread=1.5, cell=23.):
    """two copies of the river coordinate, each carried by the current for T seconds and then re-seeded while its weight is zero"""
    phi = n.mul(n.noise(n.v('ADD', P, (seed*31.7, seed*11.3, 0)), 1/23., 0.), spread); u = n.add(n.m('DIVIDE', t, T), phi, seed*.37); out = []
    for off in (0., .5):
        q = n.add(u, off); a = n.m('FRACT', q); c = n.m('FLOOR', q); w = n.sub(1., n.m('ABSOLUTE', n.sub(n.mul(a, 2.), 1.)))
        jump = n('ShaderNodeCombineXYZ', {0: n.mul(c, cell*1.31), 1: n.mul(n.m('MODULO', n.mul(c, 7.), 13.), cell*.77), 2: 0.}).outputs[0]
        p = n.v('ADD', n.v('SUBTRACT', P, n.v('SCALE', V, scale=n.mul(n.sub(a, .5), T))), jump); out.append((p, w))
    (pa, wa), (pb, wb) = out; nm = n.m('INVERSE_SQRT', n.add(n.mul(wa, wa), n.mul(wb, wb))); return pa, pb, n.mul(wa, nm), n.mul(wb, nm)
def blend(n, ph, f):
    """zero-mean field f(p) carried by the flow, variance kept constant through the cross-fade"""
    pa, pb, wa, wb = ph; return n.add(n.mul(f(pa), wa), n.mul(f(pb), wb))
# ------------------------------------------------------------------------------------------------ material
def material(name=MAT, rebuild=False):
    m = bpy.data.materials.get(name)
    if m and not rebuild: return m
    m = m or bpy.data.materials.new(name); m.use_nodes = True if hasattr(m, 'use_nodes') else None; n = NT(m.node_tree)
    tv = n('ShaderNodeValue', label='Time (s) = frame / 24'); tv.name = 'River time'; d = tv.outputs[0].driver_add('default_value').driver; d.type = 'SCRIPTED'; d.expression = 'frame/24'; t = tv.outputs[0]
    P, V = n.attr('rw_pos', 'Vector'), n.attr('rw_flow', 'Vector'); D, FR, K = n.attr('depth'), n.attr('froude'), n.attr('turb'); F1, F2 = n.attr('foam'), n.attr('foam_old'); DISP = n.attr('rw_disp'); WAVE = n.attr('wave')
    dist = n('ShaderNodeCameraData').outputs['View Distance']; geo = n('ShaderNodeNewGeometry'); lp = n('ShaderNodeLightPath'); xyz = lambda v, x, y: n.v('MULTIPLY', v, (x, y, 1.))
    # ---- wave heights in metres from the simulated turbulence: surface disturbance ~ k/g
    pool = n.attr('rw_pos', 'Vector'); E = n.m('MINIMUM', n.mul(n.m('MAXIMUM', n.sub(K, .02), 0.), 1/9.81), .052)
    phS = flow_phases(n, P, V, t, 5., 1.); patch = n.ss(blend(n, phS, lambda p: n.sub(n.noise(p, .17, 1.5, .55), .5)), -.22, .24, .35, 1.5)       # boils: smooth and ruffled patches drifting along
    A1 = n.add(n.mul(E, 1.9), .0055); shallow = n.ss(D, .0, .30, .55, 1.); A1 = n.mul(A1, shallow)
    ph1 = flow_phases(n, P, V, t, 1.9, 2.)
    crest = lambda x: n.sub(.32, n.m('ABSOLUTE', n.sub(x, .5)))                                   # rounded troughs, sharp crests; mean about 0.2 -> shifted below
    def f1(p):
        q = xyz(p, 1., .72); a = n.noise(q, .62, 1.6, .5, .5); return n.add(n.mul(n.sub(crest(a), .21), 2.0), n.mul(n.sub(n.noise(n.v('ADD', q, (7, 3, 0)), 1.25, 1., .5), .5), .7))
    H1 = n.mul(blend(n, ph1, f1), A1)
    ph2 = flow_phases(n, P, V, t, 1.15, 3.); A2 = n.mul(n.add(n.mul(E, .50), .0044), patch, shallow)
    def f2(p):
        q = xyz(p, 1., .8); return n.mul(n.sub(crest(n.noise(q, 2.3, 2., .55, .6)), .21), 3.4)
    H2 = n.mul(blend(n, ph2, f2), A2)
    ph3 = flow_phases(n, P, V, t, .8, 4.); A3 = n.mul(n.add(n.mul(E, .13), .0011), patch, shallow)
    def f3(p): return n.mul(n.sub(crest(n.noise(p, 9.5, 2., .6, .5)), .21), 3.4)
    H3 = n.mul(blend(n, ph3, f3), A3)
    f3n, f2n, f1n = n.ss(dist, 25, 110, 1., 0.), n.ss(dist, 90, 420, 1., 0.), n.ss(dist, 350, 1500, 1., .25)
    bumpH = n.add(n.mul(H1, n.sub(1., n.mul(DISP, .999)), f1n), n.mul(H2, f2n), n.mul(H3, f3n))
    # ---- wind of a low jet: ruffled streaks that stay on the water behind it and die away (needs the empty 'Jet over the water')
    GU = bpy.data.objects.get('Jet over the water'); gust = None
    if GU:
        gc = n('ShaderNodeTexCoord'); gc.object = GU; gs = n('ShaderNodeSeparateXYZ', {0: gc.outputs['Object']}); gx, gy = gs.outputs[0], gs.outputs[1]; wy = n.add(gy, n.mul(t, 250.))
        streak = n.ss(n.noise(n('ShaderNodeCombineXYZ', {0: n.mul(gx, .42), 1: n.mul(wy, .035)}).outputs[0], 1., 3., .6, .4), .36, .64); edge = n.add(n.m('ABSOLUTE', gx), n.mul(n.sub(n.noise(n('ShaderNodeCombineXYZ', {0: n.mul(wy, .05), 1: 3.}).outputs[0], 1., 2.), .5), 12.))
        gust = n.mul(n.ss(gy, -26., -4., 1., 0.), n.ss(gy, -210., -30., 0., 1.), n.ss(edge, 5., 17., 1., 0.), n.add(.25, n.mul(streak, .75))); rip = n.add(n.sub(crest(n.noise(xyz(P, 1., .6), 5.2, 3., .62, .8)), .21), n.mul(n.sub(n.noise(P, 1.7, 2., .6), .5), .8)); bumpH = n.add(bumpH, n.mul(gust, rip, .085))
    # ---- foam: amount from the simulation (made where it breaks, carried and decayed), pattern carried by the same current
    fleck = n.mul(n.ss(FR, .46, .92), n.ss(K, .04, .28), .33); foamA = n.m('MINIMUM', n.add(n.mul(F1, .92), n.mul(F2, .62), fleck), 1.); phF = flow_phases(n, P, V, t, 2.4, 5.)
    def lace(p):
        q = xyz(p, .50, 1.); w = n('ShaderNodeTexNoise', {'Vector': q, 'Scale': 1.7, 'Detail': 2., 'Roughness': .6}, noise_dimensions='2D').outputs[1]; q = n.v('ADD', q, n.v('SCALE', n.v('SUBTRACT', w, (.5, .5, .5)), scale=.85))
        e = n('ShaderNodeTexVoronoi', {'Vector': q, 'Scale': 2.1, 'Randomness': 1.}, voronoi_dimensions='2D', feature='DISTANCE_TO_EDGE').outputs[0]; fil = n.ss(e, .0, .30, 1., 0.)
        return n.sub(n.add(n.mul(fil, .33), n.mul(n.noise(q, .95, 6., .68), .86)), .53)
    L = n.add(blend(n, phF, lace), .46); clump = n.ss(blend(n, phS, lambda p: n.sub(n.noise(p, .42, 2., .6), .5)), -.20, .22, .42, 1.34); amt = n.m('MINIMUM', n.mul(foamA, clump), 1.)
    thr = n.sub(1.0, n.mul(n.m('POWER', amt, .75), .80)); soft = n.ss(dist, 15, 300, .10, .22); over = n.sub(L, thr); fm = n.ss(n.m('DIVIDE', over, soft), -1., 1.); fm = n.mul(fm, n.ss(amt, .015, .09), n.ss(D, .0, .05)); thick = n.ss(over, -.04, .34)
    fine = blend(n, ph3, lambda p: n.sub(n.noise(p, 11., 4., .70), .5)); fbumpH = n.add(bumpH, n.mul(n.sub(L, .4), .09, fm), n.mul(fine, .034, f3n))
    # ---- unresolved ripples become roughness (keeps glitter as many small glints near, a soft sheen far away, no white blobs)
    slope2 = lambda A, lam: n.m('POWER', n.mul(A, 4.2/lam), 2.); mss = n.add(n.mul(slope2(A3, .11), n.sub(1., f3n)), n.mul(slope2(A2, .43), n.sub(1., f2n)), n.mul(slope2(A1, 1.5), n.sub(1., f1n)), .0005)
    rough = n.m('MINIMUM', n.m('POWER', mss, .25), .52)
    if gust: rough = n.m('MINIMUM', n.add(rough, n.mul(gust, .20)), .6)
    B = n('ShaderNodeBump', {'Height': bumpH, 'Strength': 1., 'Distance': 1.}).outputs[0]; BF = n('ShaderNodeBump', {'Height': fbumpH, 'Strength': 1., 'Distance': 1.}).outputs[0]
    # ---- body: Beer-Lambert along the refracted path; the rest of the light is scattered back by glacial flour
    cosi = n.m('ABSOLUTE', n.v('DOT_PRODUCT', geo.outputs['Normal'], geo.outputs['Incoming'])); sin2 = n.sub(1., n.mul(cosi, cosi)); cost = n.m('SQRT', n.sub(1., n.mul(sin2, 1/1.777))); path = n.m('DIVIDE', n.m('MAXIMUM', D, 0.), cost)
    absb, scat = (.60, .200, .205), .20
    T = n('ShaderNodeCombineColor', {i: n.m('EXPONENT', n.mul(path, -(a+scat))) for i, a in enumerate(absb)}).outputs[0]
    back = n('ShaderNodeCombineColor', {i: n.mul(n.sub(1., n.m('EXPONENT', n.mul(path, -1.7*(a+scat)))), c) for i, (a, c) in enumerate(zip(absb, (.068, .245, .228)))}).outputs[0]
    refr = n('ShaderNodeBsdfRefraction', {'Color': T, 'Roughness': 0., 'IOR': 1.333, 'Normal': B}).outputs[0]; tran = n('ShaderNodeBsdfTransparent', {'Color': T}).outputs[0]
    camray = n.mul(lp.outputs['Is Camera Ray'], n.sub(1., geo.outputs['Backfacing']), n.ss(D, .01, .10)); thru = n('ShaderNodeMixShader', {0: camray, 1: tran, 2: refr}).outputs[0]
    body = n('ShaderNodeAddShader', {0: thru, 1: n('ShaderNodeBsdfDiffuse', {'Color': back}).outputs[0]}).outputs[0]
    fr = n('ShaderNodeFresnel', {'IOR': 1.333, 'Normal': B}).outputs[0]; fr = n.mul(fr, n.sub(1., geo.outputs['Backfacing']), n.ss(D, -.02, .02)); gl = n('ShaderNodeBsdfAnisotropic', {'Color': (1, 1, 1, 1), 'Roughness': rough, 'Normal': B}, distribution='GGX').outputs[0]
    water = n('ShaderNodeMixShader', {0: fr, 1: body, 2: gl}).outputs[0]
    fcol = n('ShaderNodeMix', {0: thick, 6: (.47, .60, .61, 1), 7: (.86, .885, .89, 1)}, data_type='RGBA').outputs[2]      # thin foam lets the water show, thick foam is white
    foam = n('ShaderNodeBsdfPrincipled', {'Base Color': fcol, 'Roughness': .5, 'IOR': 1.333, 'Normal': BF}).outputs[0]
    aer = n('ShaderNodeMixShader', {0: n.mul(fr, .8), 1: n('ShaderNodeBsdfDiffuse', {'Color': (.34, .52, .52, 1), 'Normal': BF}).outputs[0], 2: gl}).outputs[0]; veil = n.mul(n.ss(amt, .10, .85), .72)      # bubbles just under the surface: pale turquoise
    wet_ = n('ShaderNodeMixShader', {0: veil, 1: water, 2: aer}).outputs[0]; fac = n.mul(fm, n.add(.62, n.mul(thick, .36)))
    has = n.m('GREATER_THAN', amt, .012); full = n('ShaderNodeMixShader', {0: has, 1: water, 2: n('ShaderNodeMixShader', {0: fac, 1: wet_, 2: foam}).outputs[0]}).outputs[0]     # nested so that Cycles skips the foam nodes where there is none
    # ---- cheap branch for shadow and diffuse rays: sunlight reaches the bed tinted by the depth, in a moving light net (no caustics needed)
    net = n.m('POWER', n.m('MAXIMUM', n.sub(1., n.mul(n.m('ABSOLUTE', blend(n, ph1, lambda p: n.sub(n.noise(p, .95, 1., .5, 1.), .5))), 5.2)), 0.), 2.4); lit = n.add(.62, n.mul(net, n.ss(D, .05, .5), 1.0)); Ts = n.v('SCALE', T, scale=n.mul(lit, n.sub(1., n.mul(foamA, .75))))
    cheap = n('ShaderNodeBsdfTransparent', {'Color': Ts}).outputs[0]; sel = n.m('MAXIMUM', lp.outputs['Is Shadow Ray'], n.m('MAXIMUM', lp.outputs['Is Diffuse Ray'], geo.outputs['Backfacing'])); surf = n('ShaderNodeMixShader', {0: sel, 1: full, 2: cheap}).outputs[0]
    out = n('ShaderNodeOutputMaterial', {'Surface': surf})
    # ---- true displacement (only where rw_disp = 1, the detailed reach): travelling chop + breathing standing waves
    breathe = n.sub(n.noise(n.v('ADD', P, n('ShaderNodeCombineXYZ', {0: n.mul(t, -.35), 1: n.mul(t, .6), 2: 0.}).outputs[0]), .30, 1., .5), .5)
    hd = n.mul(n.add(H1, n.mul(WAVE, breathe, .9), n.mul(fm, .012)), DISP)
    n.t.links.new(n('ShaderNodeDisplacement', {'Height': hd, 'Midlevel': 0., 'Scale': 1.}).outputs[0], out.inputs['Displacement']); m.displacement_method = 'DISPLACEMENT'
    return m
# ------------------------------------------------------------------------------------------------ meshes
def _col(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in [q.name for q in bpy.context.scene.collection.children_recursive]: (parent or bpy.context.scene.collection).children.link(c)
    return c
def _mesh(name, v, f, attrs, mat, col, origin=(0, 0, 0)):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
    for k, a in attrs.items():
        a = np.asarray(a, np.float32)
        if a.ndim == 2: a = np.c_[a, np.zeros(len(a), np.float32)] if a.shape[1] == 2 else a; me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a.astype(np.float32).ravel())
        else: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a)
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def build_full(collection_name='River_Full', npz=None):
    d = data(npz); c = _col(collection_name); a = {k: d[k] for k in ('depth', 'froude', 'turb', 'foam', 'foam_old')}; a.update(rw_pos=d['pos_sn'], rw_flow=d['flow_sn'], rw_vel=d['vel'])
    return _mesh('River_Water_Full', d['verts'], d['tris'], a, material(), c)
def strip(d, s, n, extra=()):
    """sample the simulation at arrays s (rows), n(rows, cols) -> dict of fields; smooth (cubic) for the level, linear for the rest"""
    from scipy.ndimage import map_coordinates as mc
    gs, ge, hw = d['gs'], d['ge'], d['ghalf']; i0 = max(int(np.searchsorted(gs, s.min()))-6, 0); i1 = min(int(np.searchsorted(gs, s.max()))+7, len(gs)); g = gs[i0:i1]; H = np.interp(s, gs, hw)
    I = (s-g[0])/(g[1]-g[0]); I = np.broadcast_to(I[:, None], n.shape); J = (n/H[:, None]-ge[0])/(ge[1]-ge[0]); f = lambda k, o: mc(d[k][i0:i1].astype(np.float32), [I, J], order=o, mode='nearest')
    r = dict(eta=f('g_eta', 3)); r.update({k: f('g_'+k, 1) for k in ('us', 'un', 'turb', 'foam', 'foam_old', 'zb', 'dome')}); r['wave'] = mc(d['w_z'][max(int((s.min()-d['w_s0'])/d['w_d'])-6, 0):int((s.max()-d['w_s0'])/d['w_d'])+7].astype(np.float32)*float(d['w_scale']), [np.broadcast_to(((s-d['w_s0'])/d['w_d']-max(int((s.min()-d['w_s0'])/d['w_d'])-6, 0))[:, None], n.shape), (n-d['w_n0'])/d['w_d']], order=3, mode='nearest')
    if 'w_cap' in d: j0 = max(int((s.min()-d['w_s0'])/d['w_d'])-6, 0); r['cap'] = mc(d['w_cap'][j0:int((s.max()-d['w_s0'])/d['w_d'])+7].astype(np.float32)/255, [np.broadcast_to(((s-d['w_s0'])/d['w_d']-j0)[:, None], n.shape), (n-d['w_n0'])/d['w_d']], order=1, mode='nearest')
    else: r['cap'] = 0.*r['wave']
    return r
def clip(val, tris, V, A):
    """marching triangles: keep val > 0, cut cleanly along val = 0. V (N,3), A dict of per-vertex arrays"""
    p = val > 0; k = p[tris].sum(1); keep = tris[k == 3]; new = []; edges = {}; base = len(V); pa, pb = [], []
    def one(sel, inside):
        t = tris[sel]; q = p[t] if inside else ~p[t]; i = np.argmax(q, 1); r = np.arange(len(t)); return t[r, i], t[r, (i+1)%3], t[r, (i+2)%3]
    a, b, c = one(k == 1, True); a2, b2, c2 = one(k == 2, False)
    E = np.r_[np.c_[a, b], np.c_[a, c], np.c_[a2, b2], np.c_[a2, c2]]; Es = np.sort(E, 1); u, inv = np.unique(Es, axis=0, return_inverse=True); inv = inv.ravel()+base; w = val[u[:, 0]]/(val[u[:, 0]]-val[u[:, 1]]); L1, L2 = len(a), len(a2)
    ab, ac, ab2, ac2 = inv[:L1], inv[L1:2*L1], inv[2*L1:2*L1+L2], inv[2*L1+L2:]
    T = np.r_[keep, np.c_[a, ab, ac], np.c_[ab2, b2, c2], np.c_[ab2, c2, ac2]]; mix = lambda X: np.concatenate([X, X[u[:, 0]]*(1-w).reshape((-1,)+(1,)*(X.ndim-1))+X[u[:, 1]]*w.reshape((-1,)+(1,)*(X.ndim-1))]).astype(np.float32 if X.ndim == 1 or X.shape[1] < 3 else np.float64)
    V = mix(V); A = {q: mix(x) for q, x in A.items()}; used = np.zeros(len(V), bool); used[T.ravel()] = True; re = np.cumsum(used)-1; return V[used], re[T], {q: x[used] for q, x in A.items()}
def grid_tris(ni, nj):
    q = np.arange(ni*nj).reshape(ni, nj); a, b, c, e = q[:-1, :-1].ravel(), q[1:, :-1].ravel(), q[1:, 1:].ravel(), q[:-1, 1:].ravel(); alt = ((np.arange(ni-1)[:, None]+np.arange(nj-1)[None])%2).ravel() == 0      # flow +s, n to the right: a-c.. order gives normals up
    return np.where(np.repeat(alt, 2)[:, None], np.stack([a, c, b, a, e, c], 1).reshape(-1, 3), np.stack([a, e, b, e, c, b], 1).reshape(-1, 3))
def reach_arrays(s0, s1, spacing=.3, npz=None, tuck=.15, waves=1., dn=None):
    import sys; sys.path.insert(0, ROOT_); import terrain3 as T
    d = data(npz); s = np.arange(s0, s1+spacing*.5, spacing); hw = np.interp(s, d['gs'], d['ghalf']); m = int(np.ceil(2*hw.max()/(dn or spacing))); e = np.linspace(-1, 1, m+1); n = e[None]*hw[:, None]; r = strip(d, s, n); S = np.broadcast_to(s[:, None], n.shape)
    ctr = T.centre(s)[:, None]; x, y, tx, ty = T.frame(S, ctr+n); h = r['eta']-r['zb']; z = T.floor(x, y)+r['eta']+waves*r['wave']; dep = np.maximum(np.maximum(h-r['dome'], np.minimum(h, .12)), 0); sp = np.hypot(r['us'], r['un']); r['foam'] = np.clip(1-(1-np.clip(r['foam'], 0, 1))*(1-.80*r['cap']), 0, 1)
    A = dict(depth=dep, froude=sp/np.sqrt(9.81*np.maximum(dep, .05))/1.15, turb=r['turb'], foam=r['foam'], foam_old=r['foam_old'], wave=r['wave'], rw_pos=np.stack([S, n], -1).reshape(-1, 2), rw_flow=np.stack([r['us'], r['un']], -1).reshape(-1, 2)); A = {k: (a.ravel() if a.ndim == 2 and k[:3] != 'rw_' else a) for k, a in A.items()}
    V, F, A = clip((h+tuck).ravel(), grid_tris(*n.shape), np.stack([x, y, z], -1).reshape(-1, 3), A); return V, F, A
def build_reach(s0, s1, collection_name='River_Reach', spacing=.3, npz=None, displace=True):
    V, F, A = reach_arrays(s0, s1, spacing, npz); A['rw_disp'] = np.full(len(V), float(displace)); return _mesh('River_Water_%d_%d' % (s0, s1), V, F, A, material(), _col(collection_name))
# ------------------------------------------------------------------------------------------------ spray
def spray_material():
    m = bpy.data.materials.get('River_Spray_Mat')
    if m: return m
    m = bpy.data.materials.new('River_Spray_Mat'); n = NT(m.node_tree); a = n('ShaderNodeBsdfPrincipled', {'Base Color': (.86, .90, .92, 1), 'Roughness': .12, 'IOR': 1.333}).outputs[0]; b = n('ShaderNodeBsdfTranslucent', {'Color': (.86, .90, .92, 1)}).outputs[0]
    n('ShaderNodeOutputMaterial', {0: n('ShaderNodeMixShader', {0: .45, 1: a, 2: b}).outputs[0]}); return m
def spray_nodes():
    g = bpy.data.node_groups.get('River_Spray_Flight')
    if g: return g
    g = bpy.data.node_groups.new('River_Spray_Flight', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = NT(g); I = n('NodeGroupInput'); O = n('NodeGroupOutput')
    at = lambda k, t='FLOAT': n('GeometryNodeInputNamedAttribute', {'Name': k}, data_type=t).outputs[0]; per = at('period'); tau = n.mul(n.m('FRACT', n.add(n.m('DIVIDE', n.m('DIVIDE', n('GeometryNodeInputSceneTime').outputs['Frame'], FPS), per), at('phase'))), per)       # each drop flies a ballistic arc, lands, and is thrown again
    off = n.v('ADD', n.v('SCALE', at('v0', 'FLOAT_VECTOR'), scale=tau), n('ShaderNodeCombineXYZ', {2: n.mul(tau, tau, -4.905)}).outputs[0]); sp = n('GeometryNodeSetPosition', {'Geometry': I.outputs[0], 'Offset': off}).outputs[0]
    pt = n('GeometryNodeMeshToPoints', {'Mesh': sp, 'Radius': n.mul(at('radius'), n.ss(tau, 0., .03))}).outputs[0]; g.links.new(n('GeometryNodeSetMaterial', {'Geometry': pt, 'Material': spray_material()}).outputs[0], O.inputs[0]); return g
def build_spray(s0=-1e9, s1=1e9, collection_name='River_Spray', npz=None, drops=26, seed=2):
    d = data(npz); q = d['spray_sn'][:, 0]; m = (q >= s0) & (q <= s1); p, v, k = d['spray_pos'][m], d['spray_vel'][m], d['spray_strength'][m]; r = np.random.default_rng(seed)
    cnt = np.maximum((drops*np.clip(k, .15, 1.2)*r.uniform(.4, 1.5, len(p))).astype(int), 1); i = np.repeat(np.arange(len(p)), cnt); N = len(i); K = k[i]; sp = np.hypot(v[i, 0], v[i, 1])
    vz = np.clip(r.gamma(2.4, .42, N)*(.55+.9*K), .3, 4.2); a = r.uniform(0, 6.283, N); rr = np.clip(r.exponential(.32, N), 0, 1.4)*(.5+K); V0 = np.stack([v[i, 0]*r.uniform(.25, .9, N)+rr*np.cos(a), v[i, 1]*r.uniform(.25, .9, N)+rr*np.sin(a), vz], 1)
    g_ = r.normal(0, .20, (N, 2)); P = p[i].astype(np.float64); P[:, :2] += g_; me = bpy.data.meshes.new('River_Spray_Drops'); me.vertices.add(N); me.vertices.foreach_set('co', P.astype(np.float32).ravel())
    A = dict(period=2*vz/9.81+.02, phase=r.random(N), radius=np.clip(.0035*(1-r.random(N))**(-1/2.4), .0035, .022)*(.7+.5*K))
    for q_, x in A.items(): me.attributes.new(q_, 'FLOAT', 'POINT').data.foreach_set('value', x.astype(np.float32))
    me.attributes.new('v0', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V0.astype(np.float32).ravel()); me.materials.append(spray_material()); o = bpy.data.objects.new('River_Spray_Drops', me); _col(collection_name).objects.link(o); md = o.modifiers.new('Flight', 'NODES'); md.node_group = spray_nodes(); return o
