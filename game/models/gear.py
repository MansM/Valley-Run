"""Landing gear of the F-16C Block 50/52: legs, wheels, wells and door frames, made after a US Air Force photo of a taxiing F-16C seen from the front (public domain) and one from the side.
Published sizes: tyres 27.75 x 8.75 and 18 x 5.7 inches, wheelbase 4.0 m, track 2.37 m. Everything else is measured in the photo or fitted to the jet: ESTIMATE.
How it folds, after films of real F-16s on jacks (watched, nothing taken over): the doors open first and stay wide open. A main leg is a triangle, a shock strut from the side of the body (A) and a lower strut from the belly (B) that meet at the axle (C). It turns
about the line A-B forwards; the wheel stays upright between belly and door and tips over only at the end, hub upwards, struts below it. The nose leg turns about P backwards, its wheel turns flat at the end. The doors close last. The exact numbers were searched by
computer so that nothing touches (game/test/test_fold.py checks it). The places where the wheels touch the ground are the same numbers as LEG in film/sim/jet.c.
Model space of the film: metres, +X right wing, +Y nose, +Z up. Legs hang free (no weight on them)."""
import bpy, math, numpy as np
from mathutils import Matrix, Quaternion, Vector
V = lambda *a: np.array(a, float); pi = math.pi
RM, RN = .3524, .2286; WM, WN = .222, .145
SHIFT = -.25          # the numbers below were first set 25 cm too far forward; everything is moved back when it is written. Checked with a photo of an F-16CJ exactly from the side: .64 m from the lower lip of the intake to the nose wheel, 5.2 m from the main wheel to the end of the nozzle
A, B, C, W = V(.6444, -1.8955, -.6145), V(.1476, -1.9756, -.7811), V(.985, -2.25, -2.0+RM), V(1.185, -2.25, -2.0+RM); # right side; the left one is its mirror image
P, WN0 = V(0, 1.86, -.84), V(0, 1.75, -1.95+RN); D, L = V(0, 1.02, -.86), V(0, 1.795, -1.30)                                  # nose: hinge, wheel, brace from the body to the leg
SWING = [.32, .985]; MAIN = dict(turn=100.604, axle=(-.5416, .1867, 1.), tip=[.5611, .9022], door=100.37); NOSE = dict(turn=-87.3, twist=-90., tip=[.727, .973], door=95.8); WIDE = 1.35                              # how they fold, see places(); WIDE: opening and door of the nose wheel against the film's, whose 41 cm are too narrow for the tyre of 46 cm
HINGE = -.43; DOOR = [(-.22, .10), (-.30, .52), (-.42, .74), (-.60, .79), (-1.55, .805), (-2.02, .80), (-2.05, .74), (-2.07, .60), (-2.09, .36), (-2.09, .10)]                                          # main door: y, x seen from below, and the height of its hinge on the side of the body. After a photo of an F-16CJ from the side: hinge 1.41 m above the ground. The film paints the outer line lower, at the edge of the belly, and cuts off the rear corner, where the struts come out
# ------------------------------------------------------------------ small builders: every one gives (points, faces)
class Mesh:
    def __init__(s): s.v, s.f, s.m, s.n = [], [], [], 0; s.mats = []
    def add(s, g, mat):
        v, f = g; mat in s.mats or s.mats.append(mat); s.v.append(np.asarray(v, float)); s.f += [tuple(i+s.n for i in q) for q in f]; s.m += [s.mats.index(mat)]*len(f); s.n += len(v); return s
    def object(s, name, origin=(0, 0, 0), flip=False, smooth=35):
        v = np.vstack(s.v); o = np.array(origin, float); v = v*(-1, 1, 1) if flip else v; o = o*(-1, 1, 1) if flip else o; f = [q[::-1] for q in s.f] if flip else s.f; me = bpy.data.meshes.new(name); me.from_pydata((v-o).tolist(), [], f); [me.materials.append(material(m)) for m in s.mats]; me.polygons.foreach_set('material_index', s.m)
        me.polygons.foreach_set('use_smooth', [True]*len(s.f)); ob = bpy.data.objects.new(name, me); ob.location = o+(0, SHIFT, 0); bpy.context.scene.collection.objects.link(ob); import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); [setattr(e, 'smooth', len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(smooth)) for e in b.edges]; b.to_mesh(me); b.free(); return ob
