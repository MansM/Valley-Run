"""HGU-55/P-type helmet, visor, MBU-20/P-type mask, hose. Head-local axes: +Y forward, +Z up, origin at the helmet centre."""
from parts import *
from scipy.spatial import cKDTree
C0 = np.array((0, -.012, .0))
def shell(p, g=0.):
    q = np.array(p, np.float32); q[:, 0] = np.abs(q[:, 0]); d = ell(q, (0, -.006, .010), (.1165, .1400, .1330)); e = ell(q, (.080, -.004, -.050), (.0445, .070, .078)); d = smin(d, e, .045); n = ell(q, (0, -.055, -.062), (.088, .075, .066)); d = smin(d, n, .05)
    return d-g
def hang(D): return np.arctan2(D[:, 0], D[:, 1]), np.arcsin(np.clip(D[:, 2], -1, 1))     # azimuth from +Y to +X, elevation
RIM = [(0, .125, .062), (.050, .116, .060), (.086, .080, .046), (.105, .043, .010), (.111, .026, -.040), (.106, .016, -.085), (.093, .003, -.117), (.080, -.012, -.130), (.066, -.056, -.128), (.042, -.098, -.118), (0, -.116, -.112)]
def rimloop(n):
    P = RIM+[(-x, y, z) for x, y, z in RIM[-2:0:-1]]; Q = spline(P, n, True); D = unit(Q-C0); r = march(shell, D, C0); return D, C0+D*r[:, None]
def lens(p): return ell(p, (0, .047, .036), (.1120, .1180, .1080))
def scuff(v, F, a): return v
def build_helmet():
    n, m = 216, 70; D, Rm = rimloop(n); pole = unit(np.array((0, -.42, .90))); s = np.linspace(0, 1, m); s = s**1.0; om = np.arccos(np.clip(D@pole, -1, 1)); V = np.empty((m, n, 3)); 
    for i, t in enumerate(s): V[i] = (np.sin((1-t)*om)[:, None]*D+np.sin(t*om)[:, None]*pole)/np.sin(om)[:, None]
    d = unit(V.reshape(-1, 3)); r = march(shell, d, C0); v = C0+d*r[:, None]; F = orient(v, quads(m, n, False, True)); add('Helmet shell', v, F, 'shell', 'head')
    # leather edge roll: thick pad round the face, thin bead at the nape
    N = unit(grad(shell, Rm.astype(np.float32))); fr = ss(-.085, -.02, Rm[:, 1]); T, N, B = frames(Rm, N, True); inw = B*np.sign((B*(Rm-pole*.1)).sum(1))[:, None]; inw = np.where(((Rm+B*.01-C0)@pole < (Rm-C0)@pole)[:, None], B, -B)
    k = 24; a = np.linspace(0, 2*np.pi, k, endpoint=False); w = .0062+.0118*fr; h = .0052+.0052*fr; u = arclen(Rm); G = np.empty((n, k, 3))
    for j, t in enumerate(a):
        x = np.cos(t); y = np.sin(t); G[:, j] = Rm+inw*((w*.72)[:, None]+(w*x)[:, None])+N*((h*y)[:, None]-(.004+.003*fr)[:, None])
    q = G.reshape(-1, 3); Ng = unit(q-(Rm+inw*(w*.72)[:, None]-N*.005).repeat(k, 0)); uu = np.repeat(u, k); ang = np.tile(a, n); cr = noise3(np.stack([uu*1.0, np.cos(ang)*.0035, np.sin(ang)*.0035], 1), 230, 3, 3)*.00026*np.repeat(fr, k)+noise3(q, 38, 5, 2)*.0006; q = q+Ng*cr[:, None]; dl = lens(q.astype(np.float32))+.0042; q = q-unit(grad(lens, q.astype(np.float32)))*np.where((q[:, 1] > .045) & (q[:, 2] > -.012), np.maximum(dl, 0), 0)[:, None]; add('Edge roll', q, orient(q, quads(n, k, True, True)) if False else fixloop(q, quads(n, k, True, True), Ng), 'leather', 'head', quv(n, k, u[:, None], (a*.011)[None], True, True, u[-1]+.003, 2*np.pi*.011))
    # black trim line between shell and roll
    v, F, uv = sweep(Rm+N*.0006, strap_sec(.0052, .0022, 7), N, True); add('Rim trim', v, F, 'rubber', 'head', uv)
    # inner liner
    m2 = 16; L = np.empty((m2, n, 3))
    for i, t in enumerate(np.linspace(0, .62, m2)): L[i] = (np.sin((1-t)*om)[:, None]*D+np.sin(t*om)[:, None]*pole)/np.sin(om)[:, None]
    d2 = unit(L.reshape(-1, 3)); r2 = march(shell, d2, C0)-.015-.008*np.repeat(np.linspace(0, 1, m2), n)**.5; add('Liner', C0+d2*r2[:, None], flip(orient(C0+d2*r2[:, None], quads(m2, n, False, True))), 'pad', 'head')
    return Rm, N, inw
def fixloop(v, F, N):
    a = v[F]; nf = np.cross(a[:, 2]-a[:, 0], a[:, 3]-a[:, 1]); return F if (nf*N[F[:, 0]]).sum() > 0 else flip(F)
def cap(name, f0, az, el, outline, h, bevel, mat, group='head', nu=150, nv=70, back=.0015, c=C0, sharp=None):
    """raised plate on a direction patch. outline(az,el) -> metres inside the edge; h = height above f0"""
    pass
def lowedge(az):
    """elevation-like height (metres) of the lower lens edge, with the nose cut-out"""
    a = np.abs(az); z = -.071+.014*ss(.75, 1.28, a); return z+.036*np.exp(-(a/.20)**2.6)
