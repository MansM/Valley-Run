"""Calculates the land for Unreal and writes game/export/world: height.r16 (16 bit), mask.png and tint.png (ground kinds and colours of film3.py), far.npz (mountains round it), river_*.glb, trees.bin, stones.bin, valley_map.png and world.json.
  <venv python> game/world/make_world.py [part ...]      parts: soil land far river trees stones map info"""
import os, sys, json, math, time, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); _path = list(sys.path); import land as W
from land import T, S, R, st, fbm
from concurrent.futures import ProcessPoolExecutor
OUT = os.path.join(os.path.dirname(W.HERE), 'export', 'world'); STEP = 3.; NX, NY = 10161, 5335; Y0, X0 = -15480., -8001.                # NX points to the north, NY to the east
HALF = 5080; Z_MID, Z_SCALE = 640., 400.                                                       # Unreal: height = Z_MID + (value-32768)/128*Z_SCALE/100
T0 = time.time(); log = lambda *a: print('WORLD %6.1fs' % (time.time()-T0), *a, flush=True)
def pool(): sys.path[:] = _path; return ProcessPoolExecutor(max(2, (os.cpu_count() or 4)//2))
# ------------------------------------------------------------------ land
def ground(x, y, H, sl, os_):
    """what the ground is made of: rock, gravel bar, under water, damp; and its tint (attributes() in film3.py). Extra: 1 on the mown grass of the airfield"""
    o, s = os_; n = o-T.centre(s); w = T.halfwidth(s); rel = H-T.floor(x, y); g = T.gentle(s, o); n1 = fbm(x, y, 1/70., 4); n2 = fbm(x, y, 1/260., 3); C = lambda *c: np.array(c); M = W.open_(x, y)
    rock = np.clip(st(.70, 1.15, sl+n1*.5+.10*n2)+.80*st(720, 900, rel+110*n1+60*n2), 0, 1); bar = (1-st(1.9, 3.3, rel+n1*1.3))*(1-st(w+8, w+30+20*g, np.abs(n)+6*n1)); wet = 1-st(-.55, .15, rel); wet = wet*(np.abs(n) < w+30); damp = (1-st(.05, .75, rel+.25*n1))*(np.abs(n) < w+14)
    warm = np.clip(.5+n2*.9, 0, 1)[..., None]; grass = C(.66, .92, .60)*(1-warm)+C(.86, .92, .64)*warm; stone = C(1.05, 1., .95)*(1-warm)+C(1.20, 1.06, .90)*warm; tint = grass*(1-rock[..., None])+stone*rock[..., None]; b = np.clip(bar, 0, 1); tint = tint*(1-b[..., None])+C(1.12, 1.19, 1.25)*b[..., None]
    snow = st(840, 980, rel+90*n1+40*n2)*(1-st(1., 1.6, sl)); meadow = (1-M)*(1-st(.35, .6, sl))*(1-b)*(1-wet)*st(24, 60, np.abs(n)); return rock, b, wet, damp, tint, snow, np.maximum(W.flat(x, y), .9*meadow), M
def rows(k):
    """a strip of the land: heights and ground"""
    a, b = k; x = X0+STEP*np.arange(a, b); y = Y0+STEP*np.arange(-1, NX+1); Xg, Yg = np.meshgrid(np.r_[x[0]-STEP, x, x[-1]+STEP], y, indexing='ij'); os_ = T.locate(Xg, Yg); H = W.height(Xg, Yg, os_); gx, gy = np.gradient(H, STEP); c = (slice(1, -1), slice(1, -1)); G = ground(Xg[c], Yg[c], H[c], np.hypot(gx, gy)[c], (os_[0][c], os_[1][c])); rock, bar, wet, damp, tint, snow, field, M = G
    q = lambda v: np.clip(v*255+.5, 0, 255).astype(np.uint8); return a, H[c].astype(np.float32), np.stack([q(rock), q(bar), q(np.maximum(wet, damp*.55)), q(snow)], -1), np.stack([q(tint[..., 0]/1.4), q(tint[..., 1]/1.4), q(tint[..., 2]/1.4), q(field)], -1)
def land():
    from PIL import Image; H = np.empty((NY, NX), np.float32); A = np.empty((NY, NX, 4), np.uint8); B = np.empty_like(A); n = 48
    with pool() as ex:
        for a, h, m, t in ex.map(rows, [(i, min(i+n, NY)) for i in range(0, NY, n)]): H[a:a+len(h)] = h; A[a:a+len(h)] = m; B[a:a+len(h)] = t
    log('heights', H.min(), H.max()); v = np.clip(np.round((H-Z_MID)*100*128/Z_SCALE+32768), 0, 65535).astype('<u2'); [Image.fromarray(v[:, a:b]).save(os.path.join(OUT, f'height_{k}.png')) for k, a, b in (('south', 0, HALF+1), ('north', HALF, NX))];          # Unreal takes at most 32 blocks of 254 a side: two pieces with one common edge
    np.save(os.path.join(OUT, 'height.npy'), H)
    for nm, a in (('mask', A), ('tint', B)): Image.merge('RGBA', [Image.fromarray(a[..., c]).resize((8192, 4096), Image.BILINEAR) for c in range(4)]).save(os.path.join(OUT, nm+'.png'))          # one channel at a time: the fourth is no transparency
    log('land written')
# ------------------------------------------------------------------ mountains beyond
def far_rows(k): x, y = np.meshgrid(k, FY, indexing='ij'); os_ = T.locate(x, y); return W.height(x, y, os_).astype(np.float32)
FS = 140.; FX, FY = np.arange(-46200., 46201., FS), np.arange(-53200., 53201., FS)
def far():
    with pool() as ex: H = np.vstack(list(ex.map(far_rows, np.array_split(FX, 64))))
    # the rim sinks a little under the fine land, so that no gap shows; inside it there is nothing
    X, Y = np.meshgrid(FX, FY, indexing='ij'); inside = np.maximum(np.maximum(X0-X, X-(X0+STEP*(NY-1))), np.maximum(Y0-Y, Y-(Y0+STEP*(NX-1)))); H = H-st(0, -FS*2, inside)*30; keep = inside > -FS*1.6; i = np.arange(H.size).reshape(H.shape); q = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]; a, b, c, d = i[:-1, :-1][q], i[1:, :-1][q], i[1:, 1:][q], i[:-1, 1:][q]
    glb(os.path.join(OUT, 'far.glb'), np.stack([X, Y, H], -1).reshape(-1, 3), np.r_[np.c_[a, b, c], np.c_[a, c, d]], np.stack([X/8000, Y/8000], -1).reshape(-1, 2)); log('far mountains', H.min(), H.max(), int(q.sum())*2, 'triangles')
# ------------------------------------------------------------------ writing models: film axes -> glTF (x, z, -y), as Blender does it
def glb(path, V, F, uv, uv2=None, col=None, name='mesh', parts=None):
    """parts: [(material name, faces)], or one material for all"""
    V = np.asarray(V, np.float32); parts = parts or [(name, F)]; allF = np.vstack([f for _, f in parts]); used, inv = np.unique(allF, return_inverse=True); inv = inv.reshape(-1, 3); V = V[used]; uv = np.asarray(uv, np.float32)[used]; P = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); e1, e2 = P[inv[:, 1]]-P[inv[:, 0]], P[inv[:, 2]]-P[inv[:, 0]]; fn = np.cross(e1, e2); N = np.zeros_like(P); [np.add.at(N, inv[:, k], fn) for k in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    at = [('POSITION', P, 'VEC3'), ('NORMAL', N, 'VEC3'), ('TEXCOORD_0', uv, 'VEC2')]+([('TEXCOORD_1', np.asarray(uv2, np.float32)[used], 'VEC2')] if uv2 is not None else [])+([('COLOR_0', np.asarray(col, np.float32)[used], 'VEC4')] if col is not None else [])
    buf = b''; views, acc = [], []
    def put(a, typ, ct, target, mm=False):
        nonlocal buf; d = a.tobytes(); views.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(d), target=target)); q = dict(bufferView=len(views)-1, componentType=ct, count=len(a) if typ != 'SCALAR' else a.size, type=typ); mm and q.update(min=a.min(0).tolist(), max=a.max(0).tolist()); acc.append(q); buf += d+b'\0'*(-len(d) % 4); return len(acc)-1
    A = {k: put(a.astype(np.float32), t, 5126, 34962, k == 'POSITION') for k, a, t in at}; prim, mats, i = [], [], 0
    for m, f in parts: g = inv[i:i+len(f)]; i += len(f); prim.append(dict(attributes=A, indices=put(g.astype(np.uint32).ravel(), 'SCALAR', 5125, 34963), material=len(mats))); mats.append(dict(name=m, doubleSided=True))
    J = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)], meshes=[dict(name=name, primitives=prim)], materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])).encode(); J += b' '*(-len(J) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 12+8+len(J)+8+len(buf))+struct.pack('<II', len(J), 0x4E4F534A)+J+struct.pack('<II', len(buf), 0x004E4942)+buf)
