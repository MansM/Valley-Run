import numpy as np
def _pre(a, ax):
    """cubic B-spline prefilter along one axis (mirror start on an edge-padded array)"""
    z = 3**.5-2; a = np.moveaxis(a, ax, 0).astype(float)*6.; n = len(a); k = min(n, 24); c = a.copy(); c[0] = sum(a[j]*z**j for j in range(k))
    for i in range(1, n): c[i] += z*c[i-1]
    c[-1] = z/(z*z-1)*(c[-1]+z*c[-2])
    for i in range(n-2, -1, -1): c[i] = z*(c[i+1]-c[i])
    return np.moveaxis(c, 0, ax)
def map_coordinates(a, c, order=1, mode='nearest', cval=0., **k):
    a = np.asarray(a); c = [np.asarray(q, float) for q in c]; P = 14 if order == 3 else 0; assert order in (1, 3)
    if order == 3:
        shape = a.shape; a = np.pad(a, P, 'edge')
        for ax in range(a.ndim): a = _pre(a, ax)
        i0, w = [], []
        for q, n in zip(c, shape): q = np.clip(q, 0, n-1)+P; j = np.floor(q).astype(np.int64); t = q-j; i0.append(j-1); w.append([(1-t)**3/6, (3*t**3-6*t*t+4)/6, (-3*t**3+3*t*t+3*t+1)/6, t**3/6])
    else:
        i0, w = [], []
        for q, n in zip(c, a.shape): q = np.clip(q, 0, n-1); j = np.minimum(q.astype(np.int64), max(n-2, 0)); i0.append(j); w.append([1-(q-j), q-j])
    m = len(w[0]); out = 0.
    for b in np.ndindex(*(m,)*a.ndim):
        g = 1.
        for d in range(a.ndim): g = g*w[d][b[d]]
        out = out+g*a[tuple(np.minimum(i0[d]+b[d], a.shape[d]-1) for d in range(a.ndim))]
    return out
