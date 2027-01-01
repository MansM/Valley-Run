"""Are there ringing tones in the sound of a flight? The owner wants thunder there and no whistle (docs/film2.md, H1).   <venv python> game/test/test_tones.py takeoff_sdr hookup_sdr river_sdr landing_sdr   (10 s)
Every shot of every filmed scene is mixed without voices and cut into pieces of a second. A tone is a narrow peak above 300 Hz that stands out of the noise beside it and is loud enough to be heard. On the ground the whistle of the fan is right, so shots there are only listed."""
import os, sys, numpy as np
from scipy.signal import welch
from scipy.ndimage import median_filter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sound')); import mixer as X
def tones(x, out=8., heard=-46.):          # noise alone stays below 6 dB
    """-> [(Hz, dB above the noise beside it)] in a mono sound; heard: dB below the whole"""
    e = np.sqrt(np.convolve(x**2, np.ones(4801)/4801, "same"))+1e-7; x = x/e*np.sqrt((x**2).mean())          # a swell would shake the spectrum
    f, P = welch(x, X.SR, 'hann', 8192, 6144); P = 10*np.log10(P+1e-20); base = median_filter(P, 61, mode='nearest'); whole = 10*np.log10((x**2).mean()/(f[1]*1.5)+1e-20); k = np.flatnonzero((f > 300) & (f < 14000) & (P-base > out) & (P > whole+heard)); T = []
    for i in k[np.argsort(-(P-base)[k])]:
        if all(abs(f[i]-q[0]) > 90 for q in T): T.append((f[i], P[i]-base[i]))
    return T
if __name__ == '__main__':
    bad = 0; X.choose(sys.argv)
    for name in [q for q in sys.argv[1:] if not q.startswith('--')] or ['takeoff_sdr', 'hookup_sdr', 'river_sdr', 'landing_sdr']:
        sc = X.Scene(name); on = {g: q['on'] and g not in ('radio', 'music') for g, q in X.DESK['groups'].items()}
        for no, F in sc.shots():
            s = X.Shot(sc, no, F); y = sum(q for q in X.mix_shot(s, on).values() if q is not None); at = np.searchsorted(sc.film, F[0])/X.FPS
            if np.ndim(y) < 2: continue
            y = y@np.array([.5, .5, .7, 0, .35, .35]); fly = np.median(sc.c['wow'][F]) < .5; H = {}
            for a in range(0, max(1, len(y)-X.SR//2), X.SR//2):
                for hz, d in tones(y[a:a+X.SR]): H[round(hz/50)*50] = max(H.get(round(hz/50)*50, 0), d)
            if H: bad += fly; print(f'{"FAIL " if fly else "     "}{name:12} shot {no:2}, {at:5.1f} s, {s.kind:8} {"in flight" if fly else "on the ground, may whistle"}:  '+', '.join(f'{k} Hz +{v:.0f} dB' for k, v in sorted(H.items(), key=lambda q: -q[1])[:5]))
    print('No tones in flight.' if not bad else f'{bad} shots in flight with a tone.'); sys.exit(int(bad > 0))
