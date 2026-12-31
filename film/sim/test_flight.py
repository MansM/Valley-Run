"""Checks the flights of the film's pilot (step 2 of docs/plan.md) and draws build/flight/flight.png.   python film/sim/test_flight.py
Needs film/flight.npz from pilot.py. Version 13 is only read here to compare."""
import math, os, subprocess, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT_ = os.path.dirname(HERE); sys.path[:0] = [HERE, ROOT_]; import folders
import pilot as P, graph, version13 as F, route as R, scene as S, terrain3 as T; from jet import DT
OUT = os.path.join(os.path.dirname(ROOT_), 'build', 'flight'); BAD = []; FOREST = {}; D = np.load(P.OUT); SB = P.SB
def check(ok, what, value): print(f'{"ok  " if ok else "FAIL"}  {what:74} {value}'); ok or BAD.append(what)
def take(nm): return {k[len(nm)+1:]: D[k] for k in D.files if k.startswith(nm+'_')}
# corners of the jet in its own axes: wing tips with missiles, nose, tail pipe, top of the fin, tailplane tips, belly
BODY = np.array([(-5.0, -2.5, 0), (5.0, -2.5, 0), (-5.0, .2, 0), (5.0, .2, 0), (0, 6.6, 0), (0, -7.6, 0), (0, -7.2, 3.1), (-2.9, -7.2, 0), (2.9, -7.2, 0), (0, 1.5, -1.3)])
def corners(f, i):
    w, x, y, z = (f['q'+k][i] for k in 'wxyz'); M = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]); return BODY@M.T+np.array([f['x'][i], f['y'][i], f['z'][i]])
def bridge(f):
    """smallest distances to the piers and to the underside of the deck while the jet is near the bridge"""
    x0 = float(S.cx(S.BY)); side = up = 1e9
    for i in np.where(np.abs(f['y']-S.BY) < 30)[0][::4]:
        c = corners(f, i); near = np.abs(c[:, 1]-S.BY) < 9.5+1
        if near.any(): side = min(side, min(np.abs(c[near, 0]-(x0+p)).min()-5.2 for p in S.PYL))
        near = np.abs(c[:, 1]-S.BY) < 7.5+1
        if near.any(): up = min(up, (S.DECK-2.4-c[near, 2]).min())
    return side, up
def ground(f, q):
    i = np.where(q)[0][::12]; c = np.concatenate([corners(f, k) for k in i]); return float((c[:, 2]-T.height(c[:, 0], c[:, 1])).min())
def trees(f, q):
    """smallest distance above the tree tops under the jet; the film's own forest, everything within 10 m sideways"""
    if not FOREST:
        import film3; from scipy.spatial import cKDTree; p = film3.tree_points(350000); FOREST.update(top=p['z']+np.array([q_[1] for q_ in film3.SPECIES])[p['kind']]*p['scale'], near=cKDTree(np.c_[p['x'], p['y']]))
    i = np.where(q)[0][::24]; low = 1e9
    for k in i:
        c = corners(f, k)
        for j in FOREST['near'].query_ball_point((f['x'][k], f['y'][k]), 10.): low = min(low, c[:, 2].min()-FOREST['top'][j])
    return low
def reversals(s, t, b):
    """seconds from 75 degrees on one side to 75 on the other, for every snap-over"""
    out = []; k = np.where(np.diff(np.sign(b)) != 0)[0]
    for i in k:
        a = i
        while a > 0 and abs(b[a]) < 75 and i-a < 700: a -= 1
        e = i
        while e < len(b)-1 and abs(b[e]) < 75 and e-i < 700: e += 1
        if abs(b[a]) >= 75 and abs(b[e]) >= 75 and b[a]*b[e] < 0 and s[i] < 8200: out.append(float(t[e]-t[a]))
    return out
