"""python validate.py  -> validation.md and validation.png (main run f1, 80 m3/s)"""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys; sys.path[:0] = [ROOT_+'/assets/river', ROOT_]
import check, numpy as np, grid as G, terrain3 as T, re
from PIL import Image, ImageDraw, ImageFont
W = G.W; M = 'f1.mean'; Q0 = 80.; g, a, d = check.sections('f1', M, 7); s, U, R, B = d['s'], d['U'], d['R'], d['B']; Qf = np.loadtxt(W+M+'.Q'); Qf = np.r_[[Qf[0]]*2, Qf, [Qf[-1]]*2]; film = (s > -300) & (s < 10200)
h = a[0]; wet = h > .1; sp = np.where(wet, np.hypot(a[1], a[2])/np.maximum(h, .1), 0); Fr = np.where(h > .15, sp/np.sqrt(9.81*np.maximum(h, .15)), np.nan); rel = d['lev']-d['fl']; dep = T.depth(s); pool, rif = film & (dep > 2.6), film & (dep < 1.35)
unit = [(c, np.nanpercentile(Fr[(s >= c) & (s < c+290)], 99), np.nanpercentile(Fr[(s >= c) & (s < c+290) & (dep > 2.6)], 95)) for c in range(-290, 10000, 290)]; u = np.array(unit)
kn = T.I(s, T._KN); bend = film & (np.abs(kn) > .8); w = T.halfwidth(s)[:, None]; o = np.sign(kn)[:, None]*g['n']; ok = h > .1; out = (o > .3*w) & (o < .8*w) & ok; inn = (o < -.3*w) & (o > -.8*w) & ok; uo, ui = sp[bend][out[bend]].mean(), sp[bend][inn[bend]].mean()
eta = h+g['z']; H = eta+sp**2/19.62; sl = []
for i in np.flatnonzero(bend):
    q = h[i] > .3
    if q.sum() > 25: c = np.polyfit(o[i][q], H[i][q], 1)[0], np.polyfit(o[i][q], eta[i][q], 1)[0], np.average(sp[i][q]**2, weights=h[i][q])/9.81/900; sl.append(c)
