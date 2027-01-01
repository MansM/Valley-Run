"""Do stick, throttle and pedals do what they should? Reads the results of game/test/sticks.txt (pretend devices, so it shows nothing about the reading of real ones):
   python game/game.py test game/test/sticks.txt 1280x720 && python game/test/read_sticks.py"""
import os, sys, csv
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Saved', 'Test'); R = {round(float(r['t']), 1): r for r in csv.DictReader(open(os.path.join(D, 'sticks', 'sticks.csv'), encoding='utf-8-sig'))}; bad = 0
def near(t, what, **want):
    global bad; r = min(R.items(), key=lambda q: abs(q[0]-t)); assert abs(r[0]-t) < .11, f'no note at {t} s'; r = r[1]; out = {k: float(r[k]) for k in want}; ok = all((v(out[k]) if callable(v) else abs(out[k]-v) < .03) for k, v in want.items()); bad += not ok; print(('ok    ' if ok else 'FAIL  ')+what, '' if ok else out)
near(.5, 'at rest nothing moves; untouched toe brakes and a switch that was already on do not count', sbrake=0, pitch=0, roll=0, yaw=0, toe_l=0, toe_r=0, lever=0)
near(.9, 'stick back = nose up, left = left, right pedal = right', pitch=1, roll=-1, yaw=1)
near(1.3, 'left toe brake alone', toe_l=1, toe_r=0, pitch=0, yaw=0); near(1.7, 'right toe brake half', toe_l=0, toe_r=lambda v: .4 < v < .6)
near(2.3, 'half throttle', lever=lambda v: .45 < v < .55, burner=0); near(2.9, 'full without afterburner, at the stop', lever=.77, burner=0); near(3.8, 'afterburner', lever=1, burner=1); near(4.6, 'back to idle', lever=0, burner=0)
near(4.9, 'speed brakes out', sbrake=1); near(5.2, 'speed brakes in', sbrake=0); near(5.9, 'hat to the right looks right', look=lambda v: v > 40)
near(23.9, 'after the setup: forward, throttle half-way', pitch=-1, roll=0, yaw=0, lever=lambda v: .5 < v < .65, setting=0, burner=0); near(24.8, 'afterburner', lever=1, burner=1, pitch=0); near(25.5, 'at the stop', lever=.77, burner=0); near(26, 'speed brakes out, hat made of buttons looks left', sbrake=1, look=lambda v: v < -10)
F = [l.split('#')[0].split() for l in open(os.path.join(D, 'Controls.txt'), encoding='utf-8-sig').read().splitlines()[1:]]; F = {f[0]: f[1:] for f in F if f}
for k, v in dict(Pitch=['40980001', 'axis', '2'], Roll=['40980001', 'axis', '1'], Yaw=['0483A11C', 'axis', '3'], LeftBrake=['0483A11C', 'axis', '1'], RightBrake=['0483A11C', 'axis', '2'], Throttle=['4098BE68', 'axis', '4'], Gear=['4098BE68', 'button', '40'], SpeedBrakeOut=['4098BE68', 'button', '12'], SpeedBrakeIn=['4098BE68', 'button', '13'], View=['40980001', 'button', '5'], LookLeft=['40980001', 'button', '24']).items():
    ok = F.get(k, [])[:3] == v; bad += not ok; print(('ok    ' if ok else 'FAIL  ')+'found in the setup: '+k, '' if ok else F.get(k))
ok = 'Restart' not in F and abs(float(F['Afterburner'][0])-.8) < .03; bad += not ok; print('ok    ' if ok else 'FAIL  ', 'left out stays out, afterburner from 80 %', F.get('Afterburner'))
print('All checks passed.' if not bad else f'{bad} FAILED'); sys.exit(bool(bad))
