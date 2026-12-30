"""Gloved hands closed round the grips. Local frame: grip axis = z (towards the thumb), y forward, x outboard for the right hand and up for the left; built for the right hand and mirrored.
A bare hand first (bones with their real lengths, muscles, knuckles), then a thin glove that fits closely: smooth over the bent joints, small folds in the web of the thumb and at the wrist."""
from parts import *
from body import GRIP, WR, EL, unit, TS
def pol(a, r, z): a = np.radians(a); return np.array((r*np.cos(a), r*np.sin(a), z))
LEAN = 6.                    # degrees the stick leans forward
def chain(side):
    """four fingers from index to little finger: knuckle, two joints, tip"""
    d = 1.5 if side < 0 else 0.
    ang = [((24, 88, 128, 160), .0335, (.0350, .0405, .0370, .0335), -.001), ((29, 104, 149, 184), .0110, (.0365, .0360, .0330, .0322), -.003), ((31, 105, 149, 184), -.0098, (.0360, .0352, .0325, .0318), -.003), ((38, 104, 144, 175), -.0290, (.0338, .0335, .0310, .0304), -.002)]
    return [[pol(a[i]+d*(i > 0)*2, r[i], z+dz*i*.6)*(.86, 1, 1)+(0, BOW(z), 0) if side > 0 else pol(a[i]+d*(i > 0)*2, r[i], z+dz*i*.6)*(.98, 1.10, 1)+(-.0010, 0, -.002) for i in range(4)] for (a, z, r, dz) in ang]          # the throttle is wider than the stick
RF = [(.0114, .0103, .0089, .0076), (.0117, .0106, .0092, .0079), (.0110, .0100, .0087, .0075), (.0098, .0088, .0077, .0067)]          # half the width of the fingers at knuckle, joints and tip
TH = [np.array(p) for p in ((.012, -.070, -.014), (.0235, -.054, .026), (.0310, -.0455, .0565), (.0262, -.0265, .0675))]; RT = (.0155, .0120, .0105, .0086)
THR = [np.array(p) for p in ((.010, -.066, .010), (-.0130, -.0500, .0360), (-.0160, -.0200, .0580), (-.0080, .0015, .0680))]      # right thumb between the switches on the back face of the stick head
BOW = lambda z: np.interp(z, (-.03, 0, .0125, .0335), (0, .002, .005, .010))      # the stick bends forward towards its head
def local(side):
    """wrist and forearm points in the local (mirrored) frame"""
    a = np.radians(LEAN); R = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]]) if side > 0 else np.stack([TS.TOP, TS.AHEAD, TS.HANDLE], 1)*np.array((-1, 1, 1))[:, None]; f = lambda p: R.T@((np.asarray(p, float)-GRIP[side])*np.array((side, 1, 1))); return f(WR[side]), f(EL[side]), R
