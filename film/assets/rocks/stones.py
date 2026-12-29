"""Small stone library (pebbles, cobbles, scree) for the patches and the textures, with levels of detail made by Blender's Decimate."""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys, numpy as np, bpy, time; sys.path.insert(0, ROOT_+'/assets/rocks'); import shapes as Q
def dec(v, t, n):
    if n >= len(t): return v, t
    me = bpy.data.meshes.new('d'); me.from_pydata(v.tolist(), [], t.tolist()); o = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = n/len(t); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    V = np.empty(len(e.vertices)*3, np.float32); e.vertices.foreach_get('co', V); T = np.empty(len(e.loop_triangles)*3, np.int32); e.loop_triangles.foreach_get('vertices', T); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return V.reshape(-1, 3), T.reshape(-1, 3)
LOD = (1200, 420, 180, 80, 36)
if __name__ == '__main__':
    from scipy.spatial import cKDTree; out = {}; k = 0
    for i, kind in enumerate([0, 1, 2, 3, 4, 2, 0, 1, 2, 4, 3, 2, 5, 6, 7, 5, 6, 7, 5, 6]):
        t0 = time.time(); m = Q.mesh(kind, 200+i*13, 64 if kind < 5 else 76, small=True); T = cKDTree(m['v'])
        for l, n in enumerate(LOD): v, t = dec(m['v'], m['t'], n); j = T.query(v)[1]; out.update({f'v{i}_{l}': v, f't{i}_{l}': t, f'n{i}_{l}': m['n'][j], f'c{i}_{l}': m['cav'][j]})
        print(i, kind, len(m['t']), np.ptp(m['v'], 0).round(2), round(time.time()-t0, 1), flush=True)
    np.savez(Q.HERE+'/cache/lib.npz', **out)
