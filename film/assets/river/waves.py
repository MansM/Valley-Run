"""Stationary surface waves that shallow-water theory cannot hold (it has no dispersion): linear response of a stream (U, h) to its real bed,
   zeta(k) = zb(k) * (U.k)^2 / ( cosh(kh) * ((U.k)^2 - g k tanh(kh)) ),   with a little damping so it stays causal (waves trail downstream).
Resonance is where (U.k)^2 = g k tanh(kh): these are the standing waves over riffles and the V-shaped wakes behind drowned boulders.
Solved on a strip in river coordinates for a set of (U, h, direction) and blended point by point with the simulated U, h, direction."""
import numpy as np
from scipy.fft import rfft2, irfft2, fftfreq, rfftfreq
_H = {}
def field(zb, U, h, ang, ds, dn, pad=32, bins_U=(.7, 1.1, 1.5, 1.9, 2.3, 2.7, 3.2, 3.8, 4.5), bins_h=(.25, .5, .85, 1.4, 2.3), bins_a=(-.45, 0., .45), kmax=2*np.pi/.9):
    """zb: bed detail (m, trend removed), rows along s, columns across n. ang: flow direction from +s, radians (+ = to larger n)"""
    ny, nx = zb.shape; Z = np.pad(zb, ((64, 64), (pad, pad)), 'reflect'); w = np.ones(Z.shape); w[:64] *= np.linspace(0, 1, 64)[:, None]; w[-64:] *= np.linspace(1, 0, 64)[:, None]; w[:, :pad] *= np.linspace(0, 1, pad); w[:, -pad:] *= np.linspace(1, 0, pad)
    F = rfft2((Z*w).astype(np.float32), workers=1); ks = 2*np.pi*fftfreq(Z.shape[0], ds)[:, None]; kn = 2*np.pi*rfftfreq(Z.shape[1], dn)[None]; k = np.hypot(ks, kn)+1e-6; lp = 1/(1+(k/kmax)**6)
    out = np.zeros_like(zb, np.float32); wt = np.zeros_like(out)+1e-6
    def hat(b, v, log=True):
        b = np.asarray(b); x = np.interp(np.log(v) if log else v, np.log(b) if log else b, np.arange(len(b))); return x
    xu, xh, xa = hat(bins_U, np.clip(U, bins_U[0], bins_U[-1])), hat(bins_h, np.clip(h, bins_h[0], bins_h[-1])), hat(bins_a, np.clip(ang, bins_a[0], bins_a[-1]), False)
    for iu, u in enumerate(bins_U):
        wu = np.clip(1-np.abs(xu-iu), 0, 1)
        if wu.max() <= 0: continue
        for ih, hh in enumerate(bins_h):
            wh = wu*np.clip(1-np.abs(xh-ih), 0, 1)
            if wh.max() <= 0: continue
            T_ = np.tanh(k*hh)
            for ia, a in enumerate(bins_a):
                W = (wh*np.clip(1-np.abs(xa-ia), 0, 1)).astype(np.float32)
                if W.max() <= .02: continue
                key = (Z.shape, ds, dn, iu, ih, ia)
                if key not in _H:
                    om = u*(ks*np.cos(a)+kn*np.sin(a)); mu = .035*u/hh**.5+.022*u*k     # damping: bottom friction and turbulence, grows for short waves
                    s2 = (om-1j*mu)**2; _H[key] = (s2/(np.cosh(np.minimum(k*hh, 40))*(s2-9.81*k*T_))*lp*(1-np.exp(-(k/.45)**2))).astype(np.complex64)    # long waves already are in the shallow-water solution
                out += W*irfft2(F*_H[key], s=Z.shape, workers=1)[64:64+ny, pad:pad+nx]; wt += W
    return out/wt
def limit(z, lam, steep=.10):
    """soft breaking limit: height cannot exceed ~ steep*lambda"""
    a = steep*lam*.5; return a*np.tanh(z/a)
