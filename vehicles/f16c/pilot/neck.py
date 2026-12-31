"""Neck with jaw and face in one skin, undershirt, open collar, unzipped front, helmet chin strap. Aircraft space; w = how far each point follows the head."""
from gear import *
import gear, head
from suit import neckring, vee, VB
from scipy.spatial import cKDTree
HC = HEAD.astype(np.float32); up_ = unit(np.array((0, -.45, .89)))                    # helmet centre, direction of the neck column
def psk(P, iso): return proj(P, iso)
def chainf(p, P, R, k):
    """soft rope of tapered capsules"""
    d = None
    for a, b, r, q in zip(P[:-1], P[1:], R[:-1], R[1:]): c = cone(p, a, b, r, q); d = c if d is None else smin(d, c, k)
    return d
def polyd(v, P): t, _ = cKDTree(spline(P, 260)).query(v); return t
def _line(P, iso): return psk(np.array(P, float), iso).astype(np.float32)
SCM = _line([(.0625, 2.446, .800), (.0590, 2.474, .768), (.0470, 2.512, .730), (.0300, 2.552, .694), (.0125, 2.592, .662)], -.0046)      # sternomastoid: behind the ear to the breastbone
SCC = _line([(.0590, 2.474, .768), (.0530, 2.505, .727), (.0470, 2.545, .690), (.0430, 2.590, .664)], -.0062)                              # its collarbone branch
CLA = _line([(.0190, 2.612, .652), (.0500, 2.610, .656), (.0850, 2.596, .664), (.1250, 2.575, .669), (.1600, 2.562, .667)], -.0048)     # collarbone
VEI = _line([(.0600, 2.480, .766), (.0590, 2.500, .738), (.0600, 2.520, .712), (.0560, 2.556, .684)], .0012)                               # external jugular vein
_y = lambda z: float(psk(np.array([(0, 2.55, z)]), 0.)[0, 1])
def facef(x):
    """head-local, x already mirrored"""
    d = ell(x, (0, -.004, .012), (.075, .092, .098)); d = smin(d, ell(x, (0, .026, -.058), (.055, .056, .052)), .03); d = smin(d, ell(x, (.032, .058, -.042), (.024, .024, .020)), .02)
    d = smin(d, chainf(x, A((0, .071, -.106), (.018, .067, -.105), (.036, .046, -.100), (.050, .012, -.088), (.056, -.012, -.055)), (.0165, .0160, .0145, .0140, .0125), .010), .018)          # jaw bone
    d = smin(d, cone(x, (0, .084, -.022), (0, .100, -.052), .007, .011), .012); d = smin(d, cone(x, (0, .078, .004), (.040, .066, .004), .010, .010), .015); return smax(d, -ell(x, (.030, .092, -.018), (.018, .014, .012)), .010)
def neckskin(p):
    q = p.copy(); q[:, 0] = np.abs(q[:, 0]); d = skin(p); d = smin(d, chainf(q, SCM, (.0125, .0115, .0098, .0078, .0052), .004), .009); d = smin(d, chainf(q, SCC, (.0100, .0095, .0090, .0080), .004), .010); d = smin(d, chainf(q, CLA, (.0095, .0085, .0080, .0080, .0085), .004), .010)
    z = p[:, 2]; m = (z > .64) & (z < .76) & (q[:, 0] < .06) & (p[:, 1] > 2.48); e = np.full(len(p), 1., np.float32); w = q[m]
    if m.any():
        ya, yb, yc = _y(.723)+.0088, _y(.706)+.0022, _y(.694)+.0034; f = cone(w, (0, ya-.0090, .7225), (0, yb-.0085, .706), .0090, .0085); f = smin(f, cone(w, (0, ya-.0100, .725), (.0190, ya-.031, .731), .0080, .0065), .006); f = smin(f, ell(w, (0, yc-.0100, .694), (.0115, .0100, .0060)), .005); f = smin(f, cone(w, (0, yc-.0110, .688), (0, _y(.668)-.0100, .666), .0095, .0090), .006); e[m] = f
    d = smin(d, e, .0065); d = smax(d, -ell(q, _nt, (.0125, .0095, .0140)), .018); d = smax(d, -ell(q, _fo, (.0250, .0140, .0130)), .014)
    x = q-A(0, HC[1], HC[2]); m = z > .735; f = np.full(len(p), 1., np.float32); f[m] = facef(x[m]); return smin(d, f, .016)
