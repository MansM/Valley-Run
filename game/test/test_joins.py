"""Is there a thump at a cut?   <venv python> game/test/test_joins.py <film.mp4> [scenes ...]   (15 s)
The finished sound, as it is heard (after leveller and limiter). The owner heard thumps "when the shot changes, in the new shot" (1 January 2027). Two things make them: bass that is louder in the first moments of a shot than later in it, and bass that sets in from one moment to the next."""
import os, subprocess, sys, numpy as np
from scipy.signal import butter, sosfilt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sound')); import mixer as X
def level(x, lo, hi, sec): n = int(sec*X.SR); return 10*np.log10(np.convolve(sosfilt(butter(3, (lo/24000, hi/24000), 'band', output='sos'), x)**2, np.ones(n)/n, 'same')[::240]+1e-9)          # 200 a second
def joins(f, scenes):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-map', '0:a:0', '-f', 'f32le', '-ac', '2', '-'], capture_output=True).stdout, np.float32).reshape(-1, 2).mean(1); e = level(x, 25, 200, .04); C, t = [], 0.
    for n in scenes: sc = X.Scene(n); C += [(t+np.searchsorted(sc.film, F[0])/X.FPS, len(F)/X.FPS, n, no) for no, F in sc.shots() if not any(q[1] == '!burner_light' and -.1 < q[0]-sc.t[F[0]] < .5 for q in sc.single)]; t += len(sc.film)/X.FPS          # an afterburner that lights right behind the cut may be heard
    for c, d, n, no in C[1:]:
        k = int(round(c*200)); new = e[k+int(.05*200):k+int(.30*200)]; rest = e[k+int(.35*200):k+int(min(d, 1.5)*200)-8]; old = np.median(e[k-60:k-8]); step = e[k-2:k+14]; yield c, n, no, new.max()-np.median(rest), np.diff(step[::4]).max(), np.median(new)-old, np.median(rest)
if __name__ == '__main__':
    S = [q for q in sys.argv[2:] if not q.startswith('--')] or ['takeoff_sdr', 'hookup_sdr', 'river_sdr', 'landing_sdr']; bad = 0; n = 0
    for c, sc, no, over, step, rise, lev in joins(sys.argv[1], S):
        n += 1; b = over > 8 and lev > -60 or step > 9 and rise > 6; bad += b
        if b or '--all' in sys.argv: print(f'{"THUMP" if b else "ok   "} {int(c//60)}:{c % 60:04.1f}  {sc[:-4] if sc.endswith("_sdr") else sc:8} shot {no:2}: bass at the start {over:+5.1f} dB against the rest of the shot; rises {step:4.1f} dB in 20 ms; new shot {rise:+5.1f} dB against the old')
    print(f'{n} cuts, {bad} with a thump'); sys.exit(int(bad > 0))
