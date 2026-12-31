"""Rough sound for the film, made from the flight itself: python sound.py geo.npz geo.json out.wav
Fly-bys: every sample is heard at the time it needs to travel from the jet to the camera, so pitch, delay and loudness follow from the real geometry (speed of sound 338 m/s).
Cockpit: engine through the airframe, cabin air, the g-suit filling, buffet with the g. No voice and no breathing: the owner had the pilot's sounds taken out on 31 December 2026."""
import os, sys, json, numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, lfilter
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
    near = np.linalg.norm(np.stack([np.interp(t, gt, Cm[:, i]-J[:, i]) for i in range(3)], 1), axis=1); look = np.stack([np.interp(tc, gt, G[f'{nm}_w'][:, i]) for i in range(3)], 1); side, ahead = -(d*rt).sum(1)/r, -(d*look).sum(1)/r; x = x+.55*bp(rng.normal(0, 1, n), 160, 2600)*np.clip((17/np.maximum(near, 9.))**2.2, 0, 1.4)*(nm not in ('03', '12', '01')); a = (pan_+1)*np.pi/4; return np.stack([x*np.cos(a), x*np.sin(a)], 1)*1.414, place(x, np.degrees(np.arctan2(I(side), I(ahead))), 1-np.hypot(I(side), I(ahead)))*1.2
SPEAK = np.array([-250, -110, -30, 0, 30, 110, 250.]); CHAN = (5, 4, 0, 2, 1, 5, 4)                                   # angles of the five speakers, + = right, and their channels, once round
def place(sig, az, high=0.):
    """one sound -> 5.1: from the direction az (degrees, 0 = where the camera looks), all round if it is high above"""
    n = len(sig); az = np.broadcast_to(az, n); hi = np.broadcast_to(high, n); y = np.zeros((n, 6)); i = np.clip(np.searchsorted(SPEAK, az, 'right')-1, 0, 5); f = np.clip((az-SPEAK[i])/(SPEAK[i+1]-SPEAK[i]), 0, 1); ch = np.array(CHAN)
    for k in range(6): m = i == k; y[m, CHAN[k]] += np.cos(f[m]*np.pi/2); y[m, CHAN[k+1]] += np.sin(f[m]*np.pi/2)
    y = y*(1-hi)[:, None]+.45*hi[:, None]*(1, 1, 1, 0, 1, 1); y *= sig[:, None]; y[:, 3] = lp(sig, 85, 4)*.40; return y
def valley_ir(seed=5, wet=.5, T=2.4):
    """echo of a rock-walled valley: separate returns from the walls, then a dark tail"""
    r = np.random.default_rng(seed); n = int(T*SR); h = np.zeros((n, 2)); env = np.exp(-np.arange(n)/SR/.62); 
    for ch in (0, 1):
        x = lp(r.normal(0, 1, n), 1500)*env*ease(np.arange(n)/SR/.35)*.018
        for q in r.uniform(.16, 1.5, 9): i = int(q*SR); L = int(.03*SR); x[i:i+L] += lp(r.normal(0, 1, L), 1900)*np.exp(-np.arange(L)/SR/.008)*.10*np.exp(-q/.8)*r.uniform(.5, 1.3)
        h[:, ch] = x
    return h*wet
IR, IR2 = valley_ir(), valley_ir(6)
def echo(x, IR=IR): return np.stack([fftconvolve(x[:, i], IR[:, i])[:len(x)+int(1.2*SR)] for i in (0, 1)], 1)
def round_(front, back, c=.25): y = np.zeros((len(front), 6)); y[:, :2] = front; y[:, 4:] = back; y[:, 2] = c*front.sum(1); return y          # two pairs that belong to one space
# ------------------------------------------------------------------ riding along
def series(nm, k, dur): t = np.arange(int(dur*SR))/SR; return np.interp(t, G[f'{nm}_t'], G[f'{nm}_{k}'])
def stereo(a, b, w=.6): m = (a+b)/2; return np.stack([m*(1-w)+a*w, m*(1-w)+b*w], 1)
def wind(n, seed, pts=((20, -16), (70, -4), (180, 0), (500, -4), (1400, -11), (4000, -22), (12000, -42))): return stereo(shaped(n, pts, seed), shaped(n, pts, seed+1), .7)*(1+.13*slow(n, 11, seed+2))[:, None]
def nozzle(nm, dur):
    """in which direction the camera sees the nozzle, degrees, + = right"""
    gt = G[f'{nm}_t']; f = G[f'{nm}_f']; q = G[f'{nm}_j']-f/np.linalg.norm(f, axis=1)[:, None]*7.5-G[f'{nm}_c']; a = np.degrees(np.unwrap(np.arctan2((q*G[f'{nm}_r']).sum(1), (q*G[f'{nm}_w']).sum(1)))[gt >= 0]); return (np.interp(np.arange(int(dur*SR))/SR, gt[gt >= 0], a)+180) % 360-180
