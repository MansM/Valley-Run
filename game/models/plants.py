"""Trees and boulders of the film for Unreal: blender --background --factory-startup --python game/models/plants.py"""
import bpy, json, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); OUT = os.path.join(ROOT, 'game', 'export', 'plants'); os.makedirs(OUT, exist_ok=True); A = os.path.join(ROOT, 'film', 'assets')
def out(o, name):
    bpy.ops.object.select_all(action='DESELECT'); o.hide_set(False); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name+'.glb'), export_format='GLB', use_selection=True, export_yup=True, export_materials='EXPORT', export_image_format='NONE', export_animations=False, export_vertex_color='NONE'); d = np.array([v.co for v in o.data.vertices]); return dict(materials=[m.name for m in o.data.materials], triangles=sum(len(p.vertices)-2 for p in o.data.polygons), low=float(d[:, 2].min()), high=float(d[:, 2].max()), wide=float(np.percentile(np.hypot(d[:, 0], d[:, 1]), 97)))
info = {}
bpy.ops.wm.open_mainfile(filepath=os.path.join(A, 'trees', 'Valley trees.blend'))
def show(names):
    sc = bpy.context.scene
    for n in names:
        o = bpy.data.objects[n]
        if o.name not in sc.collection.objects: sc.collection.objects.link(o)
        yield n, o
for n, o in show([o.name for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Tree_') and o.name.endswith('_hi')]): info[n[5:-3]] = out(o, n[5:-3])
for i in bpy.data.images:
    if i.size[0] > 8 and not i.name.startswith('Render'): p = os.path.join(OUT, i.name.split('.')[0]+'.png'); i.filepath_raw = p; i.file_format = 'PNG'; i.save(); print('PLANTS picture', i.name, tuple(i.size), i.depth)
bpy.ops.wm.open_mainfile(filepath=os.path.join(A, 'rocks', 'River rocks.blend')); names = [o.name for o in bpy.data.objects if o.type == 'MESH']; print('PLANTS rock objects', [n for n in names if '_0_' in n or 'Cobble' in n])
for n, o in show([f'Rock_{k}_hi' for k in range(8)]):
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UV'); info['rock_'+n.split('_')[1]] = out(o, 'rock_'+n.split('_')[1])
json.dump(info, open(os.path.join(OUT, 'plants.json'), 'w'), indent=1)
for k, v in info.items(): print('PLANTS', k, v)
