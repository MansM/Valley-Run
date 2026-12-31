"""Does the landing gear fold without going through its doors or the belly? python game/test/test_fold.py
Uses the finished models (game/export/f16c) and the same movements as AVRJet::Gear(); all numbers come from places() in vehicles/f16c/gear/gear.py. It looks at everything that moves while a door is at least three quarters open; with the door nearly shut nobody can look in."""
import json, math, os, struct, sys, numpy as np
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = os.path.join(G, 'export', 'f16c'); V = lambda a: np.array(a, float)
def mesh(p):
    """triangles of a glb in film axes (x right, y nose, z up)"""
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); d = b[28+n:]; out = []
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; t = {5126: 'f4', 5125: 'u4', 5123: 'u2'}[a['componentType']]; return np.frombuffer(d, t, a['count']*k, v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, k)
    for q in j['meshes'][0]['primitives']: P = acc(q['attributes']['POSITION']).astype(float); out.append(np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)[acc(q['indices']).reshape(-1, 3).astype(int)])
    return np.vstack(out)
def dense(T, step=.012, keep=None):
    """points on triangles, at most `step` apart"""
    if keep is not None: T = T[keep(T.mean(1))]
    L = np.max([np.linalg.norm(T[:, i]-T[:, (i+1) % 3], axis=1) for i in range(3)], 0); out = [T.reshape(-1, 3)]
    for n in range(2, 60):
        q = T[(L > step*(n-1)) & (L <= step*n)] if n < 59 else T[L > step*58]
        if len(q): i, j = np.meshgrid(np.arange(n+1), np.arange(n+1)); k = i+j <= n; u, v = i[k]/n, j[k]/n; out.append((q[:, None, 0]*(1-u-v)[None, :, None]+q[:, None, 1]*u[None, :, None]+q[:, None, 2]*v[None, :, None]).reshape(-1, 3))
    return np.vstack(out)
def R(q): w, x, y, z = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])
def part(q, t): a = math.acos(max(-1, min(1, q[0]))); s = math.sin(a); return V([1, 0, 0, 0]) if s < 1e-9 else np.r_[math.cos(a*t), V(q[1:])/s*math.sin(a*t)]
def turn(ax, deg): a = math.radians(deg)/2; return R(np.r_[math.cos(a), V(ax)*math.sin(a)])
smooth = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
J = json.load(open(os.path.join(E, 'gear', 'parts.json'))); A = json.load(open(os.path.join(E, 'airframe', 'parts.json'))); LEG = J['_legs']; TYRE = {'Right': (.3524, .111, .055), 'Nose': (.2286, .0725, .03)}
def thin(P, h): return P[np.unique(np.round(P/h).astype(int), axis=0, return_index=True)[1]]
def tyre(P, c, a, r, h, e):
    """distance to a tyre with round shoulders, negative inside"""
    d = P-c; z = np.abs(d@a); q = np.sqrt(np.maximum((d*d).sum(-1)-z*z, 0)); x, y = q-(r-e), z-(h-e); return np.minimum(np.maximum(x, y), 0)+np.hypot(np.maximum(x, 0), np.maximum(y, 0))-e
def tube(P, a, b, r): d = b-a; t = np.clip((P-a)@d/(d@d), 0, 1); return np.linalg.norm(P-a-t[:, None]*d, axis=1)-r
def pose(leg, t):
    """the same as AVRJet::Gear() with the leg unloaded: t 0 up .. 1 down -> middle of the wheel, axle, struts, door angle"""
    L = LEG[leg]; g = lambda k: V(L[k]); up = 1-float(smooth(*L['swing'], t)); tip = float(smooth(*L['tip'], up)); door = L['door'][0]*float(smooth(0, L['swing'][0], t)); Rl = R(part(L['turn'], up)); T = R(part(L['lay'], tip))
    if leg != 'Nose': C = g('A')+Rl@(g('C')-g('A')); Q = T@Rl; return C+Q@(g('W')-g('C')), Q[:, 0], [(g('A'), C, .070), (g('B'), C, .055)], door
    F = g('P')+Rl@(g('F')-g('P')); Q = Rl@T; w = F+Q@(g('W')-g('F')); return w, Q[:, 0], [(g('P'), F, .062), (F+Q@V([.105, 0, -.04]), w+Q@V([.115, 0, .06]), .030), (w, w+Q@V([.13, 0, 0]), .03)], door
def run(leg, box, bad):
    o = V(A[leg+' door']['loc']); D = thin(np.vstack([dense(mesh(os.path.join(E, 'airframe', A[leg+' door']['file']+'.glb'))), dense(mesh(os.path.join(E, 'gear', J[leg+' door frame']['file']+'.glb')))]), .012); x0, x1, y0, y1, z0, z1 = box
    S = thin(dense(mesh(os.path.join(E, 'airframe', 'Airframe.glb')), .015, lambda c: (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)), .012); W = thin(dense(mesh(os.path.join(E, 'gear', J['Gear wells']['file']+'.glb')), .015), .012)+V(J['Gear wells']['loc']); T = np.r_[np.linspace(LEG[leg]['swing'][0]*.75, 1, 90)]; near = {k: (9., 0.) for k in ('door', 'skin', 'well', 'strut', 'hole')}
    for t in T:
        w, ax, st, ang = pose(leg, t); Pd = D@turn((0, 1, 0), -ang).T+o; m = {'door': tyre(Pd, w, ax, *TYRE[leg]).min(), 'skin': tyre(S, w, ax, *TYRE[leg]).min(), 'well': tyre(W, w, ax, *TYRE[leg]).min(), 'strut': min(tube(Pd, *q).min() for q in st), 'hole': min(tube(S, *q).min() for q in (st if leg != 'Nose' else st[1:]))}
        for k, v in m.items():
            if v < near[k][0]: near[k] = (v, t)
    for k, n in (('door', 'wheel and door'), ('skin', 'wheel and belly'), ('well', 'wheel and walls of the bay'), ('strut', 'struts and door'), ('hole', 'struts and belly')): v, t = near[k]; ok = v > 0; print(f'{"ok  " if ok else "FAIL"}  {leg:6} {n:28} closest {1000*v:4.0f} mm, at {100*t:.0f} % of the way down'); ok or bad.append(k)
    w, ax, *_ = pose(leg, 0.); low = np.array([ax[2]]); print(f'      {leg:6} folded: wheel at {w.round(2)}, hub {"up" if ax[2] > 0 else "down"}, {math.degrees(math.acos(min(1, abs(ax[2])))):.0f} degrees from lying flat')
def duct(bad):
    """the raised floor over the nose wheel must not close the air duct"""
    P = dense(mesh(os.path.join(E, 'gear', J['Duct floor']['file']+'.glb')), .012)+V(J['Duct floor']['loc']); k = abs(P[:, 0]) < .25; hi = float(P[k][:, 2].max()); f = float(P[k & (P[:, 1] > P[:, 1].max()-.05)][:, 2].max()); ok = hi < -.58 and f < -.78; print(f'{"ok  " if ok else "FAIL"}  floor of the air duct: {100*(f+.86):.0f} cm high at its front edge, {100*(hi+.86):.0f} cm at its highest'); ok or bad.append('duct')
if __name__ == '__main__': bad = []; duct(bad); run('Right', (.02, 1.5, -2.9, .2, -1.3, -.45), bad); run('Nose', (-.6, .6, -.2, 2.2, -1.2, -.88), bad); print('All checks passed.' if not bad else f'{len(bad)} checks failed'); sys.exit(bool(bad))
