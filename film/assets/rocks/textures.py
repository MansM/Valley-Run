"""Seamless ground textures: real stone meshes are dropped on a wrapping tile, settle on each other, and are drawn from straight above (4096, averaged to 2048). Run: textures.py gravel_bar,riverbed,scree,cliff_rock,forest_floor"""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys, numpy as np, time, json, os; sys.path.insert(0, ROOT_+'/assets/rocks'); import shapes as Q
from shapes import fbm, worley, ss, K, fp, ip, lp, cf, ci, cl, HERE
from scipy.ndimage import gaussian_filter as G, zoom; from PIL import Image
W = 4096; T_ = HERE+'/tex/'; LIB = None
def lib():
    global LIB
    if LIB is None: LIB = dict(np.load(HERE+'/cache/lib.npz'))
    return LIB
def rotm(ax, a):
    ax = ax/np.linalg.norm(ax, axis=1, keepdims=True); c, s = np.cos(a), np.sin(a); x, y, z = ax.T; C_ = 1-c
    return np.stack([np.stack([c+x*x*C_, x*y*C_-z*s, x*z*C_+y*s], 1), np.stack([y*x*C_+z*s, c+y*y*C_, y*z*C_-x*s], 1), np.stack([z*x*C_-y*s, z*y*C_+x*s, c+z*z*C_], 1)], 1)
