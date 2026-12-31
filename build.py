#!/usr/bin/env python3
"""Builds everything for the Valley Run film from the scripts in this repository.

  python build.py setup          makes .venv with Blender-as-a-Python-module and the other packages (needs Python 3.13)
  python build.py                builds all parts that are missing or whose scripts changed
  python build.py pilot cockpit  builds only these parts (and what they need)
  python build.py --force pilot  builds this part again even if nothing changed
  python build.py list           shows the parts and their state
  python build.py check          compares the finished parts with the numbers in tools/reference.json
Logs are in build/logs. A step that fails stops the build; run the same command again to go on from there."""
import glob, hashlib, json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(ROOT, 'film'); LOG = os.path.join(ROOT, 'build', 'logs'); STATE = os.path.join(ROOT, 'build', 'state.json')
VENV = os.path.join(ROOT, '.venv'); VPY = os.path.join(VENV, 'Scripts', 'python.exe') if os.name == 'nt' else os.path.join(VENV, 'bin', 'python')
J, K = '../vehicles/f16c/', '../vehicles/kc135r'                                                                                         # the F-16, the tanker
CORE = ['cc.py', 'scene.py', 'scene2.py', 'route.py', 'terrain3.py']                                        # the shape of the valley
FLIGHT = CORE+['shots.py', 'shots2.py', 'shots3.py', 'f16.py', 'film3.py', 'folders.py', J+'wing_bend.py', 'flight.py', 'fly_shots.py']       # the route, the flight, the cameras and the shot list
# name: (what it is, needs, scripts it depends on, commands (folder, arguments), results). All paths start in film/
STEPS = {
 'terrain':  ('where every boulder in the river lies', [], CORE, [('.', ['-c', 'import terrain3 as T; T.boulders()'])], ['boulders.npz']),
 'flight':   ('the flight: the pilot flies the valley', [], CORE+['folders.py', J+'sim/jet.c', J+'sim/jet.py', 'sim/pilot.py'], [('.', ['sim/pilot.py'])], ['flight.npz']),
 'rocks':    ('boulders, cobbles and five ground textures', ['terrain'], CORE+['assets/rocks/*.py', 'assets/rocks/rk.c'], [('assets/rocks', ['rocks.py', 'all'])], ['assets/rocks/River rocks.blend', 'assets/rocks/tex/meta.json', 'assets/rocks/tex/forest_floor_hgt.png']),
 'trees':    ('nine kinds of trees and undergrowth', [], ['scene.py', 'assets/trees/*.py'], [('assets/trees', ['twigs.py']), ('assets/trees', ['trees.py', 'save'])], ['assets/trees/Valley trees.blend']),
 'river':    ('the simulated water', ['terrain'], CORE+['assets/river/*.py', 'assets/river/swe.c'], [('assets/river', ['simulate.py', 'coarse']), ('assets/river', ['simulate.py', 'fine']), ('assets/river', ['simulate.py', 'demo']), ('assets/river', ['demo.py', 'build', 'River.blend'])], ['assets/river/river_full.npz', 'assets/river/River.blend']),
 'airframe': ('the F-16C Block 52', [], [J+'airframe/*.py', J+'wing_bend.py', 'fonts/*.ttf'], [(J+'airframe', ['airframe.py'])], [J+'airframe/F-16C Block 52 airframe.blend']),
 'cockpit':  ('cockpit, ejection seat, HUD', ['terrain', 'flight'], FLIGHT+['instruments.py', J+'cockpit/*.py', J+'cockpit/fonts/*.ttf', J+'airframe/airframe.py', J+'pilot/sdf.py', J+'pilot/throttle_shape.py'], [(J+'cockpit', ['ck_tex.py']), (J+'cockpit', ['cockpit.py', 'build']), (J+'cockpit', ['fit_front.py'])], [J+'cockpit/F-16 cockpit.blend']),
 'pilot':    ('pilot with simulated suit, helmet, mask, gloves', [], ['cc.py', 'scene.py', J+'pilot/*.py', J+'pilot/cloth.c', 'fonts/*.ttf'], [(J+'pilot', [s+'.py']) for s in ('tex', 'body', 'suit', 'hands', 'head', 'build1')]+[(J+'pilot', ['pilot.py', '--save'])], [J+'pilot/Fighter pilot.blend']),
 'tanker':   ('the KC-135R, with textures and Unreal files', [], [K+f'/kc135/{f}.py' for f in ('spec', 'meshlib', 'airframe', 'rig', 'texpaint')]+[K+'/blender/kc_blender.py', K+'/blender/export.py', K+'/blender/pod_window.py', K+'/blender/boomer.py', J+'/pilot/sdf.py'], [(K, ['-m', 'kc135.texpaint', 'export/textures']), (K, ['blender/export.py', '--', '--blend']), (K, ['blender/pod_window.py']), (K, ['blender/boomer.py'])], [K+f'/export/fbx/SK_KC135R_LOD{i}.fbx' for i in range(3)]+[K+'/export/kc135_tanker_data.json', K+'/export/KC135R.blend', K+'/export/pod_window.glb', K+'/export/boomer_head.glb', K+'/export/boomer_body.glb']),
 'bridge':   ('the cable-stayed bridge as its own file', [], CORE+['film3.py', 'bridge.py'], [('.', ['bridge.py', 'bridge'])], ['assets/bridge/Valley bridge.blend']),
 'displays': ('HUD and instruments for every cockpit frame', ['terrain', 'flight', 'cockpit'], FLIGHT+['instruments.py', 'displays.py', J+'cockpit/live.py', J+'cockpit/ck_lib.py'], [('.', ['displays.py'])], ['live4k/hud_0315.png', 'live4k/live_0850.jpg']),
 'sound':    ('the rough sound track, stereo and 5.1', ['terrain', 'flight'], FLIGHT+['rig.py', 'instruments.py', 'sound.py', 'sound_geo.py'], [('.', ['sound_geo.py', '../build/geo.npz', '../build/geo.json']), ('.', ['sound.py', '../build/geo.npz', '../build/geo.json', '../renders/Valley run rough sound.wav', '.5'])], ['../renders/Valley run rough sound.wav', '../renders/Valley run rough sound 5.1.wav']),
}
def sha(name):
    h = hashlib.sha256()
    for pat in STEPS[name][2]:
        fs = sorted(glob.glob(os.path.join(F, pat))) or sys.exit(f'Missing file: film/{pat}')
        for f in fs: h.update(os.path.basename(f).encode()); h.update(open(f, 'rb').read().replace(b'\r\n', b'\n'))
    for n in STEPS[name][1]: h.update(sha(n).encode())
    return h.hexdigest()[:16]
