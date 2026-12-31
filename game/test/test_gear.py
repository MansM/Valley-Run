"""Checks the aircraft with landing gear, flaps, speed brakes, tyres and high speed (what the game adds to the film's aircraft).   python game/test/test_gear.py
A simple automatic pilot taxis, takes off, flies a circuit speed test, lands and brakes. Real values are published ones or, where marked, common knowledge about the F-16 without an official text at hand."""
import os, sys, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gear import *
from concurrent.futures import ProcessPoolExecutor
clip = lambda x, a=-1., b=1.: max(a, min(b, x)); level = lambda s, bank=0.: clip(.025*(bank-s.O.bank)-.012*s.O.p); true = lambda s: math.sqrt(sum(v*v for v in s.S.vel))
def stand(): p = Plane().park(); r = p.fly(8, lambda t, s: (s.G.toe.__setitem__(slice(0, 2), (1., 1.)) or 0, 0, 0, 0)); W = p.P.mass*9.80665; return dict(weight=(r['load_n']+r['load_l']+r['load_r'])[-1]/W, nose=r['load_n'][-1]/W, pitch=r['pitch'][-1], z=r['z'][-1], creep=math.hypot(r['x'][-1]-r['x'][-60], r['y'][-1]-r['y'][-60]), brake_mil=None)
def runup():
    p = Plane().park(); p.G.toe[:] = (1, 1); r = p.fly(8, lambda t, s: (0, 0, 0, .77)); return r['y'][-1]
def takeoff(th, vr=140, slope=0., gust=0.):
    p = Plane().park()
    def f(t, s):
        if s.S.pos[2] > 12 and s.G.down[0]+s.G.down[1]+s.G.down[2] == 0 or t > 40: return None
        if s.S.pos[2] > 12: s.G.lever = 0
        return (0 if s.S.vel[0]*KT < vr else clip((11-s.O.pitch)*.25-.10*s.O.q), level(s), 0, th)
    r = p.fly(60, f); i = int(np.argmax((r['wow'] == 0) & (r['t'] > 2))); j = int(np.argmax(r['pitch'] > 2)); return dict(run=r['y'][i], up=r['speed'][i]*KT, rot=r['speed'][j]*KT, t=r['t'][i], top=r['pitch'][:i+1].max(), side=abs(r['x'][i]), end=max(p.G.down), z=r['z'][-1], fast=r['speed'][-1]*KT)
def landing(brake=1., grip=1., off=0.):
    """from 3 km out, 3 degrees down, 11 degrees of angle of attack, flare, hold the nose up, brake below 120 knots"""
    p = Plane().air(82., 3000*math.tan(math.radians(3))+2, gear=True); p.S.pos[0] = off; p.S.pos[1] = -3000.; p.G.grip = grip; p.G.brake_lever = 1.; M = dict(I=0., down=None)
    def f(t, s):
        o = s.O; h = s.S.pos[2]-1.85; v = true(s); R = rot(s.S.quat); nose = math.degrees(math.atan2(-R[0, 1], R[1, 1])); x = s.S.pos[0]; turn = lambda k: clip(.12*(nose-clip(k*x, -6, 6))+.05*s.O.r)            # nose: degrees left of the runway
        if s.G.wow and M['down'] is None: M['down'] = (t, s.S.pos[1], v, o.pitch, max(s.G.sink))
        if M['down']:
            if v < .6: return None
            slow = v*KT < 120; M['nose'] = max(-2., M.get('nose', o.pitch)-3.5/60) if slow else o.pitch; s.G.toe[:] = (brake, brake) if slow and M['nose'] < 0 else (0, 0); return (clip((min(12., M['down'][3]+max(0., 145-v*KT)*.12)-o.pitch)*.2-.1*o.q) if not slow else clip((M['nose']-o.pitch)*.2-.1*(o.q+3.5)) if M['nose'] > -2 else 0., level(s), turn(.25), 0.)
        flare = h < 15; path = -3. if not flare else -math.degrees(math.atan((.8+h*.22)/v)); want = clip(-.10*x-.6*(-o.heading)*1., -15, 15) if not flare else 0.          # bank towards the line, in the flare wings level
        M['I'] = clip(M['I']+(o.alpha-11.)*.0012, -.25, .35); th = clip(.22+M['I']+.06*(o.alpha-11), 0, .77) if not flare else max(0., .20*(h/15)); return (clip((path-o.climb)*.16-.02*o.q), level(s, want), 0., th)
    r = p.fly(110, f); return dict(down=M['down'], stop=r['y'][-1]-(M['down'][1] if M['down'] else 0), side=abs(r['x'][r['wow'] > 0]).max(initial=0), end=true(p), alpha=r['alpha'][(r['t'] > 8) & (r['z'] > 30)].mean(), v=r['speed'][(r['t'] > 8) & (r['z'] > 30)].mean()*KT, bounce=int((np.diff(r['wow']) < 0).sum()), g=r['g'].max(), top=r['pitch'][r['wow'] > 0].max(initial=0), stroke=max(r['stroke_l'].max(), r['stroke_r'].max()))
