"""Our drag beside the F-16C's, measured in flight.   python game/test/drag.py   (seconds)
Real: NASA TP-3414 (Saltzman and Hicks, 1994), figures 23, 25, 26 and 27: F-16C at 30,000 to 36,000 ft, read from the printed points (to about 3 %). The report does not say which engine or what hung on the jet. Ours carries two tip missiles."""
import os, sys, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np; from gear import *
CL9 = (.202, .303, .404, .505, .606)          # 1 to 3 g at Mach .9, table in figure 25; at Mach .6 the same weight needs 2.25 times as much
REAL = {.6: [(c*2.25, c*2.25/k) for c, k in zip(CL9, (11.0, 8.8, 6.3, 4.3, 3.2))], .9: [(c, c/k) for c, k in zip(CL9, (8.0, 9.6, 10.0, 9.5, 8.5))], 1.3: []}; ZERO = {.6: .020, .9: .023, 1.3: .047}; BEST = {.6: 11.1, .9: 10.1, 1.3: 5.1}
def ours(M, z=9144.-609.6):
    A = []; a = 303.1          # speed of sound at 30,000 ft
    for dm in (-.03, 0, .03, .06):
        for top in (-.5, -.3, -.15, 0., .1, .25, .4, .6, 1.):
            p = Plane().air((M+dm)*a, z); W = p.P.mass*9.80665
            def f(t, s):
                o = s.O; N = o.g*W; c, k = math.cos(math.radians(o.alpha)), math.sin(math.radians(o.alpha)); X = (N*k-o.drag)/c; h = (s.S.pos[2]+609.6); T = 288.15-.0065*h; q = .7*o.mach**2*101325*(T/288.15)**5.2559*S
                if t > 1.5 and abs(o.mach-M) < .012 and abs(o.q) < 12: A.append(((N*c+X*k)/q, o.drag/q, o.alpha))
                return (top*min(1, max(0, t-1)/5), 0, 0, 1. if M > .95 else .8)
            p.fly(9, f)
    return np.array(A)
S = 27.87
if __name__ == '__main__':
    for M in (.6, .9, 1.3):
        A = ours(M); at = lambda c, w=.02: (lambda k: np.median(A[k, 1]-(A[k, 0]-c)*(0 if k.sum() < 8 else np.polyfit(A[k, 0], A[k, 1], 1)[0])) if k.sum() > 3 else float('nan'))(np.abs(A[:, 0]-c) < w)
        print(f'Mach {M}: {len(A)} points, lift {A[:,0].min():.2f} to {A[:,0].max():.2f}'); z = at(0., .03); print(f'   without lift       real {ZERO[M]:.4f}   ours {z:.4f}   {100*(z/ZERO[M]-1):+4.0f} %')
        for i, (c, d) in enumerate(REAL[M]): o = at(c); print(f'   lift {c:.3f} ({1+i/2:.1f} g)  real {d:.4f}   ours {o:.4f}   {100*(o/d-1):+4.0f} %')
        L = [(c/at(c), c) for c in np.arange(.1, .9, .02)]; b = max(q for q in L if q[0] == q[0]); print(f'   best lift to drag  real {BEST[M]:.1f}     ours {b[0]:.1f} at lift {b[1]:.2f}')
