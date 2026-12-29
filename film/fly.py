"""Moving preview of the whole flight, 19 shots, 24 pictures a second.
master: starts one Blender per stretch of the valley and waits. worker k: builds its stretch, renders one test picture per shot, then does what fly_cmd.json asks."""
import sys, os, json, time, subprocess, importlib, math
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.environ.get('VR_OUT', HERE+'/renders'), os.environ.get('FLY_DIR', 'film')); os.makedirs(OUT, exist_ok=True); sys.path.insert(0, HERE); CMD = os.path.join(OUT, 'fly_cmd.json')
a = sys.argv[sys.argv.index('--job')+1:]; role = a[0]; W, SPP, NT = int(a[1]), int(a[2]), int(a[3]); GROUPS = [['01', '02', '03'], ['04', '05', '06', '07'], ['08', '09', '10', '11', '12', '13'], ['14', '15', '16', '17', '18', '19']]
def say(*t): print(time.strftime('%H:%M:%S'), *t, flush=True)
def master():
    import bpy
    if os.path.exists(CMD): open(CMD, 'w').write('{"round":0,"do":"wait"}')
    P = []
    for k in range(len(GROUPS)):
        log = open(os.path.join(OUT, f'log_{k}.txt'), 'w'); P.append(subprocess.Popen([bpy.app.binary_path, '--background', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'win_run.py'), '--', 'fly.py', str(k), *a[1:4]], stdout=log, stderr=subprocess.STDOUT)); time.sleep(4)
    say('workers', [p.pid for p in P]); print('results', [p.wait() for p in P], flush=True)
FAST = ['01+02+03', '04+07+08', '09+11+12+13', '18+19']
def stop_old():
    """close the Blender jobs of this project that are still running the slow version; recognised by this project's own script in their command line"""
    q = subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process -Filter \"Name='blender.exe'\" | ForEach-Object { [string]$_.ProcessId + '|' + $_.CommandLine }"], capture_output=True, text=True).stdout
    for l in q.splitlines():
        pid, _, cl = l.partition('|')
        if pid.strip().isdigit() and 'win_run.py' in cl and 'fly.py' in cl and int(pid) != os.getpid() and ' fast ' not in cl+' ': say('closing old job', pid, cl[-40:]); subprocess.run(['taskkill', '/F', '/PID', pid.strip()], capture_output=True)
def fast():
    import bpy
    stop_old(); time.sleep(3); P = []; env = dict(os.environ, FLY_NOSTILL='1')
    for k, g in enumerate(FAST):
        log = open(os.path.join(OUT, f'log_f{k}.txt'), 'w'); P.append(subprocess.Popen([bpy.app.binary_path, '--background', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'win_run.py'), '--', 'fly.py', 'x'+g, *a[1:4]], stdout=log, stderr=subprocess.STDOUT, env=env)); time.sleep(2)
    say('workers', [p.pid for p in P]); print('results', [p.wait() for p in P], flush=True)
