"""What tanks, bombs and missiles would do to the F-16 with the flight model as it is now.   python game/test/loads.py   (half a minute)
Only numbers for a decision (docs/plan.md, section 13): the game has no loads yet, and nothing is changed. Weight, inertia and drag of the loads are ESTIMATES from their size."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, test_gear as T; from gear import *
from concurrent.futures import ProcessPoolExecutor
Base = T.Plane; LOAD = {}; clip, level, true = T.clip, T.level, T.true
class Loaded(Base):
    def __init__(s, *a, **k): super().__init__(*a, **k); [setattr(s.P, n, getattr(s.P, n)+v) for n, v in LOAD.items()]
TANK, BOMB, AMR = 1395, 1055, 220          # kg each, with pylon: full tank of 370 gallons, bomb of 2,000 lb, AIM-120 with its rail; they hang 1.80, 3.05 and 3.99 m from the middle
m = lambda kg, y: 2*kg*y*y
LOADS = {'now: 2 tip missiles': {}, '4 missiles': dict(mass=2*AMR, ixx=m(AMR, 3.99), izz=m(AMR, 3.99), cd_extra=.0013), '2 tip missiles, 2 full tanks': dict(mass=2*TANK, ixx=m(TANK, 1.80), izz=m(TANK, 1.80)+6280, iyy=6280, cd_extra=.0050),
         '4 missiles, 2 full tanks, 2 bombs': dict(mass=2*(TANK+BOMB+AMR), ixx=m(TANK, 1.80)+m(BOMB, 3.05)+m(AMR, 3.99), izz=m(TANK, 1.80)+m(BOMB, 3.05)+m(AMR, 3.99)+8400, iyy=8400, cd_extra=.0105)}
def roll(kt=400.): p = Loaded().air(kt/KT, 1500.); r = p.fly(3, lambda t, s: (0, 1. if t >= .5 else 0, 0, p.throttle)); b = np.unwrap(np.radians(r['bank'])); return r['t'][int(np.argmax(np.abs(b-b[0]) > math.pi/2))]-.5, np.abs(r['p']).max()
def accel(a=300., b=500.): p = Loaded().air(a/KT, 300.); return p.fly(90, lambda t, s: None if true(s)*KT > b else (clip(-.02*s.O.vz-.004*(s.S.pos[2]-300)), level(s), 0, .77))['t'][-1]
def hold(kt=450.):
    """g at which thrust and drag balance at this speed, full afterburner, 300 m above the airfield. Read from thrust and drag whenever the jet passes the speed, pulling more or less hard; no automatic pilot can spoil it"""
    A = []
    for v0 in range(330, 560, 15):
        for st in np.arange(.05, 1.01, .05):
            Q = []; p = Loaded().air(v0/KT, 300.); p.fly(8, lambda t, s: (Q.append((t, s.O.g, s.O.thrust*math.cos(math.radians(s.O.alpha))-s.O.drag, s.O.speed, s.S.pos[2], s.O.q)) or (st if t > 2.5 else clip(-.02*s.O.vz)), 0, 0, 1.)); q = np.array(Q); A += list(q[(q[:, 0] > 3.3) & (np.abs(q[:, 3]*KT-kt) < 4) & (np.abs(q[:, 4]-300) < 500) & (np.abs(q[:, 5]) < 40)][:, 1:3])
    A = np.array(A); R = [(g, np.median(A[k, 1])) for g in np.arange(1, 9.1, .5) if (k := np.abs(A[:, 0]-g) < .25).sum() > 5]; return next((a[0]+.5*a[1]/(a[1]-b[1]) for a, b in zip(R, R[1:]) if a[1] > 0 >= b[1]), float('nan')), A[:, 0].max()
def one(n): T.Plane = Loaded; LOAD.clear(); LOAD.update(LOADS[n]); a, b, l, r, h = T.takeoff(1.), T.takeoff(.77), T.landing(), roll(), hold(); return f"{n:34} {Loaded().P.mass/1000:5.1f} t   take-off {a['run']:4.0f} m, without afterburner {b['run']:5.0f} m   holds {h[0]:.1f} g at 450 kt (lets him pull {h[1]:.1f})   300 to 500 kt without afterburner {accel():3.0f} s   90 degrees of roll {r[0]:.2f} s, at most {r[1]:.0f} a second   top speed {T.top(0., 1.)['kt']:.0f} kt   approach {l['v']:.0f} kt, landing run {l['stop']:.0f} m"
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: [print(q) for q in ex.map(one, LOADS)]
