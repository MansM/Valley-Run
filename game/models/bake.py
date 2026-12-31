"""Turns the F-16 of the film (vehicles/f16c) into something Unreal can use: one new UV map for the whole group, the Blender materials baked into textures, parts that move kept apart, everything else joined.
  blender --background --factory-startup --python game/models/bake.py -- <group> [size]       groups: see GROUPS
Writes game/export/f16c/<group>/: <part>.glb, <group>_bc.png (colour), _orm.png (red = opacity, green = roughness, blue = metal), _n.png (bumps, green downwards as in Unreal), _e.png (own light), _ao.png (soft shadows in corners, only inside the cockpit) and parts.json (place, shape keys and materials of every part).
Metres and jet axes as in the film (+X right wing, +Y nose, +Z up)."""
import bpy, json, math, os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); FA = os.path.join(ROOT, 'vehicles', 'f16c'); OUT = os.path.join(ROOT, 'game', 'export', 'f16c')
LIVE = ('Live ias', 'Live alt', 'Live oil', 'Live noz', 'Live rpm', 'Live ftit', 'Live fuel a', 'Live fuel b', 'Live main ball', 'Live standby ball', 'Live compass card')
GLASS = {'F-16 HUD glass': 'HudGlass', 'F-16 HUD lens': 'Glass', 'F-16 Instrument glass': 'DialGlass', 'F-16 HUD exit lens': 'Glass', 'F-16 HUD symbols': 'HudSymbols', 'F-16 Live': 'Live', 'F-16 RWR': 'Rwr', 'F-16 Decal': 'Decal', 'F16 Canopy glass': 'Canopy', 'Pilot visor JHMCS': 'Visor', 'Gear light': 'GearGreen', 'Gear lever lamp': 'GearRed', 'F16 Navigation green': 'NavGreen', 'F16 Navigation red': 'NavRed', 'F16 Formation strip': 'NavStrip'}       # these keep a material of their own
PANEL = ('Main panel structure', 'MFD', 'Threat', 'Data entry', 'Standby', 'Misc arm', 'Engine gauges', 'Up-front', 'Centre pedestal', 'Eyebrow', 'Indexers', 'Left auxiliary', 'Right auxiliary')+LIVE          # what the player looks at all the time: a texture of its own, about 6 pixels a millimetre
# file, collections, texture size, parts that move, how much sharper than the average (by start of the name)
SIDES = ('Left console', 'Right console', 'Throttle', 'Side stick', 'Side wall', 'Canopy controls', 'Canopy handles', 'Arm rest', 'Utility light', 'Magnetic')          # both sides of the cockpit, a texture of their own as well
GROUPS = {
 'cockpit': ('cockpit/F-16 cockpit.blend', ['F16_Cockpit'], 8192, ('HUD_Glass', 'HUD_Symbols'), {'Left console panels': 2.2, 'Right console panels': 2.2, 'Throttle': 1.7, 'Side stick': 1.7, 'Glareshield': 1.2, 'Cockpit tub': .7, 'Aft bulk': .4, 'Magnetic': .4, 'Rudder': .7}),
 'panel': ('cockpit/F-16 cockpit.blend', ['F16_Cockpit'], 8192, LIVE, {'Main panel': .5, 'Eyebrow': .8, 'Centre pedestal': .9}),
 'sides': ('cockpit/F-16 cockpit.blend', ['F16_Cockpit'], 8192, ('Side stick', 'Throttle grip'), {'Left console panels': 1.8, 'Right console panels': 1.8, 'Left console structure': .7, 'Right console structure': .7, 'Throttle': 1.3, 'Magnetic': .4}),
 'seat': ('cockpit/F-16 cockpit.blend', ['F16_Seat'], 4096, (), {'Seat rails': .5}),
 'pilot': ('pilot/Fighter pilot.blend', ['F16_Pilot'], 8192, ('Left hand', 'Right hand'), {'Left hand': 1.9, 'Right hand': 1.9, 'Flight suit': 1., 'Visor': .3, 'Eye': 2., 'Name tape': 1.5, 'Shoulder': 1.5}),
 'airframe': ('airframe/F-16C Block 52 airframe.blend', ['F16_Airframe', 'F16_Canopy', 'F16_Missiles'], 8192, None, {'Nozzle': .8, 'Augmentor': .6, 'Fan': .5, 'Intake': .8}),
}
SHADE = {'panel': .05, 'sides': .07, 'cockpit': .10, 'seat': .10}          # reach in metres
def log(*a): print('BAKE', f'{time.time()-T0:6.1f}s', *a, flush=True)
T0 = time.time()
def gpu():
    p = bpy.context.preferences.addons['cycles'].preferences
    for k in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try: p.compute_device_type = k; p.get_devices()
        except TypeError: continue
        d = [x for x in p.devices if x.type == k]
        if d:
            for x in p.devices: x.use = x.type == k
            return k
    return 'CPU'
