"""The airfield in the plain: runway 01/19 with its markings, taxiways, apron, aircraft shelters, hangar, tower, lights. Writes game/export/airfield/*.glb and place.json.
  <venv python> game/world/airfield.py
Field coordinates: a = metres north along the runway from its middle, b = metres to the right (east), z = metres above the runway. No real airfield: sizes and markings follow the usual rules for a 45 m wide military runway."""
import os, sys, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import make_world as M, land as W
OUT = os.path.join(os.path.dirname(W.HERE), 'export', 'airfield'); H2, L2 = W.RW_W/2, W.RW_L/2
class Model:
    """faces with a material; corners in field coordinates; UV = metres"""
    def __init__(s): s.v, s.uv, s.f, s.n = [], [], {}, 0
    def add(s, mat, v, f, uv): s.v.append(np.asarray(v, float)); s.uv.append(np.asarray(uv, float)); s.f.setdefault(mat, []).append(np.asarray(f, int)+s.n); s.n += len(v)
    def quad(s, mat, p):
        """four corners against the clock seen from outside"""
        p = np.asarray(p, float); e = p[1]-p[0]; u = e/max(1e-9, np.linalg.norm(e)); n = np.cross(e, p[3]-p[0]); w = np.cross(n/max(1e-9, np.linalg.norm(n)), u); s.add(mat, p, [(0, 1, 2), (0, 2, 3)], np.stack([(p-p[0])@u, (p-p[0])@w], 1)+(p[0, :2] if abs(n[2]) > .9*np.linalg.norm(n) and abs(u[0]) > .99 else 0))
    def flat(s, mat, a0, a1, b0, b1, z=0.): s.add(mat, [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)], [(0, 1, 2), (0, 2, 3)], [(a0, b0), (a1, b0), (a1, b1), (a0, b1)])
    def box(s, mat, a, b, z0, la, lb, h, turn=0., top=None):
        c, t = math.cos(math.radians(turn)), math.sin(math.radians(turn)); P = lambda x, y, z: (a+x*c-y*t, b+x*t+y*c, z); x, y = la/2, lb/2; q = [(-x, -y), (-x, y), (x, y), (x, -y)]
        for i in range(4): (x0, y0), (x1, y1) = q[i], q[(i+1) % 4]; s.quad(mat, [P(x1, y1, z0), P(x0, y0, z0), P(x0, y0, z0+h), P(x1, y1, z0+h)])
        s.quad(top or mat, [P(*k, z0+h) for k in q])
    def tube(s, mat, p, q, r0, r1=None, n=12, cap=True):
        p, q = np.asarray(p, float), np.asarray(q, float); r1 = r0 if r1 is None else r1; d = (q-p)/np.linalg.norm(q-p); x = np.cross(d, (0, 0, 1.) if abs(d[2]) < .9 else (1., 0, 0)); x /= np.linalg.norm(x); y = np.cross(d, x); t = np.linspace(0, 2*math.pi, n+1); R = np.cos(t)[:, None]*x+np.sin(t)[:, None]*y; v = np.r_[p+R*r0, q+R*r1]; i = np.arange(n); s.add(mat, v, np.r_[np.c_[i, i+1, i+n+2], np.c_[i, i+n+2, i+n+1]], np.r_[np.c_[t*r0, 0*t], np.c_[t*r1, 0*t+np.linalg.norm(q-p)]])
        if cap: s.add(mat, np.r_[[q], q+R*r1], [(0, k+1, k+2) for k in range(n)], np.r_[[(0, 0)], np.c_[np.cos(t)*r1, np.sin(t)*r1]])
    def save(s, name):
        v = np.vstack(s.v); x, y = W.place(v[:, 0], v[:, 1]); V = np.stack([x-W.RW_C[0], y-W.RW_C[1], v[:, 2]], 1); parts = [(m, np.vstack(f)) for m, f in s.f.items()]
        parts = [(m, f[:, ::-1]) for m, f in parts]                                # field axes (north, east, up) are left-handed
        M.glb(os.path.join(OUT, name+'.glb'), V, None, np.vstack(s.uv), None, None, name, parts); print('AIRFIELD', name, sum(len(f) for _, f in parts), 'triangles', [m for m, _ in parts])