def outside(nm, dur, t0, eng=.55, air=.8, crackle=0.):
    """camera fixed to the jet -> stereo, 5.1"""
    n = int(dur*SR); g = series(nm, 'n', dur); p = np.abs(series(nm, 'p', dur)); q = int((OFF+t0*.13 % 2)*SR) % (N-n-1); lit = np.clip(series(nm, 'b', dur), 0, 1)**.5; e = (lp(aft[q:q+n], 700)*eng+crackle*aft[q:q+n])*(DRY+(1-DRY)*lit); buf = 1+(.05+.035*np.clip(g-2, 0, 6)+.20*series(nm, 'u', dur))*slow(n, 26, int(t0*7)+3); w = [wind(n, int(t0*10)+s)*air*(.8+.035*g+.0009*p)[:, None]*.35 for s in (20, 520)]; return (w[0]+e[:, None]*.5)*buf[:, None], (round_(w[0]*.8, w[1]*.7, .15)+place(e*.72, nozzle(nm, dur)))*buf[:, None]
# ------------------------------------------------------------------ in the cockpit, in 5.1: left, right, centre, deep bass, left behind, right behind
# MEASURED in an F-16A in flight, cabin air on normal: dB in each third of an octave from 50 Hz to 10 kHz. S. James (QinetiQ), Defining the Cockpit Noise Hazard, NATO RTO-EN-HFM-111, 2004, chapter 5, figure 3, read off the graph. The same report: the noise is random,
# comes from the air round the canopy and from the vents; the first grows with the dynamic pressure and in manoeuvres, the second stays the same; 115 to 120 dB are not unusual at 420 to 480 knots below 250 feet. The film flies at 486 knots
F16 = (80, 86, 87, 91, 94, 94, 97, 100, 96, 96, 101, 100, 100, 100, 98, 97, 94, 87, 85, 85, 86, 85, 84, 85); THIRD = 1000*2**((np.arange(24)-13)/3)
CANOPY = [(20, 50-10*np.log10(20)-80)]+[(f, l-10*np.log10(f)-80) for f, l in zip(THIRD, F16)]+[(16000, 78-10*np.log10(16000)-80)]
VENTS = ((100, -42), (350, -18), (800, -6), (1700, 0), (3000, -2), (5000, -8), (9000, -20), (16000, -36))          # what they add when they blow harder: the high part (the graph for full defogging rises up to 6 kHz)
def cabin(nm, dur, t0):
    n = int(dur*SR); k0 = int(t0*10); g, p, u, v, rpm = (series(nm, k, dur) for k in 'npuvm'); lit = np.clip(series(nm, 'b', dur), 0, 1)**.5; q = int((OFF+t0*.17 % 2)*SR) % (N-n-1); x = np.zeros((n, 6)); t = np.arange(n)/SR; hard = ease((g-2.5)/4.5); rng.normal(0, 1, n)          # the last one keeps the random numbers of the later shots as they were
    many = lambda pts, seed: np.stack([shaped(n, pts, seed+i) for i in range(5)], 1)                                       # five that have nothing in common: the sound is all round
    # 1 air over the canopy: grows with the speed, tears when the jet pulls, leans to one side while it rolls
    air = many(CANOPY, k0+700)*(v/250)[:, None]**2.5*(1+.65*hard)[:, None]*np.stack([1+(.08+.17*hard)*slow(n, 11, k0+710+i) for i in range(5)], 1); lean = np.clip(p/400, -.3, .3); air *= np.stack([1-lean, 1+lean, np.ones(n), 1-lean, 1+lean], 1)*(1., 1., .62, .92, .92)
    # 2 cabin air out of the vents, mostly from the front
    vents = many(VENTS, k0+730)*(.95, .95, .80, .38, .38)*np.stack([1+.03*slow(n, 5, k0+740+i) for i in range(5)], 1)
    # 3 engine, from behind and through the seat: rumble, the hum of its two shafts (about 170 and 230 turns a second), a thin whine; they follow the engine speed, and the afterburner pushes from below
    f1, f2 = 173*rpm/100, 233*rpm/100; ph = lambda f, s: 2*np.pi*np.cumsum(f*(1+.0018*slow(n, 6, s)))/SR; hum = sum(a*np.sin(ph(f, k0+750+i)) for i, (f, a) in enumerate(((f1, .50), (f2, .42), (2*f1, .26), (2*f2, .20), (3*f1, .12)))); whine = sum(a*np.sin(ph(f*rpm/97, k0+760+i)) for i, (f, a) in enumerate(((1180, .5), (1790, .6), (2360, .25))))*(1+.10*slow(n, 7, k0+765))
    rum = lp(aft[q:q+n], 320)*(.55+.45*lit)+.7*lp(roar[q:q+n], 110)*(.6+.6*lit); mid = bp(aft[q:q+n], 260, 1100)*(.35+.65*lit); back = 1.05*rum+.42*mid+.20*hum+.055*whine; late = lambda y, ms: np.r_[np.zeros(int(ms*48)), y[:n-int(ms*48)]]; eng = np.stack([.50*late(back, 7), .50*late(back, 9), .30*late(back, 8), back, late(back, 3.1)], 1)
    # 4 shaking in hard turns: the whole jet shudders 7 to 9 times a second, and loose things rattle, here and there
    shud = np.clip(slow(n, 8.2, k0+770)*.6+.8*np.sin(2*np.pi*7.6*t+2.2*slow(n, 2, k0+771)), 0, None)*(3.2*u+.12*hard); shake = bp(np.random.default_rng(k0+772).normal(0, 1, n), 28, 130)*9*shud; grit = bp(np.random.default_rng(k0+773).normal(0, 1, n), 180, 900)*2.4*shud; quake = shake+grit; r = np.random.default_rng(k0+774); rat = np.zeros((n, 5)); kk = np.arange(int(.05*SR))/SR
    for i in r.integers(0, n, r.poisson(26*dur)):
        pw = shud[i]*r.uniform(.3, 1); f = r.uniform(380, 1700); h = np.exp(-kk/r.uniform(.004, .011))*np.sin(2*np.pi*f*kk)*pw; m = min(len(h), n-i); rat[i:i+m, r.integers(0, 5)] += h[:m]*1.7
    # 5 knocks when a roll starts and stops: short and dry, like metal taking up the load
    jerk = np.abs(lp(np.gradient(p, 1/SR), 8)); knock = np.zeros((n, 5)); i = 0; hop = int(.05*SR)
    for a in range(hop, n-hop, hop):
        if jerk[a] > 550 and jerk[a] >= jerk[max(0, a-3*hop):a+3*hop].max()*.999 and a-i > .18*SR or (i == 0 and jerk[a] > 550 and jerk[a] >= jerk[max(0, a-3*hop):a+3*hop].max()*.999):
            i = a; s = np.clip(jerk[a]/1800, .3, 1.); kn = whump(.26, int(a) % 97, 58)*1.5*s+np.r_[click(int(a) % 89, 190, .07)*.9*s, np.zeros(int(.26*SR)-int(.07*SR))]; m = min(len(kn), n-a); knock[a:a+m] += kn[:m, None]*((.9, .5, .6, .8, .5) if r.random() < .5 else (.5, .9, .6, .5, .8))
    five = .084*air+.012*vents+.165*eng+.23*quake[:, None]*(1, 1, .7, 1, 1)+.85*rat+.50*knock; x[:, [0, 1, 2, 4, 5]] = five; x[:, 3] = lp(.45*rum*(1+.6*lit)+.55*shake+knock.sum(1)*.5, 85, 4)*.36; return x
