"""Blockout: valley, river, forest, cable-stayed viaduct, twin-engine jet, cockpit. Units = metres. Valley runs +Y."""
import os as _os; ROOT_ = _os.path.dirname(_os.path.abspath(__file__))
import bpy, math, numpy as np, os
from mathutils import Matrix, Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)
E = Vector((0, 4.45, 1.12))   # pilot's eye point in jet space

BY = 2600.0            # bridge position along the valley
DECK = 112.0           # deck height
PYL = [-42.0, 42.0, -128.0, 128.0]
SUN_AZ, SUN_EL = math.radians(11), math.radians(29)
SUN = Vector((math.sin(SUN_AZ)*math.cos(SUN_EL), math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL)))

def _raw(y): return 140*np.sin(y/620.0) + 55*np.sin(y/270.0+1)
def cx(y):
    g = np.exp(-(np.abs(y-BY)/930.0)**4); return _raw(y)*(1-g)+float(_raw(np.float64(BY)))*g
def dcx(y): return (cx(y+1)-cx(y-1))/2
def ddcx(y): return (cx(y+8)-2*cx(y)+cx(y-8))/64

# ------------------------------------------------------------------ noise
_P = np.random.default_rng(3).permutation(512); _P = np.concatenate([_P,_P])
_A = np.random.default_rng(4).uniform(0, 2*np.pi, 512); _GX, _GY = np.cos(_A), np.sin(_A)
def perlin(x, y):
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); xf, yf = x-xi, y-yi
    u, v = xf*xf*xf*(xf*(xf*6-15)+10), yf*yf*yf*(yf*(yf*6-15)+10)
    def g(ix, iy, dx, dy):
        h = _P[(_P[ix & 511]+iy) & 511]; return _GX[h]*dx+_GY[h]*dy
    a, b = g(xi,yi,xf,yf), g(xi+1,yi,xf-1,yf); c, d = g(xi,yi+1,xf,yf-1), g(xi+1,yi+1,xf-1,yf-1)
    return (a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v
def fbm(x, y, f, octv, ridged=False, gain=.5):
    s = np.zeros_like(x); a = 1.; t = 0
    for i in range(octv):
        n = perlin(x*f+i*17.3, y*f-i*9.1)
        if ridged: n = 1-2*np.abs(n)*1.6
        s += a*n; t += a; a *= gain; f *= 2.03
    return s/t
def sstep(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def height(x, y):
    d = np.abs(x-cx(y))
    wob = 14*perlin(x/90., y/90.)
    t = np.maximum(0, d-44+wob)
    side = np.where(x > cx(y), 1., .86)
    wall = side*560*(1-np.exp(-(t/285.)**1.45))
    amp = sstep(10, 330, t)
    r = fbm(x, y, 1/520., 7, True)
    n = fbm(x, y, 1/130., 6)
    far = sstep(380, 1300, d)*(260*fbm(x+900, y, 1/1500., 5, True)+70)
    gul = np.abs(perlin(x/75.+fbm(x, y, 1/200., 3)*2, y/75.)); wall = wall*(1+.0*gul)
    h = wall + amp*(185*r+75*n-52*(1-gul)**4) + sstep(20, 160, t)*16*fbm(x+77, y, 1/38., 5, True) + sstep(0, 60, t)*7*fbm(x, y, 1/22., 4) + far
    bed = -3.2+sstep(22, 42, d+wob*.4)*4.6+ .5*fbm(x, y, 1/9., 3)*sstep(20, 40, d)
    return np.where(d < 46, np.minimum(np.maximum(h, 0)+bed, 40), h+1.4)

# ------------------------------------------------------------------ helpers
def link(o, col=None):
    (col or bpy.context.scene.collection).objects.link(o); return o
def mesh_np(name, v, f, mat=None, col=None, smooth=True, sharp=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    k = f.shape[1]; me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32)*k)
    me.update(calc_edges=True); me.validate()
    if smooth: me.shade_smooth()
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    o = bpy.data.objects.new(name, me)
    if mat: me.materials.append(mat)
    return link(o, col)
def pydata(name, v, f, mat=None, col=None, smooth=False, sharp=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], f); me.update()
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth: me.shade_smooth()
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), col)
def loft(name, rings, mat, col, caps=(True, True), sharp=38):
    n = len(rings[0]); v = [p for r in rings for p in r]; f = []
    for i in range(len(rings)-1):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1) % n; f.append((a, b, b+n, a+n))
    if caps[0]: f.append(tuple(range(n))[::-1])
    if caps[1]: f.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    return pydata(name, v, f, mat, col, True, sharp)
def box(name, c, s, mat, col=None, rot=None, bevel=0):
    v = [(sx*s[0]/2, sy*s[1]/2, sz*s[2]/2) for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)]
    f = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o = pydata(name, v, f, mat, col); o.location = c
    if rot: o.rotation_euler = rot
    if bevel: m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = 3
    return o
def tube(name, pts, r, mat, col=None, res=4, taper=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res
    s = cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for i, p in enumerate(pts):
        s.points[i].co = (*map(float, p), 1)
        if taper: s.points[i].radius = taper(i/(len(pts)-1))
    s.use_smooth = True; cu.use_fill_caps = True; cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), col)
def ellipsoid(name, c, r, mat, col, seg=48, cut=None):
    V = []; F = []; ri = seg//2
    for i in range(ri+1):
        a = math.pi*i/ri
        for j in range(seg):
            b = 2*math.pi*j/seg; V.append((math.sin(a)*math.cos(b), math.sin(a)*math.sin(b), math.cos(a)))
    for i in range(ri):
        for j in range(seg):
            q = (i*seg+j, i*seg+(j+1) % seg, (i+1)*seg+(j+1) % seg, (i+1)*seg+j)
            if cut:
                m = [sum(V[k][t] for k in q)/4 for t in range(3)]
                if not cut(*m): continue
            F.append(q)
    o = pydata(name, [(c[0]+x*r[0], c[1]+y*r[1], c[2]+z*r[2]) for x, y, z in V], F, mat, col, True)
    return o

