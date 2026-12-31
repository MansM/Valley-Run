"""The film's pilot. He looks ahead along the valley and moves stick and throttle; the aircraft in vehicles/f16c/sim/jet.c does the rest.   python film/sim/pilot.py
Writes film/flight.npz: every number of four flights (takes), 480 times a second. The names in it are  <take>_<number>, for example main_bank.
  main  the whole valley and the bridge: all shots except these three
  low   shot 02, the same first bend 14 m above the river
  exit  shot 18, low through the bridge and along the water
  sun   shot 19, away from us and up into the sun
He flies as in version 13: full bank and full pull through a bend, let go, snap over, pull again. When to snap over he judges by eye: he imagines doing it now and looks where he would come out."""
import math, os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT_ = os.path.dirname(HERE); sys.path[:0] = [HERE, ROOT_]; import folders
import route as R, scene as S, terrain3 as T; from jet import Jet, KEYS, DT
V, G, SB = 250., 9.80665, R.SB; OUT = os.path.join(ROOT_, 'flight.npz'); SLOPE = T.K
EXTRA = ['x', 'y', 'z', 's', 'off', 'high', 'stick_pitch', 'stick_roll', 'pedal', 'throttle', 'tipped', 'want_bank', 'want_g', 'qw', 'qx', 'qy', 'qz']        # off: metres right of the valley line, high: metres above the valley floor line
EYE = 1.                                                                 # how much being beside the line counts against flying in a wrong direction
ROLL, BOLD, LEAD, NEAR, FAR, EMPTY = 95., 120., .22, 40., 70., .4        # his roll hand: ROLL degrees for full stick in small corrections, bolder beyond 12 degrees; LEAD: seconds he feels the roll ahead;
                                                                         # he pulls again between FAR and NEAR degrees before the new bank; EMPTY: the g he holds while rolling
FLICK = -160., -35., 63., 1.8                                            # the quick roll between the pylons: from and to (metres from the bridge), bank he goes for, pull
PUSH = 7950.                                                             # from here on he lets the afterburner burn and runs through the bridge as fast as it goes
HOLD, ENDS = 1.0, 1.5                                                    # how much he holds the nose up in the roll; the pull ends this many degrees from the direction of the sun
AIM = -20., 8.                                                            # metres to the right of and above the line into the sun that he aims for
ROLLS = 165., 200.                                                       # the slow roll on the way to the sun: starts this many metres along the line; degrees a second
CALM = .4, 1.3                                                           # how firmly he corrects sideways errors on the last, straighter part
PULL = 27., 475.                                                         # the climb into the sun: how hard (m/s2), and how many metres before the line he starts
clip = lambda x, a, b: a if x < a else b if x > b else x
ease = lambda x: (lambda q: q*q*(3-2*q))(clip(x, 0., 1.))
def bends():
    """the bends as he flies them: (from, to, curvature), full curvature and nothing in between; s along route.py, + = left"""
    s, k = R.SS, R.KAP; e = np.r_[0, np.where(np.diff(np.sign(np.where(abs(k) < 1e-5, 0, k))) != 0)[0]+1, len(k)]; out = []
    for a, b in zip(e[:-1], e[1:]):
        p = np.abs(k[a:b]).max()
        if p < 2e-4 or s[a] > 8235: continue
        q = np.where(np.abs(k[a:b]) > (.10 if s[a] < 1200 else .5)*p)[0]; out.append((float(s[a+q[0]]), float(s[a+q[-1]]), float(np.sign(k[a+q[0]])*p)))
    return out
def ease01(x): return x*x*(3-2*x)
class Hand:
    """an arm: follows what he wants with a short delay, never faster than a limit"""
    def __init__(s, x=0., tau=.05, rate=8.): s.x, s.tau, s.rate = x, tau, rate
    def to(s, want, dt): s.x += clip((want-s.x)*(1-math.exp(-dt/s.tau)), -s.rate*dt, s.rate*dt); return s.x
class Lever(Hand):
    """the left hand on the throttle. Between full power and afterburner is a step: he pushes against it, tips the grip outboard, slides across and lets it down again. On the way back nothing holds it. Times: ESTIMATE"""
    LOW, TOP = .77, .785
    def __init__(s, x): super().__init__(x, .12, 1.6); s.tipped, s.press, s.held = 0., 0., False
    def to(s, want, dt):
        up = want > s.TOP; s.held = s.held and up; s.tipped = clip(s.tipped+(dt/.16 if s.held and s.press > .10 else -dt/.20), 0, 1)
        if s.held:
            s.press += dt
            if s.tipped >= 1: s.x += .13*dt; s.held = s.x < s.TOP
        elif s.x > s.LOW+1e-9: super().to(max(want, s.TOP) if want > s.LOW else want, dt)                   # above the step, or on the way down
        else:
            super().to(min(want, s.LOW+.05), dt)
            if s.x >= s.LOW: s.x = s.LOW; s.held, s.press = up, 0.
        return s.x
