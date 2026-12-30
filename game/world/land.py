"""The land of the game: the valley of the film, longer. Between 0 and 11 km along the river it is the same ground to the millimetre (film/terrain3.py makes it), except under the two tunnel entrances of the bridge; upstream follow about 10 km of new bends, downstream the valley opens into a plain with an airfield.
Film coordinates: metres, x east, y north. Everything here is a function of place, so models, trees, water and the map picture always agree."""
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); FILM = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'film'); sys.path.insert(0, FILM); _d = os.getcwd(); os.chdir(FILM)
import scene as S, route as R, terrain3 as T
from scipy.spatial import cKDTree
os.chdir(_d); K, BY = T.K, T.BY
# ------------------------------------------------------------------ the longer river line
def _bends(h0, turns, ds=5.):
    """heading in degrees along the way for [(turn, radius), ...], with soft beginnings"""
    h = []; 
    for t, r in turns:
        L = abs(math.radians(t))*r; n = max(8, int((L+230)/ds)); u = (np.arange(n)+.5)/n; w = np.clip(np.minimum(u, 1-u)*n*ds/230, 0, 1); w = w*w*(3-2*w); k = w/w.sum(); h.append(h0+t*np.cumsum(k)); h0 += t
    return np.concatenate(h)
UP = [(-62, 1250), (74, 1150), (-80, 1000), (66, 1050), (-52, 1300), (38, 1500), (-14, 2500)]          # upstream from the start of the film's valley, seen against the stream
DOWN = [(44, 1050), (-30, 1500), (-22, 1800), (14, 3000), (10, 2600)]                                      # downstream of its end: away from the airfield, then north
def _line():
    ds = 5.; h = np.radians(_bends(30., UP)); x, y = R.LX[0]+np.cumsum(np.sin(h))*ds, R.LY[0]-np.cumsum(np.cos(h))*ds; n = int((y[-1]+16500)/ds/max(.3, math.cos(h[-1]))); x = np.r_[x, x[-1]+np.sin(h[-1])*ds*np.arange(1, n)]; y = np.r_[y, y[-1]-np.cos(h[-1])*ds*np.arange(1, n)]
    g = np.radians(_bends(math.degrees(R.HEAD[-1]), DOWN)); u, v = R.PX[-1]-np.cumsum(np.sin(g))*ds, R.PY[-1]+np.cumsum(np.cos(g))*ds; n = max(2, int((15200-v[-1])/ds/math.cos(g[-1]))); u = np.r_[u, u[-1]-np.sin(g[-1])*ds*np.arange(1, n)]; v = np.r_[v, v[-1]+np.cos(g[-1])*ds*np.arange(1, n)]
    return np.r_[x[::-1], T._X, u], np.r_[y[::-1], T._Y, v], len(x)
_X, _Y, _N = _line(); _s = np.r_[0, np.cumsum(np.hypot(np.diff(_X), np.diff(_Y)))]; _s += T._S[0]-_s[_N]; _s[_N:_N+len(T._S)] = T._S; _s[_N+len(T._S):] += T._S[-1]-_s[_N+len(T._S)-1] if False else 0.
def _install():
    """puts the longer line into terrain3, so that all its functions know it"""
    tx, ty = np.gradient(_X, _s), np.gradient(_Y, _s); q = np.hypot(tx, ty); tx, ty = tx/q, ty/q; k = np.gradient(np.unwrap(np.arctan2(-tx, ty)), _s); w = np.hanning(61); kn = np.clip(np.convolve(np.pad(k, 30, 'edge'), w/w.sum(), 'valid')*900, -1, 1)
    a, b = _N, _N+len(T._S); tx[a:b], ty[a:b], kn[a+40:b-40] = T._tx, T._ty, T._KN[40:-40]; T._X, T._Y, T._S, T._tx, T._ty, T._KN = _X, _Y, _s, tx, ty, kn; T._T = cKDTree(np.c_[_X, _Y]); T.SMIN, T.SMAX = float(_s[0]), float(_s[-1])
