"""F-16C Block 52 airframe (exterior only). Metres, nose +Y, right wing +X, up +Z, wing plane z=0.
Shapes measured from the public-domain USAF three-view (tables BODY/SHELF/CAN), then corrected station by station against a
long-lens side photo of a single-seat Block 52 and the published lengths (15.03 m over the probe, 14.52 m without it).
Tables stay in "table space"; warp() turns them into aircraft space, where pilot, seat and cockpit live. Original geometry and original painted maps.
  python airframe.py            -> builds 'F-16C Block 52 airframe.blend'
  import airframe; airframe.build(scheme=0.)   1 = green/grey/sand camouflage, 0 = two-tone grey
"""
import os as _os; ROOT_ = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))), 'film')
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector, Matrix
from scipy.interpolate import PchipInterpolator as PC
HERE = os.path.dirname(os.path.abspath(__file__)); TX = HERE+'/tex/'
sys.path.insert(0, HERE); sys.path.append(os.path.dirname(HERE)); import wing_bend
rad, pi = math.radians, math.pi
RNG = np.random.default_rng(16)
ROOT = None; NTRI = {}

# =============================================================================================== table space -> aircraft space
KY, DY = 1.02687, -.2752                                    # true length; and the cockpit sits where the real one does under the glass
def warp(V, name=''):
    V = np.array(V, float); one = V.ndim == 1; V = np.atleast_2d(V)
    if name.startswith(('Wing', 'Leading', 'Static')): a = np.abs(V[:, 0]); V[:, 0] = np.sign(V[:, 0])*np.where(a > 3.7, 3.7+(a-3.7)*.9155, a)
    if not name.startswith(('Nozzle', 'Augm', 'Burner', 'Shock', 'Tip')):   # rear glass ends 15 cm sooner; spine fairing follows
        y = V[:, 1]; b = np.where(y > .85, np.clip((2.0-y)/1.15, 0, 1), np.clip((y+.75)/1.6, 0, 1)); b = b*b*(3-2*b); e = np.clip((V[:, 2]-.50)/.28, 0, 1)*np.clip((.66-np.abs(V[:, 0]))/.18, 0, 1); V[:, 1] = y+.150*b*e*e*(3-2*e)
    if name.startswith('Tip rail'):                         # rigid parts are moved, not stretched
        V[:, 0] -= np.sign(V[:, 0])*.09; V[:, 1] += -2.52*(KY-1)+DY
    else: V[:, 1] = V[:, 1]*KY+DY
    return V[0] if one else V

# =============================================================================================== mesh helpers
def mk(name, V, F, mats, col, fm=None, smooth=True, sharp=34, wear=None, rnd=None, frame=None, flip=None, merge=0.):
    """V in aircraft space. Rest position/normal go into attributes P0/N0 so paint stays put when a surface moves.
    frame = (origin, x-axis, z-axis hint) for hinged parts: object origin on the hinge, local X along it."""
    V = np.asarray(V, np.float64); mats = mats if isinstance(mats, (list, tuple)) else [mats]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], [tuple(int(i) for i in f) for f in F])
    for m in mats: me.materials.append(m)
    if fm is not None: me.polygons.foreach_set('material_index', np.asarray(fm, np.int32))
    if wear is not None:
        a = me.attributes.new('wear', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(wear, np.float32))
    if rnd is not None:
        a = me.attributes.new('rnd', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(rnd, np.float32))
    bm = bmesh.new(); bm.from_mesh(me)
    if merge: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if flip is None:                                       # open strips: make them face away from the part's own axis
        pass
    elif flip: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    n = len(me.vertices)
    if smooth: me.shade_smooth()
    if smooth and sharp: me.set_sharp_from_angle(angle=rad(sharp))
    P = np.empty(n*3, np.float32); me.vertices.foreach_get('co', P); N = np.empty(n*3, np.float32); me.vertices.foreach_get('normal', N)
    for k, d in (('P0', P), ('N0', N)): me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', d)
    if wear is None: me.attributes.new('wear', 'FLOAT', 'POINT')
    me.vertices.foreach_set('co', warp(P.reshape(-1, 3), name).astype(np.float32).ravel()); me.update()
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    if frame:
        c, x, z = (Vector(q) for q in frame); q = Vector(warp(c+x.normalized()*.5, name)); c = Vector(warp(c, name)); x = q-c; x.normalize(); y = z.cross(x).normalized(); z = x.cross(y).normalized()
        M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = c; me.transform(M.inverted()); o.rotation_mode = 'XYZ'; o.matrix_world = M
    o.parent = ROOT; return o
def grid(rings, closed=True, cap0=False, cap1=False, drop=None):
    """list of equal-length rings -> V, F"""
    R = [np.asarray(r, float) for r in rings]; n = len(R[0]); V = np.concatenate(R); F = []
    for i in range(len(R)-1):
        for j in range(n if closed else n-1):
            if drop and drop(i, j): continue
            k = (j+1) % n; F.append((i*n+j, i*n+k, (i+1)*n+k, (i+1)*n+j))
    if cap0: F.append(tuple(range(n))[::-1])
    if cap1: F.append(tuple(range((len(R)-1)*n, len(R)*n)))
    return V, F
def join(parts):
    V, F, M, k = [], [], [], 0
    for i, p in enumerate(parts):
        v, f = p[0], p[1]; m = p[2] if len(p) > 2 else 0
        V.append(np.asarray(v, float).reshape(-1, 3)); F += [tuple(q+k for q in g) for g in f]; M += [m]*len(f) if np.isscalar(m) else list(m); k += len(V[-1])
    return np.concatenate(V), F, M
def sup(y, w, up, dn, z, e, cx=0., m=32):
    a = np.linspace(0, 2*pi, m, endpoint=False); c, s = np.cos(a), np.sin(a)
    return np.c_[cx+np.sign(c)*np.abs(c)**(2/e)*w, np.full(m, y, float), z+np.sign(s)*np.abs(s)**(2/e)*np.where(s > 0, up, dn)]
def boxv(c, s, R=None):
    v = np.array([(a*s[0]/2, b*s[1]/2, d*s[2]/2) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)])
    if R is not None: v = v @ np.array(R).T
    return v+np.array(c), [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def tubev(pts, r, m=10, cap=True):
    p = np.asarray(pts, float); r = np.broadcast_to(np.asarray(r, float), len(p)); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t[0], (0, 0, 1.)); u = np.cross(t[0], (1., 0, 0)) if np.linalg.norm(u) < .1 else u; u /= np.linalg.norm(u); R = []; a = np.linspace(0, 2*pi, m, endpoint=False)
    for i in range(len(p)):
        u = u-t[i]*(u@t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); R.append(p[i]+r[i]*(np.cos(a)[:, None]*u+np.sin(a)[:, None]*w))
    return grid(R, True, cap, cap)
def ellv(c, r, m=24, k=12, half=None):
    a = np.linspace(0, pi, k+1); b = np.linspace(0, 2*pi, m, endpoint=False)
    return grid([np.c_[c[0]+r[0]*np.sin(q)*np.cos(b), np.full(m, c[1]+r[1]*np.cos(q)), c[2]+r[2]*np.sin(q)*np.sin(b)] for q in a])

# =============================================================================================== section tables
def tab(rows):
    a = np.array(sorted(rows), float); f = PC(a[:, 0], a[:, 1:]); lo, hi = a[0, 0], a[-1, 0]; return lambda y: f(np.clip(y, lo, hi))
BODY = tab([(6.52,.012,-.240,-.228,-.252,2),(6.45,.045,-.238,-.203,-.274,2),(6.3,.095,-.225,-.146,-.303,2),(6.,.195,-.185,-.010,-.352,2),(5.5,.335,-.120,.152,-.378,2.),(4.71,.500,-.05,.354,-.366,2.1),(4.15,.555,-.01,.498,-.336,2.2),(3.6,.582,.01,.525,-.312,2.25),(2.9,.602,.02,.535,-.290,2.28),(2.4,.614,.02,.560,-.280,2.3),(1.9,.622,.02,.665,-.280,2.15),(1.4,.625,.02,.80,-.290,2.),(.9,.625,.01,.875,-.31,1.95),(.5,.625,0,.815,-.33,1.95),(0,.64,0,.757,-.37,2.),(-.9,.68,0,.70,-.5,2.1),(-2.25,.72,0,.69,-.6,2.2),(-4.5,.722,0,.68,-.66,2.15),(-5.6,.672,.022,.682,-.640,2.02),(-6.12,.622,.030,.652,-.592,2.)])
SHELF = tab([(6.6,.02,.01,2),(4.3,.30,.02,2),(3.95,.52,.03,2),(3.8,.615,.035,1.8),(3.56,.70,.05,1.7),(2.6,.865,.075,1.6),(1.59,1.05,.10,1.6),(.8,1.28,.115,1.9),(.3,1.41,.12,2.4),(-.08,1.47,.125,3.),(-2.80,1.47,.12,4.),(-2.98,1.14,.12,4.5),(-5.9,1.14,.105,5.),(-6.12,1.13,.10,5.)])
CAN = tab([(4.12,.055,.485,.520),(4.0,.195,.488,.592),(3.8,.292,.492,.725),(3.6,.347,.497,.862),(3.2,.405,.512,1.045),(2.8,.429,.532,1.115),(2.45,.433,.560,1.133),(2.,.427,.640,1.108),(1.5,.395,.730,1.018),(1.1,.330,.785,.930),(.82,.24,.836,.888)])
ZG = PC([.82,.95,1.27,1.73,2.0,2.14,2.33,2.53,2.72,2.92,3.31,3.7,3.95,4.12], [.864,.861,.833,.795,.745,.712,.680,.646,.614,.590,.553,.535,.531,.508])   # lower edge of the clear part
BAND = PC([.82,1.2,2.,2.72,3.3,3.8,4.0,4.12], [.022,.028,.030,.026,.026,.026,.018,.008])                                                       # black seal strip above it
#            y      w     zw    ztop  dip   zbot   n    corner          small-mouth intake and lower trunk
Y0, YS = 2.62, 1.15                                      # upper lip, start of the shoulders behind the diverter
TRK = tab([(2.62,.630,-.525,-.335,.026,-.862,2.0,.29),(2.2,.652,-.535,-.333,.024,-.895,2.04,.28),(1.7,.685,-.540,-.330,.018,-.925,2.15,.25),(1.15,.715,-.535,-.325,.008,-.945,2.3,.22),
           (.6,.738,-.50,-.27,0,-.95,2.42,.2),(-.2,.768,-.44,-.11,0,-.945,2.5,.2),(-1.2,.788,-.36,.10,0,-.922,2.5,.2),(-2.2,.79,-.28,.10,0,-.89,2.42,.2),(-3.4,.775,-.15,.10,0,-.825,2.25,.2),(-4.8,.728,-.03,.10,0,-.742,2.08,.2),(-6.12,.622,.03,.10,0,-.602,2.0,.2)])
DUCT = tab([(2.62,.605,-.525,-.360,.026,-.838,2.0,.29),(2.2,.600,-.535,-.392,.026,-.855,2.0,.33),(1.7,.575,-.550,-.415,.020,-.862,2.05,.45),(1.0,.52,-.52,-.34,0,-.835,2.0,.75),(.2,.475,-.39,-.07,0,-.76,2.,1.),(-.8,.45,-.16,.26,0,-.60,2.,1.),(-1.9,.44,0,.44,0,-.44,2.,1.)])
SHB = tab([(1.15,.600),(.6,.655),(-.2,.75),(-1.2,.78)])   # half width of the shoulder block over the trunk corner
RAKE = PC([0,.012,.03,.055,.09,.14,.20,.30,.42,.54,.8], [0,-.060,-.115,-.158,-.193,-.225,-.243,-.250,-.246,-.243,-.243])   # splitter plate ahead, then an upright lip
NL, NC, NF = 30, 11, 13
def section(T, y):
    """closed ring of a trunk-like section, starting at bottom centre and going round by the right side; y scalar or one per point"""
    n = NL+NC+NF; y = np.broadcast_to(np.asarray(y, float), (2*n,)); t = T(y); w, zw, zt, dip, zb, nb, rc = t.T[:7]; X = np.zeros(2*n); Z = np.zeros(2*n)
    for sgn, idx in ((1, np.arange(n)), (-1, (2*n-np.arange(n)) % (2*n))):
        a = np.linspace(-pi/2, 0, NL, endpoint=False); i = idx[:NL]; X[i] = w[i]*np.abs(np.cos(a))**(2/nb[i]); X[i[0]] = 0; Z[i] = zw[i]-(zw[i]-zb[i])*np.abs(np.sin(a))**(2/nb[i])
        a = np.linspace(0, pi/2, NC, endpoint=False); i = idx[NL:NL+NC]; X[i] = w[i]*(1-rc[i]+rc[i]*np.cos(a)); Z[i] = zw[i]+(zt[i]-zw[i])*np.sin(a)
        q = np.linspace(1, 0, NF, endpoint=False); i = idx[NL+NC:]; X[i] = w[i]*(1-rc[i])*q; Z[i] = zt[i]-dip[i]*np.cos(q*pi/2)**2
        if sgn < 0: X[idx] *= -1
    m = n; X[m] = 0; Z[m] = (zt-dip)[m]; return X, Z
def lipy():
    y = np.full(2*(NL+NC+NF), Y0-.1)
    for _ in range(8):
        X, Z = section(TRK, y); zt = TRK(y)[:, 2]; j = np.arange(len(y)); flat = (j >= NL+NC) & (j <= len(y)-(NL+NC)); y = Y0+np.where(flat, 0, RAKE(np.clip(zt-Z, 0, .8)))
    return y

# =============================================================================================== fuselage skin
NB, NS, NT = 78, 34, 14                                  # points per side: below strake, strake to canopy sill, over the top
def sill(y):
    yy = min(max(y, .82), 4.12); w, zs, zt = CAN(yy); return float(w), float(zs), float(zt)
KF = PC([-1.4, -.6, 0, .5, .82], [0, .11, .29, .62, 1.])    # how far the canopy fairing reaches back along the spine
def ztop(y):
    wb, zc, zt, zb, nb = BODY(y); w, zs, ct = sill(y); full = zc+(zs-zc)/(1-min(w/wb, .97)**nb)**(1/nb)
    a = np.interp(y, [.82, 1.15, 1.5], [0, .75, 1.]); peak = a*full+(1-a)*.897; k = float(KF(max(y, -1.4))) if y < .82 else np.interp(y, [4.12, 4.45], [1, 0])**1.5; zt2 = zt*(1-k)+peak*k; n2 = nb
    if -1.4 < y < 1.5:                                       # rear glass: squarer top so the skin still passes through the sill
        lo, hi = 1.6, 6.; zq = zt2 if y >= .82 else peak; g = lambda n: zc+(zq-zc)*(1-(w/wb)**n)**(1/n)-zs
        for _ in range(30):
            m = (lo+hi)/2; lo, hi = (m, hi) if g(m) < 0 else (lo, m)
        n2 = nb*(1-k)+lo*k
    return float(zt2), float(n2)
def zorg(y): return float(np.interp(y, [2.5, 4.0, 5.5, 6.52], [0, -.01, -.10, -.155]))
def angles(y):
    zo = zorg(y); w, zs, _ = sill(y); ts = math.atan2(zs-zo, w); ts = min(ts, rad(84)); 
    if y > 4.12: ts = np.interp(y, [4.12, 4.9], [ts, rad(62)])
    if y < .82: ts = np.interp(y, [-.2, .82], [rad(62), ts])
    a = -pi/2*np.linspace(1, 0, NB, endpoint=False)**1.45; b = ts*np.linspace(0, 1, NS, endpoint=False)**1.45; c = np.linspace(ts, pi/2, NT+1); return np.r_[a, b, c], ts
def cast(f, c, s):
    a, b = np.zeros_like(c), np.full_like(c, 3.)
    for _ in range(36): h = (a+b)/2; i = f(h*c, h*s); a = np.where(i, h, a); b = np.where(i, b, h)
    return a
def half(y, trunk=False):
    wb, zc, zt, zb, nb = BODY(y); zt, nu = ztop(y); xe, t, ex = SHELF(y); zo = zorg(y); th, ts = angles(y); c, s = np.cos(th), np.sin(th); c[0] = c[-1] = 0; p = float(np.interp(y, [1.2, 2.4], [4.6, 6.5]))
    def fb(x, z):
        z = z+zo; up = z > zc; n = np.where(up, nu, nb); return (np.abs(x)/wb)**n+np.where(up, np.abs((z-zc)/(zt-zc)), np.abs((z-zc)/(zc-zb)))**n < 1
    r1 = cast(fb, c, s); r2 = cast(lambda x, z: (np.abs(z) < t*np.clip(1-(x/xe)**ex, 0, 1)**(.5 if ex > 2.2 else .9)+.004) & (x < xe), c, s)
    r = (r1**p+r2**p)**(1/p); r = np.minimum(r, np.maximum(np.maximum(r1, r2)*1.16, .001)); rb = r.copy()
    if trunk:
        w, zw, zk, _, zk2, nk, rc = TRK(y); ws = float(SHB(y)[0]); ph = float(np.interp(y, [.3, .9, 1.15], [9., 14., 22.])); e = float(np.interp(y, [.55, 1.15], [.06, .016]))
        def fa(x, z):
            lo = np.abs(x/w)**nk+np.abs((z-zw)/(zw-zk2))**nk < 1; q = np.clip((z-zw)/(zk-zw), 0, 1); hi = (x < w*(1-rc)) | ((z < zk) & (x < w*(1-rc)+w*rc*np.sqrt(1-q*q))); return np.where(z < zw, lo, hi & (z < .02))
        fs = lambda x, z: np.where(z < zw, np.abs(x/ws)**4+np.abs((z-zw)/.12)**4 < 1, (x < ws) & (z < .02))
        ra, rs = cast(fa, c, s), cast(fs, c, s); r3 = .5*(ra+rs+np.sqrt((ra-rs)**2+e*e))-e*e/(4*np.abs(ra-rs)+2*e)*.5; r = (r**ph+r3**ph)**(1/ph)
    return r*c, zo+r*s, rb*c, zo+rb*s, ts, (r, rb, c, s, zo)
def deck(y, X, Z):
    """inside the canopy sill the skin becomes a flat deck just under the glass"""
    w, zs, _ = sill(y); k = NB+NS; q = np.linspace(1, 0, NT+1)
    X[k:] = w*q; Z[k:] = zs-.004-.012*np.clip((1-q)*8, 0, 1); return X, Z
def body_ring(y, trunk=False):
    X, Z = half(y, trunk)[:2]
    if .82 <= y <= 4.12: X, Z = deck(y, X.copy(), Z.copy())
    return np.r_[np.c_[X, np.full(len(X), y), Z], np.c_[-X[1:-1], np.full(len(X)-2, y), Z[1:-1]][::-1]]
def surf(y, x=None, z=None, up=True, trunk=None):
    """height of the skin at x (up or down side), or half width at height z"""
    X, Z = half(y, (y <= YS) if trunk is None else trunk)[:2]; k = NB
    if z is None: i = np.arange(k, len(X)) if up else np.arange(0, k); o = np.argsort(X[i]); return float(np.interp(abs(x), X[i][o], Z[i][o]))
    i = np.argsort(Z); return float(np.interp(z, Z[i], X[i]))
