"""Pilot anatomy (distance field) in F-16 aircraft space, and the simulated flight suit."""
import numpy as np, sys, time
from sdf import *; import throttle_shape as TS
from scipy.interpolate import PchipInterpolator as PC, CubicSpline as CS
B0 = A(0, 2.80, .20); T = A(0, -.5, .8660254); FR = A(0, .8660254, .5)     # pelvis, spine axis (30 deg recline), chest direction
SH = lambda s: A(s*.186, 2.554, .583); EL = {1: A(.316, 2.456, .362), -1: A(-.316, 2.424, .374)}; GRIP = {1: A(.295, 2.80, .395), -1: A(*TS.CEN)}
WR = {1: GRIP[1]+A(.022, -.080, -.012), -1: GRIP[-1]+A(*(.016*TS.TOP-.078*TS.AHEAD-.028*TS.HANDLE))}          # the left palm lies behind and on the throttle, fingers over its front
HIP = lambda s: A(s*.100, 2.800, .200); KN = lambda s: A(s*.168, 3.215, .272); AN = lambda s: A(s*.137, 3.535, -.040); HE = lambda s: A(s*.13, 3.58, -.12)
HEAD = A(0, 2.47, .885); NECK = A(0, 2.488, .715)       # helmet centre, neck pivot
# upper chest: 30 deg recline, breastbone notch 21 cm under the eye, shoulder line falls from the neck to the arm
_t = [-.13, -.08, 0, .10, .20, .32, .42, .470, .510, .545, .580, .610, .64]
_a = PC(_t, [.10, .150, .182, .168, .160, .170, .184, .177, .150, .105, .070, .050, .04]); _f = PC(_t, [.03, .07, .100, .118, .112, .116, .108, .083, .052, .032, .022, .02, .02]); _b = PC(_t, [.06, .10, .115, .102, .098, .106, .110, .106, .096, .080, .060, .050, .04])
def torso(p, g=0.):
    q = p-B0; t = np.clip(q@T, -.13, .64); d = q@FR; a = _a(t).astype(np.float32); b = np.where(d > 0, _f(t), _b(t)).astype(np.float32); x = np.abs(p[:, 0]); n = 2.35; k = ((x/a)**n+(np.abs(d)/b)**n)**(1/n); kk = np.sqrt((x/a**2)**2+(d/b**2)**2); m = np.sqrt((x/a)**2+(d/b)**2); r = (k-1)*np.maximum(m, 1e-4)/np.maximum(kk, 1e-3); e = np.maximum(np.abs(q@T-.255)-.385, 0); return np.where(e > 0, np.sqrt(np.maximum(r, 0)**2+e*e), r)
_z = [.600, .640, .680, .720, .760, .800, .850]; _ny = PC(_z, [2.538, 2.520, 2.501, 2.481, 2.463, 2.451, 2.446]); _na = PC(_z, [.074, .066, .0600, .0580, .0585, .062, .066]); _nb = PC(_z, [.066, .063, .0605, .0605, .0625, .067, .072])
def neck0(p):
    """bare neck column: leans back like the reclined spine, wide at the shoulders and under the skull"""
    z = np.clip(p[:, 2], .60, .85); x = np.abs(p[:, 0]); y = p[:, 1]-_ny(z).astype(np.float32); a = _na(z).astype(np.float32); b = _nb(z).astype(np.float32); n = 2.15; k = ((x/a)**n+(np.abs(y)/b)**n)**(1/n); kk = np.sqrt((x/a**2)**2+(y/b**2)**2); m = np.sqrt((x/a)**2+(y/b)**2); r = (k-1)*np.maximum(m, 1e-4)/np.maximum(kk, 1e-3)*.95; e = np.maximum(np.abs(p[:, 2]-.725)-.125, 0); return np.where(e > 0, np.sqrt(np.maximum(r, 0)**2+e*e), r)
def arm(p, s):
    S, Eb, W = SH(s), EL[s], WR[s]; o = A(s, 0, 0); m = S+(Eb-S)*.45; c = Eb+(W-Eb)*.28
    d = smin(ell(p, S+A(s*.006, .0, -.012), (.070, .070, .072)), cone(p, S, m, .060, .054), .03); d = smin(d, cone(p, m, Eb, .053, .044), .02); d = smin(d, cone(p, Eb, c, .044, .049), .02); return smin(d, cone(p, c, W, .049, .031), .02)
def leg(p, s):
    H, K, N = HIP(s), KN(s), AN(s); m = H+(K-H)*.5+A(s*.022, 0, .0); c = K+(N-K)*.32+A(0, -.012, -.016)
    d = smin(cone(p, H, m, .092, .080), cone(p, m, K, .080, .060), .03); d = smin(d, ball(p, K+A(0, .006, .004), .062), .02); d = smin(d, cone(p, K, c, .056, .058), .025); return smin(d, cone(p, c, N, .058, .042), .02)
