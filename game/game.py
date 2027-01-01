#!/usr/bin/env python3
"""Builds and starts the Valley Run game (Unreal Engine 5.9). Works with any Python 3, from any folder.

  python game/game.py build              makes everything that is missing or whose scripts changed: models, land, code, level
  python game/game.py build jet level    only these parts and what they need        --force = again, even if unchanged
  python game/game.py list               state of every part: missing / changed / ready / found (made before this list existed)
  python game/game.py compile            compiles the C++ code (with vehicles/f16c/sim/jet.c in it)
  python game/game.py compile Game       the same for the version without the editor
  python game/game.py py <script> [...]  runs a Python script inside Unreal, without a window
  python game/game.py test <script> [1920x1080]  plays a test script of game/test without a window; pictures and numbers in game/Saved/Test
  python game/game.py play               starts the game
  python game/game.py package            makes a folder with ValleyRun.exe that runs without the editor
Unreal is looked up in the list of the Epic launcher; VR_UE=<folder> overrides that."""
import glob, json, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); PROJECT = os.path.join(HERE, 'ValleyRun.uproject'); LOG = os.path.join(ROOT, 'build', 'logs')
def engine():
    if os.environ.get('VR_UE'): return os.environ['VR_UE']
    want = 'UE_'+json.load(open(PROJECT))['EngineAssociation']; p = os.path.join(os.environ.get('ProgramData', r'C:\ProgramData'), 'Epic', 'UnrealEngineLauncher', 'LauncherInstalled.dat')
    try: return next(q['InstallLocation'] for q in json.load(open(p))['InstallationList'] if q['AppName'] == want)
    except (OSError, StopIteration): sys.exit(f'{want} not found. Install it with the Epic Games Launcher or set VR_UE to its folder.')
UE = engine(); BIN = os.path.join(UE, 'Engine', 'Binaries', 'Win64'); EDITOR = os.path.join(BIN, 'UnrealEditor-Cmd.exe')
def environment():
    """Unreal's editor build stops without the .NET Framework SDK, although it only needs it to rebuild SwarmInterface, which comes finished with the engine. If the SDK is missing, an empty stand-in is offered through UE_SDKS_ROOT, Unreal's own
    way to name a folder with SDKs. Only the build started here sees it. The proper cure: Visual Studio Installer, single components, '.NET Framework 4.8 SDK'"""
    env = dict(os.environ)
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for k in (r'SOFTWARE\Microsoft\Microsoft SDKs\NETFXSDK', r'SOFTWARE\WOW6432Node\Microsoft\Microsoft SDKs\NETFXSDK'):
            try: winreg.OpenKey(hive, k).Close(); return env
            except OSError: pass
    if env.get('UE_SDKS_ROOT'): return env
    d = os.path.join(HERE, 'Intermediate', 'StandInSDK'); f = os.path.join(d, 'HostWin64', 'Win64', 'Windows Kits', 'NETFXSDK', '4.6.2'); os.makedirs(os.path.join(f, 'Include', 'um'), exist_ok=True); os.makedirs(os.path.join(f, 'lib', 'um', 'x64'), exist_ok=True)
    with open(os.path.join(f, 'Include', 'um', 'mscoree.h'), 'w') as h: h.write('#error "Empty stand-in, see environment() in game/game.py. Install the .NET Framework SDK to really use this header."\n')
    env['UE_SDKS_ROOT'] = d; return env
