"""the 19 shots on the sloping valley: heights are measured from the valley floor"""
import shots2 as Q, terrain3 as T, film3 as F, numpy as np, math
from mathutils import Matrix, Vector
_pt, _ab, _jet = Q.pt, Q.at_bridge, Q.jet
def lift(p): return Vector((p.x, p.y, p.z+float(T.floor(p.x, p.y))))
Q.pt = lambda s, off=0., z=0.: lift(_pt(s, off, z))
def at_bridge(*a, **k): m = _ab(*a, **k); m.translation = lift(m.translation); return m
Q.at_bridge = at_bridge
def rel(s, off): p = _pt(s, off); return float(T.height(np.array([p.x]), np.array([p.y]))[0]-T.floor(p.x, p.y))
Q.ground = rel; Q.G6 = max(rel(3925, 30), -.35)-.3; Q.G8 = rel(5130, 205)+16; Q.G11 = max(rel(7085, -58)+9, 60); print('cams', Q.G6, Q.G8, Q.G11)
SHOTS = Q.SHOTS
def focus(step=6):
    """points on the ground that cameras pass close to"""
    out = []
    for nm, d, st, l, dof, ex, show, fn in SHOTS:
        n = round(d*24)
        for i in range(0, n+1, step): p = fn(i/24, i/n)[1].translation; h = p.z-float(T.floor(p.x, p.y)); (h < 140) and out.append((p.x, p.y, p.z))
    return out