_nt = (0, _y(.668)+.0100, .6660); _fo = psk(np.array([(.066, 2.560, .682)]), .0045)[0]            # hollow above the breastbone, hollow above the collarbone
def follow(v):
    """0 on the chest, 1 on jaw and skull: the bend is spread over the length of the neck"""
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; f = ss(2.490, 2.545, y); w = ss(.664, .782-.022*f, z); j = facef((np.stack([x, y, z], 1)-HC).astype(np.float32)); return np.maximum(w, ss(.014, .002, j)*(z > .73))
def build_neck():
    t = lambda *a: None; lo, hi = (-.118, 2.340, .600), (.118, 2.640, .950); f = lambda p: neckskin(p); D, o, h = grid(f, lo, hi, .0017); v, F, _, _ = measure.marching_cubes(D, 0.); v = (v*h+o).astype(np.float32); F = F.astype(np.int32); F = F if vol(v, F) > 0 else F[:, ::-1]; hx = v-HC
    # cut: chest under the suit, back of the skull and forehead inside the helmet
    tt = (v-B0)@T; dd = (v-B0)@FR; ph = np.maximum.reduce([.44-tt, np.abs(v[:, 0])-.112, np.where(hx[:, 2] > -.075, -(hx[:, 1]+.030)-np.maximum(-hx[:, 2]-.02, 0)*1.6, -1), hx[:, 2]-.058]); v, F = clip(v, F, ph); v, F = biggest(v, F); N = normals(v, F); hx = v-HC
    # creases lie across the neck column; a few finer ones under the jaw
    s = v[:, 2]-.42*(v[:, 1]-2.50); th = np.arctan2(v[:, 0], v[:, 1]-2.475); g = np.zeros(len(v)); n1 = noise3(np.stack([th*.055, 0*th, v[:, 2]*.4], 1), 30, 71, 3)
    for k, (s0, dp, wd, am, sl) in enumerate(((.7125, .00180, .0014, 1.55, .003), (.6845, .00140, .0013, 1.25, -.002), (.7290, .00115, .0012, 1.35, .0045), (.6985, .00080, .0011, .95, .001))):
        w = s-s0-.0016*noise3(np.stack([th*.06, 0*th+k, 0*th], 1), 28, 72+k, 2)-sl*np.cos(th*1.3); a = ss(am, am*.55, np.abs(th+.12*(k-1)))*np.clip(.75+.6*noise3(np.stack([th*.05, 0*th, 0*th+k], 1), 22, 80+k, 2), .1, 1.4); g += a*dp*(-np.exp(-(w/wd)**2)+.25*np.exp(-((np.abs(w)-wd*2.3)/(wd*1.4))**2))
    lx = (np.abs(v[:, 0]) < .014)*np.exp(-((v[:, 2]-.7225)/.010)**2)*(v[:, 1] > 2.53); g = g*(1-.7*lx)+n1*.00022; vis = ss(.80, .775, v[:, 2]); q = np.stack([np.abs(v[:, 0]), v[:, 1], v[:, 2]], 1); dv = polyd(q, VEI); g += .00055*np.exp(-(dv/.0021)**2); v = v+N*(g*vis)[:, None]
    # strained: tendons, muscles and veins stand out, the hollows deepen
    d1, d2 = polyd(q, SCM), polyd(q, SCC); pl = np.exp(-((q[:, 0]-(.024+.10*(.735-v[:, 2]).clip(0)))/.0032)**2)*ss(.755, .738, v[:, 2])*ss(.665, .69, v[:, 2])*(v[:, 1] > 2.50); fo = np.exp(-(np.linalg.norm((q-_fo)/(1.4, 1., 1.), axis=1)/.017)**2); nt = np.exp(-(np.linalg.norm(q-np.array(_nt), axis=1)/.013)**2)
    e = (.0036*np.exp(-(d1/.0095)**2)*(1+.6*ss(.72, .68, v[:, 2]))+.0024*np.exp(-(d2/.0085)**2)+.0017*np.exp(-(dv/.0024)**2)+.0014*pl-.0040*fo-.0045*nt+.0012*np.exp(-((v[:, 2]-.735)/.02)**2)*ss(.02, .05, q[:, 0]))*vis; dl = N*e[:, None]; dl[:, 2] += .0035*np.exp(-(v[:, 0]/.022)**2)*np.exp(-((v[:, 2]-.712)/.020)**2)*(v[:, 1] > 2.51)
    # masks for the skin shader
    beard = ss(-.030, -.055, hx[:, 2]-.55*(hx[:, 1]-.05).clip(-.1, .0))*ss(.020, .045, v[:, 1]-2.455)*ss(.700, .728, v[:, 2]-.10*(v[:, 1]-2.54)+.004*n1); red = np.clip(.30*np.exp(-(g/.0006).clip(-3, 0)**2)*0+.22*np.exp(-((neck0(v)-.010).clip(0)/.010)**2)*ss(.72, .69, v[:, 2])+.30*np.exp(-((v[:, 2]-.7225)/.012)**2)*np.exp(-(v[:, 0]/.016)**2)*(v[:, 1] > 2.53)+.18*np.exp(-(d1/.012)**2)+.22*n1, 0, 1); hair = ss(2.452, 2.425, v[:, 1])*ss(.722, .752, v[:, 2]+.004*n1); crease = np.clip(-g/.0009, 0, 1); vein = np.exp(-(dv/.0032)**2)*ss(.775, .76, v[:, 2])
    w = follow(v); nv = len(v); import pymeshlab as pm; m = pm.MeshSet(verbose=False); col = np.stack([beard, red, hair, np.ones(nv)], 1); m.add_mesh(pm.Mesh(v.astype(np.float64), F)); m.meshing_decimation_quadric_edge_collapse(targetfacenum=46000, preservenormal=True, preserveboundary=True, boundaryweight=2., planarquadric=True, planarweight=.0006); c = m.current_mesh(); v2, F2 = c.vertex_matrix().astype(np.float32), c.face_matrix().astype(np.int32)
    dk, i = cKDTree(v).query(v2, k=3); wk = 1/np.maximum(dk, 1e-6)**2; wk /= wk.sum(1, keepdims=True); tr = lambda a: (a[i]*(wk[..., None] if a.ndim > 1 else wk)).sum(1); p = add('Neck', v2, F2, 'neckskin', 'hose', w=follow(v2), attrs=dict(beard=tr(beard), red=tr(red), hair=tr(hair), crease=tr(crease), vein=tr(vein))); p['keys'] = {'Strained': tr(dl)}; print('neck', len(F2)); return p
