"""The calculated cloud (calc.py) as pictures for the game: game/export/f16c/vapour/cloud.png, 64 x 128 x 32 places over half the jet (left and right are alike) in 32 tiles, its four channels are the condensed water at 4, 5.5, 7 and 9 g (root of water / TOP); noise.png, 64 x 64 x 64, four soft random fields that repeat after 16 steps. Unreal makes 3D textures of them (ue_import.py), M_Vapour looks through them.
  python vehicles/f16c/vapour/for_game.py          (1 s; also prints the table of the trails for Vapour in VRJet.cpp)"""
import os, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); OUT = os.path.join(R, 'game', 'export', 'f16c', 'vapour'); TOP = 3.2; LOADS = (4., 5.5, 7., 9.); N = (64, 128, 32)
def at(A, axes, pts):          # value between the places of a grid
    i = [np.clip(np.interp(p, a, np.arange(len(a))), 0, len(a)-1.001) for a, p in zip(axes, pts)]; k = [q.astype(int) for q in i]; f = [q-j for q, j in zip(i, k)]; o = 0
    for c in np.ndindex(2, 2, 2): o = o+np.prod(np.meshgrid(*[(g if b else 1-g) for g, b in zip(f, c)], indexing='ij'), axis=0)*A[np.ix_(*[j+b for j, b in zip(k, c)])]
    return o
def tiles(V, across):          # places x, y, z, channel -> one picture: z runs over the tiles, x to the right, y down
    x, y, z, c = V.shape; P = np.zeros((y*(z//across), x*across, c), np.uint8)
    for k in range(z): P[k//across*y:(k//across+1)*y, k % across*x:(k % across+1)*x] = V[:, :, k].transpose(1, 0, 2)
    return Image.fromarray(P, 'RGBA')
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); d = np.load(os.path.join(R, 'build', 'vapour', 'grid.npz')); ax = d['X'], d['Y'], d['Z']; p = [np.linspace(a[0], a[-1], n) for a, n in zip(ax, N)]; C = []
    for g in LOADS: j = min(int(np.searchsorted(d['g'], g, 'right'))-1, len(d['g'])-2); f = (g-d['g'][j])/(d['g'][j+1]-d['g'][j]); C.append(at(d['W'][j]*(1-f)+d['W'][j+1]*f, ax, p))
    tiles((np.sqrt(np.clip(np.stack(C, -1)/TOP, 0, 1))*255+.5).astype(np.uint8), 8).save(os.path.join(OUT, 'cloud.png')); print('box', [(round(float(a[0]), 2), round(float(a[-1]), 2)) for a in ax], 'damp', float(d['RH']))
    L = np.random.default_rng(4).normal(0, 1, (4, 16, 16, 16)); t = np.arange(64)/4; i = t.astype(int); f = t-i; f = f*f*(3-2*f); V = L
    for a in (1, 2, 3): s = [1]*4; s[a] = 64; g = f.reshape(s); V = np.take(V, i, a)*(1-g)+np.take(V, (i+1) % 16, a)*g
    tiles((np.clip(.5+V/8, 0, 1)*255+.5).astype(np.uint8).transpose(1, 2, 3, 0), 8).save(os.path.join(OUT, 'noise.png'))
    s = open(os.path.join(HERE, 'calc.py'), encoding='utf-8').read(); ns = {'np': np}; exec(s[s.index('def trail('):s.index('LOADS=')], ns); G0 = d['tip'][0]/d['g'][0]
    for name in ('thick', 'wide'):
        print(name, end=': ')
        for g in (3, 4, 5, 6, 7, 9):
            o = []
            for m in (2, 5, 10, 20, 30, 45, 70, 100): r, w = ns['trail'](.85*G0*g, m, 247., 288., 93500., float(d['RH'])); w = w*.9; o.append(2*np.trapezoid(w, r) if name == 'thick' else np.sqrt(2*np.trapezoid(w*r*r, r)/max(1e-9, np.trapezoid(w, r))))
            print('{'+', '.join('%.2f' % q for q in o)+'}', end=', ')
        print()