def load():
    try: return json.load(open(STATE))
    except (OSError, ValueError): return {}
def done(name): return all(os.path.exists(os.path.join(F, p)) for p in STEPS[name][4])
def status(name, st):
    if not done(name): return 'missing'
    if name not in st: return 'found'                   # copied in from somewhere else: used as it is
    return 'ready' if st[name] == sha(name) else 'changed'
def python():
    if os.path.exists(VPY): return VPY
    try: import bpy; return sys.executable               # noqa: this Python already has everything
    except ImportError: sys.exit('Run "python build.py setup" first.')
def build(names, force):
    st = load(); order = []; py = python(); os.makedirs(LOG, exist_ok=True); os.makedirs(os.path.join(ROOT, 'renders'), exist_ok=True)
    def add(n):
        if n not in STEPS: sys.exit(f'Unknown part "{n}". Parts: '+', '.join(STEPS))
        for q in STEPS[n][1]: add(q)
        n in order or order.append(n)
    for n in names or STEPS: add(n)
    todo = [n for n in order if status(n, st) in ('missing', 'changed') or (force and (not names or n in names))]
    if not todo: return print('Everything is up to date.')
    print('To build:', ', '.join(todo)); env = dict(os.environ, PYTHONUTF8='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')
    for n in todo:
        t0 = time.time(); print(f'{time.strftime("%H:%M")}  {n}: {STEPS[n][0]}', flush=True); log = os.path.join(LOG, n+'.log')
        for p in STEPS[n][4]:
            if os.path.exists(os.path.join(F, p)): os.remove(os.path.join(F, p))
        with open(log, 'w', encoding='utf-8') as f:
            for d, a in STEPS[n][3]:
                for q in ('tex', 'tex/tiles', 'cache', 'work', 't', 'r', 'st', 'wip'): d not in ('.', K) and os.makedirs(os.path.join(F, d, q), exist_ok=True)
                print('$', ' '.join(a), file=f, flush=True); t1 = time.time(); r = subprocess.run([py, *a], cwd=os.path.join(F, d), stdout=f, stderr=subprocess.STDOUT, env=env)
                if r.returncode: f.flush(); print(f'\nFAILED: {" ".join(a)}\nLog: {log}\n'); print(''.join(open(log, encoding='utf-8', errors='replace').readlines()[-25:])); sys.exit(1)
                print(f'          {" ".join(a)[:60]}  {time.time()-t1:.0f} s', flush=True)
        if not done(n): sys.exit(f'{n} ran, but its files are missing. Log: {log}')
        st = load(); st[n] = sha(n); json.dump(st, open(STATE, 'w'), indent=1); print(f'       {n} ready in {(time.time()-t0)/60:.1f} min', flush=True)
def setup():
    if not os.path.exists(VPY):
        if sys.version_info[:2] != (3, 13): sys.exit(f'This is Python {sys.version.split()[0]}, but the Blender module needs Python 3.13.\nWindows: py -3.13 build.py setup    With uv: uv run --no-project --python 3.13 build.py setup')
        subprocess.check_call([sys.executable, '-m', 'venv', VENV])
    subprocess.check_call([VPY, '-m', 'pip', 'install', '-r', os.path.join(ROOT, 'requirements.txt')]); print('\nReady. Now run: python build.py')
if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if not q.startswith('-')]
    if {'-h', '--help', 'help'} & set(sys.argv[1:]): print(__doc__)
    elif a[:1] == ['setup']: setup()
    elif a[:1] == ['list']: st = load(); [print(f'{n:9} {status(n, st):8} {STEPS[n][0]}') for n in STEPS]
    elif a[:1] == ['check']: sys.exit(subprocess.call([python(), os.path.join(ROOT, 'tools', 'check.py')]))
    else: build(a, '--force' in sys.argv)