# ------------------------------------------------------------------ water
def river():
    """the simulated water of the film where it exists, a calmer surface up- and downstream. Vertex colour: speed along and across the stream (0.5 = still, 1 = 6 m/s), foam, depth (1 = 4 m)"""
    z = np.load(os.path.join(W.FILM, 'assets', 'river', 'river_full.npz')); v, f, sn, fl, dep, foam, tb = (z[k].astype(np.float32) if z[k].dtype != np.int32 else z[k] for k in ('verts', 'tris', 'pos_sn', 'flow_sn', 'depth', 'foam', 'turb')); lv, ls = z['level'], z['level_s']; log('film water', v.shape, 's', sn[:, 0].min(), sn[:, 0].max(), 'level over floor', float(lv.mean()), 'flow', np.abs(fl).max(0), 'foam', foam.max())
    pack = lambda fl, foam, dep: np.stack([.5+fl[:, 0]/12, .5+fl[:, 1]/12, np.clip(foam, 0, 1), np.clip(dep/4, 0, 1)], 1); ext = {}; s0, s1 = float(sn[:, 0].min()), float(sn[:, 0].max()); base = float(lv.mean()); parts = []
    c = sn[f].mean(1)[:, 0]
    for i, a in enumerate(np.arange(math.floor(s0/900)*900, s1, 900.)): k = (c >= a) & (c < a+900); k.any() and parts.append((f'river_film_{i:02d}', v, f[k], sn, pack(fl, foam, dep)))
    def strip(a, b, nm, lv0, side):
        q = np.arange(a, b+.1, 6.); e = np.linspace(-1.12, 1.12, 25); Sg, E = np.meshgrid(q, e, indexing='ij'); w = T.halfwidth(Sg); n = E*(w+3); x, y, _, _ = T.frame(Sg, T.centre(Sg)+n); D = T.depth(Sg); rif = 1/(1+np.exp((D-1.75)*4)); far_ = np.clip(np.abs(Sg-(b if side < 0 else a))/400, 0, 1); z_ = T.floor(x, y)+base+(lv0-base)*(1-far_); bedz = T.bed(Sg, n); dp = np.clip(base-bedz, 0, 5); u = (1.3+2.4*rif)*np.clip(1-np.abs(E)**4, .05, 1); fo = np.clip(rif*1.25-.55+.5*fbm(Sg, n, 1/9., 3), 0, 1)*np.clip(1.2-np.abs(E), 0, 1)
        m1, m2 = Sg.shape; k = np.arange((m1-1)*m2).reshape(m1-1, m2)[:, :-1].ravel(); F = np.r_[np.c_[k, k+m2, k+m2+1], np.c_[k, k+m2+1, k+1]]; V = np.stack([x, y, z_], -1).reshape(-1, 3); nrm = np.cross(V[F[0, 1]]-V[F[0, 0]], V[F[0, 2]]-V[F[0, 0]]); F = F if nrm[2] > 0 else F[:, ::-1]; parts.append((nm, V, F, np.stack([Sg, n], -1).reshape(-1, 2), pack(np.stack([u, 0*u], -1).reshape(-1, 2), fo.ravel(), dp.ravel())))
    lo = float(lv[:40].mean()); hi = float(lv[-40:].mean()); n = 1500.          # the level counts from the valley floor
    for i, a in enumerate(np.arange(T.SMIN+10, s0, n)): strip(a, min(a+n, s0+2), f'river_up_{i:02d}', lo, -1)
    for i, a in enumerate(np.arange(s1-2, T.SMAX-10, n)): strip(a, min(a+n, T.SMAX-10), f'river_down_{i:02d}', hi, 1)
    for nm, V, F, uv, col in parts: k = V[F].min(1).min(0); glb(os.path.join(OUT, nm+'.glb'), V, F, uv/8., None, col, nm)
    json.dump([p[0] for p in parts], open(os.path.join(OUT, 'river.json'), 'w')); log('water', len(parts), 'pieces, level over the floor', round(base, 2), 'at the ends', round(lo, 2), round(hi, 2))