LC, LR = np.array((0, .047, .036)), np.array((.1120, .1180, .1080))          # visor: almost a ball, narrower than the helmet, tucked back to the bridge of the mask (measured on four photographs)
KN = np.array((.1090, .0460, .0560))                                         # pivot knob
HC = np.array((0, .020, .030))
def tgt(x, y, z): return (x, y+.012, z)          # aim a part at a point: direction from the shell centre
def hfull(p):
    """display unit without its cuts: a sleek cap that follows the visor and lies close to the shell, a soft ridge at each upper corner"""
    q = np.array(p, np.float32); q[:, 0] = np.sqrt(q[:, 0]**2+.0100**2); s = shell(q)-(.0062+.0050*ss(.02, .09, q[:, 1])); f = ell(q, (0, .035, .031), (.1125, .1255, .0980)); d = smin(s, f, .016)
    crest = smax(np.abs(q[:, 0])-.040, np.abs(q[:, 1]-.055)-.048, .012); d = d-.0022*(1-ss(-.010, .006, crest))*ss(.08, .11, q[:, 2])
    e = smin(cone(q, (.0760, .066, .0890), (.0950, .030, .0900), .0215, .0185), cone(q, (.0950, .030, .0900), (.0990, .012, .0800), .0185, .0150), .008); return smin(d, e, .016)
def house(p):
    q = np.asarray(p, np.float32); ax = np.abs(q[:, 0]); rk = np.sqrt((q[:, 1]-KN[1])**2+(q[:, 2]-KN[2])**2); front = .0705-.10*np.maximum(ax-.060, 0)-q[:, 2]; lobe = np.where(ax > .070, rk-.0235, .05); low = smin(front, lobe, .010); back = (.0135+.30*np.maximum(q[:, 2]-.088, 0))-q[:, 1]; back = smin(back, np.where(ax > .070, rk-.0290, .05), .012); return smax(smax(hfull(p), low, .0035), back, .0050)
def onhouse(d, up=(0, 1, 0), h=0.):
    d = unit(np.array([d], float)); r = march(hfull, d, HC, .05, .24); p = (HC+d*r[:, None])[0]; n = unit(grad(hfull, p[None].astype(np.float32)))[0]; return p+n*h, basis(n, up)
def lensat(az, z, off=0.):
    rx, ry, rz = LR+off; k = np.sqrt(np.maximum(1-((z-LC[2])/rz)**2, 0)); return np.stack([LC[0]+rx*np.sin(az)*k, LC[1]+ry*np.cos(az)*k, z], -1)
from scipy.interpolate import PchipInterpolator as PCH
_low = PCH([0, .10, .17, .25, .34, .42, .60, .80, .95, 1.06, 1.15, 1.23, 1.31, 1.42, 1.60], [-.0180, -.0200, -.0270, -.0375, -.0455, -.0480, -.0468, -.0462, -.0428, -.0355, -.0215, -.0050, .0085, .0190, .0360]); _top = PCH([0, .30, .80, 1.15, 1.35, 1.50, 1.60], [.0665, .0665, .0660, .0670, .0715, .0730, .0700])
_wid = PCH([0, .22, .31, .345, .375, .45, .70, .95, 1.10, 1.22, 1.32, 1.42, 1.60], [.0024, .0024, .0030, .0080, .0126, .0100, .0088, .0118, .0146, .0132, .0112, .0125, .0125])
def eyepart():
    for sg in (-1, 1):
        c = np.array((sg*.0315, .0745, -.0020)); a = unit(np.array((sg*-.03, 1., -.05))); lathe('Eyeball', c, a, [(0.0001, .0119)]+[(.0119*np.sin(t), .0119*np.cos(t)) for t in np.linspace(.12, 1.7, 14)], 'eyewhite', 'head', 36, None); lathe('Iris', c, a, [(0.0001, .01215)]+[(.0122*np.sin(t), .0122*np.cos(t)) for t in np.linspace(.08, .50, 8)], 'iris', 'head', 32, None); lathe('Pupil', c, a, [(0.0001, .01232)]+[(.01233*np.sin(t), .01233*np.cos(t)) for t in np.linspace(.05, .20, 4)], 'hole', 'head', 24, None)
        b = np.array([(sg*x, y, z) for x, y, z in ((.0145, .0985, .0190), (.0240, .0975, .0225), (.0350, .0925, .0235), (.0470, .0830, .0190))]); P = spline(b, 40); N = unit(P-np.array((0, .0, -.01))); w = np.interp(np.linspace(0, 1, 40), [0, .15, .6, 1], [.55, 1., .85, .25]); v, F, uv = sweep(P, rrect(.0085, .0034, .0015, 3), N, scale=np.stack([w, w], 1)); add('Eyebrow', v, F, 'brow', 'head', uv)
def face(p):
    """the face as far as it shows between visor, mask and helmet, or dimly through the tinted visor"""
    q = np.array(p, np.float32); q[:, 0] = np.sqrt(q[:, 0]**2+.003**2); d = ell(q, (0, .000, -.020), (.0800, .1000, .1160)); d = smin(d, ell(q, (.037, .058, -.045), (.036, .037, .034)), .018); d = smin(d, cone(q, (0, .090, .012), (0, .0985, -.032), .0080, .0098), .012); d = smin(d, cone(q, (.012, .0905, .0170), (.050, .072, .0140), .0085, .0085), .016); d = smax(d, -ell(q, (.0315, .1010, -.002), (.0190, .017, .0115)), .012); lid = ball(q, (.0315, .0745, -.0020), .0134); slit = ell(q, (.0318, .0900, -.0040), (.0125, .0120, .0031)); return smax(smin(d, lid, .004), -slit, .0012)