def drop(vz):
    p = Plane().air(80., 2.35, gear=True); p.S.vel[2] += vz; r = p.fly(6, lambda t, s: (0, level(s), 0, 0)); return dict(stroke=r['stroke_l'].max(), g=r['g'].max(), bounce=r['z'][60:].max(), sink=max(p.G.sink))
def taxi():
    p = Plane().park(); r = p.fly(40, lambda t, s: (s.G.toe.__setitem__(slice(0, 2), (clip(.5*(true(s)-3), 0, 1),)*2) or 0, 0, 1. if t > 6 else 0., .1*clip(3-true(s), 0, 1))); k = r['t'] > 25; R = np.ptp(r['x'][k])/2; return dict(radius=R, bank=np.abs(r['bank']).max(), v=np.hypot(np.diff(r['x'][k]), np.diff(r['y'][k])).mean()*60)
def top(z, th=1.):
    p = Plane().air(300., z); r = p.fly(90, lambda t, s: (clip(-.02*s.O.vz-.004*(s.S.pos[2]-z)), level(s), 0, th)); return dict(mach=r['mach'].max(), kt=r['speed'].max()*KT, drift=abs(r['z'][-1]-z))
def moving():
    """gear and flaps out and in while flying: how much does it disturb him who does nothing"""
    p = Plane().air(130., 500.); th = p.throttle; r = p.fly(40, lambda t, s: (setattr(s.G, 'lever', 1. if 4 < t < 22 else 0.) or 0, 0, 0, th+.10*(s.G.down[1]))); return dict(pitch=np.ptp(r['pitch'][r['t'] < 22]), g=np.ptp(r['g']), t_down=r['t'][np.argmax(r['down_r'] >= 1)]-4, droop=r['droop'].max(), after=abs(r['pitch'][-1]))
def rough(seed):
    r = np.random.default_rng(seed); P = r.choice([-1, -.5, 0, .5, 1], (400, 3)); H = r.random(400); v = (80, 110, 150, 200, 260, 330)[seed % 6]; p = Plane(lambda x, y: (-1e5, 0., 0.)).air(v, 2500., gear=v < 140)
    def f(t, s): s.G.lever = float(v < 140 or (int(t/9) % 2 == 1 and true(s) < 160)); s.G.brake_lever = float(int(t/5) % 3 == 0); q = P[int(t/.7)]; return (*q[:2], q[2]*(int(t) % 5 == 0), H[int(t/3)])
    a = p.fly(25, f); return dict(alpha=np.abs(a['alpha']).max(), g=a['g'].max(), low=a['g'].min(), ok=all(np.isfinite(x).all() for x in a.values()), p=np.abs(a['p']).max(), mach=a['mach'].max())
