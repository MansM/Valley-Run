"""Stone shapes: cut-plane blocks in a voxel field, abraded, fractured, cracked and pitted, then meshed. No Blender needed."""
import numpy as np, ctypes as C, os, subprocess, sys, time
from scipy.ndimage import gaussian_filter as G
from scipy.spatial import ConvexHull, cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(HERE+'/cache', exist_ok=True)
import os as _os, sys as _sys; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))); _sys.path.append(ROOT_); import cc; SO = cc.shared(HERE+'/rk.c', HERE+'/cache/rk', openmp=True)
os.environ.setdefault('OMP_NUM_THREADS', str(min(8, os.cpu_count() or 2))); K = C.CDLL(SO); fp = lambda a: a.ctypes.data_as(C.POINTER(C.c_float)); ip = lambda a: a.ctypes.data_as(C.POINTER(C.c_int)); lp = lambda a: a.ctypes.data_as(C.POINTER(C.c_int64)); cf, ci, cl = C.c_float, C.c_int, C.c_int64
def P3(a): return np.ascontiguousarray(a, np.float32)
def fbm(p, f, oc=4, gain=.5, mode=0, per=(0, 0), seed=1):
    p = P3(p); o = np.empty(len(p), np.float32); K.fbm(cl(len(p)), fp(p), cf(f), ci(oc), cf(gain), ci(mode), ci(per[0]), ci(per[1]), ci(seed), fp(o)); return o
def worley(p, f, jit=1., per=(0, 0), seed=1):
    p = P3(p); a, b, c = (np.empty(len(p), np.float32) for _ in range(3)); K.worley(cl(len(p)), fp(p), cf(f), cf(jit), ci(per[0]), ci(per[1]), ci(seed), fp(a), fp(b), fp(c)); return a, b, c
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def unit(v): return v/np.linalg.norm(v, axis=-1, keepdims=True)
def dirs(r, n, sep):
    """directions spread over the sphere, irregular but never bunched"""
    D = [];
    while len(D) < n:
        d = unit(r.normal(size=3))
        if all(d@e < np.cos(sep) for e in D): D.append(d)
        else: sep *= .997
    return np.array(D)
#       proportions        planes k     abrade  layers  scars cracks lumps  pits
KIND = [((1.22, 1.02, .80), 15, .110, 5, .0055, 1, 1, .060, .5),
        ((1.85, .90, .74), 14, .100, 5, .0070, 1, 0, .050, .3),
        ((1.38, 1.15, .50), 13, .090, 6, .0045, 0, 1, .045, .8),
        ((1.25, 1.00, .82), 12, .080, 3, .0065, 3, 2, .055, .4),
        ((1.22, .95, .80), 10, .050, 3, .0070, 2, 1, .035, .6),
        ((1.18, .98, .92), 0, .018, 1, .012, 6, 2, .012, .2),
        ((1.45, .84, .98), 0, .016, 1, .020, 7, 2, .012, .1),
        ((1.50, 1.18, .36), 0, .016, 1, .022, 5, 2, .010, .2)]
