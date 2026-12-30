"""19 shots for the F-16 on the long, curvy route. rt = seconds along route.py at 250 m/s."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, numpy as np, time, addon_utils
from mathutils import Matrix, Vector, Quaternion
import scene as S, scene2 as T, route as R, f16, shots as K
from shots import look, mount, shake, ease, key
S.E = f16.E; E = f16.E; FPS, V = 24, 250.; BY, DECK, X0, SB = S.BY, S.DECK, K.X0, R.SB
I = lambda s, a: float(np.interp(s, R.SS, a))
_B = np.convolve(np.pad(R.BANK, 10, 'edge'), np.ones(21)/21, 'valid')
def pt(s, off=0., z=0.):
    h = I(s, R.HEAD); return Vector((I(s, R.PX)+math.cos(h)*off, I(s, R.PY)+math.sin(h)*off, z))   # off: + = right of travel
def ground(s, off): p = pt(s, off); return float(T.height(np.array([p.x]), np.array([p.y]))[0])
def jet(s, off=0., z=50., k=1., roll=None, pitch=0.):
    """k scales the bank; roll (degrees, + = right wing down) overrides it"""
    b = -I(s, _B)*k if roll is None else roll
    return Matrix.Translation(pt(s, off, z)) @ Matrix.Rotation(I(s, R.HEAD), 4, 'Z') @ Matrix.Rotation(math.radians(b), 4, 'Y') @ Matrix.Rotation(math.radians(pitch+4.5*abs(math.sin(math.radians(b)))), 4, 'X')
def chase(s, back, off, up, z, ahead, tgt=0., lag=.0, offt=0.): return look(pt(s-back, off, z+up), pt(s+ahead, offt, z+tgt), -I(s-back, _B)*-lag)
def s1(t, s):
    return jet(V*t+4, 6, 150-3*t, .6), look(pt(-78+12*t, 30, 240-4*t), pt(870, 0, 90)), None
def s2(t, s):
    q = 1000+V*t; j = jet(q, -2, 14); c = pt(1405, 5.5, 1.1); return j, look(c, pt(1330, -2, 11).lerp(j.translation, .85)-Vector((0, 0, 1.0)), -5), jet(q-22, -2, -.4, 0)
def s3(t, s):
    q = 1625+V*t; return jet(q, 0, 62), chase(q, 27-2*s, 3.0, 4.6, 62, 45, -2.8, .20), None
def s4(t, s):
    j = jet(2500+V*t, 0, 60); return j, mount(j, Vector((.250, 2.290, 1.030))+shake(t, .0015), Vector((.02, 3.30, .62))), None
def s5(t, s):  j = jet(3125+V*t, 0, 58); return j, mount(j, E+Vector((.10, .565, -.01))+shake(t, .0013), E+Vector((.0, 0, -.045))), None
G6 = None
def s6(t, s):
    q = 3625+V*t; j = jet(q, 0, 46); c = pt(3925, 30, G6+1.8); return j, look(c, pt(3925, -4, 60).lerp(j.translation, .93), 6), None
def s7(t, s):  j = jet(4250+V*t, 3, 58); return j, mount(j, Vector((-6.9, -4.4, 1.75))+shake(t, .010), (.55, 3.0, .15)), None
G8 = G11 = None
def s8(t, s):
    j = jet(4875+V*t, 0, 78); c = pt(5130, 205, G8); return j, look(c, j.translation), None
def s9(t, s):  j = jet(5375+V*t, 0, 62); return j, mount(j, E+Vector((0, -.01, .02))+shake(t, .0022), E+Vector((0, 1, -.075))), None
def s10(t, s): j = jet(6125+V*t, 0, 56); return j, mount(j, Vector((.0, -5.75, 3.05))+shake(t, .010), (0, 4.2, .1)), None
def s11(t, s):
    j = jet(6650+V*t, 0, 60); return j, look(pt(7085, -58, G11), j.translation, 2), None
def s12(t, s):
    q = 7625+V*t; return jet(q, 0, 42, .8), chase(q, 29, 1.2, 1.6, 42, 70, 7.6, .12, 0.), None
def s13(t, s): j = jet(8300+V*t, 0, 50, .35, None if t < .8 else -I(8300+V*t, _B)*.35+ease(0, 10, (t-.8)/1.2)); return j, mount(j, E+Vector((0, -.01, .02))+shake(t, .0026), E+Vector((0, 1, -.02))), None
def s14(t, s): j = jet(8470+V*t, 0, 55, .3); return j, mount(j, Vector((2.3, -12.6, 1.55))+shake(t, .018), (-.25, -5.6, .45)), None
def at_bridge(y, off, z, roll, pitch=0.): return Matrix.Translation((float(S.cx(y))+off, y, z)) @ Matrix.Rotation(-math.atan(float(S.dcx(y))), 4, 'Z') @ Matrix.Rotation(math.radians(roll), 4, 'Y') @ Matrix.Rotation(math.radians(pitch), 4, 'X')
def s15(t, s): return at_bridge(BY-126+V*(t-.8), 0, 50, 24), look(Vector((X0+5, BY+41, DECK+34)), Vector((X0-2, BY-97+.45*V*(t-.8), 57)), 4), None
def s16(t, s):
    j = at_bridge(BY+23+.4*V*(t-.7), -1, 45, 50, 5); return j, look(Vector((X0+7, BY+50, 23)), Vector((X0-1, BY+4, 58)).lerp(j.translation, .40), -7), None
def s17(t, s): j = at_bridge(BY+38+V*(t-.45), 1, 44, 42); return j, mount(j, E+Vector((-.21, .43, -.115))+shake(t, .003), E+Vector((.10, -.10, .085))), None
def s18(t, s): j = at_bridge(BY+215+V*(t-1.0), 0, 17, 5); return j, mount(j, Vector((.62, 1.0, 1.42))+shake(t, .010), (-.55, -9.0, 2.05)), at_bridge(BY+215+V*(t-1.0), 0, .05, 0)
def s19(t, s):
    c = Vector((X0-6, BY+330, 22)); d = S.SUN.copy(); side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d); p = c+d*245+side*(-2)+up*((t-2.4)*V*.42+4.2)
    return Matrix.Translation(p) @ Matrix.Rotation(-.25, 4, 'Z') @ Matrix.Rotation(math.radians(66), 4, 'X') @ Matrix.Rotation(math.radians(205), 4, 'Y'), look(c, c+d*400-up*20+side*26), None
A = dict(ext=1, ck=1, pilot=1); X = dict(A, fx=1); C = dict(A, lights=1); P = dict(ext=1, ck=1, lights=1)
# name, seconds, still, lens, (focus, f-stop), exposure, visible groups, function
SHOTS = [('01', 4.0, 1.0, 32, None, .5, X, s1), ('02', 2.5, 1.35, 46, None, .5, dict(X, spray=1), s2), ('03', 3.5, 1.15, 27, None, .6, dict(X, vap=1), s3), ('04a', 33/24, .95, 38, None, .6, C, s4), ('04b', 41/24, .9, 27, None, .6, dict(X, vap=1), s4), ('04', 41/24, .8, 17, None, .6, C, s4), ('05', 27/24, .5, 25, (.45, 4.), 1.2, C, s5),
 ('06', 2.5, 1.12, 33, None, .6, dict(X, vap=1), s6), ('07', 2.5, 1.2, 20, None, .35, A, s7), ('08', 2.0, 1.0, 185, (None, 4.), 1.0, dict(X, vap=1), s8), ('09', 3.0, 1.08, 20, None, .75, P, s9), ('10', 2.5, 1.95, 18, None, .35, A, s10),
 ('11', 2.0, 1.0, 190, (None, 5.6), .8, dict(X, vap=1), s11), ('12', 3.0, 2.65, 44, None, .30, A, s12), ('13', 2.0, 1.28, 22, None, .5, P, s13), ('14', 1.0, .65, 38, None, .25, X, s14), ('15', 1.5, .8, 38, None, .25, dict(X, vap=1), s15),
 ('16', 1.5, .7, 17, None, .55, dict(X, vap=1), s16), ('17', 1.0, .45, 17, None, .6, C, s17), ('18', 2.5, 1.0, 17, None, .3, dict(X, spray=1), s18), ('19', 4.5, 2.4, 58, None, -.7, dict(X, vap=1), s19)]
def valley(full=True):
    """coarse land everywhere, fine strip along the route"""
    st = 7. if full else 11.; x, y = np.arange(-1950, 1951, st), np.arange(-6300, 5201, st); Yg, Xg = np.meshgrid(y, x, indexing='ij'); ny, nx = Xg.shape; o = T.offset(Xg, Yg); H = T.height(Xg, Yg, o)
    i = np.arange((ny-1)*nx).reshape(ny-1, nx)[:, :-1]; near = np.abs(o) < 236; cut = near[:-1, :-1] & near[1:, :-1] & near[:-1, 1:] & near[1:, 1:]; i = i[~cut]
    u = np.linspace(-1, 1, 201 if full else 121); off = 256*np.sinh(2.1*u)/np.sinh(2.1); ds = 4. if full else 8.; X_, Y_ = T._X, T._Y; L = np.r_[0, np.cumsum(np.hypot(np.diff(X_), np.diff(Y_)))]; q = np.arange(0, L[-1], ds); px, py = np.interp(q, L, X_), np.interp(q, L, Y_); tx, ty = np.gradient(px), np.gradient(py); n = np.hypot(tx, ty); tx, ty = tx/n, ty/n
    Sx, Sy = px[:, None]+ty[:, None]*off, py[:, None]-tx[:, None]*off; m1, m2 = Sx.shape; Sh = T.height(Sx, Sy, np.broadcast_to(off, Sx.shape)); k = np.arange((m1-1)*m2).reshape(m1-1, m2)[:, :-1].ravel(); b = Xg.size
    v = np.r_[np.stack([Xg, Yg, H], -1).reshape(-1, 3), np.stack([Sx, Sy, Sh], -1).reshape(-1, 3)]; f = np.r_[np.stack([i, i+1, i+nx+1, i+nx], 1), np.stack([k, k+1, k+m2+1, k+m2], 1)+b]
    ob = S.mesh_np('Valley terrain', v, f, S.mat_terrain())
    def colour(X, Y, H, sl):
        c = lambda *a: np.array(a); st_ = S.sstep; n1 = S.fbm(X, Y, 1/60., 4); hh = H+22*n1+X*.10+Y*.04; strata = .5+.9*S.fbm(hh, hh*0+3.3, 1/19., 4)+.5*n1
        rock = c(.235, .215, .195)+(strata[..., None]-.5)*c(.20, .175, .15); grass = c(.085, .092, .030)+n1[..., None]*c(.05, .03, .01); g = (1-st_(.75, 1.25, sl+n1*.7))[..., None]; col = rock*(1-g)+grass*g
        gr = (1-st_(3., 6.5, H))[..., None]; col = col*(1-gr)+c(.27, .245, .21)*gr; sn = (st_(760, 900, H+80*n1)*(1-st_(1.1, 1.7, sl)))[..., None]; return np.clip(col*(1-sn)+c(.80, .82, .86)*sn, .01, 1)
    gy, gx = np.gradient(H, st); go = np.gradient(Sh, axis=1)/np.gradient(off)[None]; gs = np.gradient(Sh, ds, axis=0); col = np.r_[colour(Xg, Yg, H, np.hypot(gx, gy)).reshape(-1, 3), colour(Sx, Sy, Sh, np.hypot(go, gs)).reshape(-1, 3)]
    ob.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[col, np.ones(len(col))].astype(np.float32).ravel()); S.mesh_np('River', np.array([[-1950, -6300, 0], [1950, -6300, 0], [1950, 5200, 0], [-1950, 5200, 0]]), [[0, 1, 2, 3]], S.mat_water()); print('terrain verts', len(v), flush=True)
def setup(full=True):
    global G6, G8, G11
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene; G6 = ground(3925, 30); G8 = ground(5130, 205)+13; G11 = max(ground(7085, -58)+7, 64); print('ground', round(G6, 1), round(G8, 1))
    S.build_world(); valley(full); T.build_forest(190000 if full else 90000, -6200, 4600); S.build_bridge(); root, C_ = f16.build(1.); spray = S.build_spray(); sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 9; c.caustics_reflective = c.caustics_refractive = False
    sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5; sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; return dict(C_, jet=root, spray=spray)
def animate(G):
    sc = bpy.context.scene; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; f0 = 1; out = {}; vis = {k: list(G[k].objects) for k in ('ext', 'ck', 'pilot', 'fx', 'vap', 'lights')}; vis['spray'] = [o for o in bpy.data.objects if o.parent == G['spray']]+[bpy.data.objects['Droplet']]
    cams = bpy.data.collections.new('Cameras'); sc.collection.children.link(cams)
    for name, dur, still, lens, dof, ex, show, fn in SHOTS:
        n = round(dur*FPS); cd = bpy.data.cameras.new(f'Shot {name}'); cam = bpy.data.objects.new(f'Shot {name}', cd); cams.objects.link(cam); cam.rotation_mode = 'QUATERNION'; cd.lens = lens; cd.clip_start = .02; cd.clip_end = 20000
        for i in range(n+1):
            j, c, w = fn(i/FPS, i/n)
            if i < n: key(G['jet'], j, f0+i); key(G['spray'], w or Matrix.Translation((0, 0, -500)), f0+i)
            key(cam, c, f0+i)
        j, c, w = fn(still, still/dur)
        if dof: cd.dof.use_dof = True; cd.dof.aperture_fstop = dof[1]; cd.dof.focus_distance = dof[0] or (c.translation-j.translation).length
        mk = sc.timeline_markers.new(f'Shot {name}', frame=f0); mk.camera = cam; sc.view_settings.exposure = ex; sc.view_settings.keyframe_insert('exposure', frame=f0)
        for k, obs in vis.items():
            for o in obs:
                h = not show.get(k)
                if o.get('_h') != int(h): o['_h'] = int(h); o.hide_render = o.hide_viewport = h; o.keyframe_insert('hide_render', frame=f0); o.keyframe_insert('hide_viewport', frame=f0)
        out[name] = (f0+round(still*FPS), cam, ex); f0 += n
    for fc in [f for a in bpy.data.actions for l in a.layers for st in l.strips for b in st.channelbags for f in b.fcurves if 'exposure' in f.data_path]:
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    sc.frame_start = 1; sc.frame_end = f0-1; return out
if __name__ == '__main__':
    W, spp, d = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; only = [a for a in (sys.argv[4].split(',') if len(sys.argv) > 4 and sys.argv[4] != 'all' else [s[0] for s in SHOTS])]; os.makedirs(d, exist_ok=True); t0 = time.time(); G = setup('--draft' not in sys.argv); A_ = animate(G); print('built', round(time.time()-t0), flush=True)
    sc = bpy.context.scene; sc.render.resolution_x = W; sc.render.resolution_y = int(round(W/2.39/2)*2); sc.cycles.samples = spp
    if '--save' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=f'{d}/film.blend', compress=True); sc = bpy.context.scene
    for n in only:
        f, cam, ex = A_[n]; t = time.time(); sc.frame_set(f); sc.camera = cam; sc.view_settings.exposure = ex; sc.render.filepath = f'{d}/{n}.png'; bpy.ops.render.render(write_still=True); print(n, 'frame', f, round(time.time()-t, 1), 's', flush=True)
