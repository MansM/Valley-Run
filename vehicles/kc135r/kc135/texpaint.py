"""Paints every texture from code: base colour, ORM (occlusion/roughness/metal) and normal.

Normal maps are OpenGL style (+Y). Unreal wants the green channel flipped; the
import script sets that flag."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import spec as S
from . import airframe as A

HULL = np.array([116, 124, 130], float)
DARK, BLACK, WHITE = (62, 67, 71), (24, 25, 27), (214, 216, 214)
RNG = np.random.default_rng(135)

GLYPHS = {
    'A': [[(0, 0), (0, 5), (1, 6), (3, 6), (4, 5), (4, 0)], [(0, 2.6), (4, 2.6)]],
    'C': [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1)]],
    'E': [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3.1), (3, 3.1)]],
    'F': [[(4, 6), (0, 6), (0, 0)], [(0, 3.1), (3, 3.1)]],
    'I': [[(0, 0), (0, 6)]],
    'O': [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0), (0, 1)]],
    'R': [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    'S': [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    'U': [[(0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6)]],
    '.': [[(0, 0), (0, 0.4)]],
    '0': [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0), (0, 1)]],
    '1': [[(0, 4.8), (1.2, 6), (1.2, 0)]],
    '3': [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1.5, 3)], [(3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    '5': [[(4, 6), (0, 6), (0, 3.4), (3, 3.4), (4, 2.4), (4, 1), (3, 0), (1, 0), (0, 1)]],
}


def text_mask(txt, px):
    """Block lettering as an 8-bit mask, cap height px."""
    k = px / 7.0
    w = [(0 if c == ' ' else max(x for s in GLYPHS[c] for x, _ in s)) + (2.4 if c != ' ' else 3.0) for c in txt]
    im = Image.new('L', (int((sum(w) + 0.6) * k) + 2, int(7.0 * k) + 2), 0)
    d = ImageDraw.Draw(im)
    x = 0.6
    for c, a in zip(txt, w):
        for st in GLYPHS.get(c, []):
            pts = [((x + p + 0.1) * k, (6.5 - q) * k) for p, q in st]
            d.line(pts, fill=255, width=max(1, int(1.15 * k)), joint='curve')
            for e in (pts[0], pts[-1]):
                r = 0.57 * k
                d.rectangle([e[0] - r, e[1] - r, e[0] + r, e[1] + r], fill=255)
        x += a
    return np.asarray(im, np.float32) / 255


def insignia_mask(px):
    """Low-visibility star and bars, one tone. px = disc diameter."""
    r = px / 2
    W, H = int(px * 2.25), int(px * 1.1)
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    cx, cy, w = W / 2, H / 2, max(2, int(px * 0.045))
    d.rectangle([cx - 2 * r, cy - r / 2, cx + 2 * r, cy + r / 2], outline=255, width=w)
    d.rectangle([cx - 2 * r + w * 2, cy - r / 12, cx + 2 * r - w * 2, cy + r / 12], fill=170)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    st = [(cx + r * 0.96 * k * math.sin(i * math.pi / 5), cy - r * 0.96 * k * math.cos(i * math.pi / 5))
          for i in range(10) for k in [1 if i % 2 == 0 else 0.382]]
    d.polygon(st, fill=0)
    return np.asarray(im, np.float32) / 255


def flag(px):
    im = Image.new('RGB', (int(px * 1.9), px), (178, 60, 66))
    d = ImageDraw.Draw(im)
    for i in range(1, 13, 2):
        d.rectangle([0, i * px / 13, px * 2, (i + 1) * px / 13 - 1], fill=(222, 222, 222))
    d.rectangle([0, 0, px * 0.76, 7 * px / 13], fill=(52, 60, 98))
    for r in range(5):
        for c in range(6):
            x, y = px * (0.07 + 0.125 * c), px * (0.06 + 0.105 * r)
            d.ellipse([x - 1.4, y - 1.4, x + 1.4, y + 1.4], fill=(222, 222, 222))
    return np.asarray(im, np.float32)


def fbm(h, w, cell, octaves=4, gain=0.5, ar=1.0):
    """Fractal noise roughly in -1..1. cell = feature size in px, ar stretches along x."""
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        c = max(1.0, cell / 2 ** o)
        g = RNG.standard_normal((max(2, int(h / c) + 2), max(2, int(w / (c * ar)) + 2))).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))
        tot += amp
        amp *= gain
    return out / tot


class Canvas:
    """Colour, height, roughness and metal layers in texture space."""

    def __init__(self, w, h, base=HULL, mottle=1.0):
        self.w, self.h = w, h
        n = fbm(h, w, 260, 5) * 5.0 * mottle + fbm(h, w, 26, 2) * 1.6 * mottle
        self.rgb = np.empty((h, w, 3), np.float32)
        self.rgb[:] = base
        self.rgb += n[..., None]
        self.height = np.zeros((h, w), np.float32)
        self.rough = 0.50 + 0.035 * fbm(h, w, 90, 4)
        self.metal = np.zeros((h, w), np.float32)

    def blend(self, mask, rgb, sl=(slice(None), slice(None)), rough=None, metal=None):
        m = np.clip(mask, 0, 1)
        self.rgb[sl] += (np.asarray(rgb, np.float32) - self.rgb[sl]) * m[..., None]
        for lay, val in ((self.rough, rough), (self.metal, metal)):
            if val is not None:
                lay[sl] += (val - lay[sl]) * m

    def groove(self, mask, sl=(slice(None), slice(None)), dark=0.34, depth=1.0):
        self.rgb[sl] *= (1 - dark * mask)[..., None]
        self.height[sl] -= depth * mask

    def save(self, folder, name, strength=1.6):
        rgb = np.clip(self.rgb, 0, 255).astype(np.uint8)
        Image.fromarray(rgb).save(os.path.join(folder, f'T_{name}_BC.png'), optimize=True)
        H = np.pad(self.height, 1, mode='edge')         # light 1-2-1 blur softens the grooves
        H = (H[:-2] + 2 * H[1:-1] + H[2:]) / 4
        H = (H[:, :-2] + 2 * H[:, 1:-1] + H[:, 2:]) / 4
        gx = np.zeros_like(H); gy = np.zeros_like(H)
        gx[:, 1:-1] = (H[:, 2:] - H[:, :-2]) / 2
        gy[1:-1] = (H[:-2] - H[2:]) / 2             # image rows run down, V runs up
        n = np.stack([-gx * strength, -gy * strength, np.ones_like(H)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        Image.fromarray(np.round(n * 127.5 + 127.5).astype(np.uint8)).save(
            os.path.join(folder, f'T_{name}_N.png'), optimize=True)
        orm = np.stack([np.ones_like(H), np.clip(self.rough, 0.05, 1), np.clip(self.metal, 0, 1)], -1)
        im = Image.fromarray(np.round(orm * 255).astype(np.uint8))
        im.resize((self.w // 2, self.h // 2), Image.BOX).save(os.path.join(folder, f'T_{name}_ORM.png'), optimize=True)


def sample(sheet, x, y):
    """Bilinear lookup of a 2-D sheet, zero outside."""
    h, w = sheet.shape[:2]
    x0, y0 = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    ok = (x0 >= 0) & (y0 >= 0) & (x0 < w - 1) & (y0 < h - 1)
    x0, y0 = np.where(ok, x0, 0), np.where(ok, y0, 0)
    fx, fy = (x - x0).astype(np.float32), (y - y0).astype(np.float32)
    r = (sheet[y0, x0] * (1 - fx) * (1 - fy) + sheet[y0, x0 + 1] * fx * (1 - fy)
         + sheet[y0 + 1, x0] * (1 - fx) * fy + sheet[y0 + 1, x0 + 1] * fx * fy)
    return r * ok


# --------------------------------------------------------------------- fuselage
def paint_fuselage(folder, W=8192, H=2048):
    c = Canvas(W, H)
    fs = S.NOSE_FS + (np.arange(W) + 0.5) / W * (S.TAIL_FS - S.NOSE_FS)
    phi = (np.arange(H) + 0.5) / H * 2 * math.pi
    ppm = W / (S.TAIL_FS - S.NOSE_FS)
    col = lambda f: (f - S.NOSE_FS) * ppm

    # position maps, evaluated coarsely and upsampled
    q = 8
    fc, pc = np.linspace(fs[0], fs[-1], W // q), np.linspace(phi[0], phi[-1], H // 2)
    P = A.fus_point(fc[None, :], pc[:, None])
    up = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((W, H), Image.BILINEAR))
    BL, WL = up(P[..., 1]), up(P[..., 2])
    FS = np.broadcast_to(fs[None, :].astype(np.float32), (H, W))

    # panel joints
    line = lambda a, at, half: np.clip(1.2 - np.abs(a - at) / half, 0, 1)
    ring = np.zeros(W, np.float32)
    for f in [4.22, 5.9, 7.9, 10.4, 13.7, 16.2, 18.6, 21.0, 24.0, 26.6, 29.2, 31.6, 34.0, 36.4, 38.6, 40.6, 42.1]:
        ring = np.maximum(ring, line(fs, f, 0.0075))
    c.groove(np.broadcast_to(ring[None, :], (H, W)) * 0.8, dark=0.26)
    lon = np.zeros((H, W), np.float32)
    dphi = 2 * math.pi / H
    for deg in (38, 66, 104, 128, 152):
        for s in (1, -1):
            a = math.radians(deg if s > 0 else 360 - deg)
            r = int(a / dphi)
            lon[r - 1:r + 1, int(col(5.2)):int(col(42))] = 0.75
    c.groove(lon, dark=0.22, depth=0.7)
    # rivet rows beside each frame joint
    riv = np.zeros((H, W), np.float32)
    for f in np.arange(9.0, 42.0, 0.508):
        k = int(col(f))
        riv[::7, k:k + 2] = 0.35
    c.groove(riv, dark=0.10, depth=0.35)
    # panel-to-panel tone variation
    edges = [int(col(f)) for f in (5.9, 10.4, 13.7, 18.6, 21.0, 26.6, 31.6, 36.4, 40.6)] + [W]
    for a, b in zip(edges, edges[1:]):
        for r0 in range(0, H, H // 10):
            c.rgb[r0:r0 + H // 10, a:b] += RNG.normal(0, 1.5)

    # decals drawn on flat side and belly sheets, then projected
    D = 220.0                                           # sheet pixels per metre
    F0, W0, W1 = 2.6, 3.2, 8.0
    sw, sh = int((44.2 - F0) * D), int((W1 - W0) * D)
    X = lambda f: (f - F0) * D
    Y = lambda w: (W1 - w) * D

    def stamp(sheet, m, f, w, flip):
        m = m[:, ::-1] if flip else m
        y, x = int(Y(w) - m.shape[0] / 2), int(X(f) - m.shape[1] / 2)
        sheet[y:y + m.shape[0], x:x + m.shape[1]] = np.maximum(sheet[y:y + m.shape[0], x:x + m.shape[1]], m)

    for side in (1, -1):
        blk = Image.new('L', (sw, sh), 0)
        d = ImageDraw.Draw(blk)
        # anti-glare panel and cockpit surround
        glare = [(2.6, 7.4), (2.6, 4.3), (4.20, 4.42), (4.22, 5.00), (4.27, 5.45), (4.45, 5.80), (4.75, 6.02), (5.15, 6.15),
                 (5.8, 6.26), (6.35, 6.45), (6.80, 6.78), (5.6, 6.82), (5.0, 6.83), (4.7, 6.84), (4.7, 7.4)]
        d.polygon([(X(f), Y(w)) for f, w in glare], fill=255)
        glr = np.asarray(blk.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
        edge = Image.new('L', (sw, sh), 0)
        d = ImageDraw.Draw(edge)
        d.line([(X(f), Y(w)) for f, w in glare[2:13]], fill=255, width=7, joint='curve')
        edg = np.asarray(edge, np.float32) / 255
        txt = np.zeros((sh, sw), np.float32)
        stamp(txt, text_mask('U.S. AIR FORCE', int(0.46 * D)), 8.05, 5.42, side < 0)
        ins = np.zeros((sh, sw), np.float32)
        stamp(ins, insignia_mask(int(0.95 * D)), 32.3, 5.72, side < 0)
        lin = Image.new('L', (sw, sh), 0)
        d = ImageDraw.Draw(lin)
        rr = lambda f0, f1, w0, w1, r, wd: d.rounded_rectangle([X(f0), Y(w1), X(f1), Y(w0)], r * D, outline=255, width=wd)
        rr(17.30, 17.92, 5.50, 6.74, 0.12, 7)           # over-wing hatch
        d.ellipse([X(17.53), Y(6.28), X(17.69), Y(6.10)], fill=255)
        if side > 0:
            rr(6.35, 7.72, 3.95, 4.88, 0.05, 4)         # crew entry
            rr(10.55, 13.55, 5.55, 7.45, 0.05, 3)       # main cargo door
            for f in (10.9, 11.6, 12.4, 13.2):
                d.rectangle([X(f), Y(5.63), X(f + 0.10), Y(5.57)], fill=255)
        else:
            rr(30.0, 30.6, 5.6, 6.7, 0.10, 6)
        for f, w, a, b in ((9.3, 4.6, 0.35, 0.05), (14.9, 5.2, 0.30, 0.04), (20.1, 6.9, 0.18, 0.12), (24.6, 6.2, 0.4, 0.04),
                           (27.3, 6.0, 0.25, 0.05), (35.4, 6.3, 0.3, 0.05), (38.2, 6.6, 0.22, 0.05)):
            d.rectangle([X(f), Y(w + b), X(f + a), Y(w)], fill=150)     # small stencils
        lines = np.asarray(lin, np.float32) / 255

        m = (BL * side) > 0
        r0, r1 = (0, H // 2) if side > 0 else (H // 2, H)
        sl = (slice(r0, r1), slice(None))
        x, y = X(FS[sl]), Y(WL[sl])
        g = sample(glr, x, y)
        # the region above the windscreen crown stays grey
        g = g * np.where((FS[sl] > 4.55) & (WL[sl] > 6.84), 0, 1)
        c.blend(sample(edg, x, y) * 0.85, (150, 156, 160), sl)
        c.blend(g, BLACK, sl, rough=0.62)
        c.blend(sample(txt, x, y) * 0.94, (38, 41, 44), sl)
        c.blend(sample(ins, x, y) * 0.85, DARK, sl)
        c.groove(sample(lines, x, y) * 0.9, sl, dark=0.62, depth=0.8)

    # belly: receiver alignment stripe, UHF reference bar, soot and hydraulic streaks
    f0, f1 = S.BELLY_STRIPE['fs']
    below = WL < 4.6
    st = np.clip((S.BELLY_STRIPE['half_w'] - np.abs(BL)) * 160 + 0.5, 0, 1) * below * (FS > f0) * (FS < f1)
    c.blend(st * 0.93, (226, 139, 52), rough=0.45)
    bar = (np.abs(FS - 15.72) < 0.055) * (np.abs(BL) < 0.55) * below
    c.blend(bar * 0.9, (220, 222, 220))
    for (f, half, L, k) in ((23.9, 0.7, 5.0, 0.30), (8.5, 0.3, 3.0, 0.22), (34.9, 0.35, 5.5, 0.26), (17.6, 0.1, 2.0, 0.25)):
        u = (FS - f) / L
        t = np.where((u > 0) & (u < 1), np.clip(1 - u, 0, 1) ** 1.5, 0) * np.exp(-(BL / half) ** 2) * below
        c.blend(t * k * (0.75 + 0.5 * np.clip(fbm(H, W, 30, 3, ar=22), -1, 1)), (58, 56, 53), rough=0.6)
    # rain streaking down the sides
    drip = np.clip(fbm(H, W, 24, 3, ar=0.35) - 0.30, 0, 1) * np.clip((6.9 - WL) / 1.5, 0, 1)
    c.blend(drip * 0.20 * (c.rgb[..., 1] > 88), (84, 88, 90))         # not on the black nose, where it would be lighter than the paint
    c.save(folder, 'Fuselage')


# --------------------------------------------------------------- wings and tails
def paint_wing(folder, N=4096):
    c = Canvas(N, N)
    Q, ss = N // 2, 2
    ppm = Q * ss / A.QUAD

    def sheet():
        im = Image.new('L', (Q * ss, Q * ss), 0)
        return im, ImageDraw.Draw(im)

    done = lambda im: np.asarray(im.resize((Q, Q), Image.BOX), np.float32) / 255
    wp = lambda f, b: ((f - A.WING_FS0) * ppm, b * ppm)
    a, b = np.meshgrid((np.arange(Q) + 0.5) / Q * A.QUAD, (np.arange(Q) + 0.5) / Q * A.QUAD)
    FSq, BLq = (a + A.WING_FS0).astype(np.float32), b.astype(np.float32)
    W = A.WING

    def chordline(d, x, s0, s1, w, fill=255):
        s = np.linspace(s0, s1, 40)
        d.line([wp(W.edges(v)[0] + x * (W.edges(v)[1] - W.edges(v)[0]), v) for v in s], fill=fill, width=w, joint='curve')

    def rib(d, s, x0, x1, w, fill=255):
        le, te = W.edges(s)
        # ribs lie square to the quarter-chord line
        n = 24
        t = np.linspace(x0, x1, n)
        d.line([wp(le + q * (te - le), s) for q in t], fill=fill, width=w)

    for upper in (True, False):
        for left in (True, False):
            sl = (slice(0 if upper else Q, Q if upper else N), slice(0 if left else Q, Q if left else N))
            im, d = sheet()
            for x in (0.10, 0.155, 0.62):
                chordline(d, x, 1.8, 19.7, 3)
            chordline(d, 0.36, 1.8, 13.0, 2, 170)
            for s in np.arange(2.9, 19.6, 1.45):
                rib(d, s, 0.0, 0.62, 2, 200)
            if upper:                                   # spoilers
                for s0, s1 in ((4.3, 7.5), (9.6, 13.0)):
                    chordline(d, 0.635, s0, s1, 4)
                    chordline(d, 0.695, s0, s1, 4)
                    for s in np.linspace(s0, s1, 3):
                        rib(d, s, 0.635, 0.695, 4)
            else:                                       # fuel-tank access panels
                for s in np.arange(4.2, 18.6, 1.45):
                    le, te = W.edges(s)
                    for x in (0.27, 0.47):
                        p = wp(le + x * (te - le), s)
                        d.ellipse([p[0] - 26, p[1] - 15, p[0] + 26, p[1] + 15], outline=230, width=3)
            c.groove(done(im) * 0.9, sl, dark=0.30)
            # hinge shadow lines
            im, d = sheet()
            for nm, (s0, s1, h) in S.SURFACES.items():
                chordline(d, h, s0, s1, 9)
                rib(d, s0, h, 1, 7)
                rib(d, s1, h, 1, 7)
            c.groove(done(im), sl, dark=0.45, depth=1.2)
            if upper:                                   # walkway border
                im, d = sheet()
                chordline(d, 0.19, 2.0, 9.0, 6)
                chordline(d, 0.60, 2.0, 9.0, 6)
                rib(d, 9.0, 0.19, 0.60, 6)
                c.blend(done(im) * 0.75, (40, 42, 44), sl)
            # markings: insignia upper left / lower right, USAF upper right / lower left
            sw = math.atan2(W.edges(18)[0] - W.edges(14)[0], 4.0)
            e1 = (math.sin(sw), math.cos(sw))           # outboard along the leading edge (dFS, dBL)
            e2 = (-math.cos(sw), math.sin(sw))          # forward, square to it
            if upper == left:
                m, s0, hgt, tone, e = insignia_mask(300), 16.2, 1.55, 0.72, ((0, 1), (-1, 0))
            else:
                m, s0, hgt, tone, e = text_mask('USAF', 300), 16.3, 1.25, 0.86, (e1, e2)
            le, te = W.edges(s0)
            f0 = le + 0.43 * (te - le)
            k = m.shape[0] / hgt
            tx = ((FSq - f0) * e[0][0] + (BLq - s0) * e[0][1]) * k + m.shape[1] / 2
            ty = m.shape[0] / 2 - ((FSq - f0) * e[1][0] + (BLq - s0) * e[1][1]) * k
            c.blend(sample(m, tx, ty) * tone, (48, 52, 55), sl)
            # exhaust staining behind each engine, heavier underneath
            for eb in (8.0, 13.84):
                le, te = W.edges(eb)
                u = np.clip((FSq - le) / (te - le), 0, 1)
                g = np.exp(-((BLq - eb) / 0.42) ** 2) * u * (0.32 if not upper else 0.12)
                c.blend(g * (0.8 + 0.4 * fbm(Q, Q, 40, 3, ar=10)), (64, 62, 60), sl)

    # ---- fin, one per side, in the free corner of the upper quadrants
    fp = lambda f, w: ((f - A.FIN_FS0 + 0.05) * ppm, (12.05 + w - A.FIN_WL0) * ppm)
    F = A.FIN
    for left in (True, False):
        sl = (slice(0, Q), slice(0 if left else Q, Q if left else N))
        im, d = sheet()
        g = lambda x, s: fp(F.edges(s)[0] + x * (F.edges(s)[1] - F.edges(s)[0]), F.root_wl + s)
        top = S.FIN['rudder_top'] * F.semi
        for x in (0.10, 0.60):
            d.line([g(x, s) for s in np.linspace(0.9, 7.2, 20)], fill=220, width=3)
        for s in (1.0, 2.2, 3.4, 4.6, 5.8, 6.9):
            d.line([g(0, s), g(0.60, s)], fill=200, width=2)
        d.line([g(S.FIN['rudder'], s) for s in (0.1, top)], fill=255, width=9)
        d.line([g(S.FIN['rudder'], top), g(1, top)], fill=255, width=8)
        d.line([g(0.90, 1.0), g(0.90, 4.2)], fill=255, width=4)
        c.groove(done(im) * 0.95, sl, dark=0.40)
        X, Y = (FSq - A.WING_FS0) + A.FIN_FS0 - 0.05, BLq - 12.05 + A.FIN_WL0      # FS, WL over the fin patch
        region = (BLq > 12.1) & (X < 43.6)

        def put(m, f, w, hgt, rgb, tone):
            k = m.shape[0] / hgt
            tx = (X - f) * (1 if left else -1) * k + m.shape[1] / 2
            ty = m.shape[0] / 2 - (w - Y) * -k
            if m.ndim == 3:
                v = np.stack([sample(m[..., i], tx, ty) for i in range(3)], -1)
                on = sample(np.ones(m.shape[:2], np.float32), tx, ty) * region
                c.rgb[sl] += (v - c.rgb[sl]) * (on * tone)[..., None]
            else:
                c.blend(sample(m, tx, ty) * region * tone, rgb, sl)
        put(text_mask(S.SERIAL, 200), 39.35, 10.05, 0.42, (34, 36, 38), 0.92)
        put(text_mask('USAF', 200), 39.05, 9.35, 0.42, (34, 36, 38), 0.92)
        put(flag(120), 39.75, 10.95, 0.62, None, 0.95)

    # ---- stabiliser upper (left lower quadrant) and lower (right lower quadrant)
    G = A.STAB
    for upper in (True, False):
        sl = (slice(Q, N), slice(0 if upper else Q, Q if upper else N))
        im, d = sheet()
        g = lambda x, s: ((G.edges(s)[0] + x * G.chord(s) - A.STAB_FS0 + 0.1) * ppm, (13.50 + s) * ppm)
        for x in (0.10, 0.62):
            d.line([g(x, 0.9), g(x, 6.0)], fill=220, width=3)
        for s in np.arange(1.2, 5.8, 0.9):
            d.line([g(0, s), g(0.62, s)], fill=200, width=2)
        d.line([g(S.STAB['elevator'], 0.62), g(S.STAB['elevator'], G.semi - 0.32)], fill=255, width=9)
        d.line([g(0.90, 0.9), g(0.90, 3.4)], fill=255, width=4)
        c.groove(done(im) * 0.95, sl, dark=0.40)
    c.save(folder, 'Wing')


def paint_nacelle(folder, N=2048):
    c = Canvas(N, N)
    x = ((np.arange(N) + 0.5) / N * S.NAC_LEN)[None, :].repeat(N, 0)
    th = ((np.arange(N) + 0.5) / N)[:, None].repeat(N, 1)               # 0 = top, 0.5 = bottom
    ln = lambda a, at, h: np.clip(1.3 - np.abs(a - at) / h, 0, 1)
    g = np.zeros((N, N), np.float32)
    for f in (0.95, 1.18, 2.62, 3.72):
        g = np.maximum(g, ln(x, f, 0.006))
    for t in (0.08, 0.92, 0.485, 0.515):
        g = np.maximum(g, ln(th, t, 0.0011) * (x > 1.18) * (x < 3.72))
    for t in (0.30, 0.70):                                              # reverser translating sleeve
        g = np.maximum(g, ln(th, t, 0.0009) * (x > 2.62) * (x < 3.72))
    c.groove(g, dark=0.42)
    for t in (0.33, 0.67):                                              # access latches
        for f in np.arange(1.4, 2.5, 0.27):
            c.groove(((np.abs(x - f) < 0.045) & (np.abs(th - t) < 0.0035)).astype(np.float32) * 0.6, dark=0.5)
    c.blend(np.clip((0.17 - x) * 220, 0, 1), (196, 198, 200), rough=0.24, metal=1.0)      # bare lip
    red = ln(x, 1.78, 0.012) * (np.abs(np.abs(th - 0.5) - 0.17) < 0.07)
    c.blend(red * 0.9, (168, 34, 30))                                   # turbine burst line
    for t in (0.36, 0.64):
        c.blend(((np.abs(x - 1.98) < 0.055) & (np.abs(th - t) < 0.008)) * 0.9, (214, 60, 52))
        c.blend(((np.abs(x - 1.98) < 0.030) & (np.abs(th - t) < 0.0045)) * 0.9, (225, 225, 225))
    soot = np.clip((x - 2.9) / 1.3, 0, 1) ** 2 * (0.35 + 0.65 * np.exp(-((th - 0.5) / 0.2) ** 2))
    c.blend(soot * 0.36 * (0.8 + 0.4 * fbm(N, N, 40, 3, ar=8)), (52, 50, 48), rough=0.6)
    c.save(folder, 'Nacelle')


BAND = dict(bare=(176, 178, 180), red=(196, 44, 36), yellow=(232, 190, 44), green=(62, 160, 74))


def paint_boom(folder, W=2048, H=1024):
    c = Canvas(W, H, mottle=0.7)
    B, L = S.BOOM, S.BOOM['sheath']
    s = (np.arange(W) + 0.5) / W * L
    row = np.arange(H)[:, None]
    aft = np.clip((s - 5.35) * 30, 0, 1)[None, :] * (row < H // 2)      # pale aft fairing helps depth cues
    c.blend(aft * 0.8, (178, 184, 188))
    g = np.zeros((H, W), np.float32)
    for f in (0.62, 2.5, 4.9, 5.4, 6.3, 7.0, 7.75, 8.1):
        g[:H // 2] = np.maximum(g[:H // 2], np.clip(1.3 - np.abs(s - f) / 0.005, 0, 1))
    c.groove(g, dark=0.4)
    # telescoping tube
    tip = L + B['tube_stub']
    t0, t1 = tip - 0.36 - B['travel'] - 0.25, tip - 0.36
    st = t0 + (np.arange(W) + 0.5) / W * (t1 - t0)
    r0, r1 = int(H * 0.505), int(H * 0.60)
    c.rgb[r0:r1] = BAND['bare']
    c.rough[r0:r1], c.metal[r0:r1] = 0.34, 0.85
    c.height[r0:r1] = 0
    for a, b, k in S.TUBE_BANDS:
        if k == 'bare':
            continue
        m = (st <= L - a * S.FT) & (st > L - b * S.FT)
        c.rgb[r0:r1, m] = BAND[k]
        c.metal[r0:r1, m], c.rough[r0:r1, m] = 0.0, 0.42
    # ruddevators: black with the last three digits of the serial
    c.rgb[int(H * 0.61):] = (30, 32, 34)
    m = np.rot90(text_mask(S.SERIAL[-3:], 150))                         # reads along the span
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((150, 285), Image.LANCZOS), np.float32) / 255
    y0 = int((1 - 0.20) * H - m.shape[0] / 2)
    for u, flip in ((0.02, True), (0.26, False), (0.52, False), (0.76, True)):
        x0 = int((u + 0.11) * W - m.shape[1] / 2)
        q = m[:, ::-1] if flip else m
        c.blend(q * 0.94, (226, 226, 222), (slice(y0, y0 + m.shape[0]), slice(x0, x0 + m.shape[1])))
    c.save(folder, 'Boom', 1.2)


#            sRGB             rough metal
CELLS = {'hull': (tuple(HULL), .50, 0), 'hull_dark': ((74, 79, 83), .5, 0), 'black': ((14, 14, 15), .6, 0),
         'rubber': ((26, 26, 27), .88, 0), 'steel': ((150, 152, 155), .32, 1), 'alu': ((205, 207, 210), .22, 1),
         'gear_white': ((205, 207, 205), .42, 0), 'bronze': ((112, 92, 74), .40, 1), 'dark_metal': ((58, 56, 55), .50, 1),
         'yellow': ((225, 180, 40), .5, 0), 'red': ((170, 30, 26), .5, 0), 'green': ((40, 130, 60), .5, 0),
         'white': ((225, 226, 224), .4, 0), 'fan': ((128, 131, 136), .42, 0.7), 'intake': ((158, 161, 164), .45, 0), 'interior': ((16, 17, 16), .9, 0)}


def paint_detail(folder, cell=32):
    bc, orm = Image.new('RGB', (cell * 4,) * 2), Image.new('RGB', (cell * 4,) * 2)
    for i, n in enumerate(A.PALETTE):
        rgb, r, m = CELLS[n]
        x, y = i % 4 * cell, i // 4 * cell
        bc.paste(tuple(int(v) for v in rgb), [x, y, x + cell, y + cell])
        orm.paste((255, int(r * 255), int(m * 255)), [x, y, x + cell, y + cell])
    bc.save(os.path.join(folder, 'T_Detail_BC.png'))
    orm.save(os.path.join(folder, 'T_Detail_ORM.png'))


def paint_all(folder):
    os.makedirs(folder, exist_ok=True)
    for f in (paint_detail, paint_boom, paint_nacelle, paint_wing, paint_fuselage):
        f(folder)


if __name__ == '__main__':
    import sys
    paint_all(sys.argv[1] if len(sys.argv) > 1 else 'export/textures')
