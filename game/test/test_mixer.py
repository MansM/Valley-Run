"""Does the sound mixer calculate correctly? Made-up flights whose result is known from physics: delay, Doppler effect, direction, distance, slow motion, desk, loudness (20 s). python game/test/test_mixer.py"""
import copy, json, math, os, shutil, sys, tempfile, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'sound')); import mixer as M
BAD = []; TMP = tempfile.mkdtemp(); M.TEST = TMP; COL = 't,filmed,cx,cy,cz,fx,fy,fz,ux,uy,uz,fov,jx,jy,jz,nx,ny,nz,jux,juy,juz,speed,power,burner,alpha,g,q,p,wow,gear_n,gear_l,gear_r,sbrake,agl,kx,ky,kz,kh,kb,boom,outer'.split(',')
def check(ok, what, v=''): print(f'{"ok  " if ok else "FAIL"}  {what:66} {v}'); ok or BAD.append(what)
def world(name, sec, jet, v, cam, look, moving=False, slow=1., first=0., **k):
    """jet and camera as functions of time; first = seconds before the filming starts"""
    d = os.path.join(TMP, name); os.makedirs(d, exist_ok=True); rows = []; n = int(sec*60); a = int(first*60)
    for i in range(a+n):
        t = i/60 if i < a else first+(i-a)/60*slow; p, c = np.array(jet(t), float), np.array(cam(t), float); f = np.array(look(t, p, c), float); f /= np.linalg.norm(f); s = np.cross(f, (0, 0, 1.)); s /= np.linalg.norm(s); u = np.cross(s, f); q = dict(t=t, filmed=int(i >= a), fov=60, speed=np.linalg.norm(v), power=k.get('power', 50), burner=k['burner'](t) if callable(k.get('burner')) else k.get('burner', 0), alpha=3, g=1, q=0, p=0, wow=0, gear_n=0, gear_l=0, gear_r=0, sbrake=0, agl=30, kx=0, ky=0, kz=-1e5, kh=0, kb=0, boom=0, outer=k.get('outer', 1)); h = np.array(v, float)/max(1e-9, np.linalg.norm(v)) if np.linalg.norm(v) else np.array((0, 1., 0))
        q.update(zip(('cx', 'cy', 'cz', 'fx', 'fy', 'fz', 'ux', 'uy', 'uz', 'jx', 'jy', 'jz', 'nx', 'ny', 'nz', 'jux', 'juy', 'juz'), (*c, *f, *u, *p, *h, 0, 0, 1))); rows.append(','.join(f'{q[z]:.6f}' for z in COL))
    open(os.path.join(d, 'scene.csv'), 'w').write(','.join(COL)+'\n'+'\n'.join(rows)+'\n'); open(os.path.join(d, 'sound.csv'), 'w').write(''.join(f'{t},{n},{g},{p}\n' for t, n, g, p in k.get('single', []))); return name
