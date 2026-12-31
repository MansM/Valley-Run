"""The outside of the jet for Unreal: cuts the gear doors out of the skin along the lines the film paints there, joins what does not move, and adds the landing gear (gear.py) with its own textures. Called by game/models/bake.py airframe"""
import bpy, bmesh, json, math, os, numpy as np, gear as G
from mathutils import Vector
from mathutils.bvhtree import BVHTree
NOSE = [(1.945, .10), (1.90, .185), (1.60, .206), (1.1, .206), (.72, .188), (.66, .11)]            # half of the nose door as airframe.py builds it, a little smaller
def inside(poly, x, y): 
    c = False; n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i+1) % n]
        if (y0 > y) != (y1 > y) and x < (x1-x0)*(y-y0)/(y1-y0)+x0: c = not c
    return c
def plate(b):
    """nose door of the film among the small parts of the outside: -> its faces, and the two lamp covers on it. The real lamps sit inside and look forwards, so the covers go. The blade antenna in front of the door stays on the belly"""
    left = {f for f in b.faces if (lambda c: abs(c.x) < .25 and .3 < c.y < 1.95 and c.z < -.86)(f.calc_center_median())}; door, lids = [], []
    while left:
        isle, todo = [], [left.pop()]
        while todo: f = todo.pop(); isle.append(f); todo += [g for e in f.edges for g in e.link_faces if g in left and not left.discard(g)]
        P = np.array([v.co[:] for f in isle for v in f.verts]); w = np.ptp(P[:, 0])
        if w > .3: door += isle
        elif w > .05 and w < .1: lids += isle
    return door, lids
def cut(o, poly, zmax, skip=(), planes=()):
    """cuts the skin of o along poly (x, y seen from below) and takes the piece out -> new object or None. planes: (point, direction), only what lies behind all of them goes"""
    me = o.data; b = bmesh.new(); b.from_mesh(me); bad = {i for i, m in enumerate(me.materials) if m and m.name in skip}; xs, ys = [p[0] for p in poly], [p[1] for p in poly]; near = lambda f: (lambda c: min(xs)-.25 < c.x < max(xs)+.25 and min(ys)-.25 < c.y < max(ys)+.25 and c.z < zmax+(.25 if planes else 0) and f.material_index not in bad)(f.calc_center_median())
    for i in range(len(poly)):
        p, q = Vector((*poly[i], 0)), Vector((*poly[(i+1) % len(poly)], 0)); d = (q-p).normalized(); g = [f for f in b.faces if near(f)]; geo = list({v for f in g for v in f.verts})+list({e for f in g for e in f.edges})+g
        if g: bmesh.ops.bisect_plane(b, geom=geo, dist=1e-6, plane_co=p, plane_no=(d.y, -d.x, 0))
    for p, d in planes:
        g = [f for f in b.faces if near(f)]; geo = list({v for f in g for v in f.verts})+list({e for f in g for e in f.edges})+g
        if g: bmesh.ops.bisect_plane(b, geom=geo, dist=1e-6, plane_co=p, plane_no=d)
    hit = [f for f in b.faces if near(f) and inside(poly, *f.calc_center_median().xy) and all((f.calc_center_median()-Vector(p)).dot(Vector(d)) < 0 for p, d in planes)]
    if not hit: b.free(); return None
    n = b.copy(); keep = {f.index for f in hit}; b.faces.index_update(); keep = {f.index for f in hit}; n.faces.ensure_lookup_table(); bmesh.ops.delete(n, geom=[f for i, f in enumerate(n.faces) if i not in keep], context='FACES'); bmesh.ops.delete(b, geom=hit, context='FACES'); b.to_mesh(me); b.free()
    new = o.copy(); new.data = me.copy(); n.to_mesh(new.data); n.free(); bpy.context.scene.collection.objects.link(new); return new