# ------------------------------------------------------------------ undershirt
def shirtline(v):
    """crew neck: above the suit's seam behind and at the sides, across the pit of the throat in front"""
    f = ss(2.525, 2.60, v[:, 1])*ss(.088, .052, np.abs(v[:, 0])); return (neckring(v)-.0125)*(1-f)+((v-B0)@T-.4955)*f
def build_shirt():
    lo, hi = (-.120, 2.36, .56), (.120, 2.72, .735); nz = lambda p: noise3(p, 26., 91, 2)*.0011; g = lambda p: smin(skin(p), neckskin(p)+.0004, .005)-.0036-.5*nz(p).astype(np.float32); v, F = surf(g, lo, hi, .0036); t = (v-B0)@T; v, F = clip(v, F, np.maximum.reduce([shirtline(v), .375-t, np.abs(v[:, 0])-.116])); v, F = biggest(v, F); W = lambda q: follow(q)*.75
    add('Undershirt', v, F, 'undershirt', 'hose', w=W(v)); L = [l for l in loops(F) if np.ptp(np.arctan2(v[l][:, 0], v[l][:, 1]-2.49)) > 5]; l = min(L, key=lambda l: neck0(v[l]).mean()); Q = spline(gaussian(np.r_[v[l], v[l], v[l]].astype(float), 6)[len(l):2*len(l)], 180, True); N = unit(gaussian(np.r_[nrm(Q)]*3, 3).reshape(3, 180, 3)[1] if False else nrm(Q)); T_, N_, B_ = frames(Q, N, True); o = np.sign((B_*(Q-np.array((0, 2.49, .60)))*np.array((0, 0, 1))).sum(1).mean()); sec = np.array([(x, y) for x, y in ((-.0090, .0002), (-.0082, .0014), (-.0050, .0020), (0, .0022), (.0050, .0020), (.0078, .0016), (.0088, .0004), (.0080, -.0010), (0, -.0008), (-.0080, -.0006))]); vv, FF, uv = sweep(Q-B_*o*.004, sec, N, True); add('Undershirt rib', vv, FF, 'undershirt', 'hose', uv, w=W(vv))
