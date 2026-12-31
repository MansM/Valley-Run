"""The whole film, started by 'Render 4K film.bat' (3840 wide) or 'Render low res film.bat' (1280 wide). Every size and version has its own picture folder.
test: six single pictures and a time estimate. film: all pictures, two Blenders at a time, then the video with sound.
Pictures that are already there are kept, so the film simply goes on where it stopped."""
import sys, os, json, time, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; import bpy
a = sys.argv[sys.argv.index('--job')+1:]; mode, W, SPP = a[0], int(a[1]), int(a[2]); PAIR = int(os.environ.get('VR_PAIR', '2'))
try: VER = open(os.path.join(HERE, 'version.txt')).read().split()[0]     # every version of the project has its own picture folder, so versions never mix
except (OSError, IndexError): VER = '2'
SIZE, FOLDER = ('4K', '4k') if W == 3840 else (f'{W} wide', f'{W}')
R = os.environ['VR_OUT']; NAME = f'film {FOLDER} version {VER}' if mode != 'test' else f'film {FOLDER} test version {VER}'; OUT = os.path.join(R, NAME); CMD = os.path.join(OUT, 'fly_cmd.json'); os.makedirs(OUT, exist_ok=True)
SOUND = os.path.join(R, 'Valley run rough sound.wav'); MOVIE = os.path.join(R, f'Valley run film {SIZE} version {VER} with rough sound.mp4')
import groups; GROUPS = dict(enumerate(map(tuple, groups.GROUPS)))
def say(*t): print(time.strftime('  %H:%M '), *t, flush=True)
def awake(on):
    """the PC stays awake while this window works; nothing is changed in the Windows settings"""
    try: import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if on else 0x80000000)
    except Exception: pass
def pic(i): return os.path.join(OUT, f'f_{i:04d}.jpg')
def whole(p):
    try:
        with open(p, 'rb') as f: f.seek(-2, 2); return f.read() == b'\xff\xd9'
    except OSError: return False
def launch(k, todo):
    env = dict(os.environ, FLY_DIR=NAME, FLY_NOSTILL='1', FLY_ONCE='1', FLY_RESUME='1'); json.dump(todo, open(CMD, 'w')); log = open(os.path.join(OUT, f'log_{k}.txt'), 'a')
    return subprocess.Popen([bpy.app.binary_path, '--background', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'win_run.py'), '--', 'fly.py', str(k), str(W), str(SPP), '350000'], stdout=log, stderr=subprocess.STDOUT, env=env)
def clock(s): return f'{int(s//3600)} h {int(s % 3600//60):02d} min' if s >= 3600 else f'{max(1, round(s/60))} min'
def frames():
    import instruments as IN; lost = set(IN.SHOTS) ^ {n for g in GROUPS.values() for n in g}
    if lost: sys.exit(f'groups.py and the shot list do not agree about: {sorted(lost)}')
    return {k: [IN.FIRST[n]+i for n in g for i in range(round(IN.SHOTS[n][1]*24))] for k, g in GROUPS.items()}
