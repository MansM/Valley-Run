"""Mesh, label-atlas and material helpers for the F-16 cockpit. Panel work is done in millimetres in local frames (u right, v up, w out of the panel)."""
import bpy, math, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TX = HERE+'/tex/'; FT = HERE+'/fonts/'; os.makedirs(TX, exist_ok=True)
mm = .001; TAU = 2*math.pi
FS, FM, FMB, FB = FT+'BarlowCondensed-SemiBold.ttf', FT+'B612Mono-Regular.ttf', FT+'B612Mono-Bold.ttf', FT+'Barlow-SemiBold.ttf'
_fc = {}
def font(p, px):
    px = max(4, int(round(px))); k = (p, px)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, px)
    return _fc[k]
# colours, linear RGB
BLK, SOOT, MOD, DGR, GREY, SEATG = (.019, .019, .020), (.011, .011, .012), (.044, .045, .046), (.072, .074, .075), (.150, .156, .158), (.190, .202, .206)
KEYC, WHT, RED, YEL, ORA, STEEL, OLV = (.40, .41, .39), (.62, .62, .58), (.42, .018, .012), (.70, .42, .02), (.60, .14, .01), (.50, .50, .49), (.050, .056, .036)
LEG = (222, 226, 212); LY = (238, 178, 30); LR = (200, 38, 26); LK = (12, 13, 14)

def nrm(a): a = np.asarray(a, float); return a/np.linalg.norm(a)
def frame(o, right, up, k=mm):
    r = nrm(right); u = np.asarray(up, float); u = nrm(u-u.dot(r)*r); n = np.cross(r, u); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r*k, u*k, n*k, o; return M
def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); M = np.eye(4); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; M[i, i] = M[j, j] = c; M[i, j] = -s; M[j, i] = s; return M
def sub(F, u=0, v=0, w=0, rz=0, rx=0, ry=0):
    T = np.eye(4); T[:3, 3] = u, v, w; M = F@T
    for a, d in (('z', rz), ('x', rx), ('y', ry)):
        if d: M = M@rot(a, d)
    return M
def at(F, u, v, w=0.): return (F@np.array([u, v, w, 1.]))[:3]

# ------------------------------------------------------------------ outlines (CCW, mm)
def rr(w, h, r=2., m=3, cu=0, cv=0):
    r = min(r, w/2-1e-3, h/2-1e-3); o = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(m+1): a = math.pi/2*(k+j/m); o.append((cu+sx*(w/2-r)+r*math.cos(a), cv+sy*(h/2-r)+r*math.sin(a)))
    return np.array(o)
def circ(r, m=7, cu=0, cv=0): a = np.array([math.pi/2*(k+(j+.5)/(m+1)) for k in range(4) for j in range(m+1)]); return np.c_[cu+r*np.cos(a), cv+r*np.sin(a)]
def offset(o, d):
    a = o-np.roll(o, 1, 0); b = np.roll(o, -1, 0)-o; a /= np.linalg.norm(a, axis=1)[:, None]+1e-12; b /= np.linalg.norm(b, axis=1)[:, None]+1e-12
    n1, n2 = np.c_[-a[:, 1], a[:, 0]], np.c_[-b[:, 1], b[:, 0]]; return o+(n1+n2)/np.maximum(1+(n1*n2).sum(1), .25)[:, None]*d
def fillet(p, r, m=4):
    """round the corners of an open polyline; p (n,2), r radius or list"""
    p = np.asarray(p, float); out = [p[0]]
    for i in range(1, len(p)-1):
        ri = r[i-1] if hasattr(r, '__len__') else r; a, b = nrm(p[i-1]-p[i]), nrm(p[i+1]-p[i]); L = min(ri, .48*np.linalg.norm(p[i-1]-p[i]), .48*np.linalg.norm(p[i+1]-p[i]))
        for t in np.linspace(0, 1, m+1): out.append((1-t)**2*(p[i]+a*L)+2*t*(1-t)*p[i]+t*t*(p[i]+b*L))
    out.append(p[-1]); return np.array(out)

