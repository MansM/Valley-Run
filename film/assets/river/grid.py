"""Body-fitted grid, bed and roughness for swe.c, all taken from terrain3.py (read only)."""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys, os, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT_)
import terrain3 as T
W = HERE+'/work/'; EDGE = 9.                       # grid reaches EDGE metres past the bankfull half width
def half(s): return T.halfwidth(s)+EDGE
def dome(s, n, rmin=.42, B=None):
    """boulders as smooth half-ellipsoids standing .95 r out of the bed; max over boulders. s, n sorted structured arrays (rows of constant s)"""
    B = B or T.boulders(); z = np.zeros(s.shape); s1 = s[:, 0]; m = B['r'] > rmin
    for a, b, r in zip(B['s'][m], B['n'][m], B['r'][m]):
        i0, i1 = np.searchsorted(s1, [a-1.3*r, a+1.3*r]);
        if i1 <= i0: continue
        d2 = ((s[i0:i1]-a)**2+(n[i0:i1]-b)**2)/(1.08*r)**2; z[i0:i1] = np.maximum(z[i0:i1], .95*r*np.sqrt(np.clip(1-d2, 0, 1)))
    return z
def world(s, n): x, y, tx, ty = T.frame(s, T.centre(s)+n); return x, y
def bedz(s, n, x=None, y=None, rmin=.42):
    if x is None: x, y = world(s, n)
    d = np.abs(T.centre(s)+n); w = T.halfwidth(s); st = T.S.sstep; pl = st(0, 40, d-46)*1.3+.9*T.S.fbm(x, y, 1/45., 4)*st(30, 50, d)     # same blend into the plain as terrain3.height
    return T.floor(x, y)+T.bed(s, n)+st(w+4, w+24, np.abs(n))*pl+dome(s, n, rmin)
def make(s0, s1, ds, Nj, name, sub=2):
    Ni = int(round((s1-s0)/ds)); sn = s0+ds*(np.arange(Ni+5)-2); en = -1+2/Nj*(np.arange(Nj+5)-2); S, Ee = np.meshgrid(sn, en, indexing='ij'); X, Y = world(S, Ee*half(S))
    sc = s0+ds*(np.arange(Ni+4)-1.5); ec = -1+2/Nj*(np.arange(Nj+4)-1.5); Sc, Ec = np.meshgrid(sc, ec, indexing='ij'); Nc = Ec*half(Sc); xc, yc = world(Sc, Nc)
    z = np.zeros(Sc.shape); of = (np.arange(sub)+.5)/sub-.5
    CH = 1500
    for a in of:
        for b in of:
            for i in range(0, Ni+4, CH):
                q = slice(i, i+CH); ss = Sc[q]+a*ds; nn = (Ec[q]+b*2/Nj)*half(ss); z[q] += bedz(ss, nn)/sub**2
    d1x, d1y = X[1:, 1:]-X[:-1, :-1], Y[1:, 1:]-Y[:-1, :-1]; d2x, d2y = X[:-1, 1:]-X[1:, :-1], Y[:-1, 1:]-Y[1:, :-1]; ar = .5*np.abs(d1x*d2y-d1y*d2x)
    # i faces: edge node(i,j)->node(i,j+1); n grows to the right of the flow, so the +s normal is (-dy, dx) rotated accordingly
    ex, ey = X[:-1, 1:]-X[:-1, :-1], Y[:-1, 1:]-Y[:-1, :-1]; il = np.hypot(ex, ey); ix, iy = -ey/il, ex/il
    fx, fy = X[1:, :-1]-X[:-1, :-1], Y[1:, :-1]-Y[:-1, :-1]; jl = np.hypot(fx, fy); jx, jy = fy/jl, -fx/jl
    print('normal check', float((ix*fx+iy*fy).min()), float((jx*ex+jy*ey).min()))
    di = np.abs(np.r_[ar[:1], .5*(ar[1:]+ar[:-1])]/il); dj = np.abs(np.c_[ar[:, :1], .5*(ar[:, 1:]+ar[:, :-1])]/jl)
    rif = 1/(1+np.exp((T.depth(Sc)-1.75)*4)); edge = np.exp(-((np.abs(Nc)-T.halfwidth(Sc))/5.)**2); mn = (.0355+.0075*rif+.004*edge)*np.clip(1+(.35+.35*rif)*T.S.fbm(Sc*.8, Nc*1.3+300, 1/3.2, 3), .75, 1.45)     # last factor: patchy grain size, coarser patches on riffles
    with open(W+name+'.grid', 'wb') as f:
        np.array(z.shape, np.int32).tofile(f)
        for a in (z, mn, ar, ix, iy, il, jx, jy, jl, di, dj): a.astype(np.float32).tofile(f)
    np.savez(W+name+'_g.npz', s=sc, e=ec, n=Nc.astype('f4'), x=xc, y=yc, z=z.astype('f4'), mn=mn.astype('f4'), ar=ar.astype('f4'), ix=ix.astype('f4'), iy=iy.astype('f4'), il=il.astype('f4')); print(name, z.shape, 'dn', float(il.min()), float(il.max())); return z.shape
def load(name, state, k=6):
    g = dict(np.load(W+name+'_g.npz')); sh = g['x'].shape; a = np.fromfile(W+state, np.float32).reshape((k,)+sh); return g, a
def init(name, Q=125.):
    g = dict(np.load(W+name+'_g.npz')); z, s = g['z'], g['s']; c = z.shape[1]//2; zc = np.median(z[:, c-3:c+4], 1)+.0; zc = np.convolve(np.pad(zc, 4, 'edge'), np.ones(9)/9, 'valid'); lev = zc+1.1; ds = s[1]-s[0]; e = lev.copy()
    for i in range(len(e)-2, -1, -1): e[i] = max(lev[i], e[i+1]+.0012*ds)
    h = np.maximum(e[:, None]-z, 0); A = (h*g['il']).sum(1); q = (Q/A)[:, None]; hu, hv = h*q*g['ix'], h*q*g['iy']; o = np.zeros_like(h); np.stack([h, hu, hv, o+.05, o, o]).astype(np.float32).tofile(W+name+'.init')
def resample(src, sstate, dst, out, k=6):
    from scipy.ndimage import map_coordinates as mc; g, a = load(src, sstate, k); d = np.load(W+dst+'_g.npz'); ii = (d['s']-g['s'][0])/(g['s'][1]-g['s'][0]); jj = (d['e']-g['e'][0])/(g['e'][1]-g['e'][0]); I, J = np.meshgrid(ii, jj, indexing='ij'); f = lambda q: mc(q, [I, J], order=1, mode='nearest')
    eta = np.where(a[0] > .01, a[0]+g['z'], np.nan); fl = np.isnan(eta)
    from scipy.ndimage import distance_transform_edt as edt; idx = edt(fl, return_distances=False, return_indices=True); eta = eta[tuple(idx)]; h = np.maximum(f(eta)-d['z'], 0); h = np.where(f((a[0] > .01)*1.) > .3, h, 0); U = [f(np.where(a[0] > .01, a[q]/np.maximum(a[0], .01), 0)) for q in (1, 2)]
    np.stack([h, h*U[0], h*U[1]]+[f(a[q]) for q in range(3, 6)]).astype(np.float32).tofile(W+out)
if __name__ == '__main__':
    a = sys.argv; make(float(a[1]), float(a[2]), float(a[3]), int(a[4]), a[5]);