OLD = (T.SMIN, T.SMAX); _install(); st, fbm = S.sstep, S.fbm
# ------------------------------------------------------------------ airfield: runway 01/19 on the line that leads out of the valley
RW_H = math.degrees(R.HEAD[-1])                                                     # degrees left of north: -6.8, so runway heading 007
RW_L, RW_W = 2800., 45.; _u = np.array([-math.sin(math.radians(RW_H)), math.cos(math.radians(RW_H))]); _r = np.array([_u[1], -_u[0]]); RW_S = np.array([R.PX[-1], R.PY[-1]])+_u*2700.; RW_N = RW_S+_u*RW_L; RW_C = (RW_S+RW_N)/2; RW_Z = float(T.floor(0, RW_C[1]))+3.2
def field(x, y):
    """airfield coordinates: metres north along the runway from its middle, metres to its right (east)"""
    dx, dy = np.asarray(x, float)-RW_C[0], np.asarray(y, float)-RW_C[1]; return dx*_u[0]+dy*_u[1], dx*_r[0]+dy*_r[1]
def place(a, b): a, b = np.asarray(a, float), np.asarray(b, float); return RW_C[0]+a*_u[0]+b*_r[0], RW_C[1]+a*_u[1]+b*_r[1]
def flat(x, y):
    """1 on the airfield, 0 far from it"""
    a, b = field(x, y); d = np.hypot(np.maximum(np.abs(a)-1750, 0), np.maximum(np.maximum(b-620, -210-b), 0)); return 1-st(0, 420, d)
def open_(x, y):
    """0 in the plain, 1 where the mountains stand"""
    dx, dy = np.asarray(x, float)-500, np.asarray(y, float)-10000; return st(.80, 1.50, np.hypot(dx/3300, np.where(dy < 0, dy/4300, dy/9000)))
# ------------------------------------------------------------------ height
def ground0(x, y, os_):
    """river bed, banks and valley floor without the slopes: the first half of terrain3.height"""
    o, s = os_; d = np.abs(o); plain = 1.9+st(0, 40, d-46)*1.3+.9*fbm(x, y, 1/45., 4)*st(30, 50, d); n = o-T.centre(s); w = T.halfwidth(s); near = np.abs(n) < w+26; b = np.where(near, T.bed(s, n), 0.); return T.floor(x, y)+np.maximum(np.where(near, b+st(w+4, w+24, np.abs(n))*(plain-1.9), plain), -6)
def alpine(x, y): return T.floor(x, y)+500+300*fbm(x+4000, y-900, 1/2300., 5, True, .46)+150*fbm(x-700, y, 1/800., 4, False, .45)+52*fbm(x, y+300, 1/270., 5, True, .45)+9*fbm(x, y, 1/40., 4)           # film3.py
ROAD = 114.05; HOLES = ((-336., -315.), (-42.5, -28.))                             # x from, to: here the ground is cut away under the tunnel entrances of the bridge (tunnels.py), the only place in the film's valley that differs
def height(x, y, os_=None, holes=True):
    x, y = np.asarray(x, float), np.asarray(y, float); os_ = T.locate(x, y) if os_ is None else os_; o = np.abs(os_[0]); w = st(300, 760, o); g0 = ground0(x, y, os_)
    H = T.height(x, y, os_)*(1-w)+alpine(x, y)*w+st(2500, 9000, o)*(420*fbm(x-9000, y+3000, 1/7000., 4, True)-60); M = open_(x, y); H = g0+(H-g0)*M
    f = flat(x, y); roll = 14*fbm(x+50, y, 1/900., 4)*(1-M)*st(60, 400, np.abs(os_[0]-T.centre(os_[1]))); H = H+roll; H = H*(1-f)+(RW_Z-.12)*f
    if holes:
        for a, b in HOLES: H = np.where((x > a) & (x < b) & (np.abs(y-BY) < 8.2), np.minimum(H, ROAD-2.6), H)
    return H
def slope(x, y, e=3.): h = height(x, y); return h, (height(x+e, y)-h)/e, (height(x, y+e)-h)/e
if __name__ == '__main__':
    print('river from', round(T.SMIN), 'to', round(T.SMAX), 'm; ends at', _X[0].round(), _Y[0].round(), 'and', _X[-1].round(), _Y[-1].round(), 'x', _X.min().round(), _X.max().round()); print('runway', RW_S.round(), RW_N.round(), 'height', round(RW_Z, 2), 'heading', round(-RW_H, 1))
    r = np.random.default_rng(1); s = r.uniform(-300, 9500, 4000); o = r.uniform(-280, 280, 4000); x, y, _, _ = T.frame(s, o); a = height(x, y, holes=False); import importlib; new = (T._X, T._Y, T._S, T._tx, T._ty, T._KN, T._T); importlib.reload(T); b = T.height(x, y); q = (y < 3500) & (np.abs(T.locate(x, y)[0]) < 299); print('same ground as in the film, largest difference:', np.abs(a-b)[q].max(), 'm at', int(q.sum()), 'points')