def pave(m, base, marks, box, z=0., skirt=.6):
    """a flat surface out of rectangles that do not overlap: marks (a0, a1, b0, b1, material) lie in the surface itself, so nothing flickers in the distance"""
    a0, a1, b0, b1 = box; A = np.unique(np.round(np.r_[a0, a1, [q[0] for q in marks], [q[1] for q in marks]].clip(a0, a1), 3)); B = np.unique(np.round(np.r_[b0, b1, [q[2] for q in marks], [q[3] for q in marks]].clip(b0, b1), 3)); names = [base]+sorted({q[4] for q in marks}); G = np.zeros((len(A)-1, len(B)-1), int); ca, cb = (A[1:]+A[:-1])/2, (B[1:]+B[:-1])/2
    for q in marks: G[np.ix_((ca > q[0]) & (ca < q[1]), (cb > q[2]) & (cb < q[3]))] = names.index(q[4])
    for i in range(len(ca)):                                                      # neighbours with the same material become one face
        j = 0
        while j < len(cb):
            k = j
            while k+1 < len(cb) and G[i, k+1] == G[i, j]: k += 1
            L = A[i+1]-A[i]; n = max(1, int(L/60)); e = np.linspace(A[i], A[i+1], n+1); [m.flat(names[G[i, j]], e[t], e[t+1], B[j], B[k+1], z) for t in range(n)]; j = k+1
    for p, q in (((a0, b0), (a0, b1)), ((a0, b1), (a1, b1)), ((a1, b1), (a1, b0)), ((a1, b0), (a0, b0))): m.quad(base, [(*q, z), (*p, z), (*p, z-skirt), (*q, z-skirt)][::-1])