# ------------------------------------------------------------------ trees and stones: records of 8 floats: kind, x, y, z, turn, size, lean x, lean y
SPECIES = ['spruce_young', 'spruce_mid', 'spruce_old', 'spruce_ragged', 'pine_a', 'pine_b', 'birch_a', 'birch_b', 'snag']
def tree_piece(k):
    seed, a, b, N = k; r = np.random.default_rng(seed); s = r.uniform(a, b, N); o = np.where(r.random(N) < .62, r.uniform(26, 620, N), 26+r.uniform(0, 1900, N))*r.choice([-1, 1], N); x, y, _, _ = T.frame(s, o); os_ = T.locate(x, y); ok = (np.abs(os_[0]-o) < 30); return keep_trees(r, x[ok], y[ok], (os_[0][ok], os_[1][ok]), 1.)
def plain_piece(k): seed, N = k; r = np.random.default_rng(seed); x, y = r.uniform(-4200, 5200, N), r.uniform(5400, 14900, N); ok = W.open_(x, y) < .55; x, y = x[ok], y[ok]; return keep_trees(r, x, y, T.locate(x, y), 1., True)
def keep_trees(r, x, y, os_, dens, plain=False):
    o, s = os_; h, gx, gy = W.slope(x, y); sl = np.hypot(gx, gy); rel = h-T.floor(x, y); g = T.gentle(s, o); n = np.abs(o-T.centre(s))-T.halfwidth(s); M = W.open_(x, y)
    den = (.80+1.5*fbm(x, y, 1/150., 4)+.75*g)*(1-st(.90, 1.40, sl))*(1-st(560, 740, rel+150*fbm(x, y, 1/260., 3)))*st(7, 20, n+8*fbm(x, y, 1/30., 2))
    wood = st(.02, .16, fbm(x+300, y-70, 1/750., 4)+.25*fbm(x, y, 1/120., 3)); den = den*np.where(M < .6, wood*1.1, 1.) if True else den; a, b = W.field(x, y); d = np.hypot(np.maximum(np.abs(a)-1900, 0), np.maximum(np.maximum(b-700, -330-b), 0)); den = den*st(20, 160, d)*(1-np.exp(-(np.abs(b)/170)**4)*(np.abs(a) < 4200))         # nothing on the airfield and under the approach
    for p in list(S.PYL)+[-214., 214.]: den = den*(np.hypot(x-(float(S.cx(S.BY))+p), y-S.BY) > 17)
    k = r.random(len(x)) < den*dens; x, y, h, o, s, sl, rel, g, n, gx, gy = [q[k] for q in (x, y, h, o, s, sl, rel, g, n, gx, gy)]; m = len(x); on = np.ones(m)
    w = np.stack([.10+.25*(n < 40), .34+.1*(1-g), .22+.45*g, .10+.12*g, .07+.35*st(.5, .9, sl), .05+.22*st(.5, .9, sl), .02+.45*(n < 55)*st(60, 10, rel), .02+.30*(n < 70)*st(60, 10, rel), .025*on], 1)*(1+1.2*np.clip(np.stack([fbm(x+i*777, y, 1/90., 2) for i in range(9)], 1), -.7, 1)); c = np.cumsum(np.clip(w, .001, None), 1); kind = (r.random(m)[:, None]*c[:, -1:] > c).sum(1); sc = np.clip(r.normal(1, .17, m), .62, 1.5)*(1-.40*st(380, 640, rel))
    return np.stack([kind, x, y, h-.12, r.uniform(0, 6.283, m), sc, np.clip(gx, -.4, .4)*.10, np.clip(gy, -.4, .4)*.10], 1).astype(np.float32)
