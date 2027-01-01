"""Makes the second film in one go: films the four scenes, checks them, mixes the sound, checks the file and puts it into renders/check game/.
  <venv python> game/test/make_film.py "rough cut 9"                          4K, HDR10, highest quality (6 minutes)
  <venv python> game/test/make_film.py "rough cut 9" --parts 8                the same with 8 partial pictures in every picture: true motion blur, calmer edges (about half an hour)
  <venv python> game/test/make_film.py "rough cut 9" --size 1920x804 --sdr    normal colours, smaller, for a quick look
--parts 1, 2, 4, 8 or 16.  --small also makes a file below 30 MB for sending.  --keep: do not film again, only sound and file.  --only takeoff,landing: film only these again, the others stay as they are.  --groups engine,radio,air: other sounds than game/sound/desk.json switches on. The scenes: make_scenes.py and hookup.txt; plan: docs/film2.md"""
import argparse, json, os, re, subprocess, sys, time
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.dirname(G); SCENES = 'takeoff', 'hookup', 'river', 'landing'; PY = sys.executable
def probe(f): return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', f]))['streams']
def check(f):
    """does the finished file have what YouTube asks for (docs/film2.md, YouTube)? -> what is missing"""
    S = probe(f); v = next(q for q in S if q['codec_type'] == 'video'); A = [q for q in S if q['codec_type'] == 'audio']; long = [float(q['duration']) for q in [v]+A]; start = [abs(float(q['start_time'])) for q in [v]+A]; side = {q['side_data_type'].lower() for q in v.get('side_data_list', [])}
    with open(f, 'rb') as h: head = h.read(8 << 20)
    T = {'index in front': 0 < head.find(b'moov') < (head.find(b'mdat') if b'mdat' in head else 1 << 60), 'no edit list': b'elst' not in head[:max(0, head.find(b'mdat'))], 'HEVC, 10 bits': v['codec_name'] == 'hevc' and v['pix_fmt'] == 'yuv420p10le', '60 pictures a second': v['r_frame_rate'] == '60/1', 'sound AAC-LC, 48 kHz': all(a['codec_name'] == 'aac' and a['profile'] == 'LC' and a['sample_rate'] == '48000' for a in A), 'stereo, then 5.1': [a['channels'] for a in A] == [2, 6], 'all begin at 0': max(start) < 1e-3, 'picture and sound as long': max(long)-min(long) < .06}
    if v.get('color_transfer') == 'smpte2084': T.update({'marks of BT.2020': (v['color_primaries'], v['color_space']) == ('bt2020', 'bt2020nc'), 'brightness of display and film': len([q for q in side if 'mastering' in q or 'light' in q]) == 2})
    print(f'{os.path.basename(f)}: {v["width"]} x {v["height"]}, {int(v["bit_rate"])/1e6:.0f} Mbit/s, {long[0]:.1f} s, {os.path.getsize(f)/1048576:.0f} MB'); return [k for k, ok in T.items() if not ok]
def film(n, a, x):
    """films one scene -> number of pictures"""
    s = open(os.path.join(G, 'test', n+'.txt'), encoding='utf-8').read(); assert '\n0 finest -\n' in s, n; s = s.replace('\n0 finest -\n', f'\n0 finest -\n0 parts {a.parts}\n').replace(f' film {n} hdr', f' film {n} '+('sdr' if a.sdr else 'hdr')); d = os.path.join(R, 'build', 'film'); os.makedirs(d, exist_ok=True); f = os.path.join(d, n+x+'.txt'); open(f, 'w', encoding='utf-8', newline='').write(s); t = time.time()
    with open(os.path.join(R, 'build', 'logs', f'film_{n+x}.txt'), 'w') as o: subprocess.run([PY, os.path.join(G, 'game.py'), 'test', f, a.size], stdout=o, stderr=o, cwd=R)
    log = open(os.path.join(R, 'build', 'logs', f'film_{n+x}.txt'), encoding='utf-8', errors='replace').read(); m = re.findall(r'film finished, (\d+) pictures(.*)', log); got = int(m[-1][0]) if m else 0
    if not m or m[-1][1].strip() or got != int(next(q for q in probe(os.path.join(G, 'Saved', 'Test', n+x, n+'.mp4')) if q['codec_type'] == 'video')['nb_frames']): sys.exit(f'{n}: filming failed, see build/logs/film_{n+x}.txt')
    print(f'{n}: {got} pictures in {time.time()-t:.0f} s', flush=True)
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('name'); p.add_argument('--size', default='3840x1608'); p.add_argument('--parts', type=int, default=1, choices=(1, 2, 4, 8, 16)); p.add_argument('--groups'); p.add_argument('--only', default=','.join(SCENES)); [p.add_argument('--'+k, action='store_true') for k in ('sdr', 'small', 'keep')]; a = p.parse_args(); more = ['--groups='+a.groups] if a.groups else []; x = '_sdr' if a.sdr else ''; names = [n+x for n in SCENES]; run = lambda *q: subprocess.run([PY, *q], cwd=R).returncode
    if run(os.path.join(G, 'test', 'make_scenes.py')): sys.exit('make_scenes.py failed')
    if not a.keep: [film(n, a, x) for n in SCENES if n in a.only.split(',')]          # one after the other: in the highest quality one game needs 14 GB of graphics memory
    bad = run(os.path.join(G, 'test', 'test_calm.py'), *names)+run(os.path.join(G, 'test', 'test_tones.py'), *names, *more)+run(os.path.join(G, 'test', 'test_cuts.py'), *names); size = '4K' if a.size.startswith('3840') else a.size.split('x')[0]+' wide'; name = f'whole film, {a.name}, {size} {"normal colours" if a.sdr else "HDR10"}'; out = os.path.join(R, 'renders', 'check game'); tmp = os.path.join(R, 'build', 'film.mp4'); mixer = os.path.join(G, 'sound', 'mixer.py'); os.makedirs(out, exist_ok=True)
    if run(mixer, 'film', tmp, *names, *more): sys.exit('the mixer failed')
    if run(os.path.join(G, 'test', 'test_same.py'), tmp, *names): sys.exit(f'NOT finished: the film does not show what was recorded, see above. It stays in {tmp}')
    bad += run(os.path.join(G, 'test', 'test_flash.py'), tmp)+run(os.path.join(G, 'test', 'test_joins.py'), tmp, *names); miss = check(tmp); err = subprocess.run(['ffmpeg', '-v', 'error', '-i', tmp, '-map', '0', '-f', 'null', '-'], capture_output=True, text=True).stderr.strip()
    if miss or err: sys.exit(f'NOT finished, it stays in {tmp}. Missing for YouTube: {miss}; mistakes: {err[:300]}')
    os.replace(tmp, os.path.join(out, name+'.mp4')); print('ready:', name+'.mp4', '' if not bad else '  LOOK: wobbling, a tone, a double picture, a flash or a thump, see above')
    if a.small: run(mixer, 'film', os.path.join(out, f'whole film, {a.name}, small.mp4'), *names, '--small', *more)