def tied(p):
    """the program p ends when this script ends, however it ends. Without this a stopped test leaves its game behind, which keeps the files of the project open (31 December 2026: only a restart of the computer helped). Programs that p starts are left alone: other games may use them"""
    import ctypes as C; from ctypes import wintypes as T; K = C.WinDLL('kernel32', use_last_error=True); K.CreateJobObjectW.restype = K.OpenProcess.restype = T.HANDLE; K.CreateJobObjectW.argtypes = (C.c_void_p, T.LPCWSTR); K.AssignProcessToJobObject.argtypes = (T.HANDLE, T.HANDLE); K.SetInformationJobObject.argtypes = (T.HANDLE, C.c_int, C.c_void_p, T.DWORD)
    class Basic(C.Structure): _fields_ = [('a', C.c_int64), ('b', C.c_int64), ('LimitFlags', T.DWORD), ('c', C.c_size_t), ('d', C.c_size_t), ('e', T.DWORD), ('f', C.c_size_t), ('g', T.DWORD), ('h', T.DWORD)]
    class Extended(C.Structure): _fields_ = [('basic', Basic), ('io', C.c_uint64*6), ('m', C.c_size_t*4)]
    q = Extended(); q.basic.LimitFlags = 0x2000 | 0x1000; job = K.CreateJobObjectW(None, None)          # kill when the last handle closes; children of p may leave
    if not job or not K.SetInformationJobObject(job, 9, C.byref(q), C.sizeof(q)) or not K.AssignProcessToJobObject(job, int(p._handle)): print('note: the program would go on if this script is stopped, error', C.get_last_error())
    return job
def run(cmd, log, env=None, show=None):
    """runs, keeps the whole output in build/logs, prints only the lines that matter"""
    os.makedirs(LOG, exist_ok=True); path = os.path.join(LOG, log); t = time.time()
    with open(path, 'w', encoding='utf-8') as f: q = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, env=env or os.environ, cwd=HERE); job = tied(q); r = q.wait()
    L = open(path, encoding='utf-8', errors='replace').read().splitlines(); hit = [q for q in L if show(q)] if show else L[-25:]; print('\n'.join(q[:300] for q in hit[-60:])); print(f'exit {r}, {time.time()-t:.0f} s, log: {path}'); return r
def compile(kind='Editor', config='Development'):
    if config != 'Development' or kind not in ('Editor', 'Game'): sys.exit('compile [Editor|Game]')
    dot = glob.glob(os.path.join(UE, 'Engine', 'Binaries', 'ThirdParty', 'DotNet', '*', 'win-x64', 'dotnet.exe')); t = 'ValleyRun'+('Editor' if kind == 'Editor' else '')
    return run([dot[-1], os.path.join(UE, 'Engine', 'Binaries', 'DotNET', 'UnrealBuildTool', 'UnrealBuildTool.dll'), t, 'Win64', config, f'-Project={PROJECT}', '-WaitMutex'], f'game_compile_{kind}.log', environment(), lambda q: any(w in q for w in ('error', 'Error', 'warning C', 'Result:', 'Using Visual Studio', 'Total execution', 'Unable')))
def py(script, *a):
    n = os.path.basename(script)[:-3]; own = os.path.join(LOG, f'game_{n}.txt'); os.makedirs(LOG, exist_ok=True); open(own, 'w').close(); env = dict(os.environ, VR_LOG=own)
    r = run([EDITOR, PROJECT, '-run=pythonscript', '-script='+' '.join([os.path.abspath(script).replace('\\', '/'), *a]), '-unattended', '-nosplash', '-nosound', '-stdout', '-AllowCommandletRendering'], f'game_py_{n}.log', env, lambda q: ('Error:' in q or 'File "' in q) and 'LogInit' not in q); print(open(own, encoding='utf-8').read()); return r
def test(script, *a):
    """plays a test script (game/test/*.txt) in the game without the editor's windows, 60 pictures a second of game time; results in game/Saved/Test"""
    res = next((q for q in a if q[0].isdigit() and 'x' in q), '1920x1080').split('x'); more = [q for q in a if q.startswith('-')]
    for n in ('log.csv', 'scene.csv', 'sound.csv'):          # old results must not pass for new ones if this run is stopped
        f = os.path.join(ROOT, 'game', 'Saved', 'Test', os.path.splitext(os.path.basename(script))[0], n); os.path.exists(f) and os.remove(f)
    world = ['/Game/Maps/'+q[4:] for q in a if q.startswith('map=')]; return run([EDITOR, PROJECT, *world, '-game', '-VRTest='+os.path.abspath(script), '-RenderOffscreen', f'-ResX={res[0]}', f'-ResY={res[1]}', '-ForceRes', '-windowed', '-unattended', '-nosplash', '-nosound', '-stdout', '-benchmark', '-fps=60', '-deterministic', *([f'-VRFfmpeg={shutil.which("ffmpeg")}'] if shutil.which('ffmpeg') else []), *more], 'game_test_'+os.path.basename(script)[:-4]+'.log', None, lambda q: 'VR:' in q or 'Error:' in q or 'Fatal' in q or 'Assertion' in q)
