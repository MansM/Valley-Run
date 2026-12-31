"""Everything worn over the flight suit, plus g-suit, boots, neck and face."""
from parts import *
from body import *
import tex
sk = lambda p: skin(np.asarray(p, np.float32))
def proj(P, iso): return project(skin, np.asarray(P, np.float32), iso, 10).astype(float)
def nrm(P): return unit(grad(skin, np.asarray(P, np.float32), 3e-3))
def tp(x, t, d=.2): return B0.astype(float)+T.astype(float)*t+np.array((x, 0, 0))+FR.astype(float)*d
def cavity(v, F, it=14, k=170.): s = smooth(v, F, it, .6, 0.); N = normals(s, F); c = ((v-s)*N).sum(1); return np.clip(.5+c*k, 0, 1)
def limb_uv(F, r, U, W, base=True):
    """per-corner weave UV (metres) and atlas UV, unwrapped across the back seam"""
    rf = np.sort(r[F], 1)[:, 1]; u = U[F].copy(); w = W[F].copy(); w0 = w[:, :1]; w = np.where(w-w0 > np.pi, w-2*np.pi, np.where(w-w0 < -np.pi, w+2*np.pi, w)); m = tex.uvm(np.repeat(rf[:, None], F.shape[1], 1), u, w); a = np.stack(m, -1).reshape(-1, 2); return a, a/np.array(tex.SIZE)
def recoord(v, F, r):
    """corners of a triangle may sit in different regions: evaluate every corner in the triangle's own region"""
    rf = np.sort(r[F], 1)[:, 1]; U = np.zeros(F.shape); W = np.zeros(F.shape)
    for k in range(5):
        m = rf == k
        if m.any(): q = v[F[m]].reshape(-1, 3); u, w, _ = coords(q, np.full(len(q), k)); U[m] = u.reshape(-1, 3); W[m] = w.reshape(-1, 3)
    d = W-W[:, :1]; W = np.where(d > np.pi, W-2*np.pi, np.where(d < -np.pi, W+2*np.pi, W)); m = tex.uvm(np.repeat(rf[:, None], 3, 1), U, W); a = np.stack(m, -1).reshape(-1, 2); return a, a/np.array(tex.SIZE)
def hem(v, F, th, ids=None, N=None):
    """give an open cloth edge thickness: inner copy strip along the boundary"""
    N = normals(v, F); L = loops(F); V = [v]; Fs = [F]; k = len(v)
    for l in L:
        if len(l) < 25: continue
        nx, pv = np.roll(l, -1), np.roll(l, 1); t = unit(v[nx]-v[pv]); inn = unit(np.cross(N[l], t)); r1 = v[l]-N[l]*th; r2 = r1+inn*.012*1.; m = len(l); V += [r1, r2]; i = np.arange(m); j = (i+1) % m; a, b = k+i, k+j; Fs += [np.stack([l[j], l[i], a], 1), np.stack([l[j], a, b], 1), np.stack([b, a, a+m], 1), np.stack([b, a+m, b+m], 1)]; k += 2*m
    return np.vstack(V).astype(np.float32), np.vstack(Fs).astype(np.int32)
class Pattern:
    """look up points on a deformed garment from its pattern coordinates (limb, arc length, angle)"""
    def __init__(s, v, F, r, U, W, it=6): s.v = smooth(v, F, it, .6, 0.); s.N = normals(s.v, F); s.r, s.U, s.W = r, U, W; s.c = {}
    def __call__(s, k, u, w, R=.055):
        from scipy.interpolate import LinearNDInterpolator as I
        if k not in s.c: m = np.where(s.r == k)[0]; q = np.concatenate([np.stack([s.U[m], (s.W[m]+o)*R], 1) for o in (-2*np.pi, 0, 2*np.pi)]); z = np.concatenate([np.c_[s.v[m], s.N[m]]]*3); s.c[k] = I(q, z)
        z = s.c[k](np.stack([u, w*R], -1).reshape(-1, 2)); return z[:, :3], unit(z[:, 3:])
def sheet_on(name, P, N, nu, nv, h, mat, uv, group='body', edge=2, **k):
    """thin slab from a grid of points and normals; the rim falls to the surface"""
    a = np.minimum(np.minimum(np.arange(nu), np.arange(nu)[::-1])[:, None], np.minimum(np.arange(nv), np.arange(nv)[::-1])[None]).ravel(); f = np.where(a == 0, -.4, np.where(a < edge, .80, 1.)); v = P+N*(h*f)[:, None]; F = quads(nu, nv); F = fixn(v, F, N); u = np.asarray(uv).reshape(-1, 2)[F].reshape(-1, 2); return add(name, v, F, mat, group, u, **k)
def fixn(v, F, N): a = v[F]; n = np.cross(a[:, 2]-a[:, 0], a[:, 3]-a[:, 1]); return F if (n*N[F[:, 0]]).sum() > 0 else flip(F)
def strap_on(name, ctrl, iso, w, th, mat, n=120, uvs=1., ripple=.0006, group='body', ends=(0, 0), seed=0):
    P = proj(spline(ctrl, n), iso); P = spline(P, n); P = proj(P, iso); N = nrm(P); u = arclen(P); P = P+N*(ripple*np.sin(u/.023+seed)*np.sin(u/.061+2*seed))[:, None]; v, F, uv = sweep(P, strap_sec(w, th), N); return add(name, v, F, mat, group, uv), P, N
