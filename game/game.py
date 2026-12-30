#!/usr/bin/env python3
"""Builds and starts the Valley Run game (Unreal Engine 5.9). Works with any Python 3, from any folder.

  python game/game.py compile            compiles the C++ code (with film/sim/jet.c in it)
  python game/game.py compile Game       the same for the version without the editor
  python game/game.py py <script> [...]  runs a Python script inside Unreal, without a window
Unreal is looked up in the list of the Epic launcher; VR_UE=<folder> overrides that."""
import glob, json, os, subprocess, sys, time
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
def run(cmd, log, env=None, show=None):
    """runs, keeps the whole output in build/logs, prints only the lines that matter"""
    os.makedirs(LOG, exist_ok=True); path = os.path.join(LOG, log); t = time.time()
    with open(path, 'w', encoding='utf-8') as f: r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env or os.environ, cwd=HERE).returncode
    L = open(path, encoding='utf-8', errors='replace').read().splitlines(); hit = [q for q in L if show(q)] if show else L[-25:]; print('\n'.join(q[:300] for q in hit[-60:])); print(f'exit {r}, {time.time()-t:.0f} s, log: {path}'); return r
def compile(kind='Editor', config='Development'):
    if config != 'Development' or kind not in ('Editor', 'Game'): sys.exit('compile [Editor|Game]')
    dot = glob.glob(os.path.join(UE, 'Engine', 'Binaries', 'ThirdParty', 'DotNet', '*', 'win-x64', 'dotnet.exe')); t = 'ValleyRun'+('Editor' if kind == 'Editor' else '')
    return run([dot[-1], os.path.join(UE, 'Engine', 'Binaries', 'DotNET', 'UnrealBuildTool', 'UnrealBuildTool.dll'), t, 'Win64', config, f'-Project={PROJECT}', '-WaitMutex'], f'game_compile_{kind}.log', environment(), lambda q: any(w in q for w in ('error', 'Error', 'warning C', 'Result:', 'Using Visual Studio', 'Total execution', 'Unable')))
def py(script, *a):
    return run([EDITOR, PROJECT, '-run=pythonscript', '-script='+' '.join([os.path.abspath(script).replace('\\', '/'), *a]), '-unattended', '-nosplash', '-nosound', '-stdout', '-AllowCommandletRendering'], 'game_py_'+os.path.basename(script)[:-3]+'.log', None, lambda q: 'LogPython' in q or 'Error:' in q)
if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] not in ('compile', 'py'): print(__doc__); sys.exit(0 if not a else 1)
    sys.exit(globals()[a[0]](*a[1:]))
