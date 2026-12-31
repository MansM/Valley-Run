"""Air and water that react to the jet: wing-tip trails that stay in the air, mist over the wings under g, spray and wind marks on the river."""
import os, bpy, math, numpy as np
from mathutils import Vector, Matrix
import folders, scene as S, fly_shots as FS, wing_bend as WB
TIP = 4.88, -4.08, .012
def frame_value(n, expr='frame'):
    v = n('ShaderNodeValue'); d = v.outputs[0].driver_add('default_value').driver; d.type = 'SCRIPTED'; d.expression = expr; return v.outputs[0]
def cloud(n, a, warm=.30):
    """white water vapour lit by sun and sky, opacity a"""
    lp = n('ShaderNodeLightPath').outputs['Is Shadow Ray']; a = n.math('MULTIPLY', a, n.math('SUBTRACT', 1., n.math('MULTIPLY', lp, .8)))
    lit = n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfTranslucent', {0: (.80, .81, .83, 1)}).outputs[0], 1: n('ShaderNodeEmission', {0: (.80, .86, .95, 1), 1: warm}).outputs[0]}).outputs[0]
    n('ShaderNodeOutputMaterial', {0: n('ShaderNodeMixShader', {0: n.math('MINIMUM', n.math('MAXIMUM', a, 0.), .97), 1: n('ShaderNodeBsdfTransparent').outputs[0], 2: lit}).outputs[0]})
def rng(n, x, a, b, lo=0., hi=1.): return n('ShaderNodeMapRange', {0: x, 1: a, 2: b, 3: lo, 4: hi}, interpolation_type='SMOOTHSTEP').outputs[0]
def trail_material():
    m = bpy.data.materials.get('Vapour trail')
    if m: return m
    m = bpy.data.materials.new('Vapour trail'); m.use_nodes = True; m['_haze'] = 1; n = S.N(m); at = lambda k: n('ShaderNodeAttribute', attribute_name=k).outputs['Fac']
    age = n.math('DIVIDE', n.math('SUBTRACT', frame_value(n), at('born')), 24.); vis = n.math('GREATER_THAN', age, .27/24); wide = rng(n, age, 0., .9)            # thin and dense behind the wing tip, wider and thinner with age
    geo = n('ShaderNodeNewGeometry'); ax = n('ShaderNodeAttribute', attribute_name='axis').outputs['Vector']; cr = n('ShaderNodeVectorMath', {0: geo.outputs['Incoming'], 1: ax}, operation='CROSS_PRODUCT').outputs[0]; sn = n.math('MAXIMUM', n('ShaderNodeVectorMath', {0: cr}, operation='LENGTH').outputs['Value'], .04)
    c = n.math('MINIMUM', n.math('DIVIDE', n.math('ABSOLUTE', n('ShaderNodeVectorMath', {0: geo.outputs['Normal'], 1: geo.outputs['Incoming']}, operation='DOT_PRODUCT').outputs['Value']), sn), 1.); p = n('ShaderNodeMapRange', {0: wide, 1: 0., 2: 1., 3: 34., 4: 3.2}).outputs[0]; core = n.math('POWER', c, p)
    nz = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeNewGeometry').outputs['Position'], 'Scale': .55, 'Detail': 5., 'Roughness': .6}).outputs[0]; brk = rng(n, n.math('ADD', nz, n.math('MULTIPLY', wide, -.12)), .30, .60, .16, 1.)
    fade = n('ShaderNodeMath', {0: 2.718, 1: n.math('MULTIPLY', age, -1.9)}, operation='POWER').outputs[0]; a = n.math('MULTIPLY', n.math('MULTIPLY', core, fade), n.math('MULTIPLY', n.math('MULTIPLY', at('amt'), n.math('MINIMUM', n.math('DIVIDE', .46, sn), .80)), brk)); 
    nr = n('ShaderNodeValue'); nr.name = 'Near fade'; nr.outputs[0].default_value = 0.; dst = n('ShaderNodeCameraData').outputs['View Distance']; near = n.math('SUBTRACT', 1., n.math('MULTIPLY', nr.outputs[0], n.math('SUBTRACT', 1., rng(n, dst, 9., 25.))))      # chase shot: the trail thins out where it runs into the camera
    cloud(n, n.math('MULTIPLY', n.math('MULTIPLY', a, vis), near), .17); return m
