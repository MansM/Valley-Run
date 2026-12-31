"""Rough sound for the film, made from the flight itself: python sound.py geo.npz geo.json out.wav
Fly-bys: every sample is heard at the time it needs to travel from the jet to the camera, so pitch, delay and loudness follow from the real geometry (speed of sound 338 m/s).
Cockpit: engine through the airframe, cabin air, the g-suit filling, buffet with the g. No voice and no breathing: the owner had the pilot's sounds taken out on 31 December 2026."""
import sys, json, numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, lfilter
from scipy.io import wavfile
SR = 48000; C = 338.; rng = np.random.default_rng(11); G = np.load(sys.argv[1]); META = json.load(open(sys.argv[2])); SHOTS = META['shots']; db = lambda x: 10**(x/20.)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo/(SR/2), min(hi, SR*.49)/(SR/2)], 'band', output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f/(SR/2), 'low', output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f/(SR/2), 'high', output='sos'), x)
def shaped(n, pts, seed=None):
    """noise with a drawn spectrum: pts = [(Hz, dB), ...]; unit rms"""
    r = rng if seed is None else np.random.default_rng(seed); X = np.fft.rfft(r.normal(0, 1, n)); f = np.fft.rfftfreq(n, 1/SR); X *= db(np.interp(np.log10(np.maximum(f, 5)), np.log10([p[0] for p in pts]), [p[1] for p in pts])); x = np.fft.irfft(X, n); return x/x.std()
def slow(n, f, seed): k = max(8, int(n/SR*f*4)+4); return np.interp(np.arange(n), np.linspace(0, n, k), np.random.default_rng(seed).normal(0, 1, k))
ease = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))
# ------------------------------------------------------------------ what the engine gives off
N = int(12*SR); OFF = 6.                                            # source clock runs from -6 s to +6 s
roar = shaped(N, [(5, -40), (25, -14), (60, -4), (130, 0), (260, -2), (600, -8), (1500, -15), (4000, -24), (9000, -34), (20000, -50)], 1)
imp = np.zeros(N); k = rng.poisson(170*N/SR); imp[rng.integers(0, N, k)] = rng.lognormal(0, .75, k); t_ = np.arange(int(.012*SR))/SR; crack = fftconvolve(imp, np.exp(-t_/.0011)-.42*np.exp(-t_/.0032), 'full')[:N]; crack = hp(crack, 90); crack /= crack.std()      # afterburner crackle: sharp fronts, slow recoveries
roar = roar*(1+.16*slow(N, 9, 2)); aft = roar+.42*crack; aft = np.tanh(aft*.55+.10*(aft*.55)**2)/.55
DRY = .50                                                           # without afterburner: half as strong and no crackle (about 6 dB less)
tone = sum(a*np.sin(2*np.pi*np.cumsum(f*(1+.0022*slow(N, 14, 3+i)))/SR) for i, (f, a) in enumerate(((1180, .5), (1790, .8), (2950, .5), (3420, .25)))); fwd = .55*shaped(N, [(100, -30), (500, -8), (1400, 0), (3200, -3), (6000, -14), (12000, -50)], 5)+.35*tone; fwd = lp(fwd, 6000, 4)
VER = {'near': (lp(aft, 14000), fwd), 'mid': (lp(aft, 3200), lp(fwd, 3200)), 'far': (lp(aft, 900), lp(fwd, 1100))}
PLAIN = dict(near=lp(roar, 14000), mid=lp(roar, 3200), far=lp(roar, 900))
def pick(x, tau): i = (tau+OFF)*SR; i = np.clip(i, 0, N-2); j = i.astype(int); f = i-j; return x[j]*(1-f)+x[j+1]*f
D = lambda th: db(np.interp(th, [0, 40, 70, 90, 115, 140, 165, 180], [-25, -22, -15, -7, -1, 0, -3, -5]))     # jet noise points backwards
DF = lambda th: db(np.interp(th, [0, 40, 80, 110, 180], [-2, 0, -8, -24, -40]))                              # intake whine points forwards
def heard(nm, dur, rate=1., gain=1., early=0.):
    """the jet as this camera hears it, stereo. early: seconds cut from the travel time in the long-lens shots, so the roar lands before the cut"""
    n = int(dur*SR); t = np.arange(n)/SR+early; gt, J, Cm, Rt, Fw = (G[f'{nm}_{k}'] for k in 'tjcrf'); c = C*rate; tc = np.arange(0, dur+early+1/120, 1/240); cam = np.stack([np.interp(tc, gt, Cm[:, i]) for i in range(3)], 1); lo, hi = np.full(len(tc), gt[0]), tc.copy()
    pos = lambda q: np.stack([np.interp(q, gt, J[:, i]) for i in range(3)], 1)
    for _ in range(40): m = (lo+hi)/2; late = m+np.linalg.norm(cam-pos(m), axis=1)/c > tc; hi = np.where(late, m, hi); lo = np.where(late, lo, m)
    p = pos(lo); d = cam-p; r = np.linalg.norm(d, axis=1); fw = np.stack([np.interp(lo, gt, Fw[:, i]) for i in range(3)], 1); th = np.degrees(np.arccos(np.clip((d*fw).sum(1)/r/np.linalg.norm(fw, axis=1), -1, 1))); rt = np.stack([np.interp(tc, gt, Rt[:, i]) for i in range(3)], 1); pan = -(d*rt).sum(1)/r
    I = lambda a: np.interp(t, tc, a); tau, r_, th_, pan_ = I(lo)*rate, I(r), I(th), I(pan)*.8; lit = np.clip(np.interp(I(lo), gt, G[f'{nm}_b']), 0, 1)**.5; w1 = ease((r_-60)/240); w2 = ease((r_-350)/900); W = {'near': 1-w1, 'mid': w1*(1-w2), 'far': w1*w2}; x = 0
    for k, (a, b) in VER.items(): x = x+W[k]*((pick(a, tau)*lit+pick(PLAIN[k], tau)*(1-lit)*DRY)*D(th_)+.30*pick(b, tau)*DF(th_))
    x = x*(26/np.maximum(r_, 13.))**.92*gain
    # air torn open by the pass itself
    near = np.linalg.norm(np.stack([np.interp(t, gt, Cm[:, i]-J[:, i]) for i in range(3)], 1), axis=1); x = x+.55*bp(rng.normal(0, 1, n), 160, 2600)*np.clip((17/np.maximum(near, 9.))**2.2, 0, 1.4)*(nm not in ('03', '12', '01')); a = (pan_+1)*np.pi/4; return np.stack([x*np.cos(a), x*np.sin(a)], 1)*1.414