def principled(m):
    """output and main surface of a material; remembered, because baking hangs something else on the output"""
    if m.name in KNOWN: return KNOWN[m.name]
    t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    def walk(s):
        if not s.links: return None
        n = s.links[0].from_node
        if n.type == 'BSDF_PRINCIPLED': return n
        for i in n.inputs:
            if i.type == 'SHADER':
                r = walk(i)
                if r: return r
    KNOWN[m.name] = o, walk(o.inputs['Surface']); return KNOWN[m.name]
KNOWN = {}
def reroute(mats, what, img):
    for m in mats:
        t = m.node_tree; o, p = principled(m)
        for n in [n for n in t.nodes if n.name.startswith('_bake')]: t.nodes.remove(n)
        im = t.nodes.new('ShaderNodeTexImage'); im.name = '_bake image'; im.image = img; t.nodes.active = im; im.select = True
        if what in ('Normal', 'AO'):
            if p: t.links.new(p.outputs[0], o.inputs['Surface'])
            continue
        e = t.nodes.new('ShaderNodeEmission'); e.name = '_bake emission'
        def feed(sock, dst):
            if sock.links: t.links.new(sock.links[0].from_socket, dst)
            else: d = sock.default_value; dst.default_value = tuple(d) if hasattr(d, '__len__') and dst.type == 'RGBA' else ((d, d, d, 1) if dst.type == 'RGBA' else d)
        if what == 'ORM':                                                               # three in one: opacity, roughness, metal
            c = t.nodes.new('ShaderNodeCombineColor'); c.name = '_bake three'; q = SURFACE[m.name]; k = q and q.type == 'MIX_SHADER' and q.inputs[1].links and q.inputs[1].links[0].from_node.type == 'BSDF_TRANSPARENT'
            if k: feed(q.inputs[0], c.inputs[0])
            else: c.inputs[0].default_value = 1.
            if p: feed(p.inputs['Roughness'], c.inputs[1]); feed(p.inputs['Metallic'], c.inputs[2])
            else: c.inputs[1].default_value = .5
            t.links.new(c.outputs[0], e.inputs[0])
        elif not p: e.inputs[0].default_value = (0, 0, 0, 1)
        elif what == 'Emission': feed(p.inputs['Emission Color'], e.inputs[0]); feed(p.inputs['Emission Strength'], e.inputs[1])
        else: feed(p.inputs[what], e.inputs[0])
        t.links.new(e.outputs[0], o.inputs['Surface'])
def picture(name, size, colour, fill=(0, 0, 0, 1)):
    i = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False); i.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; i.generated_color = fill; return i
