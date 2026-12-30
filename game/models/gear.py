"""Landing gear of the F-16C Block 50/52: legs, wheels, wells and door frames, made after a US Air Force photo of a taxiing F-16C seen from the front (public domain) and one from the side.
Published sizes: tyres 27.75 x 8.75 and 18 x 5.7 inches, wheelbase 4.0 m, track 2.37 m. Everything else is measured in the photo or fitted to the jet: ESTIMATE.
How it folds: a main leg is a triangle, a shock strut from the side of the body (A) and a lower strut from the belly (B) that meet at the axle (C). It turns about the line A-B forwards into the belly; the wheel lies down on the way. The nose leg turns
about P backwards, its wheel turns flat. The places where the wheels touch the ground are the same numbers as LEG in film/sim/jet.c.
Model space of the film: metres, +X right wing, +Y nose, +Z up. Legs hang free (no weight on them)."""
import bpy, math, numpy as np
from mathutils import Matrix, Quaternion, Vector
V = lambda *a: np.array(a, float); pi = math.pi
RM, RN = .3524, .2286; WM, WN = .222, .145
A, B, C, W = V(.60, -1.93, -.50), V(.16, -1.905, -.82), V(.985, -2.25, -2.0+RM), V(1.185, -2.25, -2.0+RM); C1 = V(.42, -.72, -.76)                # right side; the left one is its mirror image
P, WN0 = V(0, 1.86, -.84), V(0, 1.75, -1.95+RN); WN1 = V(0, .98, -.80); D, L = V(0, 1.02, -.86), V(0, 1.795, -1.30)                                  # nose: hinge, wheel, wheel when up, brace from the body to the leg
DOOR = [(-.22, .10), (-.30, .52), (-.42, .74), (-1.55, .80), (-1.86, .66), (-1.98, .40), (-2.0, .10)]                                          # main door as painted by airframe.py: y, x
# ------------------------------------------------------------------ small builders: every one gives (points, faces)
class Mesh:
    def __init__(s): s.v, s.f, s.m, s.n = [], [], [], 0; s.mats = []
    def add(s, g, mat):
        v, f = g; mat in s.mats or s.mats.append(mat); s.v.append(np.asarray(v, float)); s.f += [tuple(i+s.n for i in q) for q in f]; s.m += [s.mats.index(mat)]*len(f); s.n += len(v); return s
    def object(s, name, origin=(0, 0, 0), flip=False, smooth=35):
        v = np.vstack(s.v); o = np.array(origin, float); v = v*(-1, 1, 1) if flip else v; o = o*(-1, 1, 1) if flip else o; f = [q[::-1] for q in s.f] if flip else s.f; me = bpy.data.meshes.new(name); me.from_pydata((v-o).tolist(), [], f); [me.materials.append(material(m)) for m in s.mats]; me.polygons.foreach_set('material_index', s.m)
        me.polygons.foreach_set('use_smooth', [True]*len(s.f)); ob = bpy.data.objects.new(name, me); ob.location = o; bpy.context.scene.collection.objects.link(ob); import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); [setattr(e, 'smooth', len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(smooth)) for e in b.edges]; b.to_mesh(me); b.free(); return ob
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
def material(n):
    m = bpy.data.materials.get('Gear '+n)
    if m: return m
    c, ro, me, dirt = LOOK[n]; m = bpy.data.materials.new('Gear '+n); m.use_nodes = True; t = m.node_tree; b = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value = me; g = t.nodes.new('ShaderNodeNewGeometry')
    def noise(sc, det): q = t.nodes.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; t.links.new(g.outputs['Position'], q.inputs['Vector']); r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = .42, .78; t.links.new(q.outputs[0], r.inputs[0]); return r.outputs[0]
    a, f = noise(14, 6), noise(70, 5); mu = t.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; t.links.new(a, mu.inputs[0]); mu.inputs[1].default_value = .75; t.links.new(f, mu.inputs[2]); s = t.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; t.links.new(mu.outputs[0], s.inputs[0]); s.inputs[1].default_value = dirt; s.use_clamp = True
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(s.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*c, 1); mx.inputs[7].default_value = (*((V(.055, .048, .040) if n not in ('tyre', 'tread') else V(.13, .12, .105))), 1); t.links.new(mx.outputs[2], b.inputs['Base Color'])
    r = t.nodes.new('ShaderNodeMath'); r.operation = 'MULTIPLY_ADD'; t.links.new(s.outputs[0], r.inputs[0]); r.inputs[1].default_value = .5; r.inputs[2].default_value = ro; r.use_clamp = True; t.links.new(r.outputs[0], b.inputs['Roughness']); return m