class Valley:
    """guidance for the three takes that follow the valley"""
    def __init__(p, heights, offs, bridge=True, speed=V, soft=320.):
        g = np.arange(-900., 11200., 5.); w = np.hanning(int(soft/5)); h = np.convolve(np.pad(np.interp(g, *np.array(heights, float).T), len(w), 'edge'), w/w.sum(), 'same')[len(w):-len(w)]; d = np.gradient(h, 5.); p.H = g, h, d, np.gradient(d, 5.)          # height plan, its slope and its bend
        p.O, p.bridge, p.speed = np.array(offs, float).T, bridge, speed; p.B = bends(); p.push = False; p.i = None; p.k = 0.; p.s = p.t0 = None
    def height(p, s, k=1): return float(np.interp(s, p.H[0], p.H[k]))
    def where(p, x, y):
        for _ in range(2): h = float(np.interp(p.s, R.SS, R.HEAD)); X, Y = float(np.interp(p.s, R.SS, R.PX)), float(np.interp(p.s, R.SS, R.PY)); p.s += (x-X)*-math.sin(h)+(y-Y)*math.cos(h)
        return h, (x-X)*math.cos(h)+(y-Y)*math.sin(h)
    def imagine(p, e, he, v, now, then):
        """he lets go, snaps over and pulls now: how far beside the line does he come out? + = right"""
        s, dt = p.s, .04; old, new = practised()['in' if not now else 'out' if not then else 'over']
        for i in range(50):
            a = now*old[i]+then*new[i]; he += (a/v-v*float(np.interp(s, R.SS, R.KAP)))*dt; e -= v*math.sin(he)*dt; s += v*dt
        return e*EYE-v*he
    def want(p, t, o, pos, vel):
        """-> pull he wants, m/s2: to the left and up"""
        v = o.speed; h, e = p.where(pos[0], pos[1]); p.off = e; s = p.s; p.push = s > PUSH; e -= float(np.interp(s, *p.O)); psi = math.radians(o.heading); he = (psi-h+math.pi) % (2*math.pi)-math.pi; al = 0.; kt = p.k
        if p.i is None: p.i = -1 if s < p.B[0][0] else len(p.B)                 # a take starts before the bends or after them
        nxt = p.B[p.i+1] if p.i+1 < len(p.B) else (8235., 1e9, -.00043)          # after the last bend the valley still curves gently to the right
        if s > nxt[0]-420 and p.i < len(p.B):
            m = p.imagine(e, he, v, v*v*kt, v*v*nxt[2]); sg = np.sign(nxt[2]-kt)
            if sg*m >= 0 or s > nxt[0]+60: p.i += 1; p.k = kt = nxt[2]; p.t0 = t
        last = p.i >= len(p.B); steady = 1. if kt and abs(np.interp(s, R.SS, R.KAP)) > .75*abs(kt) else .35; al = v*v*kt+clip(1.1*e-2.2*v*he, -8, 8)*steady
        if last:
            al = clip(v*v*sum(float(np.interp(s+.55*v+q, R.SS, R.KAP)) for q in (-80, -40, 0, 40, 80))/5+clip(CALM[0]*e-CALM[1]*v*he, -14, 14), -64, 64)       # follows the line, looking half a second ahead
        zr = p.height(s)+float(T.floor(pos[0], pos[1])); vr = p.height(s, 2)*v-SLOPE*v*math.cos(psi); ff = p.height(s+.45*v, 3)*v*v; p.high = pos[2]-float(T.floor(pos[0], pos[1])); hard = clip(abs(al)/35, 0, 1); az = clip(ff+clip(1.1*(zr-pos[2])+2.0*(vr-vel[2]), -5-8*hard, 8+6*hard), -8-6*hard, 26); flick = p.bridge and SB+FLICK[0] < s < SB+FLICK[1]
        return al, az, FLICK[2:] if flick else None
class Drill:
    """practice in free air: hold one bank and pull, then another"""
    speed = V; s = off = high = 0.
    def __init__(p, a, b): p.a, p.b = a, b
    def want(p, t, o, pos, vel): return 0., 0., p.a if t < 4 else p.b
