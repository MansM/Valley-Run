"""Builds 'Valley bridge.blend' (python bridge.py bridge) and, if you want the bare landscape as a file, 'Valley terrain.blend' (python bridge.py valley)."""
import os; HERE = os.path.dirname(os.path.abspath(__file__)); [os.makedirs(HERE+'/assets/'+k, exist_ok=True) for k in ('bridge', 'valley')]
import bpy, film3 as F, scene as S, sys, math
from mathutils import Vector
from shots import look
def finish(path, cam, tgt, lens, desc, cname):
    sc = bpy.context.scene; c = bpy.data.collections[cname]; c.asset_mark(); c.asset_data.description = desc; cd = bpy.data.cameras.new('Preview'); cd.lens = lens; cd.clip_end = 3e4; o = bpy.data.objects.new('Preview', cd); sc.collection.objects.link(o); o.matrix_world = look(cam, tgt); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = 1400, 700; sc.cycles.samples = 24
    for im in bpy.data.images:
        if im.source == 'FILE' and not im.packed_file: im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
if sys.argv[1] == 'bridge':
    sc = F.base_scene(); S.build_bridge(); bpy.data.collections['Bridge'].name = 'Valley_Bridge'
    e = bpy.data.objects.new('Bridge origin', None); bpy.data.collections['Valley_Bridge'].objects.link(e)
    for o in bpy.data.collections['Valley_Bridge'].objects:
        if o != e: o.parent = e
    e.location = (-F.X0, -F.BY, 0); finish(F.AS+'bridge/Valley bridge.blend', (260, -330, 60), (0, 0, 95), 30, 'Cable-stayed viaduct with traffic, deck 112 m above the river', 'Valley_Bridge')
if sys.argv[1] == 'valley':
    sc = F.base_scene(); F.valley(); F.finish_materials(); finish(F.AS+'valley/Valley terrain.blend', (120, -5200, 420), (0, -3000, 60), 26, 'River valley terrain with real slope, gravel bars and gentle inner bends', 'Valley_Terrain')
