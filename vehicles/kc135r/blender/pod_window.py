"""The window of the boom operator, seen from inside: frame, seal, rivets, ribs, a few plates. Only for the view of the boom operator; the camera stands 45 cm behind the glass. <venv python> vehicles/kc135r/blender/pod_window.py -> export/pod_window.glb
Looked at: US Air National Guard film of 18 June 2018 from the pod of a KC-135 (docs/film2.md, sources). Metres; x right, y up, z towards the camera, the glass at z = 0."""
import bpy, math, os, sys, numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'export', 'pod_window.glb'); PI = math.pi; rng = np.random.default_rng(3)
bpy.ops.wm.read_factory_settings(use_empty=True); M = {}
def mat(n): M[n] = M.get(n) or bpy.data.materials.new(n); return M[n]
def outline(off, n=160):
    """a wide window with round corners, flatter at the top where the boom hangs in; off = metres outside the opening"""
    a = np.linspace(0, 2*PI, 4000, endpoint=False); c, s = np.cos(a), np.sin(a); e = 2/2.7; x = np.sign(c)*np.abs(c)**e*.33; y = np.sign(s)*np.abs(s)**e*np.where(s > 0, .20, .26); P = np.stack([x*(1-.45*(y > 0)*y), y], 1)
    T = np.roll(P, -1, 0)-np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; T = sum(np.roll(T, k, 0) for k in range(-60, 61, 6)); T /= np.linalg.norm(T, axis=1)[:, None]; P = P+off*np.stack([T[:, 1], -T[:, 0]], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0, append=P[:1]), axis=1))]; at = np.linspace(0, L[-1], n, endpoint=False)          # evenly along the edge, or the corners get flat
    return np.stack([np.interp(at, L, np.r_[P[:, k], P[0, k]]) for k in (0, 1)], 1)
def mesh(name, V, F, m, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.materials.append(mat(m)); me.polygons.foreach_set('use_smooth', [smooth]*len(F)); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def loft(name, prof, m, smooth=False):
    n = 160; V = np.vstack([np.c_[outline(o), np.full(n, z)] for o, z in prof]); F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(prof)-1) for j in range(n)]; return mesh(name, V, F, m, smooth)
