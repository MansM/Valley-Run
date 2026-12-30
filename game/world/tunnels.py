"""The two ends of the bridge: tunnel portals of concrete where the road meets the rock. In the film the road just ends in the hillside. Writes game/export/tunnels/*.glb and place.json: <venv python> game/world/tunnels.py"""
import os, sys, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import make_world as M, land as W, airfield as A
OUT = os.path.join(os.path.dirname(W.HERE), 'export', 'tunnels'); Y0, ROAD, X0 = float(W.S.BY), W.ROAD, float(W.S.cx(W.S.BY))
def rock(side):                                                                      # only to find the numbers in land.HOLES again
    """where the hillside rises above the road over its whole width: metres x"""
    x = np.arange(X0, X0+side*520, side*1.); h = np.min([W.height(x, 0*x+Y0+q, holes=False) for q in (-8.5, -4., 0., 4., 8.5)], axis=0); return float(x[np.argmax(h > ROAD+10.5)]), float(x[np.argmax(np.max([W.height(x, 0*x+Y0+q, holes=False) for q in (-8.5, 0., 8.5)], axis=0) > ROAD-2)])
def portal(side):
    m = A.Model(); a, b = W.HOLES[side > 0]; far = a+1.6 if side < 0 else b-1.6; e = -311. if side < 0 else -40.2; n = 20;          # the outer pylons stand at x = -301 and -45
    t = np.linspace(0, math.pi, n+1); arch = lambda w, h, s: np.stack([np.cos(t)*w, s+np.sin(t)*(h-s)], 1); IN, OUTR = arch(6.6, 7.4, 3.2), arch(8.3, 9.4, 3.4); P = lambda x, p: (x, Y0+p[0], ROAD+p[1])
    prof_in, prof_out = np.r_[[(6.6, -1.2)], IN, [(-6.6, -1.2)]], np.r_[[(8.3, -5.)], OUTR, [(-8.3, -5.)]]
    for a, b, c, d in zip(prof_in, prof_in[1:], prof_out, prof_out[1:]):
        m.quad('tunnel_in', [P(e, a), P(e, b), P(far, b), P(far, a)]); m.quad('concrete', [P(e, c), P(far, c), P(far, d), P(e, d)]); m.quad('concrete', [P(e, a), P(e, c), P(e, d), P(e, b)])
    ro = [(e-side*.6, -12.5), (e-side*.6, 12.5), (far+side*3, 12.5), (far+side*3, -12.5)]; m.quad('concrete', [(x, Y0+y, ROAD+9.9) for x, y in ro]); m.quad('concrete', [(ro[0][0], Y0-12.5, ROAD+9.9), (ro[0][0], Y0+12.5, ROAD+9.9), (ro[0][0], Y0+12.5, ROAD+8.9), (ro[0][0], Y0-12.5, ROAD+8.9)]); [m.quad('concrete', [(ro[0][0], Y0+s*12.5, ROAD+9.9), (far+side*3, Y0+s*12.5, ROAD+9.9), (far+side*3, Y0+s*12.5, ROAD-3), (ro[0][0], Y0+s*12.5, ROAD-3)]) for s in (-1, 1)]          # a slab over it, wide enough for the cut in the ground
    m.quad('dark', [P(far-side*.5, q) for q in ((-6.6, -1.2), (6.6, -1.2), (6.6, 7.4), (-6.6, 7.4))]); m.quad('road', [(e-side*1.5, Y0-6.6, ROAD-.02), (e-side*1.5, Y0+6.6, ROAD-.02), (far, Y0+6.6, ROAD-.02), (far, Y0-6.6, ROAD-.02)])
    for s in (-1, 1):                                                             # wing walls that step down along the rock, and lamps inside
        for k in range(4): x = e+side*(1.2+k*2.4); h = 8.2-k*1.7; m.box('concrete', x, Y0+s*(13.2+k*1.9), ROAD-14, 2.6, 2.6, 14+h)
        for k in range(8): x = e+side*(2+k*3.2); abs(x-e) < abs(far-e)-2 and m.box('lamp', x, Y0+s*5.6, ROAD+4.9, 1.5, .18, .16)
    m.box('sign', e-side*.12, Y0, ROAD+8.15, .16, 5.2, .9); return m, e, far
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); L = []
    for nm, s in (('west', -1), ('east', 1)):
        m, e, far = portal(s); v = np.vstack(m.v)-(X0, Y0, 0.); parts = [(k, np.vstack(f)) for k, f in m.f.items()]; M.glb(os.path.join(OUT, nm+'.glb'), v, None, np.vstack(m.uv), None, None, nm, parts); L.append(dict(name='Tunnel '+nm, mesh='/Game/World/tunnels/'+nm, at=[X0, Y0, 0.], tag=None, mouth=e, back=far)); print('TUNNEL', nm, f'mouth at x = {e:.0f}, back wall {far:.0f}, bridge ends at {-593 if s < 0 else 247}')
    json.dump(L, open(os.path.join(OUT, 'place.json'), 'w'), indent=1)
