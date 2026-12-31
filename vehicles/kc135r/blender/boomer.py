"""The boom operator, seen from behind over the shoulder: short hair, headset with microphone, flight suit. Dark and out of focus in the film, so there is no worked-out face. <venv python> vehicles/kc135r/blender/boomer.py -> export/boomer_head.glb, boomer_body.glb
Looked at: DVIDS photos "KC-135 Refuels F-16 Falcons and F-15 Eagles" (117th Air Refueling Wing) and "Fairchild KC-135s support Holloman F-16s" (92nd). Metres, as pod_window.py: x right, y up, z towards the camera, the glass at z = 0. The head file has its zero point at the top of the neck, so that it can turn."""
import bpy, math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); EX = os.path.join(os.path.dirname(HERE), 'export'); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'f16c', 'pilot')); from sdf import *
NECK = np.array((-.205, -.045, .485)); PI = math.pi; M = {}; bpy.ops.wm.read_factory_settings(use_empty=True)
def noise(p, f, seed=0):
    """smooth value noise, about -1..1"""
    q = p*f+seed*17.3; i = np.floor(q).astype(np.int64); t = q-i; t = t*t*(3-2*t); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): j = i+(a, b, c); h = (j[:, 0]*73856093 ^ j[:, 1]*19349663 ^ j[:, 2]*83492791) & 0xffffff; h = (h*1103515245+12345 & 0x7fffffff)/0x7fffffff; r = r+h*np.where(a, t[:, 0], 1-t[:, 0])*np.where(b, t[:, 1], 1-t[:, 1])*np.where(c, t[:, 2], 1-t[:, 2])
    return (r*2-1).astype(np.float32)
def add(name, f, lo, hi, h, m, tris, col):
    v, F = surf(f, lo, hi, h, snap=2); v, F = (v, F) if len(F) <= tris else decimate(v, F, tris); me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], F.tolist()); M[m] = M.get(m) or bpy.data.materials.new(m); me.materials.append(M[m]); me.shade_smooth(); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); col.append(o); print('BOOMER', name, len(F))
def tube(p, P, r, k=.002):
    d = None
    for a, b in zip(P[:-1], P[1:]): c = cone(p, a, b, r, r); d = c if d is None else smin(d, c, k)
    return d
def arc(f, n): return [f(t) for t in np.linspace(0, 1, n)]
# ---- the head. Own axes: x right, y up, z back (towards the camera); zero at the top of the neck; it looks down by 12 degrees through the window
C = A(0, .078, -.030); a = math.radians(12); TILT = np.array(((1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))), np.float32)          # columns = axes of the head
def hl(p): return (p-C)@TILT
def headf(p):
    x = hl(p); q = x.copy(); q[:, 0] = np.abs(q[:, 0]); d = ell(x, (0, .022, .006), (.0765, .092, .0985)); d = smin(d, ell(x, (0, -.020, .052), (.058, .050, .046)), .03); d = smin(d, ell(x, (0, -.052, -.040), (.056, .062, .056)), .03); d = smin(d, cone(q, (.052, -.050, .004), (.030, -.092, -.058), .016, .015), .02)          # skull, back of the head, face, jaw
    d = smin(d, ell(q, (.034, -.028, -.078), (.022, .020, .018)), .018); d = smin(d, cone(x, (0, -.004, -.092), (0, -.036, -.110), .008, .012), .010); d = smin(d, cone(q, (0, .012, -.086), (.045, .010, -.070), .010, .010), .015); d = smin(d, ell(x, (0, -.082, -.076), (.022, .018, .016)), .02)          # cheek, nose, brow, chin
    y = p; n = cone(y, (0, .040, -.012), (0, -.052, .078), .054, .058); n = smin(n, cone(np.c_[np.abs(y[:, 0]), y[:, 1:]], (.026, .045, .022), (.032, -.045, .085), .024, .026), .02); return smin(d, n, .025)
def hairf(p):
    x = hl(p); line = np.maximum(-.030+.30*np.maximum(-x[:, 2]+.015, 0)-.75*np.maximum(x[:, 2]-.02, 0), -.078); edge = line-x[:, 1]; front = -(x[:, 2]+.074+.20*(x[:, 1]-.05)); top = ss(-.02, .09, x[:, 1]); thick = .0020+.0075*top; thick = thick*ss(.006, -.020, edge)+(1-ss(.006, -.020, edge))*-.002; thick = np.where(front > 0, np.minimum(thick, .008-front*1.2), thick)
    s = np.c_[x[:, 0]*1.0, x[:, 1]*.35, x[:, 2]*.35]; return headf(p)-thick-.0006*noise(s, 480, 1)-.0005*noise(x, 800, 2)-.0007*top*noise(x, 50, 3)
