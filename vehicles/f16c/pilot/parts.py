"""Small modelling kit: parts are plain arrays until the scene is assembled."""
from sdf import *
from scipy.interpolate import CubicSpline as CS
PARTS = []
def add(name, v, F, mat, group='body', uv=None, sharp=None, attrs=None, w=None, smooth=True):
    PARTS.append(dict(name=name, v=np.asarray(v, np.float32), F=np.asarray(F, np.int32), mat=mat, group=group, uv=None if uv is None else np.asarray(uv, np.float32), sharp=sharp, attrs=attrs or {}, w=w, smooth=smooth)); return PARTS[-1]
def quads(n, m, cu=False, cv=False):
    """n rows, m columns"""
    i, j = np.meshgrid(np.arange(n-(not cu)), np.arange(m-(not cv)), indexing='ij'); i, j = i.ravel(), j.ravel(); i1, j1 = (i+1) % n, (j+1) % m; return np.stack([i*m+j, i*m+j1, i1*m+j1, i1*m+j], 1).astype(np.int32)
def quv(n, m, U, V, cu=False, cv=False, pu=0., pv=0.):
    """per-corner UV for quads(); U rows, V columns, with a period for closed directions"""
    F = quads(n, m, cu, cv); i, j = F//m, F % m; Un, Vn = np.broadcast_to(np.asarray(U, float), (n, m)), np.broadcast_to(np.asarray(V, float), (n, m)); a = Un[i, j].copy(); b = Vn[i, j].copy()
    if cu: a[(i == 0) & (i.max(1, keepdims=True) == n-1)] += pu
    if cv: b[(j == 0) & (j.max(1, keepdims=True) == m-1)] += pv
    return np.stack([a, b], -1).reshape(-1, 2)
def flip(F): return F[:, ::-1]
def orient(v, F, out=None):
    """make faces point away from the centre"""
    c = v.mean(0) if out is None else np.asarray(out); a = v[F]; n = np.cross(a[:, 2]-a[:, 0], a[:, 3 if F.shape[1] == 4 else 1]-a[:, 1 if F.shape[1] == 4 else 0]); s = (n*(a.mean(1)-c)).sum(); return F if (s > 0) == (F.shape[1] == 4) or F.shape[1] == 3 and s < 0 else flip(F)
def spline(pts, n, closed=False, even=True):
    P = np.array(pts, float); P = np.vstack([P, P[:1]]) if closed else P; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; c = CS(L, P, bc_type='periodic' if closed else 'natural'); q = c(np.linspace(0, L[-1], 1200))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = np.linspace(0, s[-1], n+1)[:-1] if closed else np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, q[:, k]) for k in range(3)], 1)
def arclen(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
def frames(P, up=None, closed=False):
    T = unit(np.roll(P, -1, 0)-np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))
    if up is not None and np.ndim(up) == 2: N = np.asarray(up, float); N = unit(N-(N*T).sum(1, keepdims=True)*T); return T, N, np.cross(T, N)
    u = np.array(up if up is not None else (0, 0, 1.)); u = u if abs(u@T[0]) < .95 else np.array((0, 1., .1)); N = [unit(u-(u@T[0])*T[0])]
    for t in T[1:]: N.append(unit(N[-1]-(N[-1]@t)*t))
    N = np.array(N); return T, N, np.cross(T, N)
def sweep(P, sec, up=None, closed=False, scale=None, caps=True):
    """sec: (m,2) offsets along (binormal, normal); scale (n,) or (n,2)"""
    T, N, B = frames(P, up, closed); sec = np.asarray(sec, float); n, m = len(P), sec.shape[-2]; S = np.broadcast_to(sec, (n, m, 2)).copy()
    if scale is not None: sc = np.asarray(scale, float); S = S*(sc[:, None, None] if sc.ndim == 1 else sc[:, None, :])
    v = (P[:, None]+S[..., :1]*B[:, None]+S[..., 1:]*N[:, None]).reshape(-1, 3); F = quads(n, m, closed, True); per = np.linalg.norm(np.diff(np.vstack([sec, sec[:1]]) if sec.ndim == 2 else sec[0], axis=0), axis=1); a = np.r_[0, np.cumsum(per)][:m]; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; uv = quv(n, m, u[:, None], a[None], closed, True, u[-1]+np.linalg.norm(P[0]-P[-1]), per.sum())
    if caps and not closed:
        k = len(v); v = np.vstack([v, P[:1], P[-1:]]); j = np.arange(m); j1 = (j+1) % m; F = np.vstack([F, np.stack([np.full(m, k), j1, j, j], 1), np.stack([np.full(m, k+1), (n-1)*m+j, (n-1)*m+j1, (n-1)*m+j1], 1)]); uv = np.vstack([uv, np.zeros((8*m, 2))])
    return v, F, uv
def circ(r, m=16, ry=None): a = np.linspace(0, 2*np.pi, m, endpoint=False); return np.stack([r*np.cos(a), (ry or r)*np.sin(a)], 1)
def rrect(w, h, r, k=3):
    """rounded rectangle section, width w (binormal), height h (normal)"""
    q = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)): q += [(cx+r*np.cos(np.radians(a0+t)), cy+r*np.sin(np.radians(a0+t))) for t in np.linspace(0, 90, k)]
    return np.array(q)
