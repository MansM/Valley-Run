"""Signed distance helpers, marching cubes, remeshing and the C cloth solver bridge for the pilot."""
import os as _os, sys as _sys; ROOT_ = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))), 'film'); _sys.path.append(ROOT_); import cc
import numpy as np, ctypes, os, subprocess
from skimage import measure
HERE = os.path.dirname(os.path.abspath(__file__)); CA = HERE+'/cache/'; os.makedirs(CA, exist_ok=True)
A = lambda *p: np.array(p, np.float32)
def ln(v): return np.sqrt((v*v).sum(-1))
def unit(v): v = np.asarray(v, np.float64); return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def smin(a, b, k):
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a, b, k): return -smin(-a, -b, k)
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def cone(p, a, b, r1, r2):
    """tapered capsule"""
    a = np.asarray(a, np.float32); b = np.asarray(b, np.float32); ba = b-a; pa = p-a; h = np.clip(pa@ba/float(ba@ba), 0, 1); return ln(pa-h[..., None]*ba)-(r1+(r2-r1)*h)
def ball(p, c, r): return ln(p-np.asarray(c, np.float32))-r
def ell(p, c, r, R=None):
    q = p-np.asarray(c, np.float32)
    if R is not None: q = q@np.asarray(R, np.float32)     # columns = local axes
    r = np.asarray(r, np.float32); k0 = ln(q/r); k1 = ln(q/(r*r)); return k0*(k0-1)/np.maximum(k1, 1e-9)
def rbox(p, c, h, r, R=None):
    q = p-np.asarray(c, np.float32)
    if R is not None: q = q@np.asarray(R, np.float32)
    d = np.abs(q)-(np.asarray(h, np.float32)-r); return ln(np.maximum(d, 0))+np.minimum(d.max(-1), 0)-r
def grid(f, lo, hi, h, slab=24):
    lo = np.asarray(lo, float); n = np.ceil((np.asarray(hi)-lo)/h).astype(int)+1; D = np.empty(n, np.float32); y, z = np.meshgrid(lo[1]+h*np.arange(n[1]), lo[2]+h*np.arange(n[2]), indexing='ij')
    for i in range(0, n[0], slab):
        x = lo[0]+h*np.arange(i, min(i+slab, n[0])); P = np.empty((len(x), n[1], n[2], 3), np.float32); P[..., 0] = x[:, None, None]; P[..., 1] = y; P[..., 2] = z; D[i:i+len(x)] = f(P.reshape(-1, 3)).reshape(P.shape[:3])
    return D, lo, h
def grad(f, p, e=4e-4):
    g = np.stack([f(p+d)-f(p-d) for d in np.eye(3, dtype=np.float32)*e], -1)/(2*e); return g
def surf(f, lo, hi, h, iso=0., snap=3):
    D, o, h = grid(f, lo, hi, h); v, F, _, _ = measure.marching_cubes(D, iso); v = (v*h+o).astype(np.float32); F = F.astype(np.int32)
    v = project(f, v, iso, snap); return v, F[:, ::-1] if vol(v, F) < 0 else F
def project(f, v, iso=0., k=3):
    for _ in range(k):
        g = grad(f, v); d = f(v)-iso; v = (v-g*(d/np.maximum((g*g).sum(-1), .15))[:, None]).astype(np.float32)
    return v
def vol(v, F): a, b, c = v[F[:, 0]], v[F[:, 1]], v[F[:, 2]]; return float((a*np.cross(b, c)).sum())
def keep_faces(v, F, m):
    F = F[m]; u, i = np.unique(F, return_inverse=True); return v[u], i.reshape(F.shape).astype(np.int32), u
def clip(v, F, phi, extra=()):
    """keep phi<0, cutting triangles exactly on phi=0; extra = per-vertex arrays to interpolate"""
    phi = np.where(np.abs(phi) < 1e-7, -1e-7, phi).astype(float); s = phi > 0; k = s[F].sum(1); out = [F[k == 0]]; nv = len(v); E = {}; P = []; 
    A2 = []
    def cut(a, b):
        key = (min(a, b), max(a, b))
        if key not in E: E[key] = nv+len(P); t = phi[key[0]]/(phi[key[0]]-phi[key[1]]); P.append((key[0], key[1], t))
        return E[key]
    for f in F[(k == 1) | (k == 2)]:
        f = list(f); m = [s[i] for i in f]
        if sum(m) == 1: i = m.index(True); a, b, c = f[i], f[(i+1) % 3], f[(i+2) % 3]; p, q = cut(a, b), cut(a, c); A2 += [(p, b, c), (p, c, q)]
        else: i = m.index(False); a, b, c = f[i], f[(i+1) % 3], f[(i+2) % 3]; A2.append((a, cut(a, b), cut(a, c)))
    if A2: out.append(np.array(A2, np.int32))
    F2 = np.vstack(out); I = np.array([(p[0], p[1]) for p in P], int).reshape(-1, 2); t = np.array([p[2] for p in P]).reshape(-1, 1); L = [v]+list(extra); R = []
    for x in L: y = x.reshape(len(x), -1).astype(float); y = np.vstack([y, y[I[:, 0]]*(1-t)+y[I[:, 1]]*t]); R.append(y.reshape((-1,)+x.shape[1:]))
    u, j = np.unique(F2, return_inverse=True); return [R[0][u].astype(np.float32), j.reshape(F2.shape).astype(np.int32)]+[x[u] for x in R[1:]]