# ------------------------------------------------------------------ wheels
def wheel(m, c, a, R, w, hub, main):
    """tyre, rim and hub round the axle a (unit vector to the outside) with the middle in c"""
    a = np.asarray(a, float); h = w/2; rim = R*.555 if main else R*.50; side = [(rim, -h*.80), (rim*1.10, -h*.93), (R*.80, -h*1.0), (R*.91, -h*.96), (R*.965, -h*.80), (R*.985, -h*.66)]; g = (-.42, -.14, .14, .42) if main else (-.30, .0, .30); tr = []
    for x in g: tr += [(R*.998, (x-.055)*w*.9), (R*.965, (x-.040)*w*.9), (R*.965, (x+.040)*w*.9), (R*.998, (x+.055)*w*.9)]
    m.add(lathe(c, a, side, 72, False), 'tyre'); m.add(lathe(c, a, [side[-1], *tr, (R*.985, h*.66)], 72, False), 'tread'); m.add(lathe(c, a, [(r, -x) for r, x in side[::-1]], 72, False), 'tyre')
    for s in (-1, 1): m.add(lathe(c, a*s, [(rim*1.01, h*.82), (rim*.985, h*.90), (rim*.94, h*.90), (rim*.90, h*.70), (rim*.86, h*.52), (rim*.55, h*(.40 if s > 0 else .30)), (rim*.40, h*(.46 if s > 0 else .30)), (.001, h*(.46 if s > 0 else .30))], 56, False), hub)
    x, y, _ = frame(a); n = 10 if main else 6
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
    m = Mesh(); wheel(m, W, V(1, 0, 0), RM, WM, 'white', True); out.append(m.object(S+'wheel', W, fl)); return out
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
    m.add(rod(foot+V(-.03, -.17, .13), foot+V(.03, -.17, .13), .013, 12), 'steel'); out.append(m.object('Nose fork', foot)); m = Mesh(); wheel(m, w, V(-1, 0, 0), RN, WN, 'white', False); out.append(m.object('Nose wheel', w))
    # brace: two links that fold; made along -Y from their own joint, the game turns them
    l1, l2 = BRACE
    m = Mesh(); [m.add(beam(V(s*.13, 0, 0), V(s*.035, l1, 0), .030, .045, .028, .040, V(0, 0, 1)), 'white') for s in (-1, 1)]; m.add(rod(V(-.16, 0, 0), V(.16, 0, 0), .024, 16), 'white'); m.add(rod(V(-.055, l1, 0), V(.055, l1, 0), .020, 14), 'steel'); m.add(beam(V(-.09, l1*.4, 0), V(.09, l1*.4, 0), .022, .03, .022, .03, V(0, 0, 1)), 'white'); out.append(m.object('Nose brace upper', (0, 0, 0)))
    m = Mesh(); m.add(beam(V(0, 0, 0), V(0, l2, 0), .050, .038, .060, .042, V(0, 0, 1), 3), 'white'); m.add(rod(V(-.06, l2, 0), V(.06, l2, 0), .026, 14), 'white'); m.add(pipe([V(.03, .02, .03), V(.035, l2*.5, .035), V(.03, l2-.02, .035)], .007), 'rubber'); out.append(m.object('Nose brace lower', (0, 0, 0))); return out
_far = float(np.linalg.norm(L-D)); BRACE = (_far*.52, _far*.50)
# ------------------------------------------------------------------ what the game needs to fold them
def turn_about(o, u, p, q):
    """turn about the axis u through o that brings p nearest to q -> (degrees, quaternion)"""
    u = np.asarray(u, float)/np.linalg.norm(u); f = lambda r: (r-o)-u*np.dot(r-o, u); a, b = f(p), f(q); t = math.atan2(np.dot(np.cross(a, b), u), np.dot(a, b)); return t, Quaternion(Vector(u), t)
def places():
    """rest points and turns for every leg; left = right mirrored in x (a turn mirrored in x keeps w and x and changes the sign of y and z)"""
    R = {}; t, q = turn_about(A, A-B, C, C1); a1 = np.array(q@Vector((1, 0, 0))); lay = Vector(a1).rotation_difference(Vector((.30*math.copysign(1, a1[0]), 0, .954*math.copysign(1, a1[2])))); err = float(np.linalg.norm(np.array(q@Vector(C-A))+A-C1)); print('GEAR main turns', round(math.degrees(t)), 'degrees, wheel ends', round(err*1000), 'mm from its place')
    for s, k in (('Right', 1), ('Left', -1)): M = lambda v: [round(float(x), 5) for x in np.asarray(v)*(k, 1, 1)]; Q = lambda r: [round(float(x), 7) for x in (r.w, r.x, r.y*k, r.z*k)]; R[s] = dict(A=M(A), B=M(B), C=M(C), W=M(W), turn=Q(q), lay=Q(lay))
    t, q = turn_about(P, V(1, 0, 0), WN0, WN1); foot = V(0, WN0[1]+.03, WN0[2]+RN+.10); R['Nose'] = dict(P=P.tolist(), W=WN0.tolist(), F=foot.tolist(), D=D.tolist(), L=L.tolist(), turn=[round(float(x), 7) for x in q], brace=list(BRACE)); print('GEAR nose turns', round(math.degrees(t)), 'degrees'); return R
