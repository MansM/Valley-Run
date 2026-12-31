"""Small numpy mesh toolkit: parts, lofts, revolved bodies, conforming patches.

Coordinates inside this package are (FS, BL, WL). to_model() converts to the
model frame used by Blender and Unreal: X forward, Y left, Z up, origin at the
wing quarter-MAC point.
"""
import numpy as np
from . import spec as S


def to_model(p):
    p = np.asarray(p, float)
    return np.stack([S.ORIGIN_FS - p[..., 0], p[..., 1], p[..., 2] - S.ORIGIN_WL], -1)


def pchip(knots):
    """Monotone cubic interpolator (Fritsch-Carlson) through (x, y) knots."""
    k = np.asarray(knots, float)
    x, y = k[:, 0], k[:, 1]
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.zeros_like(y)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1])
        i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, len(x) - 2)
        t = (q - x[i]) / h[i]
        return ((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * m[i]
                + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
    return f


class Part:
    """Polygon soup with one material and one bone. uv is per face corner."""

    def __init__(self, name, mat, bone='root', smooth=True):
        self.name, self.mat, self.bone, self.smooth = name, mat, bone, smooth
        self.v, self.f, self.uv = [], [], []

    def add(self, verts, faces, uvs):
        base = len(self.v)
        self.v.extend(np.asarray(verts, float).reshape(-1, 3).tolist())
        for face, uv in zip(faces, uvs):
            idx = [base + i for i in face]
            # drop corners collapsed onto the same vertex position
            keep = [n for n in range(len(idx))
                    if np.abs(np.subtract(self.v[idx[n]], self.v[idx[n - 1]])).max() > 1e-6]
            if len(keep) >= 3:
                self.f.append([idx[n] for n in keep])
                self.uv.append([tuple(uv[n]) for n in keep])
        return self

    def grid(self, P, UV, flip=False):
        """Quad grid. P is (ni, nj, 3), UV is (ni, nj, 2)."""
        P, UV = np.asarray(P, float), np.asarray(UV, float)
        ni, nj = P.shape[:2]
        faces, uvs = [], []
        for i in range(ni - 1):
            for j in range(nj - 1):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                if flip:
                    q = q[::-1]
                faces.append([a * nj + b for a, b in q])
                uvs.append([UV[a, b] for a, b in q])
        return self.add(P, faces, uvs)

    def fan(self, ring, uv, flip=False, centre=None):
        """Cap a closed ring with triangles to its centroid."""
        ring = np.asarray(ring, float)
        c = ring.mean(0) if centre is None else np.asarray(centre, float)
        n = len(ring)
        faces = [[i, (i + 1) % n, n] for i in range(n)]
        if flip:
            faces = [f[::-1] for f in faces]
        return self.add(np.vstack([ring, c]), faces, [[uv] * 3] * n)

    def mirrored(self, name, bone=None, uvmap=None):
        q = Part(name, self.mat, bone or self.bone, self.smooth)
        q.v = [[a, -b, c] for a, b, c in self.v]
        q.f = [f[::-1] for f in self.f]
        q.uv = [[(uvmap(u) if uvmap else u) for u in uv[::-1]] for uv in self.uv]
        return q

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def welded(self, tol=1e-5):
        """(verts, faces) with coincident vertices merged; for topology tests."""
        v = np.round(np.asarray(self.v) / tol).astype(np.int64)
        _, first, inv = np.unique(v, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        return np.asarray(self.v)[first], [[int(inv[i]) for i in f] for f in self.f]


def frame(axis, up=(0, 0, 1)):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    s = np.cross(up, a)
    if np.linalg.norm(s) < 1e-6:
        s = np.cross((0, 1, 0), a)
    s /= np.linalg.norm(s)
    return a, s, np.cross(a, s)


def revolve(part, origin, axis, profile, seg, uvf, flip=False, squash=1.0, up=(0, 0, 1)):
    """Sweep (distance, radius) points round an axis. uvf(k, t) -> uv, t in 0..1."""
    a, s, u = frame(axis, up)
    th = np.linspace(0, 2 * np.pi, seg + 1)
    P, UV = [], []
    for k, (d, r) in enumerate(profile):
        ring = (np.asarray(origin) + a * d + np.outer(np.cos(th), u) * r * squash
                + np.outer(np.sin(th), s) * r)
        P.append(ring)
        UV.append([uvf(k, t) for t in th / (2 * np.pi)])
    return part.grid(np.array(P), np.array(UV), not flip)       # default faces outward


def tube(part, a, b, r0, r1=None, seg=10, uv=(0, 0), caps=True):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    r1 = r0 if r1 is None else r1
    prof = [(0, r0), (L, r1)]
    if caps:
        prof = [(0, 0)] + prof + [(L, 0)]
    return revolve(part, a, b - a, prof, seg, lambda k, t: uv)


def box(part, centre, half, uv=(0, 0), R=None):
    c, h = np.asarray(centre, float), np.asarray(half, float)
    pts = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h
    if R is not None:
        pts = pts @ np.asarray(R).T
    faces = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return part.add(pts + c, faces, [[uv] * 4] * 6)


def patch(part, surf, corners, nu, nv, lift, uv, skirt=0.03, uvrect=None):
    """Raised patch lying on a surface.

    surf(a, b) -> (point, outward normal). corners are 4 (a, b) pairs in order.
    The rim is folded back into the surface so no gap shows."""
    c = np.asarray(corners, float)
    s, t = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)
    P, UV = np.zeros((nu + 1, nv + 1, 3)), np.zeros((nu + 1, nv + 1, 2))
    N = np.zeros_like(P)
    for i, u in enumerate(s):
        for j, w in enumerate(t):
            ab = (1 - u) * ((1 - w) * c[0] + w * c[3]) + u * ((1 - w) * c[1] + w * c[2])
            p, n = surf(*ab)
            N[i, j] = n
            P[i, j] = np.asarray(p) + np.asarray(n) * lift
            UV[i, j] = uv if uvrect is None else (
                uvrect[0] + (uvrect[2] - uvrect[0]) * u, uvrect[1] + (uvrect[3] - uvrect[1]) * w)
    # keep the winding consistent with the outward normal
    e = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])
    flip = np.dot(e, N[0, 0]) < 0
    part.grid(P, UV, flip)
    rim = np.concatenate([P[:, 0], P[-1, 1:], P[-2::-1, -1], P[0, -2:0:-1]])
    rn = np.concatenate([N[:, 0], N[-1, 1:], N[-2::-1, -1], N[0, -2:0:-1]])
    ruv = np.concatenate([UV[:, 0], UV[-1, 1:], UV[-2::-1, -1], UV[0, -2:0:-1]])
    rim, rn, ruv = (np.vstack([q, q[:1]]) for q in (rim, rn, ruv))
    part.grid(np.stack([rim, rim - rn * skirt]), np.stack([ruv, ruv]), not flip)
    return part
