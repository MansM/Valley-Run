"""Sound for scenes of the second film, from what the game wrote down while it filmed them (sound.csv, log.csv) and from the script with the cameras. <venv python> game/sound/mix_film.py [all] <scene> [<scene> ...] -> Saved/Test/<scene>/sound.wav, stereo, 48 kHz
Every shot is heard from its camera: in the cockpit, beside the jet, from the tanker, over the shoulder of the boom operator, or from a place on the ground with distance, delay, Doppler effect and echo. Slow motion sounds lower. What the game has no sound for is made here: tanker, compartment of the operator, contact and letting go of the boom, air torn apart by a fast pass, wind over the field. No voices.
Without 'all' only the engine of the F-16 is heard: the owner wants to judge the sounds one after the other (docs/film2.md, task H)."""
import csv, math, os, sys, numpy as np
from scipy.io import wavfile
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SR, FPS, C = 48000, 60, 340.; RNG = np.random.default_rng(7)
def shaped(sec, f): n = int(sec*SR); q = np.fft.rfftfreq(n, 1/SR); y = np.stack([np.fft.irfft(np.fft.rfft(RNG.normal(0, 1, n))*f(np.maximum(q, 1.)), n) for _ in (0, 1)], 1); return (y/np.sqrt((y**2).mean())*.12).astype(np.float32)
band = lambda q, lo, hi, a=1., b=1.: 1/(1+(lo/q)**(4*a))/(1+(q/hi)**(2*b))
def own():
    """sounds without a file: loops of 8 s and single ones"""
    t = np.arange(8*SR)/SR; tone = lambda hz, a: a*np.sin(2*np.pi*hz*t+.6*np.sin(2*np.pi*.25*t))[:, None]
    W = dict(tanker=shaped(8, lambda q: band(q, 45, 330, 1, .9)+.10*band(q, 700, 2600))+tone(92, .025)+tone(95.5, .02)+tone(1480, .003), pod=shaped(8, lambda q: band(q, 35, 170, 1, 1.2)+.055*band(q, 900, 5200))+tone(115, .014)+tone(400, .003), rush=shaped(8, lambda q: band(q, 120, 1100, .8, .8)), tear=shaped(8, lambda q: band(q, 260, 2600, .7, .7)), field=shaped(8, lambda q: band(q, 150, 520, .6, .9)))
    def knock(parts, sec, hiss): n = int(sec*SR); u = np.arange(n)/SR; y = sum(a*np.sin(2*np.pi*f*u*(1-.10*u))*np.exp(-u/d) for f, a, d in parts)+hiss*RNG.normal(0, 1, n)*np.exp(-u/.03); return np.stack([y, np.roll(y, 23)], 1).astype(np.float32)
    W['!contact'] = knock(((58, .8, .16), (134, .45, .09), (410, .22, .05), (873, .10, .035)), .9, .10); W['!letgo'] = knock(((82, .5, .10), (240, .35, .06), (655, .16, .04)), .7, .16); return W
OWN = own(); FILES = {}
def wave(n):
    if n in OWN: return OWN[n]
    if n not in FILES: w = wavfile.read(os.path.join(G, 'export', 'sound', n.lstrip('!')+'.wav'))[1].astype(np.float32)/32768; FILES[n] = w if w.ndim == 2 else np.stack([w, w], 1)
    return FILES[n]
def loop(n, rate): w = wave(n); u = (np.cumsum(rate)+RNG.integers(len(w))) % (len(w)-1); i = u.astype(int); f = (u-i)[:, None]; return w[i]*(1-f)+w[i+1]*f
def duller(y, hz): n = len(y); q = np.fft.rfftfreq(n, 1/SR); return np.fft.irfft(np.fft.rfft(y, axis=0)*(1/(1+(q/hz)**2))[:, None], n, axis=0).astype(np.float32)
def echo(y, sec, part):
    """answer of the rock walls"""
    n = int(sec*SR); u = np.arange(n)/SR; h = RNG.normal(0, 1, (n, 2))*np.exp(-u*5/sec)[:, None]*(u > .06)[:, None]; m = len(y)+n; Y = np.fft.irfft(np.fft.rfft(y, m, axis=0)*np.fft.rfft(h, m, axis=0), m, axis=0)[:len(y)]; return y+duller(Y, 1400)*part*np.sqrt((y**2).mean()/max(1e-12, (Y**2).mean()))