# ------------------------------------------------------------------ materials
class N:
    def __init__(s, mat): s.t = mat.node_tree; s.t.nodes.clear()
    def __call__(s, typ, _in=None, **kw):
        n = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            sock = n.inputs[k]
            if hasattr(v, 'is_output'): s.t.links.new(v, sock)
            else: sock.default_value = v
        return n
    def math(s, op, a, b=0., clamp=False): return s('ShaderNodeMath', {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        n = s('ShaderNodeMix', data_type='RGBA', blend_type=blend); L = s.t.links
        for sock, v in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
            if hasattr(v, 'is_output'): L.new(v, sock)
            else: sock.default_value = v if not isinstance(v, tuple) or len(v) == 4 else (*v, 1)
        return n.outputs[2]
HAZE_L = 4300.
def finish(n, surf, haze=True):
    if haze:
        cam = n('ShaderNodeCameraData').outputs['View Distance']
        geo = n('ShaderNodeNewGeometry')
        dot = n('ShaderNodeVectorMath', {0: geo.outputs['Incoming'], 1: tuple(-SUN)}, operation='DOT_PRODUCT').outputs['Value']
        g = n.math('POWER', n.math('MAXIMUM', dot, 0.), 5.)
        z = n('ShaderNodeSeparateXYZ', {0: geo.outputs['Position']}).outputs[2]
        hf = n.math('ADD', .45, n.math('MULTIPLY', 1.0, n.math('EXPONENT', n.math('MULTIPLY', n.math('MAXIMUM', z, 0.), -1/190.))))
        fac = n.math('SUBTRACT', 1., n.math('EXPONENT', n.math('MULTIPLY', n.math('MULTIPLY', cam, hf), -1/HAZE_L)))
        fac = n.math('MULTIPLY', fac, n('ShaderNodeLightPath').outputs['Is Camera Ray'])
        col = n.mix(g, (.42, .54, .70), (1.75, 1.22, .74))
        em = n('ShaderNodeEmission', {'Color': col, 'Strength': .62})
        surf = n('ShaderNodeMixShader', {0: fac, 1: surf, 2: em.outputs[0]}).outputs[0]
    n('ShaderNodeOutputMaterial', {0: surf})
def mat(name, col, rough=.5, metal=0., haze=False, emis=None, bump=None, **extra):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m)
    I = {'Base Color': (*col, 1), 'Roughness': rough, 'Metallic': metal, **extra}
    if emis: I['Emission Color'] = (*emis[0], 1); I['Emission Strength'] = emis[1]
    if bump:
        nz = n('ShaderNodeTexNoise', {'Scale': bump[0], 'Detail': 5.}); I['Normal'] = n('ShaderNodeBump', {'Strength': bump[1], 'Distance': bump[2], 'Height': nz.outputs[0]}).outputs[0]
    finish(n, n('ShaderNodeBsdfPrincipled', I).outputs[0], haze); return m

def mat_terrain():
    m = bpy.data.materials.new('Terrain'); m.use_nodes = True; n = N(m)
    c = n('ShaderNodeVertexColor', layer_name='Col').outputs[0]
    P = n('ShaderNodeNewGeometry').outputs['Position']
    a = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .16, 'Detail': 9., 'Roughness': .68})
    b = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .035, 'Detail': 8., 'Roughness': .62})
    v = n('ShaderNodeMapRange', {0: a.outputs[0], 1: .3, 2: .72, 3: .45, 4: 1.55}).outputs[0]
    vb = n('ShaderNodeMapRange', {0: b.outputs[0], 1: .3, 2: .7, 3: .7, 4: 1.3}).outputs[0]
    col = n('ShaderNodeVectorMath', {0: c, 'Scale': n.math('MULTIPLY', v, vb)}, operation='SCALE').outputs[0]
    h = n.math('ADD', n.math('MULTIPLY', a.outputs[0], 1.9), n.math('MULTIPLY', b.outputs[0], 5.))
    bp = n('ShaderNodeBump', {'Strength': .85, 'Distance': 1., 'Height': h}).outputs[0]
    finish(n, n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .95, 'Normal': bp, 'Specular IOR Level': .15}).outputs[0]); return m
def mat_water():
    m = bpy.data.materials.new('Water'); m.use_nodes = True; n = N(m)
    P = n('ShaderNodeNewGeometry').outputs['Position']
    s = n('ShaderNodeVectorMath', {0: P, 1: (1., .45, 1.)}, operation='MULTIPLY').outputs[0]
    a = n('ShaderNodeTexNoise', {'Vector': s, 'Scale': .55, 'Detail': 7., 'Roughness': .6}).outputs[0]
    bp = n('ShaderNodeBump', {'Strength': .5, 'Distance': .45, 'Height': a}).outputs[0]
    finish(n, n('ShaderNodeBsdfPrincipled', {'Base Color': (.022, .05, .052, 1), 'Roughness': .10, 'IOR': 1.33, 'Normal': bp}).outputs[0]); return m
def mat_tree():
    m = bpy.data.materials.new('Conifer'); m.use_nodes = True; n = N(m)
    r = n('ShaderNodeObjectInfo').outputs['Random']
    col = n.mix(r, (.020, .034, .014), (.062, .070, .022))
    finish(n, n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .9, 'Specular IOR Level': .1}).outputs[0]); return m
def mat_concrete():
    m = bpy.data.materials.new('Concrete'); m.use_nodes = True; n = N(m)
    P = n('ShaderNodeNewGeometry').outputs['Position']
    st = n('ShaderNodeVectorMath', {0: P, 1: (1., 1., .12)}, operation='MULTIPLY').outputs[0]
    a = n('ShaderNodeTexNoise', {'Vector': st, 'Scale': .5, 'Detail': 8., 'Roughness': .65}).outputs[0]
    z = n('ShaderNodeSeparateXYZ', {0: P}).outputs[2]
    seam = n.math('LESS_THAN', n.math('FRACT', n.math('DIVIDE', z, 5.)), .025)
    col = n.mix(n('ShaderNodeMapRange', {0: a, 1: .3, 2: .7}).outputs[0], (.27, .25, .225), (.52, .49, .45))
    col = n.mix(n.math('MULTIPLY', seam, .55), col, (.12, .11, .10))
    finish(n, n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .85, 'Normal': n('ShaderNodeBump', {'Strength': .3, 'Distance': .1, 'Height': a}).outputs[0]}).outputs[0]); return m