def trees():
    e = np.linspace(T.SMIN+10, T.SMAX-10, 41); jobs = [(100+i, e[i], e[i+1], 52000) for i in range(40)]
    with pool() as ex: A = list(ex.map(tree_piece, jobs)); B = list(ex.map(plain_piece, [(900+i, 60000) for i in range(8)]))
    a = np.vstack(A+B); # two trees never stand in each other
    from scipy.spatial import cKDTree; p = cKDTree(a[:, 1:3]).query_pairs(1.9, output_type='ndarray'); a = np.delete(a, np.unique(p[:, 1]), 0); a = a[np.argsort(a[:, 0], kind='stable')]; a.tofile(os.path.join(OUT, 'trees.bin')); log('trees', len(a), dict(zip(SPECIES, np.bincount(a[:, 0].astype(int), minlength=9).tolist())))
def stones():
    """boulders of the film, and the same kind of boulders up- and downstream; loose stones on the bars"""
    b = dict(np.load(os.path.join(W.FILM, 'boulders.npz'))); L = [np.stack([b['kind'], b['x'], b['y'], b['z']+b['r']*.22, b['rot'], b['r'], 0*b['r'], 0*b['r']], 1)]
    for seed, a, c in ((5, T.SMIN+30, W.OLD[0]+40), (6, W.OLD[1]-40, T.SMAX-30)):
        r = np.random.default_rng(seed); N = int(30000*(c-a)/12700); s = r.uniform(a, c, N); w = T.halfwidth(s); n = r.normal(0, .78, N)*w; rif = 1/(1+np.exp((T.depth(s)-1.75)*4)); kn = T.I(s, T._KN); edge = np.exp(-((np.abs(n)-w)/5.)**2); outb = np.clip(kn*np.sign(n), 0, 1); k = r.random(N) < np.clip(.05+.42*rif+.30*edge+.30*outb*edge, 0, .9)*.36*np.clip(.55+1.4*fbm(s, n, 1/60., 2), .1, 1.6); s, n = s[k], n[k]; q = np.clip(.42*(1-r.random(len(s)))**(-1/2.3), .42, 3.4); m = np.abs(n) < 34; s, n, q = s[m], n[m], q[m]; x, y, _, _ = T.frame(s, T.centre(s)+n); z = T.floor(x, y)+T.bed(s, n); L.append(np.stack([r.integers(0, 8, len(s)), x, y, z+q*.22, r.uniform(0, 6.283, len(s)), q, 0*q, 0*q], 1))
    r = np.random.default_rng(31); N = 210000; s = r.uniform(T.SMIN+30, T.SMAX-30, N); sd = r.choice([-1, 1], N); n = T.halfwidth(s)+r.exponential(9, N)-5; o = T.centre(s)+sd*n; x, y, _, _ = T.frame(s, o); g = T.gentle(s, o); k = r.random(N) < np.clip(.35+.5*fbm(x, y, 1/18., 3)-.25*g*(n > T.halfwidth(s)+12), 0, 1); s, o, x, y = s[k], o[k], x[k], y[k]; z = W.height(x, y, (o, s)); q = np.clip(.13*(1-r.random(len(x)))**(-1/2.1), .13, .8); L.append(np.stack([r.integers(0, 8, len(x)), x, y, z+q*.15, r.uniform(0, 6.283, len(x)), q, 0*q, 0*q], 1))
    a = np.vstack(L).astype(np.float32); a = a[np.argsort(a[:, 0], kind='stable')]; a.tofile(os.path.join(OUT, 'stones.bin')); log('stones', [len(q) for q in L])
