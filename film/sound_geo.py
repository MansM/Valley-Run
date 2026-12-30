"""Where the jet and the camera are, on a fine clock, for sound.py:  python sound_geo.py geo.npz geo.json"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shots3 as Q3, fly_shots as FS, flight as F, rig, numpy as np; Q = Q3.Q; G = {}
for nm, d, st, l, dof, ex, show, fn in FS.get(Q):
    ts = np.arange(-3., d+.2, 1/120); J = []; C = []; R = []; N = []; P = []; FW = []; BU = []; SH = []; TH = []; TP = []; ok = 0
    for t in ts:
        try: j, _, _ = fn(t, t/d); u = min(max(t, 0), d); c = fn(u, u/d)[1]; row = tuple(j.translation), tuple(j.to_3x3().col[1]), tuple(c.translation), tuple(c.to_3x3().col[0]), *(lambda S: (S['n'], S['p'], S['burner'], S['buffet'], S['throttle'], S['tipped']))(FS.state(nm, t)); ok += 1
        except Exception: row = (np.nan,)*3, (np.nan,)*3, (np.nan,)*3, (np.nan,)*3, 1, 0, 0, 0, 0, 0   # before the start of the route
        for a, b in zip((J, FW, C, R, N, P, BU, SH, TH, TP), row): a.append(b)
    G.update({f'{nm}_t': ts, f'{nm}_j': np.array(J), f'{nm}_c': np.array(C), f'{nm}_r': np.array(R), f'{nm}_f': np.array(FW), f'{nm}_n': np.array(N), f'{nm}_p': np.array(P), f'{nm}_b': np.array(BU), f'{nm}_u': np.array(SH), f'{nm}_h': np.array(TH), f'{nm}_i': np.array(TP)}); print(nm, d, ok, len(ts))
np.savez(sys.argv[1], **G); json.dump(dict(breaths=rig.BREATHS['main'], shots=[(s[0], s[1]) for s in FS.get(Q)], start=FS.START), open(sys.argv[2], 'w'))
