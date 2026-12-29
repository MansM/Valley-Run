"""One quick picture of the jet, cockpit or pilot without the valley (about a minute on a processor):
  python tools/jet_shot.py 05 1.6                          film camera of shot 05, 1.6 s into the shot -> build/shots/05_1.6.png
  python tools/jet_shot.py 17 .4 --cam -1.55,2.74,.93 --at 0,2.51,.85 --lens 112 --hide canopy     your own camera, in the jet's axes
Jet axes in metres: +X right wing, +Y nose, +Z up. Pilot's eye (0, 2.50, .865), centre of the helmet (0, 2.47, .885).
--hide takes groups from film3.aircraft(): canopy, pilot, ck (cockpit), ext (outside), fx, lights, vap.    --exp exposure, --width, --spp samples"""
import argparse, os, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R+'/film')
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('shot'); p.add_argument('time', type=float); p.add_argument('--cam'); p.add_argument('--at', default='0,2.5,.865'); p.add_argument('--lens', type=float); p.add_argument('--hide', default=''); p.add_argument('--exp', type=float); p.add_argument('--width', type=int, default=1280); p.add_argument('--height', type=int); p.add_argument('--spp', type=int, default=32); p.add_argument('--out')
sys.argv = [q if not (q.startswith('-') and q[1:2] in '0123456789.') else ' '+q for q in sys.argv]; a = p.parse_args(); a.time = float(a.time); V = lambda s: tuple(float(q) for q in s.split(','))
import bpy, film3 as F, shots3 as Q3, fly_shots as FS, rig, shots as K, instruments as IN
sc = F.base_scene(); root, G = F.aircraft(); R_ = rig.Rig(root); S = {s[0]: s for s in FS.get(Q3.Q)}
if a.shot not in S: sys.exit('Shots: '+' '.join(S))
for m in bpy.data.materials: m.cycles.emission_sampling = 'NONE'
nm, d, st, lens, dof, ex, show, fn = S[a.shot]; i = round(a.time*24); f0 = IN.FIRST[nm]; R_.shot(nm, f0, [i-1, i, i+1]); j, c, w = fn(i/24, i/(d*24)); root.rotation_mode = 'QUATERNION'; root.matrix_world = j
cd = bpy.data.cameras.new('Test'); co = bpy.data.objects.new('Test', cd); sc.collection.objects.link(co); cd.lens = a.lens or lens; cd.clip_start = .02; co.matrix_world = j@K.look(V(a.cam), V(a.at)) if a.cam else c; sc.camera = co
for g, obs in G.items():
    for o in obs: o.hide_render = not show.get(g) or g in a.hide.split(',')
r = sc.render; r.resolution_x, r.resolution_y = a.width, a.height or round(a.width/2.39); sc.cycles.samples = a.spp; r.use_motion_blur = False; sc.view_settings.exposure = ex if a.exp is None else a.exp; sc.frame_set(f0+i)
r.filepath = a.out or R+f'/build/shots/{a.shot}_{a.time:g}.png'; t = time.time(); bpy.ops.render.render(write_still=True); print('picture:', r.filepath, round(time.time()-t), 's')
