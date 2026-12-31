"""Reads what tanker_round.txt and tanker_hit.txt wrote (game.py test ...) and checks the KC-135R's course and collision. python game/test/read_tanker.py"""
import csv, math, os, sys, numpy as np
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'Test'); BAD = []
def read(n): r = list(csv.DictReader(open(os.path.join(D, n, 'log.csv')))); return {k: np.array([float(q[k]) for q in r]) for k in r[0]}
def check(ok, what, value=''): print(f'{"ok  " if ok else "FAIL"}  {what:62} {value}'); ok or BAD.append(what)
a = read('tanker_round'); t, x, y, z, h, b = (a[k] for k in ('t', 'tank_x', 'tank_y', 'tank_z', 'tank_heading', 'tank_bank')); v = np.hypot(np.gradient(x, t), np.gradient(y, t))[2:-2]
check(abs(v-198).max() < 1, 'speed stays the same', f'{v.min():.1f} to {v.max():.1f} m/s'); check(np.ptp(z) < .01, 'height stays the same', f'{(z[0]+609.6)*3.28084:.0f} ft'); check(b.max() < 25.1 and b.min() > -12.1, 'bank', f'{b.min():.1f} to {b.max():.1f} degrees'); r = np.abs(np.gradient(b, t))[2:-2].max(); check(r < 3.1, 'rolls gently', f'{r:.1f} degrees a second')
back = np.where((t > 120) & (y > -9000) & (y < -8800) & (np.abs(x) < 2000))[0]; check(len(back) > 0, 'comes round again', f'after {t[back[0]]-t[np.argmax(y > -9000)]:.0f} s' if len(back) else ''); k = len(back) > 0 and abs(x[back]).max(); check(len(back) > 0 and k < 60, 'and is on its line again', f'{k:.0f} m beside it'); print('      the oval:', f'x {x.min():.0f} to {x.max():.0f} m, y {y.min():.0f} to {y.max():.0f} m')
c = read('tanker_hit'); u, w = c['t'] < 4, c['t'] >= 4.1; check(c['crashed'][u].max() == 1, 'flying into it is a crash', f'after {c["t"][u][np.argmax(c["crashed"][u])]:.2f} s'); g = np.hypot(c['x']-c['tank_x'], c['y']-c['tank_y'])[w].min(); check(c['crashed'][w].max() == 0 and g < 15, 'passing 16 m lower is not', f'middle to middle {g:.0f} m sideways')
sys.exit(print('\nAll checks passed.' if not BAD else f'\n{len(BAD)} checks failed') or bool(BAD))
