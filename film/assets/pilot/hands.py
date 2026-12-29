"""Gloved hands closed round the grips. Local frame: grip axis = z, y forward, x outboard; built for the right hand and mirrored."""
from parts import *
from body import GRIP, WR, EL, unit
def pol(a, r, z): a = np.radians(a); return np.array((r*np.cos(a), r*np.sin(a), z))
LEAN = {1: 6., -1: 10.}      # degrees the grips lean forward
ROLL = {1: 0., -1: 55.}      # degrees the handle is tipped inboard: the throttle handle runs sideways and up, so the left palm faces down
def chain(side):
    d = 1.5 if side < 0 else 0.
    ang = [((22, 88, 128, 158), .0355, (.0360, .0415, .0385, .0350), .0335, -.001), ((27, 106, 151, 186), .0125, (.0365, .0368, .0340, .0335), .0118, -.004), ((28, 106, 150, 184), -.0100, (.0365, .0365, .0338, .0333), .0112, -.004), ((36, 103, 143, 172), -.0315, (.0355, .0350, .0330, .0325), .0100, -.003)]
    Fg = []
    for (a, z, r, _, dz) in ang: Fg.append([pol(a[i]+d*(i > 0)*2, r[i], z+dz*i*.6) for i in range(4)])
    return Fg
RF = [(.0118, .0106, .0098, .0086), (.0120, .0109, .0101, .0089), (.0115, .0104, .0096, .0085), (.0105, .0094, .0087, .0077)]
TH = [np.array(p) for p in ((.010, -.066, .010), (-.0125, -.0425, .0385), (-.0335, -.0130, .0530), (-.0290, .0145, .0580))]; RT = (.0165, .0135, .0118, .0098)
THR = [np.array(p) for p in ((.010, -.066, .010), (-.0135, -.0520, .0400), (-.0200, -.0225, .0655), (-.0125, -.0020, .0815))]      # right thumb on the back face of the stick head
def local(side):
    """wrist and forearm points in the local (mirrored) frame"""
    a = np.radians(LEAN[side]); R = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]]).T; R = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]]); t = np.radians(ROLL[side]); R = np.array([[np.cos(t), 0, -np.sin(t)], [0, 1, 0], [np.sin(t), 0, np.cos(t)]])@R; f = lambda p: R.T@((np.asarray(p, float)-GRIP[side])*np.array((side, 1, 1))); return f(WR[side]), f(EL[side]), R
def hand(side):
    TH = globals()['THR' if side > 0 else 'TH']; w, e, R = local(side); Fg = chain(side); bk = w+(e-w)*.36
    def f(p):
        d = None
        for J, r in zip(Fg, RF):
            c = cone(p, J[0], J[1], r[0], r[1]); c = smin(c, cone(p, J[1], J[2], r[1], r[2]), .0035); c = smin(c, cone(p, J[2], J[3], r[2], r[3]), .003); c = smin(c, ball(p, J[1], r[1]*1.07), .003); d = c if d is None else smin(d, c, .0016)
        pm = None
        for J, r, off in zip(Fg, RF, (.006, .002, -.002, -.007)): c = cone(p, w+np.array((0, .004, off)), J[0], .0145, r[0]*1.10); pm = c if pm is None else smin(pm, c, .010)
        pm = smin(pm, cone(p, w+np.array((-.004, .012, -.010)), (.022, -.018, -.030), .0150, .0125), .012)          # heel of the hand
        t = smin(cone(p, TH[0], TH[1], RT[0], RT[1]), cone(p, TH[1], TH[2], RT[1], RT[2]), .004); t = smin(t, cone(p, TH[2], TH[3], RT[2], RT[3]), .003); pm = smin(pm, cone(p, w+np.array((-.002, .004, .004)), TH[0], .0165, .0165), .010); pm = smin(pm, t, .008); d = smin(d, pm, .0045)
        d = smin(d, smin(cone(p, w-(0, 0, 0), bk, .0275, .0335), ell(p, w+np.array((0, .006, 0)), (.0205, .024, .0270)), .012), .014)
        g = np.maximum(ln(p[:, :2])-.0232, np.abs(p[:, 2])-.066); return smax(d, -g, .0025)
    return f, w, bk, R