def trails(nm, dur, fn, f0):
    """both wing-tip trails of one shot, laid out in the world along the path the tips fly"""
    for o in [o for o in bpy.data.objects if o.name.startswith('Tip trail')]: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    r = FS.RATE.get(nm, 1.); step = 1/120/max(r, .4)*(1 if r == 1 else 1); T = np.arange(-1.15/r, dur+.03, step); out = []; gn = np.array([FS.state(nm, t)['n'] for t in T]); amt = S.sstep(2.9, 5.2, gn) if nm != '19' else np.full(len(T), .55)
    if amt.max() < .02: return out
    trail_material().node_tree.nodes['Near fade'].outputs[0].default_value = 1. if nm == '03' and os.environ.get('VR_FIX', '1') == '1' else 0.
    J = [fn(t, t/dur)[0] for t in T]; up = {sg: float(WB.rise(TIP[0], TIP[1]))*np.array([FS.state(nm, t)['bend_r' if sg > 0 else 'bend_l'] for t in T]) for sg in (-1, 1)}; k = 10; a = np.linspace(0, 2*math.pi, k, endpoint=False); born = f0+T*24; rnd = np.random.default_rng(9)
    for sg in (-1, 1):
        P = np.array([tuple(j@Vector((sg*TIP[0], TIP[1], TIP[2]+u))) for j, u in zip(J, up[sg])]); L = np.arange(len(T))/12.; P += .10*np.stack([np.sin(L*1.3+sg)+.6*np.sin(L*3.1), np.cos(L*1.7)+.5*np.sin(L*2.7+2), np.sin(L*1.1+3*sg)+.5*np.cos(L*2.3)], 1); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
        u = np.cross(d, (0, 0, 1.)); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(u, d); V = P[:, None]+.40*(np.cos(a)[None, :, None]*u[:, None]+np.sin(a)[None, :, None]*w[:, None]); i, j = np.meshgrid(np.arange(len(T)-1), np.arange(k), indexing='ij'); j2 = (j+1) % k; f = np.stack([i*k+j, i*k+j2, (i+1)*k+j2, (i+1)*k+j], -1).reshape(-1, 4)
        o = S.mesh_np('Tip trail '+('R' if sg > 0 else 'L'), V.reshape(-1, 3), f, trail_material()); o.visible_shadow = False
        for nme, q in (('born', born), ('amt', amt)): o.data.attributes.new(nme, 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(q, k).astype(np.float32))
        o.data.attributes.new('axis', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.repeat(d, k, 0).astype(np.float32).ravel()); out.append(o)
    return out
class WingMist:
    """the white puff that sits on the wing roots while the wings pull hard; fixed to the jet, its grain streams back with the air"""
    def __init__(s, root, col=None):
        m = bpy.data.materials.new('Vapour over wing'); m.use_nodes = True; m['_haze'] = 1; n = S.N(m); s.v = n('ShaderNodeValue'); s.v.name = 'Pull'; s.v.outputs[0].default_value = 0.; at = n('ShaderNodeAttribute', attribute_name='edge').outputs['Fac']; P = n('ShaderNodeTexCoord').outputs['Object']; t = frame_value(n, 'frame*3.7')
        q = n('ShaderNodeVectorMath', {0: n('ShaderNodeVectorMath', {0: P, 1: (1.5, .30, 1.5)}, operation='MULTIPLY').outputs[0], 1: n('ShaderNodeCombineXYZ', {1: t}).outputs[0]}, operation='ADD').outputs[0]; nz = n('ShaderNodeTexNoise', {'Vector': q, 'Scale': 1.9, 'Detail': 7., 'Roughness': .68}).outputs[0]
        a = n.math('MULTIPLY', n.math('MULTIPLY', at, rng(n, n.math('ADD', nz, n.math('MULTIPLY', at, .20)), .38, .78, .0, 1.)), n.math('MULTIPLY', s.v.outputs[0], .56)); cloud(n, a, .10); s.o = []; s.m = m
        for sg in (-1, 1):
            for h, k in ((.10, 1.), (.26, .8), (.44, .55)):
                U, W = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 30), indexing='ij'); x = .62+3.3*U*k**.4; le = .70-.86*x*.92; y = le-.25-W*(3.3-.45*x)*k**.3; b = np.sin(np.pi*np.clip(W, 0, 1))**.8; z = .10+h*b*(1.15-.55*U); e = (np.sin(np.pi*np.clip(W*1.02, 0, 1)**.72)**2.1)*S.sstep(0, .22, U)*(1-S.sstep(.12, .95, U)); v = np.stack([sg*x, y, z], -1).reshape(-1, 3); i = np.arange(25*30).reshape(25, 30)[:, :-1].ravel(); f = np.stack([i, i+30, i+31, i+1], 1)
                o = S.mesh_np('Wing vapour', v, f, m, col); o.parent = root; o.visible_shadow = False; o.data.attributes.new('edge', 'FLOAT', 'POINT').data.foreach_set('value', (e*k).ravel().astype(np.float32)); s.o.append(o); o.shape_key_add(name='Basis', from_mix=False); q = o.shape_key_add(name='Wing bend', from_mix=False); q.slider_max = 3.; w = v.copy(); w[:, 2] += WB.rise(v[:, 0], v[:, 1]); q.data.foreach_set('co', w.astype(np.float32).ravel()); o['side'] = 'r' if sg > 0 else 'l'
    def shot(s, nm, f0, frames):
        nt = s.m.node_tree; nt.animation_data and [nt.animation_data.action.fcurve_ensure_for_datablock] if False else None
        for i in frames:
            x = FS.state(nm, i/24); s.v.outputs[0].default_value = float(S.sstep(4.6, 7.4, x['n']))*(1. if nm != '19' else 0.); s.v.outputs[0].keyframe_insert('default_value', frame=f0+i)
            for o in s.o: q = o.data.shape_keys.key_blocks['Wing bend']; q.value = x['bend_'+o['side']]; q.keyframe_insert('value', frame=f0+i)