def soil():
    """the five ground textures of the film, two files each for Unreal: colour + height, and slope x, slope y, roughness. Slopes are taken from the height, so that the direction of the picture is known"""
    from PIL import Image; d = os.path.join(W.FILM, 'assets', 'rocks', 'tex'); M = json.load(open(os.path.join(d, 'meta.json')))
    for k, m in M.items():
        o = lambda e: Image.open(os.path.join(d, k+e)); h = np.asarray(o('_hgt.png'), float); h = (h if h.ndim == 2 else h[..., 0]); h = h/(65535. if h.max() > 300 else 255.); c = o('_col.jpg').convert('RGB'); n = c.size[0]; h = np.asarray(Image.fromarray(h.astype(np.float32)).resize((n, n), Image.BILINEAR)); r = np.asarray(o('_rgh.jpg').convert('L').resize((n, n))); px = m['tile_m']/n; z = h*m['height_range_m']; gx = (np.roll(z, -1, 1)-np.roll(z, 1, 1))/2/px; gy = (np.roll(z, -1, 0)-np.roll(z, 1, 0))/2/px
        q = lambda a: np.clip(a*255+.5, 0, 255).astype(np.uint8); Image.fromarray(np.dstack([np.asarray(c), q((h-h.min())/np.ptp(h))]), 'RGBA').save(os.path.join(OUT, f'soil_{k}_c.png')); Image.fromarray(np.dstack([q(.5-gx/3), q(.5-gy/3), r]), 'RGB').save(os.path.join(OUT, f'soil_{k}_n.png')); log(k, n, 'steepest', float(np.percentile(np.abs(gx), 99).round(2)))
