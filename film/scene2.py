"""Valley rebuilt around route.py. Same materials, rock, forest and bridge as scene.py."""
import numpy as np, math, scene as S, route as R
from scipy.spatial import cKDTree
_X, _Y = np.r_[R.LX, R.PX], np.r_[R.LY, R.PY]; _T = cKDTree(np.c_[_X, _Y])
_tx, _ty = np.gradient(_X), np.gradient(_Y); _n = np.hypot(_tx, _ty); _tx, _ty = _tx/_n, _ty/_n
def offset(x, y):
    """signed distance to the valley line, + = right of travel"""
    sh = np.shape(x); q = np.c_[np.ravel(x), np.ravel(y)]; _, i = _T.query(q, workers=2); dx, dy = q[:, 0]-_X[i], q[:, 1]-_Y[i]
    al = dx*_tx[i]+dy*_ty[i]; inner = (i > 0) & (i < len(_X)-1); al = np.where(inner, np.clip(al, -3, 3), 0)
    ex, ey = dx-al*_tx[i], dy-al*_ty[i]; return (np.sign(dx*_ty[i]-dy*_tx[i])*np.hypot(ex, ey)).reshape(sh)
def height(x, y, off=None):
    P, f, st = S.perlin, S.fbm, S.sstep; o = offset(x, y) if off is None else off; d = np.abs(o); wob = 14*P(x/90., y/90.); t = np.maximum(0, d-44+wob)
    wall = np.where(o > 0, 1., .86)*560*(1-np.exp(-(t/285.)**1.45)); amp = st(10, 330, t)
    gul = np.abs(P(x/75.+f(x, y, 1/200., 3)*2, y/75.))
    h = wall+amp*(185*f(x, y, 1/520., 7, True)+75*f(x, y, 1/130., 6)-52*(1-gul)**4)+st(20, 160, t)*16*f(x+77, y, 1/38., 5, True)+st(0, 60, t)*7*f(x, y, 1/22., 4)
    h = h+st(380, 1300, d)*(260*f(x+900, y, 1/1500., 5, True)+70)
    bed = -3.2+st(22, 42, d+wob*.4)*4.6+.5*f(x, y, 1/9., 3)*st(20, 40, d)
    return np.where(d < 46, np.minimum(np.maximum(h, 0)+bed, 40), np.maximum(h, 0)+1.4)
S.height = height
def build_valley(x0, x1, y0, y1, step):
    x, y = np.arange(x0, x1+step, step), np.arange(y0, y1+step, step); Y, X = np.meshgrid(y, x, indexing='ij'); ny, nx = X.shape; H = height(X, Y)
    i = np.arange((ny-1)*nx).reshape(ny-1, nx)[:, :-1].ravel()
    o = S.mesh_np('Valley terrain', np.stack([X, Y, H], -1).reshape(-1, 3), np.stack([i, i+1, i+nx+1, i+nx], 1), S.mat_terrain())
    gy, gx = np.gradient(H, step); sl = np.hypot(gx, gy); C = lambda *c: np.array(c); st = S.sstep
    n1 = S.fbm(X, Y, 1/60., 4); hh = H+22*n1+X*.10+Y*.04; strata = .5+.9*S.fbm(hh, hh*0+3.3, 1/19., 4)+.5*n1
    rock = C(.235, .215, .195)+(strata[..., None]-.5)*C(.20, .175, .15); grass = C(.085, .092, .030)+n1[..., None]*C(.05, .03, .01)
    g = 1-st(.75, 1.25, sl+n1*.7); col = rock*(1-g[..., None])+grass*g[..., None]
    gr = 1-st(3.0, 6.5, H); col = col*(1-gr[..., None])+C(.27, .245, .21)*gr[..., None]
    sn = st(860, 1010, H+90*n1)*(1-st(1.1, 1.7, sl)); col = col*(1-sn[..., None])+C(.80, .82, .86)*sn[..., None]
    ca = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.concatenate([np.clip(col, .01, 1), np.ones_like(H)[..., None]], -1).astype(np.float32).ravel())
    S.mesh_np('River', np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]]), [[0, 1, 2, 3]], S.mat_water()); print('terrain', X.shape, flush=True)
def build_forest(count, y0, y1):
    rng = np.random.default_rng(7); m = S.mat_tree(); N = count*5; i = rng.integers(0, len(_X), N); s = rng.laplace(0, 230, N); s += np.sign(s)*46
    x, y = _X[i]+_ty[i]*s+rng.uniform(-3, 3, N), _Y[i]-_tx[i]*s+rng.uniform(-3, 3, N); k = (y > y0) & (y < y1); x, y = x[k], y[k]
    o = offset(x, y); h = height(x, y, o); e = 3.; sl = np.hypot(height(x+e, y)-height(x-e, y), height(x, y+e)-height(x, y-e))/(2*e)
    ok = (h > 4.5) & (sl < 1.15) & (rng.random(len(x)) < S.fbm(x, y, 1/170., 4)*1.8+.78-S.sstep(300, 520, h)) & (np.abs(o) > 46)
    for p in S.PYL: ok &= np.hypot(x-(S.cx(S.BY)+p), y-S.BY) > 15
    x, y, h = x[ok][:count], y[ok][:count], h[ok][:count]; print('trees', len(x), flush=True)
    sz = rng.gamma(9, 1/9., len(x))*14.5; a = rng.uniform(0, 6.283, len(x)); kind = rng.integers(0, 3, len(x))
    for t in range(3):
        q = kind == t; Xq, Yq, Hq, Sz, A = x[q], y[q], h[q]-.5, sz[q], a[q]
        v = np.stack([np.stack([Xq+np.cos(A+b)*Sz*.7071, Yq+np.sin(A+b)*Sz*.7071, Hq], -1) for b in (0, math.pi/2, math.pi, 1.5*math.pi)], 1).reshape(-1, 3)
        em = S.mesh_np(f'Forest {t+1}', v, np.arange(4*len(Xq)).reshape(-1, 4), smooth=False); tr = S.tree_mesh(f'Conifer {t+1}', m, t+11); tr.parent = em
        em.instance_type = 'FACES'; em.use_instance_faces_scale = True; em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
