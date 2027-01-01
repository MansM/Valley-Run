"""The sound mixer of the second film: 5.1 and stereo from what the game wrote down while it filmed.
  <venv python> game/sound/mixer.py mix <scene> [<scene> ...]                   Saved/Test/<scene>/ -> one 5.1 file per group (stems) and a table of what is heard
  <venv python> game/sound/mixer.py film "<result.mp4>" <scene> [<scene> ...]    mixes, joins the scenes, brings them to the loudness of the desk; first sound track stereo, second 5.1. Takes the pictures with vapour if there are any (--dry: without). --small: 1600 wide and few MB. --groups=engine,radio,air: only these, for a preview of one group; --burner=burner_real: the other afterburner; --picture=<film>: take the picture from that preview
How it works: scene.csv holds camera, jet and tanker for every picture. Every sound has a place on one of them. When and from where it arrives at the camera follows from that for every camera alike: delay, Doppler effect, distance, dullness of far sounds, direction. Slow motion sounds lower by itself. In the cockpit and in the compartment of the boom operator other sounds are heard than outside.
The desk is desk.json: groups on and off, levels, corrections for single shots, cues (radio, music). Channels of 5.1: left, right, centre, deep bass, left behind, right behind. No sounds of the pilot."""
import csv, json, math, os, re, subprocess, sys, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, resample_poly, fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); G = os.path.dirname(HERE); TEST = os.path.join(G, 'Saved', 'Test'); SR, FPS, STEP = 48000, 60, 240; CR = SR//STEP          # places are worked out 200 times a second
db = lambda x: 10**(x/20); DESK = json.load(open(os.path.join(HERE, 'desk.json'), encoding='utf-8')); GROUPS = list(DESK['groups'])
# ---- sounds
def shaped(sec, f, r): n = int(sec*SR); q = np.maximum(np.fft.rfftfreq(n, 1/SR), 1.); y = np.stack([np.fft.irfft(np.fft.rfft(r.normal(0, 1, n))*f(q), n) for _ in (0, 1)], 1); return (y/np.sqrt((y**2).mean())*.12).astype(np.float32)
band = lambda q, lo, hi, a=1., b=1.: 1/(1+(lo/q)**(4*a))/(1+(q/hi)**(2*b))
def even(x, hz=260., sec=.10, part=.75):
    """takes the pulsing out of the bass of a loop: deep noise swells and fades by itself, and next to a quiet jet that sounds like knocking (heard by the owner)"""
    q = np.fft.rfftfreq(len(x), 1/SR)[:, None]; F = np.fft.rfft(x, axis=0); cut = 1/(1+(q/hz)**8); low = np.fft.irfft(F*cut, len(x), axis=0); e = np.sqrt(np.maximum(np.fft.irfft(np.fft.rfft(low**2, axis=0)*np.exp(-(q*sec)**2), len(x), axis=0), 1e-12)); return (x-low+low*(np.sqrt((low**2).mean())/e)**part).astype(np.float32)
def own():
    """sounds without a file of their own (the others come from make_sound.py): loops of 8 s, and single ones with a !"""
    r = np.random.default_rng(7); t = np.arange(8*SR)/SR; tone = lambda hz, a: a*np.sin(2*np.pi*hz*t+.6*np.sin(2*np.pi*.25*t))[:, None]; S = lambda f: shaped(8, f, r)
    W = dict(tanker=even(S(lambda q: band(q, 60, 330, 1, .9)+.10*band(q, 700, 2600))), pod=even(S(lambda q: band(q, 45, 170, 1, 1.2)+.10*band(q, 250, 900, 1, 1.2))+tone(115, .014)), rush=S(lambda q: band(q, 110, 800, .8, 1.1)), tear=S(lambda q: band(q, 220, 1500, .7, 1.1)), field=S(lambda q: band(q, 150, 520, .6, .9)))
    # no knocks: contact and letting go of the boom, locks of the landing gear, brakes and tyres are left out. They were deep tones that die away and sounded like a drum; "thoombs which I don't get", "the tyres don't sound good either" (owner, 31 December 2026)
    def knock(parts, sec, hiss): n = int(sec*SR); u = np.arange(n)/SR; y = sum(a*np.sin(2*np.pi*f*u*(1-.10*u))*np.exp(-u/d) for f, a, d in parts)+hiss*r.normal(0, 1, n)*np.exp(-u/.03); return np.stack([y, np.roll(y, 23)], 1)
    W['!contact'] = knock(((58, .8, .16), (134, .45, .09), (410, .22, .05), (873, .10, .035)), .9, .10); W['!letgo'] = knock(((82, .5, .10), (240, .35, .06), (655, .16, .04)), .7, .16); return {k: w.astype(np.float32) for k, w in W.items()}
class Waves:
    """a sound in three steps of dullness, so that far places can lose their high notes smoothly"""
    CUT = (None, 1800., 420.)
    def __init__(s): s.own = own(); s.done = {}
    def raw(s, n):
        if n in s.own: return s.own[n]
        w = wavfile.read(n if os.path.sep in n or '/' in n else os.path.join(G, 'export', 'sound', n.lstrip('!')+'.wav')); x = w[1].astype(np.float32)/32768; x = resample_poly(x, SR, w[0], axis=0).astype(np.float32) if w[0] != SR else x; return x if x.ndim == 2 else np.stack([x, x], 1)
    def __call__(s, n):
        if n not in s.done:
            x = s.raw(n); loop = not n.startswith('!') and '/' not in n; q = np.fft.rfftfreq(len(x), 1/SR)
            cut = lambda c: x if c is None else (np.fft.irfft(np.fft.rfft(x, axis=0)/np.sqrt(1+(q/c)**4)[:, None], len(x), axis=0) if loop else sosfiltfilt(butter(1, c/(SR/2), output='sos'), x, axis=0)).astype(np.float32); s.done[n] = [cut(c) for c in s.CUT]
        return s.done[n]
WAVE = Waves()
def read(w, u, loop):
    """the sound at the places u (in samples)"""
    if loop: u = u % (len(w)-1); i = u.astype(np.int64); f = (u-i)[:, None].astype(np.float32); return w[i]*(1-f)+w[i+1]*f
    ok = (u >= 0) & (u < len(w)-2); i = np.where(ok, u, 0).astype(np.int64); f = (u-i)[:, None].astype(np.float32); return (w[i]*(1-f)+w[i+1]*f)*ok[:, None]
