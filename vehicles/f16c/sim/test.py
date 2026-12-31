"""Checks the aircraft alone (step 1 of docs/plan.md) and draws build/flight/aircraft.png.   python vehicles/f16c/sim/test.py
Version 13 is only read here to compare."""
import os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path[:0] = [HERE, os.path.join(ROOT, 'film'), os.path.join(ROOT, 'film', 'sim')]
import jet, graph; from jet import Jet, DT
OUT = os.path.join(ROOT, 'build', 'flight'); BAD = []
LIMITS = dict(tail=(25, 60), dtail=(5.375, 60), flaperon=(21.5, 80), rudder=(30, 120), lef=(25, 25))          # degrees, degrees a second: NASA TP-1538 p. 34-35
def check(ok, what, value): print(f'{"ok  " if ok else "FAIL"}  {what:66} {value}'); ok or BAD.append(what)
def reversal(start=78., at=1.5):
    """a plain stand-in for the pilot: let go of the g, full stick over, stop on the other side, pull"""
    def f(t, o): e = (start if t < at else -start)-o.bank; return (.78 if abs(e) < 34 else 0.), max(-1, min(1, (e-.17*o.p)/45)), 0., .95
    return f
def rough(seed):
    r = np.random.default_rng(seed); P = r.choice([-1, -.5, 0, .5, 1], (400, 3)); H = r.random(400)
    return lambda t, o: (*P[int(t/.7)][:2], P[int(t/.7)][2]*(int(t) % 5 == 0), H[int(t/3)])