def package(*a):
    """a folder that runs on its own: renders/Valley Run game. The first time takes long, because every material is compiled for it"""
    out = os.path.join(ROOT, 'renders', 'Valley Run game'); arg = [f'-project={PROJECT}', '-platform=Win64', '-clientconfig=Development', '-build', '-cook', '-stage', '-pak', '-iostore', '-compressed', '-archive', f'-archivedirectory={out}', '-skipbuildeditor', '-nop4', '-utf8output', '-unattended', '-nodebuginfo']
    bat = os.path.join(UE, 'Engine', 'Build', 'BatchFiles', 'RunUAT.bat'); r = run(f'cmd /s /c ""{bat}" BuildCookRun '+' '.join(f'"{q}"' for q in arg)+'"', 'game_package.log', environment(), lambda q: any(w in q for w in ('ERROR', 'Error:', 'BUILD SUCCESSFUL', 'BUILD FAILED', 'AutomationTool exiting')))
    e = glob.glob(os.path.join(out, '*', 'ValleyRun.exe')); print('ready: '+e[0] if e else 'no ValleyRun.exe'); return r
def play(*a): return subprocess.Popen([os.path.join(BIN, 'UnrealEditor.exe'), PROJECT, '-game', '-fullscreen', *a]) and 0
# ------------------------------------------------------------------ build: name: (what, needs, scripts it depends on, commands, results). Paths from the root of the repository
BAKE = ['game/models/bake.py']; LAND = ['game/world/land.py', 'film/scene.py', 'film/route.py', 'film/terrain3.py']; EXP, CON = 'game/export/', 'game/Content/'; FA, J = 'film/assets/', 'vehicles/f16c/'
STEPS = {
 'bake cockpit': ('cockpit of the film, textures for Unreal', [], BAKE+[J+'cockpit/*.py'], [('blender', BAKE[0], 'cockpit')], [EXP+'f16c/cockpit/parts.json']),
 'bake panel': ('front panel of the cockpit, sharp enough to read', [], BAKE+[J+'cockpit/*.py'], [('blender', BAKE[0], 'panel')], [EXP+'f16c/panel/parts.json']),
 'bake sides': ('both sides of the cockpit, sharp enough to read', [], BAKE+[J+'cockpit/*.py'], [('blender', BAKE[0], 'sides')], [EXP+'f16c/sides/parts.json']),
 'bake seat': ('ejection seat', [], BAKE+[J+'cockpit/*.py'], [('blender', BAKE[0], 'seat')], [EXP+'f16c/seat/parts.json']),
 'bake pilot': ('pilot', [], BAKE+[J+'pilot/*.py'], [('blender', BAKE[0], 'pilot')], [EXP+'f16c/pilot/parts.json']),
 'bake airframe': ('outside of the jet and landing gear', [], BAKE+[J+'gear/*.py', J+'airframe/*.py'], [('blender', BAKE[0], 'airframe')], [EXP+'f16c/airframe/parts.json', EXP+'f16c/gear/parts.json']),
 'bridge': ('bridge', [], ['game/models/bridge.py', 'film/bridge.py'], [('blender', 'game/models/bridge.py')], [EXP+'bridge/place.json']),
 'tunnels': ('tunnels at the ends of the bridge', [], LAND+['game/world/tunnels.py', 'game/world/airfield.py', 'game/world/make_world.py'], [('python', 'game/world/tunnels.py')], [EXP+'tunnels/place.json']),
 'plants': ('trees and boulders of the film', [], ['game/models/plants.py', FA+'trees/*.py', FA+'rocks/*.py'], [('blender', 'game/models/plants.py')], [EXP+'plants/plants.json']),
 'land': ('land, water, forest, map', [], LAND+['game/world/make_world.py'], [('python', 'game/world/make_world.py')], [EXP+'world/'+f for f in ('height_south.png', 'height_north.png', 'mask.png', 'far.glb', 'river.json', 'trees.bin', 'stones.bin', 'world.json', 'valley_map.png')]),
 'airfield': ('airfield', [], LAND+['game/world/airfield.py', 'game/world/make_world.py'], [('python', 'game/world/airfield.py')], [EXP+'airfield/place.json']),
 'sound': ('all sounds', [], ['game/sound/make_sound.py'], [('python', 'game/sound/make_sound.py')], [EXP+'sound/sound.json']),
 'code': ('C++ code with vehicles/f16c/sim/jet.c', [], ['game/Source/ValleyRun/*', 'vehicles/f16c/sim/jet.c'], [('compile',)], ['game/Binaries/Win64/UnrealEditor-ValleyRun.dll']),
 'vapour': ('the vapour of hard turns, calculated, for Unreal', [], [J+'vapour/*.py', J+'vapour/*.c'], [('python', J+'vapour/calc.py', '.7'), ('python', J+'vapour/for_game.py')], [EXP+'f16c/vapour/cloud.png', EXP+'f16c/vapour/noise.png']),
 'jet': ('the jet in Unreal', ['code', 'vapour', 'bake cockpit', 'bake panel', 'bake sides', 'bake seat', 'bake pilot', 'bake airframe', 'land'], ['game/tools/ue_import.py'], [('unreal', 'game/tools/ue_import.py', 'special', 'vapour', 'airframe', 'gear', 'panel', 'sides', 'cockpit', 'seat', 'pilot')], [CON+'Vehicles/f16c/airframe/Airframe.uasset', CON+'Vehicles/f16c/pilot/Body.uasset', CON+'Data/f16c/cockpit.json', CON+'Vehicles/f16c/panel/Panel.uasset']),
 'tanker': ('the KC-135R in Unreal', ['code'], ['game/tools/ue_tanker.py', 'game/tools/ue_import.py', *['vehicles/kc135r/'+f for f in ('kc135/spec.py', 'kc135/meshlib.py', 'kc135/airframe.py', 'kc135/rig.py', 'kc135/texpaint.py', 'blender/kc_blender.py', 'blender/export.py', 'blender/pod_window.py', 'blender/boomer.py')]], [('unreal', 'game/tools/ue_tanker.py')], [CON+'Vehicles/kc135r/KC135R.uasset', CON+'Vehicles/kc135r/window/PodWindow.uasset', CON+'Data/kc135r/tanker.json']),
 'ground': ('ground, water, mountains, airfield and bridge in Unreal', ['code', 'land', 'airfield', 'bridge', 'tunnels'], ['game/tools/ue_world.py', 'game/tools/ue_import.py'], [('unreal', 'game/tools/ue_world.py', 'assets', 'things')], [CON+'World/M_Land.uasset', CON+'World/airfield/pavement.uasset', CON+'World/bridge/bridge.uasset', CON+'World/tunnels/east.uasset', CON+'Data/trees.bin']),
 'forest': ('trees and boulders in Unreal', ['ground', 'plants'], ['game/tools/ue_plants.py'], [('unreal', 'game/tools/ue_plants.py')], [CON+'World/plants/rock_7.uasset']),
 'sound in Unreal': ('the sounds in Unreal', ['code', 'sound'], ['game/tools/ue_sound.py'], [('unreal', 'game/tools/ue_sound.py')], [CON+'Sound/warning.uasset']),
 'level': ('the level', ['ground', 'forest', 'jet', 'tanker'], ['game/tools/ue_world.py', 'game/tools/ue_simple_map.py'], [('unreal', 'game/tools/ue_world.py', 'level')], [CON+'Maps/Valley.umap']),
}
FILM_PARTS = [J+f for f in ('cockpit/F-16 cockpit.blend', 'pilot/Fighter pilot.blend', 'airframe/F-16C Block 52 airframe.blend')]+[FA+f for f in ('bridge/Valley bridge.blend', 'trees/Valley trees.blend', 'rocks/River rocks.blend', 'river/river_full.npz')]+['film/boulders.npz', 'vehicles/kc135r/export/fbx/SK_KC135R_LOD0.fbx']
STATE = os.path.join(ROOT, 'build', 'game_state.json')
def sha(name):
    import hashlib; h = hashlib.sha256()
    for pat in STEPS[name][2]:
        fs = [f for f in sorted(glob.glob(os.path.join(ROOT, pat))) if os.path.isfile(f)] or sys.exit(f'Missing file: {pat}')
        for f in fs: h.update(os.path.basename(f).encode()); h.update(open(f, 'rb').read().replace(b'\r\n', b'\n'))
    for c in STEPS[name][3]: h.update(repr(c).encode())
    for n in STEPS[name][1]: h.update(sha(n).encode())
    return h.hexdigest()[:16]
