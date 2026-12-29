"""Numbers for the HUD and every dial, taken from the flight (flight.py) and the shot list, plus the pictures the film loads: python instruments.py <out folder>"""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE+'/assets/cockpit']
import shots3 as Q3, fly_shots as FS, flight as F, terrain3 as T
from mathutils import Vector
Q = Q3.Q; SHOTS = {s[0]: s for s in FS.get(Q)}; LIVE = ('04', '05', '09', '13', '17'); FIRST = {}; _f = 1
for _s in SHOTS.values(): FIRST[_s[0]] = _f; _f += round(_s[1]*24)
ROUTE = [(float(Q.I(s, Q.R.PX)), float(Q.I(s, Q.R.PY))) for s in range(0, 9200, 60)]; GATE = Vector((Q.X0, Q.BY, 50.))
FT = 3.28084
def basic(nm, t):
    d = FS.state(nm, t); j = SHOTS[nm][7](t, t/SHOTS[nm][1])[0]; M = j.to_3x3().normalized(); p = j.translation; g = (d['vz']/F.V)-FS.K_SLOPE*math.cos(d['psi']); v = Vector((-math.sin(d['psi'])*math.cos(g), math.cos(d['psi'])*math.cos(g), math.sin(g)))
    fl = float(T.floor(p.x, p.y)); gr = max(fl-.4, float(T.height(np.array([p.x]), np.array([p.y]))[0])); eye = j@Q.E; time = d['s']/F.V
    import live
    return dict(M=[list(r) for r in M], v=tuple(v), x=p.x, y=p.y, kt=F.KN, mach=F.V/(340.29*math.sqrt(1-.0065*(F.MSL0+p.z)/288.15)), msl=2000+p.z*FT, agl=(p.z-gr)*FT, g=d['nm'], gmax=max(1., float(F.arr(d['s'], 'gmax'))), alpha=d['alpha'], vz=F.V*math.sin(g), t=0., bridge=(GATE.x, GATE.y), dist=math.hypot(p.x-GATE.x, p.y-GATE.y), brg=math.degrees(math.atan2(GATE.x-p.x, GATE.y-p.y)) % 360, hdg=live.hdg([list(r) for r in M]), tgt=tuple(M.transposed()@(GATE-eye)),
        fuel=6900-14.6*time, flow=52400+260*(d['nm']-4)+150*math.sin(t*5.1), rpm=97.+.25*math.sin(t*3.3)-.05*(d['nm']-4), ftit=9.72+.03*math.sin(t*2.1+1), noz=66+.25*(d['nm']-4)+.4*math.sin(t*4.7), oil=52+.35*(d['nm']-4)*-.2, cas=472., n=d['nm'], p=d['p'], da=d['da'], de=d['de'])
def state(nm, t):
    st = basic(nm, t); q = basic(nm, math.floor(t*8+1e-6)/8); st['step'] = {k: q[k] for k in ('kt', 'mach', 'msl', 'agl', 'g', 'gmax', 'dist', 'hdg')}; st['t'] = (FIRST[nm]-1)/24+t; st['msl_i'] = st['msl']; return st