def mat_skin():
    m = bpy.data.materials.new('Jet skin'); m.use_nodes = True; n = N(m)
    P = n('ShaderNodeTexCoord').outputs['Object']
    cam = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .33, 'Detail': 1.5}).outputs[0]
    f = n('ShaderNodeMapRange', {0: cam, 1: .47, 2: .53}).outputs[0]
    col = n.mix(f, (.135, .150, .165), (.235, .250, .265))
    dirt = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeVectorMath', {0: P, 1: (2.2, .35, 2.2)}, operation='MULTIPLY').outputs[0], 'Scale': 1.6, 'Detail': 8., 'Roughness': .7}).outputs[0]
    dm = n('ShaderNodeMapRange', {0: dirt, 1: .3, 2: .75, 3: .72, 4: 1.12}).outputs[0]
    col = n('ShaderNodeVectorMath', {0: col, 'Scale': dm}, operation='SCALE').outputs[0]
    def lines(vec, sc, w, h):
        return n('ShaderNodeTexBrick', {'Vector': vec, 'Color1': (1,1,1,1), 'Color2': (1,1,1,1), 'Mortar': (0,0,0,1), 'Scale': sc, 'Mortar Size': .006, 'Mortar Smooth': .3, 'Brick Width': w, 'Row Height': h}, offset=.37, squash=.8, squash_frequency=3).outputs[0]
    top = lines(P, 1., 1.15, .82)
    sx = n('ShaderNodeSeparateXYZ', {0: P}); side = lines(n('ShaderNodeCombineXYZ', {0: sx.outputs[1], 1: sx.outputs[2]}).outputs[0], 1., 1.3, .46)
    nz = n.math('ABSOLUTE', n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeTexCoord').outputs['Normal']}).outputs[2])
    ln = n.mix(n.math('GREATER_THAN', nz, .6), side, top)
    col = n.mix(1., col, n.mix(ln, (.45, .45, .47), (1., 1., 1.)), 'MULTIPLY')
    bp = n('ShaderNodeBump', {'Strength': .35, 'Distance': .01, 'Height': ln}).outputs[0]
    finish(n, n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': .08, 'Roughness': n('ShaderNodeMapRange', {0: dirt, 1: .3, 2: .7, 3: .46, 4: .62}).outputs[0], 'Normal': bp}).outputs[0]); return m
def mat_shell():
    m = bpy.data.materials.new('Helmet shell'); m.use_nodes = True; n = N(m)
    p = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeTexCoord').outputs['Object']}); x = n.math('ABSOLUTE', p.outputs[0]); up = n.math('GREATER_THAN', p.outputs[2], E.z+.06)
    red = n.math('MULTIPLY', n.math('LESS_THAN', x, .018), up); band = n.math('MULTIPLY', n.math('MULTIPLY', n.math('LESS_THAN', x, .028), n.math('GREATER_THAN', x, .021)), up)
    col = n.mix(band, n.mix(red, (.33, .34, .34), (.40, .03, .02)), (.04, .045, .05))
    finish(n, n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .34}).outputs[0], False); return m