def chevrons(m, s, z=-.005, wide=21., slope=.857):
    """overrun at one end of the runway (s = +1 or -1): slanted yellow bars that point at the runway. Bars and asphalt between them lie side by side in one surface"""
    a = lambda i, b: L2+30*(i//2)+(6 if i % 2 == 0 else 8.4)+b*slope
    for g in (-1, 1):
        def flat(mat, q): q = [(s*x, g*y, z) for x, y in q]; q = q if s*g > 0 else q[::-1]; m.add(mat, q, [(0, 1, 2), (0, 2, 3)], [p[:2] for p in q])
        n = 20; edge = [(L2, L2)]+[(a(i, 0), a(i, wide)) for i in range(n)]+[(L2+300, L2+300)]; [flat('yellow' if i % 2 else 'shoulder', [(p[0], 0), (q[0], 0), (min(q[1], L2+300), wide), (min(p[1], L2+300), wide)]) for i, (p, q) in enumerate(zip(edge, edge[1:]))]
        [flat('shoulder', [(L2+60*i, wide), (L2+60*i+60, wide), (L2+60*i+60, H2), (L2+60*i, H2)]) for i in range(5)]
    c = [(s*L2, -H2), (s*L2, H2), (s*(L2+300), H2), (s*(L2+300), -H2)]
    for p, q in zip(c[1:], c[2:]+c[:1]): m.quad('shoulder', [(*q, z), (*p, z), (*p, z-.6), (*q, z-.6)][::-s])
DIG = {'0': ['111', '101', '101', '101', '111'], '1': ['010', '010', '010', '010', '010'], '9': ['111', '101', '111', '001', '111']}
def number(txt, a, up):
    """runway numbers, 18 m high; up = +1 read when flying north"""
    R = []; w = 6.; gap = 3.; x = -(len(txt)*w+(len(txt)-1)*gap)/2
    for c in txt:
        for r, row in enumerate(DIG[c]):
            for k, o in enumerate(row):
                if o == '1': p = sorted((a+up*(18-3.6*r), a+up*(18-3.6*(r+1)))); q = sorted((up*(x+k*2.), up*(x+(k+1)*2.))); R.append((*p, *q, 'white'))
        x += w+gap
    return R
def pavement():
    m = Model(); K = []
    for s in (-1, 1):                                                             # seen from the threshold at a = -s*L2 looking along s
        t = -s*L2; f = lambda x, y: tuple(sorted((t+s*x, t+s*y))); K += [(*f(0, 1.2), -H2, H2, 'white')]
        for i in range(6): [K.append((*f(6, 51), *sorted((g*(1.9+i*3.45), g*(1.9+i*3.45+1.75))), 'white')) for g in (-1, 1)]
        K += number('01' if s > 0 else '19', t+s*63, s); K += [(*f(300, 345), *sorted((g*9., g*18.)), 'white') for g in (-1, 1)]
        for x, n in ((150, 3), (450, 2), (600, 2), (750, 1), (900, 1)): K += [(*f(x, x+22.5), *sorted((g*(9.+k*3.2), g*(9.+k*3.2+1.8))), 'white') for g in (-1, 1) for k in range(n)]
    c = -L2+110
    while c < L2-140: K.append((c, c+36, -.45, .45, 'white')); c += 60
    K += [(-L2, L2, s*21.2-.45, s*21.2+.45, 'white') for s in (-1, 1)]; pave(m, 'asphalt', K, (-L2, L2, -H2, H2)); [pave(m, 'shoulder', [], (-L2, L2, *sorted((s*H2, s*(H2+7.5))))) for s in (-1, 1)]
    for s in (-1, 1):                                                             # overrun with yellow chevrons 
        chevrons(m, s)
    T, w = 180., 11.5; X = (-L2+14, -560., 0., 560., L2-14)                       # taxiway and its links to the runway
    pave(m, 'taxiway', [(-L2+2, L2-2, T-.08, T+.08, 'yellow')]+[(x-.08, x+.08, T-w, T+w, 'yellow') for x in X], (-L2, L2, T-w, T+w))
    for x in X: h = [(x-w, x+w, 78+k, 78.3+k, 'yellow') for k in (0, .6)]+[(x-w+j*1.8, x-w+j*1.8+.9, 79.2+k, 79.5+k, 'yellow') for k in (0, .6) for j in range(13)]; pave(m, 'taxiway', h+[(x-.08, x+.08, H2+7.5, T-w, 'yellow')], (x-w, x+w, H2+7.5, T-w))
    ap = [(a-.08, a+.08, T+w, 415, 'yellow') for a in range(-300, 301, 60)]+[(-350, 350, 244.9, 245.1, 'yellow')]; pave(m, 'concrete', ap, (-350, 350, T+w, 420)); [pave(m, 'concrete', [(a-.08, a+.08, 420, 436, 'yellow')], (a-9, a+9, 420, 436)) for a in SH]; pave(m, 'shoulder', [], (-520, -350, 250, 262)); m.save('pavement')
SH = [-300, -240, -180, 120, 180, 240, 300]                                       # aircraft shelters
def buildings():
    m = Model()
    for a in SH:                                                                  # hardened shelter: a flattened arch, open to the west, thick walls
        n = 22; t = np.linspace(0, math.pi, n+1); pr = lambda w, h: np.stack([a-np.sign(np.cos(t))*np.abs(np.cos(t))**.85*w, np.abs(np.sin(t))**.80*h], 1); o, i = pr(12.2, 9.3), pr(10.6, 7.9); b0, b1 = 436., 472.
        for k in range(n):
            m.quad('shelter', [(*[o[k, 0], b0], o[k, 1]), (o[k+1, 0], b0, o[k+1, 1]), (o[k+1, 0], b1, o[k+1, 1]), (o[k, 0], b1, o[k, 1])][::-1]); m.quad('shelter_in', [(i[k, 0], b0, i[k, 1]), (i[k+1, 0], b0, i[k+1, 1]), (i[k+1, 0], b1-1, i[k+1, 1]), (i[k, 0], b1-1, i[k, 1])]); m.quad('shelter', [(o[k, 0], b0, o[k, 1]), (o[k+1, 0], b0, o[k+1, 1]), (i[k+1, 0], b0, i[k+1, 1]), (i[k, 0], b0, i[k, 1])])
        for z0, z1 in ((0, 7.6),): m.box('shelter', a, b1-.5, 0, 22., 1., 7.6); [m.box('steeldoor', a+s*15.4, b0-1.2, 0, 7., 1.1, 7.4) for s in (-1, 1)]; m.flat('concrete', a-10.6, a+10.6, b0, b1-1, .02)
    # hangar with a low gable, operations building, tower, fuel, small things
    a, b, la, lb, h = -30, 480, 66, 48, 13.; m.box('wall', a, b, 0, la, lb, h); g = 5.5; x, y = la/2+1, lb/2+1.2
    m.quad('roof', [(a-x, b-y, h-.2), (a+x, b-y, h-.2), (a+x, b, h+g), (a-x, b, h+g)][::-1]); m.quad('roof', [(a-x, b, h+g), (a+x, b, h+g), (a+x, b+y, h-.2), (a-x, b+y, h-.2)][::-1])
    for s in (-1, 1): m.quad('wall', [(a+s*la/2, b-lb/2, h), (a+s*la/2, b+lb/2, h), (a+s*la/2, b, h+g), (a+s*la/2, b, h+g)][::s])
    for k in range(6): m.box('steeldoor', a-27.5+k*11, b-lb/2-.25-(k % 2)*.35, 0, 10.7, .3, 10.8)
    for k in range(7): m.box('window', a-30+k*10, b+lb/2+.03, 8, 7, .1, 2.2)
    a, b = 62, 470; m.box('wall', a, b, 0, 44, 16, 7.2, top='gravelroof'); [m.box('window', a-19+k*4.2, b-8.03, z, 2.9, .1, 1.5) for k in range(10) for z in (1.1, 4.5)]; m.box('wall', a+12, b, 7.2, 6, 6, 2.2, top='gravelroof'); [m.tube('steel', (a-15+k*7, b+2, 7.2), (a-15+k*7, b+2, 15+k), .05, .02, 6) for k in range(3)]
    a, b = 40, 446; m.tube('wall', (a, b, 0), (a, b, 24), 3.4, 3.0, 24); m.tube('wall', (a, b, 24), (a, b, 25.2), 3.0, 5.4, 24); q = lambda r, z, n=8: [(a+r*math.cos(2*math.pi*(k+.5)/n), b+r*math.sin(2*math.pi*(k+.5)/n), z) for k in range(n)]; m.tube('steel', (a, b, 25.2), (a, b, 25.5), 6.6, 6.6, 8)          # tower, glass cab leaning outwards
    for k in range(8): L, U = q(4.6, 25.5), q(5.5, 29.); j = (k+1) % 8; m.quad('window', [L[j], L[k], U[k], U[j]]); m.tube('steel', L[k], U[k], .09, .09, 6)
    m.tube('steel', (a, b, 29.), (a, b, 29.7), 6.1, 5.8, 8); m.tube('steel', (a, b, 29.7), (a, b, 36.5), .10, .03, 8); [m.tube('steel', (a+dx, b+dy, 29.7), (a+dx, b+dy, 33), .04, .02, 6) for dx, dy in ((2, 1), (-2, 1.5), (1, -2.4))]; [m.tube('steel', q(6.4, 25.5)[k], (*q(6.4, 25.5)[k][:2], 26.6), .03, .03, 6) for k in range(8)]
    for k in range(3): m.tube('tank', (-430+k*17, 520, 0), (-430+k*17, 520, 9), 6.5, 6.5, 32); m.tube('tank', (-430+k*17, 520, 9), (-430+k*17, 520, 9.9), 6.5, .3, 32)
    for a in (-340, -170, 0, 170, 340): m.tube('steel', (a, 428, 0), (a, 428, 22), .28, .14, 10); m.box('steel', a, 428, 22, 3.4, .5, .9)
    r = np.random.default_rng(3)
    for k in range(14): a = r.uniform(-330, 330); m.box(('van', 'vanb', 'vang')[k % 3], a, r.uniform(424, 431), .35, 4.6, 1.95, 1.7, r.uniform(-6, 6)); 
    m.tube('steel', (120, -72, 0), (120, -72, 6), .07, .05, 8); m.tube('sock', (120, -72, 5.8), (122.6, -70.6, 5.35), .42, .20, 14, False)          # wind sock: a light wind from the south-west
    for s in (-1, 1): [m.box('steel', s*(L2+1), b_, 0, .25, .25, .35) for b_ in np.linspace(-H2, H2, 14)]
    m.save('buildings')
def fence():
    m = Model(); P = [(-1900, -190), (-1900, 600), (1900, 600), (1900, -190), (-1900, -190)]
    for (a, b), (c, d) in zip(P, P[1:]):
        n = int(math.hypot(c-a, d-b)/5)
        for k in range(n): x, y = a+(c-a)*k/n, b+(d-b)*k/n; m.tube('steel', (x, y, -.4), (x, y, 2.5), .035, .035, 5, False)
        for z in (.1, .7, 1.3, 1.9, 2.45): m.tube('steel', (a, b, z), (c, d, z), .012, .012, 4, False)
    m.save('fence')
def lights():
    m = Model(); lamp = lambda mat, a, b, z=.32, r=.14: m.tube(mat, (a, b, z-.10), (a, b, z+.10), r, r*.6, 10)
    for a in np.arange(-L2, L2+1, 60.): [lamp('lamp_yellow' if abs(a) > L2-600 else 'lamp_white', a, s*(H2+1.6)) for s in (-1, 1)]
    for s in (-1, 1): [lamp('lamp_green', s*(L2+1), b, .45, .18) for b in np.linspace(-H2, H2, 14)]; [lamp('lamp_white', s*(L2+60*k), b, .5+.25*k, .20) for k in range(1, 10) for b in (np.linspace(-15, 15, 11) if k == 5 else np.linspace(-2, 2, 4))]
    for a in np.arange(-L2, L2+1, 45.): [lamp('lamp_blue', a, 180+s*13.2, .25, .09) for s in (-1, 1)]
    for s in (-1, 1): [m.box('lamp_white' if k < 2 else 'lamp_red', -s*(L2-305), -s*(H2+17+k*9), .5, .3, 1.3, .32) for k in range(4)]          # PAPI, left of the runway for who lands (drawn as if on the glide path)
    m.tube('lamp_red', (40, 446, 36.5), (40, 446, 36.8), .2, .1, 8); m.save('lights')
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); pavement(); buildings(); fence(); lights(); c = [float(W.RW_C[0]), float(W.RW_C[1]), W.RW_Z]
    json.dump([dict(name='Airfield '+n, mesh='/Game/World/airfield/'+n, at=c, tag=t) for n, t in (('pavement', 'Concrete'), ('buildings', None), ('fence', None), ('lights', None))], open(os.path.join(OUT, 'place.json'), 'w'), indent=1)
