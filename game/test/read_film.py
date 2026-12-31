"""Checks videos of the recorder: python game/test/read_film.py <name of the test> . Number of pictures, colours and HDR marks, brightness in nit, speed of the recording"""
import csv, glob, json, os, subprocess, sys, numpy as np
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'Test', sys.argv[1]); r = list(csv.DictReader(open(os.path.join(D, 'log.csv')))); t, ms = (np.array([float(q[k]) for q in r]) for k in ('t', 'ms')); BAD = []
def check(ok, what, value=''): print(f'{"ok  " if ok else "FAIL"}  {what:44} {value}'); ok or BAD.append(what)
def nits(e): p = np.maximum(e**(1/78.84375)-.8359375, 0)/(18.8515625-18.6875*e**(1/78.84375)); return 10000*p**(1/.1593017578125)          # PQ, SMPTE ST 2084
def picture(f, at, w, h, m): b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(at), '-i', f, '-frames:v', '1', '-vf', f'scale=in_color_matrix={m}:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=gbrp10le', '-f', 'rawvideo', '-'], capture_output=True).stdout; q = np.frombuffer(b, '<u2').reshape(3, h, w)/1023; return np.stack([q[2], q[0], q[1]], -1)
for f in sorted(glob.glob(os.path.join(D, '*.mp4'))):
    s = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_streams', '-of', 'json', f], capture_output=True, text=True).stdout)['streams'][0]; n, w, h = int(s['nb_read_packets']), s['width'], s['height']; hdr = s['color_transfer'] == 'smpte2084'
    print(f'{os.path.basename(f)}: {w}x{h}, {n} pictures, {s["r_frame_rate"]}, {s["pix_fmt"]}, {s["color_primaries"]}/{s["color_transfer"]}/{s["color_space"]}, {os.path.getsize(f)*8/(n/60)/1e6:.0f} Mbit/s'); check(s['pix_fmt'] == 'yuv420p10le', 'ten bits'); Y = []
    for at in np.linspace(.2, n/60-.3, 4):
        p = picture(f, at, w, h, 'bt2020' if hdr else 'bt709')
        if hdr: L = nits(p)@[.2627, .6780, .0593]; Y.append((np.median(L), *np.percentile(L, [90, 99, 99.9]), L.max()))
    if hdr: Y = np.array(Y); print('      nit: middle, 90 %, 99 %, 99.9 %, brightest:', *[f'{v:.0f}' for v in Y.max(0)]); check(Y.max() < 1050, 'nothing above 1,000 nit')
sys.exit(print('\nAll checks passed.' if not BAD else f'\n{len(BAD)} checks failed') or bool(BAD))
