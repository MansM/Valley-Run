"""Moving arms: the hands follow throttle and stick, elbows and sleeves follow the hands. Made as shape keys, so film/rig.py only sets numbers (and other programs can use them).
Left:  'Throttle forward' 1 = hand 8 cm further forward than built, 'Throttle back' 1 = 8 cm further back, 'Throttle tipped' 1 = the grip tipped outboard to get over the step to the afterburner.
Right: 'Stick back' and 'Stick right' 1 = hand 1 cm that way. The hands themselves are moved by film/rig.py as stiff parts; only their cuffs bend here."""
import numpy as np, bpy
from body import SH, EL, WR, unit, TS
REACH, SMALL, TIP = .08, .01, 14.                                           # metres, metres, degrees
def slide(*d): return np.eye(3), np.array(d, float)
def tip(deg): a = np.radians(deg); R = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]]); P = np.array((TS.RAIL[0], 0, TS.RAIL[1])); return R, P-R@P          # about the rail in the side wall: the free end goes up
def swing_by(d): a = -d/TS.RADIUS; R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); P = np.array((0, *TS.HUB)); return R, P-R@P          # along the arc of the rail, d metres forward
MOVES = {-1: {'Throttle forward': swing_by(REACH), 'Throttle back': swing_by(-REACH), 'Throttle tipped': tip(TIP)}, 1: {'Stick back': slide(0, -SMALL, 0), 'Stick right': slide(SMALL, 0, 0)}}
def carry(mv, P): return np.asarray(P, float)@mv[0].T+mv[1]
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def swing(a, b):
    """smallest turn that takes direction a to b"""
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float)); v = np.cross(a, b); c = float(a@b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+K+K@K/(1+c)
def elbow(s, w):
    """where the elbow goes when the wrist is at w: both bones keep their length, the elbow moves as little as possible"""
    S, E, W = (np.asarray(q, float) for q in (SH(s), EL[s], WR[s])); a, b = np.linalg.norm(E-S), np.linalg.norm(W-E); d = w-S; L = np.linalg.norm(d); d = d/L; t = (a*a-b*b+L*L)/(2*L); r = np.sqrt(max(a*a-t*t, 0)); c = S+d*t; q = E-c; q = q-d*(q@d); return c+q/np.linalg.norm(q)*r
def bones(s, move):
    S, E, W = (np.asarray(q, float) for q in (SH(s), EL[s], WR[s])); w = carry(move, W); e = elbow(s, w); return S, E, W, w, e, swing(E-S, e-S), swing(W-E, w-e)
def weight(P, s):
    """how much a point belongs to the arm (0 at the body .. 1), and to the forearm"""
    S, E, W = (np.asarray(q, float) for q in (SH(s), EL[s], WR[s])); u, f = unit(E-S), unit(W-E); a, b = (P-S)@u, (P-E)@f; La = np.linalg.norm(E-S); mid = unit(u+f); return ss(.015, .125, a+np.maximum(b, 0)), ss(-.045, .045, (P-E)@mid)
def moved(P, s, move, arm, fore):
    S, E, W, w, e, Ru, Rf = bones(s, move); up = S+(P-S)@Ru.T; lo = e+(P-E)@Rf.T; q = up+(lo-up)*fore[:, None]; return P+(q-P)*arm[:, None]
def relax(x, F, n):
    """soften a value over the surface"""
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); c = np.bincount(E.ravel(), minlength=len(x)).clip(1)
    for _ in range(n): a = np.zeros(len(x)); np.add.at(a, E[:, 0], x[E[:, 1]]); np.add.at(a, E[:, 1], x[E[:, 0]]); x = .5*x+.5*a/c
    return x
def key(o, name, Q):
    if not o.data.shape_keys: o.shape_key_add(name='Basis', from_mix=False)
    k = o.shape_key_add(name=name, from_mix=False); k.slider_min, k.slider_max = -1.5, 1.5; k.data.foreach_set('co', np.asarray(Q, np.float32).ravel()); k.value = 0.
def points(o): v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3).astype(float)
def install(objs, v, F, region, cuffs):
    """objs: every part of the pilot that is not on his head. v, F, region: the flight suit (1 right arm, 2 left arm). cuffs: {hand object: (side, distance behind the wrist per vertex)}"""
    from scipy.spatial import cKDTree; tree = cKDTree(v)
    for s, reg in ((1, 1), (-1, 2)):
        arm, fore = weight(v, s); arm = relax(np.where(region == reg, arm, 0.), F, 14); fore = relax(np.where(region == reg, fore, 0.), F, 4)
        for o in objs:
            if o in cuffs: continue
            P = points(o); d, i = tree.query(P); near = np.where(d < .030, 1., np.clip((.045-d)/.015, 0, 1)); a, f = arm[i]*near, fore[i]
            if a.max() < .02: continue
            for nm, mv in MOVES[s].items(): key(o, nm, moved(P, s, mv, a, f))
        for o, (side, back) in cuffs.items():
            if side != s: continue
            P = points(o); c = ss(-.004, .050, back)                       # the hand is stiff; behind the wrist the glove follows the forearm
            for nm, mv in MOVES[s].items(): Q = (moved(P, s, mv, np.ones(len(P)), np.ones(len(P)))-mv[1])@mv[0]; key(o, nm, P+(Q-P)*c[:, None])
    for o, (side, _) in cuffs.items():
        if side < 0: o['rail'] = [float(q) for q in (*TS.RAIL, TIP, *TS.HUB, TS.RADIUS)]          # film/rig.py moves grip and hand with this
    for s in (1, -1):
        for nm, mv in MOVES[s].items(): S, E, W, w, e, Ru, Rf = bones(s, mv); print(nm, 'elbow moves', np.round(100*(e-E), 1), 'cm; forearm turns %.1f degrees' % np.degrees(np.arccos(np.clip((np.trace(Rf)-1)/2, -1, 1))))