def build(side):
    TH = globals()['THR' if side > 0 else 'TH']; f, w, bk, R = hand(side); lo = np.minimum(np.minimum(bk, w)-.045, (-.055, -.02, -.060)); hi = np.maximum(np.maximum(bk, w)+.045, (.06, .062, .100)); D, o, h = grid(f, lo, hi, .0013); v, F, _, _ = measure.marching_cubes(D, .0012); v = (v*h+o).astype(np.float32); F = F.astype(np.int32); F = F if vol(v, F) > 0 else F[:, ::-1]; v, F = biggest(v, F); v, F = remesh(v, F, .00230, 5); ax = unit(bk-w); v, F = clip(v, F, (v-w)@ax.astype(np.float32)-.090); v, F = biggest(v, F); N = normals(v, F); s = (v-w)@ax
    Fg = chain(side)+[TH]; J = np.array([q[i] for q in Fg for i in (1, 2)]); r = np.array([.0115]*10); near = np.exp(-(np.linalg.norm(v[:, None]-J[None], axis=2)/.0125)**2).max(1); web = np.exp(-(np.linalg.norm(v-TH[0], axis=1)/.030)**2); wr = np.exp(-((s+.004)/.022)**2); cuff = ss(.018, .032, s)
    # finger axis direction per vertex, so that the extra length runs along the fingers
    seg = [(q[i], q[i+1]) for q in Fg for i in range(3)]+[(w, q[0]) for q in Fg[:4]]+[(w, bk)]; dd = np.stack([np.linalg.norm(v-(a+np.clip(((v-a)@(b-a))/((b-a)@(b-a)), 0, 1)[:, None]*(b-a)), axis=1) for a, b in seg], 1); X = np.array([unit(b-a) for a, b in seg])[dd.argmin(1)]
    ea = 1.055+.11*near+.05*web+.13*wr-.05*cuff; ec = 1.045+.03*web+.02*cuff; q1 = noise3(v, 42., 5+side, 2); ea = 1+(ea-1)*np.clip(1+.5*q1, .2, 2.); 
    def rest(E): i, j = E.T; e = v[i]-v[j]; x = unit(X[i]+X[j]*np.sign((X[i]*X[j]).sum(1))[:, None]); a = np.abs((e*x).sum(1)); return np.sqrt((a*(ea[i]+ea[j])/2)**2+np.maximum((e*e).sum(1)-a*a, 0)*((ec[i]+ec[j])/2)**2)
    fix = np.ones(len(v)); fix[s > .085] = 0; gap = .0030+.0016*wr+.0012*web-.0012*cuff; x = cloth(v+N*(np.clip(noise3(v, 170., 9, 2)*.0006, -.0004, .0010))[:, None], F, rest, D, o, h, .0006, gap, fix, steps=90, iters=12, kb=.07, comp=.8, dt=.005, damp=.1, grav=(0, 0, -.6), fric=.5)
    x = smooth(x, F, 1); N = normals(x, F); toward = -unit(x*np.array((1, 1, 0)))
    # leather palm / knit back split
    y = x-(w+np.clip(((x-w)@(Fg[1][0]-w))/((Fg[1][0]-w)@(Fg[1][0]-w)), 0, 1.)[:, None]*(Fg[1][0]-w)); inn = (N*toward).sum(1); pf = ss(-.012, .006, x[:, 1]); palm = pf*(inn+.05)+(1-pf)*(-N[:, 0]*.9-N[:, 2]*.15-.02); th = np.linalg.norm(x-(TH[1]+np.clip(((x-TH[1])@(TH[2]-TH[1]))/((TH[2]-TH[1])@(TH[2]-TH[1])), 0, 1.4)[:, None]*(TH[2]-TH[1])), axis=1) < .0165; palm = np.where(th, (N*unit(np.array((.62, .55, -.2)))).sum(1)+.10, palm); palm = palm-1.2*ss(.020, .028, s)
    e = edges(F); 
    for _ in range(3): a = np.zeros(len(x)); c = np.bincount(np.r_[e[:, 0], e[:, 1]], minlength=len(x)); np.add.at(a, e[:, 0], palm[e[:, 1]]); np.add.at(a, e[:, 1], palm[e[:, 0]]); palm = .5*palm+.5*a/c
    back = np.stack([x[:, 1], x[:, 2]], 1); M = R*np.array((side, 1, 1))[:, None]; out = x@M.T+GRIP[side]; F = F if side > 0 else F[:, ::-1]
    return dict(v=out.astype(np.float32), F=F, palm=palm, lx=x, s=s, back=back)
if __name__ == '__main__':
    import time, pickle; t = time.time(); H = {k: build(k) for k in (1, -1)}; pickle.dump(H, open(CA+'hands.pkl', 'wb')); print({k: len(H[k]['F']) for k in H}, time.time()-t)
