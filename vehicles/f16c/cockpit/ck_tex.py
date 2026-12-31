"""Original artwork for the F-16 cockpit: instrument dials, display pages, HUD symbology."""
import os as _os; ROOT_ = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))), 'film')
import math, os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from ck_lib import *
G = (92, 255, 128); CY = (70, 214, 240); WH = (236, 240, 236); AM = (255, 186, 50); K = (11, 12, 13); DW = (226, 230, 222)
P = lambda r, deg, cu=0, cv=0: (cu+r*math.sin(math.radians(deg)), cv+r*math.cos(math.radians(deg)))     # clock angle

def dials(A):
    D = {}
    def new(n, w, h, bg=K): L = A.label(w, h); L.rect(0, 0, w, h, 0, fill=bg); D[n] = L; return L
    def ticks(L, r, angs, ln, wd, col=DW):
        for a in angs: L.line([P(r, a), P(r-ln, a)], wd, col)
    # airspeed / Mach
    L = new('ias', 82, 82); kv = [(80, 40), (100, 56), (150, 88), (200, 130), (300, 178), (400, 222), (500, 262), (600, 298), (700, 328), (800, 354)]; f = lambda k: float(np.interp(k, *zip(*kv)))
    ticks(L, 39, [f(k) for k in range(100, 801, 50)], 6, .9); ticks(L, 39, [f(k) for k in range(80, 801, 10)], 3.4, .35)
    for k, t in ((150, '1.5'), (200, '2'), (300, '3'), (400, '4'), (500, '5'), (600, '6'), (700, '7'), (800, '8')): L.text(*P(29, f(k)), t, 6.2, DW)
    L.arc(0, 0, 21, 0, 360, .4, (120, 122, 118)); L.rect(0, 14.5, 17, 7, .4, fill=(4, 4, 4)); L.text(0, 14.5, '0.74', 4.6, DW); L.text(0, 6.5, 'MACH', 2.6, DW); L.text(0, -9, 'AIRSPEED', 2.6, DW); L.text(0, -13, 'KNOTS X100', 2.2, DW); L.line([P(39, f(800)-1), P(33, f(800)-1)], 1.6, (220, 40, 30)); D['ias_f'] = f
    # altimeter
    L = new('alt', 82, 82); ticks(L, 39, range(0, 360, 36), 6.5, 1.); ticks(L, 39, np.arange(0, 360, 7.2), 3.6, .4)
    for i in range(10): L.text(*P(29, i*36), str(i), 7, DW)
    L.rect(-13, 1, 21, 9., .5, fill=(3, 3, 3)); L.stripes(-20.7, 1, 4.6, 8.2, 1.6, DW, (3, 3, 3)); L.text(-15.6, 1, '0', 5.6, DW, FMB); L.text(-11.2, 1, '0', 5.6, DW, FMB); L.text(-6.2, 1, '18', 4., DW, FMB); L.rect(15, -11.5, 17, 6, .4, fill=(3, 3, 3)); L.text(15, -11.5, '2992', 4.2, DW, FM); L.text(0, 14, 'ALT', 3., DW); L.text(0, 10.5, '100 FT', 2.2, DW); L.text(-13, -11.5, 'PNEU', 2.6, (238, 120, 40)); L.text(0, -18, 'ELECT', 2.2, DW)
    # attitude ball, u = roll axis (yaw) wrapped, v = pitch, drawn 110 x 90 for +-60 x +-50 degrees
    def ball(n, w, h, sky, gnd, s=1.):
        L = new(n, w, h, sky); L.rect(0, -h/4, w, h/2, 0, fill=gnd); q = h/100.                  # mm per degree
        L.line([(-w/2, 0), (w/2, 0)], .9*s, WH)
        for p in range(-45, 50, 5):
            if p: l = (15 if p % 10 == 0 else 7)*s; L.line([(-l, p*q), (l, p*q)], .45*s, WH if p > 0 or gnd[0] < 60 else WH); 
            if p and p % 10 == 0: L.text(-l-4*s, p*q, str(abs(p)), 3.4*s, WH); L.text(l+4*s, p*q, str(abs(p)), 3.4*s, WH)
        for a in range(-60, 61, 10): L.line([(a*w/120, 0), (a*w/120, -3.5*s)], .5*s, WH)
        for a in (-40, -20, 20, 40): L.line([(0, 0), (math.tan(math.radians(a))*h/2, -h/2)], .35*s, (200, 190, 175))
    ball('ball', 110, 90, (112, 158, 188), (104, 58, 26)); ball('ball2', 66, 54, (150, 160, 166), (26, 26, 27), .7)
    # HSI
    L = new('hsi', 84, 84)
    for a in range(0, 360, 5): L.line([P(36, a), P(36-(5.2 if a % 10 == 0 else 3), a)], .7 if a % 10 == 0 else .4, DW)
    for a in range(0, 360, 30):
        t = {0: 'N', 90: 'E', 180: 'S', 270: 'W'}.get(a, str(a//10)); q = Image.new('L', (200, 200), 0); ImageDraw.Draw(q).text((100, 100), t, 255, font(FS, 6.4*1.36*L.k), 'mm'); q = q.rotate(-a, resample=Image.BICUBIC); x, y = L.P(*P(27, a)); L.im.paste((*DW, 255), (int(x-100), int(y-100)), q)
    for a in range(0, 360, 45): L.poly([P(37, a), P(41, a-2.6), P(41, a+2.6)], DW)
    for s in (-1, 1):
        for d in (5, 10): L.arc(s*d, 0, 1.1, 0, 360, .4)
    L.poly([(13, 7), (17, 7), (15, 11)], DW)
    # small round gauges
    def gauge(n, D_, lo, hi, a0, a1, maj, mnr, lab, title, sub_='', arcs=(), sz=5.):
        L = new(n, D_, D_); r = D_/2-1.2; f = lambda v: a0+(v-lo)/(hi-lo)*(a1-a0)
        for x0, x1, c in arcs: L.arc(0, 0, r, 90-f(x1), 90-f(x0), 1.5, c)
        ticks(L, r, [f(v) for v in np.arange(lo, hi+1e-6, mnr)], r*.11, .3); ticks(L, r, [f(v) for v in np.arange(lo, hi+1e-6, maj)], r*.20, .65)
        for v, t in lab: L.text(*P(r*.66, f(v)), t, sz, DW)
        L.text(0, r*.27, title, sz*.62, DW); L.text(0, -r*.38, sub_, sz*.46, DW); D[n+'_f'] = f
    gr, yl, rd = (60, 170, 80), (225, 175, 40), (205, 45, 32)
    gauge('oil', 38, 0, 100, 210, 510, 20, 10, [(v, str(v)) for v in range(0, 101, 20)], 'OIL', 'PSI', ((25, 65, gr), (12, 15, rd)), 4.6); gauge('noz', 40, 0, 100, 200, 460, 20, 5, [(v, str(v)) for v in range(0, 101, 20)], 'NOZ POS', '% OPEN', (), 4.6)
    gauge('rpm', 50, 0, 110, 180, 500, 10, 2, [(v, str(v)) for v in range(0, 111, 10) if v not in (10, 30)], 'RPM', 'PERCENT', ((70, 94, gr), (94, 95, rd)), 5.); gauge('ftit', 54, 2, 12, 190, 510, 1, .2, [(v, str(v)) for v in range(2, 13)], 'FTIT', '\u00b0C X100', ((9.3, 10.1, yl), (10.1, 10.3, rd)), 5.6)
    gauge('fuel', 62, 0, 42, 205, 515, 5, 1, [(v, str(v)) for v in range(0, 42, 5)], 'FUEL QTY', 'LBS X100', (), 6.); D['fuel'].rect(0, -17, 26, 8, .4, fill=(3, 3, 3)); D['fuel'].text(0, -17, '05200', 6, DW, FMB); D['fuel'].text(0, -23.5, 'TOTAL', 2.4, DW)
    for n, t in (('hyda', 'A'), ('hydb', 'B')): gauge(n, 34, 0, 4, 215, 505, 1, .2, [(v, str(v)) for v in range(5)], 'HYD PRESS', t, ((2.85, 3.25, gr),), 4.6)
    gauge('lox', 40, 0, 5, 200, 520, 1, .2, [(v, str(v)) for v in range(6)], 'LIQUID OXY', 'LITERS', ((0, .5, rd),), 4.8); gauge('cabin', 40, 0, 50, 180, 520, 10, 2, [(v, str(v)) for v in range(0, 51, 10)], 'CABIN PRESS', 'ALT X1000', (), 4.8); gauge('epu', 34, 0, 100, 200, 520, 20, 10, [(v, str(v)) for v in range(0, 101, 20)], 'EPU FUEL', '%', (), 4.)
    L = new('clock', 40, 40); ticks(L, 19, range(0, 360, 30), 4, .8); ticks(L, 19, range(0, 360, 6), 2., .3)
    for i in range(1, 13): L.text(*P(12.4, i*30), str(i), 4.4, DW)
    # vertical tapes: angle of attack, vertical velocity
    L = new('aoa', 26, 60); q = 60/40.
    for v in range(-10, 31): y = (v-8)*q; L.line([(-13, y), (-13+(8 if v % 5 == 0 else 4.5), y)], .7 if v % 5 == 0 else .35, DW); L.text(2, y, str(v), 5., DW) if v % 5 == 0 else None
    L.rect(9.5, (11-8)*q, 7, 4*q, 0, fill=(210, 160, 30)); L.rect(9.5, (13.6-8)*q, 7, 1.6*q, 0, fill=(200, 45, 35)); L.rect(9.5, (8.2-8)*q, 7, 1.6*q, 0, fill=(60, 170, 80))
    L = new('vvi', 26, 60)
    L.rect(0, -15, 26, 30, 0, fill=(30, 31, 32))
    for v in range(-12, 13): y = v*2.4; L.line([(13, y), (13-(8 if v % 5 == 0 else 4.5), y)], .7 if v % 5 == 0 else .35, DW); L.text(-4, y, f'{abs(v)/10:.1f}' if v else '0', 5., DW) if v % 5 == 0 else None
    # digit windows
    L = new('course', 18, 7, (3, 3, 3)); L.text(0, 0, '360', 5, DW, FMB); L = new('miles', 18, 7, (3, 3, 3)); L.text(0, 0, '012', 5, DW, FMB); L = new('flow', 34, 11, (3, 3, 3)); L.text(0, 0, '11200', 8, DW, FMB)
    L = new('compass', 60, 24)
    for i in range(-6, 7): x = i*5; L.line([(x, -12), (x, -12+(8 if i % 2 == 0 else 5))], .7, DW); L.text(x, 2.5, {-6: '33', 0: 'N', 6: '3'}.get(i, ''), 6.5, DW)
    # screw head and dark lens
    L = new('screw', 8, 8, (70, 71, 70)); L.dot(0, 0, 3.6, (92, 92, 90)); L.dot(-.3, .4, 2.6, (112, 112, 108))
    for a in (20, 110): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); L.line([(-2.3*c, -2.3*s), (2.3*c, 2.3*s)], .95, (8, 8, 8))
    return D

def _t(d, xy, t, sz, col, f=FMB, a='mm'): d.text(xy, t, col, font(f, sz), a)
def _osb(d, W, top=(), bot=(), left=(), right=(), sz=30, col=WH):
    s = W/1024
    for i in range(5):
        x = (172+i*170)*s
        for r, y in ((top, 34), (bot, 990)):
            if i < len(r) and r[i]:
                t = r[i]; inv = t[0] == '*'; t = t.lstrip('*')
                if inv: q = font(FMB, sz*s).getlength(t)/2+8*s; d.rectangle((x-q, (y-19)*s, x+q, (y+19)*s), fill=col)
                _t(d, (x, y*s), t, sz*s, (0, 0, 0) if inv else col)
        for r, x, a in ((left, 14, 'lm'), (right, 1010, 'rm')):
            if i < len(r) and r[i]: _t(d, (x*s, (172+i*170)*s), r[i], sz*s, col, a=a)
def mfd_map():
    """moving map, heading up, drawn from the film's own valley if it can be read"""
    W = 2048; n = 640
    try:
        import terrain3 as T; s0 = 5200.; x0, y0, tx, ty = (float(np.ravel(v)[0]) for v in T.frame(np.array([s0]), 0.)); u = np.linspace(-3600, 3600, n); U, Vv = np.meshgrid(u, -u); Vv = Vv+1500; X = x0+U*ty+Vv*tx; Y = y0-U*tx+Vv*ty; H = T.height(X, Y); o, s = T.locate(X, Y); riv = np.abs(o-T.centre(s)) < 38; path = [(float(a), float(b)) for a, b in zip(*[np.ravel(q) for q in T.frame(np.arange(s0-2600, s0+4600, 60.), 0.)[:2]])]
        R = [((a-x0)*ty-(b-y0)*tx, (a-x0)*tx+(b-y0)*ty) for a, b in path]
    except Exception as e:
        print('map fallback', e); r = np.random.default_rng(3); H = sum(np.asarray(Image.fromarray(r.random((k, k)).astype('f')).resize((n, n), Image.BICUBIC))*400/k*4 for k in (4, 8, 16, 32, 64)); riv = np.zeros((n, n), bool); R = [(0, v) for v in range(-2600, 4600, 60)]
    gy, gx = np.gradient(H, 7200/n); sh = np.clip(.62+(gx*.75-gy*.65)*-.62, .22, 1.25); q = np.clip((H-H.min())/(np.percentile(H, 98)-H.min()), 0, 1)[..., None]
    c = np.where(q < .25, np.array([.13, .24, .11])+q*4*np.array([.10, .06, .02]), np.where(q < .6, np.array([.23, .30, .13])+(q-.25)/.35*np.array([.16, .03, .03]), np.array([.39, .33, .16])+(q-.6)/.4*np.array([.10, .12, .16])))*sh[..., None]
    lv = np.floor(H/60.); ct = (lv != np.roll(lv, 1, 0)) | (lv != np.roll(lv, 1, 1)); c[ct] *= .74; c[riv] = (.06, .26, .46); im = Image.fromarray((np.clip(c, 0, 1)*205).astype('uint8')).resize((W, W), Image.BICUBIC); d = ImageDraw.Draw(im); k = W/7200.; Q = lambda a, b: (W/2+a*k, W/2-(b-1500)*k)
    for i in range(1, 8): d.line([(W*i/8, 0), (W*i/8, W)], (20, 40, 40), 2); d.line([(0, W*i/8), (W, W*i/8)], (20, 40, 40), 2)
    cx, cy = Q(0, 0)
    for r in (1500, 3000): q = r*k; d.ellipse((cx-q, cy-q, cx+q, cy+q), outline=(190, 235, 235), width=5)
    for a in range(0, 360, 90): e = math.radians(a); d.line([(cx+1500*k*math.sin(e), cy-1500*k*math.cos(e)), (cx+1650*k*math.sin(e), cy-1650*k*math.cos(e))], (190, 235, 235), 6)
    d.line([Q(*p) for p in R], (0, 0, 0), 20); d.line([Q(*p) for p in R], WH, 10, joint='curve')
    for i, j in enumerate(range(10, len(R), 26)):
        a, b = Q(*R[j]); q = 26; d.ellipse((a-q, b-q, a+q, b+q), (0, 0, 0), WH, 8) if i != 2 else d.rectangle((a-q, b-q, a+q, b+q), (0, 0, 0), AM, 9); _t(d, (a+58, b), str(i+3), 48, WH)
    for s in (-1, 1): d.line([(cx, cy), (cx+s*W*.52, cy-W*.60)], CY, 6)
    d.line([(cx, cy-70), (cx, cy+64)], CY, 13); d.line([(cx-62, cy-8), (cx+62, cy-8)], CY, 13); d.line([(cx-28, cy+54), (cx+28, cy+54)], CY, 11)
    for x0, y0, x1, y1 in ((0, 0, W, 76), (0, W-76, W, W), (0, 280, 128, 420), (W-150, 640, W, 1060)): d.rectangle((x0, y0, x1, y1), (4, 8, 9))
    _osb(d, W, ('DEP', 'DCPL', 'NORM', 'MAP', 'CNTL'), ('SWAP', '*HSD', 'SMS', 'TGP', 'DCLT'), ('15',), ('', 'FZ', 'STP', '5', '')); _t(d, (170, 1700), '360', 46, CY); _t(d, (170, 1640), '486', 46, CY); im.save(TX+'mfd_map.png')
def mfd_stores():
    W = 2048; im = Image.new('RGB', (W, W), (3, 7, 9)); d = ImageDraw.Draw(im); m = lambda x, y, t, c=G, s=52: _t(d, (x, y), t, s, c)
    # planform outline
    pf = [(1024, 330), (1050, 470), (1064, 640), (1110, 800), (1130, 900), (1500, 1130), (1500, 1215), (1140, 1230), (1132, 1330), (1290, 1450), (1290, 1510), (1110, 1500), (1080, 1560)]; pts = pf+[(2048-x, y) for x, y in pf[::-1]]; d.line(pts+[pts[0]], (40, 120, 66), 7, joint='curve')
    for x, y, a, b in ((1024, 640, 'M56A3', '510 GUN'), (300, 1100, '1 AIM120', ''), (1748, 1100, '1 AIM120', '')):
        q = 190; d.rectangle((x-q, y-44, x+q, y+(84 if b else 44)), (3, 7, 9), G, 6); m(x, y, a); m(x, y+56, b, G, 42) if b else None
    m(1024, 1760, 'RDY', WH, 64); d.rectangle((930, 1716, 1118, 1806), outline=WH, width=6); m(1024, 1010, 'M .74', CY, 48); m(1024, 1075, '7.1 G', CY, 48)
    _osb(d, W, ('*INV', 'A-A', '', 'S-J', 'E-J'), ('SWAP', 'HSD', '*SMS', 'TGP', 'DCLT'), ('', 'GUN', '', '', ''), ('CLR', '', '', '', ''), col=(120, 255, 150)); im.save(TX+'mfd_stores.png')
def mfd_radar():
    W = 1024; im = Image.new('RGB', (W, W), (2, 5, 8)); d = ImageDraw.Draw(im); r = np.random.default_rng(4); d.line([(512, 70), (512, 950)], (50, 90, 200), 5)
    for y in range(180, 900, 180): d.line([(940, y), (975, y)], WH, 4)
    d.line([(300, 512), (460, 512)], CY, 5); d.line([(564, 512), (724, 512)], CY, 5)
    for x, y in ((452, 260), (560, 330), (620, 300)): d.rectangle((x-11, y-11, x+11, y+11), WH); d.line([(x, y-11), (x+4, y-44)], WH, 4)
    d.ellipse((422, 230, 482, 290), outline=AM, width=5); _t(d, (452, 318), '21', 28, AM); d.line([(486, 420), (486, 470)], WH, 5); d.line([(538, 420), (538, 470)], WH, 5); _osb(d, W, ('CRM', 'RWS', 'NORM', 'OVRD', 'CNTL'), ('SWAP', '*FCR', 'HSD', 'SMS', 'DCLT'), ('40', 'A 6', 'B 4'), ('', '1', '2', '3')); im.save(TX+'mfd_radar.png')
def mfd_engine():
    W = 1024; im = Image.new('RGB', (W, W), (3, 7, 9)); d = ImageDraw.Draw(im)
    for i, (t, v, u) in enumerate((('RPM', 94, '%'), ('NOZ', 18, '%'), ('FTIT', 890, 'C'), ('OIL', 52, 'PSI'))):
        x, y = 290+(i % 2)*444, 330+(i//2)*370; f = v/(1000 if v > 100 else 100); d.arc((x-140, y-140, x+140, y+140), 135, 405, (50, 90, 80), 12); d.arc((x-140, y-140, x+140, y+140), 135, 135+270*f, G if f < .93 else AM, 20); _t(d, (x, y), str(v), 74, WH); _t(d, (x, y+62), u, 30, CY); _t(d, (x, y+128), t, 40, WH)
    _osb(d, W, ('*ENG', 'FUEL', 'HYD', 'ELEC', 'ECS'), ('SWAP', 'HSD', 'SMS', '*ENG', 'DCLT')); im.save(TX+'mfd_engine.png')
def ded():
    im = Image.new('RGB', (1344, 392), (3, 5, 3)); d = ImageDraw.Draw(im); c = (196, 255, 70)
    for i, t in enumerate((' UHF  292.30  STPT * 6 ', ' VHF    10    14:06:44 ', ' M1 3 C  6400  MAN T 75X', '    B 360   HSD 012     ')): d.text((24, 22+i*90), t, c, font(FMB, 72))
    x = 24+font(FMB, 72).getlength(' UHF  292.30  STPT ')+22; d.rectangle((x-24, 22, x+26, 100), fill=(3, 5, 3)); d.polygon([(x, 28), (x-15, 56), (x+15, 56)], c); d.polygon([(x, 92), (x-15, 64), (x+15, 64)], c); im.save(TX+'ded.png')
def rwr():
    W = 1024; im = Image.new('RGB', (W, W), (4, 16, 8)); d = ImageDraw.Draw(im); dg = (26, 105, 48); y, x = np.mgrid[0:W, 0:W]; q = np.hypot(x-512, y-512)/512; a = np.zeros((W, W, 3)); a[..., 0], a[..., 1], a[..., 2] = 5*(1.3-q), 30*(1.25-q), 13*(1.25-q); im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); d = ImageDraw.Draw(im)
    for r in (150, 330, 470): d.ellipse((512-r, 512-r, 512+r, 512+r), outline=dg, width=4)
    for i in range(24): e = math.radians(i*15); d.line([(512+470*math.sin(e), 512-470*math.cos(e)), (512+(438 if i % 3 else 415)*math.sin(e), 512-(438 if i % 3 else 415)*math.cos(e))], dg, 5)
    d.line([(512, 470), (512, 554)], G, 6); d.line([(470, 512), (554, 512)], G, 6)
    im.save(TX+'rwr.png')
# HUD: angles in radians from the pilot's eye; image covers HA wide, centred HC below the horizon
HA, HC = .30, -.040
def example():
    """one moment of the film for the still model: over the pilot's shoulder, 1.2 s in"""
    import instruments; return instruments.state('04', 1.2)
def hud(): import live; live.hud(example()).save(TX+'hud_symbols.png')
def live_sheet(): import live, instruments; live.panel(example(), instruments.ROUTE).save(TX+'live.png')
def pages(force=False):
    for n, f in (('mfd_map', mfd_map), ('mfd_stores', mfd_stores), ('mfd_radar', mfd_radar), ('mfd_engine', mfd_engine), ('ded', ded), ('rwr', rwr), ('hud_symbols', hud), ('live', live_sheet)):
        if force or not os.path.exists(TX+n+'.png'): f()
if __name__ == '__main__':
    sys.path.insert(0, ROOT_); import time; t = time.time(); pages(True); A = Atlas('dials', 4096, 12.); dials(A); A.save(); print(round(time.time()-t, 1))