def fold(x): return np.stack([x[:, 0]+.707*x[:, 2]+.80*x[:, 4]+.45*x[:, 3], x[:, 1]+.707*x[:, 2]+.80*x[:, 5]+.45*x[:, 3]], 1)*.62          # 5.1 -> stereo
def past(sig, side, gain=1.):
    """something that flies past the canopy: from in front (0) to behind (1) on one side (-1 left, 1 right)"""
    n = len(sig); w = ease(np.arange(n)/SR/.10); y = np.zeros((n, 6)); f, b = (0, 4) if side < 0 else (1, 5); y[:, f] = sig*np.cos(w*np.pi/2); y[:, b] = sig*np.sin(w*np.pi/2); y[:, 2] = sig*.30*(1-w); y[:, 3] = lp(sig, 80, 4)*.9; return y*gain
# ------------------------------------------------------------------ water and bridge
def river(dur, seed, g=1.): n = int(dur*SR); a = shaped(n, [(60, -30), (250, -10), (600, -2), (1300, 0), (3500, -7), (9000, -18), (18000, -34)], seed); b = shaped(n, [(60, -30), (250, -10), (600, -2), (1300, 0), (3500, -7), (9000, -18), (18000, -34)], seed+1); m = 1+.35*np.stack([slow(n, 7, seed+2), slow(n, 7, seed+3)], 1); return np.stack([a, b], 1)*m*.05*g
def whump(d=.34, seed=1, f=62): n = int(d*SR); t = np.arange(n)/SR; x = np.sin(2*np.pi*(f*t-28*t*t))*np.exp(-t/.075)*ease(t/.008); return x*.9+bp(np.random.default_rng(seed).normal(0, 1, n), 180, 2200)*np.exp(-t/.055)*ease(t/.012)*.55
def click(seed=1, f=230, d=.09): n = int(d*SR); t = np.arange(n)/SR; r = np.random.default_rng(seed).normal(0, 1, n); return (bp(r, 1100, 5200)*np.exp(-t/.006)*1.1+np.sin(2*np.pi*f*t)*np.exp(-t/.016)*.8)*ease(t/.0008)
def light():
    """the afterburner lights: a thump, then the roar comes up"""
    n = int(1.3*SR); t = np.arange(n)/SR; r = np.random.default_rng(41).normal(0, 1, n); return np.sin(2*np.pi*(44*t-9*t*t))*np.exp(-t/.16)*ease(t/.012)*1.1+lp(r, 260)*np.exp(-t/.34)*ease(t/.03)*2.2+bp(r, 260, 2600)*np.exp(-t/.10)*ease(t/.015)*.55
