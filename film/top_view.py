"""Renders the top views. args: name (a, b, c or m), width, samples, trees"""
import sys, json, math, time, numpy as np, os
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get('VR_OUT', HERE+'/renders'); os.makedirs(OUT, exist_ok=True); sys.path.insert(0, HERE)
import scene as S; S.HAZE_L = 1e9
import film3 as F, terrain3 as T, route as R, bpy
from mathutils import Matrix, Vector
WHAT, WID, SPP, NT = (lambda a: (a[0], int(a[1]), int(a[2]), int(a[3])))(sys.argv[sys.argv.index('--job')+1:]); tag = WHAT if len(sys.argv) < sys.argv.index('--job')+6 else sys.argv[sys.argv.index('--job')+5]
W, H = 1100, 2600; Y0, Y1 = -5420., 3480.; ppm = H/(Y1-Y0); n = int(np.searchsorted(R.PY[400:], 2950))+400; XC = (R.PX[:n].min()+R.PX[:n].max())/2; half = W/ppm/2; SITES = json.load(open(HERE+'/sites.json'))
t0 = time.time(); sc = F.base_scene(); foc = []; one = WHAT in 'abc'; rv = F.river(); big = os.environ.get('VR_GPU') == '1'
if one:
    v = SITES[WHAT]; F.WIN = (v['s']-v['span']*.5-330, v['s']+v['span']*.5+330); q = np.linspace(*F.WIN, 60); cx, cy, _, _ = T.frame(q, 0*q); F.valley(cx.min()-520, cx.max()+520, cy.min()-420, cy.max()+420, 4.); foc = [(*[float(z) for z in T.frame(v['s']+ds, v['o']+do)[:2]], 0) for ds in np.arange(-v['span']*.6, v['span']*.61, 40) for do in np.arange(-v['span']*.5, v['span']*.51, 40)]
    rv.build_reach(v['s']-v['span']*.5-90, v['s']+v['span']*.5+90, 'River_Reach', .3 if big else .6)
else: F.valley(XC-half-80, XC+half+80, Y0-80, Y1+80, 5. if big else 7., big); rv.build_full()
F.rocks(foc, cobbles=True, r_hi=20 if big else 8, r_mid=90); F.forest(NT, foc, r_mid=60., under=64000 if one else (40000 if big else 0)); S.build_bridge(); root, G = F.aircraft()
[setattr(o, 'hide_render', True) for k in ('lights',)+(() if one and WHAT != 'b' else ('vap',)) for o in G[k]]; F.finish_materials()
sun = bpy.data.objects['Sun']; el, az = math.radians(44), math.radians(-24); sv = Vector((math.sin(az)*math.cos(el), math.cos(az)*math.cos(el), math.sin(el))); sun.rotation_euler = sv.to_track_quat('Z', 'Y').to_euler(); sc.view_settings.exposure = .45; sc.cycles.samples = SPP; sc.frame_set(1); print('built', WHAT, round(time.time()-t0), 's', flush=True)
def shoot(x, y, span, w, h, rot=0.):
    cd = bpy.data.cameras.new('Top view '+WHAT); cd.type = 'ORTHO'; cd.ortho_scale = span; cd.clip_end = 9000; c = bpy.data.objects.new(cd.name, cd); sc.collection.objects.link(c); c.location = (x, y, 5000); c.rotation_euler = (0, 0, rot); sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = f'{OUT}/top_{tag}.png'; t = time.time(); bpy.ops.render.render(write_still=True); print('RENDERED', tag, w, 'x', h, SPP, 'samples', round(time.time()-t, 1), 's', flush=True)
if one:
    import shots3 as Q3; v = SITES[WHAT]; x, y, tx, ty = [float(q) for q in T.frame(v['s'], v['o'])]; root.matrix_world = Q3.Q.jet(v['js'], v['jo'], v['jz'], roll=v['roll']); shoot(x, y, v['span'], WID, WID*3//4, math.atan2(ty, tx))
else:
    hd = float(R.HEAD[0]); root.matrix_world = Matrix.Translation((R.PX[0]+math.sin(hd)*95, R.PY[0]-math.cos(hd)*95, 1100)) @ Matrix.Rotation(hd, 4, 'Z') @ Matrix.Scale(15, 4)
    for k in ('ext', 'fx', 'pilot', 'ck'):
        for o in G[k]: o.visible_shadow = False
    shoot(XC, (Y0+Y1)/2, Y1-Y0, WID, WID*H//W)
