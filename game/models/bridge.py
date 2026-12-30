"""The bridge of the film as one model for Unreal: blender --background --factory-startup --python game/models/bridge.py"""
import bpy, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); OUT = os.path.join(ROOT, 'game', 'export', 'bridge'); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'film', 'assets', 'bridge', 'Valley bridge.blend')); 
for o in [o for o in bpy.data.objects if o.type == 'CURVE']:                       # the cables
    bpy.ops.object.select_all(action='DESELECT'); o.hide_set(False); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH')
ob = [o for o in bpy.data.objects if o.type == 'MESH' and not any(c.name.startswith('Studio') for c in o.users_collection)]; bpy.context.view_layer.update(); at = (-172.93349, 2600., 0.)          # in this file the zero point is the middle of the bridge: S.cx(S.BY), S.BY in film/scene.py
for o in ob:
    if o.data.users > 1: o.data = o.data.copy()
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world.identity(); [o.modifiers.remove(m) for m in list(o.modifiers)]
bpy.context.view_layer.update()          # or the join below still uses the old places
mats = sorted({s.material.name for o in ob for s in o.material_slots if s.material}); print('BRIDGE materials', mats)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in ob]; bpy.context.view_layer.objects.active = ob[0]; bpy.ops.object.join(); o = ob[0]
[o.data.uv_layers.remove(u) for u in list(o.data.uv_layers)]; u = o.data.uv_layers.new(name='UV')
for p in o.data.polygons:
    n = p.normal; k = max(range(3), key=lambda i: abs(n[i]))
    for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; u.data[l].uv = (c.y, c.z) if k == 0 else (c.x, c.z) if k == 1 else (c.x, c.y)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'bridge.glb'), export_format='GLB', use_selection=True, export_yup=True, export_materials='EXPORT', export_image_format='NONE', export_animations=False); json.dump([dict(name='Bridge', mesh='/Game/World/bridge/bridge', at=at, tag=None)], open(os.path.join(OUT, 'place.json'), 'w'), indent=1); print('BRIDGE', len(o.data.polygons), 'faces at', at)