# ------------------------------------------------------------------ collar and open zip
def over_field():
    """body plus life preserver as one distance grid: .0115 on the grid = just touching the preserver"""
    C, R = np.vstack([c for c, _ in gear.LPU]), np.concatenate([r for _, r in gear.LPU]); K = cKDTree(C); lo, hi = np.array((-.21, 2.33, .56)), np.array((.21, 2.74, .80))
    def f(p): d, i = K.query(p, k=6, distance_upper_bound=.06); i = np.where(np.isinf(d), 0, i); d = np.where(np.isinf(d), 1., d); return np.minimum(skin(p), (d-R[i]).min(1).astype(np.float32)+.0105)
    return f, grid(f, lo, hi, .005)
def neckline(n=360):
    """seam at the foot of the neck: angle 0 in front, turning to the right"""
    th = np.linspace(-np.pi, np.pi, n, endpoint=False); z = np.linspace(.735, .635, 41); r = np.linspace(.035, .16, 126); Z = np.empty((n, len(z), 3))
    for i, c in enumerate(z):
        P = np.stack([np.sin(th)[:, None]*r, 2.500+np.cos(th)[:, None]*r, np.full((n, len(r)), c)], -1); d = skin(P.reshape(-1, 3).astype(np.float32)).reshape(n, -1)-.0088; k = np.argmax(d > 0, 1).clip(1); a = np.arange(n); w = -d[a, k-1]/(d[a, k]-d[a, k-1]); R = r[k-1]+w*(r[1]-r[0]); Z[:, i] = np.stack([np.sin(th)*R, 2.500+np.cos(th)*R, 0*th+c], 1)
    e = neckring(Z.reshape(-1, 3)).reshape(n, -1); k = np.argmax(e < 0, 1).clip(1); a = np.arange(n); w = e[a, k-1]/(e[a, k-1]-e[a, k]); q = Z[a, k-1]*(1-w)[:, None]+Z[a, k]*w[:, None]; return th, gaussian(np.r_[q, q, q], 3)[n:2*n]
