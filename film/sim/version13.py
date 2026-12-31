"""The flight of version 13, only kept to compare the new one with (test.py, test_flight.py). The film does not use it any more; see vehicles/f16c/sim/jet.c, pilot.py and ../flight.py.
How the jet was flown along the valley line: a small flight simulation, 480 steps a second.
The pilot holds each bend at full bank and full g, unloads, snaps the jet over at up to 300 deg/s, and pulls again. Everything the film shows (bank, g, nose angle, HUD, dials, control surfaces, pilot, sound) reads from here.
Signs: bank + = right wing down, p + = rolling right, off + = right of the valley line, psi = heading of the flight path, degrees left of north as in route.py."""
import numpy as np, math, route as R
V, G, DT = 250., 9.80665, 1/480.
PMAX, TAU, KB = 305., .17, 8.0          # roll-rate limit (deg/s; 308 in NASA TP-1538), roll response time (s), stick gain
SB = R.SB; KN = V*1.943844; A0, A1 = .50, 1.18                         # angle of attack at 250 m/s: .5 + 1.18 per g (about 9 deg at 7.2 g)
MSL0 = 2000*.3048                       # assumed: the river under the bridge lies 2,000 ft above sea level
def _target():
    """bends as the pilot flies them: full curvature or none, no soft ramps; the last easy bend before the bridge as drawn"""
    s, k = R.SS, R.KAP.copy(); out = k.copy(); q = s < 8235; pk = np.zeros_like(k); e = np.r_[0, np.where(np.diff(np.sign(np.where(abs(k) < 1e-5, 0, k))) != 0)[0]+1, len(k)]
    for a, b in zip(e[:-1], e[1:]):
        if b > a: pk[a:b] = np.abs(k[a:b]).max()
    f = np.where(np.abs(k) > np.where(s < 1200, .10, .5)*pk, np.sign(k)*pk, 0.); out[q] = f[q]; out[(s >= 8235) & (s < 8560)] = -.00043; out[(s >= 8560) & (s < SB+300)] = 0.     # one steady pull towards the bridge, then wings level
    nx = out.copy()                                                     # the bend that comes after a straight bit
    for i in range(len(nx)-2, -1, -1):
        if abs(out[i]) < 1e-5: nx[i] = nx[i+1]
    return s, out, nx
def simulate(s0=-40., s1=None):
    s1 = s1 or SB+900; Ss, Kt, Nx = _target(); I = lambda q, a: float(np.interp(q, Ss, a)); J_ = lambda q, a: float(a[min(len(a)-1, max(0, int(np.searchsorted(Ss, q))))]); hd = R.HEAD
    rng = np.random.default_rng(4); n_ = int((s1-s0)/V/DT)+400; gust = lambda f, a: a*np.convolve(rng.normal(0, 1, n_+4000), np.hanning(int(1/f/DT)), 'same')[:n_]/math.sqrt((np.hanning(int(1/f/DT))**2).sum())
    gb, gn = gust(2.2, 1.)*2.2, gust(3.5, .10)
    s, e, psi, z, vz, b, p, n = s0, 0., I(s0, hd), 0., 0., 0., 0., 1.; sign = 0; out = []
    for i in range(n_):
        if s >= s1: break
        kt = J_(s+.02*V, Kt); he = psi-I(s, hd)                          # + = flying to the left of the line
        al = V*V*kt; fb = 1.15*e+2.3*V*he*-1                            # wanted sideways pull (+ = left); the correction steers back to the line
        fb = max(-7., min(7., fb)); al += fb if abs(kt) > 1e-5 or s > 8235 or s < 500 else .5*fb
        az = max(-6, min(6, -1.6*z-2.4*vz)); bridge = SB-80 < s < SB+58
        if 8235 <= s < 8560: al = V*V*(I(SB, hd)-1.2*e/600-psi)/max(8595-s, 70)          # one steady pull that ends lined up with the gap in the bridge
        if SB-245 < s < SB+300 and not bridge: al = max(-1.6, min(1.6, al)) if s < SB else max(-2.5, min(2.5, al))
        bc = -math.degrees(math.atan2(al, G+az)); nc = math.hypot(al, G+az)/G
        if bridge: bc, nc = 58., 1.7                                    # he flicks a wing down between the pylons
        # next bend already known: during a reversal he rolls straight through to the far bank
        if abs(kt) < 1e-5 and s < 8235:
            nxt = J_(s, Nx)
            if s > 1000 and nxt: bc = -math.degrees(math.atan2(V*V*nxt, G))
        err = bc-b; pc = max(-PMAX, min(PMAX, KB*(err-.088*p))); p += (pc-p)/TAU*DT; b += (p+gb[i])*DT
        far = abs(err); load = 1. if far > 34 else nc if far < 20 else 1+(nc-1)*(34-far)/14            # g comes off for the roll and back on as the wings reach the new bank
        t_ = .085 if load < n else .15; n += ((load+(.5 if 4 < abs(err) < 20 and nc > 5 else 0))-n)/t_*DT*(1.)
        ne = n+gn[i]*(.4+.10*n); a_l = -ne*G*math.sin(math.radians(b)); a_z = ne*G*math.cos(math.radians(b))-G; psi += a_l/V*DT; vz += a_z*DT; z += vz*DT
        ds = V*math.cos(he)/(1+I(s, R.KAP)*e)*DT; e += -V*math.sin(he)*DT; s += ds; out.append((s, e, psi, z, vz, b, p, ne, i*DT, pc, err))
    return np.array(out).T
