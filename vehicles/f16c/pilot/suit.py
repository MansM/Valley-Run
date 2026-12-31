"""Flight suit: pattern-space rest lengths + cloth solve. Folds come from the bent limbs, not from noise."""
from body import *
def vee(t): return .040*np.clip((t-VB)/(.500-VB), 0, 1)**.8          # half width of the open front, zip run down to VB
VB = .418
def neckring(v): return .9*(v[:, 2]-(.6755-.206*(v[:, 1]-2.50)+.030*np.clip(np.abs(v[:, 0])/.075, 0, 1.25)**2))         # 0 on the neckline seam: pit of the throat in front, over the shoulder muscle at the sides, last neck bone behind
def neckcut(v):
    """>0 inside the neckline or the open front"""
    q = v-B0; t = q@T; d = q@FR; n = np.where((v[:, 2] > .60) & (t > .44), neckring(v), -1.); o = np.where((d > 0) & (t > VB-.03), np.where(t < VB, t-VB, vee(t)-np.abs(v[:, 0])), -1.); return np.maximum(n, np.minimum(o, np.where(v[:, 2] > .60, .05, -1)))
def rest_fn(v, ax=(1.13, 1.16, 1.12), ci=(1.10, 1.15, 1.11)):
    r = region(v); U, W, X = coords(v, r); g = np.array([0, 1, 1, 2, 2])[r]; ea = np.array(ax)[g]; ec = np.array(ci)[g]; t = (v-B0)@T; fr = ss(-.02, .08, (v-B0)@FR)
    ea = ea+np.where(r == 0, .16*np.exp(-((t-.09)/.09)**2)*fr+.03*np.exp(-((t-.42)/.08)**2), 0)
    N = grad(skin, v.astype(np.float32)); N = unit(N); Y = unit(np.cross(N, X)); from parts import noise3
    lim = np.ones(len(v))
    for k, L, c in ((1, ARM[1], .058), (2, ARM[-1], .058), (3, LEG[1], .10), (4, LEG[-1], .10)): m = r == k; lim[m] = ss(L.L-c, L.L-c-.05, U[m])
    lo_ = noise3(v, 7., 11, 2); hi_ = noise3(v, 16., 12, 2); ea = 1+(ea-1)*np.clip(1+.55*lo_, .3, 2.2)*lim; ec = 1+(ec-1)*np.clip(1+.55*hi_, .3, 2.2)*lim
    sh = np.array([.05, .20, -.20, .10, -.10])[r]*np.clip(1+.8*noise3(v, 9., 13, 1), -.5, 2.2)*lim
    def f(E):
        i, j = E.T; e = v[i]-v[j]; X2 = unit(X[i]+X[j]); Y2 = unit(Y[i]+Y[j]); a = (e*X2).sum(1); b = (e*Y2).sum(1); n2 = np.maximum((e*e).sum(1)-a*a-b*b, 0); same = r[i] == r[j]; du = np.abs(U[i]-U[j]); aa = np.abs(a); k = np.clip(np.where(aa > .15*np.linalg.norm(e, axis=1), du/np.maximum(aa, 1e-5), 1), .95, 1.75); k = np.where(same, k, 1.); g = (sh[i]+sh[j])/2*same
        return np.sqrt((a*k*(ea[i]+ea[j])/2)**2+(b*(ec[i]+ec[j])/2+g*a)**2+n2)
    return f
def gopen(u, w, k):
    '''1 where the g-suit is open: over the knee and up at the groin'''
    lat = np.cos(w-(1 if k == 3 else -1)*1.75); kn = np.exp(-np.abs((u-.505)/.085)**4)*ss(.62, .30, lat); return np.clip(kn+ss(.955, .975, u), 0, 1)
def press(v):
    """largest gap allowed between body and cloth"""
    r = region(v); q = v-B0; t = q@T; d = q@FR; x = np.abs(v[:, 0]); g = np.select([r == 0, (r == 1) | (r == 2)], [.028, .032], .026)
    lp = ss(.170, .155, x)*ss(.030, .045, x)*ss(.20, .24, t)*(d > 0); g = g*(1-lp)+.009*lp          # life preserver and shoulder straps
    top = ss(.40, .45, t)*(r == 0); g = g*(1-top)+.010*top; bk = ((d < -.055) & (r == 0)); g = np.where(bk, np.minimum(g, .010), g)
    belt = np.exp(-((t-.205)/.030)**2)*(r == 0); g = g*(1-belt)+.013*belt
    for k, L in ((1, ARM[1]), (2, ARM[-1])):
        m = r == k; u = L(v[m])[0]; e = ss(L.L-.075, L.L-.045, u); g[m] = g[m]*(1-e)+.0085*e; s = ss(.03, -.02, u); g[m] = g[m]*(1-s)+.012*s
    for k, L in ((3, LEG[1]), (4, LEG[-1])): m = r == k; g[m] = np.minimum(g[m], .010+.016*gopen(*L(v[m])[:2], k))
    g = np.where((r == 0) & (t < .17) & (d > -.05), np.minimum(g, .011), g)
    return g
if __name__ == '__main__':
    t0 = time.time(); d = np.load(CA+'base.npz'); K = np.load(CA+'skin.npz'); D, lo, h = K['D'], K['lo'], float(K['h']); v, F = remesh(d['v'], d['F'], .0050, 5); print('remesh', len(v), len(F), time.time()-t0, flush=True)
    r = region(v); U, W, X = coords(v, r); ph = neckcut(v)
    for k, L, c in ((1, ARM[1], .050), (2, ARM[-1], .050), (3, LEG[1], .085), (4, LEG[-1], .085)): m = r == k; ph[m] = np.maximum(ph[m], U[m]-(L.L-c))
    v, F = clip(v, F, ph); v, F = biggest(v, F); N = normals(v, F); rng = np.random.default_rng(4); rest = rest_fn(v); g = press(v)
    from scipy.ndimage import gaussian_filter, map_coordinates
    nz = lambda s, q: map_coordinates(gaussian_filter(rng.standard_normal((90, 130, 110)), s)*s**1.5*2.2, ((v-np.array(lo))/.010).T, order=1, mode='nearest')*q
    r = region(v); U, W, X = coords(v, r)
    x0 = v+N*(np.clip(nz(1.4, .0045), -.004, .010)*ss(.004, .03, -neckcut(v)))[:, None]; e = edges(F); c = np.bincount(np.r_[e[:, 0], e[:, 1]], minlength=len(v))
    w = np.ones(len(v)); nc = neckcut(v); w[nc > -.007] = 0
    for k, L, c in ((1, ARM[1], .062), (2, ARM[-1], .062), (3, LEG[1], .096), (4, LEG[-1], .096)): w[(r == k) & (U > L.L-c)] = 0
    print('solve', len(v), len(F), flush=True); x = cloth(x0, F, rest, D, lo, h, .0045, g, w, steps=130, iters=14, kb=.07, comp=.8, dt=.008, damp=.10, grav=(0, 0, -1.2), fric=.55); print('done', time.time()-t0, flush=True)
    r = region(v); U, W, X = coords(v, r); np.savez(CA+'suit.npz', v=x, F=F, v0=v, r=r, U=U, W=W)