# ------------------------------------------------------------------ map picture for the left display, and what the game must know
BOX = (-8000., 15000., 8000., -15400.)
def pic():
    from PIL import Image; H = np.load(os.path.join(OUT, 'height.npy')); e = 4; h = H[::e, ::e].T[::-1]; px = STEP*e; gy, gx = np.gradient(h, px); y = Y0+STEP*e*np.arange(h.shape[0])[::-1]; x = X0+px*np.arange(h.shape[1]); X, Y = np.meshgrid(x, y); o, s = T.locate(X, Y); riv = np.abs(o-T.centre(s)) < 34; rel = h-T.floor(X, Y); sh = np.clip(.62+(gx*.75-gy*.65)*-.62, .22, 1.25); q = np.clip(rel/900, 0, 1)[..., None]
    c = np.where(q < .25, np.array([.13, .24, .11])+q*4*np.array([.10, .06, .02]), np.where(q < .6, np.array([.23, .30, .13])+(q-.25)/.35*np.array([.16, .03, .03]), np.array([.39, .33, .16])+(q-.6)/.4*np.array([.10, .12, .16])))*sh[..., None]; lv = np.floor(rel/60.); c[(lv != np.roll(lv, 1, 0)) | (lv != np.roll(lv, 1, 1))] *= .74; c[riv] = (.06, .26, .46); a, b = W.field(X, Y); c[(np.abs(a) < W.RW_L/2) & (np.abs(b) < 34)] = (.85, .85, .82)
    im = Image.fromarray((np.clip(c, 0, 1)*205).astype('uint8')); px0 = lambda v: (v-X0)/px; py0 = lambda v: (y[0]-v)/px; im.transform((2048, 3891), Image.AFFINE, ((BOX[2]-BOX[0])/2048/px, 0, px0(BOX[0]), 0, (BOX[1]-BOX[3])/3891/px, py0(BOX[1])), Image.BILINEAR).resize((2048, 4096), Image.LANCZOS).save(os.path.join(OUT, 'valley_map.png')); log('map')
def info():
    at = lambda a, b: [float(q) for q in W.place(a, b)]; s = np.arange(T.SMIN+200, T.SMAX-200, 60.); x, y, _, _ = T.frame(s, 0*s); up = W.RW_H; pk = lambda q: float(T.frame(q, 0.)[0]); hd = lambda q: math.degrees(math.atan2(-float(T.I(q, T._tx)), float(T.I(q, T._ty)))); a0 = at(W.RW_L/2-60, 0); z = lambda q, h: float(T.floor(*T.frame(q, 0.)[:2]))+h
    st_ = [dict(name='Runway 19, towards the valley', x=a0[0], y=a0[1], z=W.RW_Z, heading=up+180, speed=0, gear=True), dict(name='The valley, as in the film', x=float(T.frame(0., 0.)[0]), y=float(T.frame(0., 0.)[1]), z=z(0, 150), heading=hd(0.), speed=250, gear=False), dict(name='Valley from its upper end', x=float(T.frame(T.SMIN+900, 0.)[0]), y=float(T.frame(T.SMIN+900, 0.)[1]), z=z(T.SMIN+900, 160), heading=hd(T.SMIN+900), speed=230, gear=False)]
    f = 6000.; p = at(-W.RW_L/2+300-f, 0); st_.append(dict(name='Final approach, runway 01', x=p[0], y=p[1], z=W.RW_Z+f*math.tan(math.radians(3)), heading=up, speed=84, gear=True)); json.dump(dict(starts=st_, route=[[float(a), float(b)] for a, b in zip(x, y)], point=[float(S.cx(S.BY)), S.BY, 50.], map=list(BOX), runway=dict(x=float(W.RW_C[0]), y=float(W.RW_C[1]), z=W.RW_Z, heading=up, length=W.RW_L, width=W.RW_W), land=dict(nx=NX, ny=NY, half=HALF, step=STEP, x0=X0, y0=Y0, z_mid=Z_MID, z_scale=Z_SCALE)), open(os.path.join(OUT, 'world.json'), 'w'), indent=1); log('info', [q['name'] for q in st_])
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for p in sys.argv[1:] or ['soil', 'land', 'far', 'river', 'trees', 'stones', 'map', 'info']: (pic if p == 'map' else globals()[p])()
