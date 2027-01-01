"""Echoes of the jet from the land, calculated from our own terrain (game/world/land.py): every piece of ground throws sound back in all directions (Lambert's law). How late, how strong and from where it arrives follows from the ways jet - ground - camera; hidden pieces do not count. Used by mixer.py if "echo" in desk.json is not 0.
ESTIMATES: how much rock and forest throw back (BACK), and that the sound sets out equally strong all round."""
import os, sys, numpy as np
from scipy.signal import butter, sosfilt, resample_poly
HERE = os.path.dirname(os.path.abspath(__file__)); RATE = 12000; HOP = .10; LONG = 4.0; BIN = .01; BACK = .55; WIDE, CELL = 1150., 23.; _land = {}
def land():
    if 'L' not in _land: sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'world')); d = os.getcwd(); import land as L; os.chdir(d); _land['L'] = L
    return _land['L']
def ground(c):
    """heights round a place, once for every kilometre or so"""
    k = tuple(np.round(np.asarray(c[:2])/300).astype(int))
    if k not in _land:
        a = np.arange(-WIDE-400, WIDE+401, CELL); X, Y = np.meshgrid(k[0]*300+a, k[1]*300+a, indexing='ij'); H = land().height(X.ravel(), Y.ravel(), holes=False).reshape(X.shape); gx, gy = np.gradient(H, CELL); _land[k] = (X[0, 0], Y[0, 0], X, Y, H, gx, gy)
    return _land[k]
def at(G, x, y):
    u = np.clip((x-G[0])/CELL, 0, G[4].shape[0]-1.01); v = np.clip((y-G[1])/CELL, 0, G[4].shape[1]-1.01); i, j = u.astype(int), v.astype(int); f, g = u-i, v-j; H = G[4]; return (H[i, j]*(1-f)+H[i+1, j]*f)*(1-g)+(H[i, j+1]*(1-f)+H[i+1, j+1]*f)*g
def ways(S, R, G, c0):
    """from the jet S to the camera R over every piece of ground: delay (s), strength (1 = as loud as straight on from 26 m), horizontal direction it comes from"""
    X, Y, H, gx, gy = (q.ravel() for q in G[2:]); P = np.stack([X, Y, H], 1); k = np.hypot(X-R[0], Y-R[1]) < WIDE; P, gx, gy = P[k], gx[k], gy[k]; n = np.stack([-gx, -gy, 1+0*gx], 1); A = CELL**2*np.linalg.norm(n, axis=1); n /= np.linalg.norm(n, axis=1)[:, None]
    a, b = S-P, R-P; r1, r2 = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1); ci, cr = (a*n).sum(1)/r1, (b*n).sum(1)/r2; ok = (ci > .02) & (cr > .02) & (r1 > 12) & (r2 > 12); P, A, a, b, r1, r2, ci, cr = (q[ok] for q in (P, A, a, b, r1, r2, ci, cr))
    see = np.ones(len(P), bool)
    for f in (.12, .25, .4, .55, .7, .85):
        for d in (a, b): Q = P+d*f; see &= Q[:, 2] > at(G, Q[:, 0], Q[:, 1])-3
    return ((r1+r2)/c0)[see], (26**2*A*ci*cr*BACK/(np.pi*np.maximum(r1, 26)**2*np.maximum(r2, 26)**2))[see], -b[see]
def echoes(shot, sc, loops, gains, pan, SR, seed=0):
    """-> 5.1 for one shot. loops: name -> sound (mono), gains(te) -> name -> strength at the jet"""
    ts = shot.ts; slow = (ts[-1]-ts[0])/(shot.len/SR); t0 = ts[0]-LONG*.9; T = np.arange(t0, ts[-1], HOP); J, C = shot.path(sc.jet, T), shot.path(sc.cam, np.clip(T, ts[0], ts[-1])); C = np.stack([np.interp(T, ts, shot.cam[:, i]) for i in range(3)], 1); n = int(LONG*RATE); m = int(2*HOP*RATE); F = 1 << int(np.ceil(np.log2(n+m))); w = np.hanning(m+1)[:m]
    G = ground(C.mean(0)); N = np.random.default_rng(seed+shot.n).normal(0, 1, (6, n)); out = np.zeros((6, int(shot.len/SR*RATE)+F+m)); g = gains(T+HOP); big = 0
    look = lambda t, A: np.array([np.interp(t, ts, A[:, i]) for i in range(3)])
    for k, t in enumerate(T):
        d, e, b = ways(J[k], C[k], G, shot.c0)
        if not len(d): continue
        late = t+d; on = (late > ts[0]-.3) & (late < ts[-1]+.3) & (d < LONG)
        if not on.any(): continue
        d, e, b = d[on], e[on], b[on]; az = np.arctan2(b@look(t+d.mean(), shot.side), b@look(t+d.mean(), shot.look)); p = pan(az)**2; q = (d/BIN).astype(int); E = np.stack([np.bincount(q, e*p[:, i], int(LONG/BIN)+1)[:int(LONG/BIN)] for i in range(6)]); big = max(big, e.sum())
        ir = N*np.sqrt(np.repeat(E, int(BIN*RATE), 1)[:, :n]/(BIN*RATE)); x = sum(g[h][k]*np.take(s, np.arange(int((t+50000)*RATE) % len(s), int((t+50000)*RATE) % len(s)+m), mode='wrap') for h, s in loops.items())*w
        y = np.fft.irfft(np.fft.rfft(ir, F)*np.fft.rfft(x, F), F); a = int(round((t-ts[0])/slow*RATE)); lo = max(0, -a)
        if lo < F: out[:, a+lo:a+F] += y[:, lo:]
    y = sosfilt(butter(1, 1900/(RATE/2), output='sos'), out[:, :int(shot.len/SR*RATE)+1], axis=1); y = resample_poly(y, SR//RATE, 1, axis=1)[:, :shot.len]; return np.pad(y, ((0, 0), (0, shot.len-y.shape[1]))).T.astype(np.float32), 10*np.log10(big+1e-9)