def build_collar():
    of, (D, lo, h) = over_field(); th, Q = neckline(); fr = (B0+T*.500)@np.array((0, 0, 1)); a0 = th[(th > 0) & (Q[:, 0] > .0405)][0]; n, m = 210, 34; u = np.linspace(a0, 2*np.pi-a0, n); q = np.stack([np.interp(np.where(u > np.pi, u-2*np.pi, u), np.r_[th, th[:1]+2*np.pi], np.r_[Q[:, k], Q[:1, k]]) for k in range(3)], 1); q = gaussian(q, 2); f = np.abs(np.pi-u)/(np.pi-a0); S = arclen(q); sg = np.where(u < np.pi, 1., -1.)
    Tn = unit(np.gradient(q, axis=0)); Au = unit(up_-(Tn@up_)[:, None]*Tn); Or = q-np.stack([0*u, np.interp(q[:, 2], [.62, .72], [2.525, 2.481]), q[:, 2]], 1); Or = unit(Or-(Or*Tn).sum(1, keepdims=True)*Tn*.0-(Or@up_)[:, None]*up_); fe = ss(.62, 1., f); fs = ss(.0, .55, f)
    hs = .031-.004*fs-.019*fe; hf = .038+.004*fs+.012*fe; lean = .10+.18*fs+.75*fe; chest = unit(np.stack([sg*.86, 0*u+.32, 0*u-.42], 1)); dn = unit(Or*.70-Au*.75); dn = unit(dn*(1-fe)[:, None]+chest*fe[:, None]); ps = .020*ss(.80, 1., f); fw = np.stack([0*u, 0*u+.45, 0*u-.85], 1)
    L = hs[:, None]+hf[:, None]; R = np.linspace(0, 1, m); C = np.empty((n, m, 3)); up2 = unit(Au+Or*lean[:, None]); kf = (hs/(hs+hf))
    for j, r in enumerate(R):
        s = r*(hs+hf); st = np.minimum(s, hs); fl = np.maximum(s-hs, 0); b = np.clip(fl/.007, 0, 1); C[:, j] = q-Au*.002+up2*st[:, None]+up2*(.0030*np.sin(np.pi*b))[:, None]+Or*(.0055*b)[:, None]+dn*np.maximum(fl-.004, 0)[:, None]+fw*(ps*(fl/hf)**1.2)[:, None]
    # room between neck and fold, outer leaf kept outside; then let the cloth settle over the preserver
    stand = (R[None] < kf[:, None]); x = C.reshape(-1, 3).astype(np.float32); st = stand.ravel(); k = np.repeat(np.clip((R[None]-kf[:, None])/.10, 0, 1)[..., None], 1, 2).ravel(); G = lambda p: of(np.asarray(p, np.float32)); dmin = np.where(st, .0062, .0070+.0075*k).astype(np.float32); dmax = np.where(st, .0062+.018*np.tile(R/.45, n).clip(0, 1)+.020*np.repeat(fe, m), .060).astype(np.float32)
    N0 = nrm(psk(x, .02)); N0 = gaussian(gaussian(N0.reshape(n, m, 3), 4).swapaxes(0, 1), 4).swapaxes(0, 1).reshape(-1, 3); N0 = unit(N0)          # lift straight off the body, so the leaf climbs onto the preserver instead of sliding off its edge
    for i in range(46):
        x = (x+N0*np.clip(dmin-G(x), 0, .003)[:, None]).astype(np.float32); X = x.reshape(n, m, 3).copy()
        if i < 40: X[1:-1, 3:-1] = .4*X[1:-1, 3:-1]+.15*(X[:-2, 3:-1]+X[2:, 3:-1]+X[1:-1, 2:-2]+X[1:-1, 4:]); X[1:-1, -1] = .5*X[1:-1, -1]+.25*(X[:-2, -1]+X[2:, -1])
        x = X.reshape(-1, 3)
    Fq = quads(n, m); Ft = np.vstack([Fq[:, :3], Fq[:, [0, 2, 3]]]); rest0 = x.astype(float).copy(); nzz = 1+.012*noise3(np.stack([np.repeat(S, m), np.tile(R*.075, n), 0*k], 1), 26, 33, 2)
    rest = lambda E: np.linalg.norm(rest0[E[:, 0]]-rest0[E[:, 1]], axis=1)*(nzz[E[:, 0]]+nzz[E[:, 1]])/2
    pin = np.ones(n*m); pin.reshape(n, m)[:, :2] = 0; x = cloth(x, Ft, rest, D, lo, h, dmin, dmax, pin, steps=26, iters=18, kb=.85, comp=1., dt=.006, damp=.2, grav=(0, 0, -2.), fric=.5); x = smooth(x, Ft, 2, .5, -.52).astype(float)
    Nn = normals(x.astype(np.float32), Ft); wv = noise3(x, 34, 31, 2); jr = np.minimum(np.minimum(np.arange(m)[::-1][None]*.0023, np.arange(n)[:, None]*.002), np.arange(n)[::-1][:, None]*.002).ravel(); cv = np.clip(.52+.09*wv-.34*np.exp(-((jr-.0062)/.0013)**2)-.22*np.tile(np.exp(-((R-.03)/.03)**2), n), 0, 1); puff = .0006*np.exp(-((jr-.003)/.0022)**2); x = x+Nn*(puff*0)[:, None]; inner = x-Nn*.0020; k = n*m; b = np.r_[np.arange(m-1), m-1+m*np.arange(n-1), (n-1)*m+np.arange(m-1, 0, -1), m*np.arange(n-1, 0, -1)]; b1 = np.roll(b, -1); FF = np.vstack([Fq, flip(Fq)+k, np.stack([b1, b, b+k, b1+k], 1)]); uv = np.stack([np.repeat(S, m), np.tile(R*.075, n)], 1); uv = np.vstack([uv, uv]); p = add('Suit collar', np.vstack([x, inner]), FF, 'suitplain', 'body', uv[FF].reshape(-1, 2), attrs={'cav': np.r_[cv, cv]}); gear.COLLAR = np.vstack([x, inner]); return p