def worker(k):
    import bpy, numpy as np, film3 as F, terrain3 as T, shots3 as Q3, scene as S, shots as K, fly_shots as FS, rig, fx
    from mathutils import Matrix, Vector
    Q = Q3.Q; big = os.environ.get('VR_GPU') == '1'; t0 = time.time(); sc = F.base_scene(); names = GROUPS[k]; say('stretch', k, names)
    foc = []; lo, hi = 1e9, -1e9
    for nm, d, st, l, dof, ex, show, fn in FS.get(Q):
        if nm not in names: continue
        n = round(d*24)
        for i in range(0, n+1, 6):
            c = fn(i/24, i/n)[1]; p = c.translation; o, s = [float(np.ravel(q)[0]) for q in T.locate(np.array([p.x]), np.array([p.y]))]; h = float(np.interp(s, Q.R.SS, Q.R.HEAD)); f = -(c.to_3x3().col[2]); dt = f.x*-math.sin(h)+f.y*math.cos(h)
            lo = min(lo, s-(2300 if dt < -.25 else 900 if dt < .35 else 300)); hi = max(hi, s+(2500 if dt > .25 else 900 if dt > -.35 else 300))
            if p.z-float(T.floor(p.x, p.y)) < 140: foc.append((p.x, p.y, p.z))
    lo, hi = max(lo, T.SMIN+20), min(hi, T.SMAX-20); say('window', round(lo), round(hi), 'focus', len(foc))
    F.valley(st=5. if big else 11., fine=big); rv = F.river(); fx.gust_empty(); rv.build_full(); rv.build_spray(lo, hi); F.WIN = (lo, hi); F.rocks(foc, cobbles=big, r_hi=20 if big else 6, r_mid=90 if big else 40); F.forest(NT, foc, r_mid=60. if big else 25., under=40000 if big else 0); S.build_bridge(); root, G = F.aircraft(); [bpy.data.objects.remove(o) for o in G['vap']]; wm = fx.WingMist(root); G['vap'] = wm.o; R = rig.Rig(root)
    for m in bpy.data.materials:                            # see-through things keep their own look
        if any(w in m.name for w in ('Burner', 'Shock', 'Vapour', 'mist', 'glass', 'Glass', 'HUD', 'Live')): m['_haze'] = 1
    F.finish_materials(); [setattr(m, 'displacement_method', 'BUMP') for m in bpy.data.materials if m.name.startswith('River_Water')]      # the full-length river has no moving geometry to displace
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = W, int(round(W/2.39/2)*2), 100; sc.cycles.samples = SPP; sc.cycles.adaptive_threshold = .05; r.use_persistent_data = True; r.fps = 24; r.use_motion_blur = True; r.motion_blur_shutter = .5
    r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 97 if W > 2500 else 93; r.use_overwrite = os.environ.get('FLY_RESUME') != '1'; sc.cycles.use_auto_tile = W <= 2500; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; cams = {}; say('built in', round(time.time()-t0), 's')
    dur_ = lambda nm: next(q[1] for q in FS.get(Q) if q[0] == nm)
    def setup(only=None):
        importlib.reload(FS); f0 = 1; out = []
        for nm, dur, still, lens, dof, ex, show, fn in FS.get(Q):
            n = round(dur*24)
            if nm in (only or names) and nm in names: out.append((nm, f0, n, still, lens, dof, ex, show, fn))
            f0 += n
        return out
    def stage(nm, f0, n, still, lens, dof, ex, show, fn, frames):
        root.animation_data_clear(); root.pop('_q', None); frames = list(frames)
        if nm in cams: bpy.data.objects.remove(cams[nm])
        cd = bpy.data.cameras.new('Shot '+nm); cam = cams[nm] = bpy.data.objects.new('Shot '+nm, cd); sc.collection.objects.link(cam); cam.rotation_mode = root.rotation_mode = 'QUATERNION'; cd.lens = lens; cd.clip_start = .02; cd.clip_end = 20000
        for i in frames:
            j, c, w = fn(i/24, i/n); K.key(root, j, f0+i); K.key(cam, c, f0+i)
        R.shot(nm, f0, frames); wm.shot(nm, f0, frames); fx.trails(nm, dur_(nm), fn, f0); fx.spray_shot(nm, dur_(nm), fn, f0); fx.gust_shot(nm, f0, frames, fn, dur_(nm), K.key); sc.cycles.transparent_max_bounces = 72 if nm == '18' else 28; [setattr(m.cycles, 'emission_sampling', 'NONE') for m in bpy.data.materials]
        if dof:
            cd.dof.use_dof = True; cd.dof.aperture_fstop = dof[1]
            if dof[0]: cd.dof.focus_distance = dof[0]
            else: cd.dof.focus_object = root
        for g, obs in G.items():
            for o in obs: o.hide_render = not show.get(g)
        sc.camera = cam; sc.view_settings.exposure = ex
        if os.environ.get('VR_NEAR', '1') == '1': f_ = frames[len(frames)//2]; import near; say('near', near.centre(fn(f_/24, f_/n)[0].translation))
    def stills(only=None):
        at = dict(q.split('@') for q in os.environ.get('FLY_AT', '').split() if '@' in q)             # e.g. FLY_AT="18@1.4,2.2 02@.8"
        for sh in setup(only):
          for u in [float(v) for v in at.get(sh[0], str(sh[3])).split(',')]:
            nm, f0, n = sh[:3]; i = round(u*24); stage(*sh, range(i-1, i+2)); sc.frame_set(f0+i); t = time.time(); r.filepath = os.path.join(OUT, f'still_{nm}.jpg' if nm not in at else f'still_{nm}_{i:03d}.jpg'); bpy.ops.render.render(write_still=True); say('still', nm, round(time.time()-t, 1), 's')
    def film(only=None):
        for sh in setup(only):
            nm, f0, n = sh[:3]; stage(*sh, range(-1, n+2)); sc.frame_start, sc.frame_end = f0, f0+n-1; r.filepath = os.path.join(OUT, 'f_####'); t = time.time(); bpy.ops.render.render(animation=True); say('SHOT', nm, 'frames', f0, f0+n-1, 'per frame', round((time.time()-t)/n, 2), 's')
    if not os.environ.get('FLY_NOSTILL'): stills()
    say('READY'); seen = 0; idle = time.time()
    while time.time()-idle < 2700:
        try: c = json.load(open(CMD))
        except Exception: c = {}
        if c.get('round', 0) > seen:
            seen = c['round']; do = c.get('do'); say('ROUND', seen, do)
            if do == 'quit': break
            {'stills': stills, 'film': film}.get(do, lambda o: None)(c.get('shots')); say('ROUND', seen, 'DONE'); idle = time.time()
        if os.environ.get('FLY_ONCE'): break
        time.sleep(2)
if role == 'all': master()
elif role == 'fast': fast()
elif role[0] == 'x': GROUPS.append(role[1:].split('+')); worker(len(GROUPS)-1)
else: worker(int(role))