def build_face(): v, F = surf(face, (-.092, .0, -.105), (.092, .125, .062), .0014); v, F = decimate(v, F, 30000); add('Face', v, F, 'skin', 'head'); eyepart()
def build_visor():
    """JHMCS: sleek grey display unit, tinted see-through visor with a gold mirror, moulded black rim that clicks into clips on the shell, big pivot knobs"""
    v, F = surf(house, (-.135, -.030, .018), (.135, .185, .170), .0013); v, F = decimate(v, F, 46000); add('Visor housing', v, F, 'shell', 'head', sharp=50)
    nu, nv = 230, 90; az = np.linspace(-1.56, 1.56, nu); a_ = np.abs(az); t = np.linspace(0, 1, nv)[:, None]; zt, zb = _top(a_), _low(a_); e = ss(1.44, 1.56, a_); zm = (zt+zb)/2; zt = zt*(1-e**3)+(zm+.004)*e**3; zb = zb*(1-e**3)+(zm-.004)*e**3; Z = zt*(1-t)+zb*t; O = lensat(az[None], Z).reshape(-1, 3); F = orient(O, quads(nv, nu), tuple(LC)); add('Visor lens', O, F, 'visorj', 'head')
    # thin upper rim, moulded lower rim: thin round the nose, a step, then a broad wavy band that runs back to the tabs
    up = np.linspace(-1.50, 1.50, 200); P = lensat(up, _top(np.abs(up))); N = unit(P-LC); v, F, uv = sweep(P, rrect(.0020, .0022, .0007, 3), N); add('Visor top rim', v, F, 'plastic', 'head', uv, sharp=50)
    lo = np.linspace(-1.405, 1.405, 420); wv = _wid(np.abs(lo)); zc = _low(np.abs(lo)); P0 = lensat(lo, zc); T = unit(np.gradient(P0, axis=0)); N0 = unit((P0-LC)/LR**2); B = unit(np.cross(N0, T)); B = B*np.sign(B[:, 2:])
    P = P0+B*(wv*.5-.0012)[:, None]; P = lensat(np.arctan2(P[:, 0]/LR[0], (P[:, 1]-LC[1])/LR[1]), P[:, 2]); v, F, uv = sweep(P+N0*.0004, rrect(1., .0036, .0009/1., 3)*np.array((1, 1)), N0, scale=np.stack([wv, np.ones(420)], 1)); add('Visor moulded rim', v, F, 'plastic', 'head', uv, sharp=42)
    for sg in (-1, 1):
        # tab from the rim into the black clip on the shell
        i = 0 if sg < 0 else -1; s0 = P[i]; clip, Rc = onshell(tgt(sg*.115, .0230, -.0060)); m_ = P[i+(10 if sg < 0 else -10)]
        L_ = spline([m_, s0, s0*.62+clip*.38+Rc[:, 2]*.0062, clip+Rc[:, 2]*.0068, clip+Rc[:, 2]*.0066+unit(clip-s0)*.008], 26); w = np.interp(np.linspace(0, 1, 26), [0, .25, .6, 1], [1., 1.12, .86, .80]); v, F, uv = sweep(L_, rrect(.0130, .0034, .0011, 4), unit(L_-np.array((0, .02, .0))), scale=np.stack([w, np.ones(26)], 1)); add('Visor tab', v, F, 'plastic', 'head', uv, sharp=42)
        # dark hook-and-loop pad on the visor in front of the knob
        uu, vv = np.meshgrid(np.linspace(-1, 1, 22), np.linspace(1, -1, 26)); xu = uu*np.sqrt(1-.20*vv**2); xv = vv*np.sqrt(1-.20*uu**2); aa = 1.255+.155*xu-.050*xv; z = .0300+.0265*xv-.0060*xu*xv; ed = np.maximum(np.abs(uu), np.abs(vv)); th = .0008+.0016*(1-ss(.80, 1.0, ed)); G = [np.stack([lensat(sg*aa[i], z[i], 0.) for i in range(26)]).reshape(-1, 3)]; n_ = unit((G[0]-LC)/LR**2); G = [G[0]+n_*th.reshape(-1, 1), G[0]+n_*.0001]; F = orient(G[0], quads(26, 22), tuple(LC)); b = np.r_[np.arange(22), 22*np.arange(1, 26)+21, 25*22+np.arange(20, -1, -1), 22*np.arange(24, 0, -1)]; b1 = np.roll(b, -1); add('Visor pad', np.vstack(G), np.vstack([F, np.stack([b, b1, b1+572, b+572], 1)]), 'velcro', 'head')
        # pivot: flat black disc with five scallops, boss under it, two screws on the lobe behind
        k_ = KN*np.array((sg, 1, 1)); d = unit((k_-HC)[None]); r = march(hfull, d, HC, .05, .24); p = (HC+d*r[:, None])[0]; ax = unit(np.array((sg*.985, .10, .13))); lathe('Knob boss', p-ax*.004, ax, [(.0190, 0), (.0190, .0062), (.0178, .0074), (0.0001, .0074)], 'plastic', 'head', 48, 40); lathe('Visor knob', p+ax*.0034, ax, [(0.0001, .0082), (.0070, .0080), (.0110, .0084), (.0150, .0084), (.0166, .0072), (.0172, .0050), (.0172, .0004), (.0160, 0)], 'plastic', 'head', 70, 35, knurl=(5, .035, np.array([0, 0, 0, 1, 1, 1, 1, 0.]))); lathe('Knob screw', p+ax*.0116, ax, [(0.0001, .0006), (.0022, .0006), (.0028, 0), (.0028, -.001)], 'darkmetal', 'head', 20)
        for y, z in ((.0170, .0590), (.0230, .0445)): q_, Rq = onhouse(np.array((sg*.110, y, z))-HC, (0, 0, 1)); lathe('Unit screw', q_, Rq[:, 2], [(0.0001, .0004), (.0008, .0014), (.0030, .0012), (.0040, .0002), (.0040, -.001)], 'metal', 'head', 24)
        a0 = sg*1.0; c = lensat(np.array(a0), np.array(.0640)); n = unit(c-LC); R = basis(n, (0, 0, 1)); cube('Visor stop', c+n*.0044, (.0082, .0150, .0036), 'plastic', 'head', R, .0010); lathe('Stop screw', c+n*.0060-R[:, 1]*.0035, n, [(0.0001, .0010), (.0016, .0008), (.0022, 0)], 'plastic', 'head', 16)
    # dark fabric strips along the front edge, a gap for the latch
    for a0, a1 in ((-1.12, -.205), (.045, 1.12)):
        a = np.linspace(a0, a1, 130); d = np.stack([np.sin(a), np.cos(a), 0*a], 1); ab = np.abs(a); m_ = min(abs(a0), abs(a1)); en = np.minimum((a-a0)/.05, (a1-a)/.05).clip(0, 1)**.5; rows = []
        for dz in (.0125, .0100, .0075): 
            o_ = np.stack([0*a, .035+0*a, .0705-.10*np.maximum(np.abs(.112*np.sin(a))-.060, 0)+dz-.004*(1-en)+.0004*np.sin(a*11)], 1); lo_, hi_ = np.full(130, .05), np.full(130, .19)
            for _ in range(24): q_ = (lo_+hi_)/2; g_ = hfull((o_+d*q_[:, None]).astype(np.float32)) > 0; hi_ = np.where(g_, q_, hi_); lo_ = np.where(g_, lo_, q_)
            P = o_+d*lo_[:, None]; rows.append(P+unit(grad(hfull, P.astype(np.float32)))*.0014)
        zl = .0628-.0050*ss(.50, .60, ab)+.0055*ss(.92, 1.10, ab)+.0003*np.sin(ab*19)+.004*(1-en); a2 = np.arctan2(np.sin(a)/LR[0], np.cos(a)/LR[1]); hi2 = [lensat(a2, zl+(.0670-zl)*k, .0022) for k in (.8, .4, 0.)]; K = np.stack(rows+hi2); tt = np.linspace(0, 1, 6); from scipy.interpolate import CubicSpline as CS_; G = CS_(tt, K, axis=0)(np.linspace(0, 1, 16)); n_ = unit(G-np.array((0, .03, .02))); no = 16*130; ot = G.reshape(-1, 3); inn = (G-n_*.0011).reshape(-1, 3); F = orient(ot, quads(16, 130), (0, .03, .02)); b = np.r_[np.arange(130), 130*np.arange(1, 16)+129, 15*130+np.arange(128, -1, -1), 130*np.arange(14, 0, -1)]; b1 = np.roll(b, -1); add('Brow strip', np.vstack([ot, inn]), np.vstack([F, np.stack([b, b1, b1+no, b+no], 1)]), 'browstrip', 'head')
    # latch: black plate that grips the visor, lever above it; sits a little towards the pilot's left
    c = lensat(np.array(-.072), np.array(.0655)); n = unit(np.array((c[0], c[1]-LC[1], .035))); R = basis(n, (0, 0, 1)); cube('Latch plate', c+n*.0030-R[:, 1]*.0010, (.0390, .0125, .0062), 'plastic', 'head', R, .0014); [lathe('Latch screw', c+n*.0062+R[:, 0]*x-R[:, 1]*.0010, n, [(0.0001, .0007), (.0017, .0007), (.0024, 0)], 'darkmetal', 'head', 18) for x in (-.0150, .0150)]
    q_, Rq = onhouse(c+np.array((0, -.012, .024))-HC, (0, 0, 1)); cube('Visor latch', q_+Rq[:, 2]*.0040, (.0190, .0300, .0100), 'plastic', 'head', Rq, .0022); cube('Visor latch', (c+n*.0042+q_+Rq[:, 2]*.004)/2+R[:, 1]*.0010, (.0160, .0200, .0085), 'plastic', 'head', R, .0016); [cube('Latch rib', q_+Rq[:, 2]*.0092+Rq[:, 1]*u, (.0150, .0018, .0014), 'plastic', 'head', Rq, .0006) for u in (-.0085, -.0045, -.0005)]
    # connector cover on the crown with two legs towards the front
    p, R = onhouse(np.array((0, .050, .140))-HC, (0, 1, 0)); bx = lambda x0, y0, x1, y1, c=.0035: [(x0+c, y0), (x1-c, y0), (x1, y0+c), (x1, y1-c), (x1-c, y1), (x0+c, y1), (x0, y1-c), (x0, y0+c)]
    plate('Connector cover', p, R, np.array(bx(-.0265, -.0300, .0265, .0090)), .0088, 'plastic', r=.0022, bend=hfull); plate('Connector cover', p, R, np.array(bx(-.0190, -.0250, .0190, .0040)), .0112, 'plastic', r=.0020, bend=hfull); [plate('Connector leg', p, R, np.array(bx(sg*.0245-.0052, .004, sg*.0245+.0052, .0270, .0020)), .0030, 'plastic', bend=hfull) for sg in (-1, 1)]; plate('Connector leg', p, R, np.array(bx(-.0290, .0060, .0290, .0105, .0015)), .0032, 'plastic', bend=hfull)
    t_ = np.linspace(0, 2*np.pi, 24, endpoint=False); sl = lambda rx, ry, an: np.stack([(np.sign(np.cos(t_))*(rx-ry)+ry*np.cos(t_))*np.cos(an)-ry*np.sin(t_)*np.sin(an), (np.sign(np.cos(t_))*(rx-ry)+ry*np.cos(t_))*np.sin(an)+ry*np.sin(t_)*np.cos(an)], 1)
    for x, y, z, rx, ry, an in ((.038, .082, .124, .0044, .0036, 0), (-.038, .082, .124, .0044, .0036, 0), (.030, .112, .106, .0040, .0034, 0), (-.026, .112, .106, .0040, .0034, 0), (.026, .122, .098, .0092, .0028, 0), (.060, .108, .104, .0082, .0022, .75)): p, R = onhouse(np.array((x, y, z))-HC, (0, 0, 1)); plate('Unit hole', p, R, sl(rx, ry, an), .0004, 'hole', bend=hfull)
    # wedge-shaped sight window, only on the pilot's left
    p, R = onhouse(np.array((-.0900, .0640, .0990))-HC, (0, 0, 1)); plate('Sight window', p, R, np.array([(-.0060, -.0125), (.0060, -.0090), (.0075, .0105), (-.0010, .0130)]), .0010, 'glassblack', bend=hfull); cube('Sight prism', p+R[:, 2]*.0018, (.0095, .0060, .0050), 'plastic', 'head', R, .0010)
    # black optics between forehead and visor, dimly visible through the glass
    cube('Optics', (.004, .1140, .0600), (.150, .026, .020), 'plastic', 'head', None, .006); lathe('Optics lens', (.0340, .1260, .0540), (0, .75, -.66), [(.0120, -.012), (.0120, .004), (.0105, .0060), (.0095, .0045), (0.0001, .0052)], 'glassblack', 'head', 36)