# ------------------------------------------------------------------ geometry store: one mesh object per Geo, many materials
MATS = {}
class Geo:
    all = []
    def __init__(s, name, col='F16_Cockpit', pivot=None): s.pivot = pivot; s.name, s.col = name, col; s.V, s.L, s.S, s.M, s.SM, s.U, s.W, s.C = [], [], [], [], [], [], [], []; s.n = 0; s.mats = []; s.c = MOD; s.use('Paint'); Geo.all.append(s)
    def use(s, mat=None, c=None, r=None):
        if mat: s.mats.append(mat) if mat not in s.mats else None; s.mi = s.mats.index(mat)
        if c is not None: s.c = c
        s.r = r if r is not None else (s.r if hasattr(s, 'r') and mat is None else .55); return s
    def add(s, V, F, wear=0., uv=None, smooth=True, c=None):
        """F: array of equal-sized faces or list of such arrays / single ngons"""
        V = np.asarray(V, float).reshape(-1, 3); k = len(V); s.V.append(V); s.U.append(np.zeros((k, 2)) if uv is None else np.asarray(uv, float)); s.W.append(np.broadcast_to(np.asarray(wear, float), (k,)))
        C = np.empty((k, 4)); C[:, :3] = s.c if c is None else c; C[:, 3] = s.r; s.C.append(C)
        for f in (F if isinstance(F, list) else [F]):
            sm = smooth
            if isinstance(f, tuple): f, sm = f
            f = np.asarray(f, int); f = f[None] if f.ndim == 1 else f; s.L.append(f.ravel()+s.n); s.S.append(np.full(len(f), f.shape[1])); s.M.append(np.full(len(f), s.mi)); s.SM.append(np.full(len(f), sm))
        s.n += k
    def build(s, parent, sharp=38):
        if not s.n: return None
        V = np.vstack(s.V); L = np.concatenate(s.L)
        if s.pivot is not None: R_ = np.asarray(s.pivot)[:3, :3]; R_ = R_/np.linalg.norm(R_, axis=0); O_ = np.asarray(s.pivot)[:3, 3]; V = (V-O_)@R_
        S = np.concatenate(s.S); st = np.r_[0, np.cumsum(S)[:-1]]; me = bpy.data.meshes.new(s.name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype('i'))
        me.polygons.add(len(S)); me.polygons.foreach_set('loop_start', st.astype('i')); me.polygons.foreach_set('loop_total', S.astype('i')) if False else None; me.polygons.foreach_set('material_index', np.concatenate(s.M).astype('i'))
        me.update(calc_edges=True); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); me.polygons.foreach_set('use_smooth', np.concatenate(s.SM).astype(bool))
        U = np.vstack(s.U)[L]; me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.astype('f').ravel())
        me.attributes.new('wear', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(s.W).astype('f')); me.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.vstack(s.C).astype('f').ravel())
        for m in s.mats: me.materials.append(MATS[m])
        me.validate(); me.update(); o = bpy.data.objects.new(s.name, me); bpy.data.collections[s.col].objects.link(o); o.parent = parent; s.place(o); s.tris = int((S-2).sum()); s.o = o; return o
def _place(s, o):
    """moving part: its origin sits on its axis, local z points out of the dial"""
    if s.pivot is None: return
    R_ = np.asarray(s.pivot)[:3, :3]; R_ = R_/np.linalg.norm(R_, axis=0); O_ = np.asarray(s.pivot)[:3, 3]; M = __import__('mathutils').Matrix([[*R_[i], O_[i]] for i in range(3)]+[[0, 0, 0, 1]]); o.rotation_mode = 'QUATERNION'; o.matrix_basis = M; o['rest'] = list(o.rotation_quaternion)
Geo.place = _place
def TF(F, P): P = np.asarray(P, float); return P@F[:3, :3].T+F[:3, 3]
def bridge(nr, n, closed=True, o=0):
    j = np.arange(n if closed else n-1); k = (j+1) % n; return np.concatenate([np.c_[i*n+j, i*n+k, (i+1)*n+k, (i+1)*n+j] for i in range(nr-1)])+o
def prism(g, F, o, h, b=.8, w0=0., cap=True, base=False, uvf=None, wear=1., levels=None, taper=0.):
    """extruded outline with a two-step bevel at the top"""
    o = np.asarray(o, float); lv = levels or [(w0, 0, 0), (w0+h-b, taper, 0), (w0+h-.293*b, taper+.293*b, wear), (w0+h, taper+b, 0)]
    if levels is None and b <= 0: lv = [(w0, 0, 0), (w0+h, taper, 0)]
    P, W, U = [], [], []
    for w, i, wr in lv: p = offset(o, i) if i else o; P.append(np.c_[p, np.full(len(p), w)]); W += [wr]*len(p); U.append(uvf(p) if uvf else np.zeros((len(p), 2)))
    n = len(o); f = [bridge(len(lv), n)]
    if cap: f.append((np.arange(n)+n*(len(lv)-1), False))
    if base: f.append((np.arange(n)[::-1], False))
    g.add(TF(F, np.vstack(P)), f, W, np.vstack(U))
