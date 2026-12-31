"""Painted pattern atlases (seams, stitches, wash), weave tiles and decals. All original."""
import os as _os; ROOT_ = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))), 'film')
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter, distance_transform_edt, zoom
HERE = os.path.dirname(os.path.abspath(__file__)); TX = HERE+'/tex/'; os.makedirs(TX, exist_ok=True)
RT, RA, RL = .165, .055, .075                      # nominal radii that turn angles into metres
BOX = {'t': (.01, .01, 1.04, .80, -.15), 'a': (1.06, .01, .346, .56, -.03), 'l': (1.417, .01, .472, .92, .10)}   # x, y, width, height, lowest U
SIZE = (1.90, .94)
def uvm(r, U, W):
    """atlas position in metres for region r (0 torso, 1/2 arms, 3/4 legs; the left limbs are mirrored)"""
    U = np.asarray(U, float); W = np.asarray(W, float); W = np.where((r == 2) | (r == 4), -W, W); k = np.where(r == 0, 0, np.where(r < 3, 1, 2)); B = np.array([BOX['t'], BOX['a'], BOX['l']])[k]; R = np.array([RT, RA, RL])[k]; return B[..., 0]+(W+np.pi)*R, B[..., 1]+U-B[..., 4]
class Sheet:
    def __init__(s, size, ppm, seed=0):
        s.p = ppm; s.w, s.h = int(size[0]*ppm), int(size[1]*ppm); s.H = Image.new('L', (s.w, s.h), 128); s.S = Image.new('L', (s.w, s.h), 0); s.M = Image.new('L', (s.w, s.h), 0); s.dH = ImageDraw.Draw(s.H); s.dS = ImageDraw.Draw(s.S); s.dM = ImageDraw.Draw(s.M); s.r = np.random.default_rng(seed)
    def px(s, P): P = np.atleast_2d(P); return [(float(x*s.p), float(s.h-1-y*s.p)) for x, y in P]
    def dense(s, P, d):
        P = np.array(P, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.arange(0, L[-1]+1e-9, d); Q = np.stack([np.interp(u, L, P[:, k]) for k in (0, 1)], 1); T = np.gradient(Q, axis=0) if len(Q) > 1 else np.array([[1., 0]]); T /= np.maximum(np.hypot(*T.T)[:, None], 1e-9); return Q, T
    def stitch(s, P, off=0., dash=.0026, gap=.0011, w=.0008):
        Q, T = s.dense(P, dash+gap); N = np.stack([-T[:, 1], T[:, 0]], 1); Q = Q+N*off
        for q, t in zip(Q, T): j = s.r.normal(0, .00008, 2); a = s.px([q-t*dash/2+j, q+t*dash/2+j]); s.dH.line(a, fill=112, width=max(1, round(w*2.2*s.p))); s.dS.line(a, fill=int(s.r.uniform(170, 255)), width=max(1, round(w*s.p)))
    def seam(s, P, lap=.010, rows=(.0022, .0078), lift=26):
        """lapped seam: a raised strip with a crisp edge and stitch rows"""
        Q, T = s.dense(P, .004); N = np.stack([-T[:, 1], T[:, 0]], 1); s.dH.polygon(s.px(np.vstack([Q, (Q+N*lap)[::-1]])), fill=128+lift); s.dH.line(s.px(Q-N*.0004), fill=70, width=max(1, round(.0011*s.p))); s.dM.line(s.px(Q+N*lap/2), fill=255, width=max(1, round(.004*s.p)))
        for r in rows: s.stitch(P, r)
    def panel(s, poly, lift=30, inset=(.0025, .0085)):
        P = np.array(poly, float); s.dH.polygon(s.px(P), fill=128+lift); c = np.vstack([P, P[:1]]); s.dH.line(s.px(c), fill=72, width=max(1, round(.0010*s.p))); s.dM.line(s.px(c), fill=255, width=max(1, round(.004*s.p))); a = .5*np.sum(P[:, 0]*np.roll(P[:, 1], -1)-np.roll(P[:, 0], -1)*P[:, 1]); g = 1 if a > 0 else -1
        for i in range(len(P)):
            for o in inset: q0, q1 = P[i], P[(i+1) % len(P)]; t = (q1-q0)/np.hypot(*(q1-q0)); s.stitch([q0+t*o, q1-t*o], g*o)
    def zipper(s, P, w=.005):
        Q, T = s.dense(P, .0022); N = np.stack([-T[:, 1], T[:, 0]], 1); s.dH.line(s.px(Q), fill=88, width=round(w*2.6*s.p)); s.dS.line(s.px(Q), fill=0, width=round(w*s.p)); s.dM.line(s.px(Q), fill=0, width=round(w*2*s.p))
        for i, (q, n) in enumerate(zip(Q, N)): s.dH.line(s.px([q-n*w*.42*(i % 2 == 0), q+n*w*.42*(i % 2 == 1)]), fill=190, width=max(1, round(.0013*s.p)))
        s.stitch(P, w*1.7); s.stitch(P, -w*1.7)
    def save(s, name, pucker=1., wash=1.):
        f = 4; m = np.asarray(s.M.resize((s.w//f, s.h//f), Image.BILINEAR)) > 40; d = distance_transform_edt(~m)*f/s.p; n = lambda a: gaussian_filter(s.r.standard_normal(m.shape), a, mode='wrap'); u = lambda x: x/x.std(); pk = (u(n(.0035*s.p/f))*.65+u(n(.0016*s.p/f))*.5)*np.exp(-d/.0085)*16*pucker+u(n(.012*s.p/f))*2.2; low = u(n(.030*s.p/f))*.075+u(n(.006*s.p/f))*.05; W = .5+wash*(low+.20*np.exp(-(d/.0022)**2)-.10*np.exp(-((d-.006)/.004)**2))
        up = lambda x: np.asarray(Image.fromarray(x.astype(np.float32)).resize((s.w, s.h), Image.BICUBIC)); H = np.asarray(s.H.filter(ImageFilter.GaussianBlur(.00045*s.p)), np.float32)+up(pk); im = np.stack([np.clip(H, 0, 255), np.asarray(s.S), np.clip(up(W)*255, 0, 255)], -1).astype(np.uint8); Image.fromarray(im).save(TX+name+'.png'); return TX+name+'.png'
def suit_sheet(ppm=3200):
    s = Sheet(SIZE, ppm, 3); t = lambda x, u: tuple(float(a) for a in uvm(np.array(0), u, x/RT)); a = lambda w, u: tuple(float(q) for q in uvm(np.array(1), u, w)); l = lambda w, u: tuple(float(q) for q in uvm(np.array(3), u, w)); H = np.pi*RT
    s.seam([t(-H+.002, .478), t(H-.002, .478)]); s.seam([t(-H+.002, .205), t(H-.002, .205)], .030, (.002, .010, .020, .028), 34)
    for g in (-1, 1): s.seam([t(g*.262, -.1), t(g*.262, .60)]); s.seam([t(g*.016, .20), t(g*.016, .60)], .012*1); s.zipper([t(g*.070, .445), t(g*.150, .335)]); s.panel([t(g*.062, .455), t(g*.080, .460), t(g*.163, .340), t(g*.145, .330)][::g], 14)
    s.zipper([t(0, .19), t(0, .60)], .006); s.seam([t(0, -.15), t(0, .18)])
    s.seam([a(-np.pi, .012), a(np.pi, .012)]); s.seam([a(-np.pi+.04, -.03), a(-np.pi+.04, .52)]); s.seam([a(1.05, .012), a(1.05, .43)]); s.seam([a(-1.9, .012), a(-1.9, .43)]); s.seam([a(-np.pi, .428), a(np.pi, .428)], .034, (.002, .012, .022, .032), 40); s.panel([a(-.2, .425), a(1.0, .425), a(1.0, .465), a(-.2, .465)], 34)
    s.panel([a(-.95, .11), a(.55, .11), a(.55, .235), a(-.95, .235)], 26); s.zipper([a(-.80, .222), a(.40, .222)])
    for g in (-1.57, 1.57, 3.05): s.seam([l(g, .10), l(g, 1.)])
    s.panel([l(-.7, .62), l(.7, .62), l(.7, .84), l(-.7, .84)], 26); s.zipper([l(-.55, .825), l(.55, .825)]); return s.save('suit')
def gsuit_sheet(ppm=2200):
    s = Sheet(SIZE, ppm, 5); t = lambda x, u: tuple(float(a) for a in uvm(np.array(0), u, x/RT)); l = lambda w, u: tuple(float(q) for q in uvm(np.array(3), u, w)); H = np.pi*RT
    s.seam([t(-H, .165), t(H, .165)], .014, (.002, .012), 30); s.zipper([t(.105, -.02), t(.105, .18)], .008)
    for x in (-.115, .06): s.seam([t(x, -.02), t(x, .165)])
    s.panel([t(-.105, .015), t(.050, .015), t(.050, .150), t(-.105, .150)], 20)
    s.zipper([l(-.55, .14), l(-.55, .43)], .008); s.zipper([l(-.35, .60), l(-.35, .945)], .008)
    for g in (-1.15, .75, 2.4): s.seam([l(g, .1), l(g, .96)])
    s.panel([l(.80, .205), l(1.9, .205), l(1.9, .40), l(.80, .40)], 24); s.panel([l(.0, .63), l(1.5, .63), l(1.5, .86), l(.0, .86)], 24); s.seam([l(-np.pi, .425), l(np.pi, .425)], .010); s.seam([l(-np.pi, .605), l(np.pi, .605)], .010); s.seam([l(-np.pi, .935), l(np.pi, .935)], .012); return s.save('gsuit')
def lpu_sheet(L=.74, W=.12, ppm=4200):
    s = Sheet((L, W), ppm, 7); f = lambda u, v: (u, W/2+v)
    for v in (-.0455, .0455): s.seam([f(0, v-.004), f(L, v-.004)], .008, (.0018, .0062), 26)
    s.seam([f(.30, -.045), f(.30, .045)], .012); s.seam([f(.60, -.045), f(.60, .045)], .012); return s.save('lpu', .9, .8)
def pouch_sheet(ppm=3000):
    s = Sheet((.2, .2), ppm, 9); s.panel([(.02, .02), (.18, .02), (.18, .18), (.02, .18)], 14); s.panel([(.015, .105), (.185, .105), (.185, .185), (.015, .185)], 40); return s.save('pouch', .8)
def weave(name, n, kind, S=512):
    """height tile: n threads across; twill (2/1 diagonal) or plain"""
    y, x = np.mgrid[0:S, 0:S]/S*n; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x-i-.5, y-j-.5; up = ((i+j) % 3 != 0) if kind == 'twill' else ((i+j) % 2 == 0); warp = np.sqrt(np.maximum(1-(fx*1.9)**2, 0)); weft = np.sqrt(np.maximum(1-(fy*1.9)**2, 0)); h = np.where(up, .55*warp+.45*(1-.5*np.abs(fy)), .40*weft); rng = np.random.default_rng(1); a = 1+.10*rng.standard_normal(n)[i % n]+.10*rng.standard_normal(n)[j % n]; h = gaussian_filter(h*a, 1.4, mode='wrap')+.05*gaussian_filter(rng.standard_normal((S, S)), 1.2, mode='wrap'); h = (h-h.min())/(h.max()-h.min()); Image.fromarray((h*255).astype(np.uint8)).save(TX+name+'.png'); return TX+name+'.png'
def font(sz, b=True): return ImageFont.truetype(ROOT_+'/fonts/DejaVuSans%s.ttf' % ('-Bold' if b else ''), sz)
def threads(im, seed=0, amt=26, ang=None):
    """embroidery look: short satin-stitch streaks"""
    a = np.asarray(im, np.float32); g = np.random.default_rng(seed).standard_normal(a.shape[:2]); g = gaussian_filter(g, (1.0, 5.)); g = g/g.std(); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]; s = np.sin(y*2*np.pi/5.); return Image.fromarray(np.clip(a+(g*.5+s*.55)[..., None]*amt*.5, 0, 255).astype(np.uint8))
def nametape():
    W, H = 1400, 480; im = Image.new('RGB', (W, H), (66, 72, 44)); d = ImageDraw.Draw(im); d.rounded_rectangle((14, 14, W-15, H-15), 30, outline=(26, 28, 20), width=16); f = font(210); b = d.textbbox((0, 0), 'VIPER 16', font=f); d.text(((W-b[2]-b[0])/2, 78-b[1]), 'VIPER 16', font=f, fill=(168, 152, 104))
    cx, cy = W/2, 372; d.polygon([(cx-250, cy+6), (cx-60, cy-14), (cx, cy-46), (cx+60, cy-14), (cx+250, cy+6), (cx+60, cy+20), (cx, cy+46), (cx-60, cy+20)], outline=(168, 152, 104), fill=(66, 72, 44), width=9); d.ellipse((cx-22, cy-22, cx+22, cy+22), fill=(168, 152, 104)); im = threads(im, 1, 30); im.save(TX+'nametape.png'); return TX+'nametape.png'
def mountain():
    S = 1100; im = Image.new('RGB', (S, S), (28, 32, 28)); d = ImageDraw.Draw(im); c = S/2; d.ellipse((6, 6, S-7, S-7), fill=(24, 27, 24)); d.ellipse((44, 44, S-45, S-45), fill=(168, 118, 48)); d.ellipse((62, 62, S-63, S-63), fill=(38, 58, 82)); M = Image.new('L', (S, S), 0); ImageDraw.Draw(M).ellipse((170, 170, S-171, S-171), fill=255); sc = Image.new('RGB', (S, S), (196, 122, 60)); q = ImageDraw.Draw(sc)
    for i, col in enumerate(((214, 150, 78), (204, 132, 66), (190, 112, 60), (166, 92, 60))): q.rectangle((0, 170+i*70, S, S), fill=col)
    q.ellipse((c+40, 280, c+190, 430), fill=(240, 214, 150)); q.polygon([(120, 760), (360, 430), (470, 560), (610, 330), (820, 640), (1000, 800), (1000, 1000), (120, 1000)], fill=(46, 60, 74)); q.polygon([(610, 330), (690, 448), (640, 470), (615, 520), (580, 455), (548, 432)], fill=(226, 230, 230)); q.polygon([(360, 430), (412, 490), (372, 510), (350, 540), (318, 488)], fill=(226, 230, 230)); q.polygon([(610, 330), (820, 640), (900, 720), (700, 800), (640, 560)], fill=(33, 44, 56)); q.polygon([(80, 800), (380, 660), (620, 780), (1020, 690), (1020, 1050), (80, 1050)], fill=(58, 78, 50))
    for k in range(5): q.line([(520-k*46, 1000), (560-k*10, 870), (640+k*4, 790)], fill=(150, 176, 190), width=16)
    im.paste(sc, (0, 0), M); d.ellipse((166, 166, S-167, S-167), outline=(168, 118, 48), width=16); f = font(84)
    def arc(txt, r, a0, fl):
        ws = [d.textlength(ch, font=f)+7 for ch in txt]; tot = sum(ws); a = a0-(1 if fl else -1)*(-tot/2)/r if False else a0+(tot/2/r if fl else -tot/2/r)
        for ch, w in zip(txt, ws):
            m = a+(-w/2/r if fl else w/2/r); g = Image.new('L', (150, 150), 0); ImageDraw.Draw(g).text((75, 75), ch, font=f, fill=255, anchor='mm'); g = g.rotate(-np.degrees(m)+(180 if fl else 0), resample=Image.BICUBIC); x, y = c+r*np.sin(m), c-r*np.cos(m); im.paste((232, 214, 160), (int(x-75), int(y-75)), g); a += (-w/r if fl else w/r)
    arc('RIDGE RUNNERS', 428, 0., False); arc('LOW · FAST', 428, np.pi, True); im = threads(im, 2, 34); im.save(TX+'mountain.png'); return TX+'mountain.png'
def card():
    W, H = 1000, 1400; im = Image.new('RGB', (W, H), (226, 224, 210)); d = ImageDraw.Draw(im); f, g = font(46), font(30, False); d.rectangle((30, 30, W-31, H-31), outline=(40, 40, 40), width=5); d.text((60, 52), 'VALLEY RUN', font=f, fill=(25, 25, 25)); d.text((650, 60), 'VIPER 16', font=font(38), fill=(25, 25, 25)); y = 130; rng = np.random.default_rng(8)
    for i, r in enumerate([('PT', 'HDG', 'DIST', 'SPD', 'ALT')]+[(str(k+1), '%03d' % rng.integers(0, 360), '%.1f' % rng.uniform(.6, 2.4), '%d' % rng.integers(460, 540), '%d' % (rng.integers(2, 8)*100)) for k in range(9)]):
        for k, q in enumerate(r): d.text((70+k*180, y+10), q, font=g, fill=(25, 25, 25))
        d.line((30, y+58, W-31, y+58), fill=(90, 90, 90), width=2); y += 58
    d.rectangle((60, y+30, W-61, H-160), fill=(206, 214, 190)); x = np.linspace(80, W-80, 90); c = y+30+(H-190-y)/2
    for k in range(-7, 8): d.line([(a, c+k*30+60*np.sin(a/120.)+14*np.sin(a/37.+k)) for a in x], fill=(150, 130, 96), width=2)
    d.line([(a, c+60*np.sin(a/120.)) for a in x], fill=(60, 110, 160), width=12); d.line([(a, c-16+52*np.sin(a/120.+.08)) for a in x], fill=(20, 20, 20), width=5); d.text((60, H-140), 'BRIDGE  4.8   BINGO 3.2', font=f, fill=(150, 30, 24)); im.save(TX+'card.png'); return TX+'card.png'
if __name__ == '__main__':
    import time; t = time.time(); suit_sheet(); gsuit_sheet(); lpu_sheet(); pouch_sheet(); weave('twill', 24, 'twill'); weave('plain', 16, 'plain'); nametape(); mountain(); card(); print(time.time()-t)
    I = [Image.open(TX+k+'.png').convert('RGB') for k in ('suit', 'mountain', 'nametape', 'card')]; S = Image.new('RGB', (1600, 1100)); S.paste(I[0].resize((1600, 780)), (0, 0)); [S.paste(m.resize((int(320*m.width/m.height), 320)), (10+k*500, 782)) for k, m in enumerate(I[1:])]; S.save(HERE+'/cache/tex.png')