# ---- places on the jet, metres ahead of its centre of gravity (which lies 2.05 m behind the zero point of the model: CGY in game/test/gear.py)
LEFT_OUT = '!contact', '!letgo', '!gear_lock', '!brake_off', '!touch'          # see own()
CG = 2.05; NOZZLE, MOUTH, EYE, SLOT, WHEELS = -7.6+CG, 2.0+CG, 2.5+CG, -1.30+CG, -1.5+CG
# ---- directions
AZ = np.radians((-30, 30, 0, 0, -110, 110)); RING = [(4, 0), (0, 2), (2, 1), (1, 5), (5, 4)]          # neighbours round the room: left behind, left, centre, right, right behind
def pan(az):
    """direction (radians, right positive) -> strength of the six channels, equally loud all round. In front mostly left and right: the centre belongs to the voices"""
    az = (np.asarray(az, float)+np.pi) % (2*np.pi)-np.pi; g = np.zeros((len(az), 6))
    for a, b in RING:
        A, B = AZ[a], AZ[b]; w = (B-A) % (2*np.pi); t = ((az-A) % (2*np.pi))/w; k = t <= 1; g[k, a] = np.cos(t[k]*np.pi/2); g[k, b] = np.sin(t[k]*np.pi/2)
    c = g[:, 2]*.7; g[:, 0] = np.sqrt(g[:, 0]**2+c**2/2); g[:, 1] = np.sqrt(g[:, 1]**2+c**2/2); g[:, 2] *= math.sqrt(1-.49); return g
FOLD = np.array(((1, 0, .707, .30, .75, 0), (0, 1, .707, .30, 0, .75)))          # 5.1 -> stereo
# beds: sounds that are all round because one sits inside them: left, right, centre, deep, left behind, right behind
BED = dict(engine_in=(.42, .42, .15, .55, .62, .62), burner_in=(.30, .30, .10, .90, .72, .72), whine_out=(.35, .35, .1, 0, .5, .5), buffet=(.5, .5, .2, .9, .5, .5), wind_in=(.60, .60, .30, .05, .48, .48), vents=(.62, .62, .5, 0, .25, .25), water=(.55, .55, .1, 0, .4, .4), rush=(.6, .6, .15, .15, .5, .5), pod=(.5, .5, .2, .4, .55, .55), field=(.5, .5, 0, 0, .5, .5), roll=(.45, .45, .2, .8, .35, .35), hydraulics=(.35, .35, .2, .1, .4, .4))
# ---- what the game wrote down
class Scene:
    def __init__(s, name):
        s.name, s.dir = name, os.path.join(TEST, name); f = os.path.join(s.dir, 'scene.csv')
        if not os.path.exists(f): sys.exit(f'{name}: no scene.csv, film it again (python game/game.py test ...)')
        R = list(csv.reader(open(f))); H = R[0]; A = np.array(R[1:], float); A = A[np.r_[np.diff(A[:, 0]) > 1e-6, True]]; s.c = {k: A[:, i] for i, k in enumerate(H)}; v = lambda a, b, c: np.stack([s.c[k] for k in (a, b, c)], 1); s.t = s.c['t']
        s.cam, s.look, s.up, s.jet, s.nose, s.top, s.tank = v('cx', 'cy', 'cz'), v('fx', 'fy', 'fz'), v('ux', 'uy', 'uz'), v('jx', 'jy', 'jz'), v('nx', 'ny', 'nz'), v('jux', 'juy', 'juz'), v('kx', 'ky', 'kz')
        h = np.radians(s.c['kh']); s.ahead = np.stack([-np.sin(h), np.cos(h), 0*h], 1); s.film = np.flatnonzero(s.c['filmed'] > 0); s.right = np.cross(s.nose, s.top)
        # a jump of the jet (a new start) or of time parts the story: before it nothing can be heard from after it
        jump = np.r_[False, (np.linalg.norm(np.diff(s.jet, axis=0), axis=1) > 25)]; s.part = np.cumsum(jump); d = s.cam-s.jet; s.inside = (np.abs((d*s.right).sum(1)) < .55) & (np.abs((d*s.nose).sum(1)-EYE) < 1.5) & (np.abs((d*s.top).sum(1)-.75) < .75); k = s.cam-s.tank; s.pod = (np.linalg.norm(np.cross(k, s.ahead)[:, :2], axis=1) < 2.7) & (np.abs((k*s.ahead).sum(1)+13.2) < 1.2) & (np.abs(k[:, 2]+1.75) < .8) & ~s.inside
        # shots: the camera jumps, or pictures are missing between two filmed ones
        F = s.film; near = np.linalg.norm(np.diff(s.cam[F], axis=0)-np.diff(s.jet[F], axis=0), axis=1), np.linalg.norm(np.diff(s.cam[F], axis=0), axis=1), np.linalg.norm(np.diff(s.cam[F], axis=0)-np.diff(s.tank[F], axis=0), axis=1); turn = np.degrees(np.arccos(np.clip((s.look[F][1:]*s.look[F][:-1]).sum(1), -1, 1))); s.cuts = [0]+[i+1 for i in range(len(F)-1) if F[i+1]-F[i] > 1 or s.part[F[i+1]] != s.part[F[i]] or min(q[i] for q in near) > .9 or (turn[i] > 14 and min(q[i] for q in near) > .02)]+[len(F)]
        s.single = [(float(q[0]), q[1], float(q[2]), float(q[3]) if len(q) > 3 and q[3] else 1.) for q in csv.reader(open(os.path.join(s.dir, 'sound.csv'))) if q[1].startswith('!')] if os.path.exists(os.path.join(s.dir, 'sound.csv')) else []; b = s.c['burner']; up = s.t[np.flatnonzero((b[1:] > .02) & (b[:-1] <= .02))+1]; new = s.t[s.film[np.r_[True, np.diff(s.film) > 1]]]
        # films made before 31 December 2026, 17:30: what happened while the game did not film was written into the first picture after it. Four times the afterburner seemed to light at the start of a shot (heard by the owner as "thoombs"). It counts only if it really lights then
        s.single = [q for q in s.single if (np.abs(up-q[0]).min(initial=9) < .12 if q[1] == '!burner_light' else np.abs(new-q[0]).min(initial=9) > .02)]; b = s.c['boom']; s.single += [(s.t[i], n, 1., 1.) for n, x, y in (('!contact', 2, 3), ('!letgo', 3, 4)) for i in np.flatnonzero((b[1:] == y) & (b[:-1] == x))+1]; v = s.c['speed']; go = np.flatnonzero((v > 2) & (s.c['wow'] > .5)); go = np.flatnonzero(v[:go[0]] < .35)[-1:] if len(go) and v[0] < .35 else (); s.single += [(s.t[k], '!brake_off', 1., 1.) for k in go]          # it stands, though it trembles a little, and then it goes
    def shots(s): return [(n+1, s.film[a:b]) for n, (a, b) in enumerate(zip(s.cuts[:-1], s.cuts[1:])) if b-a >= 2]
