"""The top of the closed layer of cloud as a height map that repeats every 6 km: round domes with smaller domes on them, as cumulus grows. Writes game/export/clouds/tops.png. <venv python> game/world/clouds.py"""
import os, sys, numpy as np; from PIL import Image; from scipy.spatial import cKDTree
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'export', 'clouds'); N, L = 4096, 6144.          # pixels, metres: 1.5 m a pixel
def domes(size, seed, jitter=.42):
    """1 in the middle of a dome, 0 in the creases between them; size = mean distance of the domes in metres"""
    n = round(L/size); r = np.random.default_rng(seed); i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); c = np.stack([i.ravel()+.5+(j.ravel() % 2)*.5, j.ravel()+.5], 1)+r.uniform(-jitter, jitter, (n*n, 2)); c = c % n*L/n; k = r.uniform(.72, 1.25, n*n)
    x = (np.arange(N)+.5)*L/N; P = np.stack(np.meshgrid(x, x, indexing='ij'), -1).reshape(-1, 2).astype(np.float32); d, q = cKDTree(c, boxsize=L).query(P, k=3, workers=-1); h = np.maximum(0, 1-(d/(size*.78*k[q]))**2); return np.sqrt(h.max(1)).reshape(N, N).astype(np.float32)
def main():
    os.makedirs(OUT, exist_ok=True); A = [(760, 1, 1.), (330, 2, .52), (150, 3, .27), (66, 4, .13), (29, 5, .06)]; H = np.zeros((N, N), np.float32)
    for s, k, w in A: d = domes(s, k); H += w*d*(.45+.55*np.clip(H/max(H.max(), 1e-6), 0, 1) if H.max() > 0 else 1)                      # small domes grow mostly on the big ones; the hollows stay smooth
    H = (H-H.min())/np.ptp(H); Image.fromarray((H*255+.5).astype(np.uint8)).save(os.path.join(OUT, 'tops.png')); print('CLOUDS done', 'mean', round(float(H.mean()), 3), 'spread', round(float(H.std()), 3))
if __name__ == '__main__': main()
