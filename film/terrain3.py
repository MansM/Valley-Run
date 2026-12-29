"""SHARED VALLEY SPEC (read-only for asset agents). Real slope, channel bed, gentle inner-bend slopes, boulders.
Channel coordinates: s = metres along the valley line (route start = 0, bridge = SB), n = metres right of the CHANNEL centre, o = metres right of the VALLEY line. Flow is towards +s."""
import numpy as np, math, os, scene as S, route as R
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); BY = S.BY; SB = R.SB; K = .0052          # valley floor drops K metres per metre of +Y
_X, _Y = np.r_[R.LX, R.PX], np.r_[R.LY, R.PY]; _S = np.r_[0, np.cumsum(np.hypot(np.diff(_X), np.diff(_Y)))]; _S -= _S[len(R.LX)]; SMIN, SMAX = float(_S[0]), float(_S[-1])
_tx, _ty = np.gradient(_X, _S), np.gradient(_Y, _S); _q = np.hypot(_tx, _ty); _tx, _ty = _tx/_q, _ty/_q; _T = cKDTree(np.c_[_X, _Y])
_k = np.gradient(np.unwrap(np.arctan2(-_tx, _ty)), _S); _w = np.hanning(61); _KN = np.clip(np.convolve(np.pad(_k, 30, 'edge'), _w/_w.sum(), 'valid')*900, -1, 1)     # +1 = hard left bend, -1 = hard right bend
I = lambda s, a: np.interp(s, _S, a)
def floor(x, y): return K*(BY-np.asarray(y, float))
def frame(s, o=0.):
    """world x, y and unit tangent of a point o metres right of the valley line"""
    tx, ty = I(s, _tx), I(s, _ty); return I(s, _X)+ty*o, I(s, _Y)-tx*o, tx, ty
def locate(x, y):
    """-> (o, s)"""
    sh = np.shape(x); q = np.c_[np.ravel(x), np.ravel(y)]; _, i = _T.query(q, workers=2); dx, dy = q[:, 0]-_X[i], q[:, 1]-_Y[i]; al = np.clip(dx*_tx[i]+dy*_ty[i], -3, 3); al = np.where((i > 0) & (i < len(_X)-1), al, 0)
    ex, ey = dx-al*_tx[i], dy-al*_ty[i]; return (np.sign(dx*_ty[i]-dy*_tx[i])*np.hypot(ex, ey)).reshape(sh), (_S[i]+al).reshape(sh)
def centre(s): s = np.asarray(s, float); return 7*np.sin(s/310+.7)+4*np.sin(s/133)+8*I(s, _KN)            # channel hugs the outside of bends
def halfwidth(s): s = np.asarray(s, float); return 20.5+3.5*np.sin(s/190.)+2.5*np.sin(s/71.+2)
def depth(s): s = np.asarray(s, float); return 2.05+.80*np.sin(2*np.pi*s/290.)+.25*np.sin(2*np.pi*s/97.+1)   # pools and riffles
def bed(s, n, x=None, y=None, fine=True):
    """channel bed and banks relative to floor(x, y); valid for |n| < ~45. No boulders."""
    s, n = np.broadcast_arrays(np.asarray(s, float), np.asarray(n, float)); w, D, k = halfwidth(s), depth(s), I(s, _KN); e = n/w; ins = np.clip(-k*np.sign(n), 0, 1)
    z = -D*np.clip(1-np.abs(e)**(2.4-1.0*ins), 0, None)*np.clip(1+.60*k*e, .3, 1.7); out = np.abs(n)-w; z = np.where(out > 0, 1.9*S.sstep(0, 8+16*ins, out), z)     # deep outside, shelving point bar inside
    if fine: z = z+.16*S.fbm(s, n*1.6, 1/7., 3)+.20*S.fbm(s, n*2.2+50, 1/24., 3)
    return z
def gentle(s, o):
    """0 = steep rock wall, 1 = gentle forested slope (inside of bends)"""
    g = np.clip(.10+.95*np.clip(-I(s, _KN)*np.sign(o), -.2, 1)+.35*np.sin(np.asarray(s)/420.+np.sign(o)*1.3), 0, 1); return g*S.sstep(260, 620, np.abs(np.asarray(s)-SB))
