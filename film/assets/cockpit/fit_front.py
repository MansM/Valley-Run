"""tucks the front edge of the cockpit tub and glareshield under the corrected canopy (run once after cockpit.py)"""
import bpy, sys, os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H+'/../airframe'); import airframe as A
bpy.ops.wm.open_mainfile(filepath=H+'/F-16 cockpit.blend'); n = 0
for nm in ('Cockpit tub', 'Glareshield'):
    o = bpy.data.objects[nm]; M = o.matrix_world; I = M.inverted()
    for v in o.data.vertices:
        p = M @ v.co; y = (p.y-A.DY)/A.KY
        if p.y < 3.45: continue
        w, zs, zt = A.CAN(min(y, 4.10)); q = p.copy()
        if q.z > zs-.012:
            lim = .86-max(0., (q.z-zs+.012)/(zt-zs+.012))**2.15; r = (w*max(lim, .02)**(1/2.15)); q.x = max(-r, min(r, q.x))
            if p.y > 3.80: q.z = min(q.z, zs-.014) if nm == 'Cockpit tub' else min(q.z, zs+.55*(zt-zs))
        if (q-p).length > 1e-5: v.co = I @ q; n += 1
    o.data.update()
print('moved', n); bpy.ops.file.pack_all(); bpy.ops.wm.save_mainfile(compress=True)
