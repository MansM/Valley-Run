"""Throttle and side stick, after photos and the flight manual drawings. cockpit.py hands over its label sheet with install()."""
import numpy as np, math, os, sys
from ck_lib import *
sys.path.append(os.path.dirname(HERE)+'/pilot'); import sdf as S, throttle_shape as TS
X, Y, Z = np.eye(3); LAB = [None]; ENA, IVO, SHELL = (.0085, .0087, .0095), (.22, .22, .20), (.018, .018, .019)
def install(atlas): LAB[0] = atlas
def solid(g, f, lo, hi, R, C, h=.0010, n=16000, wear=None):
    """mesh of a distance field given in the grip's own axes (metres), placed at C"""
    v, F = S.surf(f, lo, hi, h); v, F = S.decimate(v, F, n); g.add(v@np.asarray(R).T+C, F, 0. if wear is None else wear(v))
def fr(R, C, o, right, up): R = np.asarray(R); return frame(np.asarray(C)+R@np.asarray(o, float), R@np.asarray(right, float), R@np.asarray(up, float))          # o in metres, own axes
def on(R, C, o, ax, ref=(0, 0, 1.)): ax = nrm(ax); u = nrm(np.cross(ref, ax)); return fr(R, C, o, u, np.cross(ax, u))                                                  # frame that stands on a rim, axis pointing out
def decal(g, f, R, C, o, right, up, w, h, draw, lift=.00030, step=1.0, deep=.012):
    """legend painted on the curved grip: a sheet pressed onto the shape. o: a point near the surface, metres in own axes; w, h in mm"""
    L = LAB[0].label(w, h); draw(L); r, u = nrm(right), np.asarray(up, float); u = nrm(u-u.dot(r)*r); n = np.cross(r, u); a, b = np.linspace(-w/2, w/2, max(3, int(w/step))), np.linspace(-h/2, h/2, max(3, int(h/step))); A_, B_ = np.meshgrid(a, b); p = np.asarray(o, float)+(A_.reshape(-1, 1)*r+B_.reshape(-1, 1)*u)*mm+n*deep
    for _ in range(40): p = p-n*np.clip(f(p.astype(np.float32)), -.002, .003)[:, None]*.9
    N_ = S.grad(f, p.astype(np.float32)); N_ /= np.linalg.norm(N_, axis=1)[:, None]+1e-9; p = p+N_*lift; grid(g, (p@np.asarray(R).T+C).reshape(len(b), len(a), 3), uv=L.uvf(np.c_[A_.ravel(), B_.ravel()]))
def knob(g, F, r, h, n=20, d=1.05, c=IVO, base=None):
    """ribbed knob on a dark collar"""
    g.use('Rubber', SOOT, .45); lathe(g, F, [(r*1.04, -2.), (r*1.04, .5), (r*.92, .9)], 32); g.use('Rubber', c, .50); lathe(g, F, [(r*.96, .8), (r, 1.4), (r, h-1.3), (r*.95, h-.4), (r*.86, h), (.1, h)], 2*n, flute=(d, 1, 3), wear=(0, 0, 1, 0, 0, 0))
def recess(g, f, R, C, P, n, r, deep, seed=3):
    """round recess with a soft worn edge: a lip that lies on the grip, wall and bottom. metres, own axes"""
    k = 72; t = np.linspace(0, TAU, k, endpoint=False); a = nrm(np.cross((0, 1., 0), n)); b = np.cross(n, a); e = a*np.cos(t)[:, None]+b*np.sin(t)[:, None]; rg = np.random.default_rng(seed); worn = np.clip(.25+.7*np.cos(t+2.3)+.35*np.sin(3*t+1)+rg.normal(0, .15, k), 0., 1)[:, None]; dark, bare = np.array((.019, .0145, .011)), np.array((.26, .22, .16)); V, Cc = [], []
    for q, up in ((3.2, -.05), (2.4, .015), (1.2, .03), (.5, .025), (.18, -.01)):
        p = P+e*(r+q*mm)+n*.004
        for _ in range(14): p = p-n*f(p)[:, None]*.9
        V.append(p+n*up*mm); Cc.append(np.broadcast_to(np.array(ENA), (k, 3)) if q > .2 else np.array(ENA)*(1-worn)+bare*worn)
    edge = V[-1]
    for q, dn, m_ in ((.0, .16, 1.), (-.06, .42, .75), (-.10, .9, .0)): V.append(edge+e*(q-.18)*mm-n*dn*mm); Cc.append(np.array(ENA)*(1-worn*m_)+bare*worn*m_ if m_ else np.broadcast_to(dark*.8, (k, 3)))
    V += [P+e*(r-.30*mm)-n*(deep-.7*mm), P+e*(r-.75*mm)-n*(deep-.12*mm), P+e*(r-1.6*mm)-n*deep, P+e*1e-5-n*deep]; Cc += [np.broadcast_to(q, (k, 3)) for q in (dark, dark*1.1, dark*1.3, dark*1.3)]
    m = len(V)-5; W = lambda q: np.vstack(q)@np.asarray(R).T+C; g.add(W(V[:m+1]), bridge(m+1, k), 0., c=np.vstack(Cc[:m+1])); g.use('Rubber', tuple(dark), .95); g.add(W(V[m:]), bridge(len(V)-m, k), 0., c=np.vstack(Cc[m:])); g.use('Enamel', ENA, .34)
