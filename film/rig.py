"""Moves everything on the jet from the flight numbers: control surfaces, HUD, dials, stick, pilot. Used by fly.py for every shot."""
import bpy, math, os, sys, numpy as np
from mathutils import Matrix, Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE+'/assets/cockpit']
import fly_shots as FS, flight as F
LIVEDIR = HERE+'/live4k/'; RAD = math.radians; ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def hold(): import instruments as IN; return IN.FIRST['04']+30          # the instrument picture used where the cockpit is only seen from outside
IAS = [(80, 40), (100, 56), (150, 88), (200, 130), (300, 178), (400, 222), (500, 262), (600, 298), (700, 328), (800, 354)]; lin = lambda lo, hi, a, b: lambda v: a+(v-lo)/(hi-lo)*(b-a)
DIAL = {'ias': lambda q: float(np.interp(q['cas'], *zip(*IAS))), 'alt': lambda q: q['msl'] % 1000*.36, 'oil': lambda q: lin(0, 100, 210, 510)(q['oil']), 'noz': lambda q: lin(0, 100, 200, 460)(q['noz']), 'rpm': lambda q: lin(0, 110, 180, 500)(q['rpm']), 'ftit': lambda q: lin(2, 12, 190, 510)(q['ftit']),
        'fuel a': lambda q: lin(0, 42, 205, 515)(q['fuel']*.485/100), 'fuel b': lambda q: lin(0, 42, 205, 515)(q['fuel']*.515/100)}
PIV = Vector((0, 2.488, .715)); STICK = Vector((.295, 2.796, .310))
NOD = -.75                              # chin towards the chest, degrees per g
def sag(n, tr=0., b=None):
    """how g loads the pilot: (offset of the head, values of the torso keys). The spine sinks .0022 m per g at the head and .0046 at the shoulders, so the neck gets longer, never buried"""
    b = b or dict(hold=n > 3.6, air=.5, gasp=0., u=.5); h = float(ss(0., .10, b['u'])*ss(1., .92, b['u'])) if b['hold'] else 0.; st = .08+float(ss(2.2, 6.5, n))*(.52+.40*h)+.10*tr
    return Vector((0, .004*(n-1)/6, -.0022*(n-1)+.0014*tr+.004*b['gasp'])), {'Pressed down': min(1.2, (n-1)/7.)+.07*tr-.18*b['gasp'], 'Strained': max(0., min(1.1, st))}
def key(o, frame, loc=None, quat=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=frame)
    if quat is not None:
        p = o.get('_kq'); q = quat.copy()
        if p is not None and q.dot(Quaternion(p)) < 0: q.negate()
        o['_kq'] = tuple(q); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q; o.keyframe_insert('rotation_quaternion', frame=frame)
def put(k, name, v, frame):
    b = k.key_blocks.get(name)
    if b: b.value = v; b.keyframe_insert('value', frame=frame)
def o_lef(o): return o.name.startswith('Leading')
def seq(path): im = bpy.data.images.load(path, check_existing=True); im.source = 'SEQUENCE'; return im
def follow(o):
    """per vertex 0..1: how much the object is hooked to the head"""
    w = np.zeros(len(o.data.vertices)); g = o.vertex_groups.get('Follow head')
    if g:
        for v in o.data.vertices:
            for q in v.groups:
                if q.group == g.index: w[v.index] = q.weight
    return w