COCK = (1.535, 3.985)
def fuselage(C, M):
    a = np.unique(np.r_[np.linspace(6.52, 5.6, 24), np.linspace(5.6, 4.2, 26), np.linspace(4.2, 3.9, 14), np.linspace(3.9, YS, 90), 4.12, COCK])[::-1]; b = np.unique(np.r_[np.linspace(YS, .78, 16), COCK[0]*0+.82, np.linspace(.78, -2.7, 78), np.linspace(-2.7, -3.05, 14), np.linspace(-3.05, -6.12, 62)])[::-1]
    R = [body_ring(y) for y in a]+[body_ring(y, True) for y in b]; ys = np.r_[a, b]; n = len(R[0]); h = NB+NS+NT; na = len(a); V = np.concatenate(R); F, fm = [], []; gun = []
    for i in range(len(R)-1):
        ym = (ys[i]+ys[i+1])/2
        for j in range(n):
            jj = j if j < h else n-1-j; top = jj >= NB+NS
            if i == na-1: continue
            if top and COCK[0] < ym < COCK[1]: continue
            q = (i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j)
            if j > h and 1.58 < ym < 2.16:                      # left strake root: fine mesh so the gun trough can be sunk into it
                zm = V[list(q), 2].mean()
                if .095 < zm < .285 and V[list(q), 0].mean() < -.45: gun.append(q); continue
            F.append((i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j)); fm.append(1 if top and .82 < ym < 4.12 else 0)
    F.append(tuple(range(n))); fm.append(0); sub = 9; k = len(V); GV = []
    for q in gun:
        a0, a1, a2, a3 = V[list(q)]; s, t = np.meshgrid(np.linspace(0, 1, sub+1), np.linspace(0, 1, sub+1), indexing='ij'); s, t = s.ravel()[:, None], t.ravel()[:, None]; p = (a0*(1-s)+a1*s)*(1-t)+(a3*(1-s)+a2*s)*t
        nn = np.cross(a1-a0, a3-a0); nn /= np.linalg.norm(nn); nn = nn if nn[0] > 0 else -nn; u = np.clip((2.105-p[:, 1])/.47, 0, 1); hw = .043*np.clip(np.sin(pi*np.minimum(1, u*1.02)**.72), 0, 1)**.62; e = np.clip((hw-np.abs(p[:, 2]-.190))/.005, 0, 1)*(p[:, 1] < 2.105)*(p[:, 1] > 1.64); dep = (.012+.085*np.clip(u*1.5, 0, 1)**1.2)*e; GV.append(p+nn*dep[:, None])
        m0 = [max(e[c] for c in (i*(sub+1)+j, i*(sub+1)+j+1, (i+1)*(sub+1)+j+1, (i+1)*(sub+1)+j)) for i in range(sub) for j in range(sub)]; kk = k+(len(GV)-1)*(sub+1)**2
        F += [(kk+i*(sub+1)+j, kk+i*(sub+1)+j+1, kk+(i+1)*(sub+1)+j+1, kk+(i+1)*(sub+1)+j) for i in range(sub) for j in range(sub)]; fm += [3 if x > .5 else 0 for x in m0]
    if GV: V = np.r_[V, np.concatenate(GV)]
    # rear face: ring to the engine bay opening
    c = R[-1]; k0 = (len(R)-1)*n; ang = np.arctan2(c[:, 2]-.030, c[:, 0]); inner = np.c_[.570*np.cos(ang), np.full(n, -6.12), .030+.570*np.sin(ang)]; inner2 = inner*[1, 1, 1]+[0, .25, 0]; k = len(V); V = np.r_[V, inner, inner2]
    for j in range(n): F.append((k0+j, k0+(j+1) % n, k+(j+1) % n, k+j)); fm.append(2); F.append((k+j, k+(j+1) % n, k+n+(j+1) % n, k+n+j)); fm.append(2)
    # forward faces of the shoulders behind the boundary-layer diverter
    X, Z, Xb, Zb, ts, (r, rb, cc, ss, zo) = half(YS, True); zp = float(TRK(YS)[2])-.012; ro = np.where(ss < -1e-6, np.minimum(r, (zp-zo)/np.minimum(ss, -1e-6)), rb); ro = np.maximum(ro, rb); W0 = []; k = len(V)
    for sg in (1, -1):
        q = NB+1; p0 = np.c_[sg*rb[:q]*cc[:q], np.full(q, YS), zo+rb[:q]*ss[:q]]; p1 = np.c_[sg*ro[:q]*cc[:q], np.full(q, YS), zo+ro[:q]*ss[:q]]; k = len(V); V = np.r_[V, p0, p1]
        for j in range(q-1):
            if ro[j]-rb[j] > 1e-3 or ro[j+1]-rb[j+1] > 1e-3: F.append((k+j, k+j+1, k+q+j+1, k+q+j)); fm.append(0)
    wear = np.clip((np.abs(V[:, 0])-(SHELF(V[:, 1])[:, 0]-.012))/.012, 0, 1)*(V[:, 1] > -.1)*(V[:, 1] < 3.3)*.60
    mk('Fuselage', V, F, [M['paint'], M['black'], M['dark'], M['trough']], C, fm, sharp=32, wear=wear, merge=2e-5)

def intake(C, M):
    yl = lipy(); X0, Z0 = section(TRK, yl); n = len(yl); T = .018
    # inward normals of the lip curve in its own plane
    dx, dz = np.roll(X0, -1)-np.roll(X0, 1), np.roll(Z0, -1)-np.roll(Z0, 1); q = np.hypot(dx, dz); nx, nz = -dz/q, dx/q
    rings, wear = [], []
    ss = np.r_[1-np.linspace(0, 1, 46)[:-1]**1.0]; ss = ss**1.25
    for s in ss:                                            # outer skin from the shoulders forward to the lip
        y = (yl-.030)+(YS-(yl-.030))*s; X, Z = section(TRK, y); 
        rings.append(np.c_[X, y, Z]); wear.append(np.full(n, 0.))
    so = len(rings)
    for a in np.linspace(0, pi, 13):                        # sharp but rounded lip
        d = T/2*(1-math.cos(a)); y = yl-.030+.030*math.sin(a)**.8; rings.append(np.c_[X0+nx*d, y, Z0+nz*d]); wear.append(np.full(n, 1.35))
    wear[so-1][:] = .25; li = len(rings)
    base = rings[-1].copy(); base[:, 1] = yl-.03
    for s in np.linspace(0, 1, 64)[1:]**1.12:               # duct, sweeping up to the fan
        y = (yl-.030)+(-1.9-(yl-.030))*s; X, Z = section(DUCT, y); d = np.c_[X, y, Z]; k = np.clip((yl-.03-y)/.30, 0, 1)[:, None]; k = k*k*(3-2*k); b = base.copy(); b[:, 1] = y; b[:, 2] += 0
        rings.append(b*(1-k)+d*k); wear.append(np.zeros(n))
    V, F = grid(rings); fi = np.arange(len(rings)-1).repeat(n); fm = np.where(fi < li-1, 0, 1)
    mk('Intake', V, F, [M['paint'], M['duct']], C, fm, sharp=40, wear=np.concatenate(wear))
    # diverter wedge between the intake plate and the belly
    parts = []
    for sg in (-1, 1):
        R = []
        for t in np.linspace(0, 1, 26):
            y = 2.34-(2.34-1.20)*t; x = .455*t**.80; zl = float(TRK(y)[2]-TRK(y)[3]*math.cos(min(x/.5, 1)*pi/2)**2)-.012; zh = surf(y, x=x, up=False, trunk=False)+.03; R.append(np.array([(sg*x, y, zl+(zh-zl)*q) for q in np.linspace(0, 1, 6)]))
        parts.append(grid(R, False)+(0,))
        b = [(sg*.458, 1.205, -.35), (sg*.458, 1.205, -.16), (sg*.500, YS+.004, -.16), (sg*.500, YS+.004, -.35)]; parts.append((b, [(0, 1, 2, 3)], 1))
        parts.append(boxv((sg*.046, 2.44, -.325), (.012, .10, .085))+(0,))
    V, F, fm = join(parts); mk('Boundary layer diverter', V, F, [M['divert'], M['dark']], C, fm, sharp=30)
    # strut inside the duct
    R = []
    for t in np.linspace(0, 1, 10):
        y0 = 2.02-.23*t; z = -.872+.465*t; c = .15; pr = np.array([(0, 0), (.45, .06), (.8, .2), (1., .5), (.9, .8), (.0, 1.)]); up = [(a*.0115, y0-b*c, z) for a, b in pr]; R.append(np.array(up+[(-x, y, q) for x, y, q in up[1:-1][::-1]]))
    V, F = grid(R, True); mk('Intake strut', V, F, M['strut'], C, sharp=50)
    # fan face and spinner
    a = np.linspace(0, 2*pi, 48, endpoint=False); cone = grid([np.c_[r*np.cos(a), np.full(48, -1.88+h), r*np.sin(a)] for r, h in ((.448, -.02), (.40, -.03), (.15, 0), (.13, .10), (.07, .17), (.001, .20))]); parts = [cone+(0,)]
    for i in range(38):
        t = 2*pi*i/38; c, s = math.cos(t), math.sin(t); Rm = np.array([(c, 0, -s), (0, 1, 0), (s, 0, c)]); v = np.array([(r, .02+w*d, w*(.024+.012*(r-.14)/.3)*(1 if d else 1)) for r in (.14, .29, .435) for w, d in ((-1, .035), (1, -.035))])
        v = np.array([(r, .015+w*(.03-.012*k), w*(.010+.013*k)) for k, r in ((0, .14), (.5, .29), (1, .438)) for w in (-1, 1)]); parts.append((v @ Rm.T+[0, -1.90, 0], [(0, 1, 3, 2), (2, 3, 5, 4)], 1))
    V, F, fm = join(parts); mk('Fan face', V, F, [M['dark'], M['fan']], C, fm, sharp=30)

# =============================================================================================== canopy
def can_ring(y, m=48, k=1., dz=0.):
    w, zs, zt = CAN(y); a = np.linspace(0, pi, m); c, s = np.cos(a), np.sin(a)
    return np.c_[k*w*np.sign(c)*np.abs(c)**(2/2.15), np.full(m, y), zs-.012+dz+(k*(zt-zs)+.012)*s**(2/2.15)]
def ang_z(y, z):
    """angle on the canopy section at height z"""
    w, zs, zt = CAN(y); return math.asin(min(1., max(0., (z-zs+.012)/(zt-zs+.012)))**(2.15/2))
def cpt(y, a, k=0.):
    """point on the canopy skin at station y and section angle a, pushed out by k metres"""
    w, zs, zt = CAN(y); c, s = math.cos(a), math.sin(a); r = 2/2.15; x, z = w*math.copysign(abs(c)**r, c), zs-.012+(zt-zs+.012)*max(s, 0)**r
    if k: n = np.array((c*abs(c)**(1-r)/w if abs(c) > 1e-6 else 0., max(s, 1e-6)**(2-r)/(zt-zs+.012))); n /= np.linalg.norm(n); x += k*n[0]; z += k*n[1]
    return x, y, z
# The single-seater has no windscreen arch. Its only frame is the back edge of the bubble, behind the seat, where it meets
# the small fixed rear glass: black riveted edge, painted strip, black riveted edge. Stations of its front face by height:
FR = lambda z: 2.148-(z-.72)*.430
B1, B2, B3 = .078, .131, .171                               # where each of the three strips ends, measured aft
def canopy(C, A, M):
    m = 61; qs = np.linspace(0, 1, m)
    def sheet(name, ya, yb, lo, k, mat, n, a_hi=None, extra=None):
        """skin between two slanted ends and above a lower edge; ya/yb take a height, lo a station"""
        R = []
        for t in np.linspace(0, 1, n):
            row = []
            for q in qs:
                y = 3.; 
                for _ in range(14): a0 = ang_z(y, lo(y)); a = a0+(pi-2*a0)*q; z = cpt(y, a)[2]; y = y*.35+.65*min(4.118, max(.84, ya(z)+(yb(z)-ya(z))*t))
                row.append(cpt(y, a, k))
            R.append(np.array(row))
        V, F = grid(R, False); return mk(name, V, F, mat, C, sharp=0) if name else (V, F)
    top = lambda y: float(ZG(y)+BAND(y)); one = lambda v: (lambda z: v)
    sheet('Canopy glass', one(4.118), lambda z: FR(z)+.004, lambda y: top(y)-.006, 0., M['glass'], 64)
    sheet('Rear glass', lambda z: FR(z)-B3+.004, one(.84), lambda y: top(y)-.006, 0., M['glass'], 30)
    # the frame behind the seat
    lo = lambda y: float(ZG(y))-.004; parts = []
    st = lambda d0, d1, k, n=3: sheet(None, lambda z: FR(z)-d0, lambda z: FR(z)-d1, lo, k, None, n)
    def strip(d0, d1, k, mi):
        R = [st(d, d+1e-5, kk, 2)[0][:m] for d, kk in ((d0, -.006), (d0+.002, k), ((d0+d1)/2, k), (d1-.002, k), (d1, -.006))]; parts.append(grid(R, False)+(mi,))
    strip(-.004, B1, .0045, 0); strip(B1, B2, .0090, 3); strip(B2, B3+.004, .0045, 0)
    R = [st(d, d+1e-5, kk, 2)[0][:m] for d, kk in ((.004, -.004), (.010, -.034), (.060, -.036), (.070, -.012), (.074, -.004))]; parts.append(grid(R, False)+(0,))       # stiffener on the inside
    for d in (.022, .058, .150):
        for q in np.linspace(.03, .97, 40):
            y = 2.; 
            for _ in range(14): a0 = ang_z(y, lo(y)); a = a0+(pi-2*a0)*q; y = y*.35+.65*(FR(cpt(y, a)[2])-d)
            v, f = ellv(cpt(y, a, .0050), (.0030, .0030, .0030), 6, 4); parts.append((v, f, 2))
    V, F, fm = join(parts); mk('Canopy aft frame', V, F, [M['frame'], M['seal'], M['bolt'], M['paint']], C, fm, sharp=35)
    # painted skirt from the cockpit sill up to the glass, black seal strip along its top, dark bolted rail on the inside
    parts = []; ys = np.r_[np.linspace(.845, 4.0, 110), np.linspace(4.01, 4.112, 14)]
    for sg in (-1, 1):
        def run(prof): return [np.array([(sg*max(p[0], .002), p[1], p[2]) for p in prof(y)]) for y in ys]
        def side(y, z, k): return cpt(y, min(ang_z(y, z), pi/2-.02), k)
        zb = lambda y: float(CAN(y)[1])-.012
        parts.append(grid(run(lambda y: [side(y, zb(y)-.0+(float(ZG(y))-zb(y))*t, .0035 if 0 < t < 1 else .001) for t in (0, .05, .3, .6, .95, 1)]), False)+(3,))
        parts.append(grid(run(lambda y: [side(y, float(ZG(y))+float(BAND(y))*t, k) for t, k in ((-.05, .001), (0, .0055), (.5, .0060), (.95, .0055), (1.05, 0))]), False)+(0,))
        ki = lambda y, d: -min(d, .45*float(CAN(y)[0]))
        parts.append(grid(run(lambda y: [side(y, top(y)+.004, ki(y, .001)), side(y, top(y)+.002, ki(y, .010)), side(y, top(y)-.010, ki(y, .022)), side(y, float(ZG(y))-.02, ki(y, .026)), side(y, zb(y)+.012, ki(y, .030)), side(y, zb(y), ki(y, .010))]), False)+(0,))
        for y in np.linspace(.95, 4.0, 74):
            if FR(.78)-B3-.02 < y < FR(.70)+.02: continue
            v, f = ellv(side(y, float(ZG(y))+float(BAND(y))*.5, .006), (.0022, .0040, .0040), 6, 4); parts.append((v, f, 2))
            if y > 2.2: v, f = ellv(side(y, float(ZG(y))-.004, ki(y, .0265)), (.0045, .0060, .0060), 8, 4); parts.append((v, f, 4))
    a = np.linspace(-.12, pi+.12, 17); w0 = float(CAN(4.106)[0]); parts.append(tubev(np.c_[(w0+.012)*np.cos(a), 4.104+.030*np.sin(a), np.full(17, .497)+.004*np.sin(a)], .0165, 10)+(0,))
    # rear end of the fixed glass
    r = np.array([cpt(.845, q) for q in np.linspace(0, pi, m)]); g = r*[1, 1, 1]; R = [g*[1.03, 1, 1]+[0, .024, .004], g*[1.045, 1, 1]+[0, .0, .009], g*[1.045, 1, 1]+[0, -.028, .001], g*[.9, 1, 1]+[0, -.030, -.03]]; parts.append(grid(R, False)+(0,))
    V, F, fm = join(parts); mk('Canopy skirt and seal', V, F, [M['frame'], M['seal'], M['bolt'], M['paint'], M['metal']], C, fm, sharp=35)

# =============================================================================================== wings and tails
def hth(s, th): s = np.clip(s, 0, 1); return th*(1.4845*np.sqrt(s)-.63*s-1.758*s*s+1.4215*s**3-.518*s**4)
def foil(x, le, te, th, yf, yb, kf, kb, n=16, z0=0., up=(0, 0, 1.)):
    """one chordwise cut of a lifting surface between yf and yb. kinds: le/te natural ends, x convex, c concave, f flat"""
    ch = le-te; q = np.linspace(0, 1, n); q = 1-np.cos(q*pi/2) if kf == 'le' else q; y = yf+(yb-yf)*q; h = hth((le-y)/ch, th*ch)+.0012; h[-1] = .0014 if kb == 'te' else h[-1]
    U = list(zip(y, h)); L = list(zip(y[::-1], -h[::-1])); arc = np.linspace(-pi/2, pi/2, 7)[1:-1]
    B = [] if kb in 'tef' and kb != 'c' else [(yb+(-1 if kb == 'x' else 1)*h[-1]*math.cos(a), -h[-1]*math.sin(a)) for a in arc]
    Fr = [] if kf in ('le', 'f') else [(yf+(1 if kf == 'x' else -1)*h[0]*math.cos(a), h[0]*math.sin(a)) for a in arc]
    P = U+B+L+Fr; u = np.array(up); b = np.array(x if hasattr(x, '__len__') else (x, 0, z0), float); return np.array([b+np.array((0, yy, 0))+u*hh for yy, hh in P]), len(U), np.array([yy for yy, hh in P])
WLE = lambda x: .228-.8171*(abs(x)-1.05)               # 40 degree sweep, 4.97 m centre chord
WTE = -3.75
HLE = lambda x: -.875+(abs(x)-1.47)*(-3.02+.875)/(4.68-1.47)
HFL = lambda x: -2.98+(abs(x)-1.143)*(-3.40+2.98)/(3.67-1.143)
def panel(name, C, m, stations, f, kinds, frame=None, sharp=40, capx=True, wearle=.9, wicks=(), wm=None):
    R, W = [], []
    for x in stations:
        c = f(x); r, nu, yy = foil(*c, *kinds); R.append(r); w = np.zeros(len(r)); 
        if kinds[0] == 'le': w = np.clip(1-(c[4]-yy)/.035, 0, 1)*wearle
        if kinds[1] == 'te': w = np.maximum(w, np.clip(1-(yy-c[5])/.02, 0, 1)*.35)
        W.append(w)
    V, F = grid(R, True, capx, capx); W = np.concatenate(W); fm = [0]*len(F)
    for w in wicks: v, f = tubev(w, .0031, 6); F = F+[tuple(i+len(V) for i in q) for q in f]; V = np.r_[V, v]; W = np.r_[W, np.zeros(len(v))]; fm += [1]*len(f)
    return mk(name, V, F, [m]+([wm] if wicks else []), C, fm, sharp=sharp, wear=W, frame=frame)