def done(name): return all(os.path.exists(os.path.join(ROOT, p)) for p in STEPS[name][4])
def load():
    try: return json.load(open(STATE))
    except (OSError, ValueError): return {}
def status(name, st): return 'missing' if not done(name) else 'found' if name not in st else 'ready' if st[name] == sha(name) else 'changed'
def blender():
    L = [os.environ.get('VR_BLENDER')]+[os.path.join(os.environ.get(v, ''), p, 'blender.exe') for v in ('ProgramFiles(x86)', 'ProgramFiles') for p in (r'Steam\steamapps\common\Blender',)]+sorted(glob.glob(r'C:\Program Files\Blender Foundation\*\blender.exe'), reverse=True)
    return next((q for q in L if q and os.path.exists(q)), None) or sys.exit('blender.exe not found. Set VR_BLENDER to its full path.')
def step(c, log):
    kind, a = c[0], [os.path.join(ROOT, c[1]), *c[2:]] if len(c) > 1 else []
    if kind == 'compile': return compile()
    if kind == 'unreal': return py(*a)
    vpy = os.path.join(ROOT, '.venv', 'Scripts', 'python.exe'); os.path.exists(vpy) or sys.exit('Run "python build.py setup" first.')
    return run([vpy, *a] if kind == 'python' else [blender(), '--background', '--factory-startup', '--python-exit-code', '1', '--python', a[0], '--', *a[1:]], log, dict(os.environ, PYTHONUTF8='1'), lambda q: q.startswith(('BAKE', 'WORLD', 'AIRFIELD', 'TUNNEL', 'BRIDGE', 'PLANTS', 'SOUND')) and ('done' in q or 'WORLD' in q) or 'Error' in q)
