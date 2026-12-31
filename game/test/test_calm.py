"""Does the aircraft move like one flown by a calm hand? The AI pilot rolls to a bank, climbs out of the valley and lowers the nose after landing, outside Unreal (3 s). python game/test/test_calm.py; with file names: looks for wobbling in log.csv of scenes that were filmed (python game/test/test_calm.py takeoff_sdr river_sdr)
Hand is the same calculation as AVRJet::RollTo and AVRJet::Climb in the game; try changes here first."""
import csv, math, os, sys, numpy as np; G = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, G)
lim = lambda x, a, b: max(a, min(b, x)); G0 = 9.80665
class Hand:
    """rolls in one movement: the wanted bank itself moves smoothly (never faster than fast, deg/s,), the stick follows it"""
    def __init__(s, bank, p=0.): s.at, s.rate = bank, p
    def roll(s, want, bank, p, dt, fast=90.):
        e = want-s.at; go = math.copysign(min(fast, math.sqrt(160*abs(e)), 2.4*abs(e)), e); s.rate += lim(go-s.rate, -220*dt, 220*dt); s.at += s.rate*dt
        return lim(s.rate/360+(s.at-bank)*.012+(s.rate-p)*.0012, -1, 1)
def climb(want, gamma, bank): n = math.cos(math.radians(gamma))/max(.5, math.cos(math.radians(bank)))+lim((want-gamma)*.22, -.6, 2.6); return lim((n-1)/8 if n > 1 else (n-1)/4, -1, 1)
def wobble(t, x, least):
    """how often x turns back by more than least"""
    n, d, e = 0, 0, x[0]                                                   # e: the last extreme, d: which way it goes since then
    for v in x:
        if d and (v-e)*d > 0: e = v
        elif abs(v-e) > least: n += d != 0; d = 1 if v > e else -1; e = v
    return n
def fly(v, z, bank0, want, fast, sec, up=None, thr=.6, pull=0.):
    from gear import Plane, rot
    j = Plane().air(v, z, 0.); 
    if bank0:
        h = Hand(0.)
        for _ in range(240): c = h.roll(bank0, j.O.bank, j.O.p, 1/60); [j.step((1/math.cos(math.radians(min(70, abs(j.O.bank))))-1)/8, c, 0., thr) for _ in range(8)]
    h = Hand(j.O.bank, j.O.p); R = []
    for i in range(int(sec*60)):
        o = j.O; w = rot(j.S.quat)@np.array((j.S.vel[1], j.S.vel[0], -j.S.vel[2])); gm = math.degrees(math.asin(lim(w[2]/max(1, np.linalg.norm(w)), -1, 1))); r = h.roll(want, o.bank, o.p, 1/60, fast); p = climb(up, gm, o.bank) if up is not None else (pull if i > 66 else 0)
        R.append((i/60, o.bank, o.p, o.pitch, o.q, o.g, gm)); [j.step(p, r, 0., thr) for _ in range(8)]
    return np.array(R).T
def files(names):
    bad = 0
    for n in names:
        q = [{k: float(r[k]) for k in ('t', 'bank', 'pitch', 'q', 'p', 'visit')} for r in csv.DictReader(open(os.path.join(os.path.dirname(G), 'Saved', 'Test', n, 'log.csv')))]; t, b, p, qq = (np.array([r[k] for r in q]) for k in ('t', 'bank', 'pitch', 'q')); b = np.degrees(np.unwrap(np.radians(b)))
        for a in np.arange(0, t[-1]-2, 2.):
            k = (t >= a) & (t < a+3); 
            if k.sum() < 30: continue
            i, j = wobble(t[k], b[k], 3.), wobble(t[k], p[k], .7)
            if i > 1 or j > 2: bad += 1; print(f'FAIL  {n}: {a:.0f} to {a+3:.0f} s, bank turns back {i} times, nose {j} times')
    print('no wobbling' if not bad else f'{bad} places'); return bad > 0
def main():
    BAD = []
    def check(ok, what, v=''): print(f'{"ok  " if ok else "FAIL"}  {what:58} {v}'); ok or BAD.append(what)
    for nm, a in (('rolls away from the tanker, 15,000 ft', dict(v=198, z=3962, bank0=0, want=75, fast=80, sec=5, pull=.25)), ('rolls level out of a turn, low and fast', dict(v=255, z=60, bank0=60, want=0, fast=90, sec=5, up=20, thr=1.)), ('climbs out of the valley', dict(v=255, z=60, bank0=0, want=0, fast=90, sec=6, up=20, thr=1.)), ('rolls left, slow', dict(v=130, z=300, bank0=0, want=-45, fast=60, sec=5))):
        t, b, p, th, q, g, gm = fly(**a); w = a['want']; over = max(0, (b*np.sign(w or -1)).max()-abs(w)) if w or a['bank0'] else abs(b).max(); check(wobble(t, b, 1.5) == 0 and wobble(t, q, 3.) <= 2 and over < 4, nm, f'too far {over:.1f} degrees, fastest {abs(p).max():.0f} deg/s, there after {next((x for x, y in zip(t, b) if abs(y-w) < 3), -1):.1f} s, bank turns back {wobble(t, b, 1.5)}, load {g.min():.1f} to {g.max():.1f} g, climbs {gm[-1]:.0f} degrees')
    print('\nAll checks passed.' if not BAD else f'\n{len(BAD)} checks failed'); return bool(BAD)
if __name__ == '__main__': sys.exit(files(sys.argv[1:]) if len(sys.argv) > 1 else main())