PED = lambda p: rbox(p, (0, 3.13, .2), (.098, .16, .5), .01)
def skin(p):
    """whole body without head and hands"""
    d = torso(p); s = np.where(p[:, 0] > 0, 1, -1); q = p.copy(); q[:, 0] = np.abs(q[:, 0])
    d = smin(d, cone(q, (.028, 2.474, .660), (.150, 2.548, .600), .037, .037), .04)           # trapezius
    d = smin(d, cone(q, (.02, 2.60, .550), (.12, 2.60, .535), .06, .05), .06)                     # pectorals
    ar = np.empty_like(d); lg = np.empty_like(d)
    for k in (1, -1): m = s == k; ar[m] = arm(p[m], k); lg[m] = leg(p[m], k)
    lg = smax(lg, .016-PED(p), .02); d = smin(d, ar, .035); d = smin(d, lg, .05); d = smax(d, .012-PED(p), .02); return smin(d, neck0(p), .024)
# ---- limb centre lines: arc length + frame, used for pattern-space rest lengths and for UVs
class Line:
    def __init__(s, pts, bend, up):
        P = np.array(pts, float); q = [P[0]]
        for i in range(1, len(P)-1):
            a, b, c = P[i-1], P[i], P[i+1]; f = min(bend, .45*np.linalg.norm(a-b), .45*np.linalg.norm(c-b)); t0 = b+unit(a-b)*f; t1 = b+unit(c-b)*f; q += [(1-t)**2*t0+2*t*(1-t)*b+t*t*t1 for t in np.linspace(0, 1, 9)]
        q.append(P[-1]); q = np.array(q); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = 240; u = np.linspace(0, L[-1], n); s.P = np.stack([np.interp(u, L, q[:, k]) for k in range(3)], 1); s.u = u; s.L = L[-1]; s.T = unit(np.gradient(s.P, axis=0)); N = [unit(np.array(up)-np.dot(up, s.T[0])*s.T[0])]
        for t in s.T[1:]: v = N[-1]-np.dot(N[-1], t)*t; N.append(unit(v))
        s.N = np.array(N); s.B = np.cross(s.T, s.N)
        from scipy.spatial import cKDTree
        s.k = cKDTree(s.P)
    def __call__(s, p):
        _, i = s.k.query(p); d = p-s.P[i]; u = s.u[i]+np.clip((d*s.T[i]).sum(1), -.6*s.u[1] if False else -s.u[1], s.u[1]); u = np.where(i == 0, s.u[0]+(d*s.T[0]).sum(1), np.where(i == len(s.u)-1, s.L+(d*s.T[-1]).sum(1), u)); return u, np.arctan2((d*s.B[i]).sum(1), (d*s.N[i]).sum(1)), s.T[i]
ARM = {s: Line([SH(s), EL[s], WR[s], WR[s]+(WR[s]-EL[s])*.1], .085, (s, 0, .0)) for s in (1, -1)}
LEG = {s: Line([HIP(s)-A(0, .10, .015), KN(s), AN(s), AN(s)+(AN(s)-KN(s))*.1], .11, (0, .2, 1)) for s in (1, -1)}
def region(v):
    """0 torso, 1/2 right/left arm, 3/4 right/left leg"""
    s = np.where(v[:, 0] > 0, 1, -1); q = v-B0; t = q@T; r = np.zeros(len(v), int)
    for k, (ra, rl) in {1: (1, 3), -1: (2, 4)}.items():
        m = s == k; p = v[m]; a = arm(p, k); l = leg(p, k); o = torso(p); u = ARM[k](p)[0]; rr = np.zeros(len(p), int); rr[(a < o-.004) & ((p-SH(k))@A(k*.94, -.05, -.33) > -.012)] = ra; ul = LEG[k](p)[0]; rr[(l < o+.02) & (ul > .135) & (rr == 0)] = rl; r[m] = rr
    return r
def coords(v, r):
    """pattern-space coordinates in metres: along the limb, around the limb (angle), local axis"""
    U = np.zeros(len(v)); W = np.zeros(len(v)); X = np.zeros((len(v), 3)); q = v-B0; U[:] = q@T; W[:] = np.arctan2(v[:, 0]*.80, q@FR); X[:] = T
    for k, L in ((1, ARM[1]), (2, ARM[-1]), (3, LEG[1]), (4, LEG[-1])):
        m = r == k
        if m.any(): U[m], W[m], X[m] = L(v[m])
    return U, W, X
if __name__ == '__main__':
    t0 = time.time(); lo, hi = (-.43, 2.36, -.16), (.43, 3.62, .82); D, o, h = grid(skin, lo, hi, .006); np.savez(CA+'skin.npz', D=D, lo=o, h=h); v, F, _, _ = measure.marching_cubes(D, .0085); v = (v*h+o).astype(np.float32); F = F.astype(np.int32); F = F if vol(v, F) > 0 else F[:, ::-1]; v, F = biggest(v, F); print('mc', len(v), len(F), time.time()-t0, flush=True); np.savez(CA+'base.npz', v=v, F=F)
