"""The AI pilot behind the tanker, outside Unreal: joins from 1 km, waits before contact, moves in, holds, drops back and rolls away. python game/test/test_join.py
Join.fly() is the same calculation as AVRJet::Join() in the game; try changes here first (2 seconds)."""
import math, os, sys, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear import Plane, CGY, rot, DT; from test_calm import Hand
V, Z, G0 = 198., 3962.4, 9.80665; REC = np.array((0, -1.2965-CGY, .592)); lim = lambda x, a, b: max(a, min(b, x))
PRE, CON = np.array((-39.3, 0, -14.6)), np.array((-26.14, 0, -7.02))          # where the receptacle belongs, from the middle of the tanker: forwards, right, up; before contact and in contact (kc135_tanker_data.json)
class Join:
    """keeps the receptacle at a place behind the tanker, with stick and throttle only"""
    def __init__(s, lever): s.lever = lever; s.sum = 0.; s.bias = np.zeros(2)
    def fly(s, goal, moves, fast, rel, vel, bank, p, dt):
        """goal, rel: place wanted and place now (forwards, right, up; m); vel: speed against the tanker; moves: how fast the place itself moves forwards; fast: most he may close at beyond that, m/s -> pitch, roll, throttle. The numbers for the throttle were searched by computer: the engine answers late"""
        e = goal-rel; near = lim(1-np.linalg.norm(e)/40, 0, 1); side = .4+4*(1-near)
        vf = moves+math.copysign(min(fast, .22*abs(e[0]), math.sqrt(.7*abs(e[0]))), e[0]); vs = [lim(.55*q, -side, side) for q in e[1:]]
        s.bias = np.clip(s.bias+near*.10*e[1:]*dt, -.5, .5); a = [1.3*(vs[i]-vel[i+1])+s.bias[i] for i in (0, 1)]; a = [lim(a[0], -5, 5), lim(a[1], -4, 6)]
        load = math.hypot(a[0], G0+a[1])/G0; want = math.degrees(math.atan2(a[0], G0+a[1])); dv = vf-vel[0]; s.sum = lim(s.sum+.006*dv*dt*(abs(dv) < 3), -.3, .3)
        return lim((load-1)/8 if load > 1 else (load-1)/4, -1, 1), lim((want-bank)*.045-p*.009, -1, 1), lim(s.lever+s.sum+.12*dv, 0, .77)
def smoothstep(x, a, b): x = lim((x-a)/(b-a), 0, 1); return x*x*(3-2*x)
def smooth(rng, n, sec): x = rng.normal(0, 1, n+4000); k = np.hanning(int(sec*60)); y = np.convolve(x, k/np.sqrt((k*k).sum()), 'same'); return y[2000:2000+n]
def run(gust=.35, seed=4):
    """the whole visit; times in seconds: 0 join, 12 s before contact, then forwards a foot a second (half a metre to the side on the way, and back: nobody is quite in line at first), contact, hold 60 s, back, away"""
    j = Plane().air(V, Z-60, 0.); j.S.pos[1] = -1000.; n = 280*60; r = np.random.default_rng(seed); gr, gu = gust*smooth(r, n, .8), gust*smooth(r, n, .6); J = Join(j.throttle); hand = Hand(0.); rows = []; phase, since, ty = 'join', 0., 0.
    for i in range(n):
        t = i/60; ty = V*t; R = rot(j.S.quat); c = np.array(j.S.pos)+R@REC; rel = np.array((c[1]-ty, c[0], c[2]-Z)); w = R@np.array((j.S.vel[1], j.S.vel[0], -j.S.vel[2])); vel = np.array((w[1]-V, w[0], w[2])); o = j.O
        goal, fast = {'join': (PRE+(-6, 0, -2), 28.), 'pre': (PRE, 1.5), 'in': (PRE+(CON-PRE)*min(1, since*.33/np.linalg.norm(CON-PRE))+(0, .55*smoothstep(since, 14, 22)*(1-smoothstep(since, 34, 44)), 0), 1.), 'hold': (CON, .33), 'back': (PRE+(-12, 0, -6), 2.5), 'away': (PRE, 1.)}[phase]; d = np.linalg.norm(goal-rel); since += 1/60
        nxt = {'join': 'pre' if d < 3 else None, 'pre': 'in' if since > 12 and d < 1. else None, 'in': 'hold' if np.linalg.norm(CON-rel) < .35 and np.linalg.norm(vel) < .25 else None, 'hold': 'back' if since > 60 else None, 'back': 'away' if rel[0] < PRE[0]-4 else None}.get(phase)
        moves = .33 if phase == 'in' and since*.33 < np.linalg.norm(CON-PRE) else 0.; c = J.fly(goal, moves*.87, fast, rel, vel, o.bank, o.p, 1/60) if phase != 'away' else (.25 if since > 1.1 else 0., hand.roll(75, o.bank, o.p, 1/60, 80), .60)
        rows.append((t, *rel, *vel, o.bank, o.pitch, o.g, c[0], c[1], c[2], o.speed, 'join pre in hold back away'.split().index(phase), d))
        if nxt: phase, since = nxt, 0.
        if phase == 'away' and since > 7: break
        for _ in range(8): j.step(c[0], c[1], 0., c[2], gust=(gr[i], gu[i]))
    return dict(zip('t f r u vf vr vu bank pitch g stick_p stick_r lever speed phase d'.split(), np.array(rows).T))
