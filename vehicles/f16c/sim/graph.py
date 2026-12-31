"""Small line graphs as one picture, drawn with Pillow (no extra package).   sheet(path, title, note, panels, columns)
panel: dict(title, unit, lines=[(name, x, y, colour)], limits=[(value, name)], y=(low, high), x='seconds')"""
import glob, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
NEW, OLD, THIRD = '#257de0', '#f47230', '#00b894'; INK, SOFT, GRID, BACK = '#191919', '#666666', '#e4e4e4', '#ffffff'; K = 2
def _font(size, bold=False):
    for p in (('arialbd.ttf', 'DejaVuSans-Bold.ttf') if bold else ('arial.ttf', 'DejaVuSans.ttf')):
        try: return ImageFont.truetype(p, size*K)
        except OSError: pass
    f = sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', '*.ttf'))); return ImageFont.truetype(f[0], size*K) if f else ImageFont.load_default(size*K)
def _ticks(a, b, n=5):
    r = (b-a)/n; m = 10**np.floor(np.log10(r)); s = m*min((q for q in (1, 2, 2.5, 5, 10) if q*m >= r)); return np.arange(np.ceil(a/s-1e-9)*s, b+s*1e-6, s)
def _num(v): return f'{0. if abs(v) < 1e-9 else v:g}'.replace('-', '−')
def sheet(path, title, note, panels, columns=3, w=560, h=300):
    rows = -(-len(panels)//columns); top = 92; W, H = w*columns+40, h*rows+top+16; im = Image.new('RGB', (W*K, H*K), BACK); d = ImageDraw.Draw(im); T = lambda x, y, s, f, c=INK, a='la': d.text((x*K, y*K), s, font=f, fill=c, anchor=a)
    f0, f1, f2 = _font(22, True), _font(15, True), _font(13); T(28, 18, title, f0); T(28, 52, note, _font(14), SOFT)
    for i, p in enumerate(panels):
        x0, y0 = 28+(i % columns)*w, top+(i//columns)*h; T(x0, y0, p['title'], f1); T(x0+d.textlength(p['title'], font=f1)/K+8, y0+2, p['unit'], f2, SOFT); L = p['lines']; l, r, t, b = x0+44, x0+w-34, y0+(50 if len(L) > 1 else 32), y0+h-44
        if len(L) > 1:
            q = x0
            for nm, _, _, c in L: d.line((q*K, (y0+33)*K, (q+18)*K, (y0+33)*K), fill=c, width=3*K); T(q+24, y0+33, nm, f2, INK, 'lm'); q += 24+d.textlength(nm, font=f2)/K+18
        xa, xb = min(q[1][0] for q in L), max(q[1][-1] for q in L); ya, yb = p['y']; X = lambda v: l+(np.asarray(v)-xa)/(xb-xa)*(r-l); Y = lambda v: b-(np.clip(v, ya, yb)-ya)/(yb-ya)*(b-t)
        for v in _ticks(ya, yb): d.line((l*K, Y(v)*K, r*K, Y(v)*K), fill=GRID, width=K); T(l-8, Y(v), _num(v), f2, SOFT, 'rm')
        for v in _ticks(xa, xb): T(X(v), b+8, _num(v), f2, SOFT, 'ma')
        T(r, b+24, p.get('x', 'seconds'), f2, SOFT, 'ra')
        for v, nm in p.get('limits', ()):
            for q in np.arange(l, r, 10): d.line((q*K, Y(v)*K, min(q+6, r)*K, Y(v)*K), fill=SOFT, width=round(1.5*K))
            if nm: T(r, Y(v)-4 if v > ya+(yb-ya)*.12 else Y(v)-4, nm, f2, SOFT, 'rd')
        for nm, x, y, c in L: s = max(1, len(x)//1200); d.line([(float(a)*K, float(e)*K) for a, e in zip(X(x[::s]), Y(y[::s]))], fill=c, width=2*K, joint='curve')
    os.makedirs(os.path.dirname(path), exist_ok=True); im.resize((W, H), Image.LANCZOS).save(path); return path
