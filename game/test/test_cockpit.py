"""Does the cockpit sound like a real one?   <venv python> game/test/test_cockpit.py   (needs a filmed scene of the valley; 5 s)
1. Its spectrum against the one measured in an F-16A in flight (NATO RTO-EN-HFM-111, chapter 5, figure 3), from 100 Hz to 5 kHz. The bass is louder on purpose: the owner wants a thundering engine.
2. The air must be even: noise that swells and fades every few seconds sounds like breathing, single peaks sound like static. The owner wants neither."""
import os, sys, numpy as np
from scipy.signal import butter, sosfiltfilt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sound')); import mixer as X
F16 = np.array((80, 86, 87, 91, 94, 94, 97, 100, 96, 96, 101, 100, 100, 100, 98, 97, 94, 87, 85, 85, 86, 85, 84, 85), float); THIRD = 1000*2**((np.arange(24)-13)/3); BAD = 0
def check(ok, what, value): global BAD; BAD += not ok; print('ok   ' if ok else 'FAIL ', f'{what:62}', value)
def thirds(x): P = np.abs(np.fft.rfft(x*np.hanning(len(x))))**2; f = np.fft.rfftfreq(len(x), 1/X.SR); return 10*np.log10(np.array([P[(f >= c*2**(-1/6)) & (f < c*2**(1/6))].sum() for c in THIRD])+1e-12)
name = next((n for n in ('river', 'river_sdr') if os.path.exists(os.path.join(X.TEST, n, 'scene.csv'))), None) or sys.exit('film the valley first'); sc = X.Scene(name); on = {g: g in ('engine', 'air') for g in X.GROUPS}; T = []
for no, F in sc.shots():
    s = X.Shot(sc, no, F)
    if s.kind == 'cockpit': M = X.mix_shot(s, on); T.append((thirds((M['engine']+M['air'])@X.FOLD.T@np.array([.5, .5])), thirds(M['air']@X.FOLD.T@np.array([.5, .5]))))
A, W = (10*np.log10(np.mean([10**(t[i]/10) for t in T], 0)) for i in (0, 1)); k = (THIRD > 95) & (THIRD < 5100); up = (THIRD > 390) & k
off = A-F16; off -= np.median(off[up]); air = W-F16; air -= np.median(air[up])
print('Hz        ', *['%5.0f' % f for f in THIRD[k]]); print('measured  ', *['%5.0f' % v for v in F16[k]-F16.max()]); print('cockpit   ', *['%+5.0f' % v for v in off[k]], '  (difference, the middle is set to 0)'); print('air alone ', *['%+5.0f' % v for v in air[k]])
check(np.abs(air[k]).max() < 5, 'air: like the measurement from 100 Hz to 5 kHz', f'at most {np.abs(air[k]).max():.1f} dB beside it'); check(np.abs(off[up]).max() < 7, 'air and engine: from 400 Hz up', f'at most {np.abs(off[up]).max():.1f} dB beside it')
for n in ('wind_in', 'vents'):
    x = X.WAVE.raw(n)[:, 0]; y = sosfiltfilt(butter(4, (300/24000, 3000/24000), 'band', output='sos'), x); e = 20*np.log10(np.sqrt(np.convolve(y**2, np.ones(9600)/9600, 'same')[9600:-9600])); e -= e.mean(); hi = sosfiltfilt(butter(4, 2000/24000, 'high', output='sos'), x)
    check(np.ptp(e) < 3, f'{n}: even, no breathing', f'loudness between {e.min():+.1f} and {e.max():+.1f} dB'); check(np.abs(hi).max()/hi.std() < 6, f'{n}: no crackle or static', f'highest peak {np.abs(hi).max()/hi.std():.1f} times the average (pure noise: 4 to 5)')
print('All checks passed.' if not BAD else f'{BAD} checks failed'); sys.exit(int(BAD > 0))