def main():
    t0 = time.time(); M, L, E, U = (take(k) for k in ('main', 'low', 'exit', 'sun')); s = M['s']; v = (s > 600) & (s < 8800); o = M['off']; old = (F._s > 600) & (F._s < 8800)
    check(o[v].min() >= -13.1 and o[v].max() <= 13.1, 'valley: at most 13.1 m beside the line', f'{o[v].min():.1f} to {o[v].max():.1f} m (version 13 on this stretch: {F._e[old].min():.1f} to {F._e[old].max():.1f})')
    u = s < P.PUSH; check(M['speed'][u].min() >= 235 and M['speed'][u].max() <= 260, 'valley: speed 235 to 260 m/s before the afterburner run', f"{M['speed'][u].min():.0f} to {M['speed'][u].max():.0f} m/s"); u = s < SB+300; check(M['speed'][u].max() <= 285 and M['burner'][(s > SB-300) & u].min() > .9, 'afterburner run: lit from 300 m before the bridge on, at most 285 m/s', f"{np.interp(SB, s, M['speed']):.0f} m/s at the bridge, {M['speed'][u].max():.0f} at 300 m behind it"); r = reversals(s, M['time'], M['bank']); check(len(r) >= 3 and max(r) <= .9, 'valley: every snap-over from 75 to 75 degrees in at most 0.9 s', ', '.join(f'{q:.2f}' for q in r)+' s')
    side, up = bridge(M); check(side > 8 and up > 8, 'bridge: at least 8 m from piers and deck', f'{side:.0f} m beside, {up:.0f} m below the deck'); side, up = bridge(E); check(side > 8 and up > 8, 'bridge, low take: at least 8 m from piers and deck', f'{side:.0f} m beside, {up:.0f} m below the deck')
    for nm, f, q, need in (('valley', M, s < SB+300, 20), ('low take, shot 02', L, (L['s'] > 950) & (L['s'] < 1700), 5), ('exit take, shot 18', E, E['s'] < SB+690, 3)): g = ground(f, q); check(g > need, f'{nm}: lowest part of the jet at least {need} m above ground or river bed', f'{g:.1f} m')
    for nm, f, q in (('valley', M, s < SB+300), ('low take, shot 02', L, (L['s'] > 950) & (L['s'] < 1700)), ('exit take, shot 18', E, E['s'] < SB+690)): g = trees(f, q); check(g > 0, f'{nm}: above every tree within 10 m', 'no trees there' if g > 1e8 else f'{g:.1f} m')
    A = (M, L, E, U); check(max(f['g'].max() for f in A) <= 9 and max(f['alpha'].max() for f in A) <= 25 and max(np.abs(f['p']).max() for f in A) <= 308, 'all takes: 9 g, 25 degrees, 308 degrees a second', f"{max(f['g'].max() for f in A):.1f} g, {max(f['alpha'].max() for f in A):.0f} deg, {max(np.abs(f['p']).max() for f in A):.0f} deg/s")
    import wing_bend as W; w = [100*float(W.lift(n)) for n in (1, 3, 5)]; check(max(abs(a-b) for a, b in zip(w, (7.3, 19.5, 29.7))) < 2 and max(abs(100*float(W.rise(x, y))-c) for x, y, c in ((3.05, -3.68, 11.3), (3.99, -3.84, 21.6), (4.65, -3.95, 29.9))) < 2, 'wings: tip and span as NASA measured, within 2 cm', ', '.join(f'{q:.1f}' for q in w)+' cm at 1, 3 and 5 g')
    from test import LIMITS; check(all(np.abs(np.diff(f[k].astype(float))).max()/DT <= rate*1.01+.6 and np.abs(f[k]).max() <= top+1e-3 for f in A for k, (top, rate) in LIMITS.items()), 'all takes: surfaces inside their travel and speed', '')
    again = {nm: f for nm, f in P.takes()}; d = max(np.abs(again[nm][k]-take(nm)[k]).max() for nm in again for k in 'xyz'); check(d < 1e-6, 'flying again gives the same flight', f'{d:.1e} m')
    j = 1e-3; p, h = P.start(j, j, 150.+j); f = P.fly(P.Valley(P.HIGH, P.OFFS), p, h, 45, until=lambda g: g.s > SB+400); q = np.interp(np.arange(0, 9000, 50), f['s'], f['off'])-np.interp(np.arange(0, 9000, 50), s, o); check(np.abs(q).max() < .5, 'starting 1 mm beside changes the flight by less than 0.5 m', f'{np.abs(q).max():.3f} m')
    th, tp = M['throttle'], M['tipped']; go = np.where((th[1:] >= .785) & (th[:-1] < .785))[0]; dt = float(M['time'][1]-M['time'][0]); w = [int(.4/dt), int(.05/dt)]
    check(len(go) > 0 and all(tp[i-w[1]:i+1].max() > .99 for i in go) and all((np.abs(th[max(0, i-w[0]):i]-.77) < .003).sum()*dt > .15 for i in go), 'throttle: waits at the step and tips the grip before every afterburner', f'{len(go)} times')
    n = {k: 100*(f['burner'] > .02).mean() for k, f in zip(('valley', 'low', 'exit', 'sun'), A)}; print('      afterburner lit: '+', '.join(f'{k} {a:.0f} %' for k, a in n.items())+f"; throttle hand moves between {M['throttle'].min():.2f} and {M['throttle'].max():.2f}"); print(f'      {time.time()-t0:.0f} s of checking')
    # ---- beside version 13, over distance
    NW, OD, TH = graph.NEW, graph.OLD, graph.THIRD; m = (s > 0) & (s < SB+300); k = (F._s > 0) & (F._s < SB+300); X = lambda key: ('new flight', s[m]/1000, M[key][m], NW); Y = lambda a: ('version 13', F._s[k]/1000, a[k], OD); km = 'kilometres along the valley'
    hx = np.array([q/1000 for a, b, u, w in F.HEIGHTS for q in (a, b)]); hy = np.array([q for a, b, u, w in F.HEIGHTS for q in (u, w)])
    P_ = [dict(title='Bank', unit='degrees, + right wing down', x=km, y=(-100, 100), lines=[X('bank'), Y(F._b)]), dict(title='Load', unit='g', x=km, y=(0, 10), lines=[X('g'), Y(F._n)], limits=[(9, 'limit 9')]), dict(title='Beside the valley line', unit='metres, + right', x=km, y=(-20, 20), lines=[X('off'), Y(F._e)]),
          dict(title='Height above the valley floor', unit='metres', x=km, y=(0, 160), lines=[X('high'), ('version 13, set by each shot', hx, hy, OD)]), dict(title='Speed', unit='m/s', x=km, y=(235, 285), lines=[X('speed'), ('version 13', np.array([0, (SB+300)/1000]), np.array([250., 250.]), OD)]), dict(title='Throttle, afterburner and nozzle', unit='percent; nozzle estimated', x=km, y=(0, 105), lines=[('throttle', s[m]/1000, M['throttle'][m]*100, NW), ('nozzle opening', s[m]/1000, M['nozzle'][m]*100, TH)], limits=[(77, 'afterburner above 77')])]
    print('graphs:', graph.sheet(os.path.join(OUT, 'flight.png'), 'The pilot flies the valley, from the start to 300 m behind the bridge', 'Calculated by film/sim/pilot.py, used by the film since version 14.', P_, columns=2, w=840, h=290)); print('\nAll checks passed.' if not BAD else f'\n{len(BAD)} checks failed: '+'; '.join(BAD)); return bool(BAD)
if __name__ == '__main__': sys.exit(main())
