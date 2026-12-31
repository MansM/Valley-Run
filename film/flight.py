"""The flight, as the film's pilot flew it (sim/pilot.py with the aircraft vehicles/f16c/sim/jet.c; 'python build.py flight' writes flight.npz). HUD, dials, control surfaces, pilot, cameras and sound all read it from here.
There are four takes: main (the valley and the bridge), low (shot 02), exit (shot 18), sun (shot 19). Time t is seconds from the start of a take.
Signs: bank + = right wing down, p + = rolling right, off + = right of the valley line, psi = heading of the flight path, radians left of north as in route.py."""
import math, os, numpy as np, folders, route as R, wing_bend as W
HERE = os.path.dirname(os.path.abspath(__file__)); FILE = HERE+'/flight.npz'; V, G, DT = 250., 9.80665, 1/480.            # V: the speed he aims for; the real one is at(...)['speed']
SB = R.SB; MSL0 = 2000*.3048                     # assumed: the river under the bridge lies 2,000 ft above sea level
if not os.path.exists(FILE): raise SystemExit('film/flight.npz is missing. Run: python build.py flight')
def smooth(a, sec): k = max(3, int(sec/DT)); w = np.hanning(k); return np.convolve(np.pad(a, k, 'edge'), w/w.sum(), 'same')[k:-k]
def _take(z, nm):
    a = {k[len(nm)+1:]: z[k].astype(float) for k in z.files if k.startswith(nm+'_')}; n = a['g']; T = dict(t=a['time'], s=a['s'], e=a['off'], high=a['high'], x=a['x'], y=a['y'], z=a['z'], speed=a['speed'], mach=a['mach'], psi=np.unwrap(np.radians(a['heading'])), climb=np.radians(a['climb']), vz=a['vz'], bank=a['bank'], p=a['p'], n=n, nm=smooth(n, .05), alpha=a['alpha'], beta=a['beta'], pdot=np.gradient(smooth(a['p'], .03), DT), gmax=np.maximum.accumulate(n),
        da=a['flaperon'], dt=a['dtail'], de=a['tail'], dr=a['rudder'], lef=a['lef'], stick_pitch=a['stick_pitch'], stick_roll=a['stick_roll'], throttle=a['throttle'], tipped=a['tipped'], power=a['power'], burner=a['burner'], nozzle=a['nozzle'])
    # what the engine dials show for this power. ESTIMATE from typical F-16 values: rpm %, turbine temperature in 100 C, fuel flow in lb an hour
    u = np.clip(T['power']/50, 0, 1); T.update(rpm=72+24.5*u**.8+.6*T['burner'], ftit=5.6+3.9*u**1.3+.25*T['burner'], flow=1500+9500*u**1.6+45000*T['burner']); T['used'] = np.cumsum(T['flow'])/3600*DT
    # wings: 1 = bent as at 5 g. While the jet is thrown into a roll the heavy wing tips lag behind (ESTIMATE). They tremble when the air over the wing gets rough. NASA TP-1538 puts the start of that at 15 degrees in slow flight; faster it starts
    # earlier, but there is no figure for Mach .74, so 8.5 degrees and a light trembling are an ESTIMATE
    b = np.clip((T['alpha']-8.5)/6.5, 0, 1); r = np.random.default_rng(len(nm)); f = lambda hz: (lambda w: (lambda x: x/x.std())(np.convolve(r.normal(0, 1, len(n)+len(w)), w, 'same')[:len(n)]))(np.hanning(int(1/hz/DT))); c = W.lift(n)/W.lift(5.); lag = .10*T['pdot']/1000
    T.update(buffet=b, bend_r=W.spring(c+lag, DT)+.055*b*f(9.), bend_l=W.spring(c-lag, DT)+.055*b*f(9.)); Q = np.stack([a['q'+k] for k in 'wxyz'], 1)
    for i in np.where((Q[1:]*Q[:-1]).sum(1) < 0)[0]: Q[i+1:] *= -1
    return T, Q
with np.load(FILE) as _z: _all = {nm: _take(_z, nm) for nm in ('main', 'low', 'exit', 'sun')}
TAKES = {k: v[0] for k, v in _all.items()}; QUAT = {k: v[1] for k, v in _all.items()}
def at(take, t):
    """every number at time t of a take. Before the start and after the end the jet flies straight on"""
    T = TAKES[take]; n = len(T['t']); u = (t-T['t'][0])/DT; i = min(max(int(u), 0), n-2); f = min(max(u-i, 0.), 1.); d = {k: float(a[i]+(a[i+1]-a[i])*f) for k, a in T.items()}; far = (u-(n-1) if u > n-1 else u if u < 0 else 0.)*DT
    if far: c = d['speed']*math.cos(d['climb'])*far; d['x'] -= math.sin(d['psi'])*c; d['y'] += math.cos(d['psi'])*c; d['z'] += d['vz']*far; d['s'] += c; d['t'] = t
    return d
def quat(take, t): Q = QUAT[take]; u = min(max((t-TAKES[take]['t'][0])/DT, 0.), len(Q)-1.001); i = int(u); f = u-i; q = Q[i]*(1-f)+Q[i+1]*f; return q/np.linalg.norm(q)
def when(take, s): return float(np.interp(s, TAKES[take]['s'], TAKES[take]['t']))          # the moment the jet passes s metres along the valley (sun: metres along the line into the sun)
def cas(mach, h):
    """calibrated airspeed in knots, what the HUD shows, from Mach number and height above the sea in metres"""
    q = (1-.0065*h/288.15)**5.2559*((1+.2*mach*mach)**3.5-1); return 340.294*math.sqrt(5*((q+1)**(2/7)-1))*1.943844
if __name__ == '__main__':
    for k, T in TAKES.items(): print(f"{k:5} {T['t'][-1]:5.1f} s  s {T['s'][0]:6.0f} to {T['s'][-1]:6.0f}  speed {T['speed'].min():.0f} to {T['speed'].max():.0f}  g {T['n'].min():.1f} to {T['n'].max():.1f}  fuel used {T['used'][-1]:.0f} lb  rpm {T['rpm'].min():.0f} to {T['rpm'].max():.0f}  flow {T['flow'].min():.0f} to {T['flow'].max():.0f}")
    print('250 m/s at 2,150 ft: %.0f knots calibrated (version 13 showed 472)' % cas(250/337.8, 655))