def scratches(L, w, h, n, seed, big=.35):
    r = np.random.default_rng(seed)
    for _ in range(n): x, y, a, l = r.uniform(-w*.42, w*.42), r.uniform(-h*.42, h*.42), r.normal(1.9, .7), min(r.exponential(2.2)+.5, h*.35); q = r.integers(70, 190); L.line([(x, y), (x+l*math.cos(a)*.6, y+l*math.sin(a)*.6), (x+l*math.cos(a+.15), y+l*math.sin(a+.15))], r.uniform(.04, big*.6), (int(q*.8), int(q*.77), int(q*.70)))
    for _ in range(n): L.dot(r.uniform(-w*.45, w*.45), r.uniform(-h*.45, h*.45), r.exponential(.05)+.03, (130, 126, 114))
def throttle(quad):
    """grip in the side wall: oval collar, handle that runs inboard and forward, switches on short arms at its end"""
    T, R, C = TS, TS.AX, TS.ZERO; g = Geo('Throttle grip'); U, V, W = np.eye(3); q = T.at; bare = lambda p: T.body(p, False)
    g.use('Enamel', ENA, .30); solid(g, T.body, (-.003, -.047, -.036), (.150, .078, .044), R, C, .0009, 60000)
    def line(P, r_, up=0.):
        P = S.project(bare, np.asarray(P, np.float32), up, 6); tube(g, P.astype(float)@R.T+C, r_, 6, closed=True)
    t = np.linspace(0, TAU, 110, endpoint=False); g.use('Rubber', (.003, .003, .003), .8); P = np.c_[np.full(110, .0225), .036*np.sin(t)-.003, .026*np.cos(t)-.004]
    for _ in range(4): P[:, 0] = .0225-.05*P[:, 1]; P = S.project(bare, P.astype(np.float32), 0., 3).astype(float)
    line(P, .50, -.0001); g.use('Enamel', ENA, .34); [recess(g, bare, R, C, *q_, 3+i) for i, q_ in enumerate(T.RECESS)]
    # legends
    txt = lambda s, sz: (lambda L: L.text(0, 0, s, sz)); D_ = lambda o, r, u, w, h, dr: decal(g, bare, R, C, o, r, u, w, h, dr)
    g.use('Decal', ENA, .34); D_(q(106, 47, 27), (.90, -.44, 0), (.40, .85, -.30), 15, 7., txt('MAN RNG/\nUNCAGE', 2.6)); D_(q(120, 38, 31), (.75, -.50, -.40), (.45, .85, 0), 10, 6.6, txt('DOG\nFIGHT', 2.6)); D_(q(117, 21, 20), (.86, .30, -.40), (-.30, .95, .10), 9, 6.6, txt('SPD\nBRK', 2.6)); D_(q(96, 2, 14), (.28, .95, .1), (-.90, .28, .35), 23, 7., txt('RDR CURSOR/\nENABLE', 2.5))
    D_(q(62, 9, 24), (.89, .45, 0), (-.45, .89, 0), 52, 36, lambda L: scratches(L, 52, 36, 26, 5)); D_(q(12, -4, 27), (1, 0, 0), (0, 1, 0), 14, 56, lambda L: scratches(L, 14, 56, 16, 9))
    # manual range: big ribbed knob; antenna elevation: collar with its name and a ribbed wheel under it
    o, a, r = T.RANGE; F = on(R, C, o, a); g.use('Enamel', ENA, .34); lathe(g, F, [(5., -1.), (5., 1.6)], 20); knob(g, sub(F, 0, 0, 1.4), 10.4, 12.2, 24, 1.05)
    o, a, r = T.ANT; F = on(R, C, o, a, (-1, 0, 0)); g.use('Enamel', ENA, .34); lathe(g, F, [(13.6, -1.), (15.8, .4), (16.6, 1.2), (16.6, 7.8), (15.9, 8.5), (9, 8.6)], 64, wear=(0, 0, .5, .5, 0, 0)); knob(g, sub(F, 0, 0, 8.9), 15.8, 8.2, 34, 1.05); g.use('Metal', (.40, .39, .37), .4); lathe(g, sub(F, 0, 0, 17.0), [(3.4, -.2), (3.4, .6), (2.6, 1.)], 18)
    L = LAB[0].label(46, 6.); L.text(0, 0, 'ANT ELEV', 3.4); L.line([(-23, -2.6), (-23, 2.6)], .5); [L.line([(x, -2.8), (x, -1.2)], .45) for x in (-15, 15, 19)]; g.use('Decal', ENA, .34); c = np.linspace(-23, 23, 40); z = np.array((2.0, 7.2)); A_, Z_ = np.meshgrid(c, z); f = math.pi/2-A_/16.7; P = np.stack([-16.74*np.cos(f), 16.74*np.sin(f), Z_], -1); grid(g, TF(F, P.reshape(-1, 3)).reshape(P.shape), uv=L.uvf(np.c_[A_.ravel(), (4.6-Z_).ravel()*1.05]), flip=True)
    # dogfight and speed brake: ribbed slides in round collars
    for (o, a, r), rk, hk, rz in ((T.DOG, 7.9, 8.2, 12), (T.BRAKE, 7.4, 7.6, 78)):
        F = sub(on(R, C, o, a, (-.42, .9, 0)), rz=rz); g.use('Enamel', ENA, .36); lathe(g, F, [(r, -.6), (r, 1.4), (r-.7, 2.2), (r-1.3, 2.2), (r-1.6, 1.0)], 40, wear=(0, 0, .7, 0, 0)); g.use('Rubber', IVO, .5); lathe(g, F, [(rk, 0.), (rk, hk-1.6), (rk-.5, hk-.9)], 36)
        for k in np.linspace(-rk+1.0, rk-1.0, 7): b = 2*math.sqrt(max(rk*rk-k*k, .1))-.6; prism(g, sub(F, 0, k, hk-1.4), rr(b, 1.35, .4, 2), 1.7+.7*(1-(k/rk)**2), .45)
    # cursor: ring with two ears, metal post and dished disc
    o, a, r = T.CURSOR; F = on(R, C, o, a); g.use('Enamel', SHELL, .42); lathe(g, F, [(r+.6, -.8), (r+.6, 1.7), (r-.1, 2.5), (r-4.4, 2.6)], 48, wear=(0, 0, .7, 0)); [(g.use('Enamel', SHELL, .42), lathe(g, sub(F, (r+1.2)*math.cos(t), (r+1.2)*math.sin(t)), [(4., -1.4), (4., 1.7), (3.4, 2.4)], 20), screw(g, F, (r+1.2)*math.cos(t), (r+1.2)*math.sin(t), 2.4, 2.)) for t in (2.2, 2.2+math.pi)]
    g.use('Rubber', SOOT, .6); lathe(g, F, [(r-4., 2.4), (6.4, 4.4), (4.2, 5.2)], 28); g.use('Metal', (.34, .275, .215), .36); lathe(g, F, [(3.6, 2.), (3.6, 7.4), (8.2, 8.2), (9.2, 9.), (9.2, 10.1), (8.7, 10.6), (7.8, 10.3), (4.6, 9.4), (.1, 9.1)], 44)
    # communications: four-way hat on the front; screw
    o, a, r = T.COMM; F = sub(on(R, C, o, a), rz=8); g.use('Rubber', SOOT, .5); lathe(g, F, [(r-1., -.6), (r-1., .8), (r-2.2, 1.6), (4., 1.8)], 30); g.use('Rubber', IVO, .5); prism(g, sub(F, 0, 0, 1.6), rr(14.6, 6.2, 1.2, 2), 5.2, 1.1); prism(g, sub(F, 0, 0, 1.6), rr(6.2, 14.6, 1.2, 2), 5.2, 1.1); prism(g, sub(F, 0, 0, 1.6), circ(5.6, 6), 5.9, 1.)
    g.use('Metal', (.42, .30, .19), .42); P_, n_, r_, dp = T.RECESS[1]; F = on(R, C, P_-n_*dp, n_, (0, 1., 0)); lathe(g, F, [(3.7, -.3), (3.7, .9), (3.1, 1.4)], 26); g.use('Rubber', SOOT, .6); prism(g, sub(F, 0, 0, 1.4, rz=28), rr(5.6, .9, .2, 1), .05, 0.)
    # cutoff release: finger lever in front of the collar, bolt and shaft into the rail
    g.use('Enamel', SHELL, .40); K = lambda x, y, z: C+R@np.array((x, y, z))*mm; sweep(g, spl([K(-1, 30, 2), K(-1, 42, 5), K(-1.5, 53, 11), K(2, 64, 18), K(9, 71, 23)], 20), rsec(14, 4., 1.6, 2), up=X, scale=np.linspace(1.25, .75, 20)); g.use('Metal', (.40, .39, .37), .36); F = fr(R, C, (-.001, -.034, .024), V, W); lathe(g, F, [(6.4, -4), (6.4, 3.4), (5.4, 4.2), (3.4, 4.2), (3.2, 3.)], 6); lathe(g, frame(C+[-.010, 0, 0], Y, Z), [(9.5, 0), (9.5, 11)], 28)
    # ---- side wall: fairing with the curved rail. On the way to the afterburner is a step: the grip must tip outboard to pass
    if quad is None: return
    g = quad; xf = C[0]-.0050; H, R0 = T.HUB, T.RADIUS; on_arc = lambda s, dr=0.: (lambda f: (H[0]+(R0+dr*mm)*math.sin(f), H[1]+(R0+dr*mm)*math.cos(f)))(math.atan2(C[1]-H[0], C[2]-H[1])+s*mm/R0)          # s: mm forward of where the grip is built
    F = lambda s, dr=0., x=xf: (lambda f, p: frame((x, *p), (0, math.cos(f), -math.sin(f)), (0, math.sin(f), math.cos(f))))(math.atan2(C[1]-H[0], C[2]-H[1])+s*mm/R0, on_arc(s, dr)); O = frame((xf, 0, 0), Y, Z); loc = lambda s, dr: np.array(on_arc(s, dr))/mm; a, b = -78-35-32, 112-35+34; zb = .3166/mm
    top = [loc(s, 30) for s in np.linspace(b-22, a+14, 26)]; o = np.array([(loc(a, 0)[0], zb), (loc(b, 0)[0], zb), loc(b, 6), *top, loc(a, 12)]); g.use('Paint', DGR, .5); prism(g, sub(O, 0, 0, -26), o, 26, 2.2)
    n = np.linspace; up_ = [(s, 5.5) for s in n(-128, 12, 20)]+[(16, 11)]+[(s, 11) for s in n(24, 92, 10)]; lo_ = [(s, -5.5) for s in n(-128, 4, 20)]+[(8, 0)]+[(s, 0) for s in n(16, 92, 10)]
    g.use('Rubber', (.006, .006, .006), .7); [g.add(TF(O, np.array([[*loc(*p), .3] for p in (lo_[i], lo_[i+1], up_[i+1], up_[i])])), np.arange(4)) for i in range(len(up_)-1)]; g.use('Metal', (.42, .41, .39), .38); [sweep(g, [np.array((xf+.0008, *on_arc(s, d+e))) for s, d in L_], rsec(2., 1.8, .4, 1), up=X) for L_, e in ((up_, 1.2), (lo_, -1.2))]
    for s, t, c, w_ in ((-78-35, 'IDLE', LEG, 16), (38-35, 'MIL', LY, 14), (112-35, 'MAX AB', LEG, 24)): L = LAB[0].label(w_, 9); L.line([(0, -4.2), (0, -1.4)], .9, c); L.text(0, 1.7, t, 4., c); g.use('Enamel A', BLK, .5); prism(g, F(s, 20), rr(w_, 9, 1.2, 2), .3, 0., uvf=L.uvf)
    [screw(g, frame((xf, *on_arc(s, dr)), Y, Z), r=2.6) for s, dr in ((92, -42), (-134, -42), (-60, -52), (30, -52))]
