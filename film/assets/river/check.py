"""validation: python check.py grid mean Q -> work/check_<grid>.png and numbers"""
import sys, numpy as np, grid as Gd, terrain3 as T
from PIL import Image, ImageDraw
def sections(name, mean, k=7):
    g, a = Gd.load(name, mean, k); h, hu, hv = a[:3]; J = slice(2, -2); wet = h > .05
    q = (hu*g['ix']+hv*g['iy']); Q = (q*g['il'])[:, J].sum(1); A = (h*g['il'])[:, J].sum(1); B = (wet*g['il'])[:, J].sum(1); s = g['s']; R = A/np.maximum(B, 1); U = Q/np.maximum(A, .1); eta = np.where(wet, h+g['z'], np.nan)
    with np.errstate(all='ignore'): lev = np.nansum(eta*h*g['il'], 1)/np.sum(np.where(wet, h, 0)*g['il'], 1)
    x, y = Gd.world(s[:, None], np.zeros((len(s), 1))); return g, a, dict(s=s, Q=Q, A=A, B=B, R=R, U=U, lev=lev, fl=T.floor(x, y)[:, 0])
if __name__ == '__main__':
    g, a, d = sections(sys.argv[1], sys.argv[2], int(sys.argv[3])); s, Q, U, R, B = d['s'], d['Q'], d['U'], d['R'], d['B']; m = (s > -1400) & (s < 11150); print('Q mean %.2f  std %.2f  min %.1f max %.1f' % (Q[m].mean(), Q[m].std(), Q[m].min(), Q[m].max()))
    dep = T.depth(s); pool, rif = m & (dep > 2.6), m & (dep < 1.35); Fr = U/np.sqrt(9.81*R)
    h = a[0]; sp = np.hypot(a[1], a[2])/np.maximum(h, .05); spm = np.where(h > .1, sp, 0); hm = h[:, 2:-2].max(1); fr2 = spm/np.sqrt(9.81*np.maximum(h, .1))
    for nm, q in (('pools', pool), ('riffles', rif)): print(nm, 'mean depth %.2f max depth %.2f U %.2f Fr mean %.2f max(local) %.2f width %.1f' % (R[q].mean(), hm[q].mean(), U[q].mean(), Fr[q].mean(), np.percentile(fr2[q].max(1), 50), B[q].mean()))
    print('level above bankfull ref: mean %.2f p5 %.2f p95 %.2f' % tuple([np.nanmean((d['lev']-d['fl'])[m])]+list(np.nanpercentile((d['lev']-d['fl'])[m], [5, 95]))))
    w = T.halfwidth(s)[:, None]; dry = ((h < .03) & (np.abs(g['n']) < w)).sum(1)/(np.abs(g['n']) < w).sum(1); print('dry share of channel', dry[m].mean().round(3), 'whitewater mean', a[4][h > .1].mean().round(3), 'residual', a[5][h > .1].mean().round(3), 'k', a[3][h > .1].mean().round(3)); print('edge wet', int((h[:, 2] > .01).sum()), int((h[:, -3] > .01).sum()))
    # superelevation
    kn = T.I(s, T._KN); wet = h > .3; j = np.arange(h.shape[1]); L = np.array([np.nan if not r.any() else 0 for r in wet]); eta = h+g['z']; dl = np.array([np.nanmean(eta[i][wet[i]][-6:])-np.nanmean(eta[i][wet[i]][:6]) if wet[i].sum() > 20 else np.nan for i in range(len(s))]); right = kn > .8; left = kn < -.8     # + kn = left bend, outside is +n (right)
    x, y = Gd.world(s[:, None], np.array([[-15., 15.]])*np.ones((len(s), 1))); fl = T.floor(x, y); 
    ko = np.sign(kn)*dl; bend = m & (np.abs(kn) > .8); print('superelevation outside-inside: mean %.3f m; theory U2 B/(g R) %.3f' % (np.nanmean(ko[bend]), np.mean((U**2*B*.8/9.81/900*1.0)[bend])))
    o = np.sign(kn)[:, None]*g['n']; uo = [spm[bend][(o[bend] > .3*w[bend]) & (o[bend] < .8*w[bend]) & (h[bend] > .1)].mean(), spm[bend][(o[bend] < -.3*w[bend]) & (o[bend] > -.8*w[bend])& (h[bend] > .1)].mean()]; print('speed outer / inner half', np.round(uo, 2))
    # reach-averaged Manning
    for lo, hi in ((1000, 3000), (5000, 7000), (8000, 10000)):
        q = (s > lo) & (s < hi); Sl = (d['lev'][q][0]-d['lev'][q][-1])/(hi-lo); nn = (R[q]**(2/3.)*np.sqrt(Sl)/U[q]).mean(); print('reach %d-%d slope %.4f composite n %.4f (grid n %.4f)' % (lo, hi, Sl, nn, g['mn'][q][:, 2:-2].mean()))