def wings(C, M):
    p = M['paint']; th = .040; lin = np.linspace
    for sg, S_ in ((1, 'R'), (-1, 'L')):
        X = lambda a: (sg*a, 0, 0)
        panel('Wing box '+S_, C, p, lin(1.05, 3.664, 16), lambda a: (X(a), WLE(a), WTE, th, HLE(a), HFL(a)+.006), ('x', 'c'))
        panel('Wing tip panel '+S_, C, p, lin(3.667, 4.72, 8), lambda a: (X(a), WLE(a), WTE, th, HLE(a), WTE), ('x', 'te'))
        xs = lin(1.475, 4.66, 20); e = (1.475, 4.66) if sg > 0 else (4.66, 1.475); a, b = (Vector((sg*q, HLE(q), 0)) for q in e)
        panel('Leading-edge flap '+S_, C, p, xs, lambda a: (X(a), WLE(a), WTE, th, WLE(a), HLE(a)+.005), ('le', 'c'), frame=(Vector((sg*1.475, HLE(1.475), 0)), b-a, (0, 0, 1)))
        e = (1.155, 3.663) if sg > 0 else (3.663, 1.155); a, b = (Vector((sg*q, HFL(q), 0)) for q in e)
        panel('Flaperon '+S_, C, p, lin(1.155, 3.663, 14), lambda a: (X(a), WLE(a), WTE, th, HFL(a), WTE), ('x', 'te'), frame=(Vector((sg*1.155, HFL(1.155), 0)), b-a, (0, 0, 1)))
        # horizontal tail, 10 degrees anhedral, turning on its spindle
        t = math.tan(rad(10)); zf = lambda a: -.045-(a-1.)*t; LE = lambda a: -4.62-.856*(a-.95); st = np.r_[lin(.955, 2.70, 14), 2.755, 2.785, 2.795]
        def fs(a):
            q = np.clip((a-2.70)/.095, 0, 1); le, te = LE(a)-.10*q**2, -7.12+.10*q**2; return ((sg*a, 0, zf(a)), le, te, (.046-.012*(a-.95)/1.84)*(1-.72*q**3), le, te)
        panel('Stabilator '+S_, C, p, st, fs, ('le', 'te', 20), wicks=[[(sg*a, -7.11, zf(a)), (sg*a, -7.24, zf(a))] for a in (2.05, 2.5)], wm=M['black'], frame=(Vector((sg*.955, -5.80, zf(.955))), Vector((1, 0, -sg*t)), (0, 0, 1)))
        V, F = tubev([(sg*.86, -5.80, zf(.86)), (sg*1.0, -5.80, zf(1.0))], .060, 20); mk('Tailplane spindle '+S_, V, F, M['metal'], C)
        # speed-brake petals behind the shelf
        for up, U_ in ((1, 'upper'), (-1, 'lower')):
            R = []
            for y, q, w in ((-6.124, 1., .204), (-6.35, .92, .204), (-6.62, .70, .203), (-6.86, .43, .200), (-7.02, .22, .196), (-7.06, .15, .188)):
                z0, z1 = .004, .004+.096*q; pr = [(-w, z0), (-w, z1*.80), (-w*.93, z1*.95), (-w*.8, z1), (w*.8, z1), (w*.95, z1*.93), (w, z1*.70), (w, z0)]; R.append(np.array([(sg*.935+sg*a, y, up*b) for a, b in pr]))
            V, F = grid(R, True, True, True); w = np.clip((-V[:, 1]-7.03)/.03, 0, 1)*.45; mk(f'Speed brake {U_} {S_}', V, F, p, C, sharp=30, wear=w, frame=((sg*.935, -6.128, up*.095), (1, 0, 0), (0, 0, 1)))
        # ventral fin
        a = rad(15); cu, un = np.array((sg*math.sin(a), 0, -math.cos(a))), (math.cos(a), 0, sg*math.sin(a)); o = np.array((sg*.575, 0, -.60)); R, W = [], []
        for h, y0, y1, tt in ((0, -3.36, -4.78, .024), (.10, -3.41, -4.78, .019), (.30, -3.52, -4.78, .017), (.60, -3.695, -4.78, .017), (.64, -3.75, -4.75, .008)):
            r, nu, yy = foil(o+cu*h, y0, y1, tt, y0, y1, 'le', 'te', 14, up=un); q = np.clip((y0-r[:, 1])/(y0-y1), 0, 1); r = r+cu*((h/.64*(.705-.225*q))-h)[:, None]; R.append(r); W.append(np.clip(1-(y0-yy)/.03, 0, 1)*.9)
        V, F = grid(R, True, False, True); mk('Ventral fin '+S_, V, F, p, C, wear=np.concatenate(W))
        parts = []
        for i in range(3): a = 3.75+i*.42; parts.append(tubev([(sg*a, -3.74, 0), (sg*a, -3.88, 0)], .0032, 6)+(0,))
        V, F, fm = join(parts); mk('Static wicks '+S_, V, F, M['black'], C)
    # fin, rudder, base
    LEz, TEz = (lambda z: -4.395-(z-1.235)*1.066), (lambda z: -6.724-(z-1.19)*.431); HR = lambda z: -5.62-(z-.67)*.6446; un = (1., 0, 0); th = .046
    panel('Fin', C, p, lin(1.0, 2.9995, 14), lambda z: ((0, 0, z), LEz(z), TEz(z), th, LEz(z), HR(z)+.006), ('le', 'c', 18, 0, un))
    panel('Fin tip', C, p, np.r_[lin(3.0, 3.20, 5), 3.225, 3.238], lambda z: ((0, 0, z), LEz(z)-(.10 if z > 3.23 else .03 if z > 3.21 else 0), TEz(z), th*(1 if z < 3.21 else .75 if z < 3.23 else .3), LEz(z)-(.10 if z > 3.23 else .03 if z > 3.21 else 0), TEz(z)), ('le', 'te', 18, 0, un))
    a, b = Vector((0, HR(1.226), 1.226)), Vector((0, HR(2.996), 2.996)); panel('Rudder', C, p, lin(1.226, 2.996, 12), lambda z: ((0, 0, z), LEz(z), TEz(z), th, HR(z), TEz(z)), ('x', 'te', 12, 0, un), wicks=[[(0, TEz(z)+.01, z), (0, TEz(z)-.12, z-.015)] for z in (1.75, 2.25, 2.72)], wm=M['black'], frame=(a, b-a, (1, 0, 0)))
    R = []
    for y, w, zt, zb, e in ((-2.15, .008, .705, .5, 2.4), (-2.45, .024, .755, .5, 2.6), (-2.8, .042, .825, .5, 2.8), (-3.3, .064, .955, .5, 3), (-3.8, .084, 1.09, .5, 3), (-4.2, .098, 1.195, .5, 3), (-4.45, .106, 1.235, .5, 3.1), (-5.2, .118, 1.232, .5, 3.2), (-6.0, .118, 1.218, .55, 3.4), (-6.14, .118, 1.215, .69, 3.6), (-6.24, .116, 1.213, .715, 3.8), (-6.6, .108, 1.205, .73, 4), (-6.80, .100, 1.20, .74, 4), (-6.83, .090, 1.19, .755, 4)):
        R.append(sup(y, w, (zt-zb)/2, (zt-zb)/2, (zt+zb)/2, e, 0., 48))
    V, F = grid(R, True, True, True); V[:, 1] += .47*(1.205-V[:, 2]).clip(0)*np.clip((-6.24-V[:, 1])/.56, 0, 1); mk('Tail base', V, F, p, C, sharp=38)          # the end slants forward towards the bottom (photo of 92-3902)
    parts = [ellv((0, -6.745, 1.02), (.036, .055, .036), 16, 8)+(1,), ellv((0, -6.98, 3.262), (.030, .055, .030), 16, 8)+(1,)]
    R = [sup(y, w, h, h, z, 4.5, 0., 28) for y, w, h, z in ((-6.60, .010, .012, 3.225), (-6.66, .028, .035, 3.222), (-6.85, .040, .052, 3.212), (-7.55, .046, .062, 3.198), (-7.615, .046, .060, 3.196), (-7.62, .040, .054, 3.196))]; parts.append(grid(R, True, True, True)+(0,))
    parts.append(grid([sup(y, r, r, r, 2.77, 2, 0., 12) for y, r in ((-5.69, .001), (-5.76, .010), (-5.85, .013), (-6.10, .013), (-6.17, .006))])+(0,))
    for sg in (-1, 1): parts.append(ellv((sg*.105, -5.75, 1.0), (.050, .30, .052), 20, 14)+(0,)); parts.append(boxv((sg*.112, -4.78, 1.0), (.05, .10, .055))+(0,)); parts.append(boxv((sg*.1165, -4.728, 1.0), (.034, .006, .040))+(2,))
    V, F, fm = join(parts); mk('Tail fittings', V, F, [M['fair'], M['lens'], M['black']], C, fm)

# =============================================================================================== F100-PW-229 nozzle, open as in full afterburner
# s = metres aft of the fuselage end and r = radius, for an opening of 0.60 m radius; u = position round the nozzle in petals (15), 0 at a joint.
# Outlines, radii and the number of petals were measured from photos of open and half-open F100 nozzles with a fitted camera.
NK, NY, NZ, NP = .9867, -6.737, .030, 15
def nz(r, u, s): a = rad(90)+2*pi/NP*np.asarray(u, float); r, a, s = np.broadcast_arrays(np.asarray(r, float), a, np.asarray(s, float)); return np.c_[(NK*r*np.cos(a)).ravel(), ((NY-NK*s-DY)/KY).ravel(), (NZ+NK*r*np.sin(a)).ravel()]
PR = lambda s: np.interp(s, [.306, .984], [.5495, .4735])                   # outer petals
BR = lambda s: np.interp(s, [.88, 1.038], [.4695, .4655])                   # back of the divergent flaps
IR = lambda s: np.interp(s, [-2., .24, .30, .485, .500, .509, .518, 1.038], [.497, .497, .490, .421, .4145, .413, .4135, .4590])   # gas side
GLY = dict(N=[(0, 0, .17, 1), (.45, 0, .62, 1), 'N'], O=[(0, .1, .17, .9), (.45, .1, .62, .9), (.1, 0, .52, .15), (.1, .85, .52, 1)], P=[(0, 0, .17, 1), (.17, .85, .55, 1), (.17, .42, .55, .57), (.45, .5, .62, .92)], U=[(0, .1, .17, 1), (.45, .1, .62, 1), (.1, 0, .52, .15)],
    S=[(.05, 0, .55, .15), (.45, .08, .62, .5), (.08, .43, .54, .57), (0, .5, .17, .92), (.07, .85, .57, 1)], H=[(0, 0, .17, 1), (.45, 0, .62, 1), (.17, .43, .45, .57)], T=[(.225, 0, .395, .85), (0, .85, .62, 1)], E=[(0, 0, .17, 1), (.17, 0, .60, .15), (.17, .43, .52, .57), (.17, .85, .60, 1)])
def stencil(txt, f):
    """flat stencil letters; f maps x along the line and y up (both 0..1) to points"""
    V, F = [], []; n = len(txt)*.80-.18
    for i, c in enumerate(txt):
        for g in GLY.get(c, ()):
            q = np.array([(.10, 1.), (.0, .82), (.50, .0), (.62, .18)]) if g == 'N' else np.array([(g[0], g[1]), (g[2], g[1]), (g[2], g[3]), (g[0], g[3])]); F.append(tuple(len(V)+j for j in range(4))); V += f((q[:, 0]+.80*i)/n, q[:, 1]).tolist()
    return np.array(V), F
def nozzle(C, M):
    m = 240; U = np.linspace(0, NP, m, endpoint=False); ring = lambda r, s: nz(r, U, s); parts = []; R1 = np.random.default_rng(229)
    # painted end of the fuselage, then the heat-coloured shroud: four overlapping bands
    fy = lambda y, r: np.c_[r*np.cos(rad(90)+2*pi/NP*U), np.full(m, y), NZ+r*np.sin(rad(90)+2*pi/NP*U)]
    parts.append(grid([fy(-6.10, .600), fy(-6.121, .620), fy(-6.20, .6115), ring(.6040, -.012), ring(.6020, -.001), ring(.5960, 0.), ring(.588, -.03)])+(2,))
    parts.append(grid([ring(r, s) for s, r in ((-.030, .5900), (.0, .5905), (.030, .5870), (.084, .5790), (.0855, .5806), (.128, .5742), (.1295, .5728), (.150, .5700), (.198, .5635), (.1995, .5650), (.240, .5588), (.2415, .5574), (.262, .5545), (.267, .5540), (.2685, .5510), (.2700, .5440))])+(0,))
    parts.append(grid([ring(r, s) for s, r in ((.262, .5440), (.310, .5385), (.330, .5000))])+(3,))
    for i in range(NP):                                     # ring of small fingers, eight to a petal, a dark notch and a screw at every joint
        for j in range(8):
            u0, u1 = (j+.045)/8-1, (j+.955)/8-1; u1 = u1-.052 if j == 7 else u1; ww = np.linspace(u0, u1, 3)+i; r_ = R1.uniform(-.0005, .0005); v = np.r_[nz(.5512+r_, ww, .2665), nz(.5478+r_, ww, .3015), nz(.5470+r_, ww, .3040), nz(.5430, ww, .3045)]; parts.append((v, [(3*a+b, 3*a+b+1, 3*a+b+4, 3*a+b+3) for a in range(3) for b in range(2)], 1))
    for i in range(5):                                      # five warning panels on the shroud
        u0 = i*3-1.18; g = 1 if math.cos(rad(90+24*u0)) > 0 else -1; f = lambda x, y, o=.0011: (lambda x, y: nz(np.interp(.122+.122*(1-x), [.0855, .1295, .1995, .240], [.5808, .5744, .5654, .5590])+o, u0+(y-.5)*.27, .122+.122*(1-x)))(x if g > 0 else 1-x, y if g > 0 else 1-y); gx, gy = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 4), indexing='ij'); parts.append((f(gx.ravel(), gy.ravel()), [(4*a+b, 4*a+b+1, 4*a+b+5, 4*a+b+4) for a in range(6) for b in range(3)], 4)); parts.append(stencil('NO PUSH', lambda x, y: f(.07+.86*x, .24+.52*y, .0019))+(5,))
        for a in range(9): parts.append(ellv(nz(.5905-.0035-.02*.12+.0002, u0+.62+a*.045, .020)[0], (.0035,)*3, 6, 4)+(1,))
    V, F, fm = join(parts); mk('Nozzle shroud', V, F, [M['band'], M['finger'], M['paint'], M['dark'], M['label'], M['stencil']], C, fm, sharp=25)
    # fifteen long flat petals. One edge is sharp and lies over the lap of the next petal; the lap folds down along a crease; stepped tongue at the rear
    ss = np.r_[np.linspace(.3075, .50, 9), np.linspace(.53, .90, 16), .912, .922, .927, .931, .936, .942, .949, .957, .966, .976, .982, .9845]
    up = np.interp(ss, [.30, .66, .72, .765, .82, .905, .925, .931, .937, .946, .956, .970, .985], [-.004, -.004, -.018, -.034, -.058, -.072, -.078, -.125, -.170, -.206, -.226, -.238, -.242])
    cr = np.interp(ss, [.30, .32, .52, .60, .655, .75, .925, .931, .937, .943, .955, .967, .985], [-.960, -.930, -.805, -.768, -.750, -.742, -.738, -.732, -.728, -.722, -.712, -.702, -.690])
    lo = np.interp(ss, [.30, .70, .72, .845, .922, .927, .931, .937, .943, .955, .967, .985], [-1.030, -1.030, -1.020, -.890, -.815, -.800, -.785, -.758, -.735, -.716, -.704, -.691]); lo = np.minimum(lo, cr-.0012)
    V, F, rn, wr = [], [], [], []; uc = -.42; hw = rad(24*.46); lab, hng = [], []
    for i in range(NP):
        k = len(V); r0 = R1.random(); ph = R1.uniform(0, 6.28, 6); am = R1.uniform(.4, 1., 3)*[.0011, .0008, .0006]; dn = [(R1.uniform(.4, .9), R1.uniform(-.7, -.15), R1.uniform(.012, .03), R1.uniform(.0006, .0016)) for _ in range(3)]; tl = R1.uniform(-.0010, .0010)
        def rad_(s, u): th = rad(24)*(u-uc); w = am[0]*np.sin(9*s+ph[0]+3*u)+am[1]*np.sin(23*s+ph[1])*np.cos(5*u+ph[2])+am[2]*np.sin(47*s+ph[3]+6*u); w = w-sum(d*np.exp(-((s-a)**2+(.21*(u-b))**2)/q**2) for a, b, q, d in dn); return PR(s)*(1+.62*(math.cos(hw)/np.cos(th)-1))+tl+w*np.clip((s-.32)/.08, 0, 1)
        n = 17
        for s, a, c, l in zip(ss, up, cr, lo):
            e = .0065/.21*.5; f = np.linspace(c, a, 10); f[-1] = a; fl = f.copy(); w_ = np.r_[np.linspace(l, c, 5)[:-1], f[:1], f[1:-1], a-min(e, (a-c)*.05), a]; dz = np.zeros(len(w_)); d0 = np.interp(s, [.31, .55, .72, .90, .93], [.0025, .0085, .0110, .0060, .0010]); dz[:4] = -d0*np.linspace(1, .25, 4)**1.0; dz[-1] = -.0009; dz[0] -= .0008
            r = rad_(s, w_)+dz; p = np.r_[nz(r[:1]-.0032, w_[:1]+i, s), nz(r, w_+i, s), nz(r[-1:]-.0040, w_[-1:]+i, s)]; V += p.tolist(); rn += [r0]*n; wr += [1.]*4+[.55]+[0.]*9+[.12, .3, .8]
        h = len(ss)
        for y in range(h-1): F += [(k+y*n+j, k+y*n+j+1, k+(y+1)*n+j+1, k+(y+1)*n+j) for j in range(n-1)]
        q = np.array(V[-n:]); q2 = q.copy(); d = q2[1:-1]-[0, 0, NZ]; d[:, 1] = 0; q2[1:-1] -= d/np.linalg.norm(d, axis=1)[:, None]*.0036; V += q2.tolist(); rn += [r0]*n; wr += [.6]*n; F += [(k+(h-1)*n+j, k+(h-1)*n+j+1, k+h*n+j+1, k+h*n+j) for j in range(n-1)]
        for tx, s0, s1, u0, u1, g in (('NO STEP', .356, .398, -.715, -.300, 1), ('NO PUSH', .858, .894, -.270, -.680, -1)):   # one label in front, one at the rear of each petal
            f = lambda x, y, o=.0008: (lambda s, u: nz(rad_(s, u)+o, u+i, s))(s0+(s1-s0)*(y if g > 0 else 1-y), u0+(u1-u0)*x); gx, gy = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 3), indexing='ij'); lab.append((f(gx.ravel(), gy.ravel()), [(3*a+b, 3*a+b+1, 3*a+b+4, 3*a+b+3) for a in range(6) for b in range(2)], 2)); lab.append(stencil(tx, lambda x, y: f(.09+.82*x, .23+.54*y, .0015))+(3,))
        c = nz(PR(.3225)+.0012, i-.002, .3225)[0]; o = nz(PR(.3225)-.02, i-.002, .3225)[0]; lab.append(tubev([o, c], [.0085, .0085], 12)+(4,)); lab.append(tubev([o, c+(c-o)*.05], [.0030, .0030], 8)+(5,))
    mk('Nozzle outer flaps', V, F, M['flap'], C, sharp=24, rnd=rn, wear=wr)
    # what shows between the petals: dark hollow, link straps with a bolt; rollers of the petal ends; labels
    parts = [grid([ring(PR(s)-d, s) for s, d in ((.32, .030), (.45, .050), (.70, .055), (.86, .040), (.905, .022))])+(0,)]+lab
    for i in range(NP):
        for s, w in ((.842, .010), (.868, .010)): q = np.linspace(-.17, .17, 7)+i-.02; v = np.r_[nz(PR(s)-.018-.010*np.cos(np.linspace(-1.5, 1.5, 7)), q, s-w/2), nz(PR(s)-.012-.010*np.cos(np.linspace(-1.5, 1.5, 7)), q, s-w/2), nz(PR(s)-.012-.010*np.cos(np.linspace(-1.5, 1.5, 7)), q, s+w/2), nz(PR(s)-.018-.010*np.cos(np.linspace(-1.5, 1.5, 7)), q, s+w/2)]; parts.append((v, [(7*a+b, 7*a+b+1, 7*((a+1) % 4)+b+1, 7*((a+1) % 4)+b) for a in range(4) for b in range(6)], 1))
        parts.append(tubev(np.r_[nz(PR(.855)-.020, i-.02, .834), nz(PR(.855)-.020, i-.02, .876)], .0052, 8)+(4,)); parts.append(tubev(np.r_[nz(PR(.855)-.020, i-.02, .848), nz(PR(.855)-.020, i-.02, .862)], .0085, 6)+(1,)); parts.append(tubev(np.r_[nz(PR(.80)-.030, i-.10, .78), nz(PR(.85)-.022, i-.02, .855)], .0042, 6)+(1,))
        for u in (-.275, -.655):
            parts.append(tubev(np.r_[nz(.4712, i+u-.055, .993), nz(.4712, i+u+.055, .993)], .0052, 10)+(1,))
            for e in (-.058, .058): parts.append(tubev(np.r_[nz(.4712, i+u+e-.012, .993), nz(.4712, i+u+e+.012, .993)], .0064, 10)+(4,))
            q = np.array([u-.03, u+.03])+i; v = np.r_[nz(.4752, q, .979), nz(.4752, q, .992), nz(.4660, q, 1.002)]; parts.append((v, [(0, 1, 3, 2), (2, 3, 5, 4)], 1))
    V, F, fm = join(parts); mk('Nozzle seals', V, F, [M['seal2'], M['link'], M['label'], M['stencil'], M['link'], M['dark']], C, fm, sharp=30)
    # divergent flaps seen from outside: ribbed flap ends, finely corrugated seals between them, uneven thin lip
    V, F, rn = [], [], []; jf, js = R1.uniform(-.004, .004, NP), R1.uniform(-.003, .003, NP)
    for i in range(NP):
        r0 = R1.random(); u_ = []; h_ = []
        for b in np.linspace(-.78, -.14, 7): e = .0042; u_ += [b-e-.004, b-e, b+e, b+e+.004]; h_ += [0, .0055, .0055, 0]
        u_, h_ = np.array(u_[1:-1]), np.array(h_[1:-1]); k = len(V); n = len(u_)+2; st = np.array([.885, .96, 1.020, 1.0375+jf[i]*.6, 1.0380+jf[i]*.6, 1.030+jf[i]*.6])
        for s, h, d in zip(st, (.2, .3, .9, .25, 0, 0), (0, 0, 0, .0028, .0048, .0052)): r = BR(s)+h_*h+.0010-d; V += nz(np.r_[r[0]-.007, r, r[-1]-.007] if d == 0 else np.r_[r[0], r, r[-1]], np.r_[u_[0], u_, u_[-1]]+i, s).tolist(); rn += [r0]*n
        for a in range(len(st)-1): F += [(k+a*n+j, k+a*n+j+1, k+(a+1)*n+j+1, k+(a+1)*n+j) for j in range(n-1)]
        us = np.array([-1.150, -1.120, -1.05, -.985, -.972, -.960, -.948, -.935, -.87, -.80, -.77]); st = np.r_[np.linspace(.885, 1.008, 70), 1.012, 1.0305+js[i]*.6, 1.0313+js[i]*.6, 1.022]; k = len(V); n = len(us); r0 = R1.random()
        for a, s in enumerate(st): w = .5+.5*math.cos(2*pi*(s-.885)/.0145); w = (w**1.6*.0040 if a < 70 else 0.); rr = BR(s)-.0058+w*np.array([0, .8, 1, .8, 0, 0, 0, .8, 1, .8, 0])+np.array([0, 0, 0, 0, .004, .006, .004, 0, 0, 0, 0])-(.0012 if a > 70 else 0); V += nz(rr, us+i, s).tolist(); rn += [r0*.6]*n
        for a in range(len(st)-1): F += [(k+a*n+j, k+a*n+j+1, k+(a+1)*n+j+1, k+(a+1)*n+j) for j in range(n-1)]
    mk('Nozzle divergent flaps outer', V, F, M['div'], C, sharp=28, rnd=rn)
    # gas side: fifteen flaps, fifteen raised seal strips that stop short of the lip; hinge line at the throat; convergent flaps in front of it
    per = np.array([-1.140, -1.139, -1.128, -1.121, -1.04, -.96, -.88, -.799, -.792, -.781, -.780, -.70, -.58, -.46, -.34, -.22]); sl = np.r_[0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, np.zeros(5)]; mm = len(per); UU = np.concatenate([per+i for i in range(NP)]); SL = np.tile(sl, NP); base = np.tile(np.r_[1, 1, 1, 1, 1, 1, 1, 1, 1, 1, np.zeros(6)], NP); jj = np.repeat(jf, mm); jb = np.repeat(js, mm)
    ye = np.where(base > 0, 1.0310+jb*.6, 1.0375+jj*.6); R = []; rr = lambda s, h: IR(s)+.0004*base*(s > .53)-h*SL
    R.append(nz(IR(ye)+.0008, UU, ye)); R.append(nz(rr(ye, 0), UU, ye))
    for s, h in ((1.012, 0), (.9755, 0), (.9750, .0052), (.90, .0055), (.80, .0055), (.70, .0055), (.62, .0055), (.545, .0050), (.530, .0020), (.5205, 0)): R.append(nz(rr(s, h), UU, s))
    for s, d in ((.5195, .012), (.5115, .012), (.5105, 0), (.504, 0), (.498, 0), (.485, 0), (.44, 0), (.36, 0), (.30, 0), (.255, 0), (.235, -.004)): R.append(nz(IR(s)+d-.0040*SL*(.30 < s < .505), UU, s))
    V, F = grid(R); rn = np.tile(np.concatenate([np.where(sl+(per < -.779) > 0, a, b) for a, b in R1.random((NP, 2))]), len(R)); mk('Nozzle convergent-divergent liner', V, F, M['inner'], C, sharp=20, rnd=rn)
    L = np.linspace(.245, -1.50, 100); V, F = grid([nz(.497+.0060*math.cos(i*pi/2), np.linspace(0, NP, 96, endpoint=False), s) for i, s in enumerate(L)]); mk('Augmentor liner', V, F, M['liner'], C, sharp=60)
    w = np.linspace(0, NP, 48, endpoint=False); parts = [grid([nz(r, w, s) for r, s in ((.505, -1.50), (.36, -1.54), (.195, -1.50), (.190, -1.30), (.182, -1.24), (.160, -1.205), (.155, -1.207), (.030, -1.195), (.001, -1.195))])+(0,)]
    for r, q in ((.245, .013), (.400, .013)): parts.append(grid([nz(r+a, w, -1.28+b) for a, b in ((0, -.03), (-q, .012), (-q+.003, .012), (0, -.016), (q-.003, .012), (q, .012), (0, -.03))])+(1,))
    for i in range(24):
        u = i*NP/24; v = np.r_[[nz(r, u+d/r, s)[0] for r in (.19, .47) for d, s in ((0, -1.315), (-.016, -1.27), (-.012, -1.27), (0, -1.300), (.012, -1.27), (.016, -1.27))]]; parts.append((v, [(j, (j+1) % 6, 6+(j+1) % 6, 6+j) for j in range(6)], 1))
    V, F, fm = join(parts); mk('Flame holder', V, F, [M['dark'], M['hot']], C, fm, sharp=30)