def run(K, ob, size, sharp):
    os.makedirs(os.path.join(K.OUT, 'airframe'), exist_ok=True); os.makedirs(os.path.join(K.OUT, 'gear'), exist_ok=True); by = {o.name: o for o in ob}; skinobj = [by['Fuselage'], by['Intake']]
    # belly height, measured on the closed jet
    tr = [BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()) for o in skinobj]
    def skin(x, y): h = [t.ray_cast(Vector((x, y, -3)), Vector((0, 0, 1)))[0] for t in tr]; h = [p.z for p in h if p]; return min(h) if h else -.6
    def duct(x, y, high=False):
        """floor of the air duct above the belly; where there is none: high -> open upwards"""
        low = skin(x, y); h = []                                                  # everything above the belly, layer by layer; near the lip the floor is only 3 cm above the skin
        for t in tr:
            z = low+.002
            while (p := t.ray_cast(Vector((x, y, z)), Vector((0, 0, 1)))[0]): h.append(p.z); z = p.z+.002
        h = [z for z in h if z > low+.018]; z = min(h) if h else 9.; return z if z < (-.2 if high or abs(x) > .3 else -.70) else 0. if high else -.86
    S = G.SHIFT; skin_, duct_ = skin, duct; skin = lambda x, y: skin_(x, y+S); duct = lambda x, y, high=False: duct_(x, y+S, high)          # gear.py counts from the old place of the gear
    def flank(z, y): h = [p.x for p in (t.ray_cast(Vector((2.5, y+S, z)), Vector((-1, 0, 0)))[0] for t in tr) if p]; return max(h) if h else .80
    hinge = lambda y: (flank(G.HINGE, y), y, G.HINGE)
    doors = {}
    for nm, s in (('Right', 1), ('Left', -1)):
        # from the belly up the side of the body to the hinge, with a slanted front edge
        poly = [(x*s, y+S) for y, x in G.DOOR]; poly = [(x*s, y) for x, y in ((abs(x)+(.4 if abs(x) > .78 else 0), y) for x, y in poly)]; got = [p for o in skinobj for p in [cut(o, poly, G.HINGE, ('F16 Duct paint', 'F16 Dark void'), [((0, 0, G.HINGE), (0, 0, 1)), ((0, -.42+S, -.65), (0, .22, .18))])] if p]; doors[nm] = got; K.log(nm, 'door', sum(len(p.data.polygons) for p in got), 'faces')
    np_ = [(x, y) for y, x in NOSE]+[(-x, y) for y, x in NOSE[::-1]]; [bpy.data.objects.remove(p) for o in skinobj for p in [cut(o, [(x*.95*G.WIDE, 1.30+(y-1.30)*.97+S) for x, y in np_], -.70, ('F16 Duct paint', 'F16 Dark void'))] if p]          # the skin behind the nose door goes; the door itself is a plate of its own
    det = by['Airframe details']; b = bmesh.new(); b.from_mesh(det.data); piece, lids = plate(b); K.log('nose door', len(piece), 'faces, lamp covers', len(lids)); bmesh.ops.delete(b, geom=lids, context='FACES'); b.faces.ensure_lookup_table(); b.faces.index_update(); ids = {f.index for f in piece}; n = b.copy(); n.faces.ensure_lookup_table(); bmesh.ops.delete(n, geom=[f for i, f in enumerate(n.faces) if i not in ids], context='FACES'); bmesh.ops.delete(b, geom=piece, context='FACES'); b.to_mesh(det.data); b.free(); nd = det.copy(); nd.data = det.data.copy(); n.to_mesh(nd.data); n.free(); nd.data.transform(__import__('mathutils').Matrix.Diagonal((G.WIDE, 1, 1, 1))); bpy.context.scene.collection.objects.link(nd); doors['Nose'] = [nd]; K.log('Nose door', len(ids), 'faces')
    allob = ob+[p for v in doors.values() for p in v]; flames = [o for o in bpy.data.collections['F16_Burner'].all_objects if o.type == 'MESH']
    K.log('airframe', len(allob), 'objects'); K.bake('airframe', allob, size, {**sharp, 'Tip rail': 1.2, 'Nozzle': .7, 'Refuelling': 2.2}); K.final_materials(allob, 'airframe'); info = {}
    names = [o.name for o in ob]; move = ['Refuelling door', 'Flaperon R', 'Flaperon L', 'Stabilator R', 'Stabilator L', 'Rudder', 'Leading-edge flap R', 'Leading-edge flap L']+[f'Speed brake {u} {s}' for u in ('upper', 'lower') for s in 'RL']; [K.part(n, [by[n]], 'airframe', info) for n in move]
    for s in 'RL': K.part('Wing '+s, [by[f'{n} {s}'] for n in ('Wing box', 'Wing tip panel', 'Static wicks', 'Tip rail and missile')], 'airframe', info)
    K.part('Nozzle', [o for o in (bpy.data.objects[n] for n in names if n in bpy.data.objects and n not in info) if o.data.shape_keys and 'Nozzle closed' in o.data.shape_keys.key_blocks], 'airframe', info); K.part('Canopy', [by['Canopy glass'], by['Rear glass']], 'airframe', info)
    def pivot(objs, name, at):
        """a door: everything joined, zero point on the hinge line"""
        for o in objs: o.data.transform(o.matrix_world); o.matrix_world.identity(); o.parent = None; o.data.transform(__import__('mathutils').Matrix.Translation(-Vector(at)))
        for o in objs: o.location = at          # `at` is the place in the jet
        bpy.context.view_layer.update(); j = objs
        if len(j) > 1: bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in j]; bpy.context.view_layer.objects.active = j[0]; bpy.ops.object.join(); j = [j[0]]
        K.part(name, j, 'airframe', info)
    hz = {s: hinge(-1.0) for s in ('Right', 'Left')}; at = {'Right': (hz['Right'][0], -1.0, hz['Right'][2]), 'Left': (-hz['Left'][0], -1.0, hz['Left'][2]), 'Nose': (.200*G.WIDE, 1.30, skin(.200, 1.30)-.005)}; [pivot(doors[k], k+' door', (at[k][0], at[k][1]+S, at[k][2])) for k in doors]
    rest = [bpy.data.objects[n] for n in names if n in bpy.data.objects and n not in info]; K.log('stays together:', len(rest), 'objects')
    K.part('Airframe', rest, 'airframe', info)
    # flames: no textures; UV 1 = along the flame (0 at the nozzle, 1 at the end) and round it
    for i, o in enumerate(flames):
        me = o.data; k = 'Flame '+o.name.replace('Burner ', '').replace('Shock diamond ', 'diamond '); n = len(me.vertices); v = np.empty(n*3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); l = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', l); y = -v[:, 1]; uv = np.c_[np.arctan2(v[:, 0], v[:, 2])/(2*math.pi)+.5, (y-y.min())/max(1e-6, np.ptp(y))]
        for q in list(me.uv_layers): me.uv_layers.remove(q)
        for nn in ('Bake', 'Old'): me.uv_layers.new(name=nn, do_init=False).uv.foreach_set('vector', uv[l].astype('f').ravel())
        me.materials.clear(); me.materials.append(bpy.data.materials.new('UE_Flame_'+(''.join(c for c in k[6:] if c.isalpha())))); K.part(k, [o], 'airframe', info); info[k]['from'], info[k]['to'] = float(y.min()), float(y.max())
    json.dump(info, open(os.path.join(K.OUT, 'airframe', 'parts.json'), 'w'), indent=1); K.log('done airframe')
    # ---- landing gear
    g = [G.wells(skin, duct), G.duct_floor(duct)]+G.nose_leg()+G.main_leg('Right')+G.main_leg('Left'); info = {'_legs': G.places()}
    for s in ('Right', 'Left'): m = G.door_frame(s, skin, flank); g.append(m.object(s+' door frame', at['Right'], s == 'Left'))
    m = G.Mesh(); z = at['Nose'][2]+.012                                          # inside of the nose door: a shallow tray, and the lamps at its front edge looking forwards when it hangs open
    for x, y, a, c in ((-.185, 1.32, .02, 1.15), (.175, 1.32, .02, 1.15), (0, 1.90, .34, .02), (0, .75, .32, .02), (0, 1.30, .36, .018), (0, 1.02, .36, .018)): m.add(G.box((x, y, z+.022), (a, c, .044)), 'wellwhite')
    m.add(G.box((-.005, 1.845, z+.055), (.30, .10, .10)), 'white'); m.add(G.box((.075, 1.898, z+.055), (.115, .008, .062)), 'lamp'); [v.__setitem__((slice(None), 0), v[:, 0]*G.WIDE) for v in m.v]; lamps = [(x, 1.894, z+.055) for x in (-.050, -.150)]; [m.add(G.lathe(p, (0, 1, 0), [(.045, 0), (.045, .010), (.039, .011), (.018, .003), (.001, .002)], 28), 'reflector') for p in lamps]; g.append(m.object('Nose door frame', at['Nose']))
    for o in g:
        if not o.data.materials: K.log('gear without material', o.name)
    K.KNOWN.clear(); K.bake('gear', g, 4096, {'Gear wells': .55, 'Left door frame': .6, 'Right door frame': .6}); K.final_materials(g, 'gear'); [K.part(o.name, [o], 'gear', info) for o in g]
    # landing and taxi light: from Block 40 on they sit in the front edge of the nose gear door. Their glass is a part of its own, because it glows; no baked texture
    m = G.Mesh(); [m.add(G.lathe(p+np.array((0, .0095, 0)), (0, 1, 0), [(.038, -.001), (.038, 0), (.024, .003), (.001, .004)], 28), 'lamp') for p in lamps]; o = m.object('Nose door lamps', at['Nose']); o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new('UE_GearWhite')); o.data.polygons.foreach_set('material_index', [0]*len(o.data.polygons)); [o.data.uv_layers.new(name=n) for n in ('Bake', 'Old')]; K.part(o.name, [o], 'gear', info); info['_lamps'] = [round(float(c), 4) for p in lamps for c in (p[0], p[1]+S, p[2])]
    # seen from the pilot's eyes the neck is hidden; without this the player looks down into the hollow suit
    a = np.linspace(0, 2*math.pi, 41)[:-1]; rings = [np.stack([.100*r*np.cos(a), 2.560+.148*r*np.sin(a), .652-.32*.148*r*np.sin(a)+.045*(1-r*r)], 1) for r in (1., .8, .55, .3, .02)]; n = 40; m = G.Mesh(); m.add((np.vstack(rings), [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(4) for j in range(n)]), 'rubber'); o = m.object('Collar', (0, 0, 0)); o.location = (0, 0, 0); o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new('UE_Collar')); [o.data.uv_layers.new(name=n_) for n_ in ('Bake', 'Old')]; K.part(o.name, [o], 'gear', info)
    json.dump(info, open(os.path.join(K.OUT, 'gear', 'parts.json'), 'w'), indent=1); K.log('done gear')