_known = {}
def practised():
    """before the flight he rolls in, over and out once, and remembers how the sideways pull changes: shares of the old and the new pull, every .04 s"""
    if not _known:
        _known['now'] = 1; L, F_, N = (-80., 7.), (80., 7.), (0., 1.)
        for nm, a, b in (('in', N, L), ('over', F_, L), ('out', F_, N)):
            f = fly(Drill(a, b), (0., 0., 600.), 0., 6.2, rough=0.); q = (-f['g']*np.sin(np.radians(f['bank'])))[4*480::round(.04/DT)][:50]/(7*math.sin(math.radians(80))); _known[nm] = (np.clip(-q, 0, 1.2) if a != N else 0*q, np.clip(q, 0, 1.2) if b != N else 1-np.clip(-q, 0, 1))
    return _known
class Sun:
    """guidance for the last take: onto a straight line that climbs into the sun"""
    def __init__(p, speed=205.): d = S.SUN.copy(); p.d = np.array(d); a = np.cross(p.d, (0, 0, 1.)); p.side = a/np.linalg.norm(a); p.up = np.cross(p.side, p.d); x0 = float(S.cx(S.BY)); p.c = np.array((x0-6, S.BY+330, 22.)); p.speed = speed; p.s = p.off = p.high = 0.; p.part = 0; p.push = False; p.turned = None; p.last = 0.
    def want(p, t, o, pos, vel):
        q = np.array(pos)-p.c; p.s = float(q@p.d); p.off = float(q@p.side); p.high = float(q@p.up); vs, vu = float(np.dot(vel, p.side)), float(np.dot(vel, p.up)); al = -(.35*(AIM[0]-p.off)-1.15*vs); far = -float(q[:2]@p.d[:2])/math.hypot(p.d[0], p.d[1])+q[2]*math.hypot(p.d[0], p.d[1])/p.d[2]; el = math.degrees(math.asin(p.d[2]))
        p.push = far < PULL[1]+260                                              # full afterburner for the climb, lit a second before the pull
        if p.part == 0 and far < PULL[1]: p.part = 1
        if p.part == 1 and o.climb > el+ENDS: p.part = 2
        if p.part == 2 and p.s > ROLLS[0]:                                      # once round, slowly, light in the straps
            if p.turned is None: p.turned, p.last = 0., o.bank
            p.turned += (o.bank-p.last+180) % 360-180; p.last = o.bank
            if p.turned < 360-.30*ROLLS[1]: return al, 0., (o.bank, HOLD*math.cos(math.radians(o.bank)), ROLLS[1]/296.)          # upright he pulls a little, upside down he pushes, so the nose stays where it is
        return al, (-1.5*vel[2], PULL[0], clip(.35*(AIM[1]-p.high)-1.2*vu, -4, 9))[p.part], None                                  # level, one planned pull, then along the line
def fly(guide, pos, heading, seconds, speed=V, seed=4, rough=.8, until=None, climb=0.):
    """one take. rough: strength of the bumps, m/s"""
    j = Jet(speed, z=pos[2], heading=heading); S_, o = j.S, j.O; S_.pos[0], S_.pos[1] = pos[:2]; c, a = math.radians(heading)/2, math.radians(o.pitch+climb)/2; S_.quat[:] = (math.cos(c)*math.cos(a), math.cos(c)*math.sin(a), math.sin(c)*math.sin(a), math.sin(c)*math.cos(a)); n = int(seconds/DT); r = np.random.default_rng(seed)
    noise = lambda f: (lambda w: (lambda a: a/a.std())(np.convolve(r.normal(0, 1, n+len(w)), w, 'same')[:n]))(np.hanning(int(1/f/DT)))
    gr, gu, tr = noise(1.4)*rough, noise(1.8)*rough, noise(3.)*.006; P, Q_, L = Hand(), Hand(), Lever(j.throttle); A = np.empty((n, len(KEYS)+len(EXTRA)), np.float64); wb = wg = 0.; far = 0.
    if isinstance(guide, Valley): guide.s = float(np.interp(pos[1], R.PY, R.SS)) if np.all(np.diff(R.PY) > 0) else float(R.SS[np.argmin((R.PX-pos[0])**2+(R.PY-pos[1])**2)])
    if isinstance(guide, Valley) and guide.s > PUSH: S_.power, S_.nozzle, L.x = 100., 1., 1.                  # this take starts with the afterburner already burning
    for i in range(n):
        t = i*DT
        if i % 4 == 0:                                                      # he decides 120 times a second; hand and aircraft make it smooth
            c = S_.quat; v = o.speed; hd, cl = math.radians(o.heading), math.radians(o.climb); f = (-math.sin(hd)*math.cos(cl), math.cos(hd)*math.cos(cl), math.sin(cl)); vel = (v*f[0], v*f[1], v*f[2]); al, az, fixed = guide.want(t, o, S_.pos, vel)
            up = az+G*math.cos(cl); ph = math.atan2(al, max(up, 6-12*clip(abs(al)/35, 0, 1))); wb, wg = fixed[:2] if fixed else (-math.degrees(ph), (al*math.sin(ph)+up*math.cos(ph))/G); wg = clip(wg, 0., 8.6);          # to go down a little he pushes, he does not roll on his back
            err = (wb-o.bank+180) % 360-180; far = abs(err)
            load = max(.2, wg*math.cos(math.radians(min(far, 90)))) if wg < 2.5 else wg if far < NEAR else 1.+(wg-1.)*max(0., (FAR-far)/(FAR-NEAR)) if far < FAR else EMPTY                                            # lets go for the roll, pulls again as the wings come round
            pw = clip(((load-1)/8 if load > 1 else (load-1)/4)+tr[i], -1, 1); x = err-LEAD*o.p; rw = fixed[2] if fixed and len(fixed) > 2 else clip(x/ROLL+math.copysign(max(0., abs(x)-12)/BOLD, x)+tr[-i-1], -1, 1)
            if fixed and len(fixed) > 2: pw = clip((fixed[1]-1)/(8 if fixed[1] > 1 else 4), -1, 1)
            drag = .30+.021*min(wg, 9)**1.55; lw = 1. if getattr(guide, 'push', False) else clip(drag+.075*(guide.speed-v), .12, 1.)
        a, b, l = P.to(pw, DT), Q_.to(rw, DT), L.to(lw, DT); j.step(a, b, 0., l, gust=(gr[i], gu[i])); q = S_.quat
        A[i] = [*(getattr(o, k) for k in KEYS), *S_.pos, guide.s, guide.off, guide.high, a, b, 0., l, ease01(L.tipped), wb, wg, *q]
        if until and until(guide): A = A[:i+1]; break
    return dict(zip(KEYS+EXTRA, A.T))