LIP, CELL = 1.038, 1.0195                                   # nozzle lip; one shock cell (both in s)
def burner(C, M):
    """light only: thin shells that add to what is behind them. s aft of the lip"""
    u = np.linspace(0, NP, 80, endpoint=False)
    def rv(name, prof, m, n=70, lin=False):
        p = np.array(prof, float); t = np.linspace(0, 1, n); s = p[0, 0]+(p[-1, 0]-p[0, 0])*t; r = np.maximum(np.interp(s, p[:, 0], p[:, 1]) if lin else PC(p[:, 0], p[:, 1])(s), .0012)
        V, F = grid([nz(q, u, LIP+x) for x, q in zip(s, r)]); o = mk(name, V, F, m, C, sharp=0, rnd=np.repeat(t, 80)); o.visible_shadow = False
    neck = lambda s, k: 1-k*(.5-.5*math.cos(2*pi*max(s, 0)/CELL))*math.exp(-max(s, 0)/4.5)
    ta = lambda s, L, q=1.7, e=.8: max(0., 1-(max(s, 0)/L)**q)**e
    s_ = np.linspace(-2.20, -.012, 90); rv('Burner nozzle heat', [(s, IR(LIP+s)-.0095) for s in s_], M['b_heat'], 90, True)
    rv('Burner combustion', [(-2.27, .16), (-2.25, .30), (-2.18, .440), (-1.95, .452), (-1.6, .440), (-1.2, .415), (-.8, .385), (-.4, .350), (-.10, .300), (-.02, .001)], M['b_comb'], 60)
    rv('Burner sheath', [(s, .4545*neck(s, .055)*ta(s, 6.3)) for s in np.linspace(-.025, 6.28, 90)], M['b_sheath'], 150)
    rv('Burner flame', [(s, .375*neck(s, .16)*ta(s, 5.6)) for s in np.linspace(-.30, 5.58, 90)], M['b_flame'], 150)
    rv('Burner core', [(s, .235*neck(s, .36)*ta(s, 4.9)) for s in np.linspace(-.35, 4.88, 90)], M['b_core'], 130)
    for i in range(6):                                      # shock diamonds: soft double cones, one per shock cell
        c = CELL*(i+.52); h = CELL*(.49-.02*i); r = .185*(1-.08*i); rv(f'Shock diamond {i+1}', [(c-h, .001), (c-h*.5, r*.46), (c-h*.08, r*.95), (c, r), (c+h*.08, r*.93), (c+h*.5, r*.44), (c+h, .001)], M['b_dia'][i], 48, True)

# =============================================================================================== stores and small parts
def missiles(C, M):
    for sg, S_ in ((1, 'R'), (-1, 'L')):
        cx, cy, cz = sg*4.905, -2.52, .012; r = .0635; parts = []
        R = [sup(y, w, h, h, .012, 3.6, sg*4.765, 24) for y, w, h in ((-1.42, .010, .010), (-1.50, .030, .030), (-1.68, .044, .048), (-1.95, .050, .056), (-3.92, .050, .056), (-4.02, .044, .046), (-4.05, .020, .020))]; parts.append(grid(R, True, True, True)+(0,))
        for y in (-1.98, -2.55, -3.25): parts.append(boxv((sg*4.832, y, .012), (.050, .13, .045))+(1,))
        parts.append(ellv((sg*4.775, -1.95, .064), (.018, .05, .016), 12, 8)+(6 if sg > 0 else 7,))
        f = lambda y, q: sup(cy+y, q, q, q, cz, 2., cx, 32)
        body = [(1.335, r*.70), (1.30, r*.80), (1.20, r*.93), (1.12, r), (.80, r), (.795, r*1.02), (.775, r*1.02), (.77, r), (.42, r), (.415, r*.985), (.405, r*.985), (.40, r), (-.38, r), (-.385, r*1.02), (-.41, r*1.02), (-.415, r), (-1.48, r), (-1.50, r*.93), (-1.505, r*.62), (-1.42, r*.55)]
        parts.append(grid([f(y, q) for y, q in body], True, False, True)+(2,)); t = np.linspace(0, pi/2, 9); parts.append(grid([f(1.335+.075*math.sin(q), r*.70*math.cos(q)+.0004) for q in t])+(3,))
        for y, w, k in ((.70, .05, 4), (.02, .04, 5), (-.30, .02, 4)): parts.append(grid([f(y, r+.0008), f(y-w, r+.0008)])+(k,))
        for j in range(4):
            a = pi/4+j*pi/2; d = np.array((math.cos(a), 0, math.sin(a))); n = (-math.sin(a), 0, math.cos(a)); o = np.array((cx, cy, cz))
            def fin(st, kd=2):
                R = [foil(o+d*h, y0, y1, tt, y0, y1, 'le', 'te', 7, up=n)[0] for h, y0, y1, tt in st]; parts.append(grid(R, True, True, True)+(kd,))
            fin(((.060, 1.02, .80, .05), (.105, .955, .80, .05), (.185, .84, .775, .05)), 1); fin(((.060, 1.185, 1.10, .07), (.10, 1.135, 1.10, .06)), 1)
            fin(((.060, -.94, -1.47, .022), (.20, -1.08, -1.47, .020), (.275, -1.17, -1.47, .018))); parts.append(boxv(o+d*.262+np.array((0, -1.445, 0)), (.035, .05, .016), Matrix.Rotation(-a, 3, 'Y'))+(1,))
        V, F, fm = join(parts); mk('Tip rail and missile '+S_, V, F, [M['fair'], M['metal'], M['mwhite'], M['seeker'], M['myellow'], M['mbrown'], M['navg'], M['navr']], C, fm, sharp=32)
def patch(y0, y1, side, a0, a1, ny=8, na=6, off=.0016, kind='side', shape=None):
    """small conforming decal. kind side: a = height z; top/bot: a = x"""
    V = []
    for i in range(ny+1):
        y = y0+(y1-y0)*i/ny
        for j in range(na+1):
            t = j/na; c = 1. if shape is None else shape(i/ny); a = (a0+a1)/2+(t-.5)*(a1-a0)*c
            if kind == 'side': V.append((side*(surf(y, z=a)+off), y, a))
            else: V.append((a, y, surf(y, x=a, up=kind == 'top')+(off if kind == 'top' else -off)))
    n = na+1; return np.array(V), [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(ny) for j in range(na)]
def details(C, M):
    parts = []; add = lambda g, k: parts.append((g[0], g[1], k)); mats = [M['metal'], M['fair'], M['black'], M['dark'], M['navg'], M['navr'], M['lens'], M['form'], M['strut'], M['paint2'], M['white'], M['paint'], M['strip']]
    # nose probe and strakes
    add(grid([sup(y, r, r, r, -.235-.05*max(0, y-6.52), 2, 0., 20) for y, r in ((6.43, .044), (6.50, .035), (6.56, .027), (6.60, .0235), (6.78, .021), (6.785, .0150), (6.95, .0125), (6.99, .010), (7.006, .0045))], True, True, True), 0)
    for sg in (-1, 1):
        x = surf(4.80, z=-.07); add(tubev([(sg*(x-.01), 4.80, -.07), (sg*(x+.012), 4.80, -.07), (sg*(x+.012), 4.80, -.07+1e-4), (sg*(x+.115), 4.785, -.07)], [.020, .020, .0125, .0035], 12), 0)
        x = surf(4.42, z=.140); add(ellv((sg*(x-.012), 4.40, .140), (.062, .180, .055), 24, 18), 1); add(ellv((sg*(x+.010), 4.525, .140), (.028, .055, .034), 16, 10), 2)
        x = float(TRK(1.86)[0]); z = -.445; xs = float(np.interp(z, *[q[NL:NL+NC][::1] for q in section(TRK, 1.86)[::-1]])); add(grid([sup(1.86+y, .040*w, .030*w, .030*w, z, 2.2, sg*(xs+.006), 18) for y, w in ((.17, .02), (.155, .35), (.10, .78), (.03, 1.0), (-.10, .9), (-.24, .5), (-.36, .05))], True, True, True), 9); add(ellv((sg*(xs+.016), 1.925, z), (.038, .070, .026), 18, 12), 4 if sg > 0 else 5)
        for i, y in enumerate(np.linspace(0, .135, 5)): add(patch(1.50-y, 1.488-y, sg, .165, .235, 1, 3), 3) if sg > 0 else None
        # radome lightning strips
        for z0, z1, y0, y1 in ((.17, .015, 4.75, 5.75), (-.10, -.16, 4.95, 5.75)):
            V = []; ys = np.linspace(y0, y1, 14)
            for y in ys: z = z0+(z1-z0)*(y-y0)/(y1-y0); V += [(sg*(surf(y, z=z+d)+o), y, z+d) for d, o in ((.0035, -.001), (.0025, .0025), (-.0025, .0025), (-.0035, -.001))]
            add((np.array(V), [(i*4+j, i*4+j+1, i*4+j+5, i*4+j+4) for i in range(13) for j in range(3)]), 12)
        # chaff and flare tiles, low on the rear fuselage
        for y in (-5.02, -5.28):
            add(patch(y, y-.215, sg, sg*.24, sg*.42, 2, 4, .003, 'bot'), 0)
            for i in range(6):
                for j in range(5): add(patch(y-.012-i*.0335, y-.038-i*.0335, sg, sg*(.250+j*.0335), sg*(.276+j*.0335), 1, 1, .0045, 'bot'), 3)
    V = []; ys = np.linspace(4.74, 6.24, 26)
    for y in ys: V += [(x, y, surf(y, x=x)+o) for x, o in ((-.0045, -.001), (-.003, .003), (.003, .003), (.0045, -.001))]
    add((np.array(V), [(i*4+j, i*4+j+1, i*4+j+5, i*4+j+4) for i in range(25) for j in range(3)]), 12)
    # four "bird slicer" interrogator blades ahead of the windscreen
    for x in (-.205, -.070, .070, .205):
        yb = 4.335-abs(x)*.42; g = []; nz = Vector((x*1.05, 0, 1)).normalized(); tx = Vector((nz.z, 0, -nz.x))
        f = lambda y: np.array((x, y, surf(y, x=x)))
        a = np.linspace(0, 2*pi, 28, endpoint=False); base = []
        for k, h in ((1., -.004), (1., .004), (.86, .009)):
            rr = []
            for q in a: xx, yy = x+.034*k*math.cos(q), yb-.012+.122*k*math.sin(q); rr.append((xx, yy, surf(yy, x=xx)+h))
            base.append(np.array(rr))
        add(grid(base, True, False, True), 1); R = []
        for h, y0, y1, t in ((-.004, .090, -.115, .0105), (.012, .060, -.112, .0090), (.028, .018, -.108, .0075), (.040, -.016, -.104, .0060), (.045, -.040, -.099, .003)):
            c = f(yb); ys_ = np.linspace(0, 1, 9); pts = [(y0+(y1-y0)*q, t*(4*q*(1-q))**.6+.0004) for q in ys_]; loop = [(y, w) for y, w in pts]+[(y, -w) for y, w in pts[::-1][1:-1]]; R.append(np.array([tuple(Vector(f(yb+y)*[0, 1, 0]+[x, 0, surf(yb+y, x=x)])+nz*h+tx*w) for y, w in loop]))
        add(grid(R, True, False, True), 1)
    # gun port in the left strake root: dark trough, barrel, vent slots behind
    xg = surf(1.72, z=.19); add(tubev([(-(xg-.042), 1.80, .19), (-(xg-.085), 1.68, .19)], [.025, .028], 18), 8); add(tubev([(-(xg-.0415), 1.802, .19), (-(xg-.060), 1.75, .19)], [.017, .017], 14), 3)
    for i in range(2): add(patch(1.635-i*.055, 1.612-i*.055, -1, .165, .250, 1, 4, .0030), 3)
    # belly and spine antennas, lights, probes
    def blade(y, x, z, h, c0, c1, sweep, t, up, k): add(grid([foil((x, 0, z+up*q*h), y-sweep*q, y-sweep*q-(c0+(c1-c0)*q), t, y-sweep*q, y-sweep*q-(c0+(c1-c0)*q), 'le', 'te', 9, up=(1., 0, 0))[0] for q in (-.15, 0, .4, .85, 1.)], True, True, True), k)
    blade(-2.56, 0, .775, .27, .20, .105, .19, .10, 1, 1); blade(4.70, 0, -.358, .085, .15, .13, .02, .30, -1, 2); blade(2.13, .0, -.898, .085, .135, .085, .05, .09, -1, 1); blade(-3.05, .20, -.80, .09, .16, .10, .07, .09, -1, 1)
    x = surf(4.48, z=-.22); add(tubev([(x-.01, 4.48, -.22), (x+.045, 4.48, -.265), (x+.050, 4.50, -.270), (x+.052, 4.55, -.272)], [.010, .008, .011, .008], 10), 0)
    for y in (.55, .30): add(grid([sup(y+d, .030*k, .020*k, .020*k, surf(y, x=0)-.002, 2.4, 0., 14) for d, k in ((.07, .1), (.05, .7), (0, 1.), (-.05, .7), (-.07, .1))], True, True, True), 1)
    add(ellv((0, -1.72, surf(-1.72, x=0)), (.028, .055, .022), 14, 8), 6)
    # closed nose-gear door: shallow fairing with two flush landing lamps at its front edge
    R = []
    for y, w, h in ((1.955, .02, -.004), (1.94, .13, .006), (1.90, .185, .014), (1.60, .205, .016), (1.1, .205, .013), (.72, .185, .006), (.66, .12, -.004)):
        q = np.linspace(-1, 1, 15); zz = [ (section(TRK, y)[1].min() if False else 0) for _ in q]; w0, zw, _, _, zb, nb, _ = TRK(y); R.append(np.array([(a*w, y, zw-(zw-zb)*(1-min(1, abs(a*w/w0))**nb)**(1/nb)-h*(1-abs(a)**8)-.0005) for a in q]))
    add(grid(R, False), 11)
    for sg in (-1, 1): z = float(TRK(1.86)[4])-.010; add(ellv((sg*.055, 1.868, z), (.034, .034, .0075), 20, 10), 6); add(tubev([(sg*.055+.036*math.cos(t), 1.868+.036*math.sin(t), z-.001) for t in np.linspace(0, 2*pi, 25)], .0022, 6, False), 2)
    # arresting hook along the rear belly, lower beacon, exhaust louvres of the starter unit
    zk = lambda y: surf(y, x=0, up=False); add(tubev([(0, -3.35, zk(-3.35)+.01), (0, -3.6, zk(-3.6)-.022), (0, -4.9, zk(-4.9)-.024), (0, -5.45, zk(-5.45)-.030)], [.018, .021, .019, .017], 12), 0); add(boxv((0, -5.50, zk(-5.5)-.034), (.075, .11, .030)), 0); add(boxv((0, -3.42, zk(-3.42)-.006), (.11, .16, .030)), 9)
    for i in range(6): add(patch(-2.22-i*.035, -2.238-i*.035, 1, .28, .41, 1, 4, .003, 'bot'), 3)
    # small vents and scoops on the flanks
    for sg in (-1, 1):
        for y, z in ((2.62, .20), (-1.6, .33), (-3.1, .33)): add(patch(y, y-.05, sg, z, z+.028, 1, 2), 3)
        add(patch(-4.55, -4.75, sg, -.42, -.34, 2, 3), 3); x = surf(-4.62, z=-.38); add(grid([sup(-4.55+d, .030*k, .045*k, .045*k, -.38, 3, sg*(x+.004), 14) for d, k in ((.10, .05), (.05, .5), (-.02, 1.))], True, True, False), 9)
    V, F, fm = join(parts); w = np.zeros(len(V)); mk('Airframe details', V, F, mats, C, fm, sharp=32)