def hand(side):
    """distance field of the bare hand"""
    th = THR if side > 0 else TH; w, e, R = local(side); Fg = chain(side); bk = w+(e-w)*.36; fa = unit(bk-w); lat = np.array((0, 0, 1.)); lat = unit(lat-fa*(lat@fa)); up = np.array((1., 0, 0))
    def bone(p, a, b, r1, r2, waist=.94): m = (a+b)/2; return np.minimum(cone(p, a, m, r1, (r1+r2)/2*waist), cone(p, m, b, (r1+r2)/2*waist, r2))
    def f(p):
        d = None
        for J, r in zip(Fg, RF):
            c = smin(bone(p, J[0], J[1], r[0], r[1]), bone(p, J[1], J[2], r[1], r[2]), .0025); c = smin(c, cone(p, J[2], J[3], r[2], r[3]), .0025); c = smin(c, ball(p, J[1]+unit(J[1]*(1, 1, 0))*.0012, r[1]), .0030); d = c if d is None else smin(d, c, .0009)
        # back of the hand: one bone per finger, knuckles that stand out, muscle between thumb and index finger, balls of the hand
        pm = None
        for J, r, off in zip(Fg, RF, (.010, .003, -.004, -.011)): c = cone(p, w+lat*off+up*.002, J[0]-up*.0012, .0120, r[0]*1.02); pm = c if pm is None else smin(pm, c, .0085)
        low = [w+lat*o_+np.array((-.007, .010, 0)) for o_ in (.010, -.012)]; pm = smin(pm, cone(p, low[1], (.012, -.026, -.028), .0145, .0110), .012); pm = smin(pm, cone(p, low[0], (.013, -.030, .004), .0150, .0105), .012)
        for J, r in zip(Fg, RF): pm = smin(pm, ball(p, J[0]+up*.0016, r[0]*1.03), .0035)
        t = smin(bone(p, th[0], th[1], RT[0], RT[1], 1.0), bone(p, th[1], th[2], RT[1], RT[2], .90), .003); t = smin(t, bone(p, th[2], th[3], RT[2]*.98, RT[3], 1.0), .0025); t = smin(t, cone(p, w+lat*.010, th[0], .0150, .0165), .010)
        web = cone(p, th[0]*.45+th[1]*.55, w*.35+Fg[0][0]*.65, .0095, .0085); web = smin(web, cone(p, th[0]*.25+th[1]*.75, w*.22+Fg[0][0]*.78, .0080, .0080), .012) if side < 0 else web; pm = smin(pm, smin(t, web, .010), .0065); d = smin(d, pm, .0035)
        wr = smin(cone(p, w+lat*.0105, bk+lat*.0110, .0205, .0245), cone(p, w-lat*.0105, bk-lat*.0110, .0205, .0245), .012); d = smin(d, wr, .013)
        g = np.maximum((np.hypot(p[:, 0]/.0180, (p[:, 1]-BOW(p[:, 2]))/.0225)-1)*.018, np.abs(p[:, 2])-.066).astype(np.float32) if side > 0 else TS.world(p@(R*np.array((-1, 1, 1))[:, None]).T+GRIP[-1]).astype(np.float32); return smax(d, -g, .0015).astype(np.float32)
    return f, w, bk, R
def inside(x, segs, rad):
    """-1 on the back of the hand .. 1 on its inside, measured round the bone that is nearest: segs = (from, to, direction of the inside)"""
    D, V = [], []
    for (a, b, q), r in zip(segs, rad):
        ax = unit(b-a); h = np.clip((x-a)@ax/np.linalg.norm(b-a), 0, 1); c = x-(a+h[:, None]*(b-a)); c = c-(c@ax)[:, None]*ax; n = np.linalg.norm(x-(a+h[:, None]*(b-a)), axis=1); D.append(n-r); V.append((c/np.maximum(np.linalg.norm(c, axis=1), 1e-6)[:, None])@unit(q-(q@ax)*ax))
    D, V = np.array(D), np.array(V); k = np.exp(-np.clip(D-D.min(0), 0, .05)/.0016); return (k*V).sum(0)/k.sum(0)