def loops(F):
    """ordered boundary loops"""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); k = set(map(tuple, e[:, ::-1])); nx = {a: b for a, b in map(tuple, e) if (a, b) not in k}; L = []
    while nx:
        a, b = nx.popitem(); q = [a]
        while b in nx: q.append(b); b = nx.pop(b)
        L.append(np.array(q))
    return sorted(L, key=len, reverse=True)
def biggest(v, F):
    import scipy.sparse as sp, scipy.sparse.csgraph as cg
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]); _, l = cg.connected_components(sp.coo_matrix((np.ones(len(e)), e.T), shape=(len(v),)*2)); b = np.bincount(l[F[:, 0]]).argmax(); return keep_faces(v, F, l[F[:, 0]] == b)[:2]
def remesh(v, F, L, it=6):
    import pymeshlab as pm
    m = pm.MeshSet(verbose=False); m.add_mesh(pm.Mesh(v.astype(np.float64), F)); m.meshing_isotropic_explicit_remeshing(targetlen=pm.PureValue(L), iterations=it, adaptive=False, checksurfdist=False); q = m.current_mesh(); return q.vertex_matrix().astype(np.float32), q.face_matrix().astype(np.int32)
def decimate(v, F, n):
    import pymeshlab as pm
    m = pm.MeshSet(verbose=False); m.add_mesh(pm.Mesh(v.astype(np.float64), F)); m.meshing_decimation_quadric_edge_collapse(targetfacenum=int(n), preservenormal=True, preserveboundary=True, boundaryweight=2.); q = m.current_mesh(); return q.vertex_matrix().astype(np.float32), q.face_matrix().astype(np.int32)
def normals(v, F):
    n = np.cross(v[F[:, 1]]-v[F[:, 0]], v[F[:, 2]]-v[F[:, 0]]); N = np.zeros_like(v)
    for k in range(3): np.add.at(N, F[:, k], n)
    return unit(N).astype(np.float32)
def edges(F): e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); return np.unique(e, axis=0).astype(np.int32)
def bends(F):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); o = np.concatenate([F[:, 2], F[:, 0], F[:, 1]]); k = np.sort(E, 1); i = np.lexsort((k[:, 1], k[:, 0])); k = k[i]; o = o[i]; s = (k[1:] == k[:-1]).all(1); return np.stack([o[:-1][s], o[1:][s]], 1).astype(np.int32)
def smooth(v, F, it, lam=.5, mu=-.52):
    import scipy.sparse as sp
    e = edges(F); n = len(v); M = sp.coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); M = sp.diags(1/np.maximum(np.asarray(M.sum(1)).ravel(), 1))@M; v = v.astype(np.float64)
    for _ in range(it): v = v+lam*(M@v-v); v = v+mu*(M@v-v)
    return v.astype(np.float32)
_L = None
def lib():
    global _L
    if _L is None:
        so = cc.shared(HERE+'/cloth.c', CA+'cloth')
        _L = ctypes.CDLL(so)
    return _L
def cloth(v, F, rest, D, lo, h, dmin, dmax, w=None, steps=200, iters=8, grav=(0, 0, -9.8), kb=.15, comp=.6, dt=.01, damp=.02, seed=1, fric=.4):
    """position based cloth: stretch, softer compression, bending, distance-field contact with a per-vertex gap range"""
    E = edges(F); B = bends(F); r = rest(E).astype(np.float32); rb = rest(B).astype(np.float32); rng = np.random.default_rng(seed); i = rng.permutation(len(E)); E, r = E[i], r[i]; i = rng.permutation(len(B)); B, rb = B[i], rb[i]
    x = np.ascontiguousarray(v, np.float32).copy(); w = np.ones(len(v), np.float32) if w is None else w.astype(np.float32); f = lambda a: a.ctypes.data_as(ctypes.c_void_p); D = np.ascontiguousarray(D, np.float32)
    dmin = np.broadcast_to(np.float32(dmin), len(v)).copy(); dmax = np.broadcast_to(np.float32(dmax), len(v)).copy(); g = np.array(grav, np.float32); o = np.array(lo, np.float32); n = np.array(D.shape, np.int32); E = np.ascontiguousarray(E); B = np.ascontiguousarray(B)
    c = ctypes.c_float; lib().cloth(f(x), f(w), len(v), f(E), f(r), len(E), f(B), f(rb), len(B), f(D), f(n), f(o), c(h), f(dmin), f(dmax), f(g), steps, iters, c(kb), c(comp), c(dt), c(damp), c(fric)); return x