def start(s, off, high): h = float(np.interp(s, R.SS, R.HEAD)); x = float(np.interp(s, R.SS, R.PX))+math.cos(h)*off; y = float(np.interp(s, R.SS, R.PY))+math.sin(h)*off; return (x, y, high+float(T.floor(x, y))), math.degrees(h)
# height above the valley floor line that the shots ask for
HIGH = [(-900, 150), (500, 150), (1048, 112), (1625, 64), (1950, 50), (2300, 46), (2700, 56), (3300, 58), (3900, 49), (4500, 57), (5100, 72), (5700, 62), (6400, 56), (6900, 58), (7600, 45), (8050, 43), (8500, 49), (SB, 47), (SB+400, 45), (SB+2000, 45)]
OFFS = [(0, 0), (7700, 0), (8200, -8), (9900, -8)]                        # metres right of the line he aims for
def takes():
    p, h = start(0., 0., 150.); yield 'main', fly(Valley(HIGH, OFFS), p, h, 45, until=lambda g: g.s > SB+400)
    p, h = start(150., -3., 14.); yield 'low', fly(Valley([(0, 14), (1, 14)], [(0, -3), (1, -3)]), p, h, 9, seed=5, until=lambda g: g.s > 1900)
    p, h = start(8540., -5., 38.); yield 'exit', fly(Valley([(8000, 74.5), (SB+175, 11), (SB+480, 11), (SB+700, 17), (SB+1500, 60)], [(8000, -5), (9900, -5)], bridge=False, soft=240.), p, h, 6, climb=-3.95, speed=264., seed=6, until=lambda g: g.s > SB+900)
    g = Sun(); f = g.d*np.array((1, 1, 0)); f /= np.linalg.norm(f); q = g.c-f*900-g.side*80; q[2] = 30.; yield 'sun', fly(g, tuple(q), math.degrees(math.atan2(-f[0], f[1])), 10., speed=205., seed=7)
def main():
    t0 = time.time(); D = {}
    for nm, f in takes(): D.update({f'{nm}_{k}': a.astype(np.float32 if k not in ('x', 'y', 'z', 's', 'time') else np.float64) for k, a in f.items()}); print(f"{nm:5} {f['time'][-1]:5.1f} s, speed {f['speed'].min():.0f} to {f['speed'].max():.0f} m/s, g {f['g'].min():.2f} to {f['g'].max():.2f}, off the line {f['off'].min():.1f} to {f['off'].max():.1f} m, height {f['high'].min():.0f} to {f['high'].max():.0f} m, afterburner {100*(f['burner'] > .02).mean():.0f} % of the time", flush=True)
    np.savez_compressed(OUT, **D); print(f'{OUT}  {os.path.getsize(OUT)/1e6:.1f} MB, {time.time()-t0:.1f} s')
if __name__ == '__main__': main()