def first(x, t0=0.): i = np.where(x)[0]; return i[0]/SR if len(i) else None
# ------------------------------------------------------------------ every shot, cut with the picture
TAIL = .02; total = sum(d for _, d in SHOTS); LEV = dict(jet=.62, cockpit=1.42, valley=.70); mix = np.zeros((int((total+2)*SR), 2)); room = np.zeros((len(mix), 6)); stems = {k: np.zeros_like(mix) for k in ('jet', 'cockpit', 'valley')}; t0 = 0.
INSIDE = ('04a', '04', '05', '09', '13', '17')                                              # shots in the cockpit
def add(stem, x, at, six=None, fi=.008, fo=.02):
    """x goes into the stereo, six into the 5.1 sound; without six x also comes from both front speakers and the bass"""
    n = len(x); w = np.minimum(ease(np.arange(n)/SR/fi), ease((n-np.arange(n))/SR/fo))[:, None]; i = int(at*SR); m = min(n, len(mix)-i); stems[stem][i:i+m] += (x*w)[:m]
    if six is None: six = np.zeros((n, 6)); six[:, :2] = x; six[:, 3] = lp(x.mean(1), 85, 4)*.7
    room[i:i+m] += (six[:n]*w)[:m]*LEV[stem]
def both(stem, six, at, **k): add(stem, fold(six), at, six*.62, **k)          # five speakers together are louder than two
for nm, d in SHOTS:
    L = d+TAIL
    if nm in ('01', '02', '03', '06', '08', '11', '12', '15', '16', '19'):
        g = {'01': .75, '02': 1.25, '03': .62, '06': 1.15, '08': 2.6, '11': 1.5, '12': .62, '15': 2.2, '16': 1.25, '19': 1.35}[nm]; x, six = heard(nm, L, .4 if nm == '16' else 1., g, {'08': .42, '11': .22, '15': .22}.get(nm, 0.)); add('jet', x, t0, six); k = .9 if nm in ('02', '06', '08', '11', '15', '16', '19') else .45; e = echo(x)*k; e2 = echo(x, IR2)*k*1.1; inside = SHOTS[[q for q, _ in SHOTS].index(nm)+1][0] in INSIDE if nm != '19' else False; m = int((L+.12)*SR) if inside else len(e); add('valley', e[:m], t0, round_(e[:m]*.8, e2[:m], .15), fo=.12 if inside else .9)          # the rock walls answer from behind too; under the canopy one doesn't hear them any more
        if nm in ('03', '12', '01'): w = wind(int(L*SR), int(t0*10)+200)*.055; add('jet', w, t0, round_(w, wind(int(L*SR), int(t0*10)+600)*.050))
        if nm in ('02', '06', '08', '11', '15', '16'): w = river(L, int(t0*10)+300, 2.4 if nm == '02' else 1.9); add('valley', w, t0, round_(w, river(L, int(t0*10)+650, .9), .35))
        if nm == '16': add('jet', np.stack([whump(.9, 4, 34)]*2, 1)*.8, t0+.44)
        if nm == '15': add('jet', np.stack([whump(.4, 5)]*2, 1)*.35, t0+.80)
    elif nm in INSIDE:
        both('cockpit', cabin(nm, L, t0), t0)
        if nm == '04a':                                                                                            # the grip against the step, and down behind it
            h, tp = series(nm, 'h', L), series(nm, 'i', L); a, b = first(h >= .7695), first((h > .7851) & (tp < .5)); [both('cockpit', place(click(31+k, f_), -75.)*g_, t0+q) for k, (q, f_, g_) in enumerate(((a, 250, .40), (b, 190, .70))) if q is not None]          # on the left, where the hand is
        if nm == '13': both('cockpit', place(whump(.30, 6), 0.)*.16, t0+1.86)
        # 6 between the pylons: each throws the pressure wave of the jet back at the canopy, a blow that runs from front to back on its side; for a moment the rush of air comes back from the concrete as well
        if nm == '17': [both('cockpit', past(whump(.42, 7+k, 46)*1.15+.45*bp(np.random.default_rng(70+k).normal(0, 1, int(.42*SR)), 240, 3200)*np.exp(-((np.arange(int(.42*SR))/SR-.055)/.040)**2), side, .95), t0+u) for k, (u, side) in enumerate(((.255, -1), (.330, 1)))]
    else:
        x, six = outside(nm, L, t0, *{'04b': (.95, .80, .55), '07': (.55, .95, .0), '10': (.70, .95, .05), '14': (.9, .75, .62), '18': (.65, 1.0, .12)}[nm]); add('jet', x, t0, six)
        if nm == '04b': q = first(series(nm, 'b', L) > .02); x = light(); add('jet', np.stack([x]*2, 1)*1.05, t0+q+.05, place(x*1.5, nozzle(nm, len(x)/SR+.01)[:len(x)]), fo=.2)
        if nm == '18':                                                                                             # water tearing up behind the low pass
            n = int(L*SR); t = np.arange(n)/SR; w = np.interp(t, [0, .5, 1., 1.5, 2.1, 2.5], [0, .25, 1, 1, .35, .15]); x = stereo(shaped(n, [(80, -20), (400, -6), (1500, 0), (5000, -2), (12000, -10)], 900), shaped(n, [(80, -20), (400, -6), (1500, 0), (5000, -2), (12000, -10)], 901), .8)*(w*(1+.4*slow(n, 18, 902)))[:, None]*.085; add('valley', x, t0)
    t0 += d