def onshell(d, up=(0, 0, 1), h=0.):
    d = unit(np.array([d], float)); r = march(shell, d, C0); p = (C0+d*r[:, None])[0]; n = unit(grad(shell, p[None].astype(np.float32)))[0]; return p+n*h, basis(n, up)
def plate(name, p, R, poly, t, mat, r=.0008, group='head', bend=None):
    """extruded outline with a small bevel, optionally wrapped on the shell"""
    P = np.array(poly, float); c = P.mean(0); k = len(P); rings = [(1., 0), (1., t-r), (1-r/np.abs(P-c).max(), t), (.55, t), (.02, t)]; V = [] 
    for s, z in rings: q = c+(P-c)*s; V.append(np.c_[q, np.full(k, z)])
    q = np.vstack(V); v = p+q@R.T
    if bend: g = np.asarray(v, np.float32); d = bend(g); n = unit(grad(bend, g)); v = v-n*(d-q[:, 2])[:, None]
    F = quads(len(rings), k, False, True); return add(name, v, orient(v, F, p-R[:, 2]*.01), mat, group, sharp=30)
def rpoly(w, h, r, k=5, notch=0.): q = rrect(w, h, r, k); return q
def build_hardware():
    for sg in (-1, 1):
        # bayonet receiver: rounded metal plate with a raised centre tongue and four screws
        p, R = onshell(tgt(sg*.115, .0030, -.0540)); poly = rpoly(.026, .034, .009, 7); plate('Bayonet receiver', p, R, poly, .0024, 'metal', bend=shell); plate('Receiver tongue', p+R[:, 2]*.0022, R, rpoly(.015, .037, .004, 5), .0036, 'metal', bend=lambda q: shell(q)-.0020)
        for a, b in ((-.0098, .011), (.0098, .011), (-.0098, -.011), (.0098, -.011)): lathe('Screw', p+R@np.array((a, b, .0023)), R[:, 2], [(0, .0009), (.0014, .0009), (.0020, .0004), (.0021, -.0006)], 'brass', 'head', 16)
        # black strap clip above the receiver
        p, R = onshell(tgt(sg*.115, .0230, -.0060)); plate('Clip base', p, R, rpoly(.026, .034, .0125, 8), .0020, 'plastic', bend=shell); cube('Clip', p+R[:, 2]*.0066, (.0225, .0165, .0120), 'plastic', 'head', R, .0036)
        for b in (-.0126, .0126): lathe('Screw', p+R@np.array((0, b, .0020)), R[:, 2], [(0, .0008), (.0012, .0008), (.0018, .0003), (.0018, -.0006)], 'metal', 'head', 14)
        # snap tab on webbing at the temple
        p, R = onshell(tgt(sg*.115, .0080, .0270), (0, -.55, 1)); plate('Snap tab', p, R, rpoly(.0240, .0540, .005, 5)+np.array((0, .0060)), .0022, 'webblack', bend=shell); lathe('Snap', p+R@np.array((0, -.0090, .0022)), R[:, 2], [(0, .0010), (.0030, .0010), (.0036, .0018), (.0050, .0016), (.0056, .0004), (.0056, -.001)], 'metal', 'head', 28)
        # nape strap anchor and buckle low at the back corner
        p, R = onshell((sg*.100, -.030, -.100)); plate('Nape tab', p, R, rpoly(.020, .030, .004, 4), .0020, 'webblack', bend=shell); cube('Nape buckle', p+R[:, 2]*.0038+R[:, 1]*.006, (.026, .010, .0050), 'plastic', 'head', R, .0018); lathe('Snap', p+R@np.array((0, -.006, .0020)), R[:, 2], [(0, .0010), (.0028, .0010), (.0034, .0018), (.0046, .0016), (.0052, .0004), (.0052, -.001)], 'metal', 'head', 28)
    # vinyl grip pads and vents on the crown rear
    for sg in (-1, 1): p, R = onshell((sg*.055, -.10, .085), (0, 1, .2)); plate('Velcro pad', p, R, rpoly(.030, .042, .005, 4), .0014, 'velcro', bend=shell)
    # moulded seam round the back of the shell
    az = np.radians(np.linspace(118, 242, 120)); d = np.stack([np.sin(az), np.cos(az), np.full(120, -.42)], 1); d = unit(d); P = C0+d*march(shell, d, C0)[:, None]; N = unit(grad(shell, P.astype(np.float32))); v, F, uv = sweep(P-N*.0004, strap_sec(.0030, .0018, 5), N); add('Shell seam', v, F, 'shell', 'head', uv)
    # comms cord from the left rear, looped forward under the ear cup to the mask
    p0, R0 = onshell(tgt(-.105, -.0760, -.0300)); lathe('Comms socket', p0, R0[:, 2], [(0, .010), (.0048, .010), (.0062, .008), (.0062, .002), (.0085, .001), (.0085, -.003)], 'plastic', 'head', 28)
    P = spline([p0+R0[:, 2]*.008, p0+R0[:, 2]*.020+np.array((0, .006, -.006)), (-.1270, -.0400, -.0860), (-.1240, .0050, -.1250), (-.1130, .0640, -.1560), (-.0920, .1240, -.1620), (-.0675, .1600, -.1560)], 110); tube('Mic lead', P, .0050, 'rubber', 'head', 14); tube('Mic lead sleeve', P[4:22], .0066, 'plastic', 'head', 14); tube('Mic lead sleeve', P[92:], .0068, 'plastic', 'head', 14)
    return
