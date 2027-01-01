"""All sounds of the game, calculated like those of the film (film/sound.py): <venv python> game/sound/make_sound.py -> game/export/sound/*.wav
Loops end where they begin: they are made in the frequency domain, where everything repeats. No recordings; rough, like the film's."""
import os, json, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'export', 'sound'); SR = 48000; db = lambda x: 10**(x/20.); os.makedirs(OUT, exist_ok=True); INFO = {}
def noise(n, pts, seed):
    """noise with a drawn spectrum [(Hz, dB), ...], loudness 1, without a seam"""
    X = np.fft.rfft(np.random.default_rng(seed).normal(0, 1, n)); f = np.fft.rfftfreq(n, 1/SR); X *= db(np.interp(np.log10(np.maximum(f, 5)), np.log10([p[0] for p in pts]), [p[1] for p in pts])); x = np.fft.irfft(X, n); return x/x.std()
def wave(n, hz, seed=0, wobble=0.):
    """a tone that fits the loop a whole number of times, with a slow, seamless wobble"""
    k = max(1, round(hz*n/SR)); t = np.arange(n)/n; w = wobble*k*sum(np.sin(2*np.pi*(m*t+p))/m for m, p in zip((1, 2, 3, 5), np.random.default_rng(seed).random(4)))/40; return np.sin(2*np.pi*(k*t+w))
def slow(n, hz, seed): f = np.fft.rfftfreq(n, 1/SR); X = np.fft.rfft(np.random.default_rng(seed).normal(0, 1, n))*np.exp(-(f/hz)**2); x = np.fft.irfft(X, n); return x/x.std()
def crackle(n, rate, seed):
    """the tearing sound of a jet at full power: sudden pressure steps that fall off at once"""
    r = np.random.default_rng(seed); a = np.zeros(n); k = r.poisson(rate*n/SR); a[r.integers(0, n, k)] = r.lognormal(0, .8, k); t = np.arange(n)/SR; h = np.exp(-t/.0011)-.42*np.exp(-t/.0032); x = np.fft.irfft(np.fft.rfft(a)*np.fft.rfft(h), n); f = np.fft.rfftfreq(n, 1/SR); x = np.fft.irfft(np.fft.rfft(x)*(1-np.exp(-(f/110)**2)), n); return x/x.std()
def thud(x, hz=170.):
    """what is left of a crackle behind canopy, helmet and fuselage; unfiltered it sounds like static in the cockpit (heard by the owner)"""
    f = np.fft.rfftfreq(len(x), 1/SR); y = np.fft.irfft(np.fft.rfft(x)/(1+(f/hz)**4), len(x)); return y/y.std()
def save(name, x, level=-14., loop=False, two=None):
    """level: loudness in dB; the peaks are rounded off, never cut"""
    x = np.stack([x, two], 1) if two is not None else x[:, None]; x = x/x.std()*db(level); x = np.tanh(x*1.05)/1.05 if np.abs(x).max() > .8 else x; wavfile.write(os.path.join(OUT, name+'.wav'), SR, (np.clip(x, -1, 1)*32000).astype(np.int16)); INFO[name] = dict(loop=loop, seconds=round(len(x)/SR, 2)); print(f'SOUND {name:12} {len(x)/SR:5.2f} s  peak {20*np.log10(np.abs(x).max()):6.1f} dB', 'loop' if loop else '')