def height(x, y, os_=None):
    x, y = np.asarray(x, float), np.asarray(y, float); o, s = locate(x, y) if os_ is None else os_; P, f, st = S.perlin, S.fbm, S.sstep; d = np.abs(o); g = gentle(s, o); wob = 14*P(x/90., y/90.)
    t = np.maximum(0, d-(46+52*g)+wob*(1+g)); L = 285*(1+1.25*g); wall = np.where(o > 0, 1., .86)*560*(1-np.exp(-(t/L)**(1.45+.2*g))); calm = 1-.62*g*np.exp(-t/520.); amp = st(10, 330, t)*calm
    gul = np.abs(P(x/75.+f(x, y, 1/200., 3)*2, y/75.)); h = wall+amp*(185*f(x, y, 1/520., 7, True)+75*f(x, y, 1/130., 6)-52*(1-gul)**4)+st(20, 160, t)*calm*16*f(x+77, y, 1/38., 5, True)+st(0, 60, t)*7*f(x, y, 1/22., 4)
    h = np.maximum(h, 0)+st(380, 1300, d)*(260*f(x+900, y, 1/1500., 5, True)+70); plain = 1.9+st(0, 40, d-46)*1.3+.9*f(x, y, 1/45., 4)*st(30, 50, d)
    n = o-centre(s); w = halfwidth(s); b = bed(s, n); near = np.abs(n) < w+26; return floor(x, y)+np.maximum(np.where(near, b+st(w+4, w+24, np.abs(n))*(plain-1.9), plain), -6)+h
def boulders(seed=5):
    """in-channel and bank boulders, cached in boulders.npz: s, n, x, y, z (bed level), r (radius), rot, kind 0-7. Big ones steer the flow."""
    p = HERE+'/boulders.npz'
    if os.path.exists(p): return dict(np.load(p))
    r_ = np.random.default_rng(seed); N = 30000; s = r_.uniform(SMIN+50, SMAX-50, N); w = halfwidth(s); n = r_.normal(0, .78, N)*w; rif = 1/(1+np.exp((depth(s)-1.75)*4)); k = I(s, _KN); edge = np.exp(-((np.abs(n)-w)/5.)**2); outb = np.clip(k*np.sign(n), 0, 1)
    keep = r_.random(N) < np.clip(.05+.42*rif+.30*edge+.30*outb*edge, 0, .9)*.36*np.clip(.55+1.4*S.fbm(s, n, 1/60., 2), .1, 1.6); s, n = s[keep], n[keep]; r = np.clip(.42*(1-r_.random(len(s)))**(-1/2.3), .42, 3.4); c = np.abs(n) < 34; s, n, r = s[c], n[c], r[c]
    x, y, _, _ = frame(s, centre(s)+n); z = floor(x, y)+bed(s, n); d = dict(s=s, n=n, x=x, y=y, z=z, r=r, rot=r_.uniform(0, 6.283, len(s)), kind=r_.integers(0, 8, len(s))); np.savez(p, **d); return d
if __name__ == '__main__':
    import time; from PIL import Image; t0 = time.time(); b = boulders(); print('boulders', len(b['r']), 'r>1:', int((b['r'] > 1).sum()), 'max', b['r'].max().round(1), 's', SMIN, SMAX, 'SB', round(SB), 'floor start/bridge/end', [round(float(floor(0, I(q, _Y))), 1) for q in (0, SB, SMAX)])
    st = 8.; X, Y = np.meshgrid(np.arange(-1900, 1900, st), np.arange(3480, -5420, -st)); H = height(X, Y); gy, gx = np.gradient(H, st); sh = np.clip((-gx*-.35+gy*-.7*-1+1.)/np.sqrt(1+gx**2+gy**2)*.62+.1, 0, 1); im = np.stack([sh]*3, -1)
    o, s = locate(X, Y); g = gentle(s, o)*(np.abs(o) < 500); im[..., 1] += .10*g; n = o-centre(s); im[np.abs(n) < halfwidth(s)] = (.15, .45, .6); Image.fromarray((np.clip(im, 0, 1)*255).astype('uint8')).save('final/t3.png'); print('time', round(time.time()-t0, 1))
    a, b2 = np.arange(4000, 4700, 1.), np.arange(-60, 60, .5); Sg, O = np.meshgrid(a, b2); xx, yy, _, _ = frame(Sg, O); Z = height(xx, yy, (O, Sg))-floor(xx, yy); v = np.clip((Z+3)/9, 0, 1); im = np.stack([v, v, v], -1); im[Z < -.4] = im[Z < -.4]*np.array([.5, .8, 1.2]); Image.fromarray((np.clip(im, 0, 1)*255).astype('uint8')).resize((1400, 480)).save('final/t3b.png')
    for q in (1300, 3000, 5000, 6700, 8600): xx, yy, _, _ = frame(np.full(9, float(q)), np.array([-400, -200, -100, -50, 0, 50, 100, 200, 400.])); print(q, 'kn', round(float(I(q, _KN)), 2), (height(xx, yy)-floor(xx, yy)).round(0))