mix = sum(stems[k]*LEV[k] for k in stems); n = int(total*SR); end = np.ones(len(mix)); end[:int(.12*SR)] = ease(np.arange(int(.12*SR))/(.12*SR)); q = int(1.1*SR); end[n-q:n] = 1-ease(np.arange(q)/q); end[n:] = 0; mix, room = ((q*end[:, None])[:n] for q in (mix, room))
def limit(x, ceil=.84, look=.004, rel=.12):
    """look-ahead limiter"""
    p = np.abs(x).max(1); from_ = np.maximum(p/ceil, 1.); k = int(look*SR); from scipy.ndimage import maximum_filter1d; g = maximum_filter1d(from_, 2*k+1); a = np.exp(-1/(rel*SR)); y = np.empty_like(g); c = 1.
    for i, v in enumerate(g): c = v if v > c else a*c+(1-a)*v; y[i] = c
    w = np.hanning(k); y = np.convolve(np.pad(y, k, 'edge'), w/w.sum(), 'same')[k:-k]; return x/np.maximum(y, from_*.999)[:, None]
def save(path, x):
    """16-bit WAV; six channels with the note which speaker is which: left, right, centre, bass, left behind, right behind"""
    import struct; d = (np.clip(x, -1, 1)*32767).astype('<i2'); c = d.shape[1]; f = struct.pack('<HHIIHH', 0xFFFE if c > 2 else 1, c, SR, SR*c*2, c*2, 16)
    if c > 2: f += struct.pack('<HHI', 22, 16, 0x3F)+bytes.fromhex('0100000000001000800000aa00389b71')
    with open(path, 'wb') as h: h.write(b'RIFF'+struct.pack('<I', 20+len(f)+d.nbytes)+b'WAVEfmt '+struct.pack('<I', len(f))+f+b'data'+struct.pack('<I', d.nbytes)+d.tobytes())
gain = float(sys.argv[4]) if len(sys.argv) > 4 else 1.
for path, x in ((sys.argv[3], mix), (sys.argv[3][:-4]+' 5.1.wav', room)): out = limit(hp(x.T, 24).T*gain); save(path, out); print(os.path.basename(path), 'length', n/SR, 'peak', round(float(np.abs(out).max()), 3), 'rms', round(float(out.std()), 4))
np.savez_compressed(sys.argv[3][:-4]+' stems.npz', **{k: (v[:n:16]*LEV[k]).astype('f') for k, v in stems.items()})