ENGINE = 'engine_in burner_in engine_out burner_out whine_out !burner_light'.split(); ALL = False
CAMS = 'track stand mount tanker orbit watch shoulder boomer inside outside eye'.split()
def scene(name, script=None):
    D = os.path.join(G, 'Saved', 'Test', name); script = script or next(p for p in (os.path.join(os.path.dirname(G), 'build', name+'.txt'), os.path.join(G, 'test', name+'.txt')) if os.path.exists(p)); S = [l.split('#')[0].split() for l in open(script, encoding='utf-8')]; S = [(float(l[0]), l[1], l[2:]) for l in S if len(l) > 1]
    rows = list(csv.reader(open(os.path.join(D, 'sound.csv')))); T = []; [T.append(float(q[0])) for q in rows if not T or float(q[0]) > T[-1]+1e-6]; T = np.array(T); log = list(csv.DictReader(open(os.path.join(D, 'log.csv')))); col = lambda k: np.array([float(q[k]) for q in log]); lt = col('t'); X = np.stack([col(k) for k in 'xyz'], 1); K = np.stack([col('tank_'+k) for k in 'xyz'], 1); boom = col('boom'); v = col('speed')
    L = {}; [L.setdefault(q[1], []).append((float(q[0]), float(q[2]), float(q[3]) if len(q) > 3 else 1.)) for q in rows if not q[1].startswith('!')]; L = {k: np.array(q) for k, q in L.items() if ALL or k in ENGINE}; E = [(float(q[0]), q[1], float(q[2])) for q in rows if q[1].startswith('!')]
    E += [(lt[i], n, 1.) for n, a, b in (('!contact', 2, 3), ('!letgo', 3, 4)) for i in np.where((boom[1:] == b) & (boom[:-1] == a))[0]+1]; E = [q for q in E if ALL or q[1] in ENGINE]; valley = ALL and any(c == 'auto' for _, c, _ in S); out = np.zeros((int(len(T)/FPS*SR)+SR, 2), np.float32)
    cam = [q for q in S if q[1] in CAMS]; cuts = [0]+[i for i in range(1, len(T)) if any(T[i-1]+1e-6 < q[0] <= T[i]+1e-6 for q in cam) or T[i]-T[i-1] > .05]+[len(T)]
    for a, b in zip(cuts[:-1], cuts[1:]):
        if b-a < 3: continue
        what, V = [(q[1], q[2]) for q in cam if q[0] <= T[a]+1e-6][-1]; m = round((b-a)/FPS*SR); at = round(a/FPS*SR); ts = np.interp(np.arange(m)/SR*FPS, np.arange(b-a), T[a:b]); step = np.gradient(ts)*SR; te = ts; y = np.zeros((m, 2), np.float32); jet = own_ = 1.; add = []; I = lambda A: np.stack([np.interp(te, lt, A[:, i]) for i in range(3)], 1)
        if what in ('track', 'stand'):
            c = np.array([float(q) for q in V[:3]]); d = np.linalg.norm(X-c, axis=1); near = (lt > T[a]-4) & (lt < T[b-1]+1); order = lt[near]+d[near]/C; te = np.interp(ts, np.maximum.accumulate(order), lt[near]); r = np.interp(te, lt, d); jet = (26/np.maximum(r, 13))**.9; add = [('tear', 1.5*np.minimum(1, (16/np.maximum(r, 12))**2)*np.interp(te, lt, v)/250, 1.), ('field', np.full(m, .10), 1.)]; step = np.clip(np.gradient(te)*SR, .05, 4.)
        elif what in ('tanker', 'orbit', 'watch', 'shoulder', 'boomer'):
            far = 14.
            if what in ('tanker', 'watch'): far = max(8., math.hypot(float(V[0]), float(V[1])))
            if what == 'orbit': far = float(V[2])
            inside = what in ('shoulder', 'boomer'); hd = np.radians(np.interp(ts, lt, np.unwrap(np.radians(col('tank_heading'))))*180/np.pi); f = np.stack([-np.sin(hd), np.cos(hd), 0*hd], 1); R = np.stack([np.cos(hd), np.sin(hd), 0*hd], 1); P = [0, -13, -1.8] if inside or what == 'orbit' else [float(q) for q in V[:3]]; r = np.linalg.norm(I(X)-I(K)-R*P[0]-f*P[1]-np.array((0, 0, P[2])), axis=1); r = np.full(m, far) if what == 'orbit' else r
            jet = .10 if inside else (13/np.maximum(r, 8))**.8; add = [('pod', np.full(m, .95), 1.)] if inside else [('tanker', np.full(m, 1.5*(15/max(far, 12))**.7), 1.), ('rush', np.full(m, .35), 1.)]
        elif what == 'mount': jet = .8; add = [('rush', .9*np.minimum(1.2, np.interp(ts, lt, v)/230)**1.5, .8+.4*np.interp(ts, lt, v)/250)]
        elif what == 'outside': add = [('rush', .35*np.minimum(1.2, np.interp(ts, lt, v)/230)**1.5, 1.)]
        if not ALL: add = []
        slow = np.maximum(step, .02)**(1. if what in ('track', 'stand') else .65)
        for n, q in L.items():
            k = np.interp(te, q[:, 0], q[:, 1], left=q[0, 1] if q[0, 0] < T[a]+.05 else 0, right=0); seen = np.searchsorted(q[:, 0], te); seen = np.minimum(np.abs(te-q[np.minimum(seen, len(q)-1), 0]), np.abs(te-q[np.maximum(seen-1, 0), 0])) < (.05 if what not in ('track', 'stand') else 9); k = k*seen
            if what in ('track', 'stand') and n.endswith('_in'): continue
            if k.max() > 1e-3: y += loop(n, np.interp(te, q[:, 0], q[:, 2])*slow)*(k*jet)[:, None]
        if what in ('shoulder', 'boomer'): y = duller(y, 350)
        for n, g, p in add: y += loop(n, p*np.minimum(1, slow))*np.asarray(g)[:, None]
        for t, n, g in E:
            if te[0]-.02 <= t < te[-1]:
                i = int(np.searchsorted(te, t)); w = wave(n); u = np.arange(int(len(w)/max(.45, float(slow[min(i, m-1)])))-2)*max(.45, float(slow[min(i, m-1)])); w = w[u.astype(int)]; k = min(len(w), m-i); g = g*(1. if not np.ndim(jet) else float(jet[min(i, m-1)])); g = {'!contact': .9 if what in ('shoulder', 'boomer', 'inside') else .35, '!letgo': .8 if what in ('shoulder', 'boomer', 'inside') else .35}.get(n, g); y[i:i+k] += w[:k]*g
        if valley and what in ('track', 'outside', 'mount'): y = echo(y, 1.7, .35 if what == 'track' else .16)
        e = min(400, m//4); y[:e] *= np.linspace(0, 1, e)[:, None]; y[-e:] *= np.linspace(1, 0, e)[:, None]; out[at:at+m] += y[:len(out)-at]
    out = out[:round(len(T)/FPS*SR)]; env = np.sqrt(np.convolve((out**2).mean(1), np.ones(9600)/9600, 'same'))+1e-5; out = out*((env/np.percentile(env, 90))**-.28)[:, None]; out = np.tanh(out/np.percentile(np.abs(out), 99.8)*.95)*.80; p = os.path.join(D, 'sound.wav'); wavfile.write(p, SR, (out*32000).astype(np.int16)); print(f'{name}: {len(T)} pictures, {len(cuts)-1} shots, {len(out)/SR:.2f} s, loudest {20*np.log10(np.abs(out).max()):.1f} dB, usual {20*np.log10(np.sqrt((out**2).mean())):.1f} dB, single sounds: {", ".join(sorted({q[1][1:] for q in E if T[0] <= q[0] <= T[-1]}))}'); return p
if __name__ == '__main__': ALL = 'all' in sys.argv; [scene(n) for n in sys.argv[1:] if n != 'all']