def build(*a):
    force = '--force' in a; names = [q for q in a if not q.startswith('-')]; gone = [p for p in FILM_PARTS if not os.path.exists(os.path.join(ROOT, p))]
    if gone: sys.exit('The game uses parts of the film that are not built yet. Run "python build.py" first. Missing:\n  '+'\n  '.join(gone))
    order = []; st = load()
    def add(n):
        if n not in STEPS: sys.exit(f'Unknown part "{n}". Parts: '+', '.join(STEPS))
        for q in STEPS[n][1]: add(q)
        n in order or order.append(n)
    for n in names or STEPS: add(n)
    todo = [n for n in order if status(n, st) in ('missing', 'changed') or (force and (not names or n in names))]; print('To build:', ', '.join(todo) or 'nothing, everything is up to date')
    for n in todo:
        print(f'{time.strftime("%H:%M")}  {n}: {STEPS[n][0]}', flush=True); key = sha(n)
        for c in STEPS[n][3]:
            r = step(c, f'game_{n.replace(" ", "_")}.log')
            if r: sys.exit(f'{n} failed, see the log above')
        if not done(n): sys.exit(f'{n} ran, but not all of its files are there: '+', '.join(p for p in STEPS[n][4] if not os.path.exists(os.path.join(ROOT, p))))
        st = load(); st[n] = key; json.dump(st, open(STATE, 'w'), indent=1)
    return 0
def listing(): st = load(); [print(f'{n:14} {status(n, st):8} {STEPS[n][0]}') for n in STEPS]; return 0
if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] not in ('build', 'list', 'compile', 'py', 'test', 'play', 'package'): print(__doc__); sys.exit(0 if not a else 1)
    sys.exit({'list': listing}.get(a[0], globals().get(a[0]))(*a[1:]))
