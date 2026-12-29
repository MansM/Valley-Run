"""New valley line, built from bends so bank angle is physical. s = metres flown from the start; joins the old line at y=2150, bridge unchanged."""
import numpy as np, math, scene as S
V, G = 250., 9.81
J = 2150.                                   # from here on: the old valley line and bridge
hJ = -math.degrees(math.atan(float(S.dcx(J))))   # heading, degrees left of +Y
# forward order: (turn in degrees, + = left, radius)
BENDS = [(-78, 1000), (100, 900), (-108, 860), (98, 900), (None, 950)]
START = 30.; ENTRY, RAMP, DS = 520., 230., 5.
def build():
    h = START; k = [np.zeros(int(ENTRY/DS))]; bends = []
    turns = []; acc = START
    for t, r in BENDS[:-1]: turns.append((t, r)); acc += t
    turns.append((hJ-acc, BENDS[-1][1]))
    for t, r in turns:
        km = math.copysign(1/r, t); a = abs(math.radians(t))*r-RAMP       # ramps add one RAMP of full-curvature length
        up = np.linspace(0, 1, int(RAMP/DS)); up = up*up*(3-2*up)
        n0 = sum(map(len, k)); k += [km*up, np.full(max(1, int(a/DS)), km), km*up[::-1]]; bends.append((n0, sum(map(len, k)), t, r))
    k = np.concatenate(k); hd = np.radians(START)+np.cumsum(k)*DS
    hd += (np.radians(hJ)-hd[-1])*np.linspace(0, 1, len(hd))              # absorb rounding
    x = np.cumsum(-np.sin(hd))*DS; y = np.cumsum(np.cos(hd))*DS
    x += float(S.cx(J))-x[-1]; y += J-y[-1]
    yo = np.arange(J+DS, 5000, DS); X = np.r_[x, S.cx(yo)]; Y = np.r_[y, yo]
    return X, Y, bends
PX, PY, BEND = build()
# lead-in behind the start, so the valley exists behind the jet too
_h = math.radians(START); _b = np.arange(1500, 0, -DS); LX, LY = PX[0]+np.sin(_h)*_b, PY[0]-np.cos(_h)*_b
SS = np.r_[0, np.cumsum(np.hypot(np.diff(PX), np.diff(PY)))]
TX, TY = np.gradient(PX, SS), np.gradient(PY, SS); HEAD = np.unwrap(np.arctan2(-TX, TY))
KAP = np.convolve(np.pad(np.gradient(HEAD, SS), 12, 'edge'), np.ones(25)/25, 'valid')
BANK = np.degrees(np.arctan(V*V*KAP/G))      # + = left
SB = float(np.interp(S.BY, PY[-600:], SS[-600:]))
if __name__ == '__main__':
    print('to bridge', round(SB), 'm', round(SB/V, 1), 's; x', round(PX[:1900].min()), round(PX[:1900].max()), 'y0', round(PY[0]))
    for a, b, t, r in BEND: print(f'turn {t:+.0f} R{r}: s {SS[a]:.0f}-{SS[b-1]:.0f} ({SS[a]/V:.1f}-{SS[b-1]/V:.1f}s) bank {BANK[a:b][np.argmax(abs(BANK[a:b]))]:+.0f} g {1/math.cos(math.radians(abs(BANK[a:b]).max())):.1f}')
    m = (SS > SB-700) & (SS < SB+400); print('near bridge max bank', abs(BANK[m]).max().round())
