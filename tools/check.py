"""Compares the finished parts with the numbers in tools/reference.json: models, valley and water of version 13, the flight of version 15.   python build.py check
python tools/check.py --write   makes the present parts the new reference. Do that only after you have looked at them."""
import json, os, sys, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(os.path.dirname(HERE), 'film')+'/'; REF = HERE+'/reference.json'
if '--film' in sys.argv: F = sys.argv[sys.argv.index('--film')+1].rstrip('/')+'/'
BLENDS = {'airframe': '../vehicles/f16c/airframe/F-16C Block 52 airframe.blend', 'cockpit': '../vehicles/f16c/cockpit/F-16 cockpit.blend', 'pilot': '../vehicles/f16c/pilot/Fighter pilot.blend', 'tanker': '../vehicles/kc135r/export/KC135R.blend', 'rocks': 'assets/rocks/River rocks.blend', 'trees': 'assets/trees/Valley trees.blend', 'bridge': 'assets/bridge/Valley bridge.blend', 'river demo': 'assets/river/River.blend'}
def blend(p):
    bpy.ops.wm.open_mainfile(filepath=F+p); O = [o for o in bpy.data.objects if o.type == 'MESH']; tris = sum(int((lambda a: (o.data.polygons.foreach_get('loop_total', a), (a-2).sum())[1])(np.zeros(len(o.data.polygons), np.int32))) for o in O); lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for o in O:
        b = np.array([o.matrix_world @ __import__('mathutils').Vector(c) for c in o.bound_box]); lo, hi = np.minimum(lo, b.min(0)), np.maximum(hi, b.max(0))
    return dict(objects=len(O), triangles=tris, materials=len(bpy.data.materials), collections=len(bpy.data.collections), size_x=float(hi[0]-lo[0]), size_y=float(hi[1]-lo[1]), size_z=float(hi[2]-lo[2]))
def water(p):
    d = np.load(F+p); m = (d['level_s'] > -1000) & (d['level_s'] < 10800); w = d['foam'].astype('f4'); s = np.hypot(*d['vel'].astype('f4').T)
    return dict(vertices=len(d['verts']), level_m=float(d['level'][m].mean()), depth_m=float(d['depth'].astype('f4').mean()), speed_m_s=float(s.mean()), fast_m_s=float(np.percentile(s, 99)), foam=float(w.mean()))
def rest():
    from PIL import Image
    b = np.load(F+'boulders.npz'); out = dict(boulders=len(b['s']), boulder_radius_sum=float(b['r'].sum()), displays=len(os.listdir(F+'live4k')))
    for k in ('cliff_rock', 'forest_floor', 'gravel_bar', 'riverbed', 'scree'): out[k+'_brightness'] = float(np.asarray(Image.open(F+f'assets/rocks/tex/{k}_col.jpg').convert('L')).mean())
    return out
def flight():
    d = np.load(F+'flight.npz'); g = lambda k: d['main_'+k]; i = int(np.argmin(abs(g('y')-2600))); return dict(seconds=len(g('g'))/480, speed_mean=float(g('speed').mean()), g_max=float(g('g').max()), g_mean=float(g('g').mean()), off_max=float(g('off').max()), burner_share=float((g('burner') > .02).mean()), bridge_height=float(g('high')[i]), low_height=float(d['low_high'].mean()), exit_lowest=float(d['exit_high'].min()), sun_g_max=float(d['sun_g'].max()))
TOL = {'foam': .10, 'fast_m_s': .05, 'speed_m_s': .04, 'vertices': .02, 'depth_m': .03}; METRES = {'level_m': .05}      # water is never quite the same twice; the rest should match within 1 %
def main():
    now = {}; bad = 0
    for k, f in [(k, lambda p=p: blend(p)) for k, p in BLENDS.items()]+[('river', lambda: water('assets/river/river_full.npz')), ('flight', flight), ('other', rest)]:
        try: now[k] = {a: round(b, 4) for a, b in f().items()}
        except Exception as e: now[k] = {}; print(f'{k}: missing or unreadable ({type(e).__name__}: {str(e)[:120]})'); bad += 1
    if '--write' in sys.argv: json.dump(now, open(REF, 'w'), indent=1); print('wrote', REF); return 0
    ref = json.load(open(REF)); print(f'{"part":12}{"what":26}{"now":>14}{"reference":>14}')
    for k, r in ref.items():
        for a, v in r.items():
            if a in now[k]: n = now[k][a]; ok = abs(n-v) <= max(TOL.get(a, .01)*abs(v), METRES.get(a, .002)); bad += not ok; print(f'{k:12}{a:26}{n:14,.3f}{v:14,.3f}  {"" if ok else "<-- DIFFERENT"}')
    print('\nAll parts match the reference.' if not bad else f'\n{bad} differences. Look at them before you render.'); return int(bool(bad))
if __name__ == '__main__': sys.stdout.flush(); sys.exit(main())