def build_zip():
    """zip run down to the breastbone: closed part below, two open halves along the edges of the front"""

    t = np.linspace(VB, .20, 330); P = psk(np.stack([tp(0, a) for a in t]), .0118); P = gaussian(P, 6); N = unit(gaussian(nrm(P), 8)); v, F, uv = sweep(P, strap_sec(.030, .0016), N); add('Zip tape', v, F, 'webgreen2', 'body', uv); k = 330; tooth = lambda k: np.stack([np.where(np.arange(k) % 4 < 2, 1., .55), np.where(np.arange(k) % 4 < 2, 1., .45)], 1); v, F, uv = sweep(P+N*.0014, rrect(.0056, .0026, .0008, 2), N, scale=tooth(k)); add('Zip teeth', v, F, 'darkmetal', 'body', uv, sharp=40)
    i = 3; T_, N_, B_ = frames(P, N); R = np.stack([B_[i], T_[i], N_[i]], 1); cube('Zip slider', P[i]+N_[i]*.0040, (.0100, .0120, .0050), 'darkmetal', 'body', R, .0016); q = spline([P[i]+N_[i]*.0066, P[i+7]+N_[i]*.0070, P[i+26]+N_[i]*.0050, P[i+48]+N_[i]*.0036+B_[i]*.003], 40); v, F, uv = sweep(q, strap_sec(.0085, .0020), np.repeat(N_[i:i+1], 40, 0)); add('Zip pull', v, F, 'webgreen', 'body', uv)
    for s in (1, -1):
        t = np.linspace(VB-.002, .507, 150); P = psk(np.stack([tp(s*float(vee(a)), a) for a in t]), .0106); P = spline(gaussian(P, 2), 150); N = unit(gaussian(nrm(P), 5)); T_, N_, B_ = frames(P, N); o = (np.sign(B_[:, 0])*s)[:, None]; v, F, uv = sweep(P+B_*o*.0055+N_*.0004, strap_sec(.0150, .0018), N_); add('Zip tape', v, F, 'webgreen2', 'body', uv); v, F, uv = sweep(P-B_*o*.0018+N_*.0007, rrect(.0030, .0026, .0008, 2), N_, scale=tooth(150)); add('Zip teeth', v, F, 'darkmetal', 'body', uv, sharp=40)