E = lambda y: (y.astype(float)**2).mean(0); dB = lambda a, b: 10*math.log10(max(a, 1e-15)/max(b, 1e-15)); desk = copy.deepcopy(M.DESK); [q.update(on=g == 'engine', gain=0) for g, q in desk['groups'].items()]; desk['shots'] = {}; desk['cues'] = []; eng = lambda n, D=desk: M.mix(n, D, False)[0]['engine']
# a pure tone instead of the engine: its pitch can be measured
tone = np.sin(2*np.pi*400*np.arange(8*M.SR)/M.SR).astype(np.float32); real = dict(M.WAVE.done)
def tones(): [M.WAVE.done.__setitem__(n, [np.stack([tone, tone], 1)*.5]*3 if n == 'engine_out' else [np.zeros((8*M.SR, 2), np.float32)]*3) for n in ('engine_out', 'burner_out', 'whine_out')]
def pitch(x): w = x*np.hanning(len(x)); q = np.abs(np.fft.rfft(w, 1 << 19)); return np.argmax(q)*M.SR/(1 << 19)
try:
    ahead = lambda t, p, c: (0, 1, 0); stand = lambda t: (0, 0, 2.)
    # directions
    for what, at in (('ahead', (0, 60, 2)), ('front left', (-35, 62, 2)), ('front right', (35, 62, 2)), ('right', (60, 5, 2)), ('left behind', (-60, -25, 2)), ('behind', (0, -60, 2))):
        e = E(eng(world('dir', 1.5, lambda t: np.array(at)+(0, -M.NOZZLE, 0), (0, 0, 0), stand, ahead)))[[0, 1, 2, 4, 5]]; z = (e*np.exp(1j*M.AZ[[0, 1, 2, 4, 5]])).sum(); w = math.degrees(math.atan2(at[0], at[1])); is_ = math.degrees(np.angle(z)); check(abs((is_-w+180) % 360-180) < 16, f'sound from {what} comes from there', f'{is_:+.0f}, right would be {w:+.0f} degrees')
    g = M.pan(np.linspace(-np.pi, np.pi, 721)); s = (g**2).sum(1); check(np.ptp(s) < .02, 'equally loud all round', f'{10*math.log10(s.max()/s.min()):.2f} dB')
    # distance: twice as far
    a, b = (E(eng(world('far', 1.5, lambda t: (0, r-M.NOZZLE, 2), (0, 0, 0), stand, ahead))).sum() for r in (100, 200)); check(4.5 < dB(a, b) < 9, 'twice as far is 5 to 9 dB quieter', f'{dB(a, b):.1f} dB')
    # Doppler effect and the moment of passing: 250 m/s, 40 m beside the camera
    tones(); v = 250.; n = world('pass', 8, lambda t: (40, v*(t-6)-M.NOZZLE, 2), (0, v, 0), stand, lambda t, p, c: p-c+(1e-3, 0, 0), first=2.); y = eng(n).sum(1); sc = M.Scene(n); c0 = 340.3-.0041*602; rate = M.DESK and (.74+.30)
    p1 = pitch(y[int(1.*M.SR):int(1.25*M.SR)]); t = 2+1.125; w = c0/(c0-v*math.cos(math.asin(40/(v*(6-t)*c0/(c0-v))))); check(abs(p1/(400*rate)/w-1) < .03, 'Doppler effect, coming', f'{p1/(400*rate):.3f}, by formula {w:.3f}')
    p2 = pitch(y[int(7.2*M.SR):int(7.6*M.SR)]); w = c0/(c0+v); check(abs(p2/(400*rate)/w-1) < .03, 'Doppler effect, going', f'{p2/(400*rate):.3f}, by formula {w:.3f}')
    te, r, _ = (S := M.Shot(sc, 1, sc.film)).heard(sc.jet+M.NOZZLE*sc.nose); check(np.abs(np.linalg.norm(S.path(sc.jet+M.NOZZLE*sc.nose, te)-S.cam, axis=1)-c0*(S.ts-te)).max() < .01, 'way = speed of sound x delay, at every moment', f'{np.abs(np.linalg.norm(S.path(sc.jet+M.NOZZLE*sc.nose, te)-S.cam, axis=1)-c0*(S.ts-te)).max()*1000:.2f} mm'); check(r.max()/c0 > 1.5, 'far away it arrives late', f'up to {r.max()/c0:.1f} s')
    # a camera that flies along hears the true pitch, whether in front or behind
    for w, off in (('behind', (0, -60, 0)), ('in front', (0, 60, 0)), ('beside', (60, 0, 0))): y = eng(world('along', 2, lambda t: (0, v*t, 900), (0, v, 0), lambda t: np.array((0, v*t, 900.))+off, lambda t, p, c: p-c)).sum(1); p = pitch(y[M.SR//2:M.SR*3//2]); check(abs(p/(400*rate)-1) < .01, f'camera flying along {w}: true pitch', f'{p/(400*rate):.3f}')
    y = eng(world('slow', 2, lambda t: (0, v*t, 900), (0, v, 0), lambda t: (0, v*t-60, 900.), lambda t, p, c: p-c, slow=.5)).sum(1); p = pitch(y[M.SR//2:M.SR*3//2]); check(abs(p/(400*rate)-.5**M.DEEP) < .01, f'half speed sounds lower, by a factor of {.5**M.DEEP:.2f}', f'{p/(400*rate):.3f}'); M.WAVE.done.clear(); M.WAVE.done.update(real)
    # single sound at the right moment: burner lights 170 m away at 1.0 s
    M.WAVE.done['!burner_light'] = [np.r_[np.ones((200, 2)), np.zeros((2000, 2))].astype(np.float32)]*3; q = eng(world('once', 3, lambda t: (0, 170-M.NOZZLE, 2), (0, 0, 0), stand, ahead, power=0, burner=lambda t: .021*(t > .999), single=[(1., '!burner_light', 40., 1.)])); k = np.argmax(np.abs(q).sum(1) > .5*np.abs(q).sum(1).max())/M.SR; check(abs(k-1-170/c0) < .006, 'a single sound 170 m away comes half a second later', f'{k-1:.3f} s, by formula {170/c0:.3f}'); q = eng(world('false', 3, lambda t: (0, 170-M.NOZZLE, 2), (0, 0, 0), stand, ahead, power=0, single=[(1., '!burner_light', 40., 1.)])); check(q is None or np.abs(q).max() < .3, 'no ignition is heard if the afterburner does not light', f'{0. if q is None else np.abs(q).max():.2f}'); M.WAVE.done.pop('!burner_light')
    # inside, outside, and nothing across a new start
    y = eng(world('in', 1.5, lambda t: (0, v*t, 900), (0, v, 0), lambda t: (0, v*t+M.EYE, 900.865), ahead, outer=0)); check(M.Shot(sc2 := M.Scene('in'), 1, sc2.film).kind == 'cockpit' and E(y)[4] > E(y)[0], 'in the cockpit the engine is behind', f'{dB(E(y)[4], E(y)[0]):.1f} dB louder behind')
    n = world('new', 3, lambda t: (0, v*t if t < 1.5 else 9000+v*t, 900), (0, v, 0), lambda t: (0, (v*t if t < 1.5 else 9000+v*t)-60, 900.), ahead); sc = M.Scene(n); check(len(sc.shots()) == 2 and abs(len(sc.shots()[0][1])-90) < 3, 'a new start is a cut'); check(np.isfinite(eng(n)).all(), 'and nothing breaks there')
    # desk
    D = copy.deepcopy(desk); D['groups']['engine']['gain'] = -6; a, b = E(eng('dir')).sum(), E(eng('dir', D)).sum(); check(abs(dB(a, b)-6) < .01, 'fader: -6 dB is -6 dB', f'{dB(a, b):.2f}'); check(set(M.mix('dir', desk, False)[0]) == {'engine'}, 'only what is switched on is made'); D['shots'] = {'dir': {'1': {'engine': -3}}}; check(abs(dB(a, E(eng('dir', D)).sum())-9) < .01, 'correction for a single shot')
    n = 6*M.SR; T = dict(engine=np.random.default_rng(1).normal(0, .1, (n, 6)).astype(np.float32), radio=np.zeros((n, 6), np.float32)); T['radio'][2*M.SR:4*M.SR, 2] = .1*np.sin(np.arange(2*M.SR)*.05); D = dict(desk, leveller=0); y = M.master(T, D); r = dB(E(y[int(2.6*M.SR):int(3.4*M.SR)])[0], E(y[int(.5*M.SR):int(1.2*M.SR)])[0]); check(abs(r-desk['duck']['dB']) < .4, 'voices push the rest down', f'{r:.1f} dB'); check(abs(dB(E(y[int(5.2*M.SR):])[0], E(y[:M.SR])[0])) < .3, 'and it comes back')
    # last step
    x = np.random.default_rng(2).normal(0, .05, (8*M.SR, 6)).astype(np.float32); x[3*M.SR:3*M.SR+90] *= 14; A = M.last(x, TMP, desk)
    for k, (f, (I, _, P)) in A.items(): check(abs(I-desk['loudness']) < .4 and P <= desk['peak']+.35, f'{k}: loudness and highest peak as on the desk', f'{I:.1f} LUFS, {P:.1f} dB')
    a, b = (M.wavfile.read(A[k][0])[1] for k in ('stereo', '5.1')); check(len(a) == len(b) == len(x) and a.shape[1] == 2 and b.shape[1] == 6, 'both tracks as long as the film')
finally: shutil.rmtree(TMP, ignore_errors=True)
# single sharp ticks in the high sounds (2 to 10 kHz) are heard as static, and the owner does not want that (1 January 2027: calculated cracks with 20 "sound more like static to me, which we took out before"; three real take-offs 5 to 6, the thunder the owner chose 8)
from scipy.signal import butter, sosfiltfilt
for n in ('engine_out', 'burner_out', 'burner_real', 'burner_thunder', 'thunder', 'burner_in', 'engine_in'): b = sosfiltfilt(butter(4, (2000/24000, 10000/24000), 'band', output='sos'), M.WAVE.raw(n)[:, 0].astype(float)); v = (b**4).mean()/(b**2).mean()**2; all_ = M.WAVE.raw(n)[:, 0].astype(float); q = 10*np.log10((b**2).mean()/(all_**2).mean()+1e-12); check(v < 10 or q < -40, f'{n}: no static', f'ticks {v:.1f} (real 5 to 6, at most 10), high sounds {q:.0f} dB')
print('\nAll checks passed.' if not BAD else f'\n{len(BAD)} checks failed'); sys.exit(bool(BAD))
