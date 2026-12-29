"""Cobble patches: real stones dropped by Blender's rigid body solver (at 10x scale, for a stable contact margin), read back and merged into one mesh each."""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys, os, numpy as np, bpy, time, math; sys.path[:0] = [ROOT_+'/assets/rocks']; import textures as X, shapes as Q; from stones import dec; from mathutils import Matrix; from scipy.spatial import cKDTree
H = Q.HERE
def run(name, seed, coarse):
    t0 = time.time(); r = np.random.default_rng(seed); s = X.Tile(6., seed, 768); s.H = (.03*s.noise(4, 3, seed=2)).ravel().astype(np.float32); base = s.H.reshape(768, 768).copy(); g = (np.arange(768)+.5)*s.cm-3; gx, gy = np.meshgrid(g, g); an = np.arctan2(gy, gx); rr = np.hypot(gx*(.86+.1*coarse), gy*(1.08-.08*coarse)); P3 = np.stack([np.cos(an).ravel()*1.3, np.sin(an).ravel()*1.3, 0*an.ravel()+seed], 1); edge = 1.80+.95*Q.fbm(P3, 1., 4, .6, seed=seed).reshape(768, 768)
    ins = edge-rr; srt = Q.ss(-.18, .18, s.noise(5, 3, seed=9)); m1 = (Q.ss(-.05, .55, ins)*(1-.75*srt)); m2 = Q.ss(-.22, .45, ins)*(1-.45*srt); m3 = Q.ss(-.42, .35, ins); big = lambda n, lo, hi, e: np.sort(np.clip(lo*(1-r.random(n))**(-1/e), lo, hi))[::-1]; K = list(range(12))
    for q in (m1, m2, m3): q[rr > 2.55] = 0; q[(q > 0) & (q < .01)] = 0
    fix = lambda m: np.where(m <= 0, -1, m).ravel(); nb, nm, ns = [(46, 230, 590), (70, 260, 540), (30, 210, 640)][coarse]
    s.drop(K, big(nb, .078, .150, 2.2), fix(m1), .18, .0, 90, 40, .90); s.drop(K, big(nm, .038, .078, 1.7), fix(m2), .3, .0, 50, 30, .95); s.drop(K, big(ns, .0155, .038, 1.6), fix(m3), .4, .0, 30, 20); A = {k: np.concatenate([d[k] for d in s.stones]) for k in s.stones[0]}; n = len(A['x']); A['x'] = A['x']-3; A['y'] = A['y']-3; L = X.lib()
    # ---- rigid bodies
    SC = 10.; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.substeps_per_frame = 7; w.solver_iterations = 14; sc.gravity = (0, 0, -40.); sc.frame_start = 1; sc.frame_end = 90; w.point_cache.frame_end = 90; col = bpy.data.collections.new('rb'); sc.collection.children.link(col); w.collection = col
    st = 8; bz = base[::st, ::st]; m = len(bz); gv = np.stack([gx[::st, ::st], gy[::st, ::st], bz], 2).reshape(-1, 3)*SC; I = np.arange(m*m).reshape(m, m); gf = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], 2).reshape(-1, 4); me = bpy.data.meshes.new('g'); me.from_pydata(gv.tolist(), [], gf.tolist()); go = bpy.data.objects.new('g', me); col.objects.link(go); go.rigid_body.type = 'PASSIVE'; go.rigid_body.collision_shape = 'MESH'; go.rigid_body.friction = .85; go.rigid_body.use_margin = True; go.rigid_body.collision_margin = .01; obs = []
    for i in range(n):
        k = A['k'][i]; v = L[f'v{k}_4']*A['sc'][i]*SC; me = bpy.data.meshes.new('s'); me.from_pydata(v.tolist(), [], L[f't{k}_4'].tolist()); o = bpy.data.objects.new('s', me); M = np.eye(4); M[:3, :3] = A['R'][i]; M[:3, 3] = np.array([A['x'][i], A['y'][i], A['z'][i]+.004+.02*(i/n)])*SC; o.matrix_world = Matrix(M.tolist()); col.objects.link(o); b = o.rigid_body; b.type = 'ACTIVE'; b.collision_shape = 'CONVEX_HULL'; b.mass = float(np.prod(A['sc'][i])*SC**3*4.2*2.7); b.friction = .75; b.restitution = .02; b.use_margin = True; b.collision_margin = .008; b.linear_damping = .10; b.angular_damping = .25; obs.append(o)
    print(name, n, 'stones, bodies made', round(time.time()-t0, 1), flush=True)
    for f in range(1, 91):
        sc.gravity = (0, 16.*max(0, 1-f/30)*math.sin(f*.9), -40.) if f < 30 else (0, 0, -40.); sc.frame_set(f)                              # a few shakes along the flow, then rest: stones lean on each other
        if f in (5, 70, 90): P = np.array([o.matrix_world.translation[:] for o in obs]); print(' frame', f, 'moved', 0 if f == 5 else np.abs(P-P0).max().round(3), round(time.time()-t0, 1), flush=True); P0 = P
    Ms = [np.array(o.matrix_world) for o in obs]; P = P/SC; ok = (np.abs(P[:, 0]) < 2.9) & (np.abs(P[:, 1]) < 2.9) & (P[:, 2] > -.2); print(' kept', ok.sum(), 'z', P[:, 2].min().round(3), P[:, 2].max().round(3)); rad = A['rad']; order = np.argsort(-rad)
    # ---- merge: detail by size
    for lvl in ('', '_lo'):
        V = []; T = []; ST = []; HO = []; NR = []; c = 0
        for q, i in enumerate(order):
            if not ok[i]: continue
            k = A['k'][i]; R = Ms[i][:3, :3]; R = R/np.linalg.norm(R, axis=0)
            if lvl: 
                if rad[i] < .034: continue
                v, t = LO(k) if rad[i] < .075 else (L[f'v{k}_4'], L[f't{k}_4']); nr = None; cv = np.zeros(len(v))
            else: l = 1 if rad[i] > .092 else 2 if rad[i] > .040 else 3; v, t, cv = L[f'v{k}_{l}'], L[f't{k}_{l}'], L[f'c{k}_{l}']
            V.append((v*A['sc'][i])@R.T+P[i]); T.append(t+c); c += len(v); ST.append(np.full(len(v), np.float32((i*.61803) % 1))); HO.append(np.clip(.5-cv/.03, 0, 1))
        V, T, ST, HO = (np.concatenate(q) for q in (V, T, ST, HO)); print(' ', name+lvl, len(T), 'tris'); out[name+lvl] = dict(v=V.astype(np.float32), t=T.astype(np.int32), stone=ST.astype(np.float32), hollow=HO.astype(np.float32))
        # ---- bed sheet: fills between the stones, dives under the ground along the ragged outline
        m = 72 if not lvl else 20; g2 = np.linspace(-2.6, 2.6, m); a, b = np.meshgrid(g2, g2); from scipy.ndimage import map_coordinates as mc; ij = [(b.ravel()+3)/s.cm-.5, (a.ravel()+3)/s.cm-.5]; f = lambda A_: mc(A_, ij, order=1, mode='nearest'); e = f(ins); z = f(base)+.020*Q.ss(-.1, .5, e)+.008*Q.fbm(np.c_[a.ravel(), b.ravel(), 0*a.ravel()], 3., 3, seed=4)-.14*Q.ss(-.18, -.52, e); I = np.arange(m*m).reshape(m, m); q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], 2).reshape(-1, 4); q = q[(e[q] > -.60).any(1)]; u, inv = np.unique(q, return_inverse=True); q = inv.reshape(-1, 4)
        out[name+lvl].update(sv=np.c_[a.ravel(), b.ravel(), z][u].astype(np.float32), sq=q.astype(np.int32), sand=(Q.ss(-.05, .55, e)*(.45+.55*f(srt)))[u].astype(np.float32)); print('   bed', len(q)*2, 'tris')
_lo = {}
def LO(k):
    if k not in _lo: _lo[k] = dec(X.lib()[f'v{k}_4'], X.lib()[f't{k}_4'], 14)
    return _lo[k]
if __name__ == '__main__':
    out = {}
    for nm, sd, c in (('Cobble_Patch_a', 101, 0), ('Cobble_Patch_b', 202, 1), ('Cobble_Patch_c', 303, 2)): run(nm, sd, c)
    np.savez(H+'/cache/patches.npz', **{f'{k}|{a}': b for k, d in out.items() for a, b in d.items()})
