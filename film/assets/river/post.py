"""simulation -> river_full.npz.   python post.py grid mean snapshot out.npz [full]"""
import sys, numpy as np, grid as G, terrain3 as T, waves, time, os
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, map_coordinates as mc
def bed0(s, n):
    """bed and banks without boulders, relative to floor"""
    x, y = G.world(s, n); return (G.bedz(s, n, x, y, rmin=99)-T.floor(x, y))
def fill(a, m, it=80):
    i = edt(~m, return_distances=False, return_indices=True); a = np.where(m, a, a[tuple(i)]).astype(np.float32)
    for _ in range(it):
        p = np.pad(a, 1, 'edge'); a = np.where(m, a, .3*(p[1:-1, :-2]+p[1:-1, 2:])+.2*(p[:-2, 1:-1]+p[2:, 1:-1]))
    return a
def main(name, mean, snap, out):
    t0 = time.time(); g, a = G.load(name, mean, 7 if 'mean' in mean else 6); _, b = G.load(name, snap, 6); s, e = g['s'], g['e']; S = np.broadcast_to(s[:, None], g['x'].shape); n = g['n'].astype(float); fl = T.floor(g['x'], g['y']); h = a[0]; wet = h > .04
    eta = (h+g['z']-fl); eta = fill(eta, wet); zb = np.zeros_like(eta)
    for i in range(0, len(s), 1500): zb[i:i+1500] = bed0(S[i:i+1500], n[i:i+1500])
    dome = np.maximum(g['z']-fl-zb, 0); dome[dome < .03] = 0; hh = np.maximum(h, .05); u, v = np.where(wet, a[1]/hh, 0), np.where(wet, a[2]/hh, 0)
    # world velocity -> river coordinates (metric of the curved, wandering channel included)
    d = .5; xp, yp = G.world(S+d, n); xm, ym = G.world(S-d, n); ex, ey = (xp-xm)/2/d, (yp-ym)/2/d; xp, yp = G.world(S, n+d); xm, ym = G.world(S, n-d); fx, fy = (xp-xm)/2/d, (yp-ym)/2/d; det = ex*fy-ey*fx
    us, un = (u*fy-v*fx)/det, (ex*v-ey*u)/det; U = np.hypot(u, v); un = un+7*h/900*T.I(s, T._KN)[:, None]*U; us, un = 1.15*us, 1.15*un        # surface runs 15 % faster than the mean; helical flow carries it to the outer bank
    f = {k: fill(q, wet, 8) for k, q in dict(turb=a[3], foam=.5*a[4]+.5*b[4], foam_old=.35*a[5]+.65*b[5]).items()}
    f2 = lambda q: q.astype(np.float16); D = dict(gs=s, ge=e, ghalf=G.half(s), g_eta=eta.astype(np.float32), g_zb=f2(zb), g_dome=f2(dome), g_us=f2(us), g_un=f2(un), g_turb=f2(f['turb']), g_foam=f2(f['foam']), g_foam_old=f2(f['foam_old'])); print('fields', round(time.time()-t0), flush=True)
    # standing waves
    dw = .35; n0 = -36.; ws = np.arange(s[2], s[-3], dw); wn = np.arange(n0, 36.01, dw); Z = np.zeros((len(ws), len(wn)), np.int16); C = np.zeros(Z.shape, np.uint8); sc = 2e-5; CH, OV = 2000, 100; Us, Hs = gf(np.where(wet, U, 0), (1.5, 1.5)), gf(np.where(wet, h, .05), (1.5, 1.5)); an = np.arctan2(gf(un, 1.5), gf(np.abs(us), 1.5)+.2)
    for i in range(0, len(ws), CH):
        i0, i1 = max(i-OV, 0), min(i+CH+OV, len(ws)); q = ws[i0:i1]; SS = np.broadcast_to(q[:, None], (len(q), len(wn))); NN = np.broadcast_to(wn[None], SS.shape); bz = bed0(SS, NN)+.8*G.dome(SS, NN); W = G.half(q)[:, None]; I = [np.broadcast_to(((q-s[0])/(s[1]-s[0]))[:, None], SS.shape), (NN/W-e[0])/(e[1]-e[0])]
        sm = lambda X: mc(X, I, order=1, mode='nearest'); et = sm(eta); uu, hl, aa = sm(Us), sm(Hs), sm(an); rf = 1/(1+np.exp((T.depth(SS)-1.75)*4)); bz = bz+(.05+.17*rf)*(T.S.fbm(SS*1.2, NN*.8+77, 1/3.4, 4)+.6*np.clip(T.S.perlin(SS/2.1+9, NN/2.7), .1, 1)); bz = np.minimum(bz, et-.05);     # cobble and boulder-cluster relief that the 1 m bed cannot carry
        det_ = (bz-gf(bz, 5/dw)).astype(np.float32); z = waves.field(det_, np.maximum(uu, .3), np.maximum(hl, .1), aa, dw, dw)
        lam = np.clip(2*np.pi*uu**2/9.81, .5, 9); fr = uu/np.sqrt(9.81*np.maximum(hl, .15)); ex = gf(np.clip(1.9*(z/(.055*lam)-.12), 0, 1.6), (0, .8))*T.S.sstep(.38, .60, fr)*T.S.sstep(.08, .3, hl)     # crests steeper than the breaking limit spill
        ad = np.exp(-dw/np.maximum(uu*.9, .3)); c_ = np.zeros(z.shape[1]); cap = np.zeros_like(z)
        for q_ in range(len(q)): c_ = np.maximum(c_*ad[q_], np.minimum(ex[q_], 1)); cap[q_] = c_      # and the whitecap is carried downstream, fading in about a second
        z = waves.limit(z, lam, .11)*T.S.sstep(.7, 1.6, uu)*T.S.sstep(.28, .6, fr)*T.S.sstep(.05, .3, hl); k = slice(i-i0, i-i0+min(CH, len(ws)-i)); Z[i:i+CH] = np.round(z[k]/sc); C[i:i+CH] = np.round(np.clip(cap[k], 0, 1)*255)
    D.update(w_cap=C, w_z=Z, w_s0=ws[0], w_d=dw, w_n0=n0, w_scale=sc); zz = Z*sc; print('whitecap share %.3f' % (C > 60).mean(), 'waves rms %.3f p99.9 %.3f' % (zz.std(), np.percentile(zz[::7], 99.9)), round(time.time()-t0), flush=True)
    np.savez(out+'.tmp.npz', **D); import river; V, F, A = river.reach_arrays(s[2], s[-3], 1.0, out+'.tmp.npz', dn=.9, waves=.8); tx, ty = T.frame(A['rw_pos'][:, 0], 0.)[2:]
    x, y = V[:, 0], V[:, 1]; p = A['rw_pos']; dd = .5; X1, Y1 = G.world(p[:, 0]+dd, p[:, 1]); X0, Y0 = G.world(p[:, 0]-dd, p[:, 1]); N1, M1 = G.world(p[:, 0], p[:, 1]+dd); N0, M0 = G.world(p[:, 0], p[:, 1]-dd); vel = np.stack([A['rw_flow'][:, 0]*(X1-X0)+A['rw_flow'][:, 1]*(N1-N0), A['rw_flow'][:, 0]*(Y1-Y0)+A['rw_flow'][:, 1]*(M1-M0)], 1)
    D.update(verts=V.astype(np.float32), tris=F.astype(np.int32), pos_sn=p.astype(np.float32), flow_sn=f2(A['rw_flow']), vel=f2(vel), **{k: f2(A[k]) for k in ('depth', 'froude', 'turb', 'foam', 'foam_old', 'wave')}); print('mesh', len(V), 'verts', len(F), 'tris', round(time.time()-t0), flush=True)
    # spray: strongest whitewater
    r = np.random.default_rng(3); w = np.where(wet, f['foam']*np.clip(f['turb']-.25, 0, 2)*g['ar']*np.clip(U, 0, 5), 0); w = w[2:-2, 2:-2]; pr = (w/w.sum()).ravel(); ns = int(min(9000, (pr > 0).sum())); j = r.choice(len(pr), ns, p=pr, replace=True); ii, jj = np.unravel_index(j, w.shape); ii += 2; jj += 2
    ss, nn = s[ii]+r.uniform(-.5, .5, ns), n[ii, jj]+r.uniform(-.25, .25, ns); X, Y = G.world(ss, nn); st = np.clip(f['turb'][ii, jj]*f['foam'][ii, jj]*1.6, .05, 1.5); o = np.argsort(ss)
    D.update(spray_pos=np.stack([X, Y, T.floor(X, Y)+eta[ii, jj]], 1)[o].astype(np.float32), spray_vel=np.stack([u[ii, jj], v[ii, jj]], 1)[o].astype(np.float32), spray_strength=st[o].astype(np.float32), spray_sn=np.stack([ss, nn], 1)[o].astype(np.float32))
    m = wet[:, 2:-2]; lv = np.nansum(np.where(m, eta[:, 2:-2], 0), 1)/np.maximum(m.sum(1), 1); D.update(level_s=s.astype(np.float32), level=lv.astype(np.float32)); np.savez_compressed(out, **D); river._D.pop(out+'.tmp.npz').close(); os.remove(out+'.tmp.npz'); print(out, round(os.path.getsize(out)/1e6, 1), 'MB', round(time.time()-t0))
if __name__ == '__main__': main(*sys.argv[1:5])
