"""Turns a model of the film into something Unreal can use: one new UV map for the whole group, the Blender materials baked into textures, parts that move kept apart, everything else joined.
  blender --background --factory-startup --python game/models/bake.py -- <group> [size]       groups: see GROUPS
Writes game/export/<group>/: <part>.glb, <group>_bc.png (colour), _orm.png (red = opacity, green = roughness, blue = metal), _n.png (bumps, green downwards as in Unreal), _e.png (own light) and parts.json (place, shape keys and materials of every part).
Metres and jet axes as in the film (+X right wing, +Y nose, +Z up)."""
import bpy, json, math, os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); FA = os.path.join(ROOT, 'film', 'assets'); OUT = os.path.join(ROOT, 'game', 'export')
LIVE = ('Live ias', 'Live alt', 'Live oil', 'Live noz', 'Live rpm', 'Live ftit', 'Live fuel a', 'Live fuel b', 'Live main ball', 'Live standby ball', 'Live compass card')
GLASS = {'F-16 HUD glass': 'HudGlass', 'F-16 HUD lens': 'Glass', 'F-16 Instrument glass': 'DialGlass', 'F-16 HUD exit lens': 'Glass', 'F-16 HUD symbols': 'HudSymbols', 'F-16 Live': 'Live', 'F-16 RWR': 'Rwr', 'F-16 Decal': 'Decal', 'F16 Canopy glass': 'Canopy', 'Pilot visor JHMCS': 'Visor'}       # these keep a material of their own
# file, collections, texture size, parts that move, how much sharper than the average (by start of the name)
GROUPS = {
 'cockpit': ('cockpit/F-16 cockpit.blend', ['F16_Cockpit'], 8192, LIVE+('Side stick', 'Throttle grip', 'HUD_Glass', 'HUD_Symbols'), {'Live': 2.4, 'MFD': 2.2, 'Engine gauges': 2.4, 'Centre pedestal': 2.4, 'Standby': 2.4, 'Up-front': 2.2, 'Data entry': 2., 'Threat': 2., 'Misc arm': 2.2, 'Left aux': 2.2, 'Right aux': 2.2, 'Left console panels': 1.9, 'Right console panels': 1.9, 'Eyebrow': 1.8, 'Indexers': 1.8, 'Throttle': 1.5, 'Side stick': 1.5, 'Glareshield': 1.2, 'Cockpit tub': .7, 'Aft bulk': .4, 'Magnetic': .4, 'Rudder': .7}),
 'seat': ('cockpit/F-16 cockpit.blend', ['F16_Seat'], 4096, (), {'Seat rails': .5}),
 'pilot': ('pilot/Fighter pilot.blend', ['F16_Pilot'], 8192, ('Left hand', 'Right hand'), {'Left hand': 1.9, 'Right hand': 1.9, 'Flight suit': 1., 'Visor': .3, 'Eye': 2., 'Name tape': 1.5, 'Shoulder': 1.5}),
 'airframe': ('airframe/F-16C Block 52 airframe.blend', ['F16_Airframe', 'F16_Canopy', 'F16_Missiles'], 8192, None, {'Nozzle': .8, 'Augmentor': .6, 'Fan': .5, 'Intake': .8}),
}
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
        if what == 'Normal':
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
    vl.objects.active = ob[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0., area_weight=0., correct_aspect=True, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT'); log('unwrapped')
    for o in ob:
        k = next((v for q, v in sharp.items() if o.name.startswith(q)), 1.); u = o.data.uv_layers['Bake'].uv; a = np.empty(len(u)*2, np.float32); u.foreach_get('vector', a)
        s = np.full(len(o.data.polygons), k, np.float32)
        for i, m in enumerate(o.material_slots):                                       # faces with a live or glass material need no room of their own
            if m.material and m.material.name in GLASS and GLASS[m.material.name] != 'Decal': x = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('material_index', x); s[x == i] = .02
        n = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('loop_total', n); a = a.reshape(-1, 2)*np.repeat(s, n)[:, None]; u.foreach_set('vector', a.ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=.0006, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT'); log('packed')
def bake(group, ob, size, sharp):
    d = os.path.join(OUT, group); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; log('device', gpu()); sc.cycles.device = 'GPU'; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.render.bake.use_clear = False; sc.render.bake.normal_g = 'NEG_Y'
    global SURFACE; mats = {s.material for o in ob for s in o.material_slots if s.material}; SURFACE = {m.name: (lambda l: l[0].from_node if l else None)(principled(m)[0].inputs['Surface'].links) for m in mats}
    for o in ob:
        if not o.material_slots or any(s.material is None for s in o.material_slots): log('no material:', o.name)
    unwrap(ob, sharp); got = {}
    if os.environ.get('VR_NOBAKE'): return log('no baking asked for')
    for what, nm, colour, sz in (('Base Color', 'bc', True, size), ('Normal', 'n', False, size), ('ORM', 'orm', False, size//2), ('Emission', 'e', True, size//4)):
        if what == 'Emission' and not any(p and (p.inputs['Emission Strength'].links or p.inputs['Emission Strength'].default_value > 0) for _, p in map(principled, mats)): continue
        i = picture(f'{group}_{nm}', sz, colour, (.5, .5, 1, 1) if what == 'Normal' else (0, 0, 0, 1)); reroute(mats, what, i); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in ob]; bpy.context.view_layer.objects.active = ob[0]
        bpy.ops.object.bake(type='NORMAL' if what == 'Normal' else 'EMIT', margin=6, use_clear=False, uv_layer='Bake', normal_space='TANGENT', normal_g='NEG_Y'); got[nm] = i; log('baked', what, sz)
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
    for o in ob: o.hide_set(False); o.hide_viewport = o.hide_select = o.hide_render = False
    for c in bpy.context.view_layer.layer_collection.children: c.exclude = c.name.startswith('Studio')
    for o in ob:
        if o.data.users > 1: o.data = o.data.copy()
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers): o.modifiers.remove(m)                                 # the hooks only follow the head; at rest they do nothing
    return ob, size, move, sharp
def main(group, size=None):
    os.makedirs(os.path.join(OUT, group), exist_ok=True); info = {}
    if group == 'airframe': sys.path.insert(0, HERE); import jet_parts; ob, sz, move, sharp = load(group); return jet_parts.run(sys.modules[__name__], ob, int(size or sz), sharp)
    ob, sz, move, sharp = load(group); log(group, len(ob), 'objects', sum(len(o.data.polygons) for o in ob), 'faces'); bake(group, ob, int(size or sz), sharp); final_materials(ob, group)
    if group == 'pilot':
        head = [o for o in ob if o.parent and o.parent.name == 'Pilot_Head']; hands = [o for o in ob if o.name in move]; info['_head'] = [round(v, 6) for v in bpy.data.objects['Pilot_Head'].matrix_world.translation]; info['_rail'] = list(bpy.data.objects['Left hand']['rail'])
        neck = [o for o in ob if o.name in ('Neck', 'Undershirt (hose)')]; body = [o for o in ob if o not in head and o not in hands and o not in neck]; [part(o.name, [o], group, info) for o in hands]; part('Head', head, group, info); part('Neck', neck, group, info); part('Body', body, group, info)
    else:
        for n in move:
            o = bpy.data.objects.get(n)
            if o: part(n, [o], group, info)
            else: log('MISSING', n)
        part({'cockpit': 'Cockpit', 'seat': 'Seat'}[group], [o for o in ob if o.name not in move], group, info)
    json.dump(info, open(os.path.join(OUT, group, 'parts.json'), 'w'), indent=1); log('done', group)
if __name__ == '__main__': main(*sys.argv[sys.argv.index('--')+1:])