# ------------------------------------------------------------------ water thrown up by the low pass
def flight_nodes(mat):
    """drops and mist: thrown up where the jet passed, slowed by the air, falling back; nothing is attached to the jet"""
    g = bpy.data.node_groups.get('Flight of '+mat.name)
    if g: return g
    import sys; sys.path.insert(0, S.HERE+'/assets/river'); import river as RV
    g = bpy.data.node_groups.new('Flight of '+mat.name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = RV.NT(g); I = n('NodeGroupInput'); O = n('NodeGroupOutput')
    at = lambda k, t='FLOAT': n('GeometryNodeInputNamedAttribute', {'Name': k}, data_type=t).outputs[0]; tau = n.sub(n.m('DIVIDE', n('GeometryNodeInputSceneTime').outputs['Frame'], 24.), at('born')); live = n.mul(n.m('GREATER_THAN', tau, 0.), n.m('LESS_THAN', tau, at('life'))); tp = n.m('MAXIMUM', tau, 0.); k, vt = at('drag'), at('fall')
    e = n.m('DIVIDE', n.sub(1., n.m('EXPONENT', n.mul(k, tp, -1.))), k); off = n.v('ADD', n.v('SCALE', at('v0', 'FLOAT_VECTOR'), scale=e), n('ShaderNodeCombineXYZ', {2: n.mul(vt, n.sub(e, tp))}).outputs[0])            # drag with terminal fall speed vt
    keep = n('GeometryNodeDeleteGeometry', {'Geometry': I.outputs[0], 'Selection': n.sub(1., live)}, domain='POINT').outputs[0]; sp = n('GeometryNodeSetPosition', {'Geometry': keep, 'Offset': off}).outputs[0]; r = n.mul(at('radius'), n.add(.35, n.mul(at('grow'), n.m('SQRT', tp))))
    st = n('GeometryNodeStoreNamedAttribute', {'Geometry': sp, 'Name': 'u', 'Value': n.m('DIVIDE', tp, at('life'))}, data_type='FLOAT', domain='POINT').outputs[0]; pt = n('GeometryNodeMeshToPoints', {'Mesh': st, 'Radius': r}).outputs[0]; g.links.new(n('GeometryNodeSetMaterial', {'Geometry': pt, 'Material': mat}).outputs[0], O.inputs[0]); return g
def mist_material():
    m = bpy.data.materials.get('Low pass mist')
    if m: return m
    m = bpy.data.materials.new('Low pass mist'); m.use_nodes = True; m['_haze'] = 1; n = S.N(m); at = lambda k: n('ShaderNodeAttribute', attribute_name=k).outputs['Fac']; u = at('u'); geo = n('ShaderNodeNewGeometry'); f = n('ShaderNodeVectorMath', {0: geo.outputs['Normal'], 1: geo.outputs['Incoming']}, operation='DOT_PRODUCT').outputs['Value']; c = n.math('POWER', n.math('MAXIMUM', n.math('ABSOLUTE', f), .0001), 2.6)
    nz = n('ShaderNodeTexNoise', {'Vector': geo.outputs['Position'], 'Scale': .75, 'Detail': 5., 'Roughness': .62}).outputs[0]; a = n.math('MULTIPLY', n.math('MULTIPLY', c, rng(n, nz, .34, .66)), n.math('MULTIPLY', rng(n, u, 0., .10), n.math('MULTIPLY', rng(n, u, .25, 1., 1., 0.), at('dens')))); cloud(n, a, .42); return m
def spray_shot(nm, dur, fn, f0, seed=3):
    """light spray behind the low pass: strength falls off steeply with height over the water"""
    for o in [o for o in bpy.data.objects if o.name.startswith('Low pass')]: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    if nm != '18': return
    import terrain3 as T, sys; sys.path.insert(0, S.HERE+'/assets/river'); import river as RV
    r = np.random.default_rng(seed); ts = np.arange(-.05, dur+.02, 1/480); J = [fn(t, t/dur)[0] for t in ts]; P = np.array([tuple(j.translation) for j in J]); fw = np.array([tuple(j.to_3x3().col[1]) for j in J]); fw[:, 2] = 0; fw /= np.linalg.norm(fw, axis=1)[:, None]; rt = np.stack([fw[:, 1], -fw[:, 0], 0*fw[:, 0]], 1); h = P[:, 2]-T.floor(P[:, 0], P[:, 1]); s_ = np.exp(-np.maximum(h-4.5, 0)/2.3)      # about half at 6 m, a tenth at 10 m
    def scatter(N, w, delay):
        i = r.choice(len(ts), N, p=s_/s_.sum()); x = w*r.normal(0, 1, N)+np.where(r.random(N) < .7, r.choice([-1, 1], N)*3.4, 0); p = P[i]+rt[i]*x[:, None]+fw[i]*r.uniform(-1, 1, N)[:, None]-fw[i]*8.; o, s = T.locate(p[:, 0], p[:, 1]); wet = np.abs(o-T.centre(s)) < T.halfwidth(s)-.5; p[:, 2] = T.floor(p[:, 0], p[:, 1])+.05; return p[wet], x[wet], i[wet], (f0/24+ts[i]+delay+r.exponential(.05, N))[wet], s_[i][wet]
    def make(name, p, A, V0, mat):
        me = bpy.data.meshes.new(name); me.vertices.add(len(p)); me.vertices.foreach_set('co', p.astype(np.float32).ravel()); [me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.broadcast_to(v, len(p)).astype(np.float32)) for k, v in A.items()]; me.attributes.new('v0', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V0.astype(np.float32).ravel()); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); md = o.modifiers.new('Flight', 'NODES'); md.node_group = flight_nodes(mat); return o
    # the wing-tip vortices push the water aside and the jet blast tears drops off: up and outwards, carried along a little
    p, x, i, born, a = scatter(26000, 1.8, .03); N = len(p); up = r.gamma(2.2, 2.4, N)*(.4+.9*a); V0 = rt[i]*(np.sign(x)*r.gamma(2, 1.1, N))[:, None]+fw[i]*r.uniform(0, 9, N)[:, None]+np.array((0, 0, 1.))*up[:, None]; make('Low pass drops', p, dict(born=born, life=np.clip(2*up/9.8+.25, .3, 1.8), drag=r.uniform(.9, 2.2, N), fall=r.uniform(4, 8, N), radius=np.clip(.010*(1-r.random(N))**(-1/2.4), .010, .075), grow=0.*x+.65), V0, RV.spray_material())
    p, x, i, born, a = scatter(3400, 2.0, .04); N = len(p); V0 = rt[i]*(np.sign(x)*r.gamma(2, 1.9, N))[:, None]+fw[i]*r.uniform(1, 16, N)[:, None]+np.array((0, 0, 1.))*(r.gamma(2.2, 3.0, N)*(.35+.9*a))[:, None]; print('low pass: mist', N, 'puffs', flush=True)
    o = make('Low pass mist', p+np.array((0, 0, .5)), dict(born=born, life=r.uniform(1.0, 2.6, N), drag=r.uniform(1.0, 2.2, N), fall=r.uniform(.2, .7, N), radius=r.uniform(.7, 1.7, N)*(.6+.6*a), grow=r.uniform(.8, 1.6, N), dens=np.clip(.12+.9*a, .05, .85)*r.uniform(.35, 1., N)), V0, mist_material()); o.visible_shadow = False
# ------------------------------------------------------------------ wind marks on the water
def gust_empty():
    o = bpy.data.objects.get('Jet over the water')
    if not o: o = bpy.data.objects.new('Jet over the water', None); bpy.context.scene.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
    return o
def gust_shot(nm, f0, frames, fn, dur, key):
    """an unseen marker on the river under the jet; the water material ruffles behind it"""
    import terrain3 as T
    o = gust_empty(); o.animation_data_clear(); o.pop('_q', None)
    for i in frames:
        if nm in ('02', '18'):
            j = fn(i/24, i/24/dur)[0]; p = j.translation; f = j.to_3x3().col[1]; h = p.z-float(T.floor(p.x, p.y)); m = Matrix.Rotation(math.atan2(-f.x, f.y), 4, 'Z'); m.translation = Vector((p.x, p.y, p.z-h))
        else: m = Matrix.Translation((0, 0, -900))
        key(o, m, f0+i)
