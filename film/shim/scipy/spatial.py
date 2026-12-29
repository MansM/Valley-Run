import numpy as np
class cKDTree:
    def __init__(s, data): s.d = np.asarray(data, float); s.c = s.d.mean(0); s.p = s.d-s.c; s.n = (s.p**2).sum(1)
    def query(s, q, k=1, workers=1):
        q = np.asarray(q, float); one = q.ndim == 1; q = np.atleast_2d(q)-s.c; i = np.empty(len(q), np.int64); d = np.empty(len(q)); step = max(1, int(3e7//max(1, len(s.p))))
        for a in range(0, len(q), step): b = q[a:a+step]; e = s.n-2*(b@s.p.T); j = e.argmin(1); i[a:a+step] = j; d[a:a+step] = np.sqrt(((b-s.p[j])**2).sum(1))
        return (d[0], i[0]) if one else (d, i)
