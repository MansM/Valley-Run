"""Checks what was calculated for Unreal, without Unreal: python game/test/test_world.py (a few seconds). Is everything where it belongs and does it fit together?"""
import json, os, struct, sys, numpy as np
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = os.path.join(G, 'export'); sys.path.insert(0, os.path.join(G, 'world')); import land as W; bad = []
def check(ok, what, value=''): print(f'{"ok  " if ok else "FAIL"}  {what:86} {value}'); ok or bad.append(what)
def box(p):
    """corners of a glb in film axes, per material"""
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); R = {}
    for m in j['meshes']:
        for q in m['primitives']: a = j['accessors'][q['attributes']['POSITION']]; lo, hi = a['min'], a['max']; R[j['materials'][q['material']]['name']] = (np.array([lo[0], -hi[2], lo[1]]), np.array([hi[0], -lo[2], hi[1]]))
    return R
P = json.load(open(os.path.join(E, 'bridge', 'place.json')))[0]; B = {k: (a+P['at'], b+P['at']) for k, (a, b) in box(os.path.join(E, 'bridge', 'bridge.glb')).items()}; x0 = float(W.S.cx(W.S.BY)); a, b = B['Asphalt']; check(abs((a[1]+b[1])/2-W.S.BY) < 5 and a[0] < x0-200 and b[0] > x0+200 and abs(b[2]-W.S.DECK) < 4, 'bridge: the road crosses the valley at y = 2600 m, 112 m up', f'x {a[0]:.0f} to {b[0]:.0f}, y {a[1]:.0f} to {b[1]:.0f}, z {b[2]:.0f}')
Q = {q['name'][7:]: q for q in json.load(open(os.path.join(E, 'tunnels', 'place.json')))}; h = {k: W.height(np.linspace(q['mouth'], q['back'], 30)[:, None]+0*np.arange(9.), 0.*np.arange(30)[:, None]+W.BY+np.linspace(-6.5, 6.5, 9)).max() for k, q in Q.items()}; check(max(h.values()) < W.ROAD-1 and Q['west']['mouth'] < x0-128-6 and Q['east']['mouth'] > x0+128+4, 'tunnels: free of rock inside, and behind the outer pylons', f'ground {W.ROAD-max(h.values()):.1f} m under the road')
A = json.load(open(os.path.join(E, 'airfield', 'place.json')))[0]['at']; pv = box(os.path.join(E, 'airfield', 'pavement.glb'))['asphalt']; x, y = W.place(np.linspace(-W.RW_L/2, W.RW_L/2, 60), np.zeros(60)); h = W.height(x, y); check(h.max() < A[2] and h.min() > A[2]-.6, 'runway lies on the ground, nowhere under it', f'ground {A[2]-h.max():.2f} to {A[2]-h.min():.2f} m below it')
T = np.fromfile(os.path.join(E, 'world', 'trees.bin'), '<f4').reshape(-1, 8); u, v = W.field(T[:, 1], T[:, 2]); check(not ((np.abs(u) < 1700) & (np.abs(v) < 60)).any(), 'no tree on the runway', f'{len(T)} trees'); d = (T[:, 1]-x0)**2+(T[:, 2]-2600)**2 < 1e10
o, s = W.T.locate(T[:, 1].astype(float), T[:, 2].astype(float)); n = np.abs(o-W.T.centre(s))-W.T.halfwidth(s); check((n > 0).all(), 'no tree in the river', f'nearest {n.min():.1f} m from the water'); r = np.random.default_rng(1).choice(len(T), 4000); g = W.height(T[r, 1].astype(float), T[r, 2].astype(float)); check(np.abs(g-T[r, 3]-.12).max() < .05, 'trees stand on the ground', f'at most {100*np.abs(g-T[r, 3]-.12).max():.1f} cm off')
I = json.load(open(os.path.join(E, 'world', 'world.json'))); L = I['land']; H = np.load(os.path.join(E, 'world', 'height.npy'), mmap_mode='r'); r = np.random.default_rng(2); i, k = r.integers(0, L['ny'], 3000), r.integers(0, L['nx'], 3000); z = W.height(L['x0']+i*L['step'], L['y0']+k*L['step']); check(np.abs(H[i, k]-z).max() < .01, 'the land for Unreal is the land of land.py', f'{len(i)} points')
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
S_, N_ = (np.asarray(Image.open(os.path.join(E, 'world', f'height_{q}.png'))) for q in ('south', 'north')); check((S_[:, -1] == N_[:, 0]).all() and S_.shape[1]-1 == L['half'], 'the two pieces of land share their edge', str(S_.shape)+' '+str(N_.shape)); z = L['z_mid']+(S_[::50, ::50].astype(float)-32768)/128*L['z_scale']/100; check(np.abs(z-H[::50, :L['half']+1:50]).max() < .02, '16-bit heights give the land back', f'{100*np.abs(z-H[::50, :L["half"]+1:50]).max():.1f} cm')
for q in I['starts']:
    g = float(W.height(q['x'], q['y'])); check(q['speed'] == 0 or q['z'] > g+25, 'start: '+q['name'], f'{q["z"]-g:.0f} m above the ground')
sys.exit(print('\nAll checks passed.' if not bad else f'\n{len(bad)} checks failed') or bool(bad))
