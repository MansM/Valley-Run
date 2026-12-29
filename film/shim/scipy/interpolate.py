import numpy as np
class PchipInterpolator:
    def __init__(s, x, y):
        x = np.asarray(x, float); y = np.asarray(y, float); s.sh = y.shape[1:]; y = y.reshape(len(x), -1); h = np.diff(x)[:, None]; m = np.diff(y, axis=0)/h; d = np.zeros_like(y)
        w1, w2 = 2*h[1:]+h[:-1], h[1:]+2*h[:-1]; ok = m[1:]*m[:-1] > 0
        with np.errstate(divide='ignore', invalid='ignore'): d[1:-1] = np.where(ok, (w1+w2)/(w1/m[:-1]+w2/m[1:]), 0)
        def end(h0, h1, m0, m1):
            e = ((2*h0+h1)*m0-h0*m1)/(h0+h1); e = np.where(np.sign(e) != np.sign(m0), 0, e); return np.where((np.sign(m0) != np.sign(m1)) & (np.abs(e) > 3*np.abs(m0)), 3*m0, e)
        if len(x) > 2: d[0] = end(h[0], h[1], m[0], m[1]); d[-1] = end(h[-1], h[-2], m[-1], m[-2])
        else: d[:] = m[0]
        s.x, s.y, s.d = x, y, d
    def __call__(s, q):
        q = np.asarray(q, float); f = q.ravel(); i = np.clip(np.searchsorted(s.x, f, 'right')-1, 0, len(s.x)-2); h = (s.x[i+1]-s.x[i])[:, None]; t = ((f-s.x[i])[:, None])/h
        r = (2*t**3-3*t*t+1)*s.y[i]+(t**3-2*t*t+t)*h*s.d[i]+(-2*t**3+3*t*t)*s.y[i+1]+(t**3-t*t)*h*s.d[i+1]; return r.reshape(q.shape+s.sh)