def main():
    t0 = time.time(); level = Jet(250.).fly(20, lambda t, o: (0, 0, 0, None)); pull = Jet(250.).fly(4, lambda t, o: (1. if t > .5 else 0, 0, 0, 1.)); over = Jet(250.).fly(5, reversal()); roll = Jet(250.).fly(4, lambda t, o: (0, 1. if .5 < t < 2.5 else 0, 0, .8)); slam = Jet(250.); slam.S.power = 5; slam = slam.fly(10, lambda t, o: (0, 0, 0, 0. if t < 1 else 1.))
    wild = [Jet(v, z=z).fly(20, rough(i)) for i, (v, z) in enumerate([(v, z) for z in (100., 1500., 3000.) for v in (200., 230., 250., 270., 300.)]*6)]; film = [{k: a[(r['speed'] >= 200) & (r['speed'] <= 300)] for k, a in r.items()} for r in wild]
    check(np.ptp(level['speed']) < .5 and np.ptp(level['z']) < .5, 'level flight at 250 m/s, 20 s with steady controls: drift', f"{np.ptp(level['speed']):.3f} m/s, {np.ptp(level['z']):.3f} m")
    every = [level, pull, over, roll, slam, *wild]
    for k, (top, rate) in LIMITS.items():
        a = max(np.abs(r[k]).max() for r in every); v = max(np.abs(np.diff(r[k])).max()/DT for r in every); check(a <= top+1e-6 and v <= rate*1.0001, f'{k}: at most {top:g} degrees and {rate} degrees a second', f'{a:.1f} deg, {v:.0f} deg/s')
    big = lambda rs, k: max(np.abs(r[k]).max(initial=0) for r in rs); up = lambda rs, k: max(r[k].max(initial=0) for r in rs); plan = every[:5]
    check(up(plan, 'g') <= 9.01, 'planned moves: at most 9 g', f"{up(plan, 'g'):.2f} g"); check(up(plan, 'alpha') <= 25, 'planned moves: angle of attack at most 25 degrees', f"{up(plan, 'alpha'):.1f} deg"); check(big(plan, 'p') <= 308, 'planned moves: at most 308 degrees a second of roll', f"{big(plan, 'p'):.0f} deg/s")
    mins = sum(len(r['g']) for r in film)*DT/60; over308 = 100*np.mean(np.concatenate([np.abs(r['p']) > 308 for r in film])); print(f'      wild: full stick, pedal and throttle at random, {mins:.0f} minutes between 200 and 300 m/s')
    check(up(film, 'g') <= 9.01, 'wild: at most 9 g', f"{up(film, 'g'):.2f} g"); check(up(film, 'alpha') <= 25, 'wild: angle of attack at most 25 degrees', f"{up(film, 'alpha'):.1f} deg"); check(big(film, 'p') <= 330 and over308 < .5, 'wild: roll over 308 only for moments (< 0.5 % of the time, at most 330)', f"{big(film, 'p'):.0f} deg/s, {over308:.2f} % of the time")
    slow = [r for r in wild if big([r], 'alpha') > 30 or big([r], 'beta') > 30]; check(not slow, 'wild, all speeds: never out of control (30 degrees)', f"{len(slow)} of {len(wild)} runs, down to {min(r['speed'].min() for r in wild):.0f} m/s")
    check(all(np.isfinite(r[k]).all() for r in every for k in r), 'no broken numbers anywhere', '')
    fine = Jet(250.).fly(5, reversal(), dt=DT/2); d = max(abs(fine[k][-1]-over[k][-1]) for k in 'xyz'); check(d < .5, 'half the time step gives the same flight: difference after 5 s', f'{d:.3f} m')
    a, b = over['time'], over['bank']; k = a > 1.5; ta, tb = a[k & (b < 75)][0], a[k & (b < -75)][0]; check(tb-ta <= .9, 'reversal from 75 to -75 degrees in at most 0.9 s', f'{tb-ta:.2f} s')
    tg = pull['time'][np.argmax(pull['g'] > 8.1)]-.5; print(f"      hard pull: 90 % of 9 g after {tg:.2f} s, {pull['alpha'].max():.1f} degrees of angle of attack, speed falls from 250 to {pull['speed'][-1]:.0f} m/s in {4-.5:g} s with full afterburner")
    print(f'      {time.time()-t0:.1f} s of calculating')
    # ---- beside version 13
    import version13 as F; T = F.TAB; s = F._s; q = (s > 1700) & (s < 2700); t, bk = T['t'][q], T['bank'][q]; m = t[np.argmax(bk < 0)]; mn = a[np.argmax(k & (b < 0))]; c = lambda key, w=(-.8, 1.4): ((lambda j: (t[j]-m, T[key][q][j]))((t-m > w[0]) & (t-m < w[1]))); n = (a-mn > -.8) & (a-mn < 1.4); N = lambda key: (a[n]-mn, over[key][n]); NW, OD = graph.NEW, graph.OLD
    two = lambda new, old: [('new aircraft', *N(new), NW), ('version 13', *c(old), OD)]; pt = pull['time']-.5; e = pt > -.4; lt = level['time']; st = slam['time']-1
    P = [dict(title='Reversal: bank', unit='degrees, + right wing down', lines=two('bank', 'bank'), y=(-100, 100)), dict(title='Hard pull: load', unit='g', lines=[('asked for', pt[e], pull['g_command'][e], graph.THIRD), ('flown', pt[e], pull['g'][e], NW)], y=(0, 10), limits=[(9, 'limit 9')]), dict(title='Level: change of speed', unit='m/s, steady controls', lines=[('', lt, level['speed']-level['speed'][0], NW)], y=(-1, 1)),
         dict(title='Reversal: roll rate', unit='degrees a second', lines=two('p', 'p'), y=(-350, 150), limits=[(-308, 'limit 308')]), dict(title='Hard pull: angle of attack', unit='degrees', lines=[('', pt[e], pull['alpha'][e], NW)], y=(0, 30), limits=[(25, 'limit 25')]), dict(title='Level: change of height', unit='metres, steady controls', lines=[('', lt, level['z']-level['z'][0], NW)], y=(-1, 1)),
         dict(title='Reversal: flaperons', unit='degrees, + rolls right', lines=two('flaperon', 'da'), y=(-25, 25), limits=[(21.5, 'stop 21.5'), (-21.5, '')]), dict(title='Hard pull: tailplanes', unit='degrees, − lifts the nose', lines=[('', pt[e], pull['tail'][e], NW)], y=(-20, 10)), dict(title='Throttle from idle to full', unit='percent', lines=[('engine power', st, slam['power'], NW), ('nozzle opening (estimate)', st, slam['nozzle']*100, graph.THIRD)], y=(0, 105))]
    print('graphs:', graph.sheet(os.path.join(OUT, 'aircraft.png'), 'The aircraft alone, at 250 m/s', 'Calculated by vehicles/f16c/sim/jet.c', P)); print('\nAll checks passed.' if not BAD else f'\n{len(BAD)} checks failed: '+'; '.join(BAD)); return bool(BAD)
if __name__ == '__main__': sys.exit(main())