LPU, COLLAR = [], None          # points with radius filling the preserver; collar surface (both used to lay other parts on top)
def lpu_path(s):
    """horse collar: low round the back of the neck, clear of it on the shoulders, lobes closing towards the breastbone"""
    return [(-s*.003, 2.408, .640), (s*.048, 2.412, .647), (s*.092, 2.440, .668), (s*.112, 2.500, .680), (s*.1085, 2.560, .675), tuple(tp(s*.099, .455)), tuple(tp(s*.088, .39)), tuple(tp(s*.086, .32)), tuple(tp(s*.092, .225))]
def build_lpu():
    n, m = 150, 31
    for s in (1, -1):
        P = proj(spline(lpu_path(s), n), .0100); P = spline(gaussian(P, 3), n); N = nrm(gaussian(P, 2)); N = unit(gaussian(N, 5)); T_, N, B = frames(P, N); u = arclen(P); q = np.linspace(-1, 1, m); wd = np.interp(u/u[-1], [0, .18, .34, .52, .9, 1], [.050, .052, .060, .080, .098, .094]); X = P[:, None]+B[:, None]*(q[None]*wd[:, None]/2)[..., None]; b = proj(X.reshape(-1, 3), .0098).reshape(n, m, 3); Nb = nrm(b.reshape(-1, 3)).reshape(n, m, 3); Nb = unit(gaussian(Nb, 4))
        end = np.sqrt(np.clip(1-(1-np.clip((u[-1]-u)/.010, 0, 1))**2, 0, 1)); prof = np.clip(1-np.abs(q)**3.4, 0, 1)**.55; ed = np.exp(-((np.abs(q)-.90)/.06)**2); nz = noise3(np.stack([np.repeat(u, m), np.tile(q*.049, n)], 1)@np.array([[1, 0, 0], [0, 1, 0]])+s, 24, 21, 3).reshape(n, m); nz2 = noise3(np.stack([np.repeat(u, m)*1.0, np.tile(q*.02, n), np.zeros(n*m)], 1)+3*s, 75, 22, 2).reshape(n, m)
        h = (.0035+.0165*np.interp(u/u[-1], [0, .15, .32, .55], [.50, .55, .62, 1.])[:, None]*prof[None]*(1+.12*nz)+.0011*nz2*prof[None])*np.sqrt(np.maximum(end, .0))[:, None]+.0004-ed[None]*.0012; h = h*(1-.30*np.exp(-((u-np.interp(.30, u/u[-1], u))/.012)**2))[:, None]; top = b+Nb*h[..., None]; bot = b-Nb*.0010; LPU.extend([((b+Nb*(h*g)[..., None])[:, 1:-1].reshape(-1, 3), np.maximum(h*g2, .0012)[:, 1:-1].ravel()) for g, g2 in ((.70, .30), (.35, .30))])
        v = np.concatenate([top, bot[:, ::-1]], 1).reshape(-1, 3); k = 2*m; F = quads(n, k, False, True); c = np.r_[q*.049, q[::-1]*.049]; uv = quv(n, k, u[:, None], c[None], False, True, 0, 0); cp = np.vstack([np.stack([np.arange(m-1)+i*k, np.arange(1, m)+i*k, k-1-np.arange(1, m)+i*k, k-1-np.arange(m-1)+i*k], 1) for i in (0, n-1)]); F = np.vstack([F, cp]); uv = np.vstack([uv, np.zeros((len(cp)*4, 2))]); ref = np.concatenate([Nb, -Nb[:, ::-1]], 1).reshape(-1, 3); g = fixn(v, F[:n*k-k], ref); 
        if (g != F[:n*k-k]).any(): i = np.arange(len(uv)).reshape(-1, 4)[:, ::-1].ravel(); F = flip(F); uv = uv[i]
        at = np.stack([uv[:, 0]/.74, (uv[:, 1]+.06)/.12], 1); p = add('Life preserver', v, F, 'lpu', 'body', uv, attrs={'cav': np.concatenate([np.clip(.5+.0*top[..., 0]+.10*nz+.08*nz2, 0, 1), np.full((n, m), .4)], 1).ravel()}); p['atlas'] = at
        # black closure strip and piping along the outer edge
        o = -1 if (B[n//2, 0] > 0) == (s < 0) else 1; j = m-2 if B[n//2, 0]*s > 0 else 1; e = b[:, j]+Nb[:, j]*.0030; vv, FF, u2 = sweep(e[6:-2], circ(.0036, 8, .0050), Nb[6:-2, j]); add('Preserver closure', vv, FF, 'webblack', 'body', u2)
        if s > 0:
            # name tape on the wearer's right lobe, clear of the hose
            i0 = np.searchsorted(u, np.interp(.610, u/u[-1], u)); us = np.linspace(u[i0]-.017, u[i0]+.017, 16); vs = np.linspace(-.045, .045, 40); from scipy.interpolate import RegularGridInterpolator as RG
            fp_ = RG((u, q*.049), top); fn = RG((u, q*.049), Nb); G = np.stack(np.meshgrid(us, vs, indexing='ij'), -1).reshape(-1, 2); side = 1 if (B[i0, 0] < 0) else -1; uvn = np.stack([np.tile(np.linspace(0, 1, 40), 16) if side > 0 else np.tile(np.linspace(1, 0, 40), 16), np.repeat(np.linspace(1, 0, 16), 40)], 1); sheet_on('Name tape', fp_(G), fn(G), 16, 40, .0017, 'nametape', uvn)
        else:
            i = np.searchsorted(u, u[-1]*.80); w0 = top[i, m//2]; w1 = unit(Nb[i, m//2]); t1 = T_[i]; R = np.stack([np.cross(t1, w1), t1, w1], 1); cube('Inflation tab', w0+w1*.0035, (.020, .036, .0060), 'webgreen', 'body', R, .0018); cube('Tab bead', w0+w1*.0075+t1*.020, (.012, .016, .010), 'plastic', 'body', R, .0040)
def gaussian(a, s):
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(np.asarray(a, float), s, axis=0, mode='nearest')
def clear(q, a, b, gap=.0045):
    """push a strap's centre line off the preserver and the collar (ends stay)"""
    from scipy.spatial import cKDTree
    C = np.vstack([c for c, _ in LPU]+([COLLAR] if COLLAR is not None else [])); R = np.r_[np.concatenate([r for _, r in LPU]), np.full(0 if COLLAR is None else len(COLLAR), .0005)]; K = cKDTree(C); q = np.array(q, float); w = np.clip(np.minimum(np.arange(len(q))-a, b-np.arange(len(q)))/8, 0, 1)[:, None]
    for _ in range(40):
        for off in (-.016, 0, .016):
            T_ = unit(np.gradient(q, axis=0)); N = nrm(q); B = unit(np.cross(T_, N)); e = q+B*off; d, i = K.query(e, k=8); g = (d-R[i]).min(1); m = np.maximum(gap-g, 0)[:, None]; q = q+w*m*.6*unit(N*.6+np.array((0, -.35, .5)))
        q[3:-3] = gaussian(q, 1.5)[3:-3]*w[3:-3]+q[3:-3]*(1-w[3:-3])
    return q
def build_harness():
    global KOCH
    for s in (1, -1):
        sh = [(s*.120, 2.400, .580), (s*.128, 2.425, .640), (s*.138, 2.480, .675), (s*.148, 2.560, .672), tuple(tp(s*.153, .45)), tuple(tp(s*.154, .38)), tuple(tp(s*.150, .28)), tuple(tp(s*.156, .16)), tuple(tp(s*.166, .03))]
        _, P, N = strap_on('Harness webbing', sh, .0125, .0440, .0030, 'webgreen', 140, seed=s); u = arclen(P); _, P2, N2 = strap_on('Harness edge binding', [p+n*.0016 for p, n in zip(P[4::9], N[4::9])], .0148, .0180, .0018, 'webgreen2', 110, seed=s)
        i = np.argmin(np.linalg.norm(P-tp(s*.150, .438, .1), axis=1)); c, n = P[i], N[i]; t = unit(P[i-2]-P[i+2]); t = unit(t-(t@n)*n); R = np.stack([np.cross(t, n), t, n], 1); koch(c+n*.0050, R, s)
        # riser: webbing from the fitting over the shoulder to the seat
        up = c+n*.013+t*.030; k = up; path = [k-t*.010, k+t*.018+n*.002]; Q = proj(np.array([(s*.145, 2.545, .70), (s*.137, 2.490, .70), (s*.122, 2.435, .70)]), .0205); path += [tuple(Q[0]), tuple(Q[1]), tuple(Q[2]), (s*.092, 2.392, .700), (s*.056, 2.370, .709)]; q = spline(path, 90); q = clear(q, 6, 87); q = spline(gaussian(q, 3), 90); on = np.where((q[:, 1] > 2.435)[:, None], nrm(q), unit(np.array((0, -.62, .78)))); on = unit(gaussian(on, 9)); e = np.linspace(0, 1, 90); v, F, uv = sweep(q, strap_sec(.0440, .0034), on, scale=np.stack([1-.22*ss(.62, .95, e), 1+.25*ss(.62, .95, e)], 1)); add('Riser webbing', v, F, 'webgrey', 'body', uv)
        for a in (.35, .42): j = int(a*90); T_, N_, B_ = frames(q, on); cube('Riser stitch bar', q[j]+N_[j]*.0016, (.036, .0045, .0012), 'webgreen2', 'body', np.stack([B_[j], T_[j], N_[j]], 1), .0005)
        # leg loop and hip fitting
        _, P3, N3 = strap_on('Leg strap', [tuple(tp(s*.166, .03)), (s*.175, 2.86, .30), (s*.13, 2.875, .315), (s*.075, 2.86, .29), (s*.045, 2.83, .20)], .0175, .0440, .0030, 'webgreen', 90, seed=2+s); j = 16; T_, N_, B_ = frames(P3, N3); cube('Hip buckle', P3[j]+N_[j]*.004, (.056, .042, .0060), 'darkmetal', 'body', np.stack([B_[j], T_[j], N_[j]], 1), .0020); cube('Hip buckle bar', P3[j]+N_[j]*.0078, (.050, .010, .0050), 'metal', 'body', np.stack([B_[j], T_[j], N_[j]], 1), .0020)
    # chest strap with a quick-release buckle between the preserver lobes
    _, P, N = strap_on('Chest strap', [tuple(tp(x, .335+.0*x)) for x in np.linspace(-.150, .150, 7)], .0125, .0300, .0026, 'webgreen', 120); c = (P[59]+P[60])/2; n = unit(N[59]); t = np.array((1., 0, 0)); t = unit(t-(t@n)*n); R = np.stack([t, np.cross(n, t), n], 1); cube('Chest buckle', c+n*.0070, (.046, .038, .0105), 'plastic', 'body', R, .0034)
    for g in (-1, 1): cube('Buckle prong', c+n*.0080+t*g*.0245, (.014, .028, .0080), 'plastic', 'body', R, .0026); cube('Buckle slot', c+n*.0124+t*g*.010, (.0035, .024, .0016), 'rubber', 'body', R, .0006)
    cube('Buckle bar', c+n*.0128, (.010, .034, .0030), 'darkmetal', 'body', R, .0012)
    # lap belt over the g-suit, with its buckle
    _, P, N = strap_on('Lap belt', [(-.205, 2.775, .165), (-.190, 2.805, .235), tuple(tp(-.140, .100)), tuple(tp(-.07, .115)), tuple(tp(0, .118)), tuple(tp(.07, .115)), tuple(tp(.140, .100)), (.190, 2.805, .235), (.205, 2.775, .165)], .0265, .0440, .0032, 'webgrey', 150, ripple=.0004); i = 72; T_, N_, B_ = frames(P, N); R = np.stack([T_[i], np.cross(N_[i], T_[i]), N_[i]], 1); f = lambda x, y, z: P[i]+R@np.array((x, y, z)); cube('Lap buckle', f(0, 0, .0050), (.056, .050, .0075), 'darkmetal', 'body', R, .0028); cube('Lap buckle lid', f(.004, 0, .0100), (.036, .036, .0040), 'metal', 'body', R, .0018); cube('Lap buckle lip', f(-.018, 0, .0108), (.008, .028, .0050), 'darkmetal', 'body', R, .0018)
    for a in (-1, 1): lathe('Lap rivet', f(a*.024, .0195, .0084), R[:, 2], [(0, .0010), (.0018, .0008), (.0028, .0001), (.0028, -.001)], 'darkmetal', 'body', 14); lathe('Lap rivet', f(a*.024, -.0195, .0084), R[:, 2], [(0, .0010), (.0018, .0008), (.0028, .0001), (.0028, -.001)], 'darkmetal', 'body', 14)
def koch(c, R, s):
    """shoulder release fitting: slotted black frame, silver roller latch and lever"""
    f = lambda x, y, z: c+R@np.array((x, y, z)); cube('Release base', f(0, -.004, .0020), (.052, .066, .0050), 'darkmetal', 'body', R, .0020)
    for g in (-1, 1): cube('Release cheek', f(g*.0262, -.002, .0085), (.0050, .058, .0165), 'darkmetal', 'body', R, .0022); lathe('Release pin', f(g*.0286, .012, .0100), R[:, 0]*g, [(0, .0022), (.0034, .0022), (.0044, .0012), (.0046, -.002)], 'metal', 'body', 24)
    lathe('Release roller', f(-.0235, .012, .0110), R[:, 0], [(.0, 0), (.0062, 0), (.0070, .0008), (.0070, .0150), (.0078, .0156), (.0078, .0314), (.0070, .0320), (.0070, .0462), (.0062, .0470), (0, .0470)], 'metal', 'body', 36)
    cube('Release lever', f(0, .0010, .0158), (.0440, .0170, .0040), 'metal', 'body', R, .0016); cube('Lever lip', f(0, -.0085, .0140), (.0400, .0040, .0060), 'metal', 'body', R, .0016)
    cube('Release frame', f(0, -.0310, .0085), (.054, .0060, .0120), 'darkmetal', 'body', R, .0022); cube('Release frame top', f(0, -.0140, .0085), (.050, .0040, .0110), 'darkmetal', 'body', R, .0016)
    for i in range(6): cube('Release rib', f(-.0205+.0082*i, -.0225, .0098), (.0034, .0150, .0085), 'darkmetal', 'body', R, .0012)
    cube('Release well', f(0, -.0225, .0052), (.048, .016, .0020), 'rubber', 'body', R, .0006); lathe('Adjuster bar', f(-.024, -.0400, .0060), R[:, 0], [(0, 0), (.0034, 0), (.0040, .0006), (.0040, .0474), (.0034, .048), (0, .048)], 'metal', 'body', 20)
    for x in (-.0195, .0195): lathe('Rivet', f(x, .0255, .0044), R[:, 2], [(0, .0012), (.0016, .0010), (.0026, .0002), (.0027, -.001)], 'metal', 'body', 16)
def lift(P, N, pat, k, u, w, n):
    q, _ = pat(k, u, w); h = ((q-P)*N).sum(1).reshape(n, n); from scipy.ndimage import maximum_filter; h = gaussian(gaussian(maximum_filter(h, 9), 4).T, 4).T; P += N*(h.ravel()*.9)[:, None]
def build_patches(pat, pat2):
    # round patch high on the right shoulder, on its loop-fastener backing
    n = 44; g = np.linspace(-1, 1, n); A_, B_ = np.meshgrid(g, g, indexing='ij'); r = np.maximum(np.abs(A_), np.abs(B_)); an = np.arctan2(B_, A_); X, Y = r*np.cos(an), r*np.sin(an)
    for k, U0, W0, img_ in ((1, .088, .10, 'mountain'),):
        rad = .0415; u = U0-Y*rad; w = W0-X*rad/.066; P, N = pat2(k, u, w); N = unit(gaussian(gaussian(N.reshape(n, n, 3), 3).swapaxes(0, 1), 3).swapaxes(0, 1).reshape(-1, 3)); sg = 1; uv = np.stack([.5+.5*X*.985*sg, .5+.5*Y*.985], -1).reshape(-1, 2); lift(P, N, pat, k, u, w, n); sheet_on('Shoulder patch', P, N, n, n, .0030, img_, uv)
    # pen pocket with zip on the left upper arm
    nu, nv = 46, 34; u = np.linspace(.085, .185, nu); w = np.linspace(-.62, .62, nv)*1; Uu, Ww = np.meshgrid(u, w, indexing='ij'); P, N = pat(2, Uu, Ww); N = unit(gaussian(gaussian(N.reshape(nu, nv, 3), 3).swapaxes(0, 1), 3).swapaxes(0, 1).reshape(-1, 3)); m = np.stack([(Ww*.055+.1).ravel(), (-Uu+.23).ravel()], 1); a = sheet_on('Sleeve pocket', P, N, nu, nv, .0032, 'pouch', m, attrs={'cav': np.full(nu*nv, .55)}); a['atlas'] = (np.stack([np.interp(Ww, w[[0, -1]], [.09, .91]).ravel(), np.interp(Uu, u[[0, -1]], [.91, .09]).ravel()], 1))[a['F']].reshape(-1, 2)
    for x in (-.25, .05): q, nn = pat(2, np.linspace(.070, .172, 30), np.full(30, x)); q = gaussian(q, 5)+unit(gaussian(nn, 5))*.0068; tube('Pen', q, .0043, 'plastic' if x < 0 else 'greyplastic', 'body', 14)
    # cuff tabs
    for k in (1, 2):
        L = ARM[1 if k == 1 else -1].L-.052; uu = np.linspace(L-.030, L-.006, 12); ww = np.linspace(.2, 2.1, 40)*(1 if k == 1 else -1); Uu, Ww = np.meshgrid(uu, ww, indexing='ij'); P, N = pat(k, Uu, Ww); ok = np.isfinite(P).all(1)
        if ok.all(): sheet_on('Cuff tab', P, N, 12, 40, .0026, 'webgreen2', np.stack([Ww.ravel()*.045, Uu.ravel()], 1))
def build_pouches():
    for s in (1, -1):
        c = proj(np.array([tp(s*.150, .262)]), .012)[0]; n = nrm(c[None])[0]; t = unit(T-(T@n)*n); R = np.stack([np.cross(t, n), t, n], 1); hx, hy, hz = .040, .058, .015; nn = 38; g = np.linspace(-1, 1, nn); A_, B_ = np.meshgrid(g, g, indexing='ij'); k = np.sqrt(np.clip(1-np.maximum(np.abs(A_), np.abs(B_))**6, 0, 1)); nz = noise3(np.stack([A_.ravel()*hx, B_.ravel()*hy, 0*A_.ravel()], 1)+s, 55, 41, 3).reshape(nn, nn); z = 2*hz*k*(1+.10*nz)+.0032*(B_ > .10)*k-.004; q = np.stack([A_*hx*(1+.05*k), B_*hy, z], -1).reshape(-1, 3); base = c+q[:, :2]@R[:, :2].T; dd = sk(base); g3 = nrm(base); base = base-g3*(dd-.0125)[:, None]*np.clip(1-k.ravel()*.5, 0, 1)[:, None]; v = base+n*q[:, 2:]; F = fixn(v, quads(nn, nn), np.repeat(n[None], nn*nn, 0)); m = np.stack([.1+A_.ravel()*hx*2, .1+B_.ravel()*hy*1.4], 1); p = add('Vest pouch', v, F, 'pouch', 'body', m[F].reshape(-1, 2), attrs={'cav': np.clip(.5+.15*nz.ravel(), 0, 1)}); p['atlas'] = (np.stack([.5+.44*A_.ravel(), .5+.44*B_.ravel()], 1))[F].reshape(-1, 2)
        i = (np.abs(A_-0).ravel()+np.abs(B_+.05).ravel()).argmin(); lathe('Pouch snap', v[i]+n*.0006, n, [(0, .0010), (.0030, .0010), (.0036, .0018), (.0050, .0016), (.0056, .0004), (.0056, -.002)], 'darkmetal', 'body', 24)
def build_hose(e0):
    """corrugated oxygen hose with the comms cord wound round it; w = how much it follows the head"""
    c1 = proj(np.array([tp(.132, .300)]), .020)[0]; n1 = nrm(c1[None])[0]; end = c1+n1*.026; s0 = np.asarray(e0, float); ax0 = unit(np.array((.80, .06, -.42))); ctrl = np.array([s0, s0+(.000, .009, -.028), s0+(.006, .034, -.070), (-.012, 2.752, .640), (.022, 2.795, .582), end-ax0*.050+n1*.010, end-ax0*.018, end]); P = spline(ctrl, 160)
    for _ in range(30):
        d = sk(P); g = nrm(P); P[6:-14] += (g*np.maximum(.050-d, 0)[:, None])[6:-14]*.5; P[3:-8] = gaussian(P, 2)[3:-8]
    P = spline(P, 200); Lh = arclen(P)[-1]; pitch = .0064; nr = int(Lh/pitch); per = 8; n = nr*per; Q = spline(gaussian(P, 1.5), n); u = np.linspace(0, 1, n); ph = np.arange(n) % per/per; r = .0142+.0034*np.clip(.5+.5*np.cos(2*np.pi*ph)*1.5, 0, 1); cuff = (u < .055) | (u > .955); r = np.where(cuff, .0166+.0006*(np.arange(n) % 12 < 2), r); w = 1-ss(.02, .74, u); up = np.array((1., 0, 0)); v, F, uv = sweep(Q, circ(1., 24), up, scale=r); add('Oxygen hose', v, F, 'hose', 'hose', uv, w=np.r_[np.repeat(w, 24), w[0], w[-1]])
    T_, N_, B_ = frames(Q, up); a = 2*np.pi*Lh/.125*u+.6; off = .0186+.0026; H = Q+(N_*np.cos(a)[:, None]+B_*np.sin(a)[:, None])*off; m = (u > .07) & (u < .93); H = spline(H[m][::2], 420); wl = np.interp(np.linspace(.07, .93, 420), u, w); v, F, uv = sweep(H, circ(.0026, 8), None); add('Comms cord', v, F, 'rubber', 'hose', uv, w=np.r_[np.repeat(wl, 8), wl[0], wl[-1]])
    for q in (.955,): i = int(q*n); vv, FF, u2 = sweep(Q[i-3:i+4], circ(.0190, 32), up); add('Hose clamp', vv, FF, 'metal', 'hose', u2, w=np.full(len(vv), w[i]), sharp=40)
    # chest connector block with bayonet socket, dovetailed to the harness
    ax = T_[-1]; lathe('Oxygen connector', Q[-1]-ax*.002, ax, [(0, -.004), (.0195, -.004), (.0205, -.002), (.0205, .010), (.0180, .012), (.0180, .020), (.0215, .022), (.0215, .034), (.0190, .036), (0, .036)], 'darkmetal', 'body', 48, 35); z = unit(n1); x = unit(ax-(ax@z)*z); R = np.stack([x, np.cross(z, x), z], 1); cube('Connector block', Q[-1]+ax*.014-z*.016, (.050, .040, .030), 'darkmetal', 'body', R, .005); cube('Connector plate', Q[-1]+ax*.014-z*.030, (.060, .056, .0050), 'metal', 'body', R, .002); lathe('Emergency port', Q[-1]+ax*.014-R[:, 1]*.018, -R[:, 1], [(0, .016), (.0060, .016), (.0072, .014), (.0072, .004), (.0095, .003), (.0095, -.004)], 'metal', 'body', 28)
    q = spline([Q[-1]+ax*.034, Q[-1]+ax*.066-T*.010, (.232, 2.800, .385), (.238, 2.765, .310), (.232, 2.700, .235)], 60); tube('Supply hose', q, .0105, 'webgreen2', 'body', 16); return Q
def build_hvi():
    """helmet cable: green braided lead from the back of the helmet over the left shoulder, under the harness strap, down to the quick release at the hip"""
    ctrl = np.array([(-.086, 2.408, .800), (-.112, 2.398, .768), (-.142, 2.430, .715), (-.150, 2.500, .672), (-.142, 2.585, .625), (-.150, 2.665, .545), (-.178, 2.700, .450), (-.206, 2.690, .360), (-.214, 2.650, .290)]); P = spline(ctrl, 170)
    for _ in range(40): d = sk(P); g = nrm(P); P[30:] += (g*np.clip(.0300-d, 0, .01)[:, None])[30:]*.6; P[4:-4] = gaussian(P, 2)[4:-4]
    P = spline(P, 220); L = arclen(P)[-1]; u = np.linspace(0, 1, 220); w = 1-ss(.02, .42, u); v, F, uv = sweep(P, circ(.0068, 16), None); add('Helmet cable', v, F, 'cable', 'hose', uv, w=np.r_[np.repeat(w, 16), w[0], w[-1]])
    for a, b, r, m in ((0, 16, .0088, 'rubber'), (42, 60, .0100, 'rubber'), (72, 90, .0100, 'rubber')): v, F, uv = sweep(P[a:b], circ(r, 20), None); add('Cable sleeve', v, F, m, 'hose', uv, w=np.r_[np.repeat(w[a:b], 20), w[a], w[b-1]], sharp=45)
    i = 66; T = unit(P[i+3]-P[i-3]); n = nrm(P[i][None])[0]; x = unit(n-(n@T)*T); R = np.stack([np.cross(x, T), x, T], 1); add_ = [cube('Cable connector', P[i]+x*.0030+T*k, (.0250, .0200, .0285), 'metal', 'body', R, .0022) for k in (-.0146, .0146)]; [lathe('Connector pin', P[i]+x*.0130+T*k+R[:, 0]*u, x, [(0.0001, .0004), (.0014, .0002), (.0020, -.0006)], 'darkmetal', 'body', 14) for k in (-.0200, -.0090, .0090, .0200) for u in (-.0055, .0055)]
def build_gsuit():
    import suit
    from suit import gopen
    Z = np.load(CA+'skin.npz'); D, lo, h = Z['D'], Z['lo'], float(Z['h']); v, F, _, _ = measure.marching_cubes(D, .0145); v = (v*h+lo).astype(np.float32); F = F.astype(np.int32); F = F if vol(v, F) > 0 else F[:, ::-1]; v, F = biggest(v, F); v, F = remesh(v, F, .0072, 5); r = region(v); U, W, X = coords(v, r); q = v-B0; t = q@T; d = q@FR; ph = np.full(len(v), 1.)
    m = r == 0; ph[m] = np.maximum(t[m]-.183, .0-(t[m]+.03)); gro = (np.abs(v[:, 0]) < .125) & (d > 0); ph[m & gro] = np.maximum(ph[m & gro], (.022-.30*np.abs(v[m & gro, 0]))-t[m & gro])
    for k, s in ((3, 1), (4, -1)):
        m = r == k; u, w = U[m], W[m]; lat = np.cos(w-s*1.75); a = np.where(lat > .35, -1., (.198-u)); kn = np.where(lat < .52, .072-np.abs(u-.512), -1.); ph[m] = np.maximum.reduce([a, kn, u-.930, -1.*np.ones_like(u)])
    # smooth the cut line
    e = edges(F); c = np.bincount(np.r_[e[:, 0], e[:, 1]], minlength=len(v)); ph = np.clip(ph, -.03, .03)
    for _ in range(4): a = np.zeros(len(v)); np.add.at(a, e[:, 0], ph[e[:, 1]]); np.add.at(a, e[:, 1], ph[e[:, 0]]); ph = .4*ph+.6*a/c
    v, F = clip(v, F, ph); v, F = biggest(v, F) if False else (v, F); rest = suit.rest_fn(v, ax=(1.05, 1.05, 1.07), ci=(1.05, 1.05, 1.055)); r = region(v); g = np.where(r == 0, .0215, .0235)+.0*v[:, 0]; N = normals(v, F); x = cloth(v+N*(np.clip(noise3(v, 60., 51, 2)*.0016, -.001, .004))[:, None], F, rest, D, lo, h, .0135, g, None, steps=110, iters=12, kb=.16, comp=.8, dt=.008, damp=.1, grav=(0, 0, -1.), fric=.5); return v, x, F, r
def build_lower(gv, gx, gF, gr):
    # hose from the left hip to the console
    a = proj(np.array([tp(-.172, .10, .05)]), .026)[0]; q = spline([a-np.array((.0, .0, .0)), a+np.array((-.030, .0, .006)), (-.232, 2.735, .300), (-.246, 2.640, .285), (-.250, 2.540, .262)], 330); per = 6; n = len(q); r = .0125+.0016*np.cos(2*np.pi*np.arange(n)/per); v, F, uv = sweep(q, circ(1., 16), (0, 0, 1), scale=r); add('G-suit hose', v, F, 'gshose', 'body', uv); lathe('G-suit connector', q[-1], unit(q[-1]-q[-6]), [(0, -.010), (.0150, -.010), (.0165, -.008), (.0165, .010), (.0190, .012), (.0190, .026), (.0160, .028), (0, .028)], 'darkmetal', 'body', 40, 35)
    # kneeboard on the right thigh: plate, clip, card, pen, strap
    c0 = np.array((.140, 2.945, .30)); c = proj(c0[None]+np.array([[0, 0, .03]]), .0235)[0]; n = unit(np.array((0, -.13, 1.))); y = unit(np.array((-.02, 1., .13))); R = np.stack([np.cross(y, n), y, n], 1); f = lambda x, y_, z: c+R@np.array((x, y_, z)); cube('Kneeboard', f(0, 0, .0035), (.112, .158, .0040), 'darkmetal', 'body', R, .0016); g = np.linspace(-1, 1, 14); A_, B_ = np.meshgrid(g, g, indexing='ij'); z = .0062+.0010*np.cos(A_*2.)+.0016*np.maximum(-B_-.6, 0)*2; v = np.stack([A_*.050, B_*.068-.002, z], -1).reshape(-1, 3)@R.T+c; F = fixn(v, quads(14, 14), np.repeat(n[None], 196, 0)); uv = np.stack([.5+.5*A_.ravel(), .5+.5*B_.ravel()], 1); add('Kneeboard card', v, F, 'card', 'body', uv[F].reshape(-1, 2)); cube('Kneeboard clip', f(0, .070, .0085), (.060, .012, .0060), 'metal', 'body', R, .0022); q = spline([f(.060, -.05, .009), f(.0605, .05, .009)], 30); tube('Kneeboard pen', q, .0042, 'plastic', 'body', 14)
    k = 90; ang = np.linspace(-np.pi, np.pi, k); cc = np.array((.140, 2.945, .222)); P = cc+np.stack([np.sin(ang)*.12, 0*ang, np.cos(ang)*.12], 1); P = proj(P, .0225); P = spline(gaussian(P, 1.5), k, False); v, F, uv = sweep(P, strap_sec(.026, .0022), nrm(P)); add('Kneeboard strap', v, F, 'webblack', 'body', uv)
def boot_f(s):
    H = HE(s).astype(float); K, A_ = KN(s).astype(float), AN(s).astype(float); f = unit(np.array((s*.05, .47, .88))); up = unit(np.array((0, -.88, .47))); H0 = H+np.array((0, .002, .010)); toe = H0+f*.262; ball_ = H0+f*.185; an = H0+f*.055+up*.095; sh = unit(K-A_)
    def g(p):
        d = cone(p, H0+up*.034+f*.030, ball_+up*.032, .036, .038); d = smin(d, cone(p, ball_+up*.030, toe+up*.022-f*.035, .040, .031), .02); d = smin(d, cone(p, H0+up*.040+f*.028, an, .037, .043), .025); d = smin(d, cone(p, an, an+sh*.115, .044, .054), .025); d = smin(d, cone(p, an+f*.012, ball_+up*.040, .040, .034), .03); return smax(d, -((p-H0)@up.astype(np.float32)-.004), .004)
    def sole(p): q = p.copy(); d = g(p+up.astype(np.float32)*.004)-.0045; h = (p-H0)@up.astype(np.float32); return smax(smax(d, h-.013, .002), -(h+.014+.004*(((p-H0)@f.astype(np.float32)) < .075)), .003)
    return g, sole, H0, f, up, an, sh
def build_boots():
    for s in (1, -1):
        g, sole, H0, f, up, an, sh = boot_f(s); lo = np.array((s*.13-.075, 3.44, -.16)); hi = np.array((s*.13+.075, 3.80, .20)); v, F = surf(g, lo, hi, .0050); N = normals(v, F); sc = (v-an)@sh; v, F = clip(v, F, sc-.108); N = normals(v, F); fl = (v-H0)@f; cr = np.exp(-((fl-.175)/.022)**2)*np.clip((v-H0)@up/.04, 0, 1)*np.sin(fl/.0024)*.0009+np.exp(-(((v-an)@sh-.015)/.03)**2)*np.sin(((v-an)@sh)/.0030+3*noise3(v, 30, 3, 1))*.0010+noise3(v, 55, 61, 3)*.0006; v = v+N*cr[:, None]; add('Boot', v, F, 'bootleather', 'body'); v, F = surf(sole, lo, hi, .0032); v, F = decimate(v, F, 3000); add('Boot sole', v, F, 'rubber', 'body', sharp=50)
        fr = unit(f-sh*(f@sh)); top = [an+sh*z for z in np.linspace(.090, .010, 6)]; rows = []
        for c, dr in [(p, fr) for p in top]+[(H0+f*x+up*.05, up) for x in (.098, .118, .138)]:
            t0 = march_line(g, c, dr); rows.append((c+dr*t0, dr))
        for i, (c, dr) in enumerate(rows):
            for g2 in (-1, 1):
                a = c+np.array((g2*.020, 0, 0)); a = project(g, a[None].astype(np.float32), .001, 6)[0]; lathe('Eyelet', a, unit(grad(g, a[None].astype(np.float32)))[0], [(.0018, .0012), (.0034, .0012), (.0038, .0), (.0038, -.001)], 'darkmetal', 'body', 12)
                if i+1 < len(rows): b = rows[i+1][0]-np.array((g2*.020, 0, 0)); q = project(g, spline([a, (a+b)/2, b], 14).astype(np.float32), .0025, 6); tube('Lace', q.astype(float), .0016, 'webblack', 'body', 6)
def march_line(g, c, d): t = np.linspace(0, .12, 200); w = g((c+t[:, None]*d).astype(np.float32)); i = np.argmax(w > 0); return t[i]