JOBS = [(stand, ()), (runup, ()), (takeoff, (1.,)), (takeoff, (.77,)), (landing, ()), (landing, (1., 1., 25.)), (landing, (1., .5)), (drop, (1.5,)), (drop, (3.,)), (taxi, ()), (top, (0.,)), (top, (9000.,)), (top, (0., .77)), (moving, ())]+[(rough, (i,)) for i in range(36)]
def go(j): return j[0](*j[1])
def main():
    t0 = time.time(); bad = []
    with ProcessPoolExecutor(max(2, min(8, (os.cpu_count() or 4)//2))) as ex: R = list(ex.map(go, JOBS))
    st, ru, ab, mil, la, lo, gr, d1, d3, tx, m0, m9, mm, mv = R[:14]; wild = R[14:]
    def check(ok, what, value): print(f'{"ok  " if ok else "FAIL"}  {what:88} {value}'); ok or bad.append(what)
    check(abs(st['weight']-1) < .01 and abs(st['z']-1.85) < .03, 'stands still on its wheels at the published height (fin tip 5.09 m)', f"{100*st['weight']:.1f} % of the weight, {100*st['nose']:.0f} % on the nose, {st['z']:.3f} m (1.85)")
    check(st['creep'] < .02 and ru < 60, 'brakes hold it at idle; at full power without afterburner it starts to slide', f"{100*st['creep']:.1f} cm in 1 s; {ru:.0f} m in 8 s")
    check(350 < ab['run'] < 600 and 145 < ab['up'] < 175, 'take-off with afterburner', f"{ab['run']:.0f} m, nose up from {ab['rot']:.0f} kt, off at {ab['up']:.0f} kt after {ab['t']:.0f} s"); check(600 < mil['run'] < 1000 and mil['up'] < 175, 'take-off without afterburner', f"{mil['run']:.0f} m, nose up from {mil['rot']:.0f} kt, off at {mil['up']:.0f} kt")
    check(max(ab['top'], mil['top']) < 14 and max(ab['side'], mil['side']) < 1, 'take-off: the tail stays off the runway (14.8 degrees), and it runs straight', f"{max(ab['top'], mil['top']):.1f} degrees, {max(ab['side'], mil['side']):.2f} m beside the line"); check(ab['end'] == 0 and ab['fast'] < 300, 'gear is up and locked before 300 knots, the most allowed with the gear out', f"{ab['fast']:.0f} kt, {ab['z']:.0f} m high")
    check(150 < la['v'] < 170 and abs(la['alpha']-11) < 1.5, 'approach at 11 degrees of angle of attack', f"{la['v']:.0f} kt, {la['alpha']:.1f} degrees")
    for r, nm in ((la, 'landing'), (lo, 'landing after an approach 25 m beside the line'), (gr, 'landing on a wet or soft surface')):
        check(r['down'] and r['down'][4] < 2.5 and r['top'] < 14.8 and r['stroke'] < .33, nm+': touches down softly, no tail strike', f"{r['down'][4]:.1f} m/s, {r['down'][2]*KT:.0f} kt, {r['top']:.1f} degrees, strut {100*r['stroke']:.0f} cm, {r['bounce']} bounces" if r['down'] else 'never landed')
        check(r['end'] < 1 and r['side'] < 22 and r['stop'] < (1800 if r is not gr else 2600), nm+': stops on the runway (45 m wide)', f"{r['stop']:.0f} m, at most {r['side']:.1f} m beside the line")
    check(d1['stroke'] < .33 and d3['stroke'] < .42 and d3['g'] < 5, 'dropped on the runway at 1.5 and 3 m/s: struts and load', f"{100*d1['stroke']:.0f} and {100*d3['stroke']:.0f} cm, {d1['g']:.1f} and {d3['g']:.1f} g")
    check(4 < tx['radius'] < 14 and tx['bank'] < 6, 'taxi: tight circle with the nose wheel', f"radius {tx['radius']:.1f} m at {tx['v']:.0f} m/s, leans {tx['bank']:.1f} degrees")
    check(1.1 < m0['mach'] < 1.3, 'fastest at sea level (published: about Mach 1.2)', f"Mach {m0['mach']:.2f}, {m0['kt']:.0f} kt"); check(1.4 < m9['mach'] < 2.1, 'fastest at 9,000 m (published: Mach 2 class)', f"Mach {m9['mach']:.2f}"); check(.85 < mm['mach'] < 1.02, 'without afterburner at sea level it stays below the speed of sound', f"Mach {mm['mach']:.2f}"); check(max(m0['drift'], m9['drift'], mm['drift']) < 60, 'stays level through the speed of sound', f"{max(m0['drift'], m9['drift'], mm['drift']):.0f} m")
    check(mv['pitch'] < 8 and mv['g'] < .8 and 3 < mv['t_down'] < 6, 'gear and flaps out and in with hands off', f"nose moves {mv['pitch']:.1f} degrees, load {mv['g']:.2f} g, out in {mv['t_down']:.1f} s, flaps {mv['droop']:.0f} degrees")
    check(all(w['ok'] for w in wild) and max(w['alpha'] for w in wild) < 33, 'wild flying at 80 to 330 m/s with gear and speed brakes moving: keeps control', f"at most {max(w['alpha'] for w in wild):.1f} degrees, {max(w['g'] for w in wild):.1f} g, {min(w['low'] for w in wild):.1f} g, {max(w['p'] for w in wild):.0f} degrees/s, Mach {max(w['mach'] for w in wild):.2f}")
    print(f'      {time.time()-t0:.0f} s\n'+('All checks passed.' if not bad else f'{len(bad)} checks failed')); return bool(bad)
if __name__ == '__main__': sys.exit(main())