def save(i, path): i.filepath_raw = path; i.file_format = 'PNG'; bpy.context.scene.render.image_settings.compression = 15; i.save()
def unwrap(ob, sharp):
    """a new UV map over all parts together, more room for what is seen close by"""
    vl = bpy.context.view_layer; bpy.ops.object.select_all(action='DESELECT')
    for o in ob: o.select_set(True); u = o.data.uv_layers.new(name='Bake', do_init=False); o.data.uv_layers.active = u
    # Blender fits the map to the proportions of any picture in the active material. The paint of the jet uses long narrow ones, which drew every pixel out 29 : 1. So an empty material while the map is made (game/test/test_textures.py checks the result)
    plain = bpy.data.materials.new('_plain'); worn = [(s, s.material) for o in ob for s in o.material_slots]
    for s, _ in worn: s.material = plain
    vl.objects.active = ob[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0., area_weight=0., correct_aspect=False, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT'); log('unwrapped')
    for o in ob:
        k = next((v for q, v in sharp.items() if o.name.startswith(q)), 1.); u = o.data.uv_layers['Bake'].uv; a = np.empty(len(u)*2, np.float32); u.foreach_get('vector', a)
        s = np.full(len(o.data.polygons), k, np.float32)
        for i, m in enumerate([m for s, m in worn if s.id_data == o]):                 # faces with a live or glass material need no room of their own
            if m and m.name in GLASS and GLASS[m.name] != 'Decal': x = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('material_index', x); s[x == i] = .02
        n = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('loop_total', n); a = a.reshape(-1, 2)*np.repeat(s, n)[:, None]; u.foreach_set('vector', a.ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=.0006, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT'); [setattr(s, 'material', m) for s, m in worn]; log('packed')
def bake(group, ob, size, sharp):
    d = os.path.join(OUT, group); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; log('device', gpu()); sc.cycles.device = 'GPU'; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.render.bake.use_clear = False; sc.render.bake.normal_g = 'NEG_Y'
    global SURFACE; mats = {s.material for o in ob for s in o.material_slots if s.material}; SURFACE = {m.name: (lambda l: l[0].from_node if l else None)(principled(m)[0].inputs['Surface'].links) for m in mats}
    for o in ob:
        if not o.material_slots or any(s.material is None for s in o.material_slots): log('no material:', o.name)
    unwrap(ob, sharp); got = {}
    if os.environ.get('VR_NOBAKE') in ('1', group): return log('no baking asked for', group)          # 1 = nothing, airframe = only the landing gear; the shapes are always written
    for what, nm, colour, sz in (('Base Color', 'bc', True, size), ('Normal', 'n', False, size), ('ORM', 'orm', False, size//2), ('Emission', 'e', True, size//4)):
        if what == 'Emission' and not any(p and (p.inputs['Emission Strength'].links or p.inputs['Emission Strength'].default_value > 0) for _, p in map(principled, [m for m in mats if m.name not in GLASS])):          # nothing in this texture glows by itself
            if os.path.exists(p := os.path.join(d, f'{group}_e.png')): os.remove(p)
            continue
        i = picture(f'{group}_{nm}', sz, colour, (.5, .5, 1, 1) if what == 'Normal' else (0, 0, 0, 1)); reroute(mats, what, i); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in ob]; bpy.context.view_layer.objects.active = ob[0]
        bpy.ops.object.bake(type='NORMAL' if what == 'Normal' else 'EMIT', margin=6, use_clear=False, uv_layer='Bake', normal_space='TANGENT', normal_g='NEG_Y'); got[nm] = i; log('baked', what, sz)
    if group in SHADE:          # how much of the sky every point sees within a few centimetres: buttons and frames get the soft shadow at their foot that Unreal is too coarse for
        w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = SHADE[group]; sc.cycles.samples = 96; hid = [o for o in bpy.data.objects if o.type == 'MESH' and o.material_slots and all(s.material and s.material.name in GLASS for s in o.material_slots) and not o.hide_render]; [setattr(o, 'hide_render', True) for o in hid]; use = [o for o in ob if o not in hid]
        i = picture(f'{group}_ao', size//2, False, (1, 1, 1, 1)); reroute(mats, 'AO', i); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in use]; bpy.context.view_layer.objects.active = use[0]; bpy.ops.object.bake(type='AO', margin=6, use_clear=False, uv_layer='Bake'); got['ao'] = i; [setattr(o, 'hide_render', False) for o in hid]; log('baked shadows in the corners', size//2)
    for k, i in got.items(): save(i, os.path.join(d, f'{group}_{k}.png'))
    log('textures saved')
def final_materials(ob, group):
    keep = {}
    def mat(n): keep.setdefault(n, bpy.data.materials.new('UE_'+n)); return keep[n]
    for o in ob:
        names = [GLASS.get(s.material.name, group) if s.material else group for s in o.material_slots]; uniq = list(dict.fromkeys(names)); n = len(o.data.polygons); x = np.empty(n, np.int32); o.data.polygons.foreach_get('material_index', x); y = np.array([uniq.index(q) for q in names], np.int32)[np.clip(x, 0, len(names)-1)]; o.data.materials.clear(); used = sorted(set(y.tolist()))
        for q in used: o.data.materials.append(mat(uniq[q]))
        o.data.polygons.foreach_set('material_index', np.array([used.index(v) for v in y.tolist()], np.int32))
        # exactly two UV maps, in this order: the baked one and the old one (the live displays need it)
        me = o.data; g = lambda l: (lambda a: (me.uv_layers[l].uv.foreach_get('vector', a), a)[1])(np.empty(len(me.loops)*2, np.float32)); b = g('Bake'); old = [l.name for l in me.uv_layers if l.name != 'Bake']; c = g(old[0]) if old else b
        for l in [l.name for l in me.uv_layers]: me.uv_layers.remove(me.uv_layers[l])
        for nm, v in (('Bake', b), ('Old', c)): u = me.uv_layers.new(name=nm, do_init=False); u.uv.foreach_set('vector', v)
        me.uv_layers.active_index = 0; me.uv_layers[0].active_render = True
        for a in [a.name for a in me.attributes if not a.is_internal and not a.is_required and a.name not in ('Bake', 'Old', 'material_index', 'sharp_edge', 'sharp_face', 'custom_normal')]:
            try: me.attributes.remove(me.attributes[a])
            except RuntimeError: pass
def part(name, ob, group, info, where=None):
    """joins ob into one mesh and writes it; where: the object whose place and turn the part keeps"""
    bpy.ops.object.select_all(action='DESELECT'); vl = bpy.context.view_layer
    for o in ob: o.select_set(True)
    if len(ob) > 1:
        host = bpy.data.objects.new(name, bpy.data.meshes.new(name)); bpy.context.scene.collection.objects.link(host); host.select_set(True); vl.objects.active = host; first = ob[0]
        # shape keys survive a join only if the host has them too
        ks = list(dict.fromkeys(b.name for o in ob if o.data.shape_keys for b in o.data.shape_keys.key_blocks[1:]))
        if ks: host.shape_key_add(name='Basis'); [host.shape_key_add(name=k) for k in ks]
        [host.data.materials.append(m) for m in dict.fromkeys(m for o in ob for m in o.data.materials)]
        [host.data.uv_layers.new(name=n) for n in ('Bake', 'Old')]; bpy.ops.object.join(); o = host
    else: o = ob[0]; vl.objects.active = o; o.name = name
    M = o.matrix_world.copy(); l, q, _ = M.decompose(); o.parent = None; o.matrix_world.identity(); keys = [b.name for b in o.data.shape_keys.key_blocks[1:]] if o.data.shape_keys else []
    for b in (o.data.shape_keys.key_blocks if keys else ()): b.value = 0.; b.slider_min, b.slider_max = -1., 2.
    file = ''.join(c if c.isalnum() else '_' for c in name); path = os.path.join(OUT, group, file+'.glb'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); vl.objects.active = o
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT', export_image_format='NONE', export_animations=False, export_skins=False, export_morph=bool(keys), export_morph_normal=True, export_vertex_color='NONE', export_attributes=False)
    info[name] = dict(file=file, group=group, loc=[round(v, 6) for v in l], quat=[round(v, 7) for v in q], keys=keys, materials=[m.name[3:] if m else None for m in o.data.materials], triangles=sum(len(p.vertices)-2 for p in o.data.polygons)); log('part', name, info[name]['triangles'], keys or '')
def load(group):
    f, cols, size, move, sharp = GROUPS[group]; bpy.ops.wm.open_mainfile(filepath=os.path.join(FA, f)); ob = [o for c in cols for o in bpy.data.collections[c].all_objects if o.type == 'MESH']
    if group == 'sides': ob = [o for o in ob if o.name.startswith(SIDES)]
    if group in ('cockpit', 'panel'): ob = [o for o in ob if o.name.startswith(PANEL) == (group == 'panel')]          # the sides stay in the texture of the cockpit, but main() leaves them out of the model
    for o in ob: o.hide_set(False); o.hide_viewport = o.hide_select = o.hide_render = False
    for c in bpy.context.view_layer.layer_collection.children: c.exclude = c.name.startswith('Studio')
    for o in ob:
        if o.data.users > 1: o.data = o.data.copy()
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers): o.modifiers.remove(m)                                 # the hooks only follow the head; at rest they do nothing
    return ob, size, move, sharp
def gear_lever(ob):
    """takes the landing gear lever and the three green lights out of the left auxiliary console, so that they can move and glow. They are found by their size and material -> {part: axis of its turn}"""
    import bmesh; from mathutils import Vector; o = next(q for q in ob if q.name == 'Left auxiliary console'); me = o.data; b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); b.faces.ensure_lookup_table(); names = [m.name if m else '' for m in me.materials]; seen = set(); L = []
    for v in b.verts:
        if v.index in seen: continue
        st, isle = [v], []; seen.add(v.index)
        while st: q = st.pop(); isle.append(q); [(seen.add(e.other_vert(q).index), st.append(e.other_vert(q))) for e in q.link_edges if e.other_vert(q).index not in seen]
        fs = {f.index for q in isle for f in q.link_faces}
        if fs: c = np.array([q.co for q in isle]); L.append(dict(f=fs, c=c.mean(0), p=c, m=names[b.faces[next(iter(fs))].material_index], w=np.sort(np.linalg.svd(c-c.mean(0), full_matrices=False)[1]/math.sqrt(len(c)))))
    d = lambda q: float(np.linalg.norm(q['p']-q['c'], axis=1).max())*1000; wheel = max((q for q in L if q['m'] == 'F-16 Rubber' and 14 < d(q) < 20), key=lambda q: len(q['f'])); n = np.linalg.svd(wheel['p']-wheel['c'], full_matrices=False)[2][2]; n = n if n[0] > 0 else -n; near = lambda q: float(np.linalg.norm(q['c']-wheel['c']))*1000
    red = [q for q in L if q['m'] == 'F-16 Lamp' and near(q) < 14]; tube = [q for q in L if q['m'] == 'F-16 Metal' and np.linalg.norm(q['p']-wheel['c'], axis=1).min()*1000 < 14 and d(q) < 40]; green = [q for q in L if q['m'] == 'F-16 Lamp' and 3 < d(q) < 7.5 and near(q) > 30]; log('gear lever: tube', len(tube), 'red lamps', len(red), 'round lamps', [(round(d(q), 1), q['c'].round(3).tolist()) for q in green])
    base = max(tube[0]['p'], key=lambda p: np.linalg.norm(p-wheel['c'])); top = sorted(green, key=lambda q: -q['c'][2])[:3]; nose = top[0]; lr = sorted(top[1:], key=lambda q: q['c'][0]); R = {}; b.free(); LM = {k: bpy.data.materials.new(k) for k in ('Gear light', 'Gear lever lamp')}
    for m, c in ((LM['Gear light'], (.01, .06, .02)), (LM['Gear lever lamp'], (.35, .02, .01))): m.use_nodes = True; next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*c, 1)
    for nm, isles, at, mat in (('Gear lever', [wheel, *tube, *red], base, None), ('Gear light nose', [nose], nose['c'], 'Gear light'), ('Gear light left', [lr[0]], lr[0]['c'], 'Gear light'), ('Gear light right', [lr[1]], lr[1]['c'], 'Gear light')):
        ids = set().union(*(q['f'] for q in isles)); rid = set().union(*(q['f'] for q in red)); p = o.copy(); p.data = me.copy(); p.name = nm; bpy.context.scene.collection.objects.link(p); k = bmesh.new(); k.from_mesh(p.data); k.faces.ensure_lookup_table(); extra = len(p.data.materials); p.data.materials.append(LM[mat] if mat else LM['Gear lever lamp'])
        for f in k.faces:
            if (mat and f.index in ids) or (not mat and f.index in rid): f.material_index = extra
        bmesh.ops.delete(k, geom=[f for f in k.faces if f.index not in ids], context='FACES'); at = Vector([float(x) for x in at]); bmesh.ops.translate(k, verts=k.verts, vec=-at); k.to_mesh(p.data); k.free(); p.location = p.location+at; ob.append(p); R[nm] = [round(float(x), 5) for x in n]; o_ids = globals().setdefault('_taken', set()); o_ids |= ids
    k = bmesh.new(); k.from_mesh(me); k.faces.ensure_lookup_table(); bmesh.ops.delete(k, geom=[f for f in k.faces if f.index in globals()['_taken']], context='FACES'); k.to_mesh(me); k.free(); bpy.context.view_layer.update(); return R
def main(group, size=None):
    os.makedirs(os.path.join(OUT, group), exist_ok=True); info = {}
    if group == 'airframe': sys.path.insert(0, os.path.join(FA, 'gear')); import jet_parts; ob, sz, move, sharp = load(group); return jet_parts.run(sys.modules[__name__], ob, int(size or sz), sharp)
    ob, sz, move, sharp = load(group); more = gear_lever(ob) if group == 'panel' else {}; log(group, len(ob), 'objects', sum(len(o.data.polygons) for o in ob), 'faces'); bake(group, ob, int(size or sz), sharp); final_materials(ob, group)
    if group == 'pilot':
        head = [o for o in ob if o.parent and o.parent.name == 'Pilot_Head']; hands = [o for o in ob if o.name in move]; info['_head'] = [round(v, 6) for v in bpy.data.objects['Pilot_Head'].matrix_world.translation]; info['_rail'] = list(bpy.data.objects['Left hand']['rail'])
        neck = [o for o in ob if o.name in ('Neck', 'Undershirt (hose)', 'Suit collar', 'Oxygen hose', 'Comms cord') or '(hose)' in o.name]          # hidden when the player looks out of the pilot's eyes
        body = [o for o in ob if o not in head and o not in hands and o not in neck]; [part(o.name, [o], group, info) for o in hands]; part('Head', head, group, info); part('Neck', neck, group, info); part('Body', body, group, info)
    else:
        for n in move:
            o = bpy.data.objects.get(n)
            if o: part(n, [o], group, info)
            else: log('MISSING', n)
        for n, ax in more.items(): part(n, [bpy.data.objects[n]], group, info); info[n]['axis'] = ax
        part({'cockpit': 'Cockpit', 'seat': 'Seat', 'panel': 'Panel', 'sides': 'Sides'}[group], [o for o in ob if o.name not in move and o.name not in more and not (group == 'cockpit' and o.name.startswith(SIDES))], group, info)
    json.dump(info, open(os.path.join(OUT, group, 'parts.json'), 'w'), indent=1); log('done', group)
if __name__ == '__main__': main(*sys.argv[sys.argv.index('--')+1:])