# ------------------------------------------------------------------ wells
def wells(skin):
    """white boxes behind the openings. skin(x, y) -> height of the belly there"""
    m = Mesh()
    for s in (-1, 1):
        o = [(x*s, y) for y, x in DOOR]; n = len(o); top = -.47; lo = np.array([(x, y, skin(x, y)+.006) for x, y in o]); hi = np.array([(x*.98, y, top) for x, y in o]); v = np.vstack([lo, hi]); m.add((v, [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(range(n, 2*n))]), 'wellwhite')
        for y in np.arange(-.55, -1.9, -.27): m.add(box((s*.44, y, top-.02), (.60, .025, .04)), 'wellwhite')
        for i, (x, r, mt) in enumerate(((.22, .010, 'hyd'), (.26, .008, 'hyd'), (.31, .013, 'rubber'), (.60, .009, 'hyd'))): m.add(pipe([(s*x, -.32, top-.05), (s*(x+.02), -.8, top-.06), (s*x, -1.3, top-.05), (s*(x+.03), -1.88, top-.07)], r), mt)
        m.add(lathe((s*.50, -.45, top-.10), V(0, -1, 0), [(.055, 0), (.055, .28), (.03, .30)], 20), 'steel'); m.add(box((s*.16, -1.62, top-.09), (.10, .20, .13)), 'dark')
    o = [(-.185, 1.93), (.185, 1.93), (.200, 1.60), (.200, 1.10), (.170, .70), (-.170, .70), (-.200, 1.10), (-.200, 1.60)]; n = len(o); top = -.775; lo = np.array([(x, y, skin(x, y)+.006) for x, y in o]); hi = np.array([(x*.97, y, top) for x, y in o]); m.add((np.vstack([lo, hi]), [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(range(n, 2*n))]), 'wellwhite')
    for x in (-.14, .13): m.add(pipe([(x, 1.85, top-.03), (x*1.05, 1.4, top-.03), (x, .8, top-.03)], .008), 'hyd')
    return m.object('Gear wells', smooth=20)
def door_frame(side, skin, hinge):
    """inside of a main door: ribs that follow the skin, a stiff edge and the two arms of the hinge"""
    m = Mesh(); s = -1 if side == 'Left' else 1; zs = lambda x, y: skin(x*s, y)+.012; O = [(x, y) for y, x in DOOR]
    for i in range(len(O)): a, b = np.array(O[i]), np.array(O[(i+1) % len(O)]); c = np.array((.45, -1.1)); a2, b2 = a+(c-a)*.035, b+(c-b)*.035; q = [np.r_[a2+(b2-a2)*t, 0.] for t in np.linspace(0, 1, 9)]; [m.add(beam(V(*q[j][:2], zs(*q[j][:2])+.018), V(*q[j+1][:2], zs(*q[j+1][:2])+.018), .018, .036, .018, .036, V(0, 0, 1)), 'wellwhite') for j in range(8)]
    for y in (-.62, -.95, -1.28, -1.6): xo = np.interp(-y, [.42, 1.55, 1.86], [.72, .78, .64]); q = np.linspace(.12, xo-.03, 9); [m.add(beam(V(q[j], y, zs(q[j], y)+.02), V(q[j+1], y, zs(q[j+1], y)+.02), .020, .045, .020, .045, V(0, 0, 1)), 'wellwhite') for j in range(8)]
    for y in (-.75, -1.45): h = V(*hinge(y)); m.add(beam(h+V(-.02, 0, .05), V(.50, y, zs(.50, y)+.03), .030, .055, .030, .09, V(0, 0, 1), 4), 'white'); m.add(rod(h+V(-.02, -.05, .05), h+V(-.02, .05, .05), .018, 14), 'steel')
    m.add(rod(V(.40, -1.10, zs(.40, -1.10)+.05), V(.62, -1.10, -.56), .012, 12), 'chrome'); return m