# ------------------------------------------------------------------ oxygen mask
def fp(q):
    """silicone facepiece: nose cone running into a broad chin cup"""
    x = q.copy(); x[:, 0] = np.abs(x[:, 0]); d = cone(x, (0, .108, -.034), (0, .122, -.082), .0115, .0275); d = smin(d, cone(x, (.010, .098, -.070), (.030, .080, -.088), .020, .024), .022); d = smin(d, ell(x, (0, .092, -.108), (.050, .050, .036)), .022); d = smin(d, cone(x, (.030, .075, -.082), (.052, .050, -.098), .020, .017), .02); return smin(d, cone(x, (.0100, .1020, -.0450), (.0480, .0760, -.0640), .0085, .0110), .012)
def facecut(q): return -(q[:, 1]-(.066+.42*np.abs(q[:, 0])*0-.30*np.abs(q[:, 0])+.22*np.maximum(q[:, 2]+.07, 0)))
def facepiece(q):
    d = fp(q); d = np.maximum(d, facecut(q)); lip = np.sqrt(np.maximum(np.abs(facecut(q))-.0, 0)**2+np.maximum(d*0+np.abs(fp(q)-.0025), 0)**2)-.0036; return smin(d, lip, .004)
def topw(z):
    """half width of the hard shell's upper part at height z: slim nose ridge flaring into the valve body"""
    return np.interp(z, [-.112, -.094, -.0880, -.0820, -.0760, -.0660, -.0560, -.0460, -.0360, -.0200], [.080, .080, .0660, .0530, .0465, .0365, .0262, .0165, .0098, .0080]).astype(np.float32)
