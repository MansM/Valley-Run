"""15 shots: jet + camera animation, keyed every frame. still = moment (0..1) rendered for the storyboard."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, numpy as np, time, addon_utils
from mathutils import Matrix, Vector, Quaternion
import scene as S
from scene import cx, dcx, ddcx, BY, DECK, E, height
FPS = 24; V = 250.
H = lambda x, y: float(height(np.array([float(x)]), np.array([float(y)]))[0])
def jetm(y, dx=0., z=50., roll=None, pitch=0., k=1.):
    """matrix on the valley line; roll=None -> bank worked out from the turn"""
    x = float(cx(y))+dx; yaw = -math.atan(float(dcx(y)))
    if roll is None: roll = max(-66, min(66, math.degrees(math.atan(V*V*float(ddcx(y))/9.81))*k))
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Y')
def look(p, t, roll=0., up=(0, 0, 1)):
    p, t = Vector(p), Vector(t); f = (t-p).normalized(); r = f.cross(Vector(up)).normalized(); u = r.cross(f)
    m = Matrix((r, u, -f)).transposed().to_4x4(); m.translation = p
    return m @ Matrix.Rotation(math.radians(roll), 4, 'Z')
def mount(jm, p, t, roll=0.): return jm @ look(p, t, roll)
def chase(y, off, tgt, z, lag=0., roll=0., dx=0.):
    """camera flying its own line behind the jet, level horizon"""
    base = jetm(y, dx, z, 0.); return look(base @ Vector(off), base @ Vector(tgt), roll)
def shake(t, a): return Vector((math.sin(t*61)+.6*math.sin(t*97+1), 0, math.sin(t*73+2)+.6*math.sin(t*113)))*a
def ease(a, b, s): s = max(0, min(1, s)); return a+(b-a)*s*s*(3-2*s)
X0 = float(cx(BY))
_S7 = next(x for x in np.arange(float(cx(1290))-60, float(cx(1290))-900, -2) if H(x, 1290) > 66)
# name, seconds, still, lens, fstop/focus, show(ext,hood,fx,vap,cockpit,pilot,spray), fn(t, s)->(jet, cam, spray or None)
def s1(t, s):
    y = 1720+V*(t-2.6); p = Vector((float(cx(1330))+15, 1290+16*t, 290-5*t)); return jetm(y, -4, 178, 28), look(p, (X0-12, BY-150, 205)), None
def s2(t, s):
    y = 118+V*(t-1.55); j = jetm(y, -3, 12.5, -12, 2); c = Vector((float(cx(206))+4.5, 206, 1.15)); a = Vector((float(cx(120))-1.5, 120, 9)); return j, look(c, a.lerp(j.translation, .75)-Vector((0, 0, 3.0)), -4), jetm(y, -3, .05, 0)
def s3(t, s):
    y = 700+V*(t-2.2); return jetm(y, 0, 58), chase(y, (7+2*s, -27, 7.5), (0, 14, .5), 58, roll=9), None
def s4(t, s):
    y = 1010+V*(t-1.4); j = jetm(y, 0, 60, k=.45); return j, mount(j, E+Vector((.31, -.30, .17))+shake(t, .002), E+Vector((-.09, .75, -.19))), None
def s5(t, s):
    y = 1150+V*(t-1.); j = jetm(y, 0, 60, k=.45); return j, mount(j, E+Vector((.13, .60, -.005))+shake(t, .0016), E+Vector((.0, 0, -.045))), None
def s6(t, s):
    y = 900+V*(t-1.2); j = jetm(y, 4, 50, k=.8); return j, mount(j, Vector((-7.6, -6.4, 2.3))+shake(t, .012), (-.6, 3.9, .2)), None
def s7(t, s):
    y = 1330+V*(t-1.); j = jetm(y, 0, 74, k=.75); px = _S7; c = Vector((px, 1290, H(px, 1290)+15)); return j, look(c, j.translation+Vector((0, -1, 0))), None
def s8(t, s):
    y = BY-430+V*(t-1.9); return jetm(y, 0, 40, 7), chase(y, (3.2, -34, .6), (0, 40, 7.0), 40, roll=-3), None
def s9(t, s):
    y = BY-190+V*(t-1.45); j = jetm(y, 0, 50, ease(0, 12, s), 1); return j, mount(j, E+Vector((0, -.02, .02))+shake(t, .003), E+Vector((0, 1, .0))), None
def s10(t, s):
    y = BY-700+V*(t-.7); j = jetm(y, 0, 60, 12); return j, mount(j, Vector((3.4, -16.2, 1.7))+shake(t, .02), (-.2, -7.4, .35)), None
def s11(t, s):
    y = BY-112+V*(t-1.0); j = jetm(y, 0, 50, 24); c = Vector((X0+5, BY+41, DECK+34)); return j, look(c, Vector((X0-3, BY-98+.3*V*(t-1.0), 57)), 4), None
def s12(t, s):
    y = BY+13+.4*V*(t-.7); j = jetm(y, -1, 46, 52, 4); c = Vector((X0+7, BY+52, 21)); return j, look(c, Vector((X0-1, BY+4, 60)).lerp(j.translation, .35), -7), None
def s13(t, s):
    y = BY+38+V*(t-.45); j = jetm(y, 1, 44, 42); return j, mount(j, E+Vector((-.27, .47, -.16))+shake(t, .004), E+Vector((.12, -.10, .10))), None
def s14(t, s):
    y = BY+235+V*(t-1.1); j = jetm(y, 0, 17, 5); return j, mount(j, Vector((0, -6.7, 1.75))+shake(t, .012), (0, -40, 6.5)), jetm(y, 0, .05, 0)
def s15(t, s):
    c = Vector((X0-6, BY+330, 22)); d = S.SUN.copy(); side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d)
    tt = t-2.4; p = c+d*400+side*(-2)+up*(tt*V*.55+7)
    j = Matrix.Translation(p) @ Matrix.Rotation(-.25, 4, 'Z') @ Matrix.Rotation(math.radians(66), 4, 'X') @ Matrix.Rotation(math.radians(205), 4, 'Y'); return j, look(c, c+d*400-up*20+side*26), None
EXT, CK = dict(ext=1, hood=1, pilot=1), dict(ext=1, cockpit=1, pilot=1)
SHOTS = [
 ('01', 4.5, 2.6, 27, None, dict(EXT, fx=1), s1), ('02', 2.5, 1.55, 26, None, dict(EXT, fx=1, spray=1), s2), ('03', 4.0, 2.2, 32, None, dict(EXT, fx=1, vap=1), s3),
 ('04', 3.0, 1.4, 18, None, CK, s4), ('05', 2.0, 1.0, 27, (.50, 4.), CK, s5), ('06', 2.5, 1.2, 20, None, EXT, s6), ('07', 2.0, 1.0, 112, (None, 4.), dict(EXT, fx=1, vap=1), s7),
 ('08', 3.0, 1.9, 48, None, EXT, s8), ('09', 2.0, 1.45, 24, None, dict(cockpit=1), s9), ('10', 1.0, .7, 40, None, dict(EXT, fx=1), s10), ('11', 2.0, 1.0, 38, None, dict(EXT, fx=1, vap=1), s11),
 ('12', 1.5, .7, 16, None, dict(EXT, fx=1, vap=1), s12), ('13', 1.0, .45, 17, None, CK, s13), ('14', 2.5, 1.1, 17, None, dict(EXT, fx=1, spray=1), s14), ('15', 4.5, 2.4, 52, None, dict(EXT, fx=1, vap=1), s15)]

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene
    S.build_world(); S.build_valley(); S.build_forest(); S.build_bridge(); jet, ext, fx, hood, vap = S.build_jet(); ck, pl = S.build_cockpit(jet); spray = S.build_spray()
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False
    sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5; sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .15
    return dict(jet=jet, spray=spray, ext=ext, fx=fx, hood=hood, vap=vap, cockpit=ck, pilot=pl)
def key(o, m, f):
    l, q, _ = m.decompose(); o.location = l; prev = o.get('_q')
    if prev and Quaternion(prev).dot(q) < 0: q.negate()
    o.rotation_quaternion = q; o['_q'] = tuple(q); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
def animate(G, only=None):
    sc = bpy.context.scene; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; f0 = 1; out = {}
    vis = {k: list(G[k].objects) for k in ('ext', 'fx', 'hood', 'vap', 'cockpit', 'pilot')}; vis['spray'] = [o for o in bpy.data.objects if o.parent == G['spray']]+[bpy.data.objects['Droplet']]
    cams = bpy.data.collections.new('Cameras'); sc.collection.children.link(cams)
    for name, dur, still, lens, dof, show, fn in SHOTS:
        n = round(dur*FPS); st = f0+round(still*FPS)
        if only is None or name in only:
            cd = bpy.data.cameras.new(f'Shot {name}'); cam = bpy.data.objects.new(f'Shot {name}', cd); cams.objects.link(cam); cam.rotation_mode = 'QUATERNION'
            cd.lens = lens; cd.clip_start = .02; cd.clip_end = 20000; cd.sensor_width = 36
            for i in range(n+1) if only is None else range(st-f0-1, st-f0+2):
                j, c, w = fn(i/FPS, i/n); F = f0+i
                if i < n or only: key(G['jet'], j, F); key(G['spray'], w or Matrix.Translation((0, 0, -500)), F)
                key(cam, c, F)
            j, c, w = fn(still, still/dur)
            if dof: cd.dof.use_dof = True; cd.dof.aperture_fstop = dof[1]; cd.dof.focus_distance = dof[0] or (c.translation-j.translation).length
            mk = sc.timeline_markers.new(f'Shot {name}', frame=f0); mk.camera = cam
            for k, obs in vis.items():
                for o in obs:
                    h = not show.get(k)
                    if o.get('_h') != int(h): o['_h'] = int(h); o.hide_render = o.hide_viewport = h; o.keyframe_insert('hide_render', frame=f0); o.keyframe_insert('hide_viewport', frame=f0)
            out[name] = (st, cam)
        f0 += n
    sc.frame_start = 1; sc.frame_end = f0-1; return out
if __name__ == '__main__':
    W, spp, outdir, only = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4].split(',') if len(sys.argv) > 4 else [s[0] for s in SHOTS]
    os.makedirs(outdir, exist_ok=True); t0 = time.time(); G = setup(); print('built', round(time.time()-t0, 1), flush=True)
    A = animate(G); sc = bpy.context.scene; sc.render.resolution_x = W; sc.render.resolution_y = int(round(W/2.39/2)*2); sc.cycles.samples = spp
    for n in only:
        t = time.time(); f, cam = A[n]; sc.frame_set(f); sc.camera = cam; sc.view_settings.exposure = {'15': -.75, '04': .7, '05': .75, '13': .6, '09': .5, '07': .7, '08': .5, '01': .45}.get(n, .25); sc.render.filepath = f'{outdir}/{n}.png'; bpy.ops.render.render(write_still=True); print(n, 'frame', f, round(time.time()-t, 1), 's', flush=True)
    if '--save' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=f'{outdir}/blockout.blend', compress=True)