class Shot:
    """one shot, cut into 200 steps a second: ts = time in the game at every step (slower in slow motion)"""
    def __init__(s, sc, n, F):
        # at(): a value of the pictures at every step. Behind the last picture it goes on as before: when it stood still there, the camera stopped for 17 ms while the jet flew on, so the jet seemed to race past at 250 m/s, and every shot with a flying camera ended with a thump of 8 to 12 dB (heard by the owner "directly at the start of the shot", 1 January 2027)
        s.sc, s.n, s.F = sc, n, F; s.len = round(len(F)/FPS*SR); s.k = np.arange(0, s.len+STEP, STEP)/SR*FPS; s.at = lambda A: (lambda B, over: np.stack([np.interp(s.k, np.arange(len(F)), B[:, i])+over*(B[-1, i]-B[-2, i]) for i in range(B.shape[1])], 1) if B.ndim == 2 else np.interp(s.k, np.arange(len(F)), B)+over*(B[-1]-B[-2]))(A[F], np.maximum(0, s.k-(len(F)-1))); d = np.median(np.diff(sc.t[F])); s.ts = np.interp(s.k, np.arange(len(F)), sc.t[F])+np.maximum(0, s.k-len(F)+1)*d
        s.cam, s.look, s.up = s.at(sc.cam), s.at(sc.look), s.at(sc.up); s.side = np.cross(s.look, s.up); s.speed = np.gradient(s.ts)*CR; m = F[len(F)//2]; s.kind = 'cockpit' if sc.inside[m] else 'pod' if sc.pod[m] else 'outside'; q = np.flatnonzero(sc.part == sc.part[m]); s.q = q; s.c0 = 340.3-.0041*max(0., float(sc.jet[m, 2])+600)
    def path(s, P, t):
        """a place that moves (P for every picture of the game) at the times t; before and after the story it flies straight on"""
        T = s.sc.t[s.q]; A = P[s.q]; out = np.stack([np.interp(t, T, A[:, i]) for i in range(3)], 1); k = min(6, len(T)-1); v0, v1 = (A[k]-A[0])/max(1e-6, T[k]-T[0]), (A[-1]-A[-1-k])/max(1e-6, T[-1]-T[-1-k]); return out+np.minimum(0, t-T[0])[:, None]*v0+np.maximum(0, t-T[-1])[:, None]*v1
    def heard(s, P):
        """when did what is heard now leave the source? -> that time, the way it came, the place then. Halving, because simple repetition does not end near the speed of sound"""
        a, b = s.ts-12, s.ts.copy()
        for _ in range(34): m = (a+b)/2; late = np.linalg.norm(s.path(P, m)-s.cam, axis=1) > s.c0*(s.ts-m); b = np.where(late, m, b); a = np.where(late, a, m)
        te = (a+b)/2; X = s.path(P, te); return te, np.linalg.norm(X-s.cam, axis=1), X
    def state(s, k, t): return np.interp(t, s.sc.t[s.q], s.sc.c[k][s.q])
    def angle(s, P):
        """direction in the picture: what is seen now counts, so that eye and ear agree"""
        d = s.path(P, s.ts)-s.cam; x, z = (d*s.side).sum(1), (d*s.look).sum(1); return np.unwrap(np.arctan2(x, z)), np.linalg.norm(d, axis=1)
up = lambda g, n: np.stack([np.interp(np.arange(n), np.arange(len(g))*STEP, g[:, i]) for i in range(g.shape[1])], 1).astype(np.float32) if g.ndim == 2 else np.interp(np.arange(n), np.arange(len(g))*STEP, g)
def dull(r, first=60., second=420.):
    """how much of each step of dullness at this distance"""
    a = np.clip((np.log(np.maximum(r, 1))-math.log(first))/(math.log(second)-math.log(first)), 0, 2); return np.stack([np.clip(1-a, 0, 1), np.clip(1-np.abs(a-1), 0, 1), np.clip(a-1, 0, 1)], 1)
def source(shot, name, gain, rate, az, r, wide=None, lfe=0., hall=None, soft=None):
    """a loop at a place: gain, rate, direction and distance for every step -> 5.1"""
    n = shot.len
    if np.max(gain) < 1e-4: return None
    w = WAVE(name); u = np.cumsum(up(rate, n))+np.random.default_rng(abs(hash_(shot.sc.name+name)+shot.n)).integers(len(w[0])); D = dull(r) if soft is None else np.tile(soft, (len(gain), 1)); x = sum(read(w[i], u, True)*up(D[:, i]*gain, n)[:, None] for i in range(3) if D[:, i].max() > 1e-3); wide = np.clip(26/np.maximum(r, 1), .06, .6) if wide is None else np.full(len(gain), wide); g = [up(pan(az+k*wide), n) for k in (-1, 1)]; y = x[:, :1]*g[0]+x[:, 1:]*g[1]
    if lfe: y[:, 3] += (x.sum(1)*.5*lfe)
    return y*.8
def bed(shot, name, gain, rate, soft=(1., 0., 0.)):
    n = shot.len
    if np.max(gain) < 1e-4: return None
    w = WAVE(name); u = np.cumsum(up(rate, n))+np.random.default_rng(abs(hash_(shot.sc.name+name)+shot.n)).integers(len(w[0])); g = up(gain, n)[:, None]; x = sum(read(w[i], u, True)*q for i, q in enumerate(soft) if q)*g; y = sum(read(w[i], u+len(w[0])//2, True)*q for i, q in enumerate(soft) if q)*g; b = np.array(BED[name], np.float32); return np.stack([x[:, 0]*b[0], x[:, 1]*b[1], x.mean(1)*b[2], x.mean(1)*b[3], y[:, 0]*b[4], y[:, 1]*b[5]], 1)
def hash_(t): h = 7; [h := (h*131+ord(c)) % 1000003 for c in t]; return h
fan = lambda pw: (.36+.64*np.maximum(pw, 0)**.6)/.6          # pitch of the whistle of the fan: .6 at idle (1,850 Hz) to 1.67 at full power (5,100 Hz), measured on real F-16s
bump = lambda x, m, w: np.exp(-((x-m)/w)**2)
BURNER = [DESK.get('burner', 'burner_out')]; ECHO = [DESK.get('echo', 0.)];          # echoes of the land, calculated in echo.py: 0 = none, 1 = as calculated
STILL = [DESK.get('steady bass', True)]          # hold() and the calm loops in steady flight
DEEP = .35          # slow motion makes sounds lower by the speed to this power. With 1 (physics) deep noise falls apart into single beats (owner: "thoombs")
def hold(out):
    """steady flight beside another aircraft: the bass of all layers together is held still. Noise below 260 Hz swells and drops by itself, and one hears single thumps (owner, three times: "thoombs" round the boom). Evening every layer by itself does not help, the sum swells again. So the sum is taken out, held still band by band, the same in both ears, and put back"""
    G = [g for g in ('engine', 'tanker', 'air') if np.ndim(out.get(g)) == 2]
    if not G: return out
    n = len(out[G[0]]); pad = SR//4; F = np.fft.rfftfreq(n+2*pad, 1/SR); X = {g: np.fft.rfft(np.pad(out[g], ((pad, pad), (0, 0)), mode='reflect'), axis=0) for g in G}; low = 1/(1+(F/230)**8); T = sum((X[g]@FOLD.T).mean(1) for g in G); new = np.zeros(n+2*pad); w = np.hanning(int(.05*SR)); w /= w.sum(); W = np.hanning(int(.9*SR)); W /= W.sum()
    sm = lambda y, q: np.sqrt(np.maximum(fftconvolve(np.pad(y**2, len(q)//2, mode='reflect'), q, 'same')[len(q)//2:len(q)//2+len(y)], 0)+1e-14)
    for lo, hi in ((20, 42), (42, 66), (66, 100), (100, 150), (150, 260)):
        m = 1/(1+(lo/np.maximum(F, 1))**12)/(1+(F/hi)**12); y = np.fft.irfft(T*low*m, n+2*pad); goal = sm(y, W)
        for _ in range(4): y = np.fft.irfft(np.fft.rfft(y*np.clip(goal/sm(y, w), .25, 4))*m, n+2*pad)
        new += y*goal.mean()/max(1e-9, sm(y, W).mean())
    for g in G: out[g] = np.fft.irfft(X[g]*(1-low)[:, None], n+2*pad, axis=0)[pad:-pad].astype(np.float32)
    out[G[0]] += (new[pad:-pad, None]*np.array((.7, .7, 0, 0, .4, .4))).astype(np.float32); return out
def mix_shot(shot, on):
    """all groups of one shot -> group: 5.1"""
    sc, S, K, slow = shot.sc, {g: [] for g in GROUPS}, shot.kind, shot.speed; deep = np.maximum(slow, .05)**DESK.get('slow motion', {}).get(re.sub('_sdr$', '', sc.name), DEEP); add = lambda g, y: y is not None and S[g].append(y); one = np.ones(len(shot.ts)); st = shot.state
    kt = st('speed', shot.ts)*1.943844; press = (st('speed', shot.ts)/250)**2*(1-2.2558e-5*np.maximum(0, st('jz', shot.ts)+600))**4.2559          # dynamic pressure, 1 = low through the valley
    hard = np.clip((np.abs(st('g', shot.ts))-2.5)/4.5, 0, 1); hard = hard*hard*(3-2*hard); al = np.where(st('wow', shot.ts) > .5, 0, st('alpha', shot.ts)); shake = np.clip((al-8.5)/6.5, 0, 1)*np.minimum(1, kt/233); drag = np.minimum(1, st('sbrake', shot.ts)/50+(st('gear_n', shot.ts)+st('gear_l', shot.ts))/4)
    if K == 'cockpit':
        pw, bn = np.clip(st('power', shot.ts)/50, 0, 1), st('burner', shot.ts); add('engine', bed(shot, 'engine_in', .30+.55*pw+.1*bn, (.72+.33*pw+.03*bn)*deep)); add('engine', bed(shot, 'burner_in', .85*np.sqrt(np.maximum(bn, 0)), (.96+.06*bn)*deep)); add('engine', bed(shot, 'whine_out', .13*(1-pw)**2*np.where(st('wow', shot.ts) > .5, np.clip(1.6-st('speed', shot.ts)/28, 0, 1), 0), fan(pw)*deep, (0., 1., 0.)))
        # the air grows with the dynamic pressure and in turns, the vents stay the same (NATO report, see make_sound.py); gear and air brakes rumble in the wind
        if on['air']: add('air', bed(shot, 'wind_in', .50*press**1.25*(1+.65*hard)+.13*drag*np.minimum(1, kt/280), (.92+.10*np.minimum(1.2, press))*deep)); add('air', bed(shot, 'vents', .055*one, one*deep)); add('air', bed(shot, 'buffet', .60*shake*np.minimum(1, press*1.6)+.30*drag*np.minimum(1, kt/300), (.9+.2*shake)*deep))
        if on['mechanics']: mv = one*np.max([(st(k, shot.ts) > .001) & (st(k, shot.ts) < .999) for k in ('gear_n', 'gear_l', 'gear_r')], 0); add('mechanics', bed(shot, 'hydraulics', .7*mv, deep))
    else:
        muffled = K == 'pod'; end = sc.jet+NOZZLE*sc.nose; mouth = sc.jet+MOUTH*sc.nose-.6*sc.top
        # a jet that passes: by the laws of nature its loud side is heard only after it has gone, often after the cut. In a film the swell belongs to the moment one sees it pass (owner: "sound seems to be missing"). 0..1: how close in the picture, times how fast it moves past the camera
        seen = shot.path(sc.jet, shot.ts)-shot.cam; rs = np.linalg.norm(seen, axis=1); passing = 0 if muffled else np.clip((95-rs)/75, 0, 1)**1.5*np.clip(np.linalg.norm(np.gradient(seen, axis=0)*CR, axis=1)/np.maximum(slow, .1)/40-.25, 0, 1)
        for P, name in ((end, 'engine_out'), (end, BURNER[0]), (end, 'thunder'), (mouth, 'whine_out')):
            te, r, X = shot.heard(P); to = (shot.cam-X)/r[:, None]; th = np.degrees(np.arccos(np.clip((to*shot.path(sc.nose, te)).sum(1), -1, 1))); pw, bn = np.clip(st('power', te)/50, 0, 1), np.maximum(st('burner', te), 0); az, _ = shot.angle(P); fall = (26/np.maximum(np.sqrt(r*np.minimum(r, rs)), 12))**.92          # loudness: between the distance at which the sound set out and the one in the picture, or a fast jet that comes near starts in silence; th: 0 = in front of the nose, 180 = straight behind; a jet is loudest at 130 to 150 degrees
            full = np.clip((pw-.55)/.38, 0, 1); sunk = (1-full*full*(3-2*full))*(1-np.minimum(1, bn*4))          # the whistle of the fan sinks into the roar at full power, long before the afterburner lights: a single real F-16 (YouTube kbUAPJOhXsg, 1.85 kHz): 17 dB above its surroundings at idle, gone after 4 s, afterburner after 11 s (the owner heard it go on in ours)
            roar = .34+.66*bump(th, 138, 48); ground = np.where(st('wow', te) > .5, np.clip(1.6-st('speed', te)/28, 0, 1), 0.); fly = 1-ground; g, p = {'thunder': ((.62+.25*pw+.35*bn)*fly*(.55+.45*bump(th, 140, 70))*(1+1.3*passing), .92+.10*pw+.04*bn), 'engine_out': ((.07+.77*pw**1.2)*roar*(1+fly*(-.35+.95*np.clip((70-r)/45, 0, 1)))+fly*passing*(.75+.65*pw)*(np.maximum(np.sqrt(r*np.minimum(r, rs)), 12)/np.maximum(rs, 12))**.92, .74+.30*pw), BURNER[0]: (bn**.6*(.30+.70*bump(th, 142, 50)), .96+.05*bn), 'whine_out': ((.55+.25*pw)*(.30*(1-pw)+.05+.75*(1-.55*pw)*bump(th, 0, 52))*ground*sunk*.5, fan(pw))}[name]; g = g*(1-.75*np.minimum(1, bn*1.5)) if name == 'engine_out' and BURNER[0] != 'burner_out' else g; quiet = (1-np.minimum(1, bn*4))*(1-np.minimum(1, passing*3))*fly*(1-np.clip((pw-.72)/.2, 0, 1)) if STILL[0] and name in ('engine_out', 'thunder') else 0*pw          # steady flight beside the camera: bass that is held still (see make_sound.py)
            for nm, share in ((name, np.sqrt(1-quiet)), ({'engine_out': 'engine_calm', 'thunder': 'thunder_calm'}.get(name), np.sqrt(quiet))):
                if nm and share.max() > .02: add('engine', source(shot, nm, g*share*fall*(.12 if muffled else 1), p*np.clip(np.gradient(te)*CR*deep/np.maximum(slow, .05), .02, 5), az, r, lfe=0 if name == 'whine_out' or muffled else .9 if name == 'thunder' else .55, soft=(0, .25, .75) if muffled else None))
            if name == 'engine_out' and on['movement'] and not muffled: near = shot.path(sc.jet, shot.ts)-shot.cam; add('movement', source(shot, 'tear', 2.1*np.minimum(1, (16/np.maximum(np.linalg.norm(near, axis=1), 12))**2)*np.linalg.norm(np.gradient(near, axis=0)*CR, axis=1)/250/np.maximum(slow, .1), deep, az, r))
        if ECHO[0] and not muffled:
            import echo; mono = lambda n: resample_poly(WAVE(n)[0].mean(1), 1, SR//echo.RATE); up_ = lambda t: (np.clip(st('power', t)/50, 0, 1), np.maximum(st('burner', t), 0))
            y, big = echo.echoes(shot, sc, {n: mono(n) for n in ('engine_out', BURNER[0], 'thunder')}, lambda t: (lambda pw, bn: {'engine_out': .6*(.07+.77*pw**1.2)*(1-.75*np.minimum(1, bn*1.5)), BURNER[0]: .6*bn**.6, 'thunder': .5*(.62+.25*pw+.35*bn)})(*up_(t)), pan, SR); add('engine', y*.8*ECHO[0]); print(f'echo {sc.name} shot {shot.n}: strongest {big:.0f} dB against the jet at 26 m')
        still = np.median(np.linalg.norm(np.gradient(shot.cam, axis=0)*CR/np.maximum(slow, .1)[:, None], axis=1)); far = np.linalg.norm(shot.cam-shot.path(sc.tank, shot.ts), axis=1)
        if on['air'] and not muffled and still > 40: close = np.linalg.norm(shot.cam-shot.path(sc.jet, shot.ts), axis=1).min() < 11; add('air', bed(shot, 'rush', (.62 if close else .24)*np.minimum(1.2, still/230)**1.5*one, (.8+.4*still/250)*deep))
        if on['tanker'] and muffled: add('tanker', bed(shot, 'pod', .62*one, deep))
        elif on['tanker'] and far.min() < 900:
            for s in (-1, 1): P = sc.tank+s*11*np.cross(sc.ahead, (0, 0, 1.)); te, r, _ = shot.heard(P); az, _ = shot.angle(P); add('tanker', source(shot, 'tanker', .60*(15/np.maximum(r, 12))**.8, np.clip(np.gradient(te)*CR*deep/np.maximum(slow, .05), .02, 5), az, r, lfe=.3))
        valley = sc.c['agl'][sc.film].max() < 400 and np.median(sc.c['speed'][sc.film]) > 200
        if on['places'] and still < 5: add('places', bed(shot, 'water', .16*one, one) if valley else bed(shot, 'field', .04*one, one))
        if on['mechanics']: az, r = shot.angle(sc.jet); mv = one*np.max([(st(k, shot.ts) > .001) & (st(k, shot.ts) < .999) for k in ('gear_n', 'gear_l', 'gear_r')], 0); mv = np.convolve(np.pad(mv, 20, mode='edge'), np.ones(41)/41, 'valid'); add('mechanics', source(shot, 'hydraulics', .55*mv*(8/np.maximum(r, 6))**1.3, deep, az, r))
    # single sounds: at the moment they arrive
    where = {'!burner_light': ('engine', sc.jet+NOZZLE*sc.nose), '!contact': ('tanker', sc.jet+SLOT*sc.nose+.6*sc.top), '!letgo': ('tanker', sc.jet+SLOT*sc.nose+.6*sc.top)}
    for t, name, g, p in sc.single:
        grp, P = where.get(name, ('mechanics', sc.jet+WHEELS*sc.nose-1.5*sc.top)); 
        if name in LEFT_OUT: continue
        if name == '!click':          # a switch under the pilot's hand: the game says 0 or little if one looks from outside
            if K != 'cockpit' or g < .2 or not in_picture(sc, t, THROTTLE): continue          # heard only where one sees the hand push it (owner, cut 17, 1:27)
            g = .9
        if not on[grp] or not shot.sc.t[shot.q[0]]-.1 <= t <= shot.sc.t[shot.q[-1]]+.1: continue
        if K == 'cockpit' or K == 'pod' and grp == 'tanker': te, az, r, k = shot.ts, 0*one, 0*one+3, {'!burner_light': .75, '!contact': .60, '!letgo': .55, '!click': .30}.get(name, .7)
        else: te, r, _ = shot.heard(P); az, _ = shot.angle(P); k = {'!contact': .35, '!letgo': .35, '!burner_light': 1.}.get(name, 1.); k = k*float(np.interp(t, te, (26/np.maximum(r, 12))**.92))*(.12 if K == 'pod' else 1)
        w = WAVE(name); u = (up(te, shot.len)-t)*SR*p; 
        if u[-1] <= 0 or u[0] >= len(w[0]): continue
        D = dull(r); x = sum(read(w[i], u, False)*up(D[:, i], shot.len)[:, None] for i in range(3))*g*k; q = up(pan(az), shot.len); y = x.mean(1)[:, None]*q*1.1; y[:, 3] += x.mean(1)*.6; S[grp].append(y.astype(np.float32))
    out = {g: sum(q) if q else None for g, q in S.items()}; pw, bn, g_, wow = (np.median(st(k, shot.ts)) for k in ('power', 'burner', 'g', 'wow')); calm_ = pw < 36 and bn < .05 and abs(g_) < 2 and wow < .5 and (K != 'outside' or np.median(passing) < .2)
    return hold(out) if calm_ and STILL[0] else out
THROTTLE = -.42, 2.72, .36          # metres in the jet's model: right, nose, up
def in_picture(sc, t, p):
    """does the camera show this point of the jet at that moment?"""
    i = min(len(sc.t)-1, int(np.searchsorted(sc.t, t))); d = sc.jet[i]+sc.right[i]*p[0]+sc.nose[i]*(p[1]+2.05)+sc.top[i]*p[2]-sc.cam[i]; z = d@sc.look[i]; w = np.tan(np.radians(sc.c['fov'][i]/2))*9/16; s = np.cross(sc.look[i], sc.up[i]); return bool(z > .05 and abs(d@sc.up[i])/z < w and abs(d@s)/z < w*2.39)          # Unreal's angle counts for 16:9
def echo(y, sec=1.7, part=.3):
    """answer of the rock walls, from all round"""
    n = int(sec*SR); u = np.arange(n)/SR; r = np.random.default_rng(3); m = len(y)+n; X = np.fft.rfft(y[:, [0, 1, 2, 4, 5]].sum(1), m); out = np.zeros_like(y); q = np.fft.rfftfreq(m, 1/SR)
    for c, g in ((0, .7), (1, .7), (4, 1.), (5, 1.)): h = r.normal(0, 1, n)*np.exp(-u*5/sec)*(u > .06); h /= np.sqrt((h**2).sum()); out[:, c] = np.fft.irfft(X*np.fft.rfft(h, m)/np.sqrt(1+(q/1400)**4), m)[:len(y)]*g*part
    return out
LOW, SOFT, HARD = 260., .24, .016          # below LOW Hz a shot flows into the next one in SOFT seconds, above it in HARD seconds
def join(y, cuts):
    """the shots, already at their loudness, put together. Bass that sets in from one moment to the next is a thump (heard by the owner at the cuts, 1 January 2027): it fades in, while the bass of the old shot fades out under it, never louder than the new one. Its last moments run backwards for that; in noise nobody hears it. The high sounds change with the picture"""
    q = sorted({0, len(y), *[k for k in (round(c*SR) for c in cuts) if SR//5 < k < len(y)-SR//5]}); out = np.zeros_like(y); S = []; loud = lambda x: float(np.sqrt((x**2).mean())+1e-9); m, h, r = int(SOFT*SR), int(HARD*SR), int(.12*SR)
    for a, b in zip(q[:-1], q[1:]): x = y[a:b]; f = np.fft.rfftfreq(2*len(x), 1/SR)[:, None]; low = np.fft.irfft(np.fft.rfft(np.concatenate([x, x[::-1]]), axis=0)/(1+(f/LOW)**4), 2*len(x), axis=0)[:len(x)].astype(np.float32); S.append((a, b, low, x-low))
    for i, (a, b, low, high) in enumerate(S):
        L, H = low.copy(), high.copy(); k = min(m, len(L)//3)
        if i: L[:k] *= np.sin(np.linspace(0, np.pi/2, k))[:, None]; H[:h] *= np.sin(np.linspace(0, np.pi/2, h))[:, None]
        if i+1 < len(S):
            c, d, nl, nh = S[i+1]; g = min(1., loud(nl[:2*m])/loud(low[-2*m:])); L[-r:] *= (g**np.linspace(0, 1, r))[:, None]; k = min(m, len(low)//3, (d-c)//3)          # towards the cut the old bass goes down to the level of the new one
            out[b:b+k] += low[-k:][::-1]*g*np.cos(np.linspace(0, np.pi/2, k))[:, None]; out[b:b+h] += high[-h:][::-1]*min(1., loud(nh[:m])/loud(high[-m:]))*np.cos(np.linspace(0, np.pi/2, h))[:, None]
        out[a:b] += L+H
    return out.astype(np.float32)
def mix(name, desk=DESK, say=True):
    """a scene -> group: 5.1 for all its pictures"""
    sc = Scene(name); on = {g: q['on'] for g, q in desk['groups'].items()}; n = round(len(sc.film)/FPS*SR); T = {g: np.zeros((n, 6), np.float32) for g in GROUPS if on[g]}; table = []; valley = sc.c['agl'][sc.film].max() < 400 and np.median(sc.c['speed'][sc.film]) > 200
    for no, F in sc.shots():
        shot = Shot(sc, no, F); a = round(np.searchsorted(sc.film, F[0])/FPS*SR); fix = desk['shots'].get(re.sub('_sdr$', '', name), {}).get(str(no), {}); M = mix_shot(shot, on)
        if on['places'] and valley and shot.kind == 'outside' and M['engine'] is not None: M['places'] = (0 if M['places'] is None else M['places'])+echo(M['engine'])
        for g, y in M.items():
            if y is None or not on[g]: continue
            y = y*db(desk['groups'][g]['gain']+fix.get(g, 0)); T[g][a:a+shot.len] += y[:n-a]
        az, r = shot.angle(sc.jet); i = int(np.argmin(r)); y = sum(q for g, q in M.items() if q is not None and on[g]); y = y if np.ndim(y) else np.zeros((shot.len, 6)); L = lambda x: 10*np.log10((x**2).mean()+1e-9); table.append((no, a/SR, shot.len/SR, shot.kind, r.min(), math.degrees(az[i]), L(y.sum(1)), *[L(y[:, k]) for k in range(6)]))
    if say:
        print(f'\n{name}: {len(sc.film)} pictures, {n/SR:.2f} s. Heard: {", ".join(T)}\n shot  begins  length  from       nearest  direction   dB    L    R    C  low   Lb   Rb'); [print(f'  {q[0]:2}  {q[1]:6.2f}  {q[2]:6.2f}  {q[3]:8} {q[4]:7.0f} m   {q[5]:+6.0f}   {q[6]:5.0f}'+''.join(f'{v:5.0f}' for v in q[7:])) for q in table]
    return T, table
# ---- the master: levels, voices in front, loudness, no peak too high
def smooth(x, sec): k = max(1, int(sec*CR)); return np.convolve(np.pad(x, k, mode='edge'), np.ones(k)/k, 'same')[k:-k]
def blocks(y): n = len(y)//STEP; return (y[:n*STEP]**2).reshape(n, STEP, -1).sum(2).mean(1)
def master(T, desk=DESK, cuts=()):
    """groups -> 5.1 before the last level. Voices push the rest down; quiet shots come up a little, loud ones go down (leveller). cuts: where shots begin, in seconds. A third of it is one level for the whole shot, so a jet that passes still swells and fades; levelled moment by moment it sounded flat, as if the sound was missing (owner)"""
    n = max(len(q) for q in T.values()); d = desk['duck']; g = np.ones(n); S = sorted({0, n, *[k for k in (round(c*SR) for c in cuts) if SR//5 < k < n-SR//5]})
    if d['by'] in T:
        v = np.convolve(blocks(T[d['by']]) > 1e-6, np.ones(int(.35*CR)), 'same') > 0
        for c in S[1:-1]:          # a call soon after a cut: the rest is quiet from the cut on. Otherwise the new shot begins with half a second of full bass that then drops away, and that sounds like a thump (owner)
            k = c//STEP; w = np.flatnonzero(v[k+1:k+int(1.1*CR)] & ~v[k:k+int(1.1*CR)-1][:len(v[k+1:k+int(1.1*CR)])]); v[k:k+1+(w[-1] if len(w) else -1)] = True          # also when the call before is only just fading out at the cut (0:33.5 in cut 11)
        g = up(db(d['dB']*smooth(v, .16)), n)
    V = T.get(d['by']) if len(T) > 1 else None; rest = sum(q*(g[:, None] if k in d['groups'] else 1) for k, q in T.items() if V is None or k != d['by']).astype(np.float32); y = rest if V is None else rest+V; top = np.percentile(np.sqrt(smooth(blocks(y), .2))+1e-5, 90)
    # every shot by itself, cut to the sample: if the average reached over the cut, or the cut lay a few thousandths of a second beside it, the first moments of a shot were turned up by up to 10 dB (owner: thumps "when the shot changes, in the new shot", 1 January 2027). A third of the level counts for the whole shot, or a jet that passes would sound flat
    def lift(a, b): e = np.sqrt(smooth(blocks(y[a:b]), .2))+1e-5; e = e**.65*np.percentile(e, 80)**.35 if len(S) > 2 else e; return np.interp(np.arange(b-a), (np.arange(len(e))+.5)*STEP, np.minimum((e/top)**-desk['leveller'], db(20))).astype(np.float32)
    L = np.concatenate([lift(a, b) for a, b in zip(S[:-1], S[1:])]); y = join(rest*L[:, None], [k/SR for k in S[1:-1]]) if len(S) > 2 else rest*L[:, None]          # at their loudness first, then put together
    return y if V is None else y+V*np.interp(np.arange(n), np.arange(0, n, STEP), smooth(L[::STEP], .06))[:, None].astype(np.float32)          # a voice may go on over a cut
def limit(y, top):
    """no peak above top (dB), also between the samples; all channels together, so nothing moves"""
    c = db(top); p = np.abs(y).max(1); L = np.flatnonzero(p > c*.6); 
    if len(L): 
        for k in range(y.shape[1]): q = np.abs(resample_poly(y[:, k], 4, 1)).reshape(-1, 4).max(1); p = np.maximum(p, q[:len(p)])
    m = int(.004*SR); need = np.minimum(1, c/np.maximum(p, 1e-9)); from_ = need.copy()
    if need.min() < 1:
        from scipy.ndimage import minimum_filter1d; from_ = minimum_filter1d(need, 2*m+1); from_ = np.minimum(from_, 1); k = np.hanning(2*m+1); k /= k.sum(); from_ = np.convolve(np.pad(from_, m, mode='edge'), k, 'valid')
    return y*from_[:, None]
def loudness(f): r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-map', '0:a:0', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; r = r[r.rindex('Summary:'):]; return tuple(float(re.search(p, r).group(1)) for p in (r'I:\s+(-?[\d.]+) LUFS', r'LRA:\s+(-?[\d.]+) LU', r'Peak:\s+(-?[\d.]+) dBFS'))
def save(f, y): wavfile.write(f, SR, (np.clip(y, -1, 1)*32767).astype(np.int16))
def last(y, folder, desk=DESK):
    """5.1 -> both finished tracks at the loudness of the desk -> files and their measured values"""
    out = {}
    for n, x in (('stereo', y@FOLD.T.astype(np.float32)), ('5.1', y)):
        f = os.path.join(folder, f'mix {n}.wav'); x = x/max(1e-6, np.abs(x).max())*.5; save(f, x); g = 0.
        for _ in range(3): g += desk['loudness']-loudness(f)[0]; save(f, limit(x*db(g), desk['peak']))
        out[n] = (f, loudness(f))
    return out
def cues(names, starts, n, desk=DESK):
    """radio and music: files at a moment of a scene; they may last over the cut into the next one. Voices come from the centre, music from the front"""
    T = {}; own = lambda q: re.sub('_sdr$', '', q)
    for q in desk['cues']:
        if not desk['groups'][q['group']]['on'] or q['scene'] not in map(own, names): continue
        own_t = 0.          # 'after': the moment counts from an event of the scene (contact, letgo), so a call stays with the picture when the cut changes
        if q.get('after'): sc = Scene(next(z for z in names if own(z) == q['scene'])); own_t = next(np.searchsorted(sc.film, np.searchsorted(sc.t, t))/FPS for t, n, *_ in sc.single if n == '!'+q['after'])
        f = q['file'] if os.path.isabs(q['file']) else os.path.join(os.path.dirname(G), q['file']); w = WAVE(f.replace('\\', '/'))[0]*db(q.get('gain', 0)+desk['groups'][q['group']]['gain']); a = round((starts[[own(z) for z in names].index(q['scene'])]+own_t+q['at'])*SR); m = min(len(w), n-a); y = T.setdefault(q['group'], np.zeros((n, 6), np.float32))
        if m > 0 and q['group'] == 'music': y[a:a+m, :2] += w[:m]*.8; y[a:a+m, 4:] += w[:m]*.3
        elif m > 0: y[a:a+m, 2] += w[:m].mean(1)
    return T
def light(films):
    """MaxCLL and MaxFALL in nits (CTA-861.3) of HDR films, from their key pictures: brightest of red, green and blue in every dot. The brightest 0.01 % are left out, the codec overshoots there"""
    v = np.arange(65536)/65535; p = v**(1/78.84375); N = 10000*(np.maximum(p-.8359375, 0)/(18.8515625-18.6875*p))**(1/.1593017578125); C, F = [], []
    for f in films:
        w, h = map(int, re.findall(r'\d+', subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f], text=True))[:2])
        P = subprocess.Popen(['ffmpeg', '-v', 'error', '-skip_frame', 'nokey', '-i', f, '-vf', 'scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=rgb48le', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
        while len(b := P.stdout.read(w*h*6)) == w*h*6: H = np.bincount(np.frombuffer(b, np.uint16).reshape(-1, 3).max(1), minlength=65536); C.append(N[np.searchsorted(np.cumsum(H), .9999*w*h)]); F.append((H*N).sum()/(w*h))
        P.wait()
    return min(1000, int(np.ceil(max(C)))), int(np.ceil(max(F)))
def choose(argv):
    """--groups=engine,radio,air: another choice of groups than the desk's"""
    for q in argv:
        if q.startswith('--groups='):
            for g in DESK['groups']: DESK['groups'][g]['on'] = g in q[9:].split(',')
        if q.startswith('--burner='): BURNER[0] = q[9:]
def picture(n):
    """the recording of a scene; with the vapour laid over it if vehicles/f16c/vapour/join.py has made that, after the recording (--dry: without)"""
    d = os.path.join(TEST, n); f = next(os.path.join(d, q) for q in os.listdir(d) if q.endswith('.mp4')); v = os.path.join(d, 'vapour', os.path.basename(f)); wet = os.path.exists(v) and '--dry' not in sys.argv
    if wet and os.path.getmtime(v) < os.path.getmtime(f): print(f'{n}: the vapour belongs to an older recording and is left out'); wet = False
    return v if wet else f
def film(res, names, small=False):
    P = [mix(n) for n in names]; g = sorted({k for T, _ in P for k in T}, key=GROUPS.index); T = {k: np.concatenate([Q[k] if k in Q else np.zeros_like(next(iter(Q.values()))) for Q, _ in P]) for k in g}; n = len(next(iter(T.values()))); T.update({k: T.get(k, 0)+v for k, v in cues(names, np.r_[0, np.cumsum([len(next(iter(Q.values())))/SR for Q, _ in P])], n).items()}); first = np.r_[0, np.cumsum([len(next(iter(Q.values())))/SR for Q, _ in P])]
    y = master(T, cuts=[first[i]+q[1] for i, (_, t) in enumerate(P) for q in t]); f = int(1.5*SR); y[-f:] *= np.linspace(1, 0, f)[:, None]; A = last(y, TEST); [print(f'{k}: {v[0]:.1f} LUFS, range {v[1]:.1f} LU, highest peak {v[2]:.1f} dB') for k, (_, v) in A.items()]
    L = os.path.join(TEST, 'joined.txt'); V = [picture(n) for n in names]; say = lambda: open(L, 'w', encoding='utf-8').write(''.join("file '%s'\n" % v.replace('\\', '/') for v in V)); say(); d = len(y)/SR
    if any(os.path.basename(os.path.dirname(v)) == 'vapour' for v in V):          # pictures from two encoders cannot simply be put one behind the other: every scene is read by itself and all go through one encoder (read as one list, the second encoder's pictures came out garbled)
        one = os.path.join(TEST, 'joined.mp4'); made = os.path.join(TEST, 'joined from.txt'); what = '\n'.join(f'{v} {os.path.getmtime(v)}' for v in V)
        if not (os.path.exists(one) and os.path.exists(made) and open(made, encoding='utf-8').read() == what):
            os.path.exists(made) and os.remove(made); r = subprocess.run(['ffmpeg', '-v', 'error', '-y', *[q for v in V for q in ('-i', v)], '-filter_complex', ''.join(f'[{k}:v:0]' for k in range(len(V)))+f'concat=n={len(V)}:v=1:a=0[v]', '-map', '[v]', '-c:v', 'hevc_nvenc', '-profile:v', 'main10', '-pix_fmt', 'p010le', '-preset', 'p6', '-tune', 'hq', '-rc', 'vbr', '-cq', '15', '-b:v', '85M', '-maxrate', '170M', '-bufsize', '170M', '-spatial-aq', '1', '-bf', '0', '-g', '30', '-color_primaries', 'bt2020', '-color_trc', 'smpte2084', '-colorspace', 'bt2020nc', '-color_range', 'tv', '-tag:v', 'hvc1', one], capture_output=True, text=True)
            if r.returncode or r.stderr.strip(): sys.exit('joining the scenes failed: '+r.stderr[:300])
            open(made, 'w', encoding='utf-8').write(what)
        V = [one]; say()
    pq = 'smpte2084' in subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=color_transfer', '-of', 'csv=p=0', V[0]], text=True); flat = 'zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=.55:desat=0,zscale=t=bt709:m=bt709:r=tv,' if pq and small else ''          # a small preview of an HDR film in normal colours
    pic = ['-vf', f'{flat}scale=1600:-2,format=yuv420p,fade=t=in:d=0.6,fade=t=out:st={d-1.5:.2f}:d=1.5', '-c:v', 'libx264', '-preset', 'medium', '-b:v', '1330k', '-maxrate', '3300k', '-bufsize', '6000k'] if small else ['-c:v', 'copy', '-tag:v', 'hvc1']; bit = ('128k', '256k') if small else ('384k', '512k')
    # what YouTube wants (docs/film2.md): no edit lists, so the 1,024 samples that the AAC encoder puts in front are cut off here; HDR with the numbers of the display it is made for (P3 colours, 1,000 nits, as VRRecorder makes it) and the measured brightness
    hdr = not small and 'smpte2084' in subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=color_transfer', '-of', 'csv=p=0', V[0]], text=True); lit = []
    if hdr: c = light(V); lit = ['-mastering_display:v', 'G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1)', '-content_light:v', '%d,%d' % c]; print('MaxCLL %d, MaxFALL %d nits' % c)
    box = [] if small else ['-af', 'atrim=start_sample=1024,asetpts=N/SR/TB', '-use_editlist', '0']
    ready = next((q[10:] for q in sys.argv if q.startswith('--picture=')), None)          # the picture of a preview made before: only the sound is new
    if ready: pic = ['-c:v', 'copy']
    source_ = ['-i', ready] if ready else ['-f', 'concat', '-safe', '0', '-i', L]
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', *lit, *source_, '-i', A['stereo'][0], '-i', A['5.1'][0], '-map', '0:v', '-map', '1:a', '-map', '2:a', *pic, *box, '-c:a', 'aac', '-ar', '48000', '-b:a:0', bit[0], '-b:a:1', bit[1], '-metadata:s:a:0', 'title=Stereo', '-metadata:s:a:1', 'title=5.1', '-disposition:a:0', 'default', '-disposition:a:1', '0', '-movflags', '+faststart' if small else '+faststart+negative_cts_offsets', res]); print(res, f'{d:.1f} s, {os.path.getsize(res)/1048576:.1f} MiB')
if __name__ == '__main__':
    A = [a for a in sys.argv[1:] if not a.startswith('--')]
    choose(sys.argv)
    if len(A) < 2 or A[0] not in ('mix', 'film'): sys.exit(__doc__)
    if A[0] == 'film': film(A[1], A[2:], '--small' in sys.argv)
    else:
        for n in A[1:]: [save(os.path.join(TEST, n, f'stem {g}.wav'), q*.5) for g, q in mix(n)[0].items()]