def strap_sec(w, h, k=9):
    x = np.linspace(-w/2, w/2, k); e = h/2*np.ones(k); e[0] = e[-1] = h*.18; e[1] = e[-2] = h*.46; return np.vstack([np.stack([x[::-1], e], 1), np.stack([x, -e], 1)])
def tube(name, P, r, mat, group='body', m=12, scale=None, up=None, **k): v, F, uv = sweep(np.asarray(P, float), circ(r, m), up, scale=scale); return add(name, v, F, mat, group, uv, **k)
def basis(axis, up=(0, 0, 1)): z = unit(axis); u = np.array(up, float); u = u if abs(u@z) < .97 else np.array((0, 1., 0)); x = unit(np.cross(u, z)); return np.stack([x, np.cross(z, x), z], 1)   # columns
def lathe(name, c, axis, prof, mat, group='body', m=40, sharp=35, up=(0, 0, 1), knurl=None):
    R = basis(axis, up); a = np.linspace(0, 2*np.pi, m, endpoint=False); prof = np.array(prof, float); r = np.repeat(prof[:, :1], m, 1)
    if knurl: r = r*(1+knurl[1]*np.where(np.abs(np.diff(prof[:, 1], prepend=prof[0, 1]))[:, None] >= 0, 1, 0)*knurl[2][:, None]*np.sign(np.sin(a*knurl[0]))[None])
    q = np.stack([r*np.cos(a), r*np.sin(a), np.repeat(prof[:, 1:], m, 1)], -1).reshape(-1, 3); v = q@R.T+np.asarray(c, float); F = quads(len(prof), m, False, True); s = quv(len(prof), m, prof[:, 1:], a[None]*prof[:, 0].max(), False, True, 0, 2*np.pi*prof[:, 0].max()); return add(name, v, F, mat, group, s, sharp)
def cube(name, c, size, mat, group='body', R=None, r=.002, seg=3):
    """rounded box (superquadric-free: subdivided cube pushed to a rounded box)"""
    h = np.array(size, float)/2; r = min(r, h.min()*.98); a = np.unique(np.r_[np.linspace(-1, -1+1e-3, 1), np.linspace(0, 1, seg+1)]); V = []; Fs = []; k = 0
    g = [np.unique(np.round(np.r_[-h[i], -h[i]+r*(1-np.cos(np.linspace(0, np.pi/2, seg+1))), h[i]-r*(1-np.cos(np.linspace(0, np.pi/2, seg+1)))], 7)) for i in range(3)]
    for ax in range(3):
        u, w = (ax+1) % 3, (ax+2) % 3; U, W = np.meshgrid(g[u], g[w], indexing='ij')
        for s in (-1, 1): p = np.zeros(U.shape+(3,)); p[..., ax] = s*h[ax]; p[..., u] = U; p[..., w] = W; V.append(p.reshape(-1, 3)); f = quads(*U.shape)+k; Fs.append(f if s > 0 else flip(f)); k += U.size
    v = np.vstack(V); F = np.vstack(Fs); i = np.clip(v, -(h-r), h-r); d = v-i; v = i+unit(d)*r*(np.linalg.norm(d, axis=1, keepdims=True) > 1e-9)
    key = np.round(v*1e6).astype(np.int64); _, ui, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); v = v[ui]; F = inv.ravel()[F]; v = v@(np.eye(3) if R is None else np.asarray(R)).T+np.asarray(c, float); return add(name, v, F, mat, group, sharp=40)
def merge(name, L, mat=None, group=None):
    """join parts that share a material"""
    v = np.vstack([p['v'] for p in L]); o = np.cumsum([0]+[len(p['v']) for p in L]); F = np.vstack([np.where(True, (p['F'] if p['F'].shape[1] == 4 else np.c_[p['F'], p['F'][:, 2]])+k, 0) for p, k in zip(L, o)]); return v, F
def march(f, dirs, c, r0=.02, r1=.26, n=60):
    """distance from c to the surface f=0 along each direction"""
    a = np.full(len(dirs), r0); b = np.full(len(dirs), r1); c = np.asarray(c, np.float32); d = dirs.astype(np.float32); t = np.linspace(r0, r1, 40); lo = a.copy(); hi = b.copy(); done = np.zeros(len(d), bool); 
    for i in range(1, len(t)): m = ~done; q = f(c+d*t[i]) > 0; new = m & q; lo[new] = t[i-1]; hi[new] = t[i]; done |= new
    for _ in range(22): m = (lo+hi)/2; q = f(c+d*m[:, None].astype(np.float32)) > 0; hi = np.where(q, m, hi); lo = np.where(q, lo, m)
    return (lo+hi)/2
def noise3(p, f, seed=0, oct=3, gain=.5):
    from scipy.ndimage import map_coordinates
    g = np.random.default_rng(seed).standard_normal((32, 32, 32)); o = np.zeros(len(p)); a = 1.; q = np.asarray(p, float)*f+17.3
    for _ in range(oct): o += a*map_coordinates(g, q.T, order=3, mode='grid-wrap'); q = q*2.03+5.1; a *= gain
    return o