def valley_ir(seed=5, wet=.5, T=2.4):
    """echo of a rock-walled valley: separate returns from the walls, then a dark tail"""
    r = np.random.default_rng(seed); n = int(T*SR); h = np.zeros((n, 2)); env = np.exp(-np.arange(n)/SR/.62); 
    for ch in (0, 1):
        x = lp(r.normal(0, 1, n), 1500)*env*ease(np.arange(n)/SR/.35)*.018
        for q in r.uniform(.16, 1.5, 9): i = int(q*SR); L = int(.03*SR); x[i:i+L] += lp(r.normal(0, 1, L), 1900)*np.exp(-np.arange(L)/SR/.008)*.10*np.exp(-q/.8)*r.uniform(.5, 1.3)
        h[:, ch] = x
    return h*wet
IR = valley_ir()
def echo(x): return np.stack([fftconvolve(x[:, i], IR[:, i])[:len(x)+int(1.2*SR)] for i in (0, 1)], 1)
# ------------------------------------------------------------------ riding along
def series(nm, k, dur): t = np.arange(int(dur*SR))/SR; return np.interp(t, G[f'{nm}_t'], G[f'{nm}_{k}'])
def stereo(a, b, w=.6): m = (a+b)/2; return np.stack([m*(1-w)+a*w, m*(1-w)+b*w], 1)
def wind(n, seed, pts=((20, -16), (70, -4), (180, 0), (500, -4), (1400, -11), (4000, -22), (12000, -42))): return stereo(shaped(n, pts, seed), shaped(n, pts, seed+1), .7)*(1+.13*slow(n, 11, seed+2))[:, None]
def outside(nm, dur, t0, eng=.55, air=.8, crackle=0.):
    n = int(dur*SR); g = series(nm, 'n', dur); p = np.abs(series(nm, 'p', dur)); q = int((OFF+t0*.13 % 2)*SR) % (N-n-1); lit = np.clip(series(nm, 'b', dur), 0, 1)**.5; e = (lp(aft[q:q+n], 700)*eng+crackle*aft[q:q+n])*(DRY+(1-DRY)*lit); buf = 1+(.05+.035*np.clip(g-2, 0, 6)+.20*series(nm, 'u', dur))*slow(n, 26, int(t0*7)+3); return (wind(n, int(t0*10)+20)*air*(.8+.035*g+.0009*p)[:, None]*.35+e[:, None]*.5)*buf[:, None]