_TR = np.array([(.0178, -.0480), (.0318, -.0672), (.0205, -.0702)], np.float32)
def tear(q, r=.0034):
    """teardrop opening in the shell (seen from the front), signed distance"""
    x = np.stack([np.abs(q[:, 0]), q[:, 2]], 1); e = np.roll(_TR, -1, 0)-_TR; d = np.full(len(x), 1e9, np.float32); s_ = np.sign(e[0, 0]*e[2, 1]-e[0, 1]*e[2, 0]); ins = np.full(len(x), 1e9, np.float32)
    for i in range(3): v = x-_TR[i]; h = np.clip(v@e[i]/(e[i]@e[i]), 0, 1); w = v-e[i]*h[:, None]; d = np.minimum(d, (w*w).sum(1)); ins = np.minimum(ins, s_*(v[:, 0]*e[i, 1]-v[:, 1]*e[i, 0]))
    return -np.sqrt(d)*np.sign(ins)-r
def insert(q):
    """soft grey silicone that bulges a little through the opening"""
    return smax(smax(fp(q)-.0036-.0010*ss(.0005, .0060, -tear(q)), tear(q, .0040), .0008), .080-q[:, 1], .001)
VP = np.array((.0315, .1290, -.0945))
def patch_dir(sg): return unit(np.array((sg*.60, .78, -.17)))
RB = np.array([[1, 0, 0], [0, .955, -.296], [0, .296, .955]], float)     # centre block axes (columns): its face leans back at the top
def hard(q):
    x = q.copy(); x[:, 0] = np.abs(x[:, 0]); o = fp(q)-.0038; w = topw(q[:, 2]); s = (topw(q[:, 2]+.0008)-topw(q[:, 2]-.0008))/.0016; up = (x[:, 0]-w)/np.sqrt(1+s*s); back = (.088-.62*np.maximum(x[:, 0]-.030, 0))-q[:, 1]; low = -(q[:, 2]+.1165-.10*x[:, 0]); d = smax(o, smax(smax(up, back, .010), low, .008), .0030)
    d = smin(d, smax(cone(x, (0, .1240, -.034), (0, .1470, -.074), .0068, .0140), smax(up, -(q[:, 2]+.09), .004), .003), .009)                             # nose ridge
    dv = patch_dir(1).astype(np.float32); r = x-VP.astype(np.float32); h = r@dv; rad = np.sqrt(np.maximum((r*r).sum(1)-h*h, 0)); d = smin(d, smax(rad-.0222, np.abs(h+.010)-.0125, .003), .008)     # valve seats
    y = q-np.array((0, .1500, -.0800), np.float32); y = y@RB.astype(np.float32); y[:, 0] = y[:, 0]*(1+.30*np.clip(-y[:, 2]/.0195, 0, 1)+.22*np.clip((y[:, 2]-.010)/.0095, 0, 1)); d = smin(d, rbox(y, (0, 0, 0), (.0142, .0125, .0190), .0042), .0050); return smax(d, -tear(q), .0016)
