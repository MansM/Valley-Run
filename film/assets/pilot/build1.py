import time, pickle, sys; from gear import *; import parts, head, neck
t0 = time.time(); S = np.load(CA+'suit.npz'); v, F, v0, r, U, W = (S[k] for k in ('v', 'F', 'v0', 'r', 'U', 'W')); pat = Pattern(v, F, r, U, W); pat2 = Pattern(v, F, r, U, W, 60)
def step(n, f, *a):
    t = time.time(); x = f(*a); print(n, round(time.time()-t, 1), flush=True); return x
step('lpu', build_lpu); step('collar', neck.build_collar); step('harness', build_harness); step('zip', neck.build_zip); step('patches', build_patches, pat, pat2); step('pouches', build_pouches)
d = head.patch_dir(-1); e = head.hose_path(); step('hose', build_hose, e); step('hvi', build_hvi)
if '-g' not in sys.argv:
    g = step('gsuit', build_gsuit); np.savez(CA+'gsuit.npz', v0=g[0], v=g[1], F=g[2], r=g[3])
g = np.load(CA+'gsuit.npz'); step('lower', build_lower, g['v0'], g['v'], g['F'], g['r']); step('boots', build_boots); step('neck', neck.build_neck); step('shirt', neck.build_shirt); step('chin', neck.build_chin); pickle.dump(PARTS, open(CA+'gear.pkl', 'wb')); print(sum(len(p['F'])*(p['F'].shape[1]-2) for p in PARTS), time.time()-t0)