H = []; lo, hi = (-.125, -.115, -.175), (.125, .215, .185); add('Skin', headf, lo, hi, .0024, 'skin', 60000, H); add('Hair', hairf, lo, (.125, .215, .10), .0014, 'hair', 160000, H)
EAR = A(.0800, -.012, .006); Rx = lambda t: np.array(((1, 0, 0), (0, math.cos(t), -math.sin(t)), (0, math.sin(t), math.cos(t))), np.float32); LEAN = Rx(math.radians(-10))
def cup(p, off=0.):
    """ear cup: a deep oval shell with a step and a flat cap, slightly tilted"""
    x = hl(p); q = np.c_[np.abs(x[:, 0]), x[:, 1:]]-EAR; q = q@LEAN; r = np.sqrt((q[:, 1]/.0475)**2+(q[:, 2]/.0375)**2); e = (np.maximum(r, 1e-6)-1)*.041; z = q[:, 0]; return e, z, r
def prof(e, z, ein, z0, z1, rd): d = np.stack([e-ein+rd, np.abs(z-(z0+z1)/2)-(z1-z0)/2+rd], -1); return np.linalg.norm(np.maximum(d, 0), axis=-1)+np.minimum(d.max(-1), 0)-rd
def cupf(p): e, z, r = cup(p); d = prof(e, z, .000, .012, .030, .005); d = smin(d, prof(e, z, -.006, .024, .043, .008), .004); g = np.abs(np.hypot(e+.017, z-.0435))-.0; d = smax(d, -(np.hypot(e+.0165, z-.0432)-.0016), .001); d = smax(d, -(np.hypot(e-.001, z-.0125)-.0014), .001); return d.astype(np.float32)
def padf(p): e, z, r = cup(p); d = np.hypot(np.maximum(np.abs(e+.004)-.004, 0), z-.0035)-.0115; return (d+.0007*noise(hl(p), 160, 4)).astype(np.float32)
def bandf(p):
    x = hl(p); t = np.arctan2(x[:, 0], x[:, 1]+.004); r = np.hypot(x[:, 0]/.985, x[:, 1]+.004); R0 = .1215-.004*np.abs(np.sin(t)); w = np.where(np.abs(t) < 1.05, .0170, .0110); d = np.stack([np.abs(r-R0)-.0042, np.abs(x[:, 2]-.002)-w], -1); d = np.linalg.norm(np.maximum(d+.003, 0), axis=-1)-.003; puff = .0022*(np.abs(t) < 1.0)*(.5+.5*np.cos(t*34)); return smax((d-puff).astype(np.float32), (np.abs(t)-1.42).astype(np.float32)*.12, .003)
def forkf(p):
    x = hl(p); q = np.c_[np.abs(x[:, 0]), x[:, 1:]]; d = None
    for s in (-1, 1): c = tube(q, [(.119, .030, .002+s*.004), (.1235, .022, .002+s*.030), (.1235, -.006, .004+s*.0425), (.1130, -.012, .005+s*.0425)], .0019); d = c if d is None else np.minimum(d, c)
    d = np.minimum(d, rbox(q, (.1200, .040, .002), (.0045, .020, .0085), .002)); return np.minimum(d, ball(q, (.1235, .030, .002), .0062))
def micf(p):
    x = hl(p); P = arc(lambda t: (.121-.012*t-.080*t**2.4, -.034-.052*t+.012*t*t, -.012-.112*math.sin(t*PI/2)), 14); d = tube(x, P, .0021); d = np.minimum(d, cone(x, P[-1], (.012, -.076, -.128), .0085, .0085)); return np.minimum(d, cone(x, (.112, -.030, -.004), (.126, -.030, -.004), .0085, .0085))
def cablef(p):
    x = hl(p); return tube(x, arc(lambda t: (.112-.010*t+.030*math.sin(t*PI), -.055-.105*t, .012+.150*t*t), 12), .0030)