def field(kind, seed, N=176, ext=1.95, small=False):
    r = np.random.default_rng(seed); (a, b, c), npl, k, ab, lay, nsc, ncr, lump, pits = KIND[kind]; 
    if small: lump, pits, ncr, lay = lump*.75, 0, 0, lay*.6; nsc = nsc if kind >= 5 else 0; ab += kind < 5
    g = np.linspace(-ext, ext, N, dtype=np.float32); vox = 2*ext/(N-1); sh = (N, N, N)
    P = np.empty((N**3, 3), np.float32); X, Y, Z = np.meshgrid(g, g, g, indexing='ij'); P[:, 0], P[:, 1], P[:, 2] = X.ravel(), Y.ravel(), Z.ravel(); del X, Y, Z
    E = np.array([a, b, c]); ang = kind >= 5; Q = P.copy(); wa = .035 if ang else .10
    for i in range(3): Q[:, i] += wa*fbm(P, .9, 3, .5, 0, seed=seed*7+i)
    bed = unit(np.array([.18, .10, 1.]) + r.normal(0, .10 if kind == 7 else .28, 3))                         # foliation / joint direction
    if not ang: n = dirs(r, npl, 1.0); d = np.linalg.norm(n*E, axis=1)*r.uniform(.72, .93, npl)
    else:                                                                              # three joint sets, not square to each other, plus chamfers
        t = unit(np.cross(bed, [.3, 1, .2])); u = np.cross(bed, t); th = r.uniform(-.22, .22, 2); t, u = t*np.cos(th[0])+u*np.sin(th[0]), u*np.cos(th[1])-t*np.sin(th[1])
        n = []; d = []
        for ax, e in ((t, a), (u, b), (bed, c)):
            for sg in (1, -1): m = unit(ax*sg+r.normal(0, .05 if kind == 7 and e == c else .13, 3)); n.append(m); d.append(e*r.uniform(.80, .98))
        for _ in range(4 if kind != 7 else 5):                                             # oblique breaks across corners
            m = unit(r.choice([-1, 1])*t*r.uniform(.4, 1)+r.choice([-1, 1])*u*r.uniform(.4, 1)+r.choice([-1, 1])*bed*r.uniform(.1, .9 if kind != 7 else .25)); n.append(m); d.append(np.linalg.norm([(m@t)*a, (m@u)*b, (m@bed)*c])*r.uniform(.80, .96))
        n, d = np.array(n), np.array(d)
    s = np.zeros(N**3, np.float32)
    for m, e in zip(n, d): s += np.exp(np.clip((Q@m.astype(np.float32)-e)/k, -40, 30))
    f = (k*np.log(s+1e-20)).astype(np.float32); del s
    lt = P@bed.astype(np.float32); LP = P-(lt[:, None]*bed.astype(np.float32))*0; T1 = unit(np.cross(bed, [1., .2, .1])); T2 = np.cross(bed, T1)
    LP = np.stack([P@T1.astype(np.float32)*.16, P@T2.astype(np.float32)*.16, lt+.06*fbm(P, .8, 2, seed=seed+5)], 1)      # squashed coordinates: noise made with them comes out in sheets
    if ang:                                                                             # blocks missing along joints: stepped, re-entrant corners
        for q in range(nsc):
            c0 = unit(r.normal(size=3)*[1, 1, .8 if kind != 7 else .5]); cp = (c0*[a, b, c])@np.array([t, u, bed])*r.uniform(.92, 1.12); hx = r.uniform(.10, .34, 3)*[a, b, c]*(1.35 if q == 0 else 1); ax = [unit(v+r.normal(0, .12, 3)).astype(np.float32) for v in (t, u, bed)]; D = Q-cp.astype(np.float32); D += .03*fbm(P, 3., 3, seed=seed+q*3)[:, None]
            bx = np.maximum(np.maximum(np.abs(D@ax[0])-hx[0], np.abs(D@ax[1])-hx[1]), np.abs(D@ax[2])-hx[2]); f = np.maximum(f, -bx)
        if True:                                                                     # sheets break back by different amounts
            th = .085 if kind == 7 else .17; tt = lt+.02*fbm(P, 1.5, 2, seed=seed+9); u0 = tt/th; L = np.floor(u0).astype(int); u0 -= L; lo_ = L.min(); L -= lo_; of = r.uniform(0, .11 if kind == 7 else .06, L.max()+2).astype(np.float32); bl = ss(1-2.2*vox/th, 1, u0); off = of[L]*(1-bl)+of[L+1]*bl; lat = np.linalg.norm(np.stack([P@T1.astype(np.float32), P@T2.astype(np.float32)], 1), axis=1); f += off*ss(.35, .9, lat)
        J = np.flatnonzero(f < 0); J = P[r.choice(J, 30000)]                                    # chipping: many small flat breaks along every exposed edge
        for m in dirs(r, 34, .35): e = (J@m).max(); D = P@m.astype(np.float32)-np.float32(e-r.uniform(.015, .13))+.018*fbm(P, 2.5, 2, seed=int(r.integers(9999))); f = np.maximum(f, D)
    # abrasion: convex parts lose material (field raised toward its blur), hollows stay
    for i in range(ab): sg = (.10 if not ang else .022)/vox*(1 if i % 2 else .55); f = np.maximum(f, G(f.reshape(sh), sg).ravel()+(.0 if not ang else -.002))
    if not ang:
        for q in range(nsc):                                                               # later spalls: shallow, slightly hollow
            m = unit(r.normal(size=3)*[1, 1, .7]); R_ = r.uniform(1.6, 3.2); top = np.linalg.norm(m*E)*r.uniform(.74, .84); D = Q-(m*(top+R_)).astype(np.float32); sp = R_-np.linalg.norm(D, axis=1)+.02*fbm(P, 3., 4, .55, 1, seed=seed+31+q); k2 = .022; w = np.clip((f-sp)/k2, -1, 1); f = np.where(np.abs(f-sp) < k2, np.maximum(f, sp)+k2*(1-np.abs(w))**2*.25, np.maximum(f, sp))
        f = np.maximum(f, G(f.reshape(sh), .02/vox).ravel())
    f -= lump*fbm(P, 1.5, 3, .5, seed=seed+11)*1.6
    f -= lump*.24*fbm(P, 5., 3, .5, seed=seed+12)
    hard = fbm(LP, 9., 4, .6, seed=seed+13); f -= lay*hard*2.2*(.5+.9*ss(-.2, .3, fbm(P, .9, 2, seed=seed+14)))                                 # differential weathering of foliation
    if ang: rg = fbm(P+LP*.6, 3.2, 5, .55, 1, seed=seed+15); f -= .016*(rg-.45); st = fbm(LP*np.array([2.2, 2.2, 1.], np.float32), 7., 3, .6, 1, seed=seed+16); f -= .012*(st-.45)             # hackly fracture faces
    cr = np.zeros(N**3, np.float32)
    for q in range(ncr):                                                                 # cracks: warped planes, opening and closing along their length
        m = unit((bed if q == 0 and kind in (3, 7, 6) else r.normal(size=3))+r.normal(0, .2, 3)); e = r.uniform(-.25, .25); D = P@m.astype(np.float32)-e+.07*fbm(P, 1.6, 4, .55, seed=seed+41+q); D += .02*fbm(P, 6., 3, .6, seed=seed+45+q); wd = .015*(.35+.9*ss(-.25, .3, fbm(P, 1.6, 2, seed=seed+51+q))); on = ss(-.02, .16, fbm(P, 1.1, 2, seed=seed+61+q)); h = np.exp(-(D/wd)**2)*on; cr = np.maximum(cr, h); f += .048*h; f += .012*np.exp(-(D/.05)**2)*on
    F1, _, cid = worley(P+.03*fbm(P, 6., 2, seed=seed+71)[:, None], 7., 1., seed=seed+72); pm = ss(-.05, .35, fbm(P, 1.4, 2, seed=seed+73)); f += pits*.045*ss(.42, .10, F1)*pm*(cid > .45)
    f -= .0075*fbm(P, 15., 3, .6, seed=seed+74)*2; f -= (0 if small else .0045)*(fbm(P, 28., 2, .6, 1, seed=seed+75)-.45)
    F = f.reshape(sh); cav = (F-G(F, .045/vox))                                              # + convex, - hollow
    return F, cav, cr.reshape(sh), g, vox, bed