def build(side):
    th = THR if side > 0 else TH; f, w, bk, R = hand(side); lo = np.minimum(np.minimum(bk, w)-.045, (-.055, -.02, -.060)); hi = np.maximum(np.maximum(bk, w)+.045, (.06, .066, .100)); D, o, h = grid(f, lo, hi, .0010); v, F, _, _ = measure.marching_cubes(D, .0009); v = (v*h+o).astype(np.float32); F = F.astype(np.int32); F = F if vol(v, F) > 0 else F[:, ::-1]; v, F = biggest(v, F); v, F = remesh(v, F, .00165, 5); ax = unit(bk-w); v, F = clip(v, F, (v-w)@ax.astype(np.float32)-.090); v, F = biggest(v, F); N = normals(v, F); s = (v-w)@ax
    Fg = chain(side)+[th]; web = np.exp(-(np.linalg.norm(v-(th[0]*.4+th[1]*.6), axis=1)/.022)**2); wr = np.exp(-((s-.002)/.016)**2); cuff = ss(.014, .030, s); J = np.array([q[i] for q in Fg for i in (1, 2)]); near = np.exp(-(np.linalg.norm(v[:, None]-J[None], axis=2)/.0105)**2).max(1)
    # finger axis direction per vertex, so that the extra length runs along the fingers
    seg = [(q[i], q[i+1]) for q in Fg for i in range(3)]+[(w, q[0]) for q in Fg[:4]]+[(w, bk)]; dd = np.stack([np.linalg.norm(v-(a+np.clip(((v-a)@(b-a))/((b-a)@(b-a)), 0, 1)[:, None]*(b-a)), axis=1) for a, b in seg], 1); X = np.array([unit(b-a) for a, b in seg])[dd.argmin(1)]
    q1 = noise3(v, 60., 5+side, 2); ea = 1.012+(.030*near+.055*web+.085*wr+.020*cuff)*np.clip(1+.6*q1, .1, 2.); ec = 1.006+.012*web+.020*cuff
    def rest(E): i, j = E.T; e = v[i]-v[j]; x = unit(X[i]+X[j]*np.sign((X[i]*X[j]).sum(1))[:, None]); a = np.abs((e*x).sum(1)); return np.sqrt((a*(ea[i]+ea[j])/2)**2+np.maximum((e*e).sum(1)-a*a, 0)*((ec[i]+ec[j])/2)**2)
    fix = np.ones(len(v)); fix[s > .085] = 0; gap = .0016+.0018*wr+.0014*web+.0008*cuff; x = cloth(v+N*(np.clip(noise3(v, 210., 9, 2)*.0004, -.0003, .0006))[:, None], F, rest, D, o, h, .0005, gap, fix, steps=90, iters=12, kb=.10, comp=.8, dt=.005, damp=.1, grav=(0, 0, -.6), fric=.5)
    x = smooth(x, F, 1); N = normals(x, F)
    # grey leather on the inside of hand, fingers and thumb, knit on the back; the seam runs along the sides of the fingers
    T_ = [(a, b, -((a+b)/2)*np.array((1, 1, 0))+np.array((0, BOW((a+b)[2]/2) if side > 0 else 0, 0))) for q in Fg[:4] for a, b in zip(q[:3], q[1:])]; pd = np.array((-1., .18, 0)); T_ += [(w, q[0], pd) for q in Fg[:4]]+[(w, bk, pd)]
    tq = [unit(np.array((-.35, .55, -.25)) if side < 0 else np.array((.55, .60, -.2)))]*3; T_ += [(a, b, q) for a, b, q in zip(th[:3], th[1:], tq)]; rad = [RF[i][k] for i in range(4) for k in range(3)]+[.012]*4+[.024]+list(RT[:3])
    palm = inside(x, T_, rad)-.16-1.3*ss(.004, .014, s); e = edges(F)
    for _ in range(5): a = np.zeros(len(x)); c = np.bincount(np.r_[e[:, 0], e[:, 1]], minlength=len(x)); np.add.at(a, e[:, 0], palm[e[:, 1]]); np.add.at(a, e[:, 1], palm[e[:, 0]]); palm = .5*palm+.5*a/c
    back = np.stack([x[:, 1], x[:, 2]], 1); M = R*np.array((side, 1, 1))[:, None]; out = x@M.T+GRIP[side]; F = F if side > 0 else F[:, ::-1]
    return dict(v=out.astype(np.float32), F=F, palm=palm, lx=x, s=s, back=back)
if __name__ == '__main__':
    import time, pickle; t = time.time(); H = {k: build(k) for k in (1, -1)}; pickle.dump(H, open(CA+'hands.pkl', 'wb')); print({k: len(H[k]['F']) for k in H}, time.time()-t)