MC, MS = np.array((0, .085, -.030)), 1.05
def big(p): return MC+(np.asarray(p, float)-MC)*MS
def elbow():
    """centre line of the short swivel elbow on the wearer's left, and the grey cuff that follows it"""
    d = patch_dir(-1); e = np.array((-VP[0], VP[1], VP[2]))+d*.0040; dn = unit(np.array((-.10, -.10, -1.))); a = e+d*.0135; q = spline([e, e+d*.0070, a+dn*.0050, a+dn*.0125-d*.0005], 30); return e, d, q, unit(q[-1]-q[-3])
def build_mask():
    i0 = len(PARTS); lo, hi = (-.085, .02, -.165), (.085, .185, -.010); v, F = surf(facepiece, lo, hi, .0015); v, F = decimate(v, F, 14000); add('Facepiece', v, F, 'silicone', 'head')
    v, F = surf(hard, lo, hi, .0009); v, F = decimate(v, F, 36000); add('Mask shell', v, F, 'maskshell', 'head', sharp=60); v, F = surf(insert, (-.045, .070, -.082), (.045, .150, -.038), .0009); v, F = decimate(v, F, 9000); add('Mask insert', v, F, 'silicone', 'head')
    # valve on the wearer's right: wide domed grey cover with a flush black centre
    d = patch_dir(1); p = VP+d*.0025; lathe('Valve cover', p, d, [(.0200, -.004), (.0202, .0060), (.0197, .0086), (.0185, .0104), (.0168, .0113), (.0150, .0116), (.0140, .0113), (.0136, .0104), (.0133, .0075)], 'maskshell', 'head', 80, 50); lathe('Valve centre', p, d, [(0, .0118), (.0075, .0116), (.0114, .0110), (.0126, .0099), (.0128, .0078), (.0128, .0060)], 'maskshell', 'head', 64, 50); lathe('Valve groove', p, d, [(.0138, .0082), (.0122, .0082)], 'rubber', 'head', 48)
    # hose joint on the wearer's left: ribbed boss, short swivel elbow, grey cuff with a clamp ear
    e, d, q, dn = elbow(); pf = [(.0212, -.006), (.0214, .0010)]
    for i in range(4): pf += [(.0214, .0016+i*.0019), (.0205, .0021+i*.0019), (.0205, .0028+i*.0019), (.0213, .0033+i*.0019)]
    pf += [(.0200, .0098), (.0176, .0106), (0, .0106)]; lathe('Hose boss', e-d*.0040, d, pf, 'maskshell', 'head', 72, 40); tube('Elbow', q, .0163, 'maskshell', 'head', 40, np.interp(np.linspace(0, 1, 30), [0, .16, .17, .23, .24, .70, .71, .78, .79, 1], [1.06, 1.06, 1.0, 1.0, .945, .90, .955, .955, .90, .90]))
    c = q[-1]-dn*.0050; lathe('Hose cuff', c, dn, [(.0138, -.0006), (.0166, .0000), (.0173, .0012), (.0173, .0125), (.0170, .0138), (.0166, .0142), (.0150, .0142)], 'greyplastic', 'head', 56, 40)
    R = basis(dn, (0, 1, 0)); out = unit(np.array((-.93, .36, 0))); out = unit(out-(out@dn)*dn); sd = np.cross(dn, out)
    for s in (-1, 1): cube('Clamp ear', c+dn*.0065+out*.0220+sd*s*.0021, (.0014, .0110, .0105), 'greyplastic', 'head', np.stack([sd, out, dn], 1), .0006)
    lathe('Clamp screw', c+dn*.0065+out*.0240+sd*.0030, sd, [(0, .0012), (.0016, .0012), (.0022, .0006), (.0022, -.0070)], 'darkmetal', 'head', 18)
    # centre block: two dark screws, small light window, microphone cable with its coil
    f = lambda a, b, h=0.: np.array((0, .1500, -.0800))+RB@np.array((a, .0125+h, b))
    for sg in (-1, 1): lathe('Mask screw', f(sg*.0082, .0098), RB[:, 1], [(0, -.0004), (.0011, -.0004), (.0012, .0008), (.0022, .0008), (.0027, .0003), (.0027, -.0010)], 'darkmetal', 'head', 20, 30)
    cube('Light panel', f(0, -.0030, .0002), (.0190, .0014, .0175), 'glassblack', 'head', RB, .0006); lathe('Mask light', f(.0020, -.0075, .0008), RB[:, 1], [(0.0001, .0009), (.0012, .0007), (.0018, 0)], 'redlamp', 'head', 16); [cube('Light bars', f(x, .0010, .0009), (.0016, .0005, .0022), 'redlow', 'head', RB, .0002) for x in (-.0045, -.0015, .0015, .0045)]
    a = f(-.0020, -.0190, -.0050); b = c+dn*.0060+unit(np.array((.55, .84, 0)))*.0195; q0 = spline([a, a+np.array((0, .0030, -.0100)), a+np.array((-.0020, .0060, -.0230)), a+np.array((-.0090, .0070, -.0330))], 30); tube('Mic cable', q0, .0017, 'rubber', 'head', 10); s = q0[-1]; ax = unit(b-s); n = 150; t = np.linspace(0, 1, n); R = basis(ax, (0, 0, 1)); L = np.linalg.norm(b-s); ang = 2*np.pi*7*t; k = np.minimum(np.minimum(t, 1-t)/.07, 1); H = s+ax*(t*L)[:, None]+np.array((0, .3, -1.))*(np.sin(np.pi*t)*.0030)[:, None]+(R[:, 0]*np.cos(ang)[:, None]+R[:, 1]*np.sin(ang)[:, None])*(.0040*k)[:, None]; tube('Mic cable', H, .0015, 'rubber', 'head', 8)
    # webbing that runs round the chin under the valves
    az = np.radians(np.linspace(-66, 66, 70)); D = unit(np.stack([np.sin(az), np.cos(az), -.62-.02*np.cos(az)], 1)); cc = np.array((0, .085, -.085)); P = cc+D*march(fp, D, cc, .01, .12)[:, None]; N = unit(grad(fp, P.astype(np.float32))); v, F, uv = sweep(P+N*.0012, strap_sec(.0100, .0020), N); add('Chin strap', v, F, 'webblack', 'head', uv); ce = (P[0].copy(), P[-1].copy())
    for p in PARTS[i0:]: p['v'] = big(p['v']).astype(np.float32)
    # side harness: webbing to a dull steel cheek plate, hinge, and the arm that runs up and back over the receiver
    for sg in (-1, 1):
        rc, R = onshell(tgt(sg*.115, .0030, -.0540)); up0 = big(np.array((sg*.0400, .1060, -.0800))); lo0 = big(ce[0] if sg < 0 else ce[1]); bk = np.array((sg*.0790, .0880, -.0820)); hg = np.array((sg*.1085, .0520, -.1010)); o0 = np.array((0, .02, -.085))
        ax = unit(hg-bk); nn = unit(np.array((sg*.80, .60, 0.))); nn = unit(nn-(nn@ax)*ax); wd = np.cross(ax, nn); wd = wd*np.sign(wd[2])
        for a0, k, dz in ((up0, 1, .0105), (lo0, -1, -.0085)):
            en = bk+wd*dz+ax*.002; P = spline([a0+unit(a0-o0)*np.array((-.2, 1, 1))*.0010, a0*.55+en*.45+unit(np.array((sg*.7, .7, 0)))*.0045, en+nn*.0012], 36); o = unit(P-o0); v, F, uv = sweep(P, strap_sec(.0125, .0021), o); add('Mask strap', v, F, 'webblack', 'head', uv); T, N, B = frames(P, o)
            i = 15; cube('Ladder buckle', P[i]+N[i]*.0008, (.0165, .0036, .0085), 'plastic', 'head', np.stack([B[i], N[i], T[i]], 1), .0012)
            tl = spline([P[i]+N[i]*.0022, P[i+7]+N[i]*.0046, P[i+13]+N[i]*.0070+np.array((0, 0, -.002*k))], 16); v, F, uv = sweep(tl, strap_sec(.0120, .0019), np.repeat(N[i][None], 16, 0)); add('Strap tail', v, F, 'webblack', 'head', uv)
        P = spline([bk-ax*.0030, bk+(hg-bk)*.35+nn*.0030, bk+(hg-bk)*.75+nn*.0046, hg+nn*.0020], 44); w = np.interp(np.linspace(0, 1, 44), [0, .04, .30, .62, .88, 1], [2.75, 3.05, 2.55, 1.55, 1.15, .95]); v, F, uv = sweep(P, rrect(.0100, .0015, .0006), np.repeat(nn[None], 44, 0), scale=np.stack([w, np.ones(44)], 1)); add('Cheek plate', v, F, 'dullmetal', 'head', uv, sharp=40)
        top = rc+R[:, 2]*.0088; ar = unit(top-hg); e1 = top+ar*.0230; nr = R[:, 2]-(R[:, 2]@ar)*ar; nr = unit(nr); Q = spline([hg-ar*.0050+nr*.0008, hg+(top-hg)*.5+nr*.0022, top, e1], 60); w = np.interp(np.linspace(0, 1, 60), [0, .03, .10, .90, .97, 1], [.45, .85, 1., 1., .80, .40]); v, F, uv = sweep(Q, rrect(.0134, .0030, .0010), np.repeat(nr[None], 60, 0), scale=np.stack([w, np.ones(60)], 1)); add('Bayonet arm', v, F, 'dullmetal', 'head', uv, sharp=40)
        sd = np.cross(ar, nr); lathe('Bayonet hinge', hg+nr*.0004-sd*.0066, sd, [(0.0001, .0132), (.0026, .0132), (.0026, 0), (0.0001, 0)], 'dullmetal', 'head', 18); [lathe('Rivet', Q[i]+nr*.0014, nr, [(0.0001, .0010), (.0014, .0008), (.0021, .0001), (.0021, -.0006)], 'dullmetal', 'head', 16) for i in (8, 55)]
def hose_path():
    """aircraft space; starts inside the grey cuff and ends at the chest connector"""
    e, d, q, dn = elbow(); return big(q[-1]+dn*.0070)+np.array((0, 2.47, .885))
if __name__ == '__main__':
    import time; t = time.time(); build_helmet(); print('helmet', time.time()-t); build_visor(); build_face(); build_hardware(); print('hw', time.time()-t); build_mask(); print('mask', time.time()-t); import pickle; pickle.dump(PARTS, open(CA+'head.pkl', 'wb')); print(sum(len(p['F'])*(p['F'].shape[1]-2) for p in PARTS))