def mesh(kind, seed, N=176, small=False):
    from skimage.measure import marching_cubes, label
    F, cav, cr, g, vox, bed = field(kind, seed, N, small=small); lab = label(F < 0); keep = np.argmax(np.bincount(lab.ravel())[1:])+1; F = np.where((lab == keep) | (F >= 0), F, .01)
    v, t, _, _ = marching_cubes(F, 0.); from scipy.ndimage import map_coordinates as mc
    sm = G(F, 1.0); nr = np.stack([mc(d, v.T, order=1) for d in np.gradient(sm)], 1); nr = unit(nr); cv = mc(cav, v.T, order=1); ck = mc(cr, v.T, order=1); v = v*vox+g[0]
    A, B, Cc = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; vol = np.einsum('ij,ij->i', A, np.cross(B, Cc))/6
    if vol.sum() < 0: t = t[:, ::-1]; A, B, Cc = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; vol = -vol
    com = (vol[:, None]*(A+B+Cc)/4).sum(0)/vol.sum(); v = v-com; ar = np.linalg.norm(np.cross(B-A, Cc-A), axis=1)/2; rc = np.linalg.norm((A+B+Cc)/3-com, axis=1); v /= (ar*rc).sum()/ar.sum()
    h = ConvexHull(v); q = h.equations; i = np.argmin(-q[:, 3]); dn = q[i, :3]                                                  # hull face nearest the centre of mass = most stable rest
    z = np.array([0, 0, -1.]); w = np.cross(dn, z); s_, c_ = np.linalg.norm(w), dn@z; Kx = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); M = np.eye(3)+Kx+Kx@Kx*((1-c_)/max(s_*s_, 1e-12)) if s_ > 1e-6 else np.diag([1, 1, 1.]) if c_ > 0 else np.diag([1, -1, -1.])
    v, nr = v@M.T, nr@M.T; xy = v[:, :2]-v[:, :2].mean(0); th = np.arctan2(*np.linalg.eigh(xy.T@xy)[1][:, 1][::-1]); c_, s_ = np.cos(-th), np.sin(-th); M = np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]]); return dict(v=(v@M.T).astype(np.float32), t=t.astype(np.int32), n=(nr@M.T).astype(np.float32), cav=cv.astype(np.float32), cr=ck.astype(np.float32))
SEEDS = [12, 23, 35, 47, 59, 61, 74, 85]
if __name__ == '__main__':
    which = [int(q) for q in sys.argv[1].split(',')] if len(sys.argv) > 1 else range(8)
    for i in which: t0 = time.time(); m = mesh(i, SEEDS[i], int(sys.argv[2]) if len(sys.argv) > 2 else 176); np.savez(f'{HERE}/cache/raw_{i}.npz', **m); print(i, len(m['t']), 'size', np.ptp(m['v'], 0).round(2), 'zmin', m['v'][:, 2].min().round(2), 'cav', np.percentile(m['cav'], [2, 50, 98]).round(4), round(time.time()-t0, 1), 's', flush=True)