# =============================================================================================== painted maps
L0, L1, HX = -7.8, 7.6, 5.0; SZ0, SZ1 = -1.15, 1.25; TY0, TY1, TZ0, TZ1 = -7.8, -1.8, .9, 3.4
WT = 6144
_sl = lambda X, Y: ((760-X)/100., (355-Y)/97.); _tp = lambda X, Y: (7.42-(1393-X)/91.5, (423-Y)/82.2)
# ---- receptacle for the boom of a tanker. Looked at: DVIDS, "Refueling the F-16" (F-16C from above, nozzle in place): an opening on the spine, wide in front and narrower behind, a ramp that leads down to the hole, white guide lines and the serial number in front of it. Sizes from that photo, with the nozzle of the boom (13 cm) as the ruler: ESTIMATE
SLOT_F, SLOT_R, SLOT_WF, SLOT_WR, BOOM_IN, DOOR_OPEN = -.62, -.98, .140, .075, rad(30), 24.          # front and rear edge, half widths there (table space); the boom comes in 30 degrees steep; the door is hinged in front and turns down by so many degrees, then it is the ramp
def slot(n=1, k=0.):
    """outline of the opening, k metres smaller all round, corners cut -> points (x, y), n on every side"""
    f, r, a, b, c = SLOT_F-k, SLOT_R+k, SLOT_WF-k, SLOT_WR-k, .016; w = lambda y: a+(b-a)*(f-y)/(f-r); q = [(a-c, f), (w(f-c), f-c), (w(r+c), r+c), (b-c, r)]; q = q+[(-x, y) for x, y in q[::-1]]; return [tuple(np.array(q[i])+(np.array(q[(i+1) % 8])-np.array(q[i]))*j/n) for i in range(8) for j in range(n)]
def receptacle(C, M):
    # cut the skin
    o = bpy.data.objects['Fuselage']; b = bmesh.new(); b.from_mesh(o.data); P = slot(); W = [Vector(warp((x, y, surf(y, x=x)), 'Fuselage')) for x, y in P]; near = lambda f: (lambda c: abs(c.x) < .30 and min(q.y for q in W)-.15 < c.y < max(q.y for q in W)+.15 and c.z > .35)(f.calc_center_median())
    for i in range(8): d = (W[(i+1) % 8]-W[i]); g = [f for f in b.faces if near(f)]; bmesh.ops.bisect_plane(b, geom=list({v for f in g for v in f.verts})+list({e for f in g for e in f.edges})+g, dist=1e-6, plane_co=W[i], plane_no=(d.y, -d.x, 0))
    def inside(c): return all((W[(i+1) % 8].x-W[i].x)*(c.y-W[i].y)-(W[(i+1) % 8].y-W[i].y)*(c.x-W[i].x) < 1e-7 for i in range(8))
    hit = [f for f in b.faces if near(f) and inside(f.calc_center_median())]; bmesh.ops.delete(b, geom=hit, context='FACES'); b.to_mesh(o.data); b.free(); o.data.update(); print('receptacle: faces cut out of the skin', len(hit))
    # walls, rear wall square to the boom with the hole, latches, lamps
    top = lambda x, y: surf(y, x=x); z0 = top(0, SLOT_R); parts = []; add = lambda vf, k: parts.append((vf[0], vf[1], k)); u, nrm = np.array((0, math.sin(BOOM_IN), -math.cos(BOOM_IN))), np.array((0, math.cos(BOOM_IN), math.sin(BOOM_IN)))          # down along the rear wall; out of the hole towards the tanker
    ring = slot(6); n = len(ring); add((np.array([(x, y, top(x, y)-.0035-d) for d in (0, .010, .035, .20) for x, y in ring]), [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(3) for j in range(n)]), 0)
    add((np.array([(x*1.02, y, top(x, y)-.199) for x, y in ring]), [tuple(range(n))[::-1]]), 2); c0 = np.array((0, SLOT_R, z0-.001)); hole = c0+u*.092; ex = np.array((1., 0, 0)); circ = lambda r, d, m=40: np.array([hole+nrm*d+r*(math.cos(t)*ex+math.sin(t)*u) for t in np.linspace(0, 2*pi, m, endpoint=False)])
    # rear wall: from the hole out to a frame
    def frame(m=40):
        L = []
        for t in np.linspace(0, 2*pi, m, endpoint=False): a, e = math.cos(t), math.sin(t); k = min(.098/max(1e-6, abs(a)), (.066 if e > 0 else .090)/max(1e-6, abs(e))); L.append(hole+k*(a*ex+e*u))
        return np.array(L)
    add(grid([frame(), circ(.069, .000)]), 3); add(grid([circ(r, d) for r, d in ((.069, .0), (.069, .010), (.0655, .0135), (.0600, .012), (.0560, .002), (.0535, -.020))]), 1); add(grid([circ(r, d) for r, d in ((.0535, -.020), (.0535, -.150), (.0005, -.152))]), 2)
    for r, d in ((.0530, -.040), (.0530, -.072)): add(tubev([tuple(q) for q in np.r_[circ(r, d, 24), circ(r, d, 24)[:1]]], .0020, 6, False), 4)
    R3 = np.stack([ex, nrm, -u], 1)
    for sg in (-1, 1): V, F = boxv((0, 0, 0), (.020, .034, .030)); add((V@R3.T+hole+sg*.073*ex+nrm*.016, F), 4); V, F = boxv((0, 0, 0), (.026, .012, .014)); add((V@R3.T+hole+sg*.060*ex+nrm*.026, F), 1)
    for sg in (-1, 1):
        for y in (-.705, -.835): x = SLOT_WF+(SLOT_WR-SLOT_WF)*(SLOT_F-y)/(SLOT_F-SLOT_R); add(ellv((sg*(x-.001), y, top(x, y)-.020), (.004, .012, .009), 16, 8), 5)
    V, F, fm = join(parts); mk('Refuelling slipway', V, F, [M['slip'], M['strut'], M['dark'], M['slip'], M['strut'], M['lens']], C, fm, sharp=32)
    # the door lies in the skin when it is closed; its outside carries the paint on
    g = slot(5, .0028); m = len(g); cx, cy = 0., (SLOT_F+SLOT_R)/2; L = [np.array([(cx+(x-cx)*q, cy+(y-cy)*q, top(cx+(x-cx)*q, cy+(y-cy)*q)-.0003) for x, y in g]) for q in (1., .96, .75, .5, .25, .02)]; low = [np.array([(x, y, top(x, y)-d) for x, y in g]) for d in (.0008, .009)]; inner = np.array([(cx+(x-cx)*.9, cy+(y-cy)*.94, top(x*.9, y)-.013) for x, y in g]); V, F = grid(low[::-1][:0]+L[::-1]+low+[inner], True, True, True); fm = [0]*len(F)
    mk('Refuelling door', V, F, [M['paint']], C, fm, sharp=30, frame=((0, SLOT_F-.0028, top(0, SLOT_F)-.004), (1, 0, 0), (0, 0, 1)))
MARK = (-.70, .30, .36)          # map of the markings on the spine: rear, front, half width (table space)
def spine_marks():
    """guide lines for the boom operator and the serial number, as the operator sees them: nose down, right wing on the left. Same order as on the photo: three bars that get wider away from the opening, their ends turned up, a line through the middle, then the number"""
    from PIL import Image, ImageDraw, ImageFont
    S = 1500; r, f, h = MARK; Wd, Hg = int(2*h*S), int((f-r)*S); im = Image.new('RGBA', (Wd, Hg), (208, 208, 200, 0)); d = ImageDraw.Draw(im); q = lambda x, y: ((h-x)*S, (y-r)*S); w = int(.024*S); lt = (172, 174, 170, 225)
    for y, x, tip in ((-.560, .112, 0), (-.425, .160, .050), (-.270, .222, .066)):
        d.line([q(x, y), q(-x, y)], fill=lt, width=w)
        for sg in (-1, 1): tip and d.polygon([q(sg*x, y+.012), q(sg*(x-.030), y+.012), q(sg*(x-.030-tip*.45), y-tip), q(sg*(x-tip*.45), y-tip)], fill=lt)
    d.line([q(0, -.560), q(0, -.270)], fill=lt, width=w); F = ImageFont.truetype(ROOT_+'/fonts/DejaVuSansCondensed-Bold.ttf', int(.082*S)); s = '99016'; b = F.getbbox(s); t = Image.new('RGBA', (b[2]+8, b[3]+8), (*lt[:3], 0)); ImageDraw.Draw(t).text((4, 2), s, font=F, fill=lt); t = t.crop(t.getbbox()); t = t.resize((int(t.width*1.35), t.height), Image.LANCZOS); x, y = q(0, -.165); im.alpha_composite(t, (int(x-t.width/2), int(y-t.height/2)))          # a number no F-16 has; the last three as on the fin
    im.transpose(Image.TRANSPOSE).save(TX+'af_topmarks.png')