def ball(at, r, m, flat=.5): u = [(math.cos(a)*math.cos(b), math.sin(a)*math.cos(b), math.sin(b)*flat) for b in (0, .5, 1., PI/2) for a in np.linspace(0, 2*PI, 10, endpoint=False)]; return mesh('Rivet', np.array(u)*r+at, [(i*10+j, i*10+(j+1) % 10, (i+1)*10+(j+1) % 10, (i+1)*10+j) for i in range(3) for j in range(10)], m, True)
def box(at, size, m, turn=0.):
    c, s = math.cos(turn), math.sin(turn); V = [np.array(((x*c-y*s), (x*s+y*c), z))+at for x in (-size[0]/2, size[0]/2) for y in (-size[1]/2, size[1]/2) for z in (0, size[2])]; return mesh('Plate', V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
def tube(P, r, m, n=10):
    P = np.array(P, float); V = []
    for i, p in enumerate(P): d = P[min(i+1, len(P)-1)]-P[max(i-1, 0)]; d /= np.linalg.norm(d); a = np.cross(d, (0, 0, 1.) if abs(d[2]) < .9 else (1., 0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a); V += [p+r*(math.cos(t)*a+math.sin(t)*b) for t in np.linspace(0, 2*PI, n, endpoint=False)]
    return mesh('Tube', V, [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(P)-1) for j in range(n)], m, True)
loft('Seal', [(.000, -.012), (-.004, -.004), (-.002, .006), (.006, .010), (.014, .006)], 'rubber', True)
loft('Frame', [(.010, .004), (.013, .011), (.046, .011), (.049, .016), (.049, .034), (.060, .040), (.086, .040), (.090, .046), (.094, .085)], 'metal', True)
loft('Lining', [(.094, .085), (.13, .10), (.20, .17), (.33, .25), (.62, .33), (1.1, .36)], 'lining', True)
for off, z, step, r in ((.030, .011, 5, .0042), (.073, .040, 7, .0036)): [ball((*outline(off)[i], z), r, 'metal') for i in range(0, 160, step)]
for i in range(6, 160, 16): a, b = outline(.10)[i], outline(.34)[i]; k = math.atan2(*(b-a)[::-1]); q = [np.r_[a+(b-a)*t, z] for t, z in ((0, .09), (.35, .165), (1, .262))]; tube(q, .010, 'lining', 8)
for k in range(5):          # holes in the web on the right, as in the film
    c = np.array((.55, .22-.105*k, .235)); r = .030; t = np.linspace(0, 2*PI, 25); tube([c+(r*math.cos(x), r*math.sin(x), .004) for x in t], .004, 'metal', 6); mesh('Hole', [c+(0, 0, .003)]+[c+(r*math.cos(x), r*math.sin(x), .003) for x in t[:-1]], [(0, 1+i, 1+(i+1) % 24) for i in range(24)], 'dark')
for x, y, w, h in ((.455, .235, .070, .045), (.455, .165, .055, .060)):
    box((x, y, .225), (w, h, .002), 'plate', -.12); [box((x+(.002 if j % 2 else 0), y+h/2-.010-.008*j, .2275), (w*(.78-.12*(j % 3)), .0022, .0004), 'dark', -.12) for j in range(int(h/.009)-1)]
tube([(-.47, .22, .20), (-.50, .19, .26), (-.51, .05, .29), (-.50, -.09, .26), (-.47, -.12, .20)], .011, 'handle'); tube([(-.36, -.42, .19), (-.10, -.44, .205), (.18, -.43, .20), (.42, -.40, .215)], .008, 'rubber')
# the long mirror above the window (both DVIDS photos of boomer.py show it): it hangs almost flat and faces down, so from behind one sees the sky and the land behind the tanker in it. Black frame, two arms, a beam above
def turned(at, size, m, tilt):
    c, s = math.cos(tilt), math.sin(tilt); V = [np.array((x, y*c-z*s, y*s+z*c))+at for x in (-size[0]/2, size[0]/2) for y in (-size[1]/2, size[1]/2) for z in (-size[2]/2, size[2]/2)]; return mesh('Mirror', V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
T, at = math.radians(-13), np.array((-.172, .172, .150)); turned(at, (.250, .004, .190), 'mirror', T); turned(at+(0, .010, 0), (.270, .016, .210), 'black', T)
for x, z, w, d in ((0, -.098, .270, .012), (0, .098, .270, .012), (-.130, 0, .012, .208), (.130, 0, .012, .208)): turned(at+(x, -.001-z*math.sin(T)*0, z), (w, .013, d), 'black', T)
for x in (-.262, -.082): tube([(x, .180, .10), (x, .228, .12), (x+.01, .40, .22)], .008, 'black'); box((x, .192, .10), (.030, .018, .05), 'black')
for y, z, h in ((.385, .16, .040), (.455, .22, .055)): mesh('Beam', *(lambda V: (V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]))([np.array((a, y+b, z+c)) for a in (-.75, .75) for b in (-h/2, h/2) for c in (-.02, .02)]), 'black')
# struts and boxes at the side, only seen as dark shapes
for x0, y0, x1, y1 in ((-.47, .34, -.56, -.20), (.47, .30, .60, -.10)): tube([(x0, y0, .24), ((x0+x1)/2, (y0+y1)/2, .27), (x1, y1, .30)], .013, 'black')
box((-.53, .235, .27), (.11, .085, .05), 'black', .1); [ball((-.555+.025*i, .235, .322), .0055, 'plate') for i in range(3)]
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects['Frame']; bpy.ops.object.join(); o = bpy.context.object; o.name = 'PodWindow'; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=.25); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=False, export_materials='EXPORT', export_image_format='NONE', export_animations=False); print('WINDOW done', sum(len(p.vertices)-2 for p in o.data.polygons), 'triangles')