class Rig:
    def __init__(s, root):
        ob = bpy.data.objects; g = lambda n: ob.get(n); s.root = root
        s.surf = {n: g(n) for n in ('Flaperon L', 'Flaperon R', 'Stabilator L', 'Stabilator R', 'Rudder', 'Leading-edge flap L', 'Leading-edge flap R')}
        s.dial = {k: g('Live '+k) for k in DIAL}; s.ball = [g('Live main ball'), g('Live standby ball')]; s.card = g('Live compass card'); s.stick = g('Side stick'); s.hand = g('Right hand'); s.head = g('Pilot_Head')
        miss = [k for d in (s.surf, s.dial) for k, o in d.items() if o is None]+[n for n, o in (('ball', s.ball[0]), ('ball2', s.ball[1]), ('card', s.card), ('stick', s.stick), ('hand', s.hand), ('head', s.head)) if o is None]; print('RIG missing:', miss or 'nothing', flush=True)
        s.shapes = [(k, o.name[-1].lower(), s.surf.get(o.name)) for o in ob if o.type == 'MESH' and o.name[-2:] in (' L', ' R') and (k := o.data.shape_keys) and 'Wing bend' in k.key_blocks]; s.nozzle = [k for o in ob if o.type == 'MESH' and (k := o.data.shape_keys) and 'Nozzle closed' in k.key_blocks]
        s.lit = [n for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.name.startswith('Afterburner')]; print('RIG wing parts', len(s.shapes), 'nozzle parts', len(s.nozzle), 'flame lights', len(s.lit), flush=True)
        s.grip, s.left = g('Throttle grip'), g('Left hand'); s.arms = [k for o in ob if o.type == 'MESH' and (k := o.data.shape_keys) and any(n in k.key_blocks for n in ('Throttle forward', 'Stick back'))]; print('RIG arm parts', len(s.arms), 'throttle', bool(s.grip), 'left hand', bool(s.left), flush=True)
        s.moving = [o for o in [*s.surf.values(), *s.dial.values(), *s.ball, s.card, s.stick, s.hand, s.head, s.grip, s.left] if o]
        for o in s.moving:
            if 'rest' not in o: o['rest'] = list(o.matrix_basis.to_quaternion())
            o['rloc'] = list(o.location)
        s.body(); s.screens()
    # ---- soft movement of the torso
    def body(s):
        s.keys = []; hands = ('Right hand', 'Left hand', 'Boot'); pr = bpy.data.objects.get('Pilot_Root')
        for o in [o for o in bpy.data.objects if o.parent == pr and o.type == 'MESH' and not o.name.startswith(hands)]:
            me = o.data; n = len(me.vertices); v = np.empty(n*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); w = (ss(.34, .64, v[:, 2])*(1-follow(o))*(ss(2.374, 2.44, v[:, 1]) if o.name.startswith('Riser') else 1.))[:, None]          # what follows the head does not sag with the chest; the risers stay fixed at the seat
            if w.max() < .02: continue
            ch = np.exp(-(((v-(0, 2.63, .53))/(.19, .13, .15))**2).sum(1))[:, None]; o.data.shape_keys or o.shape_key_add(name='Basis', from_mix=False)
            for nm, d in (('Pressed down', w*np.array((0, .008, -.032))+ch*np.array((0, .006, -.004))), ('Leaning', w*np.array((.022, 0, -.002))), ('Chest out', ch*np.array((0, .013, .006))+w*np.array((0, .001, .004)))):
                k = o.shape_key_add(name=nm, from_mix=False); k.slider_min = -1.5; k.slider_max = 1.5; k.data.foreach_set('co', (v+d).astype(np.float32).ravel())
            s.keys.append(me.shape_keys)
        m = bpy.data.materials.get('Pilot neck skin'); s.skin = m.node_tree if m else None
    # ---- HUD focused at infinity, screens from the picture series
    def screens(s):
        import live; s.users = []; hm = bpy.data.materials.get('F-16 HUD symbols'); lm = bpy.data.materials.get('F-16 Live'); s.conf = None
        HOLD = hold()
        if not os.path.exists(LIVEDIR+f'hud_{HOLD:04d}.png'): print('NO LIVE PICTURES in', LIVEDIR, flush=True); return
        for m, nm in ((lm, 'live_%04d.jpg'),):
            t = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'); t.image = seq(LIVEDIR+nm % HOLD); s.users.append(t.image_user)
        for mn in ('Live', 'MFD left', 'MFD right', 'DED', 'RWR'):            # in daylight the canopy hardly mirrors the screens
            m = bpy.data.materials.get('F-16 '+mn); b = m and next((q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None)
            if not b or b.inputs['Emission Strength'].links: continue
            L = m.node_tree.links; lg = m.node_tree.nodes.new('ShaderNodeLightPath'); mu = m.node_tree.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; e = b.inputs['Emission Strength'].default_value; mu.inputs[1].default_value = -.86*e; mu.inputs[2].default_value = e; L.new(lg.outputs['Is Glossy Ray'], mu.inputs[0]); L.new(mu.outputs[0], b.inputs['Emission Strength'])
        import scene as S; n = S.N(hm); geo = n('ShaderNodeNewGeometry'); uv = n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]; s.conf = n('ShaderNodeValue'); s.conf.name = 'Focused at infinity'
        d = n('ShaderNodeVectorTransform', {0: geo.outputs['Incoming']}, vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT').outputs[0]; q = n('ShaderNodeSeparateXYZ', {0: d}); az = n.math('DIVIDE', q.outputs[0], q.outputs[1]); el = n.math('DIVIDE', q.outputs[2], q.outputs[1])          # both signs flip together
        c = n('ShaderNodeCombineXYZ', {0: n.math('ADD', n.math('DIVIDE', az, live.HA), .5), 1: n.math('ADD', n.math('DIVIDE', n.math('SUBTRACT', el, live.HC), live.HA), .5)}).outputs[0]; mx = n('ShaderNodeMix', data_type='VECTOR'); L = hm.node_tree.links; L.new(s.conf.outputs[0], mx.inputs[0]); L.new(uv, mx.inputs[4]); L.new(c, mx.inputs[5])
        im = seq(LIVEDIR+f'hud_{HOLD:04d}.png'); im.colorspace_settings.name = 'Non-Color'; t = n('ShaderNodeTexImage', {0: mx.outputs[1]}, image=im, extension='CLIP'); s.users.append(t.image_user); lq = n('ShaderNodeLightPath').outputs; lp = n.math('MAXIMUM', lq['Is Shadow Ray'], lq['Is Diffuse Ray']); vis = n.math('MULTIPLY', n.math('SUBTRACT', 1., lp), n.math('SUBTRACT', 1., geo.outputs['Backfacing'])); a = n.math('MULTIPLY', t.outputs[0], vis)
        n('ShaderNodeOutputMaterial', {0: n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfTransparent', {0: n.mix(a, (1., 1., 1.), (.04, .34, .10))}).outputs[0], 1: n('ShaderNodeEmission', {0: (.03, 1., .14, 1), 1: n.math('MULTIPLY', a, n.math('MULTIPLY', n.math('SUBTRACT', 2.6, n.math('MULTIPLY', lq['Is Glossy Ray'], 2.2)), 1.45 if os.environ.get('VR_FIX', '1') == '1' else 1.))}).outputs[0]}).outputs[0]}); hm.cycles.emission_sampling = 'NONE'
        for u in s.users: u.use_cyclic = False; u.use_auto_refresh = True
    def clear(s):
        for o in s.moving: o.animation_data_clear(); o.pop('_kq', None); o.location = o['rloc']
        for k in {*s.keys, *s.arms, *s.nozzle, *(q[0] for q in s.shapes)}: k.animation_data_clear()
        for m in {n.id_data for n in s.lit}: m.animation_data_clear()
        if s.skin: s.skin.animation_data_clear()
    def shot(s, nm, f0, frames):
        """key every moving part for these frames of a shot"""
        import instruments as IN
        s.clear(); live = nm in IN.LIVE; X = Vector((1, 0, 0)); Y = Vector((0, 1, 0)); Z = Vector((0, 0, 1)); rest = lambda o: Quaternion(o['rest'])
        for i, u in enumerate(s.users):
            if live and (i == 1 or nm in ('04', '09', '13')): u.frame_start = 1; u.frame_duration = 99999; u.frame_offset = 0
            else: u.frame_start = 1; u.frame_duration = 1; u.frame_offset = hold()-1
        if s.conf: s.conf.outputs[0].default_value = 1. if nm in ('09', '13') else 0.
        ck = nm not in ('19',)
        for i in frames:
            t = i/24; d = FS.state(nm, t); f = f0+i; R = lambda a, ax=X: Quaternion(ax, RAD(a))
            for n, a in (('Flaperon R', -d['da']), ('Flaperon L', d['da']), ('Stabilator R', d['de']-d['dt']), ('Stabilator L', d['de']+d['dt']), ('Rudder', d['dr']), ('Leading-edge flap R', -d['lef']), ('Leading-edge flap L', -d['lef'])): o = s.surf[n]; key(o, f, quat=rest(o)@R(a))
            # wings bend with the load, the nozzle follows the engine, the flame the afterburner
            for k, side, hinge in s.shapes:
                v = d['bend_'+side]; a = RAD(-d['lef'] if o_lef(hinge) else (-d['da'] if side == 'r' else d['da'])) if hinge else 0.; put(k, 'Wing bend', v*math.cos(a), f)
                if hinge: put(k, 'Wing bend, flap turned', v*math.sin(a), f)
            for k in s.nozzle: put(k, 'Nozzle closed', 1-d['nozzle'], f); put(k, 'Short flame', max(0., 1-1.4*d['burner']), f)
            ab = min(1., 1.25*d['burner'])**.7*(1+.05*math.sin(t*61)+.04*math.sin(t*97+2)) if d['burner'] > .01 else 0.
            for n in s.lit: n.outputs[0].default_value = ab; n.outputs[0].keyframe_insert('default_value', frame=f)
            if ck:
                q = IN.basic(nm, t); import live as LV; bank, pit = LV.euler(q['M'])
                for k, fn in DIAL.items(): o = s.dial[k]; key(o, f, quat=rest(o)@R(-fn(q), Z))
                for o in s.ball: key(o, f, quat=rest(o)@R(bank, Z)@R(max(-20, min(20, pit))))
                key(s.card, f, quat=rest(s.card)@R(q['hdg'], Z))
            sq = R(d['stick_roll']*3.5, Y)@R(d['stick_pitch']*3.5); key(s.stick, f, quat=rest(s.stick)@sq); key(s.hand, f, loc=STICK-(sq@STICK), quat=sq)
            # left hand and throttle swing along the curved rail: its marks are IDLE -78, MIL 38, afterburner 50 to 112 mm; the model is built at 35. Between MIL and afterburner is a step: he tips the grip outboard to pass
            slide = (float(np.interp(d['throttle'], (0, .77, .785, 1.), (-78, 38, 50, 112)))-35)/1000; rx, rz, dg, hy, hz, rad = s.left['rail']; tq = R(-dg*d['tipped'], Y); hq = R(-math.degrees(slide/rad)); pv, hb = Vector((rx, 0, rz)), Vector((0, hy, hz)); [key(o, f, loc=hb+hq@(pv+tq@(Vector(o['rloc'])-pv)-hb), quat=hq@tq@rest(o)) for o in (s.grip, s.left)]
            for k in s.arms: put(k, 'Throttle forward', max(0., slide)/.08, f); put(k, 'Throttle back', max(0., -slide)/.08, f); put(k, 'Throttle tipped', d['tipped'], f); put(k, 'Stick back', .45*d['stick_pitch'], f); put(k, 'Stick right', .45*d['stick_roll'], f)
            # pilot: pressed down, thrown against the roll, straining and gasping (breath() also times the sound)
            n = d['nm']; l = FS.state(nm, t-.06); b = breath(d['take'], d['t']); tr = ss(4.5, 7., n)*(math.sin(t*88)+.7*math.sin(t*131+1))*.5*(1.6 if b['hold'] else .6); lean = -max(-1.4, min(1.4, l['pdot']*.00055+l['p']*.0016)); turn = -max(-1, min(1, d['bank']/70.))*ss(2., 5., n)
            off, val = sag(n, tr, b); nod = NOD*(n-1)+tr*.75+4.2*b['gasp']; yaw = 9*turn+.5*tr; tilt = -.055*d['bank']+7.5*lean+.6*tr
            key(s.head, f, loc=PIV+off+Vector((.018*lean, 0, 0)), quat=R(yaw, Z)@R(tilt, Y)@R(nod))
            val.update({'Leaning': lean, 'Chest out': .9*b['air']*(1.15 if not b['hold'] else 1.)+.10*tr})
            for k in s.keys:
                for nme, v in val.items():
                    if nme in k.key_blocks: k.key_blocks[nme].value = v; k.key_blocks[nme].keyframe_insert('value', frame=f)
            if s.skin: q = s.skin.nodes['Strain'].outputs[0]; q.default_value = val['Strained']; q.keyframe_insert('default_value', frame=f)
# ------------------------------------------------------------------ breathing
def _breaths(take):
    """list of (start, end, kind) along one take in seconds. hold = strained breath under g, about 2.6 s; swap = quick exchange while still pulling; gulp = air out and in while the jet is unloaded in the roll; free = ordinary hard breathing"""
    t, n = F.TAKES[take]['t'], F.TAKES[take]['nm']; hi = n > 3.6; e = np.where(np.diff(hi.astype(int)) != 0)[0]+1; e = list(t[e]); 
    if hi[-1]: e.append(t[-1])
    B = []; x = 0.
    for a, b in zip(e[::2], e[1::2]):
        a -= .06; gap = a-x
        if B and gap < 1.6: B.append((x, a, 'gulp'))
        else:
            k = max(1, round((gap-.7)/(2.2 if not B else 1.5))); L = (gap-.7)/k; B += [(x+i*L, x+(i+1)*L, 'free') for i in range(k)]+[(a-.7, a, 'gulp')]
        k = max(1, round((b-a+.6)/2.6)); L = (b-a-(k-1)*.62)/k
        for i in range(k):
            y = a+i*(L+.62); B.append((y, y+L, 'hold')); i < k-1 and B.append((y+L, y+L+.62, 'swap'))
        x = b
    while x < t[-1]+8: B.append((x, x+1.25, 'free')); x += 1.25
    return B
BREATHS = {k: _breaths(k) for k in F.TAKES}
def breath(take, x):
    B = BREATHS[take]; b = next((q for q in B if q[0] <= x < q[1]), B[0] if x < B[0][0] else B[-1]); u = (x-b[0])/max(b[1]-b[0], .01)
    if b[2] == 'hold': return dict(hold=True, air=.9-.1*u, gasp=0., kind='hold', u=u)
    if b[2] == 'gulp': return dict(hold=False, air=(.8*(1-u/.4) if u < .4 else 1.*(u-.4)/.6), gasp=math.sin(math.pi*u)*1.2, kind='gulp', u=u)
    if b[2] == 'swap': return dict(hold=False, air=.85*abs(math.cos(math.pi*min(u, 1))), gasp=math.sin(math.pi*u), kind='swap', u=u)
    return dict(hold=False, air=.5-.45*math.cos(2*math.pi*u), gasp=.15*math.sin(2*math.pi*u), kind='free', u=u)
if __name__ == '__main__':
    for b in BREATHS['main']: print('%.2f-%.2f %s' % b, end='  ')