def cockpit(nm, dur, t0):
    n = int(dur*SR); g = series(nm, 'n', dur); p = series(nm, 'p', dur); ap = np.abs(p); q = int((OFF+t0*.17 % 2)*SR) % (N-n-1); lit = np.clip(series(nm, 'b', dur), 0, 1)**.5; rum = (lp(aft[q:q+n], 210)*.62+lp(roar[q:q+n], 95)*.35)*(.7+.3*lit)            # inside, the afterburner is more felt than heard
    hiss = stereo(shaped(n, [(100, -40), (500, -12), (1300, -3), (3000, 0), (6500, -7), (14000, -26)], int(t0*10)+60), shaped(n, [(100, -40), (500, -12), (1300, -3), (3000, 0), (6500, -7), (14000, -26)], int(t0*10)+61), .5); air = wind(n, int(t0*10)+70, ((25, -20), (90, -3), (220, 0), (600, -8), (1500, -20), (6000, -44)))
    b = 1+(.04+.055*np.clip(g-2.2, 0, 6)+.35*series(nm, 'u', dur))*slow(n, 23, int(t0*7)+9); x = rum[:, None]*b[:, None]*.44+hiss*.040+air*(.075+.012*np.clip(g-1, 0, 8)+.00022*ap)[:, None]*b[:, None]
    kn = np.maximum(np.gradient(g, 1/SR), 0); suit = bp(rng.normal(0, 1, n), 900, 5200)*np.clip(lp(kn, 6)/14, 0, 1)*.13; x += suit[:, None]                                                      # the g-suit filling
    ev = np.zeros(n); r_ = np.random.default_rng(int(t0*10)+5); hits = r_.poisson(9*dur); i = r_.integers(0, n, hits); ev[i] = r_.uniform(.2, 1, hits)*np.clip(g[i]-4, 0, 4)/4; k = np.arange(int(.03*SR))/SR; x += (bp(fftconvolve(ev, np.exp(-k/.004)*np.sin(2*np.pi*310*k))[:n], 150, 2600)*.05)[:, None]     # loose things rattling under load
    jerk = np.abs(np.gradient(p, 1/SR)); x += (lp(roar[:n], 60)*np.clip(lp(jerk, 5)/2600, 0, 1)*.35)[:, None]; return x                   # thump of the roll starting and stopping
# ------------------------------------------------------------------ water and bridge
def river(dur, seed, g=1.): n = int(dur*SR); a = shaped(n, [(60, -30), (250, -10), (600, -2), (1300, 0), (3500, -7), (9000, -18), (18000, -34)], seed); b = shaped(n, [(60, -30), (250, -10), (600, -2), (1300, 0), (3500, -7), (9000, -18), (18000, -34)], seed+1); m = 1+.35*np.stack([slow(n, 7, seed+2), slow(n, 7, seed+3)], 1); return np.stack([a, b], 1)*m*.05*g
def whump(d=.34, seed=1, f=62): n = int(d*SR); t = np.arange(n)/SR; x = np.sin(2*np.pi*(f*t-28*t*t))*np.exp(-t/.075)*ease(t/.008); return x*.9+bp(np.random.default_rng(seed).normal(0, 1, n), 180, 2200)*np.exp(-t/.055)*ease(t/.012)*.55
def click(seed=1, f=230, d=.09): n = int(d*SR); t = np.arange(n)/SR; r = np.random.default_rng(seed).normal(0, 1, n); return (bp(r, 1100, 5200)*np.exp(-t/.006)*1.1+np.sin(2*np.pi*f*t)*np.exp(-t/.016)*.8)*ease(t/.0008)
def light():
    """the afterburner lights: a thump, then the roar comes up"""
    n = int(1.3*SR); t = np.arange(n)/SR; r = np.random.default_rng(41).normal(0, 1, n); return np.sin(2*np.pi*(44*t-9*t*t))*np.exp(-t/.16)*ease(t/.012)*1.1+lp(r, 260)*np.exp(-t/.34)*ease(t/.03)*2.2+bp(r, 260, 2600)*np.exp(-t/.10)*ease(t/.015)*.55
def first(x, t0=0.): i = np.where(x)[0]; return i[0]/SR if len(i) else None
# ------------------------------------------------------------------ every shot, cut with the picture
TAIL = .02; total = sum(d for _, d in SHOTS); mix = np.zeros((int((total+2)*SR), 2)); stems = {k: np.zeros_like(mix) for k in ('jet', 'cockpit', 'valley')}; t0 = 0.
INSIDE = ('04a', '04', '05', '09', '13', '17')                                              # shots in the cockpit
def add(stem, x, at, d=None, fi=.008, fo=.02):
    n = len(x); x = x*np.minimum(ease(np.arange(n)/SR/fi), ease((n-np.arange(n))/SR/fo))[:, None]; i = int(at*SR); m = min(n, len(mix)-i); stems[stem][i:i+m] += x[:m]