def mat_glow(name, col, strength, power=2.2, axis=None, noise=0., amt=1.):
    """soft see-through shell: dense in the middle, fades at the rim and along +axis (0..1 in generated Y)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m)
    fc = n('ShaderNodeLayerWeight', {0: .5}).outputs['Facing']
    a = n.math('POWER', n.math('SUBTRACT', 1., fc), power)
    g = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeTexCoord').outputs['Generated']}).outputs[1]
    if axis: a = n.math('MULTIPLY', a, n.math('POWER', g, axis))
    if noise:
        nz = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeTexCoord').outputs['Object'], 'Scale': noise, 'Detail': 6., 'Roughness': .65}).outputs[0]
        a = n.math('MULTIPLY', a, n('ShaderNodeMapRange', {0: nz, 1: .36, 2: .66}).outputs[0])
    a = n.math('MULTIPLY', a, amt); lp = n('ShaderNodeLightPath').outputs['Is Shadow Ray']
    a = n.math('MULTIPLY', a, n.math('SUBTRACT', 1., n.math('MULTIPLY', lp, .85)))
    em = n('ShaderNodeEmission', {0: (*col, 1), 1: strength}).outputs[0]
    n('ShaderNodeOutputMaterial', {0: n('ShaderNodeMixShader', {0: n.math('MINIMUM', a, 1.), 1: n('ShaderNodeBsdfTransparent').outputs[0], 2: em}).outputs[0]}); return m
def mat_glass(name, tint, refl=.12, rough=.0, k=.8):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m)
    fr = n('ShaderNodeFresnel', {0: 1.35}).outputs[0]
    f = n.math('ADD', n.math('MULTIPLY', fr, k), refl*.25, True)
    f = n.math('MULTIPLY', f, n.math('SUBTRACT', 1., n('ShaderNodeLightPath').outputs['Is Shadow Ray']))
    n('ShaderNodeOutputMaterial', {0: n('ShaderNodeMixShader', {0: f, 1: n('ShaderNodeBsdfTransparent', {0: (*tint, 1)}).outputs[0], 2: n('ShaderNodeBsdfGlossy', {'Roughness': rough}).outputs[0]}).outputs[0]}); return m
def mat_image(name, path, strength, alpha):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m)
    im = n('ShaderNodeTexImage', {0: n('ShaderNodeTexCoord').outputs['UV']}, image=bpy.data.images.load(path)); im.extension = 'CLIP'; im.image.pack()
    em = n('ShaderNodeEmission', {0: im.outputs[0], 1: strength}).outputs[0]
    s = em
    if alpha: s = n('ShaderNodeMixShader', {0: im.outputs[1], 1: n('ShaderNodeBsdfTransparent').outputs[0], 2: em}).outputs[0]
    n('ShaderNodeOutputMaterial', {0: s}); return m

# ------------------------------------------------------------------ world
def build_world():
    w = bpy.data.worlds.new('Sky'); bpy.context.scene.world = w; w.use_nodes = True
    n = N(w); D = n('ShaderNodeNewGeometry').outputs['Incoming']
    V = n('ShaderNodeVectorMath', {0: D, 'Scale': -1.}, operation='SCALE').outputs[0]
    s = n('ShaderNodeSeparateXYZ', {0: V}); z = n.math('MAXIMUM', s.outputs[2], 0.)
    dot = n.math('MAXIMUM', n('ShaderNodeVectorMath', {0: V, 1: tuple(SUN)}, operation='DOT_PRODUCT').outputs['Value'], 0.)
    ramp = n('ShaderNodeValToRGB', {0: z}); e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0., (.50, .56, .62, 1); e[1].position, e[1].color = .75, (.045, .115, .27, 1)
    x = e.new(.16); x.color = (.27, .40, .57, 1)
    col = n.mix(n.math('MULTIPLY', n.math('POWER', dot, 26.), .85), ramp.outputs[0], (1.10, .62, .28))
    pz = n.math('ADD', z, .09)
    uv = n('ShaderNodeCombineXYZ', {0: n.math('DIVIDE', s.outputs[0], pz), 1: n.math('MULTIPLY', n.math('DIVIDE', s.outputs[1], pz), .42)}).outputs[0]
    nz = n('ShaderNodeTexNoise', {'Vector': uv, 'Scale': 1.15, 'Detail': 9., 'Roughness': .6, 'Distortion': .5}).outputs[0]
    cl = n.math('MULTIPLY', n('ShaderNodeMapRange', {0: nz, 1: .46, 2: .70, 3: 0., 4: .9}).outputs[0], n('ShaderNodeMapRange', {0: z, 1: .02, 2: .2}).outputs[0])
    cc = n.mix(n.math('POWER', dot, 3.), (.72, .72, .76), (2.3, 1.55, .92))
    col = n.mix(cl, col, cc)
    lp = n('ShaderNodeLightPath').outputs['Is Camera Ray']
    disc = n('ShaderNodeMapRange', {0: dot, 1: math.cos(math.radians(.42)), 2: math.cos(math.radians(.30))}).outputs[0]
    glow = n.math('ADD', n.math('MULTIPLY', n.math('POWER', dot, 2600.), 5.), n.math('MULTIPLY', n.math('POWER', dot, 160.), .6))
    add = n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', disc, 40.), glow), lp)
    col = n('ShaderNodeVectorMath', {0: col, 1: n('ShaderNodeVectorMath', {0: (1., .80, .52), 'Scale': add}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0]
    n('ShaderNodeOutputWorld', {0: n('ShaderNodeBackground', {0: col, 1: n.math('SUBTRACT', 1.45, n.math('MULTIPLY', lp, .5))}).outputs[0]})
    L = bpy.data.lights.new('Sun', 'SUN'); L.energy = 6.4; L.color = (1., .80, .57); L.angle = math.radians(.6)
    o = link(bpy.data.objects.new('Sun', L)); o.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()

# ------------------------------------------------------------------ valley
def build_valley(ny=1450, nx=760):
    y = np.linspace(-1700, 5600, ny); u = np.linspace(-1, 1, nx); k = 3.3
    s = 1750*np.sinh(k*u)/np.sinh(k)
    Y, S = np.meshgrid(y, s, indexing='ij'); X = S+cx(Y); H = height(X, Y)
    v = np.stack([X, Y, H], -1).reshape(-1, 3)
    i = np.arange((ny-1)*nx).reshape(ny-1, nx)[:, :-1].ravel()
    o = mesh_np('Valley terrain', v, np.stack([i, i+1, i+nx+1, i+nx], 1), mat_terrain())
    gx = np.gradient(H, axis=1)/np.maximum(np.gradient(X, axis=1), .1); gy = np.gradient(H, axis=0)/(y[1]-y[0])
    sl = np.sqrt(gx**2+gy**2)
    n1 = fbm(X, Y, 1/60., 4); hh = H+22*n1+X*.10+Y*.04; strata = .5+.9*fbm(hh, hh*0+3.3, 1/19., 4)+.5*n1
    C = lambda *c: np.array(c)
    rock = C(.235, .215, .195)+(strata[..., None]-.5)*C(.20, .175, .15)
    grass = C(.085, .092, .030)+n1[..., None]*C(.05, .03, .01)
    g = 1-sstep(.75, 1.25, sl+n1*.7); col = rock*(1-g[..., None])+grass*g[..., None]
    gr = 1-sstep(3.0, 6.5, H); col = col*(1-gr[..., None])+C(.27, .245, .21)*gr[..., None]
    sn = sstep(585, 700, H+60*n1)*(1-sstep(1.1, 1.7, sl)); col = col*(1-sn[..., None])+C(.80, .82, .86)*sn[..., None]
    ca = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', np.concatenate([np.clip(col, .01, 1), np.ones_like(H)[..., None]], -1).astype(np.float32).ravel())
    w = np.array([[-900, -1700, 0], [900, -1700, 0], [900, 5600, 0], [-900, 5600, 0]]); mesh_np('River', w, [[0, 1, 2, 3]], mat_water())
    return o

def tree_mesh(name, m, seed):
    r = np.random.default_rng(seed); V = []; F = []; L = 7; S = 9
    for l in range(L):
        z0 = .08+.80*l/L; z1 = z0+.30*(1-l/L*.45); rad = .20*(1-l/L)**.8+.02; b = len(V); V.append((0, 0, min(z1, 1.)))
        for j in range(S*2):
            a = math.pi*j/S+l; q = rad*(1 if j % 2 else .52)*r.uniform(.75, 1.2); V.append((q*math.cos(a), q*math.sin(a), z0+r.uniform(-.03, .02)))
        F += [(b, b+1+j, b+1+(j+1) % (S*2)) for j in range(S*2)]
    b = len(V)
    for z in (0, .3):
        for j in range(5): V.append((.018*math.cos(j*1.257), .018*math.sin(j*1.257), z))
    F += [(b+j, b+(j+1) % 5, b+5+(j+1) % 5, b+5+j) for j in range(5)]
    return pydata(name, V, F, m)
def build_forest(count=95000):
    m = mat_tree(); k = 0
    y = rng.uniform(-900, 4300, count*8); s = rng.laplace(0, 230, count*8); s += np.sign(s)*46
    x = cx(y)+s; h = height(x, y); e = 3.
    sl = np.hypot(height(x+e, y)-height(x-e, y), height(x, y+e)-height(x, y-e))/(2*e)
    den = fbm(x, y, 1/170., 4)*1.8+.78-sstep(300, 520, h)
    ok = (h > 4.5) & (sl < 1.15) & (rng.random(len(x)) < den) & (np.abs(s) < 1300)
    for p in PYL: ok &= np.hypot(x-(cx(BY)+p), y-BY) > 15
    x, y, h = x[ok][:count], y[ok][:count], h[ok][:count]; print('trees', len(x))
    sz = rng.gamma(9, 1/9., len(x))*14.5; a = rng.uniform(0, 6.283, len(x)); kind = rng.integers(0, 3, len(x))
    for t in range(3):
        q = kind == t; X, Y, H, S, A = x[q], y[q], h[q]-.5, sz[q], a[q]; n = len(X)
        # quad emitters: instance scale = sqrt(face area)
        c = [(np.cos(A+b)*S*.7071, np.sin(A+b)*S*.7071) for b in (0, math.pi/2, math.pi, 1.5*math.pi)]
        v = np.stack([np.stack([X+dx, Y+dy, H], -1) for dx, dy in c], 1).reshape(-1, 3)
        em = mesh_np(f'Forest {t+1}', v, np.arange(4*n).reshape(-1, 4), smooth=False)
        tr = tree_mesh(f'Conifer {t+1}', m, t+11); tr.parent = em
        em.instance_type = 'FACES'; em.use_instance_faces_scale = True; em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
    return x, y, h

# ------------------------------------------------------------------ bridge
def build_bridge():
    col = bpy.data.collections.new('Bridge'); bpy.context.scene.collection.children.link(col)
    con = mat_concrete(); steel = mat('Bridge steel', (.62, .62, .60), .45, .3, True); cab = mat('Cable', (.80, .79, .76), .4, .2, True)
    asp = mat('Asphalt', (.05, .05, .052), .85, 0, True); x0 = float(cx(BY)); W = 15.
    def octo(x, y, z, hx, hy, c=.28):
        c *= min(hx, hy); return [(x+a, y+b, z) for a, b in ((hx, -hy+c), (hx, hy-c), (hx-c, hy), (-hx+c, hy), (-hx, hy-c), (-hx, -hy+c), (-hx+c, -hy), (hx-c, -hy))]
    xs = [-330, -214, *sorted(PYL), 214, 330]
    for p in PYL+[-214., 214.]:
        x = x0+p; g = float(height(np.array([x]), np.array([BY]))[0])
        if g > DECK-6: continue
        loft('Pier', [octo(x, BY, g-14, 5.2, 9.5), octo(x, BY, g+.35*(DECK-g), 4.1, 7.6), octo(x, BY, DECK-2, 3.1, 5.6)], con, col, sharp=30)
        if abs(p) < 200:
            mh = 72.
            for sg in (-1, 1):
                loft('Mast leg', [octo(x, BY+sg*5.2, DECK-2, 1.7, 1.5), octo(x, BY+sg*.9, DECK+mh*.62, 1.35, 1.1)], con, col, sharp=30)
            loft('Mast head', [octo(x, BY, DECK+mh*.58, 1.5, 2.1), octo(x, BY, DECK+mh, 1.05, 1.2)], con, col, sharp=30)
            for i in range(10):
                for sg in (-1, 1): tube('Stay', [(x+sg*(4+i*4.05), BY, DECK+1.6), (x+sg*.8, BY, DECK+mh*(.60+.036*i))], .085, cab, col, 2)
    sec = [(-W/2, 1.6), (-W/2, 1.0), (-W/2+3.6, -2.4), (W/2-3.6, -2.4), (W/2, 1.0), (W/2, 1.6)]
    loft('Deck girder', [[(x0+x, BY+a, DECK+b) for a, b in sec] for x in np.linspace(-420, 420, 60)], steel, col, sharp=20)
    box('Road', (x0, BY, DECK+1.64), (840, W-1.6, .1), asp, col)
    for sg in (-1, 1):
        for h in (.5, .95): box('Rail', (x0, BY+sg*(W/2-.35), DECK+1.6+h), (840, .07, .09), steel, col)
        v = []; f = []
        for i in range(281):
            b = len(v); X = x0-420+i*3
            v += [(X+a, BY+sg*(W/2-.35)+c, DECK+1.6+z) for a, c, z in ((-.04,-.04,0),(.04,-.04,0),(.04,.04,0),(-.04,.04,0),(-.04,-.04,1),(.04,-.04,1),(.04,.04,1),(-.04,.04,1))]
            f += [tuple(b+q for q in t) for t in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7))]
        pydata('Rail posts', v, f, steel, col)
    paint = [mat('Truck white', (.75, .75, .73), .4, 0, True), mat('Car red', (.35, .02, .02), .3, .1, True), mat('Car dark', (.03, .035, .05), .3, .2, True)]
    for i, (x, l, h, lane) in enumerate([(-75, 14, 3.9, 1), (-12, 4.4, 1.4, -1), (13, 14, 3.9, 1), (34, 4.6, 1.5, -1), (66, 15, 3.9, -1), (95, 4.4, 1.4, 1), (-118, 4.5, 1.4, -1)]):
        p = paint[0 if l > 9 else 1+i % 2]; Y = BY+lane*3.1; Z = DECK+1.7; X = x0+x; big = l > 9; w = 2.45 if big else 1.8
        if big:
            box('Trailer', (X-lane*1.6, Y, Z+2.6), (l-3.4, w, 2.7), p, col, bevel=.06); box('Cab', (X+lane*(l/2-1.0), Y, Z+1.75), (2.1, w-.1, 2.5), paint[1], col, bevel=.18); box('Windscreen', (X+lane*(l/2+.03), Y, Z+2.3), (.1, w-.4, .9), paint[2], col)
        else:
            box('Car body', (X, Y, Z+.62), (l, w, .62), p, col, bevel=.16); box('Car cabin', (X-lane*.2, Y, Z+1.13), (l*.52, w-.22, .52), paint[2], col, bevel=.18)
        for q in ((-.38, -.24, .36) if big else (-.31, .31)):
            for sg in (-1, 1): box('Wheel', (X+lane*q*l, Y+sg*(w/2-.12), Z+.34), (.8 if big else .64, .22, .68), asp, col, bevel=.2)

# ------------------------------------------------------------------ jet (nose +Y)
def sup(y, hw, up, dn, zc, ex, cx_=0., n=56, shear=0.):
    r = []
    for j in range(n):
        a = 2*math.pi*j/n; c, s = math.cos(a), math.sin(a)
        x = math.copysign(abs(c)**(2/ex), c)*hw; z = math.copysign(abs(s)**(2/ex), s)*(up if s > 0 else dn)
        r.append((cx_+x, y+shear*z, zc+z))
    return r
def smooth_sections(tab, n):
    from scipy.interpolate import PchipInterpolator as P
    t = np.array(tab, float); o = np.argsort(t[:, 0]); t = t[o]; f = P(t[:, 0], t[:, 1:]); ys = np.linspace(t[0, 0], t[-1, 0], n)
    return [(y, *f(y)) for y in ys][::-1]
FUS = [(10.2, .02, .02, .02, -.02, 2.), (9.9, .10, .09, .09, -.02, 2.), (9., .30, .27, .27, .0, 2.), (7.6, .56, .50, .50, .04, 2.1), (6.2, .74, .66, .66, .08, 2.2),
       (4.6, .86, .78, .78, .12, 2.3), (3., .92, .92, .80, .14, 2.4), (1., .95, 1.0, .74, .14, 2.5), (-2., .92, .88, .62, .10, 2.6), (-5., .75, .66, .50, .06, 2.6), (-7.6, .42, .36, .32, .06, 2.4), (-8.6, .12, .10, .10, .06, 2.)]
def airfoil(le, te, th, up=Vector((0, 0, 1)), n=9):
    le, te = Vector(le), Vector(te); pts = []
    xs = [.5-.5*math.cos(math.pi*i/n) for i in range(n+1)]; T = lambda x: th*(2.97*math.sqrt(x)-1.26*x-3.516*x*x+2.843*x**3-1.036*x**4)
    for x in xs: pts.append(tuple(le.lerp(te, x)+up*T(x)))
    for x in xs[::-1][1:-1]: pts.append(tuple(le.lerp(te, x)-up*T(x)))
    return pts
def build_jet():
    root = link(bpy.data.objects.new('JET', None)); root.empty_display_size = 8; root.rotation_mode = 'QUATERNION'
    ext = bpy.data.collections.new('Jet exterior'); fx = bpy.data.collections.new('Jet FX'); hood = bpy.data.collections.new('Jet nose and canopy')
    for c in (ext, fx, hood): bpy.context.scene.collection.children.link(c)
    skin = mat_skin(); dark = mat('Duct', (.012, .012, .013), .7); metal = mat('Nozzle', (.17, .145, .125), .34, .95, bump=(22, .25, .01))
    grey = mat('Radome', (.10, .108, .115), .42, .1); edge = mat('Edge', (.30, .31, .32), .4, .3)
    S = smooth_sections(FUS, 90)
    loft('Nose', [sup(*s) for s in S if s[0] > 8.35], grey, hood)
    loft('Fuselage', [sup(*s) for s in S if s[0] < 8.5], skin, hood)
    for sg in (-1, 1):
        nac = [(3.4, .62, .66, .66, -.10, 4.6), (2.2, .72, .74, .74, -.08, 4.4), (0., .80, .80, .80, -.04, 4.), (-3., .82, .78, .78, .0, 3.4), (-6., .78, .72, .72, .02, 2.6), (-8.1, .68, .66, .66, .03, 2.1)]
        xc = lambda y: sg*(1.50-.36*float(sstep(-6, 2.5, np.array(0-y*1.0)+0)) if False else 1.50-.45*float(sstep(1., 8., -y+1.)))
        loft('Nacelle', [sup(*s, cx_=xc(s[0]), shear=.42*float(sstep(1.2, 3.4, s[0]))) for s in smooth_sections(nac, 40)], skin, ext, caps=(False, True))
        loft('Intake duct', [sup(3.39, .57, .61, .61, -.10, 4.6, xc(3.4), shear=.42), sup(1.4, .50, .5, .5, -.05, 3., xc(3.4), shear=0.)], dark, ext, caps=(False, True))
        box('Diverter', (sg*.93, 2.6, -.05), (.14, 2.2, .8), dark, ext)
        nx = xc(-8.1)
        loft('Nozzle', [sup(y, r, r, r, .03, 2., nx, 40) for y, r in ((-7.9, .665), (-8.5, .655), (-9.2, .58), (-9.75, .50), (-9.75, .47), (-9.1, .50), (-8.6, .52))], metal, ext, caps=(False, False), sharp=25)
        for i in range(18):
            a = i*math.pi/9; tube('Petal', [(nx+.662*math.cos(a), -8.5, .03+.662*math.sin(a)), (nx+.588*math.cos(a), -9.2, .03+.588*math.sin(a)), (nx+.508*math.cos(a), -9.74, .03+.508*math.sin(a))], .016, dark, ext, 1)
        # burner
        pydata('Burner core', sup(-8.7, .5, .5, .5, .03, 2., nx, 40), [tuple(range(40))], bpy.data.materials.get('Burner core') or mat('Burner core', (0, 0, 0), 1, emis=((1., .33, .07), 11.)), fx)
        gA = bpy.data.materials.get('Plume') or mat_glow('Plume', (1., .30, .07), 4.2, 1.5, 2.6, amt=.42); gB = bpy.data.materials.get('Plume core') or mat_glow('Plume core', (.55, .55, 1.), 6.5, 1.5, 1.6, amt=.75)
        loft('Plume', [sup(-9.2-6.8*t, *(3*[.46*(1-t)**.55*(1+.10*math.sin(t*26))+.01]), .03, 2., nx, 28) for t in np.linspace(0, 1, 46)][::-1], gA, fx)
        loft('Plume core', [sup(-9.0-3.6*t, *(3*[.27*(1-t)**.6*(1+.30*math.sin(t*22))+.008]), .03, 2., nx, 28) for t in np.linspace(0, 1, 46)][::-1], gB, fx)
        # leading-edge extension, wing, stabilator, fin
        loft('LEX', [airfoil((sg*.70, 5.9, .32), (sg*.70, .2, .32), .012), airfoil((sg*1.55, 3.0, .30), (sg*1.55, .0, .30), .05), airfoil((sg*2.32, 1.35, .24), (sg*2.32, -.6, .24), .05)], skin, ext)
        loft('Wing', [airfoil((sg*1.5, 2.0, .22), (sg*1.5, -5.7, .16), .15), airfoil((sg*2.3, 1.2, .21), (sg*2.3, -5.6, .15), .14), airfoil((sg*6.55, -3.1, .02), (sg*6.55, -5.35, .0), .045)], skin, ext, sharp=50)
        tube('Tip rail', [(sg*6.62, -2.2, .02), (sg*6.62, -5.5, 0)], .055, edge, ext)
        loft('Stabilator', [airfoil((sg*1.6, -6.4, .02), (sg*1.6, -9.3, .0), .07), airfoil((sg*4.55, -8.7, -.05), (sg*4.55, -10.2, -.06), .025)], skin, ext)
        up = Vector((sg*math.cos(math.radians(24)), 0, -math.sin(math.radians(24)))).normalized()
        loft('Fin', [airfoil((sg*1.62, -4.1, .55), (sg*1.62, -8.0, .50), .07, up), airfoil((sg*2.92, -7.1, 3.45), (sg*2.92, -8.75, 3.40), .03, up)], skin, ext)
        box('Beacon', (sg*6.62, -2.15, .02), (.07, .16, .07), mat('Nav '+('green' if sg > 0 else 'red'), (0, 0, 0), .5, emis=(((.1, 1, .3) if sg > 0 else (1, .06, .03)), 14.)), ext)
    # canopy
    gl = mat_glass('Canopy glass', (.80, .76, .66), .35); frame = mat('Canopy frame', (.05, .052, .055), .45, .2)
    ellipsoid('Canopy', (0, 4.65, .72), (.60, 2.05, .92), gl, hood, 64, lambda x, y, z: z > .02)
    tube('Canopy sill', [(.60*math.cos(a), 4.65+2.05*math.sin(a), .75) for a in np.linspace(0, 2*math.pi, 60)], .04, frame, hood)
    tube('Canopy bow', [(.60*.88*math.cos(a), 5.62, .72+.92*.88*math.sin(a)) for a in np.linspace(0, math.pi, 30)], .035, frame, hood)
    # vapour
    vap = mat_glow('Vapour', (.95, .93, .92), 1.05, 1.5, 1.4, noise=.5, amt=.6);
    vx = bpy.data.collections.new('Vapour'); bpy.context.scene.collection.children.link(vx)
    for sg in (-1, 1):
        tube('Tip vortex', [(sg*(6.62+.25*math.sin(i*.35)*i/60), -5.4-i*1.5, .0+.2*math.sin(i*.27)*i/60) for i in range(60)], .16, vap, vx, 5, lambda t: .35+2.6*t)
    for c in (ext, fx, hood, vx):
        for o in c.objects: o.parent = root
    return root, ext, fx, hood, vx

# ------------------------------------------------------------------ cockpit (eye point E)
def screens():
    from PIL import Image, ImageDraw, ImageFont
    fp = ROOT_+'/fonts/DejaVuSansMono-Bold.ttf'
    F = lambda s: ImageFont.truetype(fp, s) if os.path.exists(fp) else ImageFont.load_default(s)
    G = (70, 255, 130, 255); im = Image.new('RGBA', (1024, 1024), (70, 255, 130, 0)); d = ImageDraw.Draw(im)
    for i, a in enumerate((-10, -5, 0, 5, 10)):
        y = 512-a*34; w = 250 if a == 0 else 130
        for sg in (-1, 1):
            d.line([(512+sg*70, y), (512+sg*(70+w), y)], G, 6)
            if a: d.line([(512+sg*(70+w), y), (512+sg*(70+w), y+(22 if a > 0 else -22))], G, 6); d.text((512+sg*(110+w), y), str(abs(a)), G, F(34), 'mm')
    d.ellipse((486, 520, 538, 572), outline=G, width=6); d.line([(486, 546), (446, 546)], G, 6); d.line([(538, 546), (578, 546)], G, 6); d.line([(512, 520), (512, 494)], G, 6)
    d.rectangle((60, 468, 216, 544), outline=G, width=6); d.text((138, 506), '486', G, F(54), 'mm'); d.rectangle((808, 468, 964, 544), outline=G, width=6); d.text((886, 506), '180', G, F(54), 'mm')
    for i in range(-6, 7): d.line([(512+i*46, 90), (512+i*46, 90+(34 if i % 2 == 0 else 20))], G, 5)
    for i, t in ((-4, '35'), (0, '36'), (4, '01')): d.text((512+i*46, 62), t, G, F(36), 'mm')
    d.text((80, 640), 'G 7.8', G, F(40)); d.text((80, 690), 'M 0.74', G, F(40)); d.text((820, 640), 'R 0180', G, F(40)); im.save(f'{HERE}/hud.png')
    for k in range(3):
        im = Image.new('RGB', (512, 512), (3, 9, 10)); d = ImageDraw.Draw(im); g = (60, 220, 130); c = (70, 190, 230); a = (250, 170, 50)
        if k == 0:
            for r in (80, 150, 220): d.ellipse((256-r, 256-r, 256+r, 256+r), outline=(30, 110, 80), width=3)
            for q in range(0, 360, 30): d.line([(256+205*math.cos(math.radians(q)), 256+205*math.sin(math.radians(q))), (256+220*math.cos(math.radians(q)), 256+220*math.sin(math.radians(q)))], g, 4)
            pts = [(256+60*math.sin(i/9)+i*.6-60, 500-i*5) for i in range(96)]; d.line(pts, c, 14); d.polygon([(256, 236), (244, 272), (268, 272)], a)
        if k == 1:
            d.rectangle((0, 0, 512, 250), (28, 84, 140)); d.rectangle((0, 250, 512, 512), (88, 60, 30)); d.line([(0, 250), (512, 250)], (240, 240, 240), 5)
            for j in range(-3, 4): d.line([(206, 250+j*48), (306, 250+j*48)], (240, 240, 240), 3)
            d.line([(130, 256), (215, 256)], a, 9); d.line([(297, 256), (382, 256)], a, 9)
        if k == 2:
            for i, v in enumerate((.94, .92, .61, .58)):
                x = 70+i*104; d.rectangle((x, 90, x+50, 400), outline=(60, 90, 90), width=3); d.rectangle((x+5, 396-300*v, x+45, 396), fill=g if v < .9 else a); d.text((x+25, 60), str(int(v*100)), (220, 240, 235), F(30), 'mm')
            d.text((256, 450), 'N1  N1  FF  FF', c, F(30), 'mm')
        im.save(f'{HERE}/mfd{k}.png')
def quad(name, c, w, h, m, col, tilt=0.):
    up = Vector((0, math.sin(tilt), math.cos(tilt))); r = Vector((1, 0, 0)); c = Vector(c)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(c-r*w/2-up*h/2), tuple(c+r*w/2-up*h/2), tuple(c+r*w/2+up*h/2), tuple(c-r*w/2+up*h/2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', t) for i, t in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(m)
    return link(bpy.data.objects.new(name, me), col)
def build_cockpit(root):
    screens(); ck = bpy.data.collections.new('Cockpit'); pl = bpy.data.collections.new('Pilot')
    for c in (ck, pl): bpy.context.scene.collection.children.link(c)
    blk = mat('Panel', (.022, .023, .025), .85, bump=(60, .15, .002), **{'Specular IOR Level': .25}); gry = mat('Console', (.085, .09, .095), .55, bump=(80, .12, .002)); knob = mat('Knob', (.012, .012, .012), .35); lab = mat('Switch', (.55, .55, .52), .4)
    e = E
    shield = [[(e.x+x*w, e.y+y, e.z+z-.055*abs(x)**2.6) for x in np.linspace(-1, 1, 25)]+[(e.x+x*w, e.y+y, e.z+z-.30) for x in np.linspace(1, -1, 25)] for y, z, w in ((.60, -.205, .43), (.72, -.185, .45), (1.0, -.20, .45), (1.35, -.27, .42))]
    loft('Glareshield', shield, blk, ck, sharp=35)
    box('Main panel', (0, e.y+.63, e.z-.43), (.86, .05, .42), gry, ck, (math.radians(-12), 0, 0), .01)
    for k, x in enumerate((-.265, 0, .265)):
        box('MFD bezel', (x, e.y+.592, e.z-.385), (.215, .03, .215), blk, ck, (math.radians(-12), 0, 0), .008)
        quad('MFD', (x, e.y+.5735, e.z-.385), .172, .172, mat_image(f'MFD {k}', f'{HERE}/mfd{k}.png', 1.15, False), ck, math.radians(12))
        for sg in (-1, 1):
            for j in range(5):
                box('Key', (x+sg*.0975, e.y+.572+(j-2)*.0066, e.z-.385+(j-2)*.034), (.013, .012, .018), lab if j == 2 else knob, ck, (math.radians(-12), 0, 0))
    box('HUD base', (0, e.y+.62, e.z-.175), (.17, .20, .07), blk, ck, None, .015)
    glass = mat_glass('HUD glass', (.88, .97, .90), .06, .0, .25)
    quad('HUD combiner', (0, e.y+.66, e.z-.045), .20, .20, glass, ck, math.radians(-14)); quad('HUD symbols', (0, e.y+.655, e.z-.030), .165, .165, mat_image('HUD symbols', f'{HERE}/hud.png', 2.0, True), ck, 0)
    for sg in (-1, 1):
        box('HUD post', (sg*.104, e.y+.665, e.z-.055), (.008, .02, .21), blk, ck, (math.radians(14), 0, 0))
        box('Side console', (sg*.36, e.y+.02, e.z-.60), (.20, 1.15, .22), gry, ck, None, .01); box('Side wall', (sg*.52, e.y+.05, e.z-.50), (.08, 1.7, .52), blk, ck, None, .03)
        for i in range(26): box('Switch', (sg*(.30+.045*(i % 3)), e.y+.50-.034*i, e.z-.482), (.014, .014, .024), lab if i % 4 == 0 else knob, ck)
    al = mat('Bow', (.04, .042, .045), .5, .3)
    tube('Bow', [(.545*math.cos(a), e.y+.97-.12*math.sin(a), e.z-.29+.72*math.sin(a)) for a in np.linspace(0, math.pi, 40)], .024, al, ck, 6)
    for sg in (-1, 1): tube('Sill', [(sg*.545, e.y+1.05, e.z-.29), (sg*.565, e.y+.2, e.z-.27), (sg*.545, e.y-1.0, e.z-.25)], .035, al, ck, 6)
    ellipsoid('Canopy inner', (0, e.y+.15, e.z-.40), (.60, 2.0, .94), mat_glass('Canopy inner glass', (.96, .95, .91), .04, .0, .10), ck, 64, lambda x, y, z: z > .1)
    loft('Nose seen from cockpit', [sup(*s) for s in smooth_sections(FUS, 60) if s[0] > 5.7], bpy.data.materials['Radome'], ck)
    # pilot
    suit = mat('Flight suit', (.070, .078, .045), .85, bump=(40, .5, .01)); shell = mat_shell(); rub = mat('Mask', (.022, .023, .024), .5); strap = mat('Strap', (.16, .15, .11), .8); glove = mat('Glove', (.10, .105, .085), .75, bump=(120, .4, .003))
    vis = mat('Visor', (.030, .020, .010), .025, .0, **{'Coat Weight': 1., 'Coat Roughness': .0, 'Specular IOR Level': 1., 'IOR': 2.2})
    h = e+Vector((0, -.03, .02))
    ellipsoid('Helmet', h, (.132, .158, .150), shell, pl, 64, lambda x, y, z: not (y > .55 and z < .28 and abs(x) < .72))
    ellipsoid('Visor', h+Vector((0, .006, .0)), (.138, .164, .150), vis, pl, 300, lambda x, y, z: y > .28 and -.30 < z < .50+.10*(1-abs(x)))
    ellipsoid('Visor cover', h+Vector((0, .004, .004)), (.142, .166, .156), shell, pl, 300, lambda x, y, z: y > .05 and z > .46 and abs(x) < .80)
    for sg in (-1, 1): ellipsoid('Ear cup', h+Vector((sg*.118, -.01, -.045)), (.030, .055, .062), shell, pl, 28)
    loft('Oxygen mask', [[(h.x+a*w, h.y+y+b*d*.25, h.z-.085+b*d) for a, b in [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2*math.pi, 28, endpoint=False)]] for y, w, d in ((.085, .078, .066), (.130, .066, .060), (.165, .046, .046), (.182, .030, .032))], rub, pl, sharp=50)
    ellipsoid('Mask valve', h+Vector((0, .183, -.095)), (.022, .012, .022), mat('Valve', (.20, .20, .19), .35, .6), pl, 24)
    tube('Hose', [(h.x+.0+.10*t, h.y+.165-.05*t*t, h.z-.115-.30*t+.05*math.sin(t*3)) for t in np.linspace(0, 1, 24)], .017, rub, pl, 5)
    for sg in (-1, 1): tube('Mask strap', [(h.x+sg*.070, h.y+.115, h.z-.075), (h.x+sg*.112, h.y+.045, h.z-.055)], .009, strap, pl)
    ellipsoid('Neck', h+Vector((0, -.02, -.17)), (.075, .08, .10), suit, pl, 28)
    ellipsoid('Torso', h+Vector((0, -.06, -.47)), (.235, .150, .30), suit, pl, 40)
    for sg in (-1, 1):
        ellipsoid('Shoulder', h+Vector((sg*.20, -.05, -.275)), (.095, .095, .085), suit, pl, 28)
        tube('Harness', [(h.x+sg*.085, h.y-.10, h.z-.185), (h.x+sg*.095, h.y+.045, h.z-.235), (h.x+sg*.090, h.y+.100, h.z-.40), (h.x+sg*.06, h.y+.105, h.z-.56)], .017, strap, pl)
        hand = e+Vector((sg*.30, .33, -.44)) if sg < 0 else e+Vector((.30, .30, -.44))
        tube('Arm', [(h.x+sg*.22, h.y-.04, h.z-.29), (h.x+sg*.315, h.y+.06, h.z-.47), tuple(hand+Vector((0, -.07, .0)))], .052, suit, pl, 6)
        ellipsoid('Hand', hand, (.042, .062, .036), glove, pl, 24)
        for q in range(4): tube('Finger', [tuple(hand+Vector((-.028+.019*q, .035, .012))), tuple(hand+Vector((-.028+.019*q, .075, .002))), tuple(hand+Vector((-.028+.019*q, .072, -.030)))], .0105, glove, pl, 4)
        box('Grip', hand+Vector((0, .055, -.03)), (.06, .04, .11), knob, ck, (.2, 0, 0), .015)
    box('Headrest', e+Vector((0, -.27, -.02)), (.24, .10, .24), blk, pl, None, .03); box('Seat back', e+Vector((0, -.30, -.42)), (.44, .12, .62), gry, pl, (.12, 0, 0), .03)
    for sg in (-1, 1): box('Seat rail', e+Vector((sg*.155, -.30, -.0)), (.04, .08, .46), mat('Rail metal', (.30, .30, .30), .35, .8) if sg < 0 else bpy.data.materials['Rail metal'], pl, None, .008)
    for nm, p, e_, sz, cl in (('Cockpit fill', E+Vector((-.25, .55, .42)), 1.5, .5, (1., .90, .78)), ('Cockpit sky', E+Vector((.35, -.35, .50)), 1.3, .4, (.70, .83, 1.))):
        L = bpy.data.lights.new(nm, 'AREA'); L.energy = e_; L.size = sz; L.color = cl; o = link(bpy.data.objects.new(nm, L), ck); o.location = p; o.rotation_euler = (p-(E+Vector((0, .15, -.15)))).to_track_quat('Z', 'Y').to_euler()
        o.visible_glossy = False
    for c in (ck, pl):
        for o in c.objects: o.parent = root
    return ck, pl
def build_spray():
    """water thrown up behind the jet at river level; parented to its own empty"""
    root = link(bpy.data.objects.new('SPRAY', None)); root.rotation_mode = 'QUATERNION'
    n = 26000; t = rng.random(n)**.8; L = 85.; side = rng.choice([-1, 1], n)
    y = -t*L-4; w = 2.2+9*t; x = side*w*(.55+.45*rng.random(n))+rng.normal(0, .5+1.6*t, n)
    z = np.abs(rng.normal(0, 1, n))*(.7+5.2*np.sin(np.pi*np.minimum(t*1.15, 1))**.9)*np.exp(-((np.abs(x)-w*.8)/(3.0+2.5*t))**2)
    s = rng.gamma(2., .045, n)*(1+1.4*t); c = [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]
    v = np.stack([np.stack([x+a*s, y+b*s, z], -1) for a, b in c], 1).reshape(-1, 3)
    em = mesh_np('Spray points', v, np.arange(4*n).reshape(-1, 4), smooth=False); em.parent = root
    m = bpy.data.materials.new('Droplet'); m.use_nodes = True; nn = N(m)
    nn('ShaderNodeOutputMaterial', {0: nn('ShaderNodeMixShader', {0: .42, 1: nn('ShaderNodeBsdfTransparent').outputs[0], 2: nn('ShaderNodeAddShader', {0: nn('ShaderNodeBsdfTranslucent', {0: (.95, .96, 1, 1)}).outputs[0], 1: nn('ShaderNodeEmission', {0: (1., .95, .88, 1), 1: .30}).outputs[0]}).outputs[0]}).outputs[0]})
    d = ellipsoid('Droplet', (0, 0, 0), (.5, .5, .5), m, None, 8); d.parent = em
    em.instance_type = 'FACES'; em.use_instance_faces_scale = True; em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
    mist = mat_glow('Mist', (.95, .93, .92), .75, 1.6, noise=.12)
    for i in range(7): o = ellipsoid('Mist', (0, -12-i*11, 1.0+.5*i), (3.5+1.7*i, 9, 1.6+.7*i), mist, None, 32); o.parent = root
    return root