N = 8*SR; pair = lambda f: (f(0), f(1))
def loops():
    # in the cockpit (no high tones in flight, owner's wish; test_tones.py looks for them): the engine through the airframe, the air over the canopy, the afterburner in the back
    L, R = pair(lambda k: .9*noise(N, [(5, -30), (28, -6), (60, 0), (110, -3), (240, -6), (500, -11), (900, -20), (2500, -42), (16000, -70)], 10+k)*(1+.10*slow(N, 5, 20+k))+.20*wave(N, 97, 1, .5)+.12*wave(N, 194, 2, .5)); save('engine_in', L, -20, True, R)
    # air over the canopy: the noise MEASURED in an F-16A in flight, thirds of an octave from 50 Hz to 10 kHz (NATO RTO-EN-HFM-111, chapter 5, figure 3; the same numbers as in film/sound.py). noise() wants dB per Hz, hence the 10*log10(f). Nearly even, no gusts: noise that swells and fades sounds like breathing
    F16 = (80, 86, 87, 91, 94, 94, 97, 100, 96, 96, 101, 100, 100, 100, 98, 97, 94, 87, 85, 85, 86, 85, 84, 85); AIR = [(20, 50-10*np.log10(20)-80)]+[(1000*2**((i-13)/3), l-10*np.log10(1000*2**((i-13)/3))-80) for i, l in enumerate(F16)]+[(16000, 70-10*np.log10(16000)-80)]
    L, R = pair(lambda k: noise(N, AIR, 30+k)*(1+.04*slow(N, 7, 34+k))); save('wind_in', L, -20, True, R)
    # out of the vents: even, soft, the same at every speed
    L, R = pair(lambda k: noise(N, [(60, -30), (200, -10), (450, 0), (900, -4), (2000, -14), (5000, -30), (12000, -50)], 130+k)); save('vents', L, -20, True, R)
    # water of the river, heard from the bank
    L, R = pair(lambda k: noise(N, [(60, -26), (200, -9), (500, -1), (1100, 0), (2600, -8), (6000, -20), (14000, -38)], 140+k)*(1+.16*slow(N, 6, 144+k))); save('water', L, -20, True, R)
    L, R = pair(lambda k: noise(N, [(5, -14), (18, -2), (38, 0), (75, -3), (150, -12), (400, -24), (3000, -50), (8000, -72), (20000, -95)], 40+k)*(1+.24*slow(N, 11, 44+k))+.22*thud(crackle(N, 60, 48+k))); save('burner_in', L, -17, True, R)
    L, R = pair(lambda k: noise(N, [(5, -20), (12, -4), (30, 0), (70, -8), (200, -22), (900, -34), (4000, -60)], 50+k)*np.clip(1+.8*slow(N, 9, 54+k), .1, 3)); save('buffet', L, -17, True, R)
    # outside: roar of the jet, crackling with the afterburner; whine of the intake from the front
    roar = lambda k: noise(N, [(5, -40), (25, -14), (60, -4), (130, 0), (260, -2), (600, -8), (1500, -15), (4000, -24), (9000, -34), (20000, -50)], 60+k)*(1+.16*slow(N, 9, 64+k)); save('engine_out', roar(0), -17, True, roar(1))
    L, R = pair(lambda k: (lambda a: np.tanh(a*.55+.10*(a*.55)**2))(noise(N, [(5, -30), (22, -12), (50, -3), (120, -1), (300, -3), (800, -7), (2000, -11), (6000, -18), (20000, -38)], 70+k)*(1+.18*slow(N, 8, 74+k))+.70*crackle(N, 230, 78+k))); save('burner_out', L, -13, True, R)
    # the same after two real take-offs with afterburner that the owner sent (YouTube 5ta62kn0UqU, kbUAPJOhXsg; octaves 63 to 8,000 Hz: -6 0 -6 -15 -16 -17 -22 -37 dB): nearly all its power round 125 Hz. Two thirds of the way from burner_out to them, or a small loudspeaker plays nothing. Chosen with "burner" in desk.json or --burner=burner_real
    L, R = pair(lambda k: (lambda a: np.tanh(a*.60+.12*(a*.60)**2))(noise(N, [(5, -30), (22, -13), (45, -4), (80, -1), (130, 0), (180, -2), (260, -6), (500, -15), (1000, -20), (2000, -24), (4000, -32), (8000, -46), (20000, -70)], 170+k)*(1+.20*slow(N, 8, 174+k))+.55*thud(crackle(N, 200, 178+k), 900.))); save('burner_real', L, -13, True, R)
    # the same with more life (owner, 1 January 2027: burner_real "sounds a bit too much a long wooomp", more detail in the thunder). Measured: in the real take-offs the loudness between 160 and 5,000 Hz moves 20 to 40 % more than in burner_real, the bass just as much. So three layers: tearing (the middle swells and breaks off irregularly), cracks in bursts, slow rolling
    alive = lambda k, *q: np.exp(sum(a*slow(N, hz, k+i) for i, (a, hz) in enumerate(q)))
    def storm(k):
        low = noise(N, [(5, -30), (22, -13), (45, -4), (80, -1), (130, 0), (180, -3), (260, -12), (500, -30), (2000, -60)], 270+k)*alive(300+10*k, (.18, 1.2), (.16, 7)); mid = noise(N, [(60, -40), (130, -12), (200, -2), (330, 0), (600, -5), (1000, -14), (3000, -40)], 280+k)*alive(310+10*k, (.28, 1.1), (.52, 9), (.50, 30)); top = noise(N, [(200, -40), (600, -8), (1100, 0), (2200, -5), (4500, -16), (9000, -34), (20000, -60)], 290+k)*alive(320+10*k, (.18, 1.3), (.20, 12), (.20, 45))
        r = np.random.default_rng(330); p = np.exp(.75*slow(N, 4.5, 331)); a = np.zeros(N); m = 1600; np.add.at(a, r.choice(N, m, p=p/p.sum()), r.lognormal(0, .75, m)); t = np.arange(N)/SR; h = np.exp(-t/.0030)-.36*np.exp(-t/.0083); c = np.fft.irfft(np.fft.rfft(a)*np.fft.rfft(h), N); f = np.fft.rfftfreq(N, 1/SR); c = np.fft.irfft(np.fft.rfft(c)*(1-np.exp(-(f/90)**2))/(1+(f/(1300-250*k))**2), N); c = np.roll(c/c.std(), 11*k)          # the same cracks in both ears, a moment apart
        x = low+.60*mid+.12*top+.36*c; return np.tanh(x*.52+.10*(x*.52)**2)
    L, R = pair(storm); save('burner_thunder', L, -13, True, R)
    # the afterburner calculated (owner, 1 January 2027: "isn't the audio something that could also benefit from a mathematical approach?"). The jet of hot gas leaves at some 1,000 m/s through .9 m; its noise is strongest near .12 times speed by width, 130 Hz behind it, and falls off on both sides (shape of the large-scale mixing noise, ESTIMATE). So near it is so loud (RMS pascal at 10 m: ESTIMATE, 800 = 152 dB) that the peaks run faster than the rest: on the way to the listener they catch up and become small shock waves, the crackle
    def steepen(x, rms=800., r0=10., r=90., steps=60):
        k = 4; X = np.fft.rfft(x); Y = np.zeros(len(x)*k//2+1, complex); Y[:len(X)] = X*k; y = np.fft.irfft(Y, len(x)*k); y = y/y.std()*rms; n = len(y); t = np.arange(n+2000)-1000.; total = 1.2*r0*np.log(r/r0)/(1.2*340.**3)*SR*k          # samples a pascal gains on the whole way
        for _ in range(steps): q = np.take(y, np.arange(-1000, n+1000), mode='wrap'); u = np.maximum.accumulate(t-total/steps*q); y = np.interp(np.arange(n), u+np.arange(len(u))*1e-9, q); y -= y.mean()
        f = np.fft.rfftfreq(n, 1/(SR*k)); Y = np.fft.rfft(y)*np.exp(-(f/9000)**2); return np.fft.irfft(Y[:len(x)//2+1]/k, len(x))
    def jet(k): f = np.array((5., 15, 30, 60, 100, 130, 180, 300, 600, 1200, 2500, 6000, 20000)); x = f/130; lev = -10*np.log10((.55*x**-1.6+.45*x**1.9)**1.25); return noise(N, list(zip(f, lev)), 400)*.92*alive(410, (.16, 1.1), (.20, 7), (.16, 24))+noise(N, list(zip(f, lev)), 402+k)*.40*alive(420+k, (.16, 1.1), (.20, 7), (.16, 24))
    L, R = pair(lambda k: steepen(jet(k))); save('burner_shock', L, -13, True, R)
    # whistle of the fan, measured on F-16s on the ground (docs/film2.md, H1): at idle one clear tone at 1,850 Hz, 20 dB above the noise, with weak ones one turn of the shaft (62 Hz) beside it, at 640 and 1,180 Hz and an octave higher; it climbs to about 5,000 Hz at full power. This loop stands for the middle, so its pitch runs from .6 (idle) to 1.67: fan() in mixer.py, Fan in VRSound.cpp
    k = 1/.6; tone = .58*(1+.16*slow(N, 14, 83))*sum(g*wave(N, f*k, 82+i, .02) for i, (f, g) in enumerate(((1850, 1.), (1788, .26), (1912, .26), (1843, .35), (1180, .16), (640, .10), (3700, .20), (5550, .07)))); L, R = pair(lambda j: tone+.20*noise(N, [(60, -14), (250, -8), (900, -7), (2200, -3), (5000, -4), (9000, -12), (18000, -40)], 80+20*j)*(1+.10*slow(N, 6, 81+20*j))); save('whine_out', L, -20, True, R)          # the same tone on both sides: shifted against each other, they would cancel out in mono
    L, R = pair(lambda k: noise(N, [(5, -20), (20, -3), (45, 0), (90, -5), (260, -14), (900, -24), (5000, -44)], 90+k)*(1+.2*slow(N, 14, 94+k))+.16*noise(N, [(200, -20), (900, 0), (2600, -6), (9000, -30)], 96+k)); save('roll', L, -18, True, R)
    # in flight a jet thunders (owner's wish): deep, rolling, uneven, with what is left of the crackle; enough of it between 100 and 400 Hz to be heard on small loudspeakers
    def thunder(k): a = noise(N, [(5, -26), (16, -8), (32, -1), (60, 0), (120, -1), (220, -6), (450, -13), (1000, -23), (2500, -36), (8000, -58), (20000, -80)], 110+k)*np.clip(1+.42*slow(N, 2.2, 114+k)+.30*slow(N, 7, 118+k), .15, 3)+.55*thud(crackle(N, 34, 122+k), 300.)*np.clip(1+.6*slow(N, 1.6, 126+k), .1, 3); return np.tanh(a*.62+.12*(a*.62)**2)
    save('thunder', thunder(0), -14, True, thunder(1))
    # landing gear on its way: oil under pressure and legs in the wind. No whine (the owner wants no high tones in flight)
    x = .35*wave(N, 118, 5, .5)+.20*wave(N, 236, 6, .5)+noise(N, [(40, -16), (120, -3), (300, 0), (700, -6), (1800, -18), (6000, -40)], 98)*(1+.25*slow(N, 13, 99)); save('hydraulics', x, -23, True)
def once():
    r = np.random.default_rng(5); T = lambda s: np.arange(int(s*SR))/SR
    def bump(s, hz, d, seed, hiss=.25): t = T(s); return np.sin(2*np.pi*hz*t*(1-.25*np.exp(-t/.03)))*np.exp(-t/d)+hiss*np.random.default_rng(seed).normal(0, 1, len(t))*np.exp(-t/(d*.35))
    def put(n, L): x = np.zeros(int(n*SR)); [x.__setitem__(slice(int(a*SR), int(a*SR)+len(q)), x[int(a*SR):int(a*SR)+len(q)]+g*q[:max(0, len(x)-int(a*SR))]) for a, q, g in L]; return x
    save('click', put(.25, [(0, bump(.05, 1900, .006, 1, .6), 1.), (.055, bump(.10, 900, .012, 2, .5), .8)]), -24); save('gear_lock', put(.8, [(0, bump(.5, 74, .09, 3, .35), 1.), (.03, bump(.2, 310, .03, 4, .4), .5), (.11, bump(.4, 58, .10, 5, .2), .6)]), -19)
    t = T(1.8); low = sosfiltfilt(butter(2, 190/(SR/2), output='sos'), r.normal(0, 1, len(t))); save('burner_light', (np.sin(2*np.pi*31*t)*np.exp(-t/.22)*1.5+low*6*np.exp(-t/.45))*(1-np.exp(-t/.012)), -15)
    t = T(.9); sq = noise(len(t), [(300, -30), (900, -4), (1500, 0), (2600, -5), (6000, -22)], 6)*np.exp(-t/.16)*(1-np.exp(-t/.006)); save('touch', .8*sq+1.2*np.r_[bump(.5, 46, .10, 7, .2), np.zeros(len(t)-int(.5*SR))], -18)
    save('brake_off', put(.5, [(0, bump(.35, 66, .07, 11, .15), 1.), (.05, bump(.25, 122, .05, 12, .2), .45)]), -20)          # the brakes let go and the jet jerks forward
    t = T(4.); b = noise(len(t), [(5, -10), (30, 0), (90, -2), (400, -10), (1500, -18), (6000, -32)], 8); save('crash', np.tanh(2.2*(b*np.exp(-t/.55)+.8*np.roll(b, 9000)*np.exp(-np.maximum(t-.25, 0)/.8)*(t > .25)))+.25*crackle(len(t), 500, 9)*np.exp(-t/.7), -13)
    t = T(1.2); save('warning', np.sign(np.sin(2*np.pi*790*t))*((t*5) % 1 < .55)*.5+np.sin(2*np.pi*1580*t)*((t*5) % 1 < .55)*.2, -24)
if __name__ == '__main__': loops(); once(); json.dump(INFO, open(os.path.join(OUT, 'sound.json'), 'w'), indent=1)