for nm, d in SHOTS:
    L = d+TAIL
    if nm in ('01', '02', '03', '06', '08', '11', '12', '15', '16', '19'):
        g = {'01': .75, '02': 1.25, '03': .62, '06': 1.15, '08': 2.6, '11': 1.5, '12': .62, '15': 2.2, '16': 1.25, '19': 1.35}[nm]; x = heard(nm, L, .4 if nm == '16' else 1., g, {'08': .42, '11': .22, '15': .22}.get(nm, 0.)); add('jet', x, t0); e = echo(x)*(.9 if nm in ('02', '06', '08', '11', '15', '16', '19') else .45); add('valley', e, t0, fo=.9)
        if nm in ('03', '12', '01'): add('jet', wind(int(L*SR), int(t0*10)+200)*.055, t0)
        if nm in ('02', '06', '08', '11', '15', '16'): add('valley', river(L, int(t0*10)+300, 2.4 if nm == '02' else 1.9), t0)
        if nm == '16': add('jet', np.stack([whump(.9, 4, 34)]*2, 1)*.8, t0+.44)
        if nm == '15': add('jet', np.stack([whump(.4, 5)]*2, 1)*.35, t0+.80)
    elif nm in INSIDE:
        add('cockpit', cockpit(nm, L, t0), t0)
        if nm == '04a':                                                                                            # the grip against the step, and down behind it
            h, tp = series(nm, 'h', L), series(nm, 'i', L); a, b = first(h >= .7695), first((h > .7851) & (tp < .5)); [add('cockpit', np.stack([click(31+k, f_)]*2, 1)*g_, t0+q) for k, (q, f_, g_) in enumerate(((a, 250, 1.5), (b, 190, 2.6))) if q is not None]
        if nm == '13': add('cockpit', np.stack([whump(.30, 6)]*2, 1)*.30, t0+1.86)
        if nm == '17': [add('cockpit', np.stack([whump(.28, 7+k)*a, whump(.28, 9+k)*b], 1)*.55, t0+u) for k, (u, a, b) in enumerate(((.265, 1, .5), (.315, .5, 1)))]
    else:
        add('jet', outside(nm, L, t0, *{'04b': (.95, .80, .55), '07': (.55, .95, .0), '10': (.70, .95, .05), '14': (.9, .75, .62), '18': (.65, 1.0, .12)}[nm]), t0)
        if nm == '04b': q = first(series(nm, 'b', L) > .02); add('jet', np.stack([light()]*2, 1)*1.05, t0+q+.05, fo=.2)
        if nm == '18':                                                                                             # water tearing up behind the low pass
            n = int(L*SR); t = np.arange(n)/SR; w = np.interp(t, [0, .5, 1., 1.5, 2.1, 2.5], [0, .25, 1, 1, .35, .15]); x = stereo(shaped(n, [(80, -20), (400, -6), (1500, 0), (5000, -2), (12000, -10)], 900), shaped(n, [(80, -20), (400, -6), (1500, 0), (5000, -2), (12000, -10)], 901), .8)*(w*(1+.4*slow(n, 18, 902)))[:, None]*.085; add('valley', x, t0)
    t0 += d
LEV = dict(jet=.62, cockpit=.27, valley=.70); mix = sum(stems[k]*LEV[k] for k in stems); n = int(total*SR); end = np.ones(len(mix)); end[:int(.12*SR)] = ease(np.arange(int(.12*SR))/(.12*SR)); q = int(1.1*SR); end[n-q:n] = 1-ease(np.arange(q)/q); end[n:] = 0; mix = (mix*end[:, None])[:n]
def limit(x, ceil=.84, look=.004, rel=.12):
    """look-ahead limiter"""
    p = np.abs(x).max(1); from_ = np.maximum(p/ceil, 1.); k = int(look*SR); from scipy.ndimage import maximum_filter1d; g = maximum_filter1d(from_, 2*k+1); a = np.exp(-1/(rel*SR)); y = np.empty_like(g); c = 1.
    for i, v in enumerate(g): c = v if v > c else a*c+(1-a)*v; y[i] = c
    w = np.hanning(k); y = np.convolve(np.pad(y, k, 'edge'), w/w.sum(), 'same')[k:-k]; return x/np.maximum(y, from_*.999)[:, None]
gain = float(sys.argv[4]) if len(sys.argv) > 4 else 1.; out = limit(hp(mix.T, 24).T*gain); wavfile.write(sys.argv[3], SR, (np.clip(out, -1, 1)*32767).astype(np.int16)); np.savez_compressed(sys.argv[3][:-4]+' stems.npz', **{k: (v[:n:16]*LEV[k]).astype('f') for k, v in stems.items()}); print('length', n/SR, 'peak', np.abs(out).max(), 'rms', out.std())