STICK = (np.array((.295, 2.800, .395)), 6.)                                  # middle of the grip, degrees it leans forward
def stick():
    """side stick grip: outline from the drawing (seen from the left), widths from the drawing seen from behind; the round shapes from the photo"""
    C, l = STICK; a = math.radians(l); R = np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]]); BK = (.0105, .0106, .0110); q = lambda x, y: (203-x, 178.5-y)                       # drawing -> forward, up in mm
    SIDE = np.array([q(*p) for p in ((156, 83), (167, 84), (180, 101), (197, 126), (207, 145), (214, 164), (220, 186), (223, 210), (224, 246), (183, 246), (182.5, 205), (181, 182), (177, 168), (169, 160), (160, 149), (150, 141), (138, 137), (125, 137), (116, 140), (108, 137), (105, 129), (108, 121), (124, 107))])*mm; SIDE = TS.table(SIDE, (-.030, -.075), (.106, .104))
    def f(p):
        x, y, z = np.asarray(p, float).T; k = S.ss(.027, .054, z); hw = (16.2+12.6*k)*mm*(1-.36*k*S.ss(.022, .092, y)); r = .0135-.0045*k; c = -.0055*k; e = 1.*np.exp(-((z+.058)/.006)**2)*mm
        u, w = SIDE(y, z)+r-e, np.abs(x-c)-hw+r-e; d = np.hypot(np.maximum(u, 0), np.maximum(w, 0))+np.minimum(np.maximum(u, w), 0)-r
        return S.smin(d, S.cone(p, (-.0095, .0075, -.0240), (-.0235, .0075, .0080), .0050, .0098), .006).astype(np.float32)
    P = lambda *p: np.array(p, float)*mm; g = Geo('Side stick', pivot=frame((.295, 2.796, .310), X, Y)); g.use('Enamel', BK, .40); solid(g, f, (-.046, -.030, -.066), (.034, .104, .102), R, C, .0010, 30000)
    # guard plate with the paddle bracket, collar, neck with the knurled nut, ring on the console
    F = fr(R, C, P(0, -5.5, -65.8), X, Y); g.use('Enamel', BK, .38); t = np.linspace(-90, 90, 9); lathe(g, F, [(20, 0), *[(34.2+3.6*math.cos(math.radians(k)), 3.6+3.6*math.sin(math.radians(k))) for k in t], (14, 7.3)], 72, cap=False, wear=(0, *[.55*(abs(k) < 30) for k in t], 0)); prism(g, sub(F, 0, 27, -13.5), rr(29, 36, 3, 3), 20.4, 1.4, base=True)
    lathe(g, sub(F, 0, 0, -13.2), [(25, 0), (27, 1.), (27, 13.4)], 48, cap=False, wear=(0, .5, 0)); [screw(g, fr(R, C, P(27*math.sin(k), -5.5-27*math.cos(k), -72.5), (math.cos(k), math.sin(k), 0), Z), r=3.) for k in (0., 1.2, -1.2)]
    b = np.array((.295, 2.7905, .3005)); B = frame(b, X, Y); g.use('Metal', (.50, .50, .49), .32); lathe(g, B, [(21.0, 3), (21.0, 8.), (22.6, 9.), (22.6, 16.5), (21.4, 17.5), (21.0, 24)], 96, cap=False, flute=(.55, 2, 3)); g.use('Paint', DGR, .5); lathe(g, B, [(36, 0), (36, 3), (34.6, 4.4), (24, 4.8), (22, 6.2)], 44, wear=(0, .4, .4, 0, 0), cap=False)
    for k in range(6): lathe(g, sub(B, 30*math.cos(k*TAU/6+.3), 30*math.sin(k*TAU/6+.3), 4.6), [(2.6, -.4), (2.6, .7), (1.6, 1.3)], 10)
    # four switches on the sloping back face
    up = nrm((0, 39, 56)); F0 = lambda u, z, w=0.: sub(fr(R, C, P(0, -2+39*(z-38.5)/56, z), X, up), u, 0, w); cup = lambda F, r, h=1.8: (g.use('Rubber', SOOT, .5), lathe(g, F, [(r, -2), (r, h-.8), (r-.9, h)], 36))
    F = F0(6.2, 82.5); cup(F, 13.2, 2.2); g.use('Rubber', (.27, .27, .26), .46); z_, pr = 2., []                                                                             # trim: ribbed cone
    for k in range(8): r_ = 11.4-1.38*k; pr += [(r_, z_), (r_-.25, z_+1.05), (r_-.95, z_+1.15)]; z_ += 1.32
    lathe(g, F, pr+[(.55, z_+.6), (.1, z_+.8)], 40)
    F = F0(-22.5, 82.); cup(F, 9.6, 3.4); g.use('Paint', (.50, .020, .014), .36); lathe(g, F, [(6.2, 2), (6.2, 9.4), (5.6, 10.4), (4.2, 11.), (.1, 11.1)], 32)                      # weapon release
    F = F0(-22.5, 57.5); cup(F, 10.8); g.use('Rubber', (.020, .020, .021), .42); lathe(g, F, [(8.6, 1.4), (8.4, 4.4), (6.6, 5.8), (.1, 6.4)], 32); [prism(g, sub(F, 0, 0, 4.4, rz=38), rr(2*math.sqrt(max(64-k*k, 4))-2, 1.3, .5, 2, 0, k), 2.6-.02*k*k, .4) for k in (-5.4, -2.7, 0, 2.7, 5.4)]     # target management
    F = F0(6.2, 56.5); cup(F, 10.6); g.use('Rubber', (.020, .020, .021), .42); lathe(g, F, [(8.8, 1.4), (8.8, 3.8), (8.0, 4.6), (.1, 4.2)], 36); [prism(g, sub(F, 7.1*math.cos(t), 7.1*math.sin(t), 4., rz=math.degrees(t)), rr(3.4, 6., .9, 2), 2.8, .6) for t in np.arange(4)*TAU/4]                 # display management
    # countermeasures on its pod, little-finger switch, missile step, trigger, paddle
    F = on(R, C, P(-26.2, 7.5, 13.6), (-.50, 0, .866), (0, 1., 0)); g.use('Rubber', SOOT, .5); lathe(g, F, [(9.4, -3), (9.4, 0), (8.2, .6), (8.6, 1.4), (7.4, 2.2), (6.8, 3.2)], 32); g.use('Rubber', (.30, .30, .285), .46); prism(g, sub(F, 0, 0, 2.6), circ(8., 7), 3.4, .9); [prism(g, sub(F, 0, k*4.9, 5.4), rr(12.4, 4.2, 1.3, 3), 2.8, .8) for k in (-1, 1)]; prism(g, sub(F, 0, 0, 5.4), rr(4.4, 7, .8, 2), 2.8, .6)
    F = on(R, C, P(-15., 15.6, -47.5), (-.93, .37, 0)); cup(F, 6.6, 3.4); g.use('Rubber', (.30, .30, .285), .46); lathe(g, F, [(4.4, 2), (4.4, 8.6), (3.8, 9.3), (.1, 9.4)], 26)
    F = on(R, C, P(20.6, 34, 74.5), (.985, .17, 0)); cup(F, 6.2, 2.4); g.use('Rubber', SHELL, .42); lathe(g, F, [(4.6, 1), (4.6, 5.6), (3.9, 6.4), (.1, 6.5)], 26)
    g.use('Paint', (.36, .020, .014), .40); L_ = lambda O: [C+R@P(-1.5, *q(*p)) for p in O]; sweep(g, spl(L_(((156, 139), (156.5, 146), (155, 153), (150.5, 160.5))), 14), rsec(12.5, 5., 1.8, 3), up=(0, 1, .1), scale=np.linspace(1.15, .85, 14)); g.use('Enamel', BK, .42); sweep(g, spl(L_(((163, 145), (163, 152), (161, 159))), 8), rsec(10, 7, 1.5, 2), up=(0, 1, .1))
    L_ = lambda O: [C+R@P(0, *q(*p)) for p in O]; g.use('Enamel', BK, .40); sweep(g, spl(L_(((153, 256), (151.5, 240), (149, 222), (145, 207), (141, 199))), 22), rsec(21, 4.6, 1.8, 3), up=(0, 1, .1)); sweep(g, spl(L_(((172, 254), (160, 257), (153, 256))), 8), rsec(17, 8, 2, 2), up=(0, 0, 1)); g.use('Metal', (.30, .30, .29), .38); lathe(g, fr(R, C, P(-13.5, *q(153, 256)), Y, Z), [(3., -.4), (4.3, 0), (4.3, 27), (3., 27.5)], 20)
def screw(g, F, u=0, v=0, w=0., r=2.5): m, c, k = g.mi, g.c, g.r; g.use('Metal', (.30, .30, .29), .4); lathe(g, sub(F, u, v, w), [(r, -.2), (r, .5), (r*.72, .9)], 14); g.mi, g.c, g.r = m, c, k
