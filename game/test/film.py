"""Records films from the game, with sound: <venv python> game/test/film.py takeoff [1920x1080] [again = only cut and mix what is recorded]
Every take plays the same flight again from another camera (fixed time steps, so it is always the same flight); the recorder of the game (VRRecorder) films it. The sound is mixed from what the game would have played (sound.csv); for a camera that stands still with distance, delay and Doppler effect."""
import csv, os, shutil, subprocess, sys, numpy as np
from scipy.io import wavfile
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(G); sys.path.insert(0, os.path.join(G, 'world')); SR, FPS = 48000, 60
def at(a, b, z): import land as W; x, y = W.place(a, b); return f'{float(x):.2f} {float(y):.2f} {W.RW_Z+z:.2f}'
# name, start number, what the test pilot does, record from .. to (seconds after he begins), camera command
def takeoff(): return [('runway', 0, 'takeoff -', 7.6, 14.4, 'track '+at(850, -21, 1.7)+' 58'), ('main_gear', 0, 'takeoff -', 14.9, 21.2, 'mount 2.9 -7.3 -2.9 0.2 -3.1 -1.1 52'), ('front', 0, 'takeoff -', 15.2, 21.2, 'mount 0 5.9 -1.9 0 -1.6 -1 40'), ('nose_gear', 0, 'takeoff -', 15.2, 21.6, 'mount -3.5 4.1 -2.2 0.15 -0.7 -1.15 56'), ('away', 0, 'takeoff -', 20.5, 27., 'cam -34 5 2100')]
def count(f): return int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().strip(',') or 0) if os.path.exists(f) else 0
def one(job):
    """records one take in its own game"""
    what, (nm, st, do, a, b, cam), res = job; n = f'film_{what}_{nm}'; shutil.rmtree(os.path.join(G, 'Saved', 'Test', n), ignore_errors=True); L = ['0 hud 0', f'0 start {st}', f'.5 {do}', f'{a-.6:.4f} {cam}', f'{.5+a:.4f} film {nm} sdr', f'{.5+b:.4f} film -', f'{.8+b:.4f} quit']+(['.1 view 1'] if cam.startswith('cam') else [])
    p = os.path.join(ROOT, 'build', n+'.txt'); open(p, 'w').write('\n'.join(L)); return subprocess.run([sys.executable, os.path.join(G, 'game.py'), 'test', p, res], stdout=subprocess.DEVNULL).returncode
def main(what='takeoff', res='1920x1080', again=''):
    from concurrent.futures import ThreadPoolExecutor
    T = globals()[what](); D = [os.path.join(G, 'Saved', 'Test', f'film_{what}_{q[0]}') for q in T]
    if not again:
        with ThreadPoolExecutor(2) as ex: list(ex.map(one, [(what, q, res) for q in T]))          # two games at a time
    N = {q[0]: count(os.path.join(d, q[0]+'.mp4')) for q, d in zip(T, D)}; print('recorded', N); short = [q[0] for q in T if N[q[0]] < (q[4]-q[3])*FPS-3]
    if short: sys.exit(f'not complete: {short}')
    wav = mix(T, D, N); out = os.path.join(ROOT, 'renders', 'check game', f'Valley Run game, {what}.mp4'); os.makedirs(os.path.dirname(out), exist_ok=True); I = []
    for q, d in zip(T, D): I += ['-i', os.path.join(d, q[0]+'.mp4')]
    n = len(T); subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', *I, '-i', wav, '-filter_complex', ''.join(f'[{i}:v]' for i in range(n))+f'concat=n={n}:v=1:a=0,format=yuv420p[v]', '-map', '[v]', '-map', f'{n}:a', '-c:v', 'libx264', '-crf', '19', '-preset', 'slow', '-c:a', 'aac', '-b:a', '224k', '-shortest', '-movflags', '+faststart', out]); print(out, round(os.path.getsize(out)/1e6, 1), 'MB'); return 0
def mix(T, D, N):
    W = {}; two = lambda w: w if w.ndim == 2 else np.stack([w, w], 1); read = lambda n: W.setdefault(n, two(wavfile.read(os.path.join(G, 'export', 'sound', n+'.wav'))[1].astype(np.float32)/32768)); out = []
    for (nm, st, do, a, b, cam), S in zip(T, D):
        log = list(csv.DictReader(open(os.path.join(S, 'log.csv')))); lt, X = np.array([float(q['t']) for q in log]), np.array([[float(q[k]) for k in 'xyz'] for q in log]); rows = [q for q in csv.reader(open(os.path.join(S, 'sound.csv')))]
        t0, t1 = .5+a, .5+b; n = N[nm]; m = int(n/FPS*SR); ts = t0+np.arange(m)/SR; te, gain = ts, np.ones(m)
        if cam.startswith('track'):                                              # the moment every sound left the jet, and how loud it arrives
            c = np.array([float(q) for q in cam.split()[1:4]]); k = (lt > t0-1.5) & (lt < t1+.5); d = np.linalg.norm(X[k]-c, axis=1); te = np.interp(ts, lt[k]+d/340., lt[k]); gain = (22/np.maximum(np.interp(te, lt[k], d), 11.))**.95
        y = np.zeros((m, 2), np.float32); R = [(float(q[0]), *q[1:]) for q in rows if t0-1e-3 <= float(q[0]) <= t1+1e-3]
        for name in {q[1] for q in R if not q[1].startswith('!')}:
            q = np.array([(r[0], float(r[2]), float(r[3])) for r in R if r[1] == name]); w = read(name); v = np.interp(te, q[:, 0], q[:, 1], left=q[0, 1] if q[0, 0] < t0+.05 else 0, right=q[-1, 1]); p = np.interp(te, q[:, 0], q[:, 2]); u = np.cumsum(p*np.gradient(te)*SR) % (len(w)-1); i = u.astype(int); f = (u-i)[:, None]; y += (w[i]*(1-f)+w[i+1]*f)*(v*gain)[:, None]
        for r in R:
            if r[1].startswith('!') and r[0] > t0+.02: w = read(r[1][1:]); i = int(np.searchsorted(te, r[0])); k = min(len(w), m-i); g = gain[min(i, m-1)]; k > 0 and y.__setitem__(slice(i, i+k), y[i:i+k]+w[:k]*float(r[2])*g)
        f = int(.03*SR); y[:f] *= np.linspace(0, 1, f)[:, None]; y[-f:] *= np.linspace(1, 0, f)[:, None]; out.append(y)
    y = np.vstack(out); y = np.tanh(y/np.percentile(np.abs(y), 99.7)*.72); f = int(.8*SR); y[-f:] *= np.linspace(1, 0, f)[:, None]; p = os.path.join(D[0], 'sound.wav'); wavfile.write(p, SR, (y*30000).astype(np.int16)); print('sound', round(len(y)/SR, 2), 's, loudest', round(float(20*np.log10(np.abs(y).max())), 1), 'dB'); return p
if __name__ == '__main__': sys.exit(main(*sys.argv[1:]))