class Tile:
    def __init__(s, size, seed, cell=1024):
        s.size, s.mpp, s.r = size, size/W, np.random.default_rng(seed); s.C = cell; s.cm = size/cell; s.stones = []; g = (np.arange(cell)+.5)*s.cm; X, Y = np.meshgrid(g, g); s.cp = np.stack([X.ravel(), Y.ravel(), np.zeros(cell*cell)], 1).astype(np.float32)
    def noise(s, per, oc=4, gain=.5, mode=0, seed=0, n=None):
        """periodic noise, `per` lumps across the tile"""
        n = n or s.C; g = (np.arange(n)+.5)/n*per; o = np.empty(n*n, np.float32)
        for a in range(0, n, 512): X, Y = np.meshgrid(g, g[a:a+512]); o[a*n:a*n+X.size] = fbm(np.stack([X.ravel(), Y.ravel(), np.full(X.size, seed*3.3)], 1), 1., oc, gain, mode, (per, per), seed)
        return o.reshape(n, n)
    def drop(s, kinds, rad, mask=None, tilt=.2, sink=.12, tries=12, slide=12, flat=1., aniso=.16, tag=0):
        """settle stones of the given mean radii (m) on what is there already"""
        L, r = lib(), s.r; n = len(rad); k = r.choice(kinds, n); R = rotm(np.c_[r.normal(size=(n, 2)), np.zeros(n)]+1e-6, np.abs(r.normal(0, tilt, n))); a = r.uniform(0, 6.283, n); Z = rotm(np.tile([0, 0, 1.], (n, 1)), a); R = R@Z; sc = np.exp(r.normal(0, aniso, (n, 3)))*rad[:, None]; sc[:, 2] *= flat
        S = np.zeros(n, np.int32); bo = []; to = []
        for i in range(n):
            lv = 3 if rad[i] > 3.5*s.cm else 4; v = (L[f'v{k[i]}_{lv}']*sc[i])@R[i].T; m = max(3, int(np.ceil(2*np.abs(v[:, :2]).max()/s.cm))+1); q = np.empty_like(v); q[:, :2] = v[:, :2]/s.cm+m*.5-.5; q[:, 2] = v[:, 2]; t = L[f't{k[i]}_{lv}']
            h = np.full(m*m, -1e9, np.float32); b = h.copy(); idb = np.zeros(m*m, np.int32); d = np.zeros(m*m, np.float32); tid = np.zeros(len(t), np.int32); q = Q.P3(q); K.raster(cl(len(t)), fp(q), fp(q), ip(t), ip(tid), ci(m), ci(0), fp(h), ip(idb), fp(d), fp(d)); q2 = q.copy(); q2[:, 2] *= -1; t2 = np.ascontiguousarray(t[:, ::-1]); K.raster(cl(len(t)), fp(q2), fp(q2), ip(t2), ip(tid), ci(m), ci(0), fp(b), ip(idb), fp(d), fp(d))
            if (h > -1e8).sum() == 0: h[(m//2)*m+m//2] = v[:, 2].max(); b[(m//2)*m+m//2] = -v[:, 2].min()
            S[i] = m; to.append(np.where((h > -1e8) & (b > -1e8), h, -1e9).astype(np.float32)); bo.append(-b)
        off = np.r_[0, np.cumsum(S.astype(np.int64)**2)][:-1].astype(np.int64); bo, to = np.concatenate(bo), np.concatenate(to); x, y, z = (np.zeros(n, np.float32) for _ in range(3)); sk = (sink*rad).astype(np.float32); mk = None if mask is None else mask.astype(np.float32).copy()
        K.drop(fp(s.H), ci(s.C), ci(1), fp(mk) if mk is not None else None, cl(n), ip(S), lp(off), fp(bo), fp(to), ci(tries), ci(slide), ci(int(r.integers(1, 1 << 30))), fp(sk), fp(x), fp(y), fp(z)); ok = z > -1e8
        s.stones.append(dict(k=k[ok], R=R[ok], sc=sc[ok], x=x[ok]*s.cm, y=y[ok]*s.cm, z=z[ok], rad=rad[ok], tag=np.full(ok.sum(), tag)))
    def draw(s, ground):
        """ground: W x W height (m). Fills h, id (-1 ground), nx, ny"""
        s.h = ground.astype(np.float32).ravel().copy(); s.id = np.full(W*W, -1, np.int32); g2 = s.h.reshape(W, W); s.nx = (-(np.roll(g2, -1, 1)-np.roll(g2, 1, 1))/(2*s.mpp)).ravel(); s.ny = (-(np.roll(g2, -1, 0)-np.roll(g2, 1, 0))/(2*s.mpp)).ravel(); q = 1/np.sqrt(1+s.nx**2+s.ny**2); s.nx *= q; s.ny *= q; A = {k: np.concatenate([d[k] for d in s.stones]) for k in s.stones[0]}; s.A = A; L = lib(); px = A['rad']/s.mpp; lv = np.select([px > 55, px > 22, px > 9, px > 4], [0, 1, 2, 3], 4)
        for k in np.unique(A['k']):
            for l in range(5):
                J = np.flatnonzero((A['k'] == k) & (lv == l)); v, t, nn = L[f'v{k}_{l}'], L[f't{k}_{l}'], L[f'n{k}_{l}']
                for a in range(0, len(J), 400):
                    j = J[a:a+400]; V = np.einsum('nij,nvj->nvi', A['R'][j], v[None]*A['sc'][j][:, None]).astype(np.float32); N = np.einsum('nij,nvj->nvi', A['R'][j], nn[None]/A['sc'][j][:, None]); N = (N/np.linalg.norm(N, axis=2, keepdims=True)).astype(np.float32)
                    V[..., 0] = (V[..., 0]+A['x'][j][:, None])/s.mpp-.5; V[..., 1] = (V[..., 1]+A['y'][j][:, None])/s.mpp-.5; V[..., 2] += A['z'][j][:, None]; t2 = (t[None]+np.arange(len(j))[:, None, None]*len(v)).astype(np.int32).reshape(-1, 3); tid = np.repeat(j.astype(np.int32), len(t)); V, N = np.ascontiguousarray(V.reshape(-1, 3)), np.ascontiguousarray(N.reshape(-1, 3)); K.raster(cl(len(t2)), fp(V), fp(N), ip(t2), ip(tid), ci(W), ci(1), fp(s.h), ip(s.id), fp(s.nx), fp(s.ny))
    def caps(s, n, hl, rad, id0, bend=.0, follow=1, lift=.2, where=None, ang=None):
        """grains, needles, twigs in pixels; ids from id0"""
        r = s.r; p = np.zeros((n, 7), np.float32); p[:, 0], p[:, 1] = r.uniform(0, W, n), r.uniform(0, W, n)
        if where is not None: p = p[where(p[:, 0].astype(int) % W, p[:, 1].astype(int) % W)]; n = len(p)
        p[:, 2] = r.uniform(0, 6.283, n) if ang is None else ang; p[:, 3] = hl(n); p[:, 4] = rad(n); p[:, 5] = r.normal(0, 1, n)*bend; p[:, 6] = lift*p[:, 4]; K.capsules(cl(n), fp(p), ci(W), cf(s.mpp), fp(s.h), ip(s.id), fp(s.nx), fp(s.ny), ci(id0), ci(follow)); return n
    def out(s, name, shade):
        """shade(rows, pos, id, h, nx, ny, ao) -> colour (linear), roughness, micro height function"""
        h2 = s.h.reshape(W, W); hs = h2[::4, ::4]; ao = np.clip(.5+(hs-G(hs, .05/s.mpp/4, mode='wrap'))/.05, 0, 1)*.6+np.clip(.5+(hs-G(hs, .16/s.mpp/4, mode='wrap'))/.16, 0, 1)*.4; col = np.empty((W//2, W//2, 3), np.float32); rg = np.empty((W//2, W//2), np.float32); nr = np.empty((W//2, W//2, 3), np.float32); st = 256; g = (np.arange(W)+.5)*s.mpp; aoz = lambda a: np.repeat(np.repeat(ao[a//4:(a+st)//4], 4, 0), 4, 1).ravel(); bin2 = lambda a: a.reshape(st//2, 2, W//2, 2, -1).mean((1, 3))
        for a in range(0, W, st):
            sl = slice(a*W, (a+st)*W); X, Y = np.meshgrid(g, g[a:a+st]); c, r, dn = shade(s, X.ravel(), Y.ravel(), s.h[sl], s.id[sl], s.nx[sl], s.ny[sl], aoz(a)); nx, ny = s.nx[sl]+dn[0], s.ny[sl]+dn[1]; q = nx*nx+ny*ny; f = np.minimum(1, .96/np.sqrt(np.maximum(q, 1e-9))); nx, ny = nx*f, ny*f; b = slice(a//2, (a+st)//2); col[b] = bin2(c); rg[b] = bin2(r)[..., 0]; nr[b] = bin2(np.stack([nx, ny, np.sqrt(np.maximum(0, 1-nx*nx-ny*ny))], 1))
        hh = h2.reshape(W//2, 2, W//2, 2).mean((1, 3)); save(name, col, nr, hh, rg, s.size)
def save(name, col, nr, h, rg, size):
    """image row 0 is the TOP of the tile (+Y up), arrays are stored with +Y growing downward, so flip"""
    nr = nr/np.maximum(np.linalg.norm(nr, axis=2, keepdims=True), 1e-6); S8 = lambda a: (np.clip(a, 0, 1)*255+.5).astype(np.uint8); srgb = lambda c: np.where(c < .0031308, 12.92*c, 1.055*np.maximum(c, 1e-6)**(1/2.4)-.055); lo, hi = np.percentile(h, .02), np.percentile(h, 99.99); f = lambda a: a[::-1]
    Image.fromarray(f(S8(srgb(col)))).save(T_+name+'_col.jpg', quality=93, subsampling=0); Image.fromarray(f(S8(nr*.5+.5))).save(T_+name+'_nrm.png'); Image.fromarray(f((np.clip((h-lo)/(hi-lo), 0, 1)*65535).astype(np.uint16))).save(T_+name+'_hgt.png'); Image.fromarray(f(S8(rg))).save(T_+name+'_rgh.jpg', quality=92)
    m = json.load(open(T_+'meta.json')) if os.path.exists(T_+'meta.json') else {}; m[name] = dict(tile_m=size, height_range_m=round(float(hi-lo), 4), height_mean=round(float(((h-lo)/(hi-lo)).mean()), 4)); json.dump(m, open(T_+'meta.json', 'w'), indent=1); print(name, 'albedo', col.mean((0, 1)).round(3), 'height range', round(float(hi-lo), 3), 'm', flush=True)
# ---------------------------------------------------------------- stone colours (linear albedo), shared with the Blender materials
TYPES = np.array([(.335, .318, .292), (.255, .245, .230), (.205, .200, .190), (.088, .090, .090), (.300, .245, .178), (.190, .138, .102), (.430, .412, .378), (.165, .182, .155)], np.float32); FREQ = [.31, .23, .18, .09, .08, .03, .02, .06]
def stone_shade(p, i, rn, wet=0., band=1., speck=1., types=None, freq=None):
    """p local metres, i stone index per pixel, rn per-stone randoms (n, 6)"""
    F = np.cumsum(freq or FREQ); F /= F[-1]; ty = np.searchsorted(F, rn[:, 0]*.9999); base = (TYPES if types is None else types)[ty]*(.78+.44*rn[:, 1:2]); q = p+(rn[i, 1:4]*37).astype(np.float32); c = base[i]; t = ty[i]
    F1, F2, cid = worley(q+.0035*fbm(q, 260., 2, seed=2)[:, None], 230., 1., seed=3); m = fbm(q, 9., 4, .55, seed=5); dk = .10+.10*rn[i, 5]; sp = np.where(cid < dk, .58, np.where(cid > .86, 1.24, .88+.28*cid)); fine = np.isin(t, (3, 7, 5)); sp = 1+(sp-1)*np.where(fine, .35, 1.)*speck; c = c*(sp*(1+.42*m))[:, None]
    ax = Q.unit(rn[:, 3:6]-.5+1e-3).astype(np.float32)[i]; d = (q*ax).sum(1); b = fbm(np.stack([d*42, (q[:, 0]-d*ax[:, 0])*4, (q[:, 1]-d*ax[:, 1])*4], 1), 1., 3, .6, seed=8); bw = np.where((t == 1) | (t == 2), 1., np.where(t == 0, .15, .30))*band; c = c*(1+np.clip(b*2.1, -.50, .55)*bw)[:, None]
    vein = np.exp(-((d*1.+.012*fbm(q, 20., 2, seed=9)-rn[i, 4]*.08+37*0-np.round((d-rn[i, 4]*.08)/.31)*.31)/.0035)**2)*(rn[i, 5] > .72)*.8; c = c+(np.array([.50, .47, .42], np.float32)-c)*vein[:, None]; return c, m, t
def micro(p, amp, f=70., oc=3, seed=21):
    e = np.float32(.0012); a = fbm(p, f, oc, .6, seed=seed); px = p.copy(); px[:, 0] += e; bx = fbm(px, f, oc, .6, seed=seed); px = p.copy(); px[:, 1] += e; by = fbm(px, f, oc, .6, seed=seed); return a, (-(bx-a)/e*amp, -(by-a)/e*amp)
def wrapd(a, b, L): d = a-b; return d-np.round(d/L)*L
def per3(s, X, Y, f):
    """3-D points whose noise wraps with the tile: returns (points, frequency-free period) for ground pixels"""
    n = max(1, int(round(f*s.size))); return np.stack([X/s.size*n, Y/s.size*n, np.zeros_like(X)], 1), (n, n)
def gfb(s, X, Y, f, oc=4, gain=.5, mode=0, seed=1): p, per = per3(s, X, Y, f); return fbm(p, 1., oc, gain, mode, per, seed)
def moss_col(a, b): return np.stack([.046+.046*a, .056+.044*a, .018+.012*b], 1).astype(np.float32)
def local(s, X, Y, h, i): A = s.A; return np.stack([wrapd(X, A['x'][i], s.size), wrapd(Y, A['y'][i], s.size), h-A['z'][i]], 1).astype(np.float32)
# ---------------------------------------------------------------- the five grounds
def bar(name, seed, wet):
    s = Tile(6., seed); r = s.r; s.H = (.035*s.noise(3, 4, seed=1)).ravel().astype(np.float32); rnd = list(range(12)); srt = s.noise(4, 3, seed=4); fine = ss(-.16, .22, srt); m = lambda a: np.clip(a, .04, 1).ravel()
    big = lambda n, lo, hi, e: np.sort(np.clip(lo*(1-r.random(n))**(-1/e), lo, hi))[::-1]
    s.drop(rnd, big(620 if not wet else 520, .075, .155, 2.0), m(1-.75*fine), .16, .22, 60, 26, .92); s.drop(rnd, big(2300, .038, .075, 1.6), m(1-.6*fine), .24, .10, 16, 24); s.drop(rnd, big(5200, .020, .042, 1.6), m(1-.4*fine), .32, .08, 12, 18); s.drop(rnd, big(16000, .0095, .02, 1.5), m(.35+.65*fine), .4, .05, 10, 12); print('dropped', time.time()-T0, flush=True)
    lo = G(s.H.reshape(1024, 1024), 6, mode='wrap'); base = zoom(np.pad(lo, 2, mode='wrap'), 4, order=1, mode='nearest', grid_mode=True)[8:-8, 8:-8]; f4 = zoom(np.pad(fine, 2, mode='wrap'), 4, order=1, mode='nearest', grid_mode=True)[8:-8, 8:-8]
    sand = base-.036+.022*f4+.010*s.noise(17, 3, seed=6, n=W); s.draw(sand); free = s.id.reshape(W, W); n0 = 200000; s.n0 = n0; ong = lambda x, y: free[y, x] < 0
    g1 = s.caps(150000, lambda n: r.uniform(.3, 2.2, n), lambda n: np.clip(r.lognormal(.75, .45, n), 1, 6.5), n0, .1, 1, .1, ong); print('drawn', time.time()-T0, 'stones', len(s.A['x']), 'grains', g1, flush=True); rs = r.random((len(s.A['x']), 6)).astype(np.float32); rg = r.random((g1+1, 6)).astype(np.float32); rs[s.A['rad'] > .06, 0] *= .97; s.fine = f4.ravel()
    def shade(s, X, Y, h, i, nx, ny, ao):
        st = (i >= 0) & (i < n0); gn = i >= n0; gd = i < 0; j = np.where(st, i, 0); p = local(s, X, Y, h, j); c, mo, t = stone_shade(p, j, rs); up = np.sqrt(np.maximum(0, 1-nx**2-ny**2)); mh, dn = micro(p+(rs[j, 1:4]*37).astype(np.float32), .00045); c = c*(1+.25*mh)[:, None]
        n1 = gfb(s, X, Y, 90, 3, .6, seed=31); n2 = gfb(s, X, Y, 2.5, 4, seed=32); silt = np.array([.285, .258, .215], np.float32); sc = silt*(1+.55*n1+.35*n2)[:, None]*(.72+.28*ao)[:, None]
        if gn.any(): k = np.where(gn, i-n0, 0); c2, _, _ = stone_shade(np.zeros((int(gn.sum()), 3), np.float32), k[gn], rg, speck=0, band=0); c[gn] = c2*.6+sc[gn]*.4
        c = np.where(gd[:, None], sc, c); film = st*ss(.55, .95, up)*ss(-.25, .35, n2+.6*mo)*(.30 if not wet else .0); c = c+(silt*1.08-c)*film[:, None]; low = ss(.55, .15, ao); c = c*(1-.50*low*(1-.35*gd))[:, None]; r_ = np.where(st, .74+.10*mh+.08*film, .92); g3, dg = micro(per3(s, X, Y, 1.)[0]/1., .0, 60.) if False else (0, (0, 0))
        if wet:                                                                          # under water: dark, olive-brown biofilm on the tops, silt in the lee, a little green on the big stones
            c = c**1.12*.66; big_ = ss(.03, .09, s.A['rad'][j])*st; al = ss(-.30, .30, n2+.5*mo+.35*(up-.6))*st*(.35+.45*big_); ac = np.stack([.098+.03*mh, .088+.03*mh, .036+.01*mh], 1).astype(np.float32); c = c+(ac-c)*al[:, None]; gr_ = ss(.10, .34, gfb(s, X, Y, 5., 4, seed=35)+.2*mo)*big_*ss(.5, .9, up)*.6; c = c+(np.array([.050, .078, .022], np.float32)*(1+.6*mh)[:, None]-c)*gr_[:, None]; si = ss(-.05, .4, gfb(s, X, Y, 1.6, 4, seed=37))*ss(.7, 1., up)*.35; c = c+(np.array([.150, .132, .098], np.float32)-c)*si[:, None]; r_ = np.where(st, .42+.2*al, .62)
        e = .0010; a0 = gfb(s, X, Y, 55, 3, .6, seed=41); ax_ = gfb(s, X+e, Y, 55, 3, .6, seed=41); ay_ = gfb(s, X, Y+e, 55, 3, .6, seed=41); dn = tuple(np.where(st, d, -(q-a0)/e*.0011) for d, q in zip(dn, (ax_, ay_))); return np.maximum(c, .008), r_, dn
    s.out(name, shade)
def scree():
    s = Tile(8., 77); r = s.r; s.H = (.10*s.noise(3, 4, seed=1)).ravel().astype(np.float32); kd = list(range(12, 20)); srt = ss(-.2, .2, s.noise(4, 3, seed=4)); m = lambda a: np.clip(a, .04, 1).ravel(); big = lambda n, lo, hi, e: np.sort(np.clip(lo*(1-r.random(n))**(-1/e), lo, hi))[::-1]
    s.drop(kd, big(420, .13, .27, 2.0), m(1-.75*srt), .35, .16, 40, 26, 1., .24); s.drop(kd, big(2100, .065, .13, 1.5), m(1-.45*srt), .45, .08, 14, 26, 1., .26); s.drop(kd, big(6500, .032, .075, 1.6), None, .55, .06, 12, 20, 1., .28); s.drop(kd, big(15000, .014, .032, 1.4), m(.3+.7*srt), .6, .04, 9, 12, 1., .3); lo = G(s.H.reshape(1024, 1024), 7, mode='wrap'); s.draw(zoom(np.pad(lo, 2, mode='wrap'), 4, order=1, mode='nearest', grid_mode=True)[8:-8, 8:-8]-.10+.02*s.noise(17, 3, seed=6, n=W)); print('drawn', time.time()-T0, len(s.A['x']), flush=True); n = len(s.A['x']); rs = r.random((n, 6)).astype(np.float32)
    ty = np.array([(.250, .240, .222), (.205, .198, .186), (.165, .160, .150), (.115, .114, .110), (.215, .186, .148), (.172, .130, .098), (.31, .30, .275), (.150, .160, .140)], np.float32)
    def shade(s, X, Y, h, i, nx, ny, ao):
        st = i >= 0; j = np.where(st, i, 0); p = local(s, X, Y, h, j); c, mo, t = stone_shade(p, j, rs, types=ty, freq=[.28, .26, .20, .08, .09, .04, .03, .02], speck=.7); up = np.sqrt(np.maximum(0, 1-nx**2-ny**2)); q = p+(rs[j, 1:4]*37).astype(np.float32); mh, dn = micro(q, .0011, 45., 4); c = c*(1+.4*mh)[:, None]
        rust = ss(.05, .40, fbm(q, 5., 4, seed=51))*(rs[j, 4] > .45)*.55; c = c*(1-rust)[:, None]+c.mean(1, keepdims=True)*np.array([1.22, .95, .70], np.float32)*rust[:, None]; F1, _, cid = worley(q+.006*fbm(q, 60., 2, seed=52)[:, None], 22., 1., seed=53); li = ss(.40, .30, F1/(.35+cid))*(cid > .35)*ss(.35, .8, up)*ss(.02, .25, fbm(q, 3., 3, seed=54)+.35*(s.A['rad'][j] > .07)-.1)*.75; lc = np.where((cid > .85)[:, None], np.array([.20, .21, .12], np.float32), np.where((cid > .55)[:, None], np.array([.34, .35, .30], np.float32), np.array([.055, .056, .052], np.float32))); c = c+(lc-c)*li[:, None]
        so = np.array([.105, .088, .066], np.float32)*(1+.6*gfb(s, X, Y, 60, 3, .6, seed=31))[:, None]; c = np.where(st[:, None], c, so); c = c*(1-.55*ss(.55, .12, ao))[:, None]; return np.maximum(c, .008), np.where(st, .82+.1*mh, .95), dn
    s.out('scree', shade)
def cliff():
    n = 2048; L = 12.; r = np.random.default_rng(5); mpp = L/n; g = (np.arange(n)+.5)*mpp; U, V = np.meshgrid(g, g); U, V = U.ravel().astype(np.float32), V.ravel().astype(np.float32); s = type('o', (), dict(size=L))(); f = lambda *a, **k: gfb(s, *a, **k)
    wv = .55*f(U, V, .17, 3, seed=1)+.10*f(U, V, 1.2, 4, seed=2)+.02*f(U, V, 6, 3, seed=3); wu = .35*f(U, V, .25, 3, seed=4)+.09*f(U, V, 1.6, 4, seed=5)+.02*f(U, V, 7, 3, seed=6); u = U+wu
    def cuts(tot, lo, hi): a = [];
    def part(tot, mn, mx, e=1.):
        a = [0.]
        while a[-1] < tot: a.append(a[-1]+mn+(mx-mn)*r.random()**e)
        a = np.array(a); return a[:-1]*tot/a[-1] if a[-1]-tot < mn else np.r_[a[:-1]]*1.
    def layer(v, u, mn, mx, bmn, bmx, amp_b, amp_k, tilt, seed):
        """beds, each cut into blocks by joints: returns height, distance to nearest edge, block random"""
        b = part(L, mn, mx, 2.4); nb = len(b); e = np.r_[b, L]; ib = np.clip(np.searchsorted(b, v, 'right')-1, 0, nb-1); y0, y1 = e[ib], e[ib+1]; h = r.normal(0, amp_b, nb)[ib].astype(np.float32); d = np.minimum(v-y0, y1-v); rid = np.zeros_like(h); tl = np.zeros_like(h); sk = r.uniform(-1.1, 1.1, nb)
        for k in range(nb):
            J = np.flatnonzero(ib == k); j = part(L, bmn, bmx, 1.5); m = len(j); uu = (u[J]+sk[k]*(v[J]-y0[J])+r.uniform(0, L)) % L; q = np.clip(np.searchsorted(j, uu, 'right')-1, 0, m-1); ee = np.r_[j, L]; rr = r.random(m); hh = r.normal(0, amp_k, m)*np.where(r.random(m) < .16, 2.2, 1.); d[J] = np.minimum(d[J], np.minimum(uu-ee[q], ee[q+1]-uu)); h[J] += hh[q]; a, c = r.normal(0, tilt, m), r.normal(-tilt*.5, tilt, m); h[J] += (a[q]*(uu-(ee[q]+ee[q+1])/2)+c[q]*(v[J]-(y0[J]+y1[J])/2)); rid[J] = rr[q]
        return h, d, rid
    fb = part(L, 1.3, 4.2); uf = (u+.45*f(U, V, .5, 3, seed=40)+.30*np.sin(2*np.pi*V/L)*1.) % L; kf = np.clip(np.searchsorted(fb, uf, 'right')-1, 0, len(fb)-1); fe = np.r_[fb, L]; mid = (fe[kf]+fe[kf+1])/2; dip = r.normal(0, .10, len(fb)); v = (V+wv+r.uniform(-1.4, 1.4, len(fb))[kf]+dip[kf]*(uf-mid)) % L; dfl = np.minimum(uf-fe[kf], fe[kf+1]-uf)
    h1, d1, r1 = layer(v, u, .35, 2.4, .6, 3.8, .12, .10, .12, 1); d1 = np.minimum(d1, dfl); h2, d2, r2 = layer((v+.05*f(U, V, 2.5, 3, seed=8)) % L, u+.05*f(U, V, 3, 3, seed=9), .12, .60, .18, 1.1, .018, .030, .16, 2); open2 = ss(-.05, .22, f(U, V, .8, 3, seed=10)); h3, d3, r3 = layer((v+.03*f(U, V, 5, 3, seed=11)) % L, u*1., .04, .16, .07, .45, .004, .008, .10, 3); o3 = ss(.06, .28, f(U, V, 1.4, 3, seed=12))
    fac = np.zeros_like(h1)                                                          # hackly facets: every cell is a small tilted plane
    for fr_, am, sd in ((1.5, .34, 50), (4.2, .30, 51), (11., .26, 52)):
        q, per = per3(s, U, V, fr_); wp = np.stack([f(U, V, fr_*1.3, 3, .55, seed=sd+5), f(U, V, fr_*1.3, 3, .55, seed=sd+6), 0*U], 1)*.45; q = q+wp; q[:, 1] *= 1.; best = np.zeros_like(h1); F1, _, cid = worley(q, 1., 1., per, sd); a1, a2 = np.cos(cid*97.)*am, np.sin(cid*61.)*am; fac += ((q[:, 0] % 1-.5)*a1*0+(cid-.5)*am*.55+(F1-.45)*np.cos(cid*40.)*am*.6)/fr_*ss(-.25, .15, f(U, V, .6, 3, seed=sd+9))
    H = h1+h2*(.35+.65*open2)+h3*o3+fac; o1 = ss(-.12, .22, f(U, V, .9, 3, seed=13)); H -= .085*np.exp(-(d1/(.004+.014*ss(-.2, .3, f(U, V, 1.7, 3, seed=61))))**1.1)*o1+.018*np.exp(-(d2/.0055)**1.1)*open2+.008*np.exp(-(d3/.007))*o3; H = H.reshape(n, n)
    for sg, a in ((3.2, .8), (1.4, .9)): b = G(H, sg, mode='wrap'); H = np.minimum(H, b+.012*sg/3) if a < .85 else np.minimum(H, b+.004)                                       # edges wear, cracks stay
    H += (.030*(f(U, V, 1.3, 6, .55, 1, seed=14)-.45)+.010*(f(U, V, 7, 5, .6, 1, seed=15)-.45)+.0035*f(U, V, 45, 3, .6, seed=16)+.30*f(U, V, .25, 2, seed=17)).reshape(n, n); gx = -(np.roll(H, -1, 1)-np.roll(H, 1, 1))/(2*mpp); gy = -(np.roll(H, -1, 0)-np.roll(H, 1, 0))/(2*mpp); ao = (np.clip(.5+(H-G(H, 9, mode='wrap'))/.07, 0, 1)*.6+np.clip(.5+(H-G(H, 30, mode='wrap'))/.22, 0, 1)*.4).ravel()
    n1 = f(U, V, 1.1, 5, seed=20); n2 = f(U, V, 9, 5, .6, seed=21); n3 = f(U, V, 60, 3, .6, seed=22); c = np.array([.205, .197, .182], np.float32)*((.80+.40*r1)*(.90+.20*r2)*(1+.45*n1+.40*n2+.35*n3))[:, None]; bnd = fbm(np.stack([U/L*6, (V+wv)/L*96, 0*U], 1), 1., 3, .6, 0, (6, 96), 23); c *= (1+np.clip(bnd*1.1, -.25, .3)*ss(-.2, .2, f(U, V, .5, 2, seed=24)))[:, None]
    warm = ss(.0, .35, n1+.4*n2-.05)*.55; c = c+(c.mean(1, keepdims=True)*np.array([1.30, .98, .70], np.float32)-c)*warm[:, None]; pst = np.stack([U/L*36, V/L*4, 0*U], 1); stk = fbm(pst+0, 1., 5, .6, 0, (36, 4), 25); st = ss(.02, .30, stk+.45*f(U, V, .4, 2, seed=26))*.62; c = c*(1-st)[:, None]+np.array([.052, .052, .049], np.float32)*st[:, None]                    # black water streaks
    ru = ss(.10, .4, stk*-.8+.55*f(U, V, .7, 3, seed=27))*.5; c = c+(np.array([.22, .135, .075], np.float32)*(1+.5*n2)[:, None]-c)*ru[:, None]; q, per = per3(s, U, V, 9.); F1, _, cid = worley(q+.10*np.stack([n2, n3, 0*n2], 1), 1., 1., per, 28); li = ss(.42, .30, F1/(.3+cid))*(cid > .5)*ss(.08, .28, f(U, V, 1.1, 4, seed=29))*.5; c = c+(np.where((cid > .88)[:, None], np.array([.18, .19, .115]), np.array([.29, .295, .26])).astype(np.float32)-c)*li[:, None]
    fr = (r2 > .93)*(1-st)*.4; c = c*(1+fr)[:, None]; led = ss(.25, .8, gy.ravel())*ss(-.05, .25, f(U, V, .8, 3, seed=30))*.55; c = c+(.75*moss_col(np.clip(.5+n3, 0, 1), np.clip(.5+n2, 0, 1))*.9-c)*led[:, None]; c *= (1-.50*ss(.46, .06, ao)*(.55+.45*ss(-.2, .2, n1)))[:, None]; q = 1/np.sqrt(1+gx**2+gy**2); rg = (.80+.12*n2-.18*st+.1*led).reshape(n, n); save('cliff_rock', np.maximum(c, .008).reshape(n, n, 3), np.stack([gx*q, gy*q, q], 2), H, rg, L)
def forest():
    s = Tile(6., 91); r = s.r; s.H = (.07*s.noise(3, 5, seed=1)+.012*s.noise(22, 3, seed=2)).ravel().astype(np.float32); big = lambda n, lo, hi, e: np.sort(np.clip(lo*(1-r.random(n))**(-1/e), lo, hi))[::-1]; s.drop(list(range(20)), big(190, .018, .070, 1.3), None, .3, .95, 3, 2); g0 = (.07*s.noise(3, 5, seed=1, n=W)+.012*s.noise(22, 3, seed=2, n=W)+.006*s.noise(90, 3, .6, seed=3, n=W)).astype(np.float32); cov = s.noise(9, 6, .68, seed=4, n=W)+.02; g = np.arange(W)+.5; F1 = np.empty(W*W, np.float32); cid = F1.copy()
    for a in range(0, W, 512): X, Y = np.meshgrid(g/W*46, g[a:a+512]/W*46); q = np.stack([X.ravel(), Y.ravel(), 0*X.ravel()], 1); dq = [fbm(q, 1., 4, .6, 0, (46, 46), z_) for z_ in (7, 9)]; q[:, 0] += .9*dq[0]; q[:, 1] += .9*dq[1]; F1[a*W:(a+512)*W], _, cid[a*W:(a+512)*W] = worley(q, 1., .9, (46, 46), 8)
    ms = ss(-.10, .17, cov); cush = np.maximum(0, 1-(F1.reshape(W, W)*1.15)**2); g0 += ms*(.016+.020*cush*(.3+1.2*cid.reshape(W, W))+.016*np.clip(s.noise(60, 4, .6, seed=11, n=W)+.3, 0, 1)+.008*s.noise(300, 2, .7, seed=9, n=W)); del F1; s.draw(g0); cid = None; s.ms = ms.ravel().astype(np.float32); ids = []; n0 = 10**6; free = s.id.reshape(W, W); msk = lambda p: (lambda x, y: (free[y, x] < 0) & (r.random(len(x)) < np.clip(p-ms[y, x]*(p-.16), .08, 1)))
    kinds = []
    def add(tag, n, *a, **k): c = s.caps(n, *a[:2], n0+sum(q[1] for q in kinds), *a[2:], **k); kinds.append((tag, c))
    add('needle', 230000, lambda n: r.uniform(5, 11, n), lambda n: r.uniform(.75, 1.15, n), .10, 1, .5, msk(1.)); add('twig', 900, lambda n: r.lognormal(3.1, .6, n), lambda n: r.uniform(1.4, 3.2, n), .16, 1, .6); add('leaf', 9000, lambda n: r.uniform(1.5, 3.5, n), lambda n: r.uniform(2.4, 4.6, n), 0., 1, .9, lambda x, y: r.random(len(x)) < ss(.10, .3, cov[(y+1700) % W, (x+900) % W])); add('stick', 70, lambda n: r.uniform(55, 170, n), lambda n: r.uniform(3.5, 8, n), .10, 1, .5); add('cone', 60, lambda n: r.uniform(13, 22, n), lambda n: r.uniform(8, 12, n), .02, 1, .35); add('needle', 150000, lambda n: r.uniform(5, 11, n), lambda n: r.uniform(.75, 1.1, n), .10, 1, .6, msk(.8)); print('drawn', time.time()-T0, kinds, flush=True)
    N = sum(q[1] for q in kinds); tag = np.concatenate([np.full(c, ['needle', 'twig', 'leaf', 'stick', 'cone'].index(t)) for t, c in kinds]); rr = r.random((N, 3)).astype(np.float32); pal = np.array([(.118, .076, .044), (.115, .092, .070), (.080, .115, .030), (.135, .110, .085), (.135, .078, .042)], np.float32); rs = r.random((max(1, len(s.A['x'])), 6)).astype(np.float32); alt = np.array([(.165, .118, .070), (.070, .055, .042), (.150, .130, .035), (.085, .070, .055), (.095, .055, .030)], np.float32); cc = pal[tag]*(1-rr[:, :1])+alt[tag]*rr[:, :1]; cc *= (.65+.7*rr[:, 1:2])
    def shade(s, X, Y, h, i, nx, ny, ao):
        a = int(round((Y[0]/s.mpp-.5))); m = s.ms[a*W:a*W+len(X)]; n1 = gfb(s, X, Y, 100, 3, .6, seed=31); n2 = gfb(s, X, Y, 3, 4, seed=32); n3 = gfb(s, X, Y, 14, 4, seed=33); c = np.array([.062, .042, .026], np.float32)*(1+.6*n1+.7*n3+.3*n2)[:, None]; mc = moss_col(np.clip(.45+.9*n2+.8*n1, 0, 1.3), np.clip(.5+n3, 0, 1))*(1+.5*n3)[:, None]; c = c+(mc-c)*m[:, None]; st = (i >= 0) & (i < n0); de = i >= n0
        if st.any(): k = np.flatnonzero(st); p = local(s, X[k], Y[k], h[k], i[k]); c2, mo, _ = stone_shade(p, i[k], rs, speck=.8); g_ = ss(-.1, .2, n2[k]+mo+.1)*.7; c[k] = c2*.55*(1-g_)[:, None]+mc[k]*g_[:, None]
        if de.any(): k = np.flatnonzero(de); c[k] = cc[i[k]-n0]*(1+.5*n1[k])[:, None]
        c = c*(1-.45*ss(.5, .1, ao))[:, None]; r_ = np.where(st, .8, np.where(de, .70, .95)); e = .001; fl = (~st & ~de)*(.0014+.0022*m); a0 = gfb(s, X, Y, 80, 3, .65, seed=41); dn = (-(gfb(s, X+e, Y, 80, 3, .65, seed=41)-a0)/e*fl, -(gfb(s, X, Y+e, 80, 3, .65, seed=41)-a0)/e*fl); return np.maximum(c, .006), r_, dn
    s.out('forest_floor', shade)
if __name__ == '__main__':
    for nm in sys.argv[1].split(','): T0 = time.time(); dict(gravel_bar=lambda: bar('gravel_bar', 31, False), riverbed=lambda: bar('riverbed', 57, True), scree=scree, cliff_rock=cliff, forest_floor=forest)[nm](); print(nm, round(time.time()-T0, 1), 's', flush=True)