def box(g, F, u, v, su, sv, h, w0=0., b=1., r=1.2, m=2, uvf=None, base=False, wear=1.): prism(g, sub(F, u, v), rr(su, sv, r, m), h, b, w0, base=base, uvf=uvf, wear=wear)
def lathe(g, F, prof, seg=20, wear=None, flute=None, cap=True, base=False, uvf=None, arc=None):
    """prof [(radius, w)...] bottom to top"""
    a = np.linspace(0, TAU, seg, endpoint=False) if arc is None else np.linspace(arc[0], arc[1], seg); P, U, W = [], [], []
    for i, (r, w) in enumerate(prof):
        R = np.full(seg, max(r, 1e-4), float)
        if flute and flute[1] <= i <= flute[2]: R -= flute[0]*(np.arange(seg) % 2)
        p = np.c_[R*np.cos(a), R*np.sin(a)]; P.append(np.c_[p, np.full(seg, w)]); U.append(uvf(p) if uvf else np.zeros((seg, 2))); W += [0 if wear is None else wear[i]]*seg
    n = len(prof); f = [bridge(n, seg, arc is None)]
    if cap and prof[-1][0] > .02: f.append((np.arange(seg)+seg*(n-1), False))
    if base: f.append((np.arange(seg)[::-1], False))
    g.add(TF(F, np.vstack(P)), f, W, np.vstack(U))
def ring(g, F, outer, inner, h, b=.8, depth=0., w0=0., ib=None, uvf=None, wear=1.):
    """plate with a hole; the hole wall runs down to w = -depth"""
    ib = b if ib is None else ib; lv = [(outer, w0, 0), (outer, w0+h-b, 0), (offset(outer, .293*b), w0+h-.293*b, wear), (offset(outer, b), w0+h, 0), (offset(inner, -ib), w0+h, 0), (offset(inner, -.293*ib), w0+h-.293*ib, wear*.7), (inner, w0+h-ib, 0), (inner, -depth, 0)]
    n = len(outer); f = [(bridge(4, n), True), (bridge(2, n, o=3*n), False), (bridge(4, n, o=4*n), True)]
    g.add(TF(F, np.vstack([np.c_[p, np.full(n, w)] for p, w, _ in lv])), f, np.repeat([q[2] for q in lv], n), np.vstack([uvf(p) if uvf else np.zeros((n, 2)) for p, _, _ in lv]))
def disc(g, F, o, w=0., uvf=None, smooth=False): o = np.asarray(o); g.add(TF(F, np.c_[o, np.full(len(o), w)]), [np.arange(len(o))], 0., uvf(o) if uvf else None, smooth)
def sweep(g, P, sec, up=(0, 0, 1), k=mm, closed=False, wear=None, caps=True, scale=None, uvl=None, secclosed=True, c=None):
    """section (n,2 in mm: side, up) along world path P (m,3); up may be (m,3)"""
    P = np.asarray(P, float); m = len(P); sec = np.asarray(sec, float); n = len(sec); T = (np.roll(P, -1, 0)-np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]+1e-12
    up = np.broadcast_to(np.asarray(up, float), (m, 3)); A = np.cross(T, up); bad = np.linalg.norm(A, axis=1) < 1e-3; A[bad] = np.cross(T[bad], (1, .01, 0)); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(A, T); s = np.ones(m) if scale is None else np.asarray(scale, float)
    V = P[:, None]+k*s[:, None, None]*(sec[None, :, :1]*A[:, None]+sec[None, :, 1:]*B[:, None]); i = np.arange(m if closed else m-1); j = np.arange(n if secclosed else n-1); I, J = np.meshgrid(i, j, indexing='ij'); I2, J2 = (I+1) % m, (J+1) % n
    f = [np.stack([I*n+J, I2*n+J, I2*n+J2, I*n+J2], -1).reshape(-1, 4)]
    if caps and not closed and secclosed: f += [(np.arange(n)[::-1], False), (np.arange(n)+(m-1)*n, False)]
    uv = None
    if uvl: d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]/mm; uv = np.stack(np.broadcast_arrays(sec[None, :, 0]/uvl, d[:, None]/uvl), -1).reshape(-1, 2)
    g.add(V.reshape(-1, 3), f, 0. if wear is None else np.tile(wear, m), uv, c=c)