# ------------------------------------------------------------------ helmet side of the neck: chin strap, ear cups, nape pad, headset cord
def build_chin():
    """moves with the helmet; built here because it lies on the jaw"""
    L = lambda P: np.asarray(P, float)-HC; f = lambda p: facef(np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1).astype(np.float32)); half = [(.0960, -.006, -.1050), (.0850, .016, -.1230), (.0640, .042, -.1390), (.0350, .062, -.1470), (0, .070, -.1490)]; P = spline(half+[(-x, y, z) for x, y, z in half[-2::-1]], 160); G = lambda p: neckskin((np.asarray(p)+HC).astype(np.float32)); d = G(P); P = P+unit(grad(G, P.astype(np.float32), 2e-3))*np.maximum(.0045-d, 0)[:, None]; P = spline(gaussian(P, 4), 160); N = -unit(np.array((0, .02, -.03))-P); v, F, uv = sweep(P, strap_sec(.0190, .0024), N); add('Chin strap', v, F, 'webblack', 'head', uv)
    i = slice(40, 121); r = np.abs(np.linspace(-1, 1, 81)); sc = np.sqrt(np.clip(1-r**6, 0, 1))*.9+.1; v, F, uv = sweep(P[i]+N[i]*.0016, rrect(.0270, .0068, .0030, 5), N[i], scale=np.stack([sc, sc], 1)); add('Chin pad', v, F, 'leather', 'head', uv)
    for sg in (-1, 1):
        j = 14 if sg > 0 else 145; T_, N_, B_ = frames(P, N); cube('Chin buckle', P[j]+N_[j]*.0016, (.0250, .0130, .0042), 'plastic', 'head', np.stack([B_[j], T_[j], N_[j]], 1), .0015); lathe('Chin snap', P[1 if sg > 0 else -2]+N_[1 if sg > 0 else -2]*.0012, N_[1 if sg > 0 else -2], [(0, .0012), (.0030, .0012), (.0036, .0020), (.0050, .0018), (.0056, .0004), (.0056, -.002)], 'metal', 'head', 28)
        # ear cup: hard shell with a soft ring against the head
        c = np.array((sg*.0985, -.014, -.040)); ax = unit(np.array((-sg, .10, .05))); q = np.linspace(0, 2*np.pi, 60, endpoint=False); R = basis(ax, (0, 0, 1)); ring = c+(np.stack([np.cos(q)*.026, np.sin(q)*.037, 0*q+.013], 1))@R.T; v, F, uv = sweep(ring, circ(.0095, 14), np.repeat(ax[None], 60, 0), True); add('Ear seal', v, F, 'leather', 'head', uv); cube('Ear cup', c, (.066, .088, .020), 'plastic', 'head', R, .0098)
    # nape pad: quilted roll between the shell and the back of the neck
    a = np.radians(np.linspace(118, 242, 90)); P = np.stack([np.sin(a)*.082, -.020+np.cos(a)*.078, -.100+.010*np.cos(a*1.)*0-.006*np.cos((a-np.pi)*1.3)], 1); N = unit(P*np.array((1, 1, 0))-np.array((0, -.02, 0))); e = np.sqrt(np.clip(1-np.abs(np.linspace(-1, 1, 90))**8, 0, 1))*.8+.2; e = e*(1-.10*np.exp(-((np.arange(90) % 18-9)/1.2)**2)); v, F, uv = sweep(P, rrect(.036, .016, .0075, 5), N, scale=np.stack([e, e], 1)); add('Nape pad', v, F, 'pad', 'head', uv)