big = (.145, .235, .165); add('Cups', cupf, (-.140, -.02, -.10), (.140, .13, .09), .0013, 'cup', 90000, H); add('Pads', padf, (-.125, -.02, -.10), (.125, .13, .09), .0015, 'pad', 60000, H); add('Band', bandf, (-.14, .05, -.09), (.14, .24, .05), .0014, 'band', 60000, H); add('Forks', forkf, (-.14, .02, -.10), (.14, .16, .05), .0011, 'steel', 50000, H); add('Microphone', micf, (-.02, -.07, -.20), (.15, .10, .03), .0012, 'band', 30000, H); add('Cable', cablef, (.05, -.15, -.06), (.16, .08, .20), .0013, 'pad', 20000, H)
# ---- shoulders and arms, lying on the front, propped up; both arms go forward to the controls
def bodyf(p):
    q = p-NECK; m = np.c_[np.abs(q[:, 0]), q[:, 1:]]; d = ell(q, (0, -.170, .330), (.185, .105, .330)); d = smin(d, ell(m, (.085, -.115, .200), (.100, .070, .150)), .05); d = smin(d, cone(m, (.045, -.055, .115), (.170, -.098, .140), .046, .050), .05)          # ribcage, shoulder blades, the muscle from neck to shoulder
    d = smin(d, ell(m, (.192, -.118, .115), (.066, .062, .075)), .04); d = smin(d, cone(m, (.200, -.125, .110), (.262, -.285, -.060), .062, .050), .03); d = smin(d, cone(m, (.262, -.285, -.060), (.165, -.300, -.270), .050, .034), .02)          # shoulder, upper arm, forearm
    d = smin(d, cone(q, (0, -.062, .088), (0, -.120, .240), .074, .105), .035); arm = np.hypot(m[:, 0]-.215, q[:, 2]-.075); fold = np.sin((q[:, 1]*.9+q[:, 2]*.6+.012*noise(p, 14, 5))*150+m[:, 0]*30)*ss(.13, .03, arm)*.0032; seam = -.0018*np.exp(-((m[:, 0]-.150-.10*np.abs(q[:, 1]+.10))/.0028)**2)
    d = d-.0062*noise(p, 13, 1)-.0040*noise(p*(1, 1.6, .7), 27, 2)-.0018*noise(p, 60, 3)-fold-seam; hole = cone(q, (0, .070, -.035), (0, -.030, .052), .066, .064); return smax(d, -hole, .006)
def collarf(p):
    q = p-NECK; ax = unit(np.array((0, -.115, .117))).astype(np.float32); c = q-A(0, -.016, .046); t = c@ax; rad = ln(c-t[:, None]*ax); u = np.arctan2(c[:, 0], c[:, 1]); R0 = .0660+.0030*np.sin(u*3+1)+.22*np.maximum(-t+.004, 0); d = np.stack([np.abs(rad-R0)-.0022, np.abs(t-.010+.006*np.sin(u*2))-.026], -1); return (np.linalg.norm(np.maximum(d, 0), axis=-1)+np.minimum(d.max(-1), 0)-.0016-.0016*noise(p, 45, 6)).astype(np.float32)
B = []; add('Suit', bodyf, (-.56, -.42, .16), (.15, .10, 1.10), .0042, 'suit', 160000, B); add('Collar', collarf, tuple(NECK+(-.12, -.13, -.04)), tuple(NECK+(.12, .09, .16)), .0020, 'suit', 50000, B)
def save(L, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = name; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=.25); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(EX, name+'.glb'), export_format='GLB', use_selection=True, export_yup=False, export_materials='EXPORT', export_image_format='NONE', export_animations=False); return o
h, b = save(H, 'boomer_head'), save(B, 'boomer_body'); print('BOOMER done')
if '--look' in sys.argv:          # a quick picture without Unreal
    h.location = NECK; S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.render.resolution_x, S.render.resolution_y = 1100, 700; S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.05, .055, .06, 1)
    for n, c, r in (('skin', (.36, .19, .13), .5), ('hair', (.035, .022, .014), .6), ('cup', (.028, .034, .028), .35), ('pad', (.008, .008, .008), .7), ('band', (.012, .012, .012), .5), ('steel', (.4, .4, .4), .3), ('suit', (.055, .062, .040), .9)): m = M[n]; m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (*c, 1); q.inputs['Roughness'].default_value = r
    from mathutils import Vector
    for at, e, s in (((.1, .25, -.8), 22, .9), ((-1.2, .5, .1), 10, .4)): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; o = bpy.data.objects.new('l', l); o.location = at; o.rotation_euler = (Vector(NECK)-Vector(at)).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(o)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera = cam
    for i, (at, to, mm) in enumerate((((.06, .13, 1.18), (-.10, .0, .3), 34), ((.75, .10, .70), (-.17, .0, .48), 50))): cam.location = at; cam.data.lens = mm; cam.rotation_euler = (Vector(to)-Vector(at)).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'build', f'boomer_{i}.png'); bpy.ops.render.render(write_still=True)