def test():
    t0 = time.time(); [os.remove(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.startswith(('still', 'log'))]
    say(f'Version {VER}: building the valley and rendering 6 test pictures ({SIZE}). This takes about {5 if W > 2500 else 3} minutes.'); do = {'round': 1, 'do': 'stills', 'shots': ['04', '05', '07', '09', '10', '13']}
    P = [launch(k, do) for k in (1, 2)]; rc = [p.wait() for p in P]; T = []
    for k in (1, 2):
        for l in open(os.path.join(OUT, f'log_{k}.txt'), errors='ignore'):
            q = l.split()
            if len(q) == 5 and q[1] == 'still' and q[4] == 's': T.append(float(q[3]))
    n = len([f for f in os.listdir(OUT) if f.startswith('still')])
    if any(rc) or n < 6: say(f'The test did not finish ({n} of 6 pictures). Details are in the log files in', OUT); return 1
    N = sum(map(len, frames().values())); e = N*sum(T)/len(T)/2+4*120; say(f'Test done in {clock(time.time()-t0)}. Look at the pictures in:', OUT); say(f'One picture takes about {sum(T)/len(T):.0f} seconds, two at a time. The whole film: about {clock(e*.9)} to {clock(e*1.25)}.'); return 0
def film():
    F = frames(); N = sum(map(len, F.values())); bad = [i for g in F.values() for i in g if os.path.exists(pic(i)) and not whole(pic(i))]; [os.remove(pic(i)) for i in bad]
    left = lambda k: [i for i in F[k] if not os.path.exists(pic(i))]; have = N-sum(len(left(k)) for k in F); free = shutil.disk_usage(R).free/1e9
    if have: say(f'{have} of {N} pictures are already there. Going on with the rest.')
    need = 12 if W > 2500 else 3
    if free < need: say(f'Only {free:.0f} GB free on this disk. Please free up at least {need} GB first.'); return 1
    queue = [k for k in (2, 3, 0, 1) if left(k)]; run = {}; tries = {}; pair = PAIR; t0 = last = time.time(); start = have; say(f'Version {VER}: building the valley first (about 2 minutes), then the pictures start.') if queue else None
    while queue or run:
        while queue and len(run) < pair: k = queue.pop(0); tries[k] = tries.get(k, 0)+1; run[k] = launch(k, {'round': 1, 'do': 'film'}); time.sleep(8)
        time.sleep(5)
        for k, p in list(run.items()):
            if p.poll() is None: continue
            del run[k]
            if left(k):
                if tries[k] >= 4: say(f'Part {k+1} keeps stopping. See', os.path.join(OUT, f'log_{k}.txt')); continue
                pair = 1; say(f'Part {k+1} stopped early (most likely the graphics memory was full). Starting it again, one part at a time.'); [os.remove(pic(i)) for i in F[k] if os.path.exists(pic(i)) and not whole(pic(i))]; queue.insert(0, k)
        if time.time()-last > 60:
            last = time.time(); n = N-sum(len(left(k)) for k in F); d = n-start
            if d > 20: s = (last-t0)/d*(N-n); say(f'{n} of {N} pictures done, about {clock(s)} left, ready around', time.strftime('%H:%M', time.localtime(last+s)))
            else: say(f'{n} of {N} pictures done')
    miss = sum(len(left(k)) for k in F)
    if miss: say(f'{miss} pictures are missing. Start this again to render only those.'); return 1
    say('All pictures are ready.'); return video(N)
def video(N):
    """joins pictures and sound with Blender's own video writer"""
    say('Making the video with sound. This takes about 5 to 10 minutes.' if W > 2500 else 'Making the video with sound. This takes a minute or two.'); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; size = bpy.data.images.load(pic(1)).size[:]
    r.resolution_x, r.resolution_y, r.resolution_percentage = *size, 100; r.fps, r.fps_base = 24, 1.; sc.frame_start, sc.frame_end = 1, N; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.display_settings.display_device = 'sRGB'
    se = sc.sequence_editor_create(); st = se.strips.new_image('Film', pic(1), 1, 1); [st.elements.append(f'f_{i:04d}.jpg') for i in range(2, N+1)]; st.colorspace_settings.name = 'sRGB' if hasattr(st, 'colorspace_settings') else None
    if os.path.exists(SOUND): se.strips.new_sound('Sound', SOUND, 2, 1)
    else: say('The sound file is missing, so the video is silent:', SOUND)
    i = r.image_settings
    if hasattr(i, 'media_type'): i.media_type = 'VIDEO'
    i.file_format = 'FFMPEG'; f = r.ffmpeg; f.format, f.codec, f.constant_rate_factor, f.ffmpeg_preset, f.gopsize = 'MPEG4', 'H264', 'PERC_LOSSLESS', 'GOOD', 24; f.audio_codec, f.audio_bitrate, f.audio_mixrate, f.audio_channels = 'AAC', 256, 48000, 'STEREO'
    r.use_sequencer = True; r.use_file_extension = False; tmp = MOVIE[:-4]+' (being made).mp4'; r.filepath = tmp; so = os.dup(1); nul = os.open(os.devnull, os.O_WRONLY); os.dup2(nul, 1)
    try: bpy.ops.render.render(animation=True)
    finally: os.dup2(so, 1)
    if not os.path.exists(tmp) or os.path.getsize(tmp) < 1e5: say('The video could not be made. The pictures are safe in', OUT); return 1
    os.replace(tmp, MOVIE); sys.path.insert(0, HERE); import surround; say('Sound: stereo and 5.1' if surround.join(MOVIE) else 'Sound: stereo only. With ffmpeg installed the film gets 5.1 as well.'); say(f'READY: {MOVIE}  ({os.path.getsize(MOVIE)/1e6:.0f} MB)'); return 0
if True:
    awake(True)
    try: rc = {'test': test, 'film': film, 'video': lambda: video(sum(map(len, frames().values())))}[mode]()
    finally: awake(False)
