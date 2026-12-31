"""How the wings bend. Measured in flight on an F-16C with missiles on the wing tips: NASA TM-4646 (1995), figures 15 to 17. Used by the model (airframe/airframe.py), the flight numbers (film/flight.py) and the trails (film/fx.py).
Only shown: the flight model does not know about it."""
import numpy as np
ROOT, TIP, TOP, LAST = 1.05, 4.65, .2967, 5.7          # metres from the middle where the wing starts and where its tip was measured; rear end of the tip at 5 g, m up; the last g NASA measured
def lift(n):
    """rear end of the wing tip, metres up, at n g. NASA's curve up to 5.7 g; above that it goes on in a straight line (ESTIMATE), below 0 as well"""
    f = lambda q: .0254*(.49381+2.2938*q+.10467*q*q-.023238*q**3); n = np.asarray(n, float); hi = (f(LAST)-f(LAST-.5))/.5; lo = (f(.5)-f(0.))/.5; return np.where(n > LAST, f(LAST)+hi*(n-LAST), np.where(n < 0, f(0.)+lo*n, f(np.clip(n, 0, LAST))))
def rise(x, y):
    """how far a point of the wing goes up at 5 g: x metres from the middle (either side), y along the jet, nose +. The front goes up less than the rear, so the wing twists nose down"""
    u = np.clip((np.abs(x)-ROOT)/(TIP-ROOT), 0, None); u = np.minimum(u, 1.02)**1.615; return TOP*u-.0745*u*(np.asarray(y, float)+3.95)
def spring(want, dt, hz=6., damp=.07):
    """the wing follows like a spring that calms down (ESTIMATE: 6 swings a second)"""
    w = 2*np.pi*hz; x, v, out = float(want[0]), 0., np.empty(len(want))
    for i, q in enumerate(want): v += (w*w*(q-x)-2*damp*w*v)*dt; x += v*dt; out[i] = x
    return out
if __name__ == '__main__':
    print('tip, cm:', {n: round(100*float(lift(n)), 1) for n in (0, 1, 3, 5, 5.7, 7, 8.4)})
    for x, a, b in ((3.05, 8.1, 11.3), (3.52, 12.2, 15.2), (3.99, 17.8, 21.6), (4.32, 22.2, 25.1), (4.65, 26.9, 29.9)): print(f'{x} m: rear spar {100*rise(x, -3.95+(4.65-x)*.17):.1f} (NASA {b}), front spar {100*rise(x, -3.95+(4.65-x)*.17+.41+(4.65-x)*.45):.1f} (NASA {a})')