def textures(W=WT):
    """line maps, packed: R grooves, G fasteners, B tone per panel, A grime trailing aft of the grooves. Drawn from scratch."""
    from PIL import Image, ImageDraw, ImageFont
    from scipy import ndimage as nd
    k = W/(L1-L0); ft = ROOT_+'/fonts/DejaVuSansCondensed-Bold.ttf'; rng = np.random.default_rng(5)
    smooth = lambda L: np.clip(nd.gaussian_filter(L.astype(np.float32), 1.15)*1.55, 0, 255).astype(np.uint8)      # no stair-steps in close-ups
    class Map:
        def __init__(s, w, h, P): s.P = P; s.L = Image.new('L', (w, h), 0); s.R = Image.new('L', (w, h), 0); s.dl = ImageDraw.Draw(s.L); s.dr = ImageDraw.Draw(s.R)
        def line(s, pts, wd=.0052, v=235, riv=.042, both=True):
            q = [s.P(*p) for p in pts]; s.dl.line(q, fill=v, width=max(2, int(round(wd*k))), joint='curve')
            if riv:
                for (a, b), (c, e) in zip(pts, pts[1:]):
                    d = math.hypot(c-a, e-b); n = max(1, int(d/riv)); nx, ny = -(e-b)/(d or 1), (c-a)/(d or 1)
                    for i in range(n):
                        for g in ((-1, 1) if both else (1,)): s.dot(a+(c-a)*(i+.5)/n+g*.019*nx, b+(e-b)*(i+.5)/n+g*.019*ny)
        def dot(s, a, b, r=.0038, v=190): u, w = s.P(a, b); r *= k; s.dr.ellipse((u-r, w-r, u+r, w+r), fill=v)
        def rect(s, y0, z0, y1, z1, r=.03, wd=.0050, riv=.045, v=235):
            y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1); r = min(r, (y1-y0)/2.01, (z1-z0)/2.01); p = []
            for cx, cz, a0 in ((y1-r, z1-r, 0), (y0+r, z1-r, 90), (y0+r, z0+r, 180), (y1-r, z0+r, 270)): p += [(cx+r*math.cos(rad(a0+t)), cz+r*math.sin(rad(a0+t))) for t in (0, 30, 60, 90)]
            s.line(p+[p[0]], wd, v, 0)
            if riv:
                for a, b, c, e in ((y0+r, z0+.014, y1-r, z0+.014), (y0+r, z1-.014, y1-r, z1-.014), (y0+.014, z0+r, y0+.014, z1-r), (y1-.014, z0+r, y1-.014, z1-r)):
                    n = max(1, int(math.hypot(c-a, e-b)/riv)); [s.dot(a+(c-a)*i/n, b+(e-b)*i/n, .0045, 230) for i in range(n+1)]
        def circ(s, y, z, r, riv=8): 
            u, w = s.P(y, z); q = r*k; s.dl.ellipse((u-q, w-q, u+q, w+q), outline=235, width=max(2, int(.005*k)))
            for i in range(riv): s.dot(y+.82*r*math.cos(2*pi*i/riv), z+.82*r*math.sin(2*pi*i/riv), .004, 220)
        def save(s, name, aft=-1):
            L = np.asarray(s.L); small = L[::2, ::2]; lab, n = nd.label(small < 100); sz = np.bincount(lab.ravel(), minlength=n+1); tone = rng.uniform(0, 1, n+1); tone[0] = .5; big = sz > .20*small.size; tone[big] = .5; tone = .5+(tone-.5)*np.clip(1.25-sz/(.08*small.size), .35, 1); B = (tone[lab]*255).astype(np.uint8); B = nd.grey_closing(B, 3) if False else B
            f = (small/255.).astype(np.float32); m = int(.40*k/2); ker = np.exp(-np.arange(m)/(m*.28)); ker /= ker.sum(); g = nd.gaussian_filter1d(f, 1.2, axis=0); st = np.zeros_like(g)
            pad = np.zeros((g.shape[0], m), np.float32); gg = np.concatenate([pad, g, pad], 1); st = nd.convolve1d(gg, ker[::-1] if aft < 0 else ker, axis=1, origin=(m//2-1 if aft < 0 else -(m//2)))[:, m:-m]
            hn = nd.zoom(rng.random((max(4, g.shape[0]//5), max(4, g.shape[1]//160))).astype(np.float32), (g.shape[0]/max(4, g.shape[0]//5), g.shape[1]/max(4, g.shape[1]//160)), order=1)[:g.shape[0], :g.shape[1]]; hn = np.pad(hn, ((0, g.shape[0]-hn.shape[0]), (0, g.shape[1]-hn.shape[1])), 'edge')
            A = np.clip(st*9*np.clip(hn*1.9-.65, 0, 1)+nd.gaussian_filter(f, 3)*.9, 0, 1); up = lambda a: np.asarray(Image.fromarray(a).resize(s.L.size, Image.BILINEAR if a is not B else Image.NEAREST))
            Image.fromarray(np.dstack([smooth(L), np.asarray(s.R), up(B), up((A*255).astype(np.uint8))]), 'RGBA').save(TX+name, compress_level=4)
    H = int(HX*k); PH = lambda y, x: ((y-L0)*k, x*k); px = lambda l, f: [f(*q) for q in l]
    # ---- top (one half, mirrored)
    m = Map(W, H, PH)
    TOP = [[(1140,379),(1140,423)],[(1090,373),(1090,423)],[(928,352),(928,382)],[(854,337),(854,380)],[(790,320),(790,378)],[(731,304),(731,380)],[(678,302),(678,366)],[(634,302),(634,423)],[(523,302),(523,423)],[(449,302),(449,423)],[(376,329),(376,423)],[(288,329),(288,423)],[(239,329),(239,423)],[(205,355),(205,423)],[(168,355),(168,423)],
      [(1090,399),(1138,403)],[(855,380),(1088,388)],[(634,364),(690,368),(731,380),(855,381)],[(445,332),(634,332),(731,335),(854,357)],[(449,369),(634,369)],[(288,380),(449,380)],[(168,380),(239,380)],[(168,394),(239,394)],[(168,355),(376,355)],[(523,405),(634,405)]]
    for l in TOP: m.line(px(l, _tp))
    for y in (-.15, -.62, -1.18, -1.60, -2.05, -2.62): m.line([(y, 0), (y, .52)], .0045)
    for y0, y1, x0, x1 in ((-.70,-1.02,.24,.46),(-1.25,-1.52,.12,.44),(-1.68,-1.98,.18,.42),(-3.35,-3.75,.22,.44),(-4.05,-4.35,.20,.50),(.42,.10,.18,.40),(-2.2,-2.5,.2,.45),(-5.0,-5.35,.25,.5)): m.rect(y0, x0, y1, x1)
    for y0, y1, x0, x1 in ((3.05,2.80,.62,.72),(1.2,.9,.86,1.04),(.55,.25,.90,1.12),(-1.2,-1.5,1.12,1.32),(-2.1,-2.42,1.14,1.36),(-3.3,-3.6,.86,1.04),(-4.5,-4.8,.86,1.06)): m.rect(y0, x0, y1, x1)
    m.line([(-.08, 1.46), (-2.85, 1.46)], .006); m.line([(.3, 1.18), (-.9, 1.18), (-2.8, 1.18)], .0045)
    sp = lambda f, x: (WLE(x)+(HLE(x)-WLE(x))*0+(-3.75-WLE(x))*f, x)
    for f in (.36, .52, .66): m.line([sp(f, 1.48), sp(f+.02, 3.0), sp(f+.05, 4.68)], .0045, 225)
    for x in (1.95, 2.45, 2.95, 3.32, 3.67, 4.10, 4.45): m.line([(HLE(x), x), (HFL(x) if x < 3.68 else -3.75, x)], .0045, 225)
    for x in (2.1, 2.9, 3.7): m.line([(WLE(x)-.02, x), (HLE(x), x)], .0045)
    for x in (1.8, 2.6, 3.3): m.line([(HFL(x)-.02, x), (-3.74, x)], .0045)
    m.line([(HLE(1.47), 1.47), (HLE(4.68), 4.68)], .007); m.line([(HFL(1.14), 1.14), (HFL(3.67), 3.67)], .007)
    for y, x, r in ((-1.35,1.72,.055),(-1.9,2.2,.05),(-2.35,2.7,.05),(-2.6,3.15,.045),(-2.8,3.5,.04),(-2.75,1.72,.055),(-3.1,2.7,.045),(-2.05,1.3,.05),(-.9,.1,.04)): m.circ(y, x, r)
    for y0, y1, x0, x1 in ((-1.55,-1.85,1.55,1.75),(-2.2,-2.45,1.98,2.2),(-2.62,-2.86,2.48,2.7)): m.rect(y0, x0, y1, x1, .05)
    for l in ([(-5.35,.96),(-6.15,2.1),(-6.75,2.74)], [(-6.15,.96),(-6.55,2.0),(-6.9,2.76)], [(-4.85,1.2),(-7.1,1.2)], [(-5.35,1.75),(-7.1,1.75)], [(-5.85,2.3),(-7.1,2.3)]): m.line(l, .0045)
    m.line([(4.71, 0), (4.71, .62)], .007); m.rect(4.60, .02, 4.44, .20, .02); m.rect(4.05, .30, 3.72, .46, .03)
    m.save('af_top.png')
    # ---- bottom (one half, mirrored)
    m = Map(W, H, PH); m.line([(4.71, 0), (4.71, .62)], .007)
    for y in (4.36, 3.98, 3.50, 3.02, 2.72): m.line([(y, 0), (y, .75)])
    for y0, y1, x0, x1 in ((4.30,4.02,.06,.24),(4.28,4.05,.28,.40),(3.90,3.58,.05,.30),(3.42,3.10,.05,.30),(3.40,3.12,.36,.50)): m.rect(y0, x0, y1, x1)
    m.circ(4.18, .15, .06, 10); m.circ(3.74, .42, .05)
    m.line([(1.96, 0), (1.96, .10), (1.90, .19), (1.60, .212), (1.1, .212), (.72, .195), (.65, .11), (.65, 0)], .011, 255, .05)     # nose gear door
    for y in (1.15, .62, .25, -.12): m.line([(y, .215 if y > .7 else 0), (y, .95)])
    for y0, y1, x0, x1 in ((1.85,1.45,.36,.58),(1.35,1.18,.32,.55),(.55,.30,.12,.34),(.55,.30,.42,.62),(.18,-.06,.12,.40)): m.rect(y0, x0, y1, x1)
    m.line([(-.22, .10), (-.30, .52), (-.42, .74), (-1.55, .80), (-1.86, .66), (-1.98, .40), (-2.0, .10), (-.22, .10)], .011, 255, .05)          # main gear doors
    m.line([(-.22, .10), (-2.0, .10)], .009, 255); m.line([(-1.1, .11), (-1.1, .78)], .0045); m.line([(-.62, .74), (-.62, 1.40)], .0045); m.line([(-1.72, .74), (-1.72, 1.40)], .0045)
    for y in (-2.12, -2.55, -3.02, -3.55, -4.2, -4.92, -5.58, -5.98): m.line([(y, 0), (y, 1.12)])
    for x in (.22, .46): m.line([(-2.12, x), (-5.98, x)], .0045)
    m.line([(-2.12, .72), (-5.98, .74)]); m.line([(-3.32, .085), (-5.62, .085)], .008, 255, .05)
    for y0, y1, x0, x1 in ((-2.2,-2.48,.26,.42),(-2.62,-2.95,.50,.68),(-3.1,-3.45,.26,.42),(-3.66,-4.1,.25,.43),(-4.3,-4.8,.50,.68),(-5.65,-5.9,.26,.44),(-2.7,-2.95,.1,.2),(-4.98,-5.52,.22,.44)): m.rect(y0, x0, y1, x1)
    m.line([(-.08, 1.46), (-2.85, 1.46)], .006)
    for f in (.34, .50, .64): m.line([sp(f, 1.48), sp(f+.02, 3.0), sp(f+.05, 4.68)], .0045, 225)
    for x in (1.70, 2.25, 2.62, 3.35, 3.68, 4.15, 4.5): m.line([(HLE(x), x), (HFL(x) if x < 3.68 else -3.75, x)], .0045, 225)
    m.line([(HLE(1.47), 1.47), (HLE(4.68), 4.68)], .007); m.line([(HFL(1.14), 1.14), (HFL(3.67), 3.67)], .007)
    for x, y0, y1 in ((1.98, -1.75, -3.05), (3.05, -2.25, -3.1), (4.0, -2.75, -3.5)): m.rect(y0, x-.055, y1, x+.055, .05, .0065, .06); m.circ(y0-.25, x, .025, 0); m.circ(y1+.25, x, .025, 0)
    for y, x, r in ((-1.45,1.62,.05),(-2.45,2.42,.05),(-2.7,3.5,.045),(-.9,1.28,.05),(-2.35,1.28,.05)): m.circ(y, x, r)
    for l in ([(-5.35,.96),(-6.15,2.1),(-6.75,2.74)], [(-6.15,.96),(-6.55,2.0),(-6.9,2.76)], [(-4.85,1.2),(-7.1,1.2)], [(-5.35,1.75),(-7.1,1.75)], [(-5.85,2.3),(-7.1,2.3)]): m.line(l, .0045)
    m.save('af_bot.png')
    # ---- sides: right in the upper half, left in the lower half
    HS = int((SZ1-SZ0)*k); PS = [lambda y, z, o=h*HS: ((y-L0)*k, o+(SZ1-z)*k) for h in (0, 1)]; m = Map(W, 2*HS, PS[0])
    SD = [[(289,317),(289,389)],[(345,305),(345,390)],[(397,331),(397,386)],[(523,303),(523,350)],[(669,270),(669,350)],[(782,313),(782,338)],[(840,287),(840,340)],[(958,287),(958,338)],[(1038,290),(1038,338)],[(1128,240),(1128,290)],[(1221,290),(1221,420)],[(1227,230),(1227,290)],[(1273,290),(1273,415)],[(1345,290),(1345,418)],
      [(289,331),(345,322)],[(289,360),(345,360)],[(669,283),(824,293),(958,295)],[(1128,260),(1227,260)]]
    for hf in (0, 1):
        m.P = PS[hf]; sg = 1 if hf == 0 else -1
        for l in SD: m.line(px(l, _sl))
        m.line([(4.71, -.42), (4.71, .45)], .007); m.line([(4.15, .43), (3.6, .43), (2.9, .455), (2.2, .50), (1.75, .57)], .0065, 235); m.line([(1.75, .57), (1.68, .40), (1.62, .28)]); m.line([(3.4, .16), (2.4, .20), (1.2, .22), (0, .20)])
        for y in (2.42, 1.10, .45, -.2, -.85, -1.5, -2.1, -2.75, -3.4, -4.0, -4.6, -5.2, -5.75): m.line([(y, .14), (y, .60 if y < 1 else .42)], .0045)
        m.line([(.6, .50), (-1.2, .47), (-3.2, .46), (-5.9, .44)], .0045)
        m.line([(YS-.004, -1.05), (YS-.004, -.03)], .006); m.line([(2.12, -1.0), (2.16, -.40)], .0045)
        for y in (.55, .05, -.45, -1.25, -2.05, -2.55, -3.02, -3.55, -4.2, -4.92, -5.58): m.line([(y, -1.0), (y, -.12)], .0045)
        m.line([(1.95, -.72), (.55, -.70), (-.45, -.62)], .0045); m.line([(-2.05, -.42), (-3.4, -.38), (-5.9, -.30)], .0045); m.line([(-2.05, -.66), (-4.2, -.60), (-5.9, -.50)], .0045); m.line([(-.30, -.52), (-.42, -.74), (-1.55, -.80), (-1.86, -.66)], .010, 255, .05)
        for y0, y1, z0, z1 in ((4.62,4.40,-.05,.08),(4.02,3.72,.20,.34),(3.62,3.30,-.02,.10),(3.0,2.7,.20,.34),(2.62,2.45,.26,.36),(1.45,1.2,.36,.52),(.95,.60,.28,.42),(.30,-.05,.26,.42),(-1.0,-1.35,.24,.40),(-1.65,-1.95,.24,.40),(-2.9,-3.2,.24,.40),(-3.55,-3.85,.24,.42),(-4.7,-5.05,.22,.40),
                               (1.05,.70,-.60,-.40),(1.72,1.36,-.92,-.78),(.40,.12,-.90,-.74),(-.02,-.35,-.42,-.24),(-2.15,-2.45,-.60,-.46),(-2.66,-2.92,-.34,-.18),(-3.15,-3.42,-.58,-.42),(-3.66,-4.05,-.34,-.16),(-4.32,-4.7,-.52,-.34),(-5.02,-5.4,-.26,-.12)): m.rect(y0, z0, y1, z1, .028)
        for y, z, r in ((4.16,.02,.05),(3.18,.27,.035),(.2,-.55,.05),(-.7,-.28,.045),(-3.9,-.48,.04),(1.52,-.60,.035)): m.circ(y, z, r)
        m.rect(3.98, -.19, 3.80, -.12, .02) if sg > 0 else m.rect(3.60, -.21, 3.36, -.13, .02)
    m.save('af_side.png')
    # ---- tail
    WK = int((TY1-TY0)*k); m = Map(WK, int((TZ1-TZ0)*k), lambda y, z: ((y-TY0)*k, (TZ1-z)*k)); LEz, TEz = (lambda z: -4.395-(z-1.235)*1.066), (lambda z: -6.724-(z-1.19)*.431); HR = lambda z: -5.62-(z-.67)*.6446
    m.line([(-3.3, 1.0), (-4.45, 1.235), (-6.85, 1.247)], .007); m.line([(LEz(1.25)-.14, 1.25), (LEz(3.2)-.10, 3.2)], .005); m.line([(HR(1.25), 1.25), (HR(3.0), 3.0)], .008); m.line([(LEz(3.0), 3.0), (TEz(3.0), 3.0)], .006)
    for f in (.36, .62): m.line([(LEz(1.25)+(HR(1.25)-LEz(1.25))*f, 1.25), (LEz(3.0)+(HR(3.0)-LEz(3.0))*f, 3.0)], .0045, 225)
    for z in (1.62, 2.02, 2.42, 2.76): m.line([(LEz(z)-.13, z), (HR(z), z)], .0045, 225)
    for z in (1.9, 2.5): m.line([(HR(z), z), (TEz(z), z)], .0045)
    for z in (1.42, 2.2, 2.75): y = HR(z); m.rect(y+.10, z-.05, y-.02, z+.05, .02)
    m.line([(-3.5, .9), (-3.5, 1.0)]); m.line([(-4.9, .9), (-4.9, 1.24)]); m.line([(-6.05, .9), (-6.05, 1.24)]); m.rect(-5.1, 1.02, -5.4, 1.16); m.circ(-6.4, 1.05, .05); m.circ(HR(1.7)-.25, 1.7, .055); m.save('af_tail.png')
    # ---- markings
    K = k; F = lambda s: ImageFont.truetype(ft, max(8, int(s*K)))
    def words(im, P, sg, y, z, s, h, col, sx=1.):
        f = F(h/.73); b = f.getbbox(s); t = Image.new('RGBA', (b[2]+16, b[3]+16), (*col[:3], 0)); ImageDraw.Draw(t).text((8, 4), s, font=f, fill=col); t = t.crop(t.getbbox()); t = t.resize((max(1, int(t.width*sx)), t.height), Image.LANCZOS)
        if sg < 0: t = t.transpose(Image.FLIP_LEFT_RIGHT)
        u, v = P(y, z); im.alpha_composite(t, (max(0, int(u-t.width/2)), max(0, int(v-t.height/2))))
    # the maps run nose to the right, so the right side of the aircraft reads normally and the left side is drawn mirrored
    c = Image.new('RGBA', (W, 2*int((SZ1-SZ0)*K)), (120, 120, 116, 0)); d = ImageDraw.Draw(c); HK = int((SZ1-SZ0)*K)
    lt, dk, rd, yl = (208, 208, 200, 235), (24, 26, 26, 225), (176, 34, 26, 235), (204, 176, 64, 235)
    for hf in (0, 1):
        sg = 1 if hf == 0 else -1; P = lambda y, z, o=hf*HK: ((y-L0)*K, o+(SZ1-z)*K); T = lambda *a, **q: words(c, P, sg, *a, **q)
        T(4.46, -.02, '016', .105, lt); T(3.24, .245, 'RESCUE', .042, dk); a = [P(*q) for q in ((3.46, .285), (3.02, .285), (3.02, .325), (2.90, .245), (3.02, .165), (3.02, .205), (3.46, .205), (3.46, .285))]; d.line(a, fill=yl, width=max(2, int(.007*K)), joint='curve')
        for i, s in enumerate(('1. PUSH BUTTON TO OPEN DOOR', '2. PULL HANDLE OUT 6 FEET', '   TO JETTISON CANOPY')): T(2.60, .225-i*.030, s, .017, dk)
        a = [P(*q) for q in ((2.02, .50), (1.86, .50), (1.94, .36))]; d.polygon(a, fill=(176, 34, 26, 215)); d.line(a+[a[0]], fill=lt, width=max(2, int(.006*K))); T(1.94, .478, 'EJECTION', .014, lt); T(1.94, .456, 'SEAT', .014, lt)
        a = [P(*q) for q in ((1.66, -.56), (1.36, -.56), (1.51, -.82))]; d.line(a+[a[0]], fill=rd, width=int(.014*K), joint='curve'); T(1.51, -.615, 'JET', .034, rd); T(1.51, -.665, 'INTAKE', .026, rd); T(1.51, -.700, 'DANGER', .015, rd)
        T(.72, .10, 'NO STEP', .026, dk); T(-1.45, .13, 'NO STEP', .026, dk); T(-3.12, .30, 'FUEL VENT', .018, dk); T(-.52, -.33, 'GROUND HERE', .014, dk); T(-2.3, -.53, 'HYDRAULIC FLUID', .014, dk); T(-3.86, -.25, 'ENGINE OIL', .014, dk); T(.88, -.50, 'ECS ACCESS', .014, dk); T(-4.5, -.43, 'FIRE ACCESS', .018, rd)
        for y, z in ((3.68, -.06), (1.15, .40), (-.6, .30), (-2.9, -.26), (-4.86, .31)): u, v = P(y, z); q = .022*K; d.ellipse((u-q, v-q, u+q, v+q), outline=dk, width=2); d.line((u-q, v, u+q, v), fill=dk, width=2); d.line((u, v-q, u, v+q), fill=dk, width=2)
        d.line([P(-4.94, -.72), P(-4.94, .42)], fill=(176, 34, 26, 150), width=max(2, int(.010*K)))
    c.save(TX+'af_marks.png')
    c = Image.new('RGBA', (int((TY1-TY0)*K), 2*int((TZ1-TZ0)*K)), (*lt[:3], 0)); HK2 = int((TZ1-TZ0)*K)
    for hf in (0, 1):
        sg = 1 if hf == 0 else -1; P = lambda y, z, o=hf*HK2: ((y-TY0)*K, o+(TZ1-z)*K); words(c, P, sg, -6.12, 2.32, 'VR', .42, lt); words(c, P, sg, -5.70, 1.62, '016', .30, lt)
    c.save(TX+'af_tailmarks.png')

# =============================================================================================== materials
class Nd:
    def __init__(s, m): s.t = m.node_tree; s.t.nodes.clear()
    def __call__(s, typ, _in=None, **kw):
        n = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            if hasattr(v, 'is_output'): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    def math(s, op, a, b=0., clamp=False): return s('ShaderNodeMath', {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        n = s('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'is_output'): s.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v if not isinstance(v, tuple) or len(v) == 4 else (*v, 1)
        return n.outputs[2]
    def rng(s, v, a, b, c=0., d=1.): return s('ShaderNodeMapRange', {0: v, 1: a, 2: b, 3: c, 4: d}).outputs[0]
    def attr(s, name, out=2): return s('ShaderNodeAttribute', attribute_name=name).outputs[out]
    def scale(s, c, f): return s('ShaderNodeVectorMath', {0: c, 'Scale': f}, operation='SCALE').outputs[0]
    def noise(s, P, sc, det=4., stretch=None, off=0., ro=.55):
        if off: P = s('ShaderNodeVectorMath', {0: P, 1: (off, off*.7, off*1.3)}, operation='ADD').outputs[0]
        if stretch: P = s('ShaderNodeVectorMath', {0: P, 1: stretch}, operation='MULTIPLY').outputs[0]
        return s('ShaderNodeTexNoise', {'Vector': P, 'Scale': sc, 'Detail': det, 'Roughness': ro}).outputs[0]
    def bsdf(s, **I): return s('ShaderNodeBsdfPrincipled', {k.replace('_', ' '): v for k, v in I.items()}).outputs[0]
    def out(s, sh): s('ShaderNodeOutputMaterial', {0: sh})
def new(name): m = bpy.data.materials.new(name); return m, Nd(m)
def simple(name, col, rough=.5, metal=0., var=.25, scale=9., emis=None, spec=.5, bump=0., stretch=None):
    m, n = new(name); P = n.attr('P0', 1); v = n.noise(P, scale, 5., stretch); c = n.scale((*col,), n.rng(v, .3, .7, 1-var, 1+var*.6)); I = dict(Base_Color=c, Roughness=n.rng(v, .3, .7, min(1, rough+.10), max(.02, rough-.06)), Metallic=metal, Specular_IOR_Level=spec)
    if emis: I['Emission_Color'] = (*emis[0], 1); I['Emission_Strength'] = emis[1]
    if bump: I['Normal'] = n('ShaderNodeBump', {'Strength': bump, 'Distance': .002, 'Height': v}).outputs[0]
    n.out(n.bsdf(**I)); return m
def img(name, colour=False):
    i = bpy.data.images.get(name) or bpy.data.images.load(TX+name); i.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; i.alpha_mode = 'STRAIGHT' if colour else 'CHANNEL_PACKED'
    if not i.packed_file: i.pack()
    return i
def paint(name='F16 Paint', scheme=1., plain=False):
    """scheme node: 1 = green/grey/sand camouflage, 0 = two-tone grey"""
    m, n = new(name); P = n.attr('P0', 1); M = n.math; X, Y, Z = n('ShaderNodeSeparateXYZ', {0: P}).outputs; nz = n('ShaderNodeSeparateXYZ', {0: n.attr('N0', 1)}).outputs[2]; wear = n.attr('wear'); ax = M('ABSOLUTE', X); left = M('LESS_THAN', X, 0.)
    sv = n('ShaderNodeValue', label='Scheme (1 camouflage, 0 two-tone grey)', name='Scheme'); sv.outputs[0].default_value = scheme; sch = sv.outputs[0]
    tail = M('MULTIPLY', M('GREATER_THAN', Z, 1.246), M('LESS_THAN', Y, -2.2)); flat = M('MULTIPLY', n.rng(M('ABSOLUTE', nz), .56, .64), M('SUBTRACT', 1., tail)); up = M('GREATER_THAN', nz, 0.)
    u = M('DIVIDE', M('SUBTRACT', Y, L0), L1-L0); vh = M('SUBTRACT', 1., M('DIVIDE', ax, HX)); vs = M('ADD', M('DIVIDE', M('SUBTRACT', Z, SZ0), 2*(SZ1-SZ0)), M('MULTIPLY', M('SUBTRACT', 1., left), .5)); ut = M('DIVIDE', M('SUBTRACT', Y, TY0), TY1-TY0); vt = M('DIVIDE', M('SUBTRACT', Z, TZ0), TZ1-TZ0); vt2 = M('ADD', M('MULTIPLY', vt, .5), M('MULTIPLY', M('SUBTRACT', 1., left), .5))
    T = lambda im, a, b, c=False: n('ShaderNodeTexImage', {0: n('ShaderNodeCombineXYZ', {0: a, 1: b}).outputs[0]}, image=img(im, c), extension='EXTEND', interpolation='Cubic' if c else 'Linear')
    def pick(o):
        t, b, s, k = (q.outputs[o] for q in tex); f = lambda w, a, c: n('ShaderNodeMix', {0: w, 2: a, 3: c}).outputs[0] if o else n.mix(w, a, c); return f(tail, f(flat, s, f(up, b, t)), k)
    tex = [T('af_top.png', u, vh), T('af_bot.png', u, vh), T('af_side.png', u, vs), T('af_tail.png', ut, vt)]; rgb = n('ShaderNodeSeparateColor', {0: pick(0)}).outputs; line, riv, tone = rgb; grime = pick(1)
    step = lambda v, a, b=.008: n.rng(v, a-b, a+b); nse = lambda s, d, w=0.: n.noise(P, s, d, None, w)
    edge = n.scale(n('ShaderNodeVectorMath', {0: (0, 0, 0)}).outputs[0], 1.)
    camo = n.mix(step(nse(.62, 1.6, 3.1), .50), (.066, .075, .078), (.078, .097, .049)); camo = n.mix(step(nse(.70, 1.6, 17.3), .575), camo, (.250, .225, .160)); camo = n.mix(step(nse(.95, 1.4, 41.), .635), camo, (.037, .041, .040))
# greys of a US Air Force Block 52: dark on the spine, behind the cockpit and on the wings, medium on nose, sides, fin and tailplanes, light underneath
    wob = M('MULTIPLY', M('SUBTRACT', nse(.55, 1., 7.), .5), .34); Yw = M('ADD', Y, wob); zb = M('ADD', M('ADD', .10, n.rng(Yw, 2.05, 3.15, 0., .95)), n.rng(Yw, -3.2, -5.2, 0., .42)); body = step(M('SUBTRACT', M('ADD', Z, M('MULTIPLY', wob, .35)), zb), 0., .012); wing = M('MULTIPLY', step(ax, .78, .02), M('GREATER_THAN', Y, -4.35)); dk = M('MULTIPLY', M('MAXIMUM', body, wing), M('SUBTRACT', 1., M('MULTIPLY', M('GREATER_THAN', Z, .95), M('LESS_THAN', Y, -2.2)))); dk = M('MULTIPLY', dk, M('SUBTRACT', 1., M('MULTIPLY', step(ax, .78, .02), M('LESS_THAN', Y, -4.35))))
    blk = M('MULTIPLY', step(M('ADD', M('SUBTRACT', M('MULTIPLY', Y, -1.), M('MULTIPLY', M('SUBTRACT', .6, Z), 1.35)), M('MULTIPLY', wob, .3)), 4.95, .02), M('MULTIPLY', M('LESS_THAN', Z, .665), M('LESS_THAN', ax, .62))); grey = n.mix(dk, (.178, .195, .205), (.082, .092, .103)); grey = n.mix(blk, grey, (.026, .028, .031));          # blk: heat-stained skin over the engine
    upc = n.mix(sch, grey, camo); low = (.270, .290, .304)
    under = M('MAXIMUM', n.rng(M('ADD', nz, M('MULTIPLY', M('SUBTRACT', nse(1.1, 2., 5.), .5), .16)), -.30, -.24), M('MULTIPLY', M('GREATER_THAN', Z, .95), M('LESS_THAN', Y, -2.2))); col = n.mix(under, low, upc); col = n.mix(step(Y, 4.71, .002), col, (.158, .171, .176)); col = n.mix(M('MULTIPLY', M('GREATER_THAN', Y, 6.36), 1.), col, (.120, .126, .128))
    mk1, mk2 = T('af_marks.png', u, vs, True), T('af_tailmarks.png', ut, vt2, True); worn = n.rng(nse(38., 5.), .36, .46); side = M('MULTIPLY', M('SUBTRACT', 1., flat), M('SUBTRACT', 1., tail)); wm = n.rng(nse(26., 6., 3.), .34, .42, .35, .92)
    col = n.mix(M('MULTIPLY', M('MULTIPLY', mk1.outputs[1], side), wm), col, n.mix(sch, (.045, .048, .052), mk1.outputs[0])); col = n.mix(M('MULTIPLY', M('MULTIPLY', mk2.outputs[1], tail), wm), col, n.mix(sch, (.034, .037, .041), mk2.outputs[0]))
    mk3 = T('af_topmarks.png', M('DIVIDE', M('SUBTRACT', Y, MARK[0]), MARK[1]-MARK[0]), M('DIVIDE', M('ADD', X, MARK[2]), 2*MARK[2]), True); on = M('MULTIPLY', M('MULTIPLY', M('GREATER_THAN', nz, .3), M('LESS_THAN', ax, MARK[2])), M('MULTIPLY', M('GREATER_THAN', Y, MARK[0]), M('LESS_THAN', Y, MARK[1]))); col = n.mix(M('MULTIPLY', M('MULTIPLY', mk3.outputs[1], on), M('MULTIPLY', wm, .9)), col, mk3.outputs[0])
    # age: tone per panel, sun fade, aft-running streaks, grime off the grooves, touch-up patches
    stk = n.noise(P, 2.4, 8., (2.6, .16, 2.6)); fine = n.noise(P, 17., 7.); med = n.noise(P, 1.6, 6., None, 9.); f = M('MULTIPLY', n.rng(tone, 0., 1., .86, 1.13), n.rng(stk, .32, .70, .85, 1.09)); f = M('MULTIPLY', f, n.rng(fine, .30, .70, .92, 1.07)); f = M('MULTIPLY', f, n.rng(med, .30, .70, .90, 1.08)); col = n.scale(col, f)
    col = n.mix(M('MULTIPLY', n.rng(med, .45, .75), .16), col, n.scale(col, 1.55)); col = n.mix(M('MULTIPLY', grime, n.rng(up, 0., 1., .27, .40)), col, (.030, .027, .023)); patch_ = M('MULTIPLY', step(nse(2.6, 1.0, 77.), .665, .006), .5); col = n.mix(patch_, col, n.scale(col, .80))
    # soot: gun gas behind the port on the left strake, starter exhaust, engine bay, fluids along the keel
    def blob(cx, cy, cz, sx, sy, sz): d = n('ShaderNodeVectorMath', {0: n('ShaderNodeVectorMath', {0: P, 1: (cx, cy, cz)}, operation='SUBTRACT').outputs[0], 1: (1/sx, 1/sy, 1/sz)}, operation='MULTIPLY').outputs[0]; return n.rng(n('ShaderNodeVectorMath', {0: d}, operation='LENGTH').outputs[1], 0., 1., 1., 0.)
    brk = n.rng(stk, .25, .62, .45, 1.1); soot = M('MULTIPLY', M('ADD', M('MULTIPLY', blob(-.78, 1.42, .19, .30, .95, .20), .75), M('ADD', M('MULTIPLY', blob(.35, -2.95, -.85, .17, .90, .16), .8), M('MULTIPLY', n.rng(Y, -5.2, -6.2), .55))), brk); keel = M('MULTIPLY', M('MULTIPLY', n.rng(nz, -.75, -.97), n.rng(stk, .46, .66)), n.rng(Y, 1.2, -1.5, 0., .55)); col = n.mix(M('MINIMUM', M('ADD', soot, keel), .82), col, (.017, .016, .015))
    # grooves and fasteners
    col = n.mix(M('MULTIPLY', line, .62), col, (.020, .020, .020)); sp = n('ShaderNodeSeparateColor', {0: n('ShaderNodeTexWhiteNoise', {0: n('ShaderNodeVectorMath', {0: P, 1: (31., 31., 31.)}, operation='MULTIPLY').outputs[0]}).outputs[1]}).outputs[0]
    hw = n.rng(nse(3.3, 3., 21.), .40, .62); col = n.mix(M('MULTIPLY', riv, n.rng(hw, 0., 1., .42, .10)), col, (.024, .023, .022))
    # bare metal: sharp leading edges, scuffs, worn fastener heads and panel edges
    chip = nse(60., 7., 2.); cmask = M('MULTIPLY', step(M('ADD', M('MULTIPLY', wear, .43), M('MULTIPLY', n.noise(P, 24., 8., (1., .6, 1.), 5., .7), .62)), .66, .035), n.rng(wear, .02, .12)); scr = M('MULTIPLY', step(chip, .665, .012), n.rng(med, .50, .66)); rb = M('MULTIPLY', M('MULTIPLY', riv, hw), step(chip, .56, .03)); bare = M('MINIMUM', M('ADD', cmask, M('ADD', M('MULTIPLY', scr, .28), M('MULTIPLY', rb, .7))), 1.)
    col = n.mix(bare, col, (.40, .395, .385)); rough = M('ADD', n.rng(stk, .3, .7, .62, .47), n.rng(fine, .3, .7, .05, -.05)); rough = n('ShaderNodeMix', {0: bare, 2: rough, 3: .36}).outputs[0]
    h = M('SUBTRACT', M('MULTIPLY', rb, 0.), M('ADD', line, M('MULTIPLY', riv, .30))); bp = n('ShaderNodeBump', {'Strength': .75, 'Distance': .0022, 'Height': h}).outputs[0]; bp = n('ShaderNodeBump', {'Strength': .16, 'Distance': .012, 'Height': M('ADD', n.noise(P, 3.6, 1.5, (1., .7, 1.)), M('MULTIPLY', tone, .10)), 'Normal': bp}).outputs[0]
    sh = n.bsdf(Base_Color=col, Roughness=rough, Metallic=M('MULTIPLY', bare, .9), Specular_IOR_Level=.38, Coat_Weight=.04, Coat_Roughness=.35, Normal=bp)
    n.out(n('ShaderNodeMixShader', {0: n('ShaderNodeNewGeometry').outputs['Backfacing'], 1: sh, 2: n.bsdf(Base_Color=(.030, .034, .028, 1), Roughness=.8)}).outputs[0]); return m   # dark primer inside the skin
def heat(name, base, hotc, y0, y1, rough=.42, metal=.9, streak=(18., .5, 18.), blue=0., soot=.5):
    """high-temperature alloy: per-part tone, streaks along the flow, straw/blue tint, soot towards the exit"""
    m, n = new(name); M = n.math; P = n.attr('P0', 1); Y = n('ShaderNodeSeparateXYZ', {0: P}).outputs[1]; r = n.attr('rnd'); s = n.noise(P, 1., 7., streak); b = n.noise(P, 7., 6., None, 4.); t = n.rng(Y, y0, y1); c = n.mix(n.rng(b, .35, .65), base, hotc); c = n.scale(c, M('MULTIPLY', n.rng(r, 0., 1., .68, 1.22), n.rng(s, .3, .7, .66, 1.18)))
    if blue:
        w = M('ADD', M('MULTIPLY', Y, 3.9), M('MULTIPLY', b, 1.5)); rp = n('ShaderNodeValToRGB', {0: M('FRACT', w)}); e = rp.color_ramp.elements; e[0].color = (.34, .29, .20, 1); e[1].color = (.33, .28, .20, 1); e[1].position = 1.
        for p, q in ((.18, (.40, .25, .10)), (.36, (.24, .12, .16)), (.52, (.09, .14, .30)), (.70, (.20, .30, .36)), (.86, (.36, .33, .27))): x = e.new(p); x.color = (*q, 1)
        c = n.mix(M('MULTIPLY', n.rng(s, .3, .62), blue), c, rp.outputs[0])
    c = n.mix(M('MULTIPLY', M('MULTIPLY', t, n.rng(s, .28, .62)), soot), c, (.012, .011, .011)); n.out(n.bsdf(Base_Color=c, Roughness=n.rng(s, .3, .7, rough+.12, rough-.08), Metallic=metal, Normal=n('ShaderNodeBump', {'Strength': .25, 'Distance': .002, 'Height': M('ADD', s, M('MULTIPLY', b, .6))}).outputs[0])); return m
def glass():
    m, n = new('F16 Canopy glass'); lw = n('ShaderNodeLayerWeight', {0: .5}).outputs['Facing']; f = n.math('ADD', .035, n.math('MULTIPLY', n.math('POWER', lw, 3.6), .62)); f = n.math('MULTIPLY', f, n.math('SUBTRACT', 1., n('ShaderNodeLightPath').outputs['Is Shadow Ray'])); f = n.math('MULTIPLY', f, n.math('SUBTRACT', 1., n.math('MULTIPLY', n('ShaderNodeNewGeometry').outputs['Backfacing'], .80)))     # seen from inside the glass mirrors much less, so sunlit straps and lettering do not float in the picture
    tint = n.mix(n.math('POWER', lw, 2.8), (.968, .955, .915), (.82, .765, .65)); n.out(n('ShaderNodeMixShader', {0: f, 1: n('ShaderNodeBsdfTransparent', {0: tint}).outputs[0], 2: n('ShaderNodeBsdfGlossy', {0: (1., .92, .78, 1), 'Roughness': .004}).outputs[0]}).outputs[0]); return m
def nzuv(n, P, own=True):
    """position on the nozzle in the shader: u in petals round it, s aft of the fuselage end. own: P in table space, else in aircraft space"""
    M = n.math; X, Y, Z = n('ShaderNodeSeparateXYZ', {0: P}).outputs; y = M('ADD', M('MULTIPLY', Y, KY), DY) if own else Y; s = M('DIVIDE', M('SUBTRACT', NY, y), NK)
    return M('SUBTRACT', M('MULTIPLY', M('ARCTAN2', M('SUBTRACT', Z, NZ), X), NP/(2*pi)), NP/4-2*NP), s
def ramp(n, v, stops, mode='LINEAR'):
    rp = n('ShaderNodeValToRGB', {0: v}); cr = rp.color_ramp; cr.interpolation = mode; e = cr.elements; e[0].position, e[1].position = stops[0][0], stops[-1][0]; e[0].color, e[1].color = (*stops[0][1], 1), (*stops[-1][1], 1)
    for p, c in stops[1:-1]: x = e.new(p); x.color = (*c, 1)
    return rp.outputs[0]
def petal():
    """outer petals: grey bare metal, every petal a little different, soft straw, brown and blue heat tint, streaks; the folded lap is duller"""
    m, n = new('F16 Nozzle flaps'); M = n.math; P = n.attr('P0', 1); u, s = nzuv(n, P); r, w = n.attr('rnd'), n.attr('wear'); st = n.noise(P, 1., 7., (20., 1.1, 20.)); b = n.noise(P, 5.5, 5., (1., .7, 1.), 4.); f = n.noise(P, 34., 6., (1., .5, 1.), 9.); rp = n.noise(P, 1., 3., (5., 34., 5.), 2.)
    c = ramp(n, r, ((0, (.40, .385, .36)), (.25, (.47, .44, .385)), (.42, (.40, .39, .375)), (.60, (.43, .375, .28)), (.72, (.345, .335, .325)), (.86, (.44, .41, .36)), (1, (.40, .325, .215))))
    c = n.mix(M('MULTIPLY', n.rng(b, .48, .72), .60), c, (.33, .245, .150)); c = n.mix(M('MULTIPLY', n.rng(b, .44, .28), .50), c, (.27, .315, .37)); c = n.scale(c, M('MULTIPLY', n.rng(st, .3, .7, .84, 1.10), n.rng(f, .3, .7, .93, 1.06)))
    c = n.scale(c, M('MULTIPLY', n.rng(s, .318, .350, .62, 1.), n.rng(s, .90, .985, 1., .80))); c = n.mix(M('MULTIPLY', M('GREATER_THAN', w, .9), .85), c, n.mix(1., c, (.40, .435, .485), 'MULTIPLY'))
    c = n.mix(M('MULTIPLY', n.rng(M('ADD', M('MULTIPLY', w, .5), M('MULTIPLY', st, .6)), .52, .85), .35), c, (.030, .027, .025)); sc = M('MULTIPLY', n.rng(n.noise(P, 1., 4., (90., 9., 90.), 6.), .685, .70), .30); c = n.mix(sc, c, (.60, .57, .52)); c = n.scale(c, .58)
    h = M('ADD', M('ADD', M('MULTIPLY', rp, .9), M('MULTIPLY', st, .30)), M('MULTIPLY', f, .10)); n.out(n.bsdf(Base_Color=c, Roughness=M('ADD', n.rng(st, .3, .7, .50, .36), M('MULTIPLY', w, .06)), Metallic=.88, Normal=n('ShaderNodeBump', {'Strength': .30, 'Distance': .0035, 'Height': h}).outputs[0])); return m
def worn(name, a, b):
    """stencil paint, fresh on some petals and nearly gone on others"""
    m, n = new(name); P = n.attr('P0', 1); c = n.mix(n.rng(n.noise(P, 3.1, 1., None, 11.), .40, .62), a, b); c = n.mix(n.rng(n.noise(P, 70., 5.), .54, .66, 0., .6), c, (.31, .295, .27)); n.out(n.bsdf(Base_Color=c, Roughness=.52, Metallic=.45)); return m
def shroud():
    """heat-coloured shroud: grey, straw, blue, gold and brown bands round the nozzle, blotched"""
    m, n = new('F16 Nozzle shroud'); M = n.math; P = n.attr('P0', 1); u, s = nzuv(n, P); st = n.noise(P, 1., 6., (7., 3., 7.)); b = n.noise(P, 2.1, 4., None, 5.); f = n.noise(P, 26., 6., (1., .6, 1.)); v = M('ADD', M('MULTIPLY', s, 3.70), M('ADD', M('MULTIPLY', M('SUBTRACT', st, .5), .62), M('MULTIPLY', M('SUBTRACT', b, .5), .75)))
    c = ramp(n, v, ((0, (.40, .385, .36)), (.10, (.42, .39, .33)), (.20, (.42, .375, .29)), (.32, (.35, .355, .345)), (.44, (.265, .325, .375)), (.56, (.355, .385, .395)), (.68, (.41, .375, .30)), (.80, (.385, .315, .215)), (.90, (.295, .250, .235)), (1, (.36, .335, .305))))
    c = n.scale(c, M('MULTIPLY', n.rng(st, .3, .7, .85, 1.10), n.rng(f, .3, .7, .90, 1.06))); sp = M('MULTIPLY', n.rng(n.noise(P, 60., 3., (1., .6, 1.), 7.), .66, .70), n.rng(b, .42, .60)); c = n.mix(M('MULTIPLY', sp, .55), c, (.19, .11, .055)); c = n.mix(M('MULTIPLY', n.rng(s, .02, .0), .7), c, (.05, .047, .044))
    n.out(n.bsdf(Base_Color=c, Roughness=n.rng(st, .3, .7, .40, .26), Metallic=.92, Normal=n('ShaderNodeBump', {'Strength': .22, 'Distance': .004, 'Height': M('ADD', st, M('MULTIPLY', f, .15))}).outputs[0])); return m
def flaplay(n, u, s):
    """layout of the gas side: distance from the middle of the flap (0..1 at its edge, above that the seal), rows of small dents along both sides"""
    M = n.math; x = M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('ADD', u, .96)), .5)); q = M('DIVIDE', x, .32); d = M('MULTIPLY', M('MULTIPLY', n.rng(M('ABSOLUTE', M('SUBTRACT', q, .64)), .24, .06), n.rng(M('COSINE', M('MULTIPLY', s, 2*pi/.0195)), -.3, 1.2)), M('MULTIPLY', M('GREATER_THAN', s, .56), M('LESS_THAN', s, 1.02))); return q, d
def innermat():
    """gas side of the nozzle: coated flaps from sand to orange-brown, every one a little different, with soft streaks along them and darker seals in between; browner and darker towards the throat. After photos of F-16s with an F100 engine (a Belgian one from behind, f-16.net "Engine details" aaj; one on a stand from the side)"""
    m, n = new('F16 Nozzle liner'); M = n.math; P = n.attr('P0', 1); u, s = nzuv(n, P); r = n.attr('rnd'); q, d = flaplay(n, u, s); seal = M('GREATER_THAN', q, 1.); fw = M('LESS_THAN', s, .506); st = n.noise(P, 1., 7., (26., 2.2, 26.)); b = n.noise(P, 1., 5., (13., 3.6, 13.), 3.); f = n.noise(P, 45., 6., (1., .5, 1.))
    c = n.mix(seal, n.mix(r, (.50, .365, .235), (.36, .215, .120)), n.mix(r, (.150, .130, .112), (.255, .210, .165))); c = n.mix(fw, c, n.mix(seal, (.300, .185, .095), (.095, .078, .062)))
    c = n.scale(c, M('MULTIPLY', n.rng(st, .3, .7, .66, 1.16), M('MULTIPLY', n.rng(b, .30, .62, .72, 1.06), n.rng(s, .506, .66, .62, 1.)))); c = n.scale(c, M('SUBTRACT', 1., M('MULTIPLY', d, .45))); c = n.scale(c, M('MULTIPLY', n.rng(f, .3, .7, .86, 1.08), n.rng(M('ABSOLUTE', M('SUBTRACT', q, 1.02)), .0, .05, .30, 1.)))
    kn = M('MULTIPLY', M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', u, 150.), M('MULTIPLY', s, 420.))), M('SINE', M('SUBTRACT', M('MULTIPLY', u, 150.), M('MULTIPLY', s, 420.)))), M('MULTIPLY', seal, n.rng(b, .45, .62, .0, .10))); h = M('ADD', M('SUBTRACT', M('MULTIPLY', st, .40), M('MULTIPLY', d, n.rng(b, .35, .65, .75, .30))), kn)
    n.out(n.bsdf(Base_Color=c, Roughness=n.rng(st, .3, .7, .86, .66), Metallic=.05, Normal=n('ShaderNodeBump', {'Strength': .55, 'Distance': .0035, 'Height': h}).outputs[0])); return m
def linermat():
    """augmentor liner: brown, a ring every few centimetres, rows of cooling holes"""
    m, n = new('F16 Augmentor liner'); M = n.math; P = n.attr('P0', 1); u, s = nzuv(n, P); st = n.noise(P, 1., 6., (12., 1.2, 12.)); ro = M('FLOOR', M('DIVIDE', s, .0220)); a = M('SUBTRACT', M('FRACT', M('ADD', M('MULTIPLY', u, 10.), M('MULTIPLY', ro, .5))), .5); e = M('MULTIPLY', M('SUBTRACT', M('FRACT', M('DIVIDE', s, .0220)), .5), 1.1); ho = n.rng(M('ADD', M('MULTIPLY', a, a), M('MULTIPLY', e, e)), .040, .075)
    c = n.scale((.270, .190, .125), n.rng(st, .3, .7, .60, 1.2)); c = n.mix(M('SUBTRACT', 1., ho), c, (.020, .015, .012)); n.out(n.bsdf(Base_Color=c, Roughness=.7, Metallic=.1)); return m
def flicker(n, P, stretch, det, rate):
    q = n('ShaderNodeVectorMath', {0: P, 1: stretch}, operation='MULTIPLY').outputs[0]; x = n('ShaderNodeTexNoise', {'Vector': q, 'Scale': 1., 'Detail': det, 'Roughness': .58}, noise_dimensions='4D'); d = x.inputs['W'].driver_add('default_value').driver; d.type = 'SCRIPTED'; d.expression = f'frame * {rate}'; return x.outputs[0]
def adds(n, c, k):
    lp = n('ShaderNodeLightPath').outputs['Is Shadow Ray']; n.out(n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfTransparent').outputs[0], 1: n('ShaderNodeEmission', {0: c, 1: n.math('MULTIPLY', k, n.math('SUBTRACT', 1., lp))}).outputs[0]}).outputs[0])
def lit(n, strength):
    """strength of a burner light times the value 'Afterburner' (0 off, 1 full), which film/rig.py sets"""
    v = n('ShaderNodeValue'); v.name = 'Afterburner'; v.outputs[0].default_value = 1.; return n.math('MULTIPLY', v.outputs[0], strength)
def glow(name, strength):
    """hot metal inside the nozzle: strongest at the throat, fading to the lip; flaps, seals, dents and liner rings stay readable"""
    m, n = new(name); M = n.math; P = n('ShaderNodeTexCoord').outputs['Object']; u, s = nzuv(n, P, False); q, d = flaplay(n, u, s); seal = M('GREATER_THAN', q, 1.); st = n.noise(P, 1., 6., (24., 2.0, 24.)); b = n.noise(P, 1., 4., (6., 2., 6.), 3.); t = n.rng(s, -1.25, 1.04)
    c = ramp(n, t, ((0, (1., .55, .18)), (.45, (1., .42, .105)), (.735, (.95, .34, .070)), (.775, (1., .33, .062)), (.85, (.58, .140, .026)), (.93, (.21, .036, .010)), (1, (.075, .010, .008))))
    g = n.rng(s, .52, .86, .30, 1.15); arch = n.rng(M('SUBTRACT', q, g), .16, -.22, .22, 1.); fl = M('MULTIPLY', arch, M('ADD', 1., M('MULTIPLY', d, .55))); se = M('MULTIPLY', n.rng(st, .38, .60, .30, 1.05), n.rng(M('ABSOLUTE', M('SUBTRACT', q, 1.28)), .05, .0, 1., .55)); dv = n('ShaderNodeMix', {0: seal, 2: fl, 3: se}).outputs[0]
    dv = M('MULTIPLY', dv, n.rng(M('ABSOLUTE', M('SUBTRACT', q, 1.)), 0., .05, .35, 1.)); cv = M('MULTIPLY', n.rng(M('ABSOLUTE', M('SUBTRACT', q, 1.)), 0., .07, .55, 1.), n.rng(st, .3, .7, .75, 1.1)); li = M('MULTIPLY', n.rng(M('COSINE', M('MULTIPLY', s, 2*pi/.0705)), -1., .4, .45, 1.), n.rng(b, .3, .7, .6, 1.15))
    k = n('ShaderNodeMix', {0: M('GREATER_THAN', s, .5085), 2: n('ShaderNodeMix', {0: M('GREATER_THAN', s, .245), 2: li, 3: cv}).outputs[0], 3: dv}).outputs[0]; k = M('MULTIPLY', k, n.rng(M('ABSOLUTE', M('SUBTRACT', s, .513)), .004, .010, .12, 1.)); adds(n, c, M('MULTIPLY', M('MULTIPLY', k, n.rng(b, .3, .7, .80, 1.12)), lit(n, strength))); return m
def flame(name, stops, strength, c0=.30, base=.10, noise=.5, cell=0., endon=0., spokes=0, stretch=(6.5, .8, 6.5), rate=.61):
    """light added to what is behind it. c0: a thin luminous layer, brightest just inside its outline, soft at the outline itself; c0 < 0: a soft body, power -c0"""
    m, n = new(name); M = n.math; t = n.attr('rnd'); P = n('ShaderNodeTexCoord').outputs['Object']; c = M('SUBTRACT', 1., n('ShaderNodeLayerWeight', {0: .5}).outputs['Facing'])
    if c0 > 0: x = M('DIVIDE', c, c0); a = M('ADD', M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', x, x), M('EXPONENT', M('MULTIPLY', M('SUBTRACT', 1., x), 2.))), 1-base), M('MULTIPLY', n.rng(c, 0., c0), base))
    elif c0 < 0: a = M('POWER', c, -c0)
    else: a = 1.
    ns = flicker(n, P, stretch, 5., rate); a = M('MULTIPLY', a, n.rng(ns, .32, .68, 1-noise, 1+noise*.5)); u, s = nzuv(n, P, False)
    if cell: a = M('MULTIPLY', a, n.rng(M('COSINE', M('MULTIPLY', M('SUBTRACT', s, LIP+.52*CELL), 2*pi/CELL)), -1., 1., 1-cell, 1.))
    if spokes: a = M('MULTIPLY', a, n.rng(M('ADD', M('COSINE', M('MULTIPLY', u, 2*pi*spokes/NP)), M('MULTIPLY', M('SUBTRACT', ns, .5), 5.)), -.9, .6, .30, 1.))
    if endon: d = n('ShaderNodeVectorTransform', {0: n('ShaderNodeNewGeometry').outputs['Incoming']}, vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT').outputs[0]; d = M('ABSOLUTE', n('ShaderNodeSeparateXYZ', {0: d}).outputs[1]); a = M('MULTIPLY', a, M('SUBTRACT', 1., M('MULTIPLY', M('POWER', d, 6.), endon)))   # calmer when seen along the jet
    adds(n, ramp(n, t, stops, 'EASE'), M('MULTIPLY', a, lit(n, strength))); return m
def materials(scheme):
    s = simple; lamp = lambda nm, c, e: s(nm, c, .12, 0., .05, 9., (c, e))
    M = dict(paint=paint(scheme=scheme), black=s('F16 Anti-glare black', (.018, .019, .020), .75), trough=s('F16 Gun trough', (.060, .060, .058), .55, .5), dark=s('F16 Dark void', (.006, .006, .0065), .85), duct=s('F16 Duct paint', (.50, .505, .485), .38, 0., .10, 5., bump=.05, stretch=(1, .3, 1)), divert=s('F16 Diverter', (.155, .165, .170), .5), strut=s('F16 Gun metal', (.24, .24, .235), .42, .5), fan=s('F16 Fan blades', (.12, .125, .13), .35, .85),
        frame=s('F16 Canopy frame', (.015, .016, .017), .50), seal=s('F16 Canopy seal', (.16, .155, .14), .7), bolt=s('F16 Bolt heads', (.12, .12, .12), .4, .7), glass=glass(), metal=s('F16 Bare metal', (.36, .355, .345), .34, .92), fair=s('F16 Fairing grey', (.105, .112, .116), .5), lens=s('F16 Lamp glass', (.62, .64, .64), .08, .1, .05), form=lamp('F16 Formation strip', (.50, .56, .33), .10),
        navg=lamp('F16 Navigation green', (.03, .75, .22), .8), navr=lamp('F16 Navigation red', (.85, .035, .02), .8), white=s('F16 White marking', (.50, .50, .48), .6), mwhite=s('F16 Missile paint', (.34, .355, .36), .42, 0., .14), seeker=s('F16 Missile seeker', (.012, .012, .014), .07, 0., .05), myellow=s('F16 Missile band yellow', (.42, .27, .03), .5), mbrown=s('F16 Missile band brown', (.12, .055, .025), .5),
        band=shroud(), finger=heat('F16 Nozzle fingers', (.46, .435, .395), (.36, .33, .29), -6.5, -6.7, .34, .9, soot=.0), flap=petal(), seal2=s('F16 Nozzle seals', (.012, .0115, .011), .8, .2), div=heat('F16 Nozzle exit flaps', (.335, .315, .285), (.215, .195, .170), -7.0, -7.36, .44, .85, (26., 3., 26.), soot=.55), link=s('F16 Nozzle links', (.215, .203, .185), .40, .85, .3, 40.), label=worn('F16 Nozzle label', (.085, .083, .080), (.27, .26, .245)), stencil=worn('F16 Nozzle stencil', (.42, .41, .385), (.30, .285, .265)),
        inner=innermat(), liner=linermat(), hot=heat('F16 Flame holder', (.11, .095, .08), (.06, .05, .045), -4.6, -5.2, .5, .7))
    M['slip'] = worn('F16 Slipway', (.050, .052, .052), (.115, .115, .11)); M['strip'] = simple('F16 Lightning strips', (.20, .205, .20), .42, .5); p2 = simple('F16 Fitting paint', (.150, .160, .165), .5); M['paint2'] = p2
    M |= dict(b_heat=glow('Burner nozzle heat', .85),
              b_comb=flame('Burner combustion', ((0, (.35, .12, .03)), (.03, (.95, .44, .13)), (.055, (1., .50, .15)), (.075, (.62, .24, .06)), (.16, (.20, .07, .02)), (.5, (.07, .022, .010)), (1, (0, 0, 0))), .95, 0, 1., .75, spokes=24, stretch=(13., 1.5, 13.)),
              b_sheath=flame('Burner sheath', ((0, (.05, .08, .22)), (.05, (.26, .38, 1.)), (.20, (.34, .38, .80)), (.42, (.42, .25, .30)), (.65, (.38, .16, .09)), (1, (0, 0, 0))), .28, .26, .035, .75, endon=.3),
              b_flame=flame('Burner flame', ((0, (0, 0, 0)), (.05, (.10, .06, .10)), (.12, (.82, .40, .24)), (.35, (.98, .42, .18)), (.65, (.62, .20, .08)), (1, (0, 0, 0))), .30, .42, .12, .75, .85, .4),
              b_core=flame('Burner core', ((0, (0, 0, 0)), (.07, (.14, .11, .18)), (.18, (.44, .34, .52)), (.5, (.58, .28, .20)), (1, (0, 0, 0))), .16, .5, .20, .5, .5, .5),
              b_dia=[flame(f'Shock diamond glow {i+1}', ((0, (0, 0, 0)), (.12, (.10, .05, .03)), (.34, (.52, .27, .13)), (.50, (1., .60, .32)), (.60, (.62, .31, .14)), (.85, (.16, .07, .03)), (1, (0, 0, 0))), .80*.80**i, -2.9, 0, .55, 0, .75) for i in range(6)]); return M

# =============================================================================================== moving shapes: nozzle and wings
# Nozzle closed, as at full power without afterburner. J. R. Kozlin, F100 exhaust nozzle area control (1980, NASA archive N80-23513), fig. 8, graph for the F100 below Mach 1.1: the throat goes from about 6.2 down to 2.75 square feet, the exit is
# 1.24 and 1.07 times as large. The model is built open (5.6 square feet at the throat, exit 1.24 times that). That graph is for the F100-PW-100; the -229 has the same kind of nozzle. All in table units (s, r) as in nozzle().
S0, ST, SL = .270, .509, 1.038; RT, RL = .289, .299; ST_ = S0+math.sqrt((ST-S0)**2+(IR(S0)-IR(ST))**2-(IR(S0)-RT)**2); SL_ = ST_+math.sqrt((SL-ST)**2+(IR(SL)-IR(ST))**2-(RL-RT)**2)      # the flaps keep their length
def shut(s, r):
    """gas side and everything fixed to it: two stiff flaps per petal, hinged at S0 and at the throat"""
    s, r = np.asarray(s, float), np.asarray(r, float); a, b = np.clip((s-S0)/(ST-S0), 0, 1), np.clip((s-ST)/(SL-ST), 0, 1.02); d = r-IR(np.clip(s, -2., SL)); q = np.where(s < ST, IR(S0)+(RT-IR(S0))*a+(IR(np.clip(s, S0, ST))-(IR(S0)+(IR(ST)-IR(S0))*a))*(1-a), RT+(RL-RT)*b)
    return np.where(s < S0, s, np.where(s < ST, S0+(ST_-S0)*a, ST_+(SL_-ST_)*b)), np.where(s < S0, r, q+d)
def shut_outer(s, r):
    """outer petals, their straps, labels and rollers: they turn on the hinge at the shroud and lie on the back of the inner flaps"""
    h, g, end, k = .3075, PR(.3075), .9845, .965; L = math.hypot(end-h, PR(end)-g)*k; t = math.asin((g-.3136)/L)-math.atan2(g-PR(end), end-h); x, y = np.asarray(s)-h, np.asarray(r)-g; return np.where(x < 0, s, h+k*(x*math.cos(t)+y*math.sin(t))), np.where(x < 0, r, g+k*(y*math.cos(t)-x*math.sin(t)))
def shut_flame(s, r):
    """the flame leaves through the smaller opening"""
    s = np.asarray(s, float); q = np.clip(s, -2., SL); a, b = shut(q, IR(q)); return a+(s-q), r*b/IR(q)
def shape(o, name, f):
    """add a shape key: f takes points in aircraft space and gives them back moved"""
    if not o.data.shape_keys: o.shape_key_add(name='Basis', from_mix=False)
    n = len(o.data.vertices); v = np.empty(n*3, np.float32); o.data.vertices.foreach_get('co', v); M = np.array(o.matrix_world, float); R_, T_ = M[:3, :3], M[:3, 3]; P = v.reshape(-1, 3)@R_.T+T_; Q = (np.asarray(f(P), float)-T_)@np.linalg.inv(R_).T; k = o.shape_key_add(name=name, from_mix=False); k.slider_min, k.slider_max = -1., 3.; k.data.foreach_set('co', Q.astype(np.float32).ravel()); k.value = 0.; return k
def round_(g):
    """a rule for (s, r) as a rule for points in aircraft space"""
    def f(P):
        x, z = P[:, 0]/NK, (P[:, 2]-NZ)/NK; r = np.hypot(x, z); s = (NY-P[:, 1])/NK; a, b = g(s, r); q = b/np.maximum(r, 1e-6); return np.c_[NK*x*q, NY-NK*np.asarray(a), NZ+NK*z*q]
    return f
FLAPS = 'Leading-edge flap', 'Flaperon'; WINGS = 'Wing box', 'Wing tip panel', 'Static wicks', 'Tip rail and missile', *FLAPS
def shapes():
    """'Nozzle closed' 0 = open .. 1 = closed; 'Short flame' 1 = 45 % of the length; 'Wing bend' 1 = 5 g (../wing_bend.py). Flaps turn on their hinges, so they get the bend in two directions and rig.py mixes them"""
    bpy.context.view_layer.update(); O = bpy.data.objects
    for n in ('Nozzle convergent-divergent liner', 'Nozzle divergent flaps outer', 'Burner nozzle heat'): shape(O[n], 'Nozzle closed', round_(shut))
    for n in ('Nozzle outer flaps', 'Nozzle seals'): shape(O[n], 'Nozzle closed', round_(shut_outer))
    for o in O:
        if o.name.startswith(('Burner sheath', 'Burner flame', 'Burner core', 'Burner combustion', 'Shock diamond')): shape(o, 'Nozzle closed', round_(shut_flame)); shape(o, 'Short flame', round_(lambda s, r: (np.where(s > LIP, LIP+(s-LIP)*.45, s), r)))
        k = o.name[:-2]
        if k in WINGS and o.name[-1] in 'LR':
            up = lambda P: wing_bend.rise(np.full(len(P), 4.63) if k == 'Tip rail and missile' else P[:, 0], P[:, 1]); shape(o, 'Wing bend', lambda P: P+np.c_[0*P[:, 0], 0*P[:, 0], up(P)])
            if k in FLAPS: y = np.array(o.matrix_world, float)[:3, 1]; shape(o, 'Wing bend, flap turned', lambda P: P+up(P)[:, None]*y)
# =============================================================================================== build and save
DESC = {'F16_Airframe': 'F-16C Block 52 exterior: small-mouth intake, F100-PW-229 nozzle, hinged control surfaces. Empty cockpit. Nose +Y, wing plane z=0.', 'F16_Canopy': 'Single-seat bubble canopy, clear ahead of and above the pilot. One frame behind the seat, small fixed rear glass.', 'F16_Missiles': 'Wing-tip rails with two short-range missiles.', 'F16_Burner': 'Full afterburner flame with shock diamonds. Hide for a cold nozzle.'}
def build(scheme=0.):
    global ROOT
    if not all(os.path.exists(TX+f) for f in ('af_top.png', 'af_bot.png', 'af_side.png', 'af_tail.png', 'af_marks.png', 'af_tailmarks.png')): os.makedirs(TX, exist_ok=True); textures()
    spine_marks()
    C = {}
    for k in DESC: c = bpy.data.collections.new(k); bpy.context.scene.collection.children.link(c); C[k] = c
    ROOT = bpy.data.objects.new('F-16', None); ROOT.empty_display_size = 5; ROOT.empty_display_type = 'PLAIN_AXES'; C['F16_Airframe'].objects.link(ROOT); M = materials(scheme); a = C['F16_Airframe']
    fuselage(a, M); receptacle(a, M); intake(a, M); wings(a, M); nozzle(a, M); details(a, M); canopy(C['F16_Canopy'], a, M); missiles(C['F16_Missiles'], M); burner(C['F16_Burner'], M); shapes()
    for k, c in C.items():
        NTRI[k] = sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in c.objects if o.type == 'MESH')
    return ROOT, C

def save(path=HERE+'/F-16C Block 52 airframe.blend', scheme=0.):
    import addon_utils, look
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); r, C = build(scheme); sc = bpy.context.scene; look.light(sc)
    for k in ('hero', 'three', 'rear', 'noz', 'side', 'below'): look.cam(sc, k)
    for k, c in C.items():
        c.asset_mark(); c.asset_data.description = DESC[k]; c.asset_data.author = 'Valley run'; [c.asset_data.tags.new(t) for t in ('aircraft', 'F-16', 'exterior')]
    sc.camera = bpy.data.objects['View three']; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.cycles.samples = 96; bpy.ops.outliner.orphans_purge(do_recursive=True) if False else None
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True); return NTRI
if __name__ == '__main__': print(save(), sum(NTRI.values()))
