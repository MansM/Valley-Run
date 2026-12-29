"""raise or lower a state to a new discharge by conveyance: K(level) ~ Q at the same slope"""
import sys, numpy as np, grid as G
from scipy.ndimage import gaussian_filter1d as gf
def run(name, mean, out, Q, k=7):
    g, a = G.load(name, mean, k); h, z, il = a[0], g['z'], g['il']; q = ((a[1]*g['ix']+a[2]*g['iy'])*il)[:, 2:-2].sum(1); wet = h > .1; eta = np.where(wet, h+z, 0); lev = np.array([np.median((h+z)[i][wet[i]]) for i in range(len(h))])[:, None]
    tilt = np.where(wet, h+z-lev, 0); K = lambda dz: (np.maximum(lev+tilt+dz-z, 0)**(5/3.)/g['mn']*il)[:, 2:-2].sum(1)
    K0 = K(0.); tgt = K0*Q/gf(q, 20); lo, hi = np.full(len(q), -1.), np.full(len(q), 2.)
    for _ in range(30): m = (lo+hi)/2; k_ = K(m[:, None]); lo = np.where(k_ < tgt, m, lo); hi = np.where(k_ < tgt, hi, m)
    dz = gf((lo+hi)/2, 10); e = lev+tilt+dz[:, None]; hn = np.maximum(e-z, 0); r = hn**(2/3.); u = r*(Q/np.maximum((hn*r*il)[:, 2:-2].sum(1), 1))[:, None]; print('dz mean', dz.mean().round(3), 'level', np.median(lev), 'new riffle/pool')
    np.stack([hn, hn*u*g['ix'], hn*u*g['iy'], a[3], a[4], a[5]]).astype(np.float32).tofile(G.W+out)
if __name__ == '__main__': run(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]))