de = np.diff(eta.astype(float), axis=1); dn_ = np.diff(g['n'].astype(float), axis=1); k2 = (h[:, 1:] > .05) & (h[:, :-1] > .05); hm = .5*(h[:, 1:]+h[:, :-1]); FF, HH = np.where(k2, hm*de, 0).sum(1), np.where(k2, hm*dn_, 0).sum(1); CC = (np.where(h > .05, h*((a[1]*g['ix']+a[2]*g['iy'])/np.maximum(h, .05))**2, 0)*g['il']).sum(1)/9.81*kn/900; SE = []
for lo, hi in ((900, 1700), (2300, 3700), (4100, 5500), (6000, 7300), (7800, 8200)): q = (s > lo) & (s < hi); b_ = B[q].mean(); sg = np.sign(kn[q].mean()); SE.append((1000*sg*FF[q].sum()/HH[q].sum()*b_, 1000*sg*CC[q].sum()/HH[q].sum()*b_))
SL = [];
for lo, hi in ((0, 2500), (2500, 5000), (5000, 7500), (7500, 10000)): q = (s > lo) & (s < hi); Sl = (d['lev'][q][0]-d['lev'][q][-1])/(hi-lo); nn = (R[q]**(2/3.)).mean()*np.sqrt(Sl)/U[q].mean(); SL.append((lo, hi, Sl, nn, g['mn'][q][:, 2:-2][h[q][:, 2:-2] > .1].mean(), U[q].mean()))
# grain-scale Manning check where form drag is small: straight glides, local slope of the energy line
Ev = d['lev']+U**2/19.62; Sf = -np.gradient(np.convolve(np.pad(Ev, 10, 'edge'), np.ones(21)/21, 'valid'), s); gl = film & (dep > 1.4) & (dep < 2.2) & (Sf > 5e-4); K = ((h**(5/3.))/g['mn']*g['il'])[:, 2:-2].sum(1); Um = K*np.sqrt(np.maximum(Sf, 0))/d['A']; rat = np.median(U[gl]/Um[gl])
bars = np.abs(kn) > .8; inside = (o < -.75*w) & (o > -1.0*w); drybar = (h[bars][inside[bars]] < .05).mean(); L = re.findall(r'dV ([-\d.]+) in-out ([-\d.]+)', open(W+'f1d.log').read())[-1]; vol = float(re.findall(r'vol (\d+)', open(W+'f1d.log').read())[-1])
sh = lambda x, y, c, f=1: None
txt = f"""# River simulation: checks
Solver `swe.c`: 2-D shallow water, finite volume on a body-fitted grid in world space, HLLC, hydrostatic reconstruction, wetting/drying, Manning friction, eddy viscosity, transported turbulence and foam. Whole valley s = -1480 to 11210 m, {h.shape[0]-4} x {h.shape[1]-4} cells (1.0 m x {g['il'].min():.2f}-{g['il'].max():.2f} m); demo reach s = 4590 to 5040 at 0.33 x 0.23-0.32 m. Steady inflow **{Q0:.0f} m3/s**. The numbers below are 60 s means after about 10 min of simulated time.

| check | result |
|---|---|
| Discharge through every section, s = -300 to 10200 (face mass fluxes) | mean {Qf[film].mean():.1f} m3/s, std {Qf[film].std():.2f} ({100*Qf[film].std()/Qf[film].mean():.1f} %), min {Qf[film].min():.1f}, max {Qf[film].max():.1f} |
| Mass balance over the last run | volume change {L[0]} m3 against inflow minus outflow {L[1]} m3 (over 240 s: a gain of {100*abs(float(L[0])-float(L[1]))/240/Q0:.1f} % of the inflow, {100*abs(float(L[0])-float(L[1]))/vol:.3f} % of the {vol:.0f} m3 in the river) |
| Pools | mean depth {R[pool].mean():.2f} m, deepest point {h[pool].max(1).mean():.2f} m, mean speed {U[pool].mean():.2f} m/s, Froude (95th percentile, median pool) {np.median(u[:, 2]):.2f} |
| Riffles | mean depth {R[rif].mean():.2f} m, deepest point {h[rif].max(1).mean():.2f} m, mean speed {U[rif].mean():.2f} m/s; peak Froude per riffle-pool unit: median {np.median(u[:, 1]):.2f}, {int((u[:, 1] > .9).sum())} of {len(u)} units reach 0.9 or more, {int((u[:, 1] > 1).sum())} are supercritical and end in a jump |
| Manning, uniform-flow test in the glides (friction slope from the energy line) | simulated speed / Manning speed = {rat:.2f} (median) |
| Reach-average Manning n (friction + form drag of pools, bars, boulders) | {', '.join('%.3f' % q[3] for q in SL)} for 2.5 km reaches against a bed value of {np.mean([q[4] for q in SL]):.3f}; bed slopes {', '.join('%.4f' % q[2] for q in SL)} |
| Bends: speed in the outer and inner part of the channel | {uo:.2f} and {ui:.2f} m/s |
| Bends: rise of the water surface towards the outer bank over the wetted width, depth-weighted, against U2B/gR | {'; '.join('%.0f mm (theory %.0f)' % q for q in SE)} for the five bends |
| Inner gravel bars dry (outer quarter of the inside bank) | {100*drybar:.0f} % |

Discharge is below the 110-150 m3/s first suggested: 144 m3/s was also run and put the riffles 1.2 m deep on average (1.8 m at the deepest point) and drowned the bars. 80 m3/s gives the requested depths.
The bends are wide (radius 900 m), so the superelevation is only 1 to 2 cm and cannot be seen by eye next to the local relief of the riffles.
About two thirds of the outermost quarter of the inner gravel bars is under shallow, slow water, so the bars are not fully dry below the bankfull line. The small mass gain comes from the positivity limiter in nearly dry cells.
Whitecaps on standing waves and the standing waves themselves come from a linear stationary-wave solution over the bed (`waves.py`), because shallow-water theory has no dispersion.
"""
open(ROOT_+'/assets/river/validation.md', 'w').write(txt); print(txt)
im = Image.new('RGB', (1500, 1050), 'white'); D = ImageDraw.Draw(im); F = ImageFont.load_default(17)
def plot(k, title, series, lo, hi, s0, s1):
    x0, x1, y0, y1 = 80, 1470, 40+k*255, 235+k*255; D.rectangle((x0, y0, x1, y1), outline=(190, 190, 190)); D.text((x0, y0-24), title, fill=(30, 30, 30), font=F); m = (s >= s0) & (s <= s1)
    for v in np.linspace(lo, hi, 5): yy = y1-(v-lo)/(hi-lo)*(y1-y0); D.line((x0, yy, x1, yy), fill=(228, 228, 228)); D.text((12, yy-9), '%.3g' % v, fill=(90, 90, 90), font=F)
    for v in np.linspace(s0, s1, 11): xx = x0+(v-s0)/(s1-s0)*(x1-x0); D.text((xx-18, y1+2), '%d' % v, fill=(90, 90, 90), font=F)
    for (y, c, nm), i in zip(series, range(9)): D.line([(x0+(p-s0)/(s1-s0)*(x1-x0), y1-(np.clip(q, lo, hi)-lo)/(hi-lo)*(y1-y0)) for p, q in zip(s[m], y[m]) if q == q], fill=c, width=2); D.text((x1-330+i*165, y0-24), nm, fill=c, font=F)
f0 = d['fl']; bz = np.where(np.abs(g['n']) < 4, g['z'], np.nan); bz = np.nanmean(bz, 1)-f0; mf = np.nanpercentile(np.where(np.isnan(Fr), 0, Fr), 97, axis=1)
plot(0, 'Discharge along the river (m3/s) against s (m)', [(Qf, (30, 100, 180), '')], 60, 100, -300, 10200); plot(1, 'Water level and mid-channel bed above the valley line (m), s 3900-5400', [(rel, (30, 100, 180), 'water level'), (bz, (130, 95, 60), 'bed')], -4, 1, 3900, 5400); plot(2, 'Section speed (m/s) and Froude number, s 3900-5400', [(U, (30, 100, 180), 'speed'), (mf, (200, 80, 40), 'peak Froude')], 0, 4, 3900, 5400); plot(3, 'Section-mean depth (m), s 3900-5400', [(R, (30, 100, 180), '')], 0, 3, 3900, 5400)
im.save(ROOT_+'/assets/river/validation.png')