def csec(r, n=8): a = np.linspace(0, TAU, n, endpoint=False); return np.c_[r*np.cos(a), -r*np.sin(a)]          # clockwise seen along T with (side, up) = outward faces
def rsec(w, h, r=.5, m=1): return rr(w, h, r, m)[::-1]
def spl(P, n):
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return CubicSpline(d, P)(np.linspace(0, d[-1], n))
def tube(g, P, r, n=8, seg=None, **kw): sweep(g, spl(P, seg) if seg else P, csec(r, n), **kw)
def loftr(g, R, caps=True, wear=0., smooth=True, uv=None):
    """rings (m, n, 3) in metres; outward when each ring runs CCW seen from the last ring"""
    R = np.asarray(R, float); m, n = R.shape[:2]; f = [(bridge(m, n), smooth)]
    if caps: f += [(np.arange(n)[::-1], False), (np.arange(n)+(m-1)*n, False)]
    g.add(R.reshape(-1, 3), f, wear, uv)
def grid(g, V, uv=None, flip=False, wear=0., smooth=True):
    V = np.asarray(V, float); m, n = V.shape[:2]; f = bridge(m, n, False); g.add(V.reshape(-1, 3), [(f[:, ::-1] if flip else f, smooth)], wear, uv)
def dome(r, h, n=5, w0=0.): t = np.linspace(0, math.pi/2, n); return [(r*math.cos(a), w0+h*math.sin(a)) for a in t]

