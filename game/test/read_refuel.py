"""Checks what refuel.txt wrote: python game/test/read_refuel.py. Does every part happen, does the nozzle stay in the receptacle, does the jet stay well inside the limits of the boom?"""
import csv, os, sys, numpy as np
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'Test', sys.argv[1] if len(sys.argv) > 1 else 'refuel'); r = list(csv.DictReader(open(os.path.join(D, 'log.csv')))); a = {k: np.array([float(q[k]) for q in r]) for k in r[0]}; BAD = []; t = a['t']
def check(ok, what, value=''): print(f'{"ok  " if ok else "FAIL"}  {what:52} {value}'); ok or BAD.append(what)
V, B = a['visit'], a['boom']; first = lambda q: round(float(t[q][0]), 1) if q.any() else None; W = {n: first(V == k) for k, n in enumerate(('none', 'join', 'before contact', 'moves in', 'holds', 'back', 'away')) if k}; check(all(v is not None for k, v in W.items() if k != 'join'), 'every part of the visit', W)
check(a['crashed'].max() == 0, 'nothing touches'); h = B == 3; check(h.any(), 'hooked up', f'{h.sum()/60:.1f} s, {first(B == 2)} s: reaches, {first(h)} s: locked')
if h.any():
    check(a['gap'][h].max() < .05, 'nozzle in the receptacle', f'greatest gap {a["gap"][h].max()*1000:.1f} mm'); check(a['down'][h].min() > 25 and a['down'][h].max() < 37 and np.abs(a['side'][h]).max() < 5 and a['out'][h].min() > 2.4 and a['out'][h].max() < 5., 'well inside the limits of the boom', f'down {a["down"][h].min():.1f} to {a["down"][h].max():.1f}, side {np.abs(a["side"][h]).max():.1f} degrees, out {a["out"][h].min():.2f} to {a["out"][h].max():.2f} m')
    check(np.abs(a['bank'][h]).max() < 5, 'quiet', f'bank {np.abs(a["bank"][h]).max():.1f} degrees'); f = a['fuel'][h]; check(f[-1] > f[0], 'takes fuel', f'{f[0]:.0f} to {f[-1]:.0f} lb')
sys.exit(print('\nAll checks passed.' if not BAD else f'\n{len(BAD)} checks failed') or bool(BAD))