def frame(d): d = np.asarray(d, float); d = d/np.linalg.norm(d); h = V(0, 0, 1) if abs(d[2]) < .9 else V(0, 1, 0); x = np.cross(h, d); x /= np.linalg.norm(x); return x, np.cross(d, x), d
def lathe(o, d, prof, n=32, cap=True, phase=0., x=None):
    """turned part: prof = [(radius, along d), ...]"""
    X, Y, Z = frame(d)
    if x is not None: X = np.asarray(x, float)-Z*np.dot(x, Z); X /= np.linalg.norm(X); Y = np.cross(Z, X)
    a = np.arange(n)*2*pi/n+phase; v = np.vstack([np.asarray(o)+r*(np.cos(a)[:, None]*X+np.sin(a)[:, None]*Y)+h*Z for r, h in prof]); f = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(prof)-1) for j in range(n)]
    if cap: f += [tuple(range(n))[::-1], tuple((len(prof)-1)*n+j for j in range(n))]
    return v, f
def rod(p, q, r, n=16): p, q = np.asarray(p, float), np.asarray(q, float); l = np.linalg.norm(q-p); return lathe(p, q-p, [(r, 0), (r, l)], n)
def pipe(pts, r, n=8):
    pts = [np.asarray(p, float) for p in pts]; fine = []
    for i in range(len(pts)-1):
        a, b, c, d = pts[max(i-1, 0)], pts[i], pts[i+1], pts[min(i+2, len(pts)-1)]; fine += [.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3) for t in np.linspace(0, 1, 7)[:-1]]
    fine.append(pts[-1]); T = np.gradient(np.array(fine), axis=0); x = frame(T[0])[0]; R = []
    for p, t in zip(fine, T): t = t/np.linalg.norm(t); x = x-t*np.dot(x, t); x /= np.linalg.norm(x); y = np.cross(t, x); a = np.arange(n)*2*pi/n; R.append(p+r*(np.cos(a)[:, None]*x+np.sin(a)[:, None]*y))
    return np.vstack(R), [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(R)-1) for j in range(n)]