def main():
    a = run(); BAD = []; S = [run(gust=.6, seed=k) for k in (1, 2, 3)]
    def check(ok, what, v=''): print(f'{"ok  " if ok else "FAIL"}  {what:58} {v}'); ok or BAD.append(what)
    P = [a['phase'] == k for k in range(6)]; T = [float(a['t'][q][0]) if q.any() else -1 for q in P]; check(all(t >= 0 for t in T), 'every part of the visit happens', dict(zip('join pre in hold back away'.split(), [round(t, 1) for t in T])))
    if P[3].any():
        h = P[3] & (a['t'] > T[3]+2); e = np.stack([a['f'][h]-CON[0], a['r'][h]-CON[1], a['u'][h]-CON[2]]); check(np.abs(e).max() < .8, 'holds its place, m (forwards, right, up)', f'greatest {np.abs(e).max(1).round(2)}, usual {e.std(1).round(3)}')
        c = np.stack([a['f']-(-15.2), a['r'], a['u']+.70])[:, h]; el, az, x = np.degrees(np.arctan2(-c[2], np.hypot(c[0], c[1]))), np.degrees(np.arctan2(c[1], -c[0])), np.linalg.norm(c, axis=0)-8.914; check(el.min() > 25 and el.max() < 40 and np.abs(az).max() < 10 and x.min() > 1.86 and x.max() < 5.58, 'inside the limits of the boom', f'down {el.min():.1f} to {el.max():.1f}, sideways {np.abs(az).max():.1f} degrees, out {x.min():.2f} to {x.max():.2f} m')
        q = P[2]; check(a['vf'][q].max() < .6, 'closes gently, m/s', f'{a["vf"][q].max():.2f}'); check(np.abs(a['bank'][h]).max() < 6, 'bank while hooked up, degrees', f'{np.abs(a["bank"][h]).max():.1f}'); check(np.abs(np.diff(a['stick_r'][h])).max() < .25, 'quiet hands', f'stick {np.abs(a["stick_r"][h]).max():.2f}, throttle {np.ptp(a["lever"][h]):.2f}')
    B = [np.abs(np.stack([b[k][b['phase'] == 3]-c for k, c in zip('fru', CON)])).max(1) if (b['phase'] == 3).sum() > 3500 else np.full(3, 9.) for b in S]; check(np.max(B) < 1.2, 'and in rough air, three times', 'greatest error '+', '.join(f'{b.max():.2f}' for b in B)+' m')
    if P[5].any(): z = P[5]; check(a['bank'][z].max() > 60 and a['r'][z][-1] > 60 and (a['u'][z] < -6).all(), 'rolls away to the right and never comes up', f'{a["bank"][z].max():.0f} degrees, {a["r"][z][-1]:.0f} m to the right, {a["u"][z][-1]:.0f} m')
    return print('\nAll checks passed.' if not BAD else f'\n{len(BAD)} checks failed') or a, bool(BAD)
if __name__ == '__main__': sys.exit(main()[1])