# ------------------------------------------------------------------ label atlas
class Atlas:
    """label sheet; the first pass only records sizes, the second uses the packed plan"""
    def __init__(s, name, size, ppm, plan=None): s.name, s.n, s.ppm, s.plan = name, size, ppm, plan; s.sz = []; s.im = None; s.items = []; s.m = plan['h'] if plan else size
    def alloc(s, w, h):
        s.sz.append((int(math.ceil(w*s.ppm))+4, int(math.ceil(h*s.ppm))+4)); return s.plan[len(s.sz)-1] if s.plan else (2, 2)
    def pack(s):
        """skyline bottom-left packing, tallest first"""
        sky = [[0, 24, s.n]]; pos = {}
        for i in sorted(range(len(s.sz)), key=lambda i: (-s.sz[i][1], -s.sz[i][0])):
            W, H = s.sz[i]; best = None
            for k in range(len(sky)):
                x = sky[k][0]; y = 0; j = k; need = W
                if x+W > s.n: continue
                while need > 0: y = max(y, sky[j][1]); need -= sky[j][2]; j += 1
                if best is None or (y, x) < best[:2]: best = (y, x, k)
            if best is None or best[0]+H > s.n: raise RuntimeError(f'atlas {s.name} full')
            y, x, k = best; pos[i] = (x+2, y+2); new = [x, y+H, W]; out = []
            for q in sky:
                a0, a1 = q[0], q[0]+q[2]
                if a1 <= x or a0 >= x+W: out.append(q); continue
                if a0 < x: out.append([a0, q[1], x-a0])
                if a1 > x+W: out.append([x+W, q[1], a1-x-W])
            sky = sorted(out+[new])
        pos['h'] = (max(q[1] for q in sky)+63)//64*64; print('atlas', s.name, s.n, 'x', pos['h']); return pos
    def label(s, w, h, q=1.): L = Lab(s, w, h, q); s.items.append(L); return L
    def save(s):
        s.im = Image.new('RGBA', (s.n, s.m), (*LEG, 0))
        for L in s.items: s.im.paste(L.im.resize((L.im.width//2, L.im.height//2), Image.BOX), (L.x, L.y)); L.im = L.d = None
        s.im.save(TX+s.name+'.png'); s.items = []; s.im = None
class Lab:
    """drawing surface in mm, origin at the centre, v up"""
    def __init__(s, a, w, h, q=1.): s.a, s.w, s.h, s.m = a, w, h, a.ppm*q; s.x, s.y = a.alloc(w*q, h*q); s.k = s.m*2; s.im = Image.new('RGBA', (int(math.ceil(w*s.m))*2, int(math.ceil(h*s.m))*2), (*LEG, 0)); s.d = ImageDraw.Draw(s.im)
    def P(s, u, v): return ((u+s.w/2)*s.k, (s.h/2-v)*s.k)
    def uvf(s, p): k = s.m; n = s.a.n; return np.c_[(s.x+(p[:, 0]+s.w/2)*k)/n, 1-(s.y+(s.h/2-p[:, 1])*k)/s.a.m]
    def text(s, u, v, t, sz=2.6, col=LEG, f=FS, anchor='mm', rz=0):
        if not t: return
        ft = font(f, sz*1.36*s.k)
        if rz:
            q = Image.new('L', (int(ft.getlength(t))+8, int(sz*2.2*s.k)), 0); ImageDraw.Draw(q).text((4, q.height/2), t, 255, ft, 'lm'); q = q.rotate(rz, expand=True, resample=Image.BICUBIC); x, y = s.P(u, v); s.im.paste((*col, 255), (int(x-q.width/2), int(y-q.height/2)), q); return
        for i, ln in enumerate(t.split('\n')): s.d.text(s.P(u, v-(i-(t.count('\n'))/2)*sz*1.12), ln, (*col, 255), ft, anchor)
    def line(s, pts, wd=.35, col=LEG): s.d.line([s.P(*p) for p in pts], (*col, 255), max(1, int(wd*s.k)), joint='curve')
    def rect(s, u, v, w, h, wd=.35, col=LEG, fill=None, r=0): a, b = s.P(u-w/2, v+h/2), s.P(u+w/2, v-h/2); s.d.rounded_rectangle((*a, *b), r*s.k, None if fill is None else (*fill, 255), None if not wd else (*col, 255), max(1, int(wd*s.k)))
    def arc(s, u, v, r, a0=0, a1=360, wd=.35, col=LEG): a, b = s.P(u-r, v+r), s.P(u+r, v-r); s.d.arc((*a, *b), -a1, -a0, (*col, 255), max(1, int(wd*s.k)))
    def dot(s, u, v, r, col=LEG): a, b = s.P(u-r, v+r), s.P(u+r, v-r); s.d.ellipse((*a, *b), (*col, 255))
    def poly(s, pts, col=LEG): s.d.polygon([s.P(*p) for p in pts], (*col, 255))
    def stripes(s, u, v, w, h, p=4., c1=LY, c2=LK):
        q = Image.new('RGBA', (int(w*s.k), int(h*s.k)), (*c1, 255)); d = ImageDraw.Draw(q); n = p*s.k
        for i in range(-int(h/p)-2, int(w/p)+2, 2): d.polygon([(i*n, q.height), ((i+1)*n, q.height), ((i+1)*n+q.height, 0), (i*n+q.height, 0)], (*c2, 255))
        x, y = s.P(u-w/2, v+h/2); s.im.paste(q, (int(x), int(y)))

# ------------------------------------------------------------------ materials
class N:
    def __init__(s, m): s.t = m.node_tree; s.t.nodes.clear()
    def __call__(s, typ, _in=None, **kw):
        n = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            if hasattr(v, 'is_output'): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    def m(s, op, a, b=0., c=None, clamp=False): return s('ShaderNodeMath', {0: a, 1: b, **({2: c} if c is not None else {})}, operation=op, use_clamp=clamp).outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        n = s('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for k, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'is_output'): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return n.outputs[2]
    def ss(s, v, a, b, lo=0., hi=1.): return s('ShaderNodeMapRange', {0: v, 1: a, 2: b, 3: lo, 4: hi}, interpolation_type='SMOOTHSTEP').outputs[0]
    def noise(s, sc, d=3., st=None, r=.55): 
        P = s('ShaderNodeTexCoord').outputs['Object']
        if st: P = s('ShaderNodeVectorMath', {0: P, 1: st}, operation='MULTIPLY').outputs[0]
        return s('ShaderNodeTexNoise', {'Vector': P, 'Scale': sc, 'Detail': d, 'Roughness': r}).outputs[0]
    def attr(s, n): return s('ShaderNodeAttribute', attribute_name=n)
    def img(s, path, colour=True, uv=None, ext='EXTEND'):
        nm = os.path.basename(path); i = bpy.data.images.get(nm) or bpy.data.images.load(path); i.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; i.alpha_mode = 'CHANNEL_PACKED'
        return s('ShaderNodeTexImage', {0: uv or s('ShaderNodeUVMap', uv_map='UVMap').outputs[0]}, image=i, extension=ext)
    def out(s, surf): s('ShaderNodeOutputMaterial', {0: surf})
def new(name, key=None):
    m = bpy.data.materials.new('F-16 '+name); m.use_nodes = True; MATS[key or name] = m; return N(m)
def paint(key, atlas=None, glow=.34, chip=1., spec=.35, bump=.12, dust=1.):
    """painted metal: colour and roughness from the 'col' attribute, chips on edges from 'wear', legends from the atlas"""
    n = new(key); c = n.attr('col'); a = n.noise(140., 5.); b = n.noise(17., 4.); ch = n.ss(n.m('ADD', n.m('MULTIPLY', n.attr('wear').outputs['Fac'], .52*chip), n.m('MULTIPLY', a, .80)), .815, .865); scr = n.m('MULTIPLY', n.ss(n.noise(60., 4., (1., 9., 1.)), .715, .74), .35*chip); ch = n.m('MAXIMUM', ch, scr)
    col = n.mix(1., c.outputs['Color'], n('ShaderNodeCombineColor', {0: (v := n.ss(b, .25, .75, .82, 1.16)), 1: v, 2: v}).outputs[0], 'MULTIPLY')
    nz = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]; du = n.m('MULTIPLY', n.m('MULTIPLY', n.ss(nz, .2, 1.), n.ss(b, .35, .72)), .085*dust); col = n.mix(du, col, (.24, .22, .19)); col = n.mix(ch, col, (.36, .355, .34)); ro = n.m('ADD', c.outputs['Alpha'], n.ss(b, .3, .7, -.07, .08)); I = {}
    if atlas: t = n.img(TX+atlas+'.png'); al = n.m('MULTIPLY', t.outputs[1], n.ss(a, .22, .40, .55, 1.)); col = n.mix(al, col, t.outputs[0]); I = {'Emission Color': t.outputs[0], 'Emission Strength': n.m('MULTIPLY', al, glow)}
    bp = n('ShaderNodeBump', {'Strength': bump, 'Distance': .0004, 'Height': n.noise(1500., 2.)}).outputs[0]; bp = n('ShaderNodeBump', {'Strength': .5, 'Distance': .00025, 'Height': n.m('SUBTRACT', 1., ch), 'Normal': bp}).outputs[0]
    n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': n.mix(ch, ro, .36) if False else ro, 'Metallic': n.m('MULTIPLY', ch, .75), 'Specular IOR Level': spec, 'Normal': bp, **I}).outputs[0])
def painted():
    """legends without a ground, for curved parts: only the letters show"""
    n = new('Decal'); t = n.img(TX+'labels_a.png'); n.out(n('ShaderNodeMixShader', {0: n.m('MULTIPLY', t.outputs[1], n.ss(n.noise(420., 4.), .30, .46, .35, 1.)), 1: n('ShaderNodeBsdfTransparent').outputs[0], 2: n('ShaderNodeBsdfPrincipled', {'Base Color': t.outputs[0], 'Roughness': .5}).outputs[0]}).outputs[0])
def materials():
    paint('Paint'); paint('Paint A', 'labels_a'); paint('Paint B', 'labels_b'); paint('Key', 'labels_a', .16, .35); paint('Enamel', None, 0., .8, .5, .025, .4); paint('Enamel A', 'labels_a', .03, .8, .5, .025, .4); painted()
    n = new('Anti-glare'); a = n.noise(1300., 2.); b = n.noise(5., 3.); c = n.mix(n.ss(b, .25, .8), (.0155, .0155, .0159), (.0170, .0170, .0173)); nz = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]; c = n.mix(n.m('MULTIPLY', n.ss(nz, .3, 1.), n.ss(n.noise(28., 6.), .45, .85, .0, .010)), c, (.20, .185, .16)); ch = n.ss(n.m('ADD', n.m('MULTIPLY', n.attr('wear').outputs['Fac'], .5), n.m('MULTIPLY', n.noise(120., 5.), .8)), .83, .88); c = n.mix(ch, c, (.20, .195, .18))      # stiff painted sheet: satin black, a little rubbed
    n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': n.m('ADD', n.ss(b, .3, .7, .53, .57), n.ss(n.noise(60., 5.), .3, .7, -.015, .02)), 'Specular IOR Level': .42, 'Normal': n('ShaderNodeBump', {'Strength': .10, 'Distance': .0003, 'Height': a}).outputs[0]}).outputs[0])
    n = new('Metal'); c = n.attr('col'); b = n.noise(90., 5.); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(n.ss(b, .3, .75), c.outputs['Color'], n.mix(.45, c.outputs['Color'], (.10, .09, .08))), 'Metallic': 1., 'Roughness': n.m('ADD', c.outputs['Alpha'], n.ss(b, .3, .7, -.06, .14)), 'Normal': n('ShaderNodeBump', {'Strength': .08, 'Distance': .0003, 'Height': n.noise(900., 2., (1., 1., .1))}).outputs[0]}).outputs[0])
    n = new('Rubber'); c = n.attr('col'); b = n.noise(40., 4.); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(n.m('MULTIPLY', n.ss(b, .4, .8), .10), c.outputs['Color'], (.22, .21, .19)), 'Roughness': n.m('ADD', c.outputs['Alpha'], n.ss(b, .3, .7, -.05, .08)), 'Specular IOR Level': .4, 'Normal': n('ShaderNodeBump', {'Strength': .22, 'Distance': .0005, 'Height': n.noise(1100., 3.)}).outputs[0]}).outputs[0])
    n = new('Cloth'); c = n.attr('col'); uv = n('ShaderNodeTexCoord').outputs['Object']; w = [n('ShaderNodeTexWave', {'Vector': uv, 'Scale': 420., 'Distortion': .6, 'Detail': 1.}, bands_direction=d).outputs[1] for d in 'XZ']; b = n.noise(22., 5.); h = n.m('ADD', n.m('MULTIPLY', w[0], w[1]), n.m('MULTIPLY', n.noise(30., 4.), 2.2))
    col = n.mix(1., c.outputs['Color'], n('ShaderNodeCombineColor', {0: (v := n.ss(b, .25, .75, .72, 1.22)), 1: v, 2: v}).outputs[0], 'MULTIPLY'); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .92, 'Specular IOR Level': .2, 'Sheen Weight': .25, 'Sheen Roughness': .5, 'Normal': n('ShaderNodeBump', {'Strength': .45, 'Distance': .0010, 'Height': h}).outputs[0]}).outputs[0])
    n = new('Webbing'); c = n.attr('col'); uv = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]}); rib = n.m('SINE', n.m('ADD', n.m('MULTIPLY', uv.outputs[1], 5.2), n.m('MULTIPLY', n.m('PINGPONG', uv.outputs[0], 3.), 2.4))); b = n.noise(60., 4.)
    col = n.mix(1., c.outputs['Color'], n('ShaderNodeCombineColor', {0: (v := n.m('MULTIPLY', n.ss(rib, -1., 1., .74, 1.08), n.ss(b, .25, .75, .78, 1.12))), 1: v, 2: v}).outputs[0], 'MULTIPLY'); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .78, 'Specular IOR Level': .3, 'Sheen Weight': .15, 'Normal': n('ShaderNodeBump', {'Strength': .5, 'Distance': .0006, 'Height': rib}).outputs[0]}).outputs[0])
    n = new('Lamp'); c = n.attr('col'); t = n.img(TX+'labels_a.png'); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(t.outputs[1], n.mix(.5, c.outputs['Color'], (.02, .02, .02)), t.outputs[0]), 'Roughness': .32, 'Specular IOR Level': .5, 'Emission Color': n.mix(t.outputs[1], c.outputs['Color'], t.outputs[0]), 'Emission Strength': n.m('MULTIPLY', c.outputs['Alpha'], n.mix(t.outputs[1], .35, 1.) if False else n.m('ADD', .30, n.m('MULTIPLY', t.outputs[1], .7)))}).outputs[0])
    n = new('Dials'); t = n.img(TX+'dials.png'); b = n.noise(45., 3.); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': t.outputs[0], 'Roughness': .72, 'Specular IOR Level': .2, 'Emission Color': t.outputs[0], 'Emission Strength': .10}).outputs[0])
    def glassy(name, tint, base, edge, grime, rough=.02):
        n = new(name); f = n('ShaderNodeLayerWeight', {0: .5}).outputs['Facing']; r = n.m('ADD', base, n.m('MULTIPLY', n.m('POWER', f, 5.), edge)); lp = n('ShaderNodeLightPath').outputs['Is Shadow Ray']; vis = n.m('SUBTRACT', 1., lp); g = n('ShaderNodeMixShader', {0: n.m('MULTIPLY', r, vis), 1: n('ShaderNodeBsdfTransparent', {0: (*tint, 1)}).outputs[0], 2: n('ShaderNodeBsdfGlossy', {0: (1, 1, 1, 1), 1: rough}).outputs[0]}).outputs[0]
        sm = n.m('MULTIPLY', n.ss(n.noise(38., 6., None, .62), .56, .80), n.ss(n.noise(700., 2.), .35, .65, .4, 1.)); sp = n.ss(n.noise(420., 1.), .735, .76); d = n.m('MULTIPLY', n.m('MULTIPLY', n.m('MAXIMUM', sm, n.m('MULTIPLY', sp, 1.6)), grime), vis)
        n.out(n('ShaderNodeMixShader', {0: d, 1: g, 2: n('ShaderNodeBsdfPrincipled', {'Base Color': (.75, .74, .70, 1), 'Roughness': .55}).outputs[0]}).outputs[0])
    glassy('Instrument glass', (.96, .97, .96), .022, .30, .055); glassy('HUD glass', (.93, .985, .945), .010, .10, .016, .0); glassy('HUD lens', (.55, .75, .62), .06, .5, .03)
    # coated exit lens: dark glass whose reflection changes from teal through yellow-green to magenta towards the rim
    n = new('HUD exit lens'); u = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]}).outputs[0]; fc = n('ShaderNodeLayerWeight', {0: .5}).outputs['Facing']; x = n.m('ADD', u, n.m('MULTIPLY', n.m('SUBTRACT', fc, .4), .35)); rp = n('ShaderNodeValToRGB', {0: x}); e = rp.color_ramp.elements
    e[0].color = (.05, .46, .44, 1); e[0].position = 0.; e[1].color = (.14, .03, .16, 1); e[1].position = 1.
    for p_, c_ in ((.46, (.07, .52, .42)), (.62, (.34, .56, .13)), (.74, (.58, .50, .09)), (.84, (.60, .08, .24)), (.93, (.36, .05, .28))): q_ = e.new(p_); q_.color = (*c_, 1)
    lp = n('ShaderNodeLightPath').outputs['Is Shadow Ray']; r = n.m('ADD', .15, n.m('MULTIPLY', n.m('POWER', fc, 3.), .55)); dust = n.m('MULTIPLY', n.ss(n.noise(420., 1.), .72, .76), .10)
    b_ = n('ShaderNodeBsdfPrincipled', {'Base Color': (.0035, .0075, .0070, 1), 'Roughness': .03, 'IOR': 1.6, 'Specular IOR Level': .35}).outputs[0]; m_ = n('ShaderNodeMixShader', {0: r, 1: b_, 2: n('ShaderNodeBsdfGlossy', {0: rp.outputs[0], 1: .018}).outputs[0]}).outputs[0]; n.out(n('ShaderNodeMixShader', {0: dust, 1: m_, 2: n('ShaderNodeBsdfPrincipled', {'Base Color': (.5, .5, .48, 1), 'Roughness': .7}).outputs[0]}).outputs[0])
    n = new('HUD glass edge'); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': (.075, .095, .105, 1), 'Roughness': .10, 'IOR': 1.52, 'Coat Weight': .6, 'Coat Roughness': .05}).outputs[0])
    for k, e in (('MFD left', 1.25), ('MFD right', 1.25), ('DED', 1.3), ('RWR', 1.1), ('Live', 1.0)):
        n = new(k); t = n.img(TX+{'MFD left': 'mfd_map', 'MFD right': 'mfd_stores', 'DED': 'ded', 'RWR': 'rwr', 'Live': 'live'}[k]+'.png'); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': (.006, .007, .007, 1), 'Roughness': .25, 'Specular IOR Level': .4, 'Emission Color': t.outputs[0], 'Emission Strength': e}).outputs[0])
    n = new('HUD symbols'); t = n.img(TX+'hud_symbols.png'); vis = n.m('MULTIPLY', n.m('SUBTRACT', 1., n('ShaderNodeLightPath').outputs['Is Shadow Ray']), n.m('SUBTRACT', 1., n('ShaderNodeNewGeometry').outputs['Backfacing'])); n.out(n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfTransparent', {0: n.mix(n.m('MULTIPLY', t.outputs[0], vis), (1., 1., 1.), (.04, .34, .10))}).outputs[0], 1: n('ShaderNodeEmission', {0: (.025, 1., .12, 1), 1: n.m('MULTIPLY', n.m('MULTIPLY', t.outputs[0], 1.7), vis)}).outputs[0]}).outputs[0])
def asset_mark(cols, desc):
    for c in cols: c.asset_mark(); c.asset_data.description = desc[c.name]