def box(c, s, R=None, bev=.004):
    s = np.asarray(s, float)/2; q = [];
    for z in (-1, 1): q += [(x*(s[0]-bx), y*(s[1]-by), z*(s[2]-bz)) for bx, by, bz in ((0, 0, 0),) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    v = np.array(q); v = v if R is None else v@np.asarray(R).T; return v+np.asarray(c), [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def beam(p, q, w0, h0, w1, h1, up, n=1):
    """a bar with a rectangular section that changes from p to q; w sideways, h along up"""
    p, q = np.asarray(p, float), np.asarray(q, float); d = (q-p)/np.linalg.norm(q-p); u = np.asarray(up, float)-d*np.dot(up, d); u /= np.linalg.norm(u); s = np.cross(d, u); R = []
    for t in np.linspace(0, 1, n+1): w, h = (w0+(w1-w0)*t)/2, (h0+(h1-h0)*t)/2; c = p+(q-p)*t; R += [c-s*w-u*h, c+s*w-u*h, c+s*w+u*h, c-s*w+u*h]
    return np.array(R), [(i*4+j, i*4+(j+1) % 4, i*4+4+(j+1) % 4, i*4+4+j) for i in range(n) for j in range(4)]+[(3, 2, 1, 0), (n*4, n*4+1, n*4+2, n*4+3)]
def slab(outline, t, o, x, y):
    """flat plate: outline in 2D (x, y directions from o), thickness t along x cross y"""
    x, y = np.asarray(x, float), np.asarray(y, float); z = np.cross(x, y); q = [np.asarray(o)+a*x+b*y for a, b in outline]; n = len(q); return np.array([p-z*t/2 for p in q]+[p+z*t/2 for p in q]), [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
# ------------------------------------------------------------------ materials
LOOK = {'white': ((.62, .63, .62), .38, 0., .30), 'dark': ((.075, .078, .082), .42, .1, .25), 'chrome': ((.72, .72, .74), .10, 1., .05), 'steel': ((.36, .36, .37), .32, 1., .25), 'tyre': ((.022, .022, .023), .82, 0., .45), 'tread': ((.040, .039, .038), .92, 0., .5), 'rubber': ((.018, .018, .019), .6, 0., .2), 'hole': ((.008, .008, .009), .9, 0., 0.), 'wellwhite': ((.50, .51, .49), .5, 0., .35), 'brake': ((.12, .105, .09), .55, .6, .4), 'yellow': ((.62, .42, .03), .5, 0., .2), 'lamp': ((.80, .82, .84), .12, .7, 0.), 'reflector': ((.9, .9, .9), .06, 1., 0.), 'hyd': ((.30, .31, .33), .25, 1., .15)}
for _n in ('white', 'tyre', 'tread'): _c, _r, _m, _d = LOOK[_n]; _q = V(.055, .048, .040) if _n == 'white' else V(.058, .055, .051); LOOK[_n+' spun'] = (tuple(V(*_c)+(_q-V(*_c))*.385*_d), _r+.19*_d, _m, 0.)      # a wheel that turns fast: dirt evenly spread
LOOK['holes spun'] = ((.36, .365, .36), .6, 0., 0.); LOOK['bolts spun'] = ((.53, .54, .53), .42, .1, 0.); LOOK['duct'] = ((.50, .505, .485), .38, 0., .10)
def material(n):
    m = bpy.data.materials.get('Gear '+n)
    if m: return m
    c, ro, me, dirt = LOOK[n]; m = bpy.data.materials.new('Gear '+n); m.use_nodes = True; t = m.node_tree; b = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value = me; g = t.nodes.new('ShaderNodeNewGeometry')
    def noise(sc, det): q = t.nodes.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; t.links.new(g.outputs['Position'], q.inputs['Vector']); r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = .42, .78; t.links.new(q.outputs[0], r.inputs[0]); return r.outputs[0]
    a, f = noise(14, 6), noise(70, 5); mu = t.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; t.links.new(a, mu.inputs[0]); mu.inputs[1].default_value = .75; t.links.new(f, mu.inputs[2]); s = t.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; t.links.new(mu.outputs[0], s.inputs[0]); s.inputs[1].default_value = dirt; s.use_clamp = True
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(s.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*c, 1); mx.inputs[7].default_value = (*((V(.055, .048, .040) if n not in ('tyre', 'tread') else V(.058, .055, .051))), 1); t.links.new(mx.outputs[2], b.inputs['Base Color'])
    r = t.nodes.new('ShaderNodeMath'); r.operation = 'MULTIPLY_ADD'; t.links.new(s.outputs[0], r.inputs[0]); r.inputs[1].default_value = .5; r.inputs[2].default_value = ro; r.use_clamp = True; t.links.new(r.outputs[0], b.inputs['Roughness']); return m
# ------------------------------------------------------------------ wheels
def wheel(m, c, a, R, w, hub, main, spun=False):
    """tyre, rim and hub round the axle a (unit vector to the outside) with the middle in c. spun: as it looks while it turns fast, holes and bolts drawn out into rings; the game shows it without turning it, because Unreal smears fast points along straight lines, out over the edge of the tyre"""
    if spun: add_ = m.add; m = type('Spun', (), dict(add=lambda s_, g, mat: add_(g, mat+' spun' if mat in ('white', 'tyre', 'tread') else mat)))()
    a = np.asarray(a, float); h = w/2; rim = R*.555 if main else R*.50; side = [(rim, -h*.80), (rim*1.10, -h*.93), (R*.80, -h*1.0), (R*.91, -h*.96), (R*.965, -h*.80), (R*.985, -h*.66)]; g = (-.42, -.14, .14, .42) if main else (-.30, .0, .30); tr = []
    for x in g: tr += [(R*.998, (x-.055)*w*.9), (R*.965, (x-.040)*w*.9), (R*.965, (x+.040)*w*.9), (R*.998, (x+.055)*w*.9)]
    m.add(lathe(c, a, side, 72, False), 'tyre'); m.add(lathe(c, a, [side[-1], *tr, (R*.985, h*.66)], 72, False), 'tread'); m.add(lathe(c, a, [(r, -x) for r, x in side[::-1]], 72, False), 'tyre')
    for s in (-1, 1): m.add(lathe(c, a*s, [(rim*1.01, h*.82), (rim*.985, h*.90), (rim*.94, h*.90), (rim*.90, h*.70), (rim*.86, h*.52), (rim*.55, h*(.40 if s > 0 else .30)), (rim*.40, h*(.46 if s > 0 else .30)), (.001, h*(.46 if s > 0 else .30))], 56, False), hub)
    x, y, _ = frame(a); n = 10 if main else 6
    if spun:
        f = lambda r: np.interp(r, [.55, .86], [.40, .52]) if main else 0; ring = lambda r0, r1, up, mat: m.add(lathe(c, a, [(rim*r0, h*f(r0)+up-.004), (rim*r0, h*f(r0)+up), (rim*r1, h*f(r1)+up), (rim*r1, h*f(r1)+up-.004)], 72, False), mat)
        if main: ring(.60, .80, .003, 'holes spun'); ring(.775, .81, .005, 'bolts spun')
        n = 0
    for i in range(n):                                                            # openings in the rim, bolts between them
        t = 2*pi*i/n; q = np.cos(t)*x+np.sin(t)*y; e = np.cross(a, q); o = c+q*rim*.705+a*h*.475; m.add(lathe(o, a, [(rim*.115, -.02), (rim*.115, .012), (rim*.085, .013), (rim*.085, -.004)], 14, True), 'hole' if main else hub); t += pi/n; q = np.cos(t)*x+np.sin(t)*y; m.add(lathe(c+q*rim*.79+a*h*.52, a, [(.0075, 0), (.0075, .012)], 6), 'steel')
    m.add(lathe(c+a*h*.44, a, [(rim*.30, 0), (rim*.30, .018), (rim*.24, .030), (rim*.10, .034), (.001, .034)], 28), 'steel' if main else hub); m.add(lathe(c-a*h*.2, -a, [(.05, 0), (.05, h*.9)], 20), 'steel')
# ------------------------------------------------------------------ main leg (right side)
def main_leg(side):
    fl = side == 'Left'; S = side+' '; out = []; unit = lambda q: q/np.linalg.norm(q); ax = unit(A-B)
    d = unit(C-B); L_ = np.linalg.norm(C-B); m = Mesh(); up = unit(np.cross(d, V(0, 1, 0)))*-1 if np.cross(d, V(0, 1, 0))[2] < 0 else unit(np.cross(d, V(0, 1, 0)))        # lower strut: a flat box girder with openings, thin pipes along it
    m.add(beam(B+d*.02, B+d*(L_*.46), .115, .075, .105, .085, up, 6), 'white'); m.add(beam(B+d*(L_*.46), C-d*.03, .105, .085, .070, .070, up, 6), 'white'); fw = V(0, 1, 0)-d*d[1]; fw = unit(fw)
    for i, t in enumerate(np.linspace(.10, .86, 9)):
        w = .5*(.115+(.07-.115)*t)
        for s in (-1, 1): m.add(lathe(B+d*(L_*t)+fw*s*(w+.0005), fw*s, [(.024-.006*t, -.002), (.024-.006*t, .0015), (.018, .0015)], 14), 'hole')
    m.add(rod(B-fw*.12, B+fw*.12, .034, 20), 'steel'); m.add(rod(B-fw*.095, B+fw*.095, .050, 20), 'white')
    for k, (r, o, mt) in enumerate(((.0075, .060, 'hyd'), (.006, .078, 'hyd'), (.011, .066, 'rubber'))): q = up*o+fw*(.02-.025*k); m.add(pipe([B+d*.04+q*.8, B+d*(L_*.3)+q, B+d*(L_*.62)+q*.92, C-d*.10+q*1.1, C-d*.02+q*1.5], r), mt)
    for t in (.3, .62): m.add(box(B+d*(L_*t)+up*.052, (.05, .07, .03), np.stack([fw, d, up], 1)), 'dark')
    out.append(m.object(S+'lower strut', B, fl))
    d = unit(C-A); L_ = np.linalg.norm(C-A); m = Mesh(); m.add(lathe(A, d, [(.056, -.05), (.074, -.02), (.074, .16), (.066, .17), (.066, .235), (.083, .245), (.083, .30), (.070, .315), (.070, .50), (.077, .51), (.077, .56), (.064, .575), (.064, .66), (.060, .67)], 32), 'white')          # shock strut, outer part
    m.add(rod(A-ax*.13, A+ax*.10, .040, 20), 'steel'); m.add(rod(A-ax*.09, A+ax*.06, .062, 24), 'white'); m.add(lathe(A+d*.36, d, [(.0725, 0), (.0725, .035)], 32), 'dark'); m.add(lathe(A+d*.45, d, [(.0725, 0), (.0725, .012)], 32), 'yellow'); q = unit(np.cross(d, V(0, 1, 0))); m.add(pipe([A+d*.05+q*.09, A+d*.25+q*.105, A+d*.5+q*.095, A+d*.64+q*.10], .009), 'rubber'); out.append(m.object(S+'shock strut', A, fl))
    m = Mesh(); m.add(lathe(C, -d, [(.044, .03), (.044, L_-.60)], 28), 'chrome'); m.add(lathe(C, -d, [(.060, -.01), (.060, .10), (.050, .13), (.046, .135)], 28), 'white'); out.append(m.object(S+'piston', C, fl))           # and its bright piston
    m = Mesh(); x = V(1, 0, 0); m.add(lathe(C, x, [(.050, -.055), (.066, -.05), (.066, .05), (.058, .06), (.058, .075)], 28), 'white'); m.add(lathe(C+x*.06, x, [(.165, 0), (.172, .006), (.172, .052), (.150, .058), (.150, .10)], 40), 'brake'); [m.add(lathe(C+x*(.066+.011*i), x, [(.176, 0), (.176, .004)], 40), 'steel') for i in range(4)]           # axle, brake
    for i in range(7): t = 2*pi*i/7; q = V(0, math.cos(t), math.sin(t)); m.add(lathe(C+x*.030+q*.115, x, [(.022, 0), (.022, .034)], 14), 'white')
    m.add(box(C+V(-.02, .06, .05), (.075, .09, .10)), 'white'); m.add(box(C+V(-.03, -.075, .02), (.05, .07, .13)), 'white'); m.add(pipe([C+V(-.03, .05, .11), C+V(.02, .13, .13), C+V(.05, .14, .02), C+V(.035, .11, -.03)], .009), 'rubber'); m.add(pipe([C+V(-.05, -.05, .10), C+V(-.01, -.14, .10), C+V(.04, -.13, .0)], .007), 'rubber'); m.add(rod(C, C+x*.15, .040, 20), 'steel'); out.append(m.object(S+'axle', C, fl))
    m = Mesh(); wheel(m, W, V(1, 0, 0), RM, WM, 'white', True); out.append(m.object(S+'wheel', W, fl)); m = Mesh(); wheel(m, W, V(1, 0, 0), RM, WM, 'white', True, True); out.append(m.object(S+'wheel spun', W, fl)); return out
# ------------------------------------------------------------------ nose leg
def nose_leg():
    out = []; unit = lambda q: q/np.linalg.norm(q); foot = V(0, WN0[1]+.03, WN0[2]+RN+.10); d = unit(foot-P); L_ = np.linalg.norm(foot-P); m = Mesh()
    m.add(lathe(P, d, [(.050, -.05), (.058, -.03), (.058, .10), (.066, .11), (.066, .20), (.055, .215), (.055, .36), (.068, .37), (.068, .43), (.060, .44), (.060, .47)], 28), 'white'); m.add(rod(P-V(.16, 0, 0), P+V(.16, 0, 0), .036, 20), 'white'); [m.add(beam(P+V(s*.13, 0, 0), P+d*.24+V(s*.045, 0, 0), .035, .05, .03, .045, V(0, 1, 0)), 'white') for s in (-1, 1)]
    m.add(lathe(P+d*.375+V(0, -.075, 0), d, [(.032, -.05), (.032, .06)], 18), 'steel'); m.add(box(P+d*.40+V(.075, .02, 0), (.055, .09, .10)), 'white'); m.add(rod(L-V(.075, 0, 0), L+V(.075, 0, 0), .022, 16), 'steel')          # steering motor, joint of the brace
    for s, r in ((-1, .010), (1, .008)): m.add(pipe([P+V(s*.08, -.02, .02), P+d*.12+V(s*.10, .05, 0), P+d*.28+V(s*.085, .06, 0), P+d*.42+V(s*.07, .05, 0)], r), 'rubber')
    m.add(lathe(P+d*.455, d, [(.050, 0), (.063, .006), (.063, .02), (.050, .026)], 28), 'rubber'); out.append(m.object('Nose leg', P))
    m = Mesh(); m.add(lathe(foot, -d, [(.037, 0), (.037, L_-.30)], 24), 'chrome'); m.add(lathe(foot, -d, [(.056, -.035), (.056, .055), (.048, .065)], 24), 'white'); w = WN0; x = WN/2+.030          # piston, and the fork with one arm on the right side of the jet, curved round the tyre
    q = [foot+V(0, 0, -.005), foot+V(.055, 0, -.002), foot+V(x*.92, -.005, -.035), w+V(x+.008, 0, RN*.62), w+V(x+.010, 0, RN*.25), w+V(x+.006, 0, 0)]; wd = [.10, .105, .10, .085, .075, .085]; th = [.075, .070, .058, .044, .040, .044]; R = []
    for i, p in enumerate(q): t = unit(q[min(i+1, 5)]-q[max(i-1, 0)]); y = V(0, 1, 0); z = unit(np.cross(t, y)); a = np.linspace(0, 2*pi, 21)[:-1]; ce = np.sign(np.cos(a))*np.abs(np.cos(a))**.7; se = np.sign(np.sin(a))*np.abs(np.sin(a))**.7; R.append(p+ce[:, None]*y*wd[i]/2+se[:, None]*z*th[i]/2)
    n = 20; m.add((np.vstack(R), [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(5) for j in range(n)]+[tuple(range(n))[::-1], tuple(5*n+j for j in range(n))]), 'white'); m.add(lathe(w+V(x+.03, 0, 0), V(-1, 0, 0), [(.030, 0), (.043, .006), (.043, .05), (.024, .055), (.024, x+.03)], 24), 'white')
    for a, b in ((foot+V(0, -.06, .02), foot+V(0, -.17, .13)), (foot+V(0, -.17, .13), foot+V(0, -.06, .235))): m.add(beam(a, b, .075, .022, .045, .022, V(0, 1, 1)), 'white')                       # scissors behind the leg
    m.add(rod(foot+V(-.03, -.17, .13), foot+V(.03, -.17, .13), .013, 12), 'steel'); out.append(m.object('Nose fork', foot)); m = Mesh(); wheel(m, w, V(-1, 0, 0), RN, WN, 'white', False); out.append(m.object('Nose wheel', w)); m = Mesh(); wheel(m, w, V(-1, 0, 0), RN, WN, 'white', False, True); out.append(m.object('Nose wheel spun', w))
    # brace: two links that fold; made along -Y from their own joint, the game turns them
    l1, l2 = BRACE
    m = Mesh()
    for s in (-1, 1): m.add(beam(V(s*.125, 0, 0), V(s*.105, l1, 0), .026, .042, .024, .038, V(0, 0, 1)), 'white'); m.add(rod(V(s*.095, 0, 0), V(s*.165, 0, 0), .024, 16), 'white')
    m.add(rod(V(-.12, l1, 0), V(.12, l1, 0), .018, 14), 'steel'); out.append(m.object('Nose brace upper', (0, 0, 0)))
    m = Mesh(); m.add(beam(V(0, 0, 0), V(0, l2, 0), .050, .038, .060, .042, V(0, 0, 1), 3), 'white'); m.add(rod(V(-.06, l2, 0), V(.06, l2, 0), .026, 14), 'white'); m.add(pipe([V(.03, .02, .03), V(.035, l2*.5, .035), V(.03, l2-.02, .035)], .007), 'rubber'); out.append(m.object('Nose brace lower', (0, 0, 0))); return out
_a = math.radians(NOSE['turn']); _e = P+V(0, (L-P)[1]*math.cos(_a)-(L-P)[2]*math.sin(_a), (L-P)[1]*math.sin(_a)+(L-P)[2]*math.cos(_a)); _far, _near = float(np.linalg.norm(L-D))*1.012, float(np.linalg.norm(_e-D))+.012; BRACE = ((_far+_near)/2, (_far-_near)/2)          # stretched when the leg is down, folded flat along the leg when it is up
# ------------------------------------------------------------------ what the game needs to fold them
def places():
    """rest points and turns for every leg; left = right mirrored in x (a turn mirrored in x keeps w and x and changes the sign of y and z). swing: part of the way (0 up .. 1 down) in which the leg moves, before that the door opens; tip: part of the leg's way up in which the wheel turns; door: degrees"""
    R = {}; q = Quaternion(Vector((A-B)/np.linalg.norm(A-B)), math.radians(MAIN['turn'])); a1 = q@Vector((1, 0, 0)); lay = a1.rotation_difference(Vector(MAIN['axle']).normalized())
    for s, k in (('Right', 1), ('Left', -1)): M = lambda v: [round(float(x), 5) for x in (np.asarray(v)+(0, SHIFT, 0))*(k, 1, 1)]; Q = lambda r: [round(float(x), 7) for x in (r.w, r.x, r.y*k, r.z*k)]; R[s] = dict(A=M(A), B=M(B), C=M(C), W=M(W), turn=Q(q), lay=Q(lay), tip=MAIN['tip'], swing=SWING, door=[MAIN['door']])
    foot = V(0, WN0[1]+.03, WN0[2]+RN+.10); q = Quaternion(Vector((1, 0, 0)), math.radians(NOSE['turn'])); lay = Quaternion(Vector((foot-P)/np.linalg.norm(foot-P)), math.radians(NOSE['twist'])); Q = lambda r: [round(float(x), 7) for x in r]
    M = lambda v: [round(float(x), 5) for x in np.asarray(v)+(0, SHIFT, 0)]; R['Nose'] = dict(P=M(P), W=M(WN0), F=M(foot), D=M(D), L=M(L), turn=Q(q), lay=Q(lay), tip=NOSE['tip'], swing=SWING, door=[NOSE['door']], brace=list(BRACE)); return R
# ------------------------------------------------------------------ wells
HUMP = ((2.00, 0), (1.96, .022), (1.91, .070), (1.86, .088), (1.70, .108), (1.45, .150), (1.25, .188), (1.0, .194), (.74, .186), (.50, .125), (.25, .040), (0, 0))         # the floor of the air duct rises over the nose wheel: y, height
def hump(x, y): t = min(max((.47-abs(x))/.195, 0), 1); q = HUMP[::-1]; return float(np.interp(y, [a for a, _ in q], [b for _, b in q]))*t*t*(3-2*t)
def duct_floor(duct):
    """the film's duct leaves no room for the folded nose wheel: a smooth rise in its floor, always there"""
    xs, ys = np.linspace(-.47, .47, 41), np.linspace(2.00, 0, 90); top = np.array([(x, y, duct(x, y)+(hump(x, y)+.0015 if hump(x, y) > .002 else -.006)) for y in ys for x in xs]); n, k = len(xs), len(top); q = [(i*n+j, i*n+j+1, i*n+n+j+1, i*n+n+j) for i in range(len(ys)-1) for j in range(n-1)]
    rim = list(range(n))+[i*n+n-1 for i in range(1, len(ys))]+[k-1-j for j in range(1, n)]+[i*n for i in range(len(ys)-2, 0, -1)]; m = Mesh(); m.add((np.vstack([top, top-(0, 0, .004)]), q+[tuple(k+i for i in f[::-1]) for f in q]+[(rim[i], rim[(i+1) % len(rim)], k+rim[(i+1) % len(rim)], k+rim[i]) for i in range(len(rim))]), 'duct'); return m.object('Duct floor', smooth=50)
def wells(skin, duct):
    """white boxes behind the openings, as high as the air duct above them allows. skin(x, y), duct(x, y) -> height of the belly and of the duct's floor there"""
    from mathutils.geometry import delaunay_2d_cdt; m = Mesh()
    def well(o, ceil, shrink, mid=None):
        """mid: where the walls towards the middle of the jet go right above the skin, so that the wheel has room"""
        q = []; [q.extend(tuple(np.array(a)+(np.array(b)-a)*t) for t in np.linspace(0, 1, max(2, int(math.dist(a, b)/.07)+1))[:-1]) for a, b in zip(o, o[1:]+o[:1])]; n = len(q); hi = [(math.copysign(mid, x) if mid and abs(x) < .101 else x*shrink, y) for x, y in q]
        low = lambda x, y, d: (lambda t: (skin(x, y)+d)*(1-t)+(HINGE+d*.2)*t)(min(max((abs(x)-.74)/.045, 0), 1) if mid else 0)          # the outer edge is the hinge on the side of the body
        m.add((np.array([(x, y, low(x, y, .006)) for x, y in q]+[(x, y, low(*p, .030)) for (x, y), p in zip(hi, q)]+[(x, y, ceil(x, y)) for x, y in hi]), [(k*n+i, k*n+(i+1) % n, k*n+n+(i+1) % n, k*n+n+i) for k in range(2) for i in range(n)]), 'wellwhite'); xs, ys = [x for x, _ in hi], [y for _, y in hi]
        g = [(x, y) for x in np.arange(min(xs)+.04, max(xs)-.03, .06) for y in np.arange(min(ys)+.04, max(ys)-.03, .06)]; v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in hi+g], [(i, (i+1) % n) for i in range(n)], [], 1, 1e-6); m.add((np.array([(p.x, p.y, ceil(p.x, p.y)) for p in v]), [tuple(t) for t in f]), 'wellwhite')
    top = lambda x, y: min(duct(x, y, True)-.001, -.37)
    for s in (-1, 1):
        well([(x*s, y) for y, x in DOOR], top, .975, .022)
        for y in (-1.22, -1.45, -1.68): m.add(pipe([(s*x, y, top(s*x, y)-.012) for x in np.linspace(.16, .62, 6)], .012), 'wellwhite')
        for x, r, mt in ((.22, .010, 'hyd'), (.26, .008, 'hyd'), (.31, .013, 'rubber')): m.add(pipe([(s*x, y, top(s*x, y)-.030) for y in (-1.16, -1.4, -1.64, -1.86)], r), mt)
        m.add(box((s*.17, -1.60, top(s*.17, -1.60)-.075), (.10, .20, .11)), 'dark')
    o = [(-.20, 1.93), (.20, 1.93), (.264, 1.60), (.264, .74), (.21, .70), (-.21, .70), (-.264, .74), (-.264, 1.60)]; up = lambda x, y: duct(x, y)+hump(x, y)-.008; well(o, up, 1.)
    for x in (-.17, .16): m.add(pipe([(x, y, up(x, y)-.02) for y in (1.88, 1.72, 1.56, 1.40)], .008), 'hyd')
    return m.object('Gear wells', smooth=20)
def door_frame(side, skin, flank):
    """inside of a main door: a flat tray with low ribs that follow the skin round the corner up to the hinge, 3 cm at most (the folded wheel lies right above it), and two short arms at the hinge. flank(z, y) -> how far out the side of the body is there"""
    m = Mesh(); s = -1 if side == 'Left' else 1; zs = lambda x, y: skin(x*s, y)+.012
    def contour(y, x0=.12, top=HINGE-.02):
        """points on the inside of the skin, from the middle of the belly round the corner and up the side"""
        zc = skin(.70*s, y); q = np.array([(x, skin(x*s, y)) for x in np.linspace(x0, .70, 9)]+[(flank(z, y), z) for z in np.linspace(zc, top, 6)[1:]]); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; q = q+np.stack([-d[:, 1], d[:, 0]], 1)*.018; return [V(x, y, z) for x, z in q]
    for y, w, h in ((-.62, .045, .016), (-.95, .045, .016), (-1.28, .045, .016), (-1.6, .045, .016), (-2.0, .022, .018)): c = contour(y); [m.add(beam(c[j], c[j+1], w, h, w, h, V(-.35, 0, 1)), 'wellwhite') for j in range(len(c)-1)]
    O = [(x, y) for y, x in DOOR]
    for a, b in ((O[0], O[1]), (O[1], O[2]), (O[-3], O[-2]), (O[-2], O[-1]), (O[-1], O[0])): c = np.array((.45, -1.1)); a, b = np.array(a), np.array(b); a, b = a+(c-a)*.035, b+(c-b)*.035; q = [np.r_[a+(b-a)*t, 0.] for t in np.linspace(0, 1, 9)]; [m.add(beam(V(*q[j][:2], zs(*q[j][:2])+.006), V(*q[j+1][:2], zs(*q[j+1][:2])+.006), .022, .018, .022, .018, V(0, 0, 1)), 'wellwhite') for j in range(8)]
    t = [V(flank(HINGE-.03, y)-.018, y, HINGE-.03) for y in np.linspace(-.66, -1.99, 9)]; [m.add(beam(p, q, .020, .030, .020, .030, V(0, 0, 1)), 'wellwhite') for p, q in zip(t, t[1:])]           # stiff edge under the hinge
    for y in (-.80, -1.35, -1.88): x = flank(HINGE, y); m.add(beam(V(x-.030, y, HINGE+.012), V(x-.022, y, HINGE-.085), .045, .020, .045, .012, V(1, 0, 0)), 'white'); m.add(rod(V(x-.028, y-.05, HINGE+.008), V(x-.028, y+.05, HINGE+.008), .011, 12), 'steel')
    return m