_s, _e, _psi, _z, _vz, _b, _p, _n, _t, _pc, _err = simulate()
_nd = np.gradient(_n, DT)
def smooth(a, sec): k = max(3, int(sec/DT)); w = np.hanning(k); return np.convolve(np.pad(a, k, 'edge'), w/w.sum(), 'same')[k:-k]
_nm = smooth(_n, .05); _pdot = np.gradient(smooth(_p, .03), DT); _al = A0+A1*smooth(_n, .08)
_gmax = np.maximum.accumulate(_n)
# control surfaces, degrees. Roll: flaperons oppose, tailplanes help with a quarter of it (NASA TP-1538 mixing); pull: both tailplanes; front flaps follow the angle of attack: 1.38 a - 9.05 q/p + 1.45
_da = np.clip(_p/PMAX*8.5+smooth(_pc-_p, .03)/PMAX*13, -21.5, 21.5); _dt = _da*.28; _de = -1.7-.22*(_n-1)-np.clip(smooth(_nd, .06)*.20, -5, 5); _dr = np.clip(_da*.22, -5, 5); _lef = np.clip(1.38*smooth(_al, .14)-9.05*.7*.735**2+1.45, -2, 25)
TAB = dict(e=_e, psi=_psi, z=_z, vz=_vz, bank=_b, p=_p, n=_n, nm=_nm, alpha=_al, pdot=_pdot, da=_da, dt=_dt, de=_de, dr=_dr, lef=_lef, t=_t, gmax=_gmax)
def at(s): return {k: float(np.interp(s, _s, a)) for k, a in TAB.items()}
def arr(s, k): return np.interp(s, _s, TAB[k])
# height above the valley floor that each shot set by itself: (from, to: metres along the valley; height there)
HEIGHTS = [(48, 1048, 150.0, 129.6), (1625, 2500, 61.9, 58.9), (2500, 3125, 56.9, 59.8), (3125, 3625, 57.8, 57.9), (3625, 4250, 45.9, 42.4), (4250, 4875, 54.4, 57.5), (4875, 5375, 77.5, 78.0), (5375, 6125, 62.0, 58.5), (6125, 6650, 52.5, 55.7), (6650, 7150, 59.6, 59.9), (7625, 8300, 41.0, 41.1), (8300, 8800, 49.0, 49.7)]
if __name__ == '__main__':
    print('offset from the line %.1f..%.1f m, height %.1f..%.1f m, g %.2f..%.2f, roll rate %.0f..%.0f' % (_e.min(), _e.max(), _z.min(), _z.max(), _n.min(), _n.max(), _p.min(), _p.max()))
    for a, b in ((500, 900), (1850, 2400), (3650, 4200), (5500, 6000), (7250, 7800)):
        q = (_s > a) & (_s < b); t, bk = _t[q], _b[q]; sg = np.sign(bk[-1]-bk[0]); lo, hi = (3 if a == 500 else -78), 78; x = bk*sg; t0 = t[np.argmax(x > lo)]; t1 = t[np.argmax(x > hi)]
        print('roll at %d: %.2f s from %+.0f to %+.0f, peak %.0f deg/s, overshoot to %.1f, g min %.2f, g back over 7 (or 6) %.2f s after passing half bank' % (a, t1-t0, lo*sg, hi*sg, abs(_p[q]).max(), x.max(), _n[q].min(), t[(x > 40)][np.argmax(_n[q][x > 40] > 6.2)]-t[np.argmax(x > 40)]))
