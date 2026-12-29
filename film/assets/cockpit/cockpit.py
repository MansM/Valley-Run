"""F-16C Block 50/52 cockpit interior and ACES II seat. Metres, nose +Y, right wing +X, up +Z.
   python cockpit.py build            -> 'F-16 cockpit.blend'
   python cockpit.py <width> <samples> view,view  -> st/<view>.png
Collections: F16_Cockpit, F16_Seat, both parented to the empty 'F-16 cockpit'. Objects HUD_Glass and HUD_Symbols are separate."""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, sys, os, math, time, numpy as np, addon_utils
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, ROOT_]
from ck_lib import *; import ck_lib, ck_tex, live
from scipy.interpolate import PchipInterpolator as PC
from mathutils import Vector
E = np.array((0, 2.50, .865)); X, Y, Z = np.eye(3); RNG = np.random.default_rng(16)
_c = np.array([(4.12,.05,.485,.505),(4.0,.165,.488,.572),(3.8,.265,.492,.70),(3.6,.325,.497,.825),(3.2,.398,.512,1.02),(2.8,.436,.528,1.125),(2.45,.450,.54,1.158),(2.,.446,.585,1.125),(1.5,.412,.68,1.03),(1.1,.345,.775,.945),(.82,.25,.845,.89)])[::-1]; _CAN = PC(_c[:, 0], _c[:, 1:]); CAN = lambda y: _CAN(np.clip(y, .82, 4.12))
A = B = D = None
s_, c_ = lambda d: math.sin(math.radians(d)), lambda d: math.cos(math.radians(d))
MP = frame((0, 3.055, .505), X, (0, s_(13), c_(13)))                 # main instrument panel plane
IC = frame((0, 2.983, .6225), X, (0, s_(20), c_(20)))                # integrated control panel
PD = frame((0, 3.0075, .372), X, (0, s_(7.8), c_(7.8)))              # centre pedestal
AUX = lambda sg: frame((sg*.321, 2.950, .3375), X, (0, c_(25), s_(25)))
CON = lambda sg, y, x=.300: frame((sg*x, y, .300), X, Y)

# ================================================================== controls
def screw(g, F, u, v, w=0., r=2.5):
    m, c, rr_ = g.mi, g.c, g.r; k = 3.6/r; g.use('Dials'); lathe(g, sub(F, u, v, w, rz=RNG.uniform(0, 180)), [(r, 0), (r, .45), (r*.72, .85)], 10, uvf=lambda p: D['screw'].uvf(p*k)); g.mi, g.c, g.r = m, c, rr_
class Panel:
    def __init__(s, g, F, w, h, At=None, t=2.4, c=MOD, r=2.5, b=.7, w0=0., screws=4.6, o=None, rough=.55):
        s.g, s.w, s.h, s.A = g, w, h, At or A; s.mat = 'Paint A' if s.A is A else 'Paint B'; s.L = s.A.label(w, h); s.c = c; g.use(s.mat, c, rough); prism(g, F, rr(w, h, r) if o is None else o, t, b, w0, uvf=s.L.uvf); s.F = sub(F, 0, 0, w0+t); s.text, s.line, s.rect = s.L.text, s.L.line, s.L.rect
        if screws: [screw(g, s.F, a*(w/2-screws), b_*(h/2-screws)) for a in (-1, 1) for b_ in (-1, 1)]
    def tog(s, u, v, top='', bot='', name='', pos=1, L=15., mid='', side='', sz=2.2, c=(.56, .56, .54)):
        g = s.g; g.use('Metal', (.22, .22, .21), .38); lathe(g, sub(s.F, u, v), [(4.5, 0), (4.5, 1.5), (3.9, 2.0)], 6); lathe(g, sub(s.F, u, v), [(3.1, 1.5), (3.1, 4.0), (2.4, 4.7)], 12); g.use('Metal', c, .26)
        lathe(g, sub(s.F, u, v, 3.6, rx=-pos*17), [(1.1, 0), (1.25, 5), (2.0, L-4), (2.35, L-2), (2.1, L-.6), (1.2, L)], 10)
        s.text(u, v+8.6, top, sz); s.text(u, v-8.6, bot, sz); s.text(u, v+8.6+(2.9 if top else 0), name, sz); s.text(u+6, v, side, sz, anchor='lm'); s.text(u-6, v, mid, sz, anchor='rm')
    def knob(s, u, v, r=7., h=11., ang=0., labs=(), name='', a0=-120., step=40., c=SOOT, sz=2.1, flute=True, ticks=True):
        g = s.g; F = sub(s.F, u, v, 0, rz=-ang); g.use('Rubber', c, .42); n = max(18, int(r*3.4)//2*2); lathe(g, F, [(r*1.14, 0), (r*1.14, 1.2), (r*1.02, 1.9), (r*.98, 2.4), (r*.93, h-1.1), (r*.86, h-.25), (r*.80, h)], n, flute=(.07*r, 3, 4) if flute else None)
        g.use('Paint', WHT, .5); prism(g, sub(F, 0, r*.40, h), rr(max(.9, r*.13), r*.70, .3, 1), .22, 0.); prism(g, sub(F, 0, r*1.0, 1.7), rr(max(.9, r*.13), r*.22, .2, 1), .5, 0.)
        for i, t in enumerate(labs):
            a = a0+i*step; p, q = ck_tex.P(r*1.22, a), ck_tex.P(r*1.22+1.6, a); s.line([(u+p[0], v+p[1]), (u+q[0], v+q[1])], .35) if ticks else None; x, y = ck_tex.P(r*1.22+3.6+.45*sz*max(0, len(t)-1)*abs(s_(a)), a); s.text(u+x, v+y, t, sz)
        s.text(u, v-r*1.22-3.4, name, sz) if name else None
    def key(s, u, v, w, h, t='', c=KEYC, ht=3.2, sz=2.6, col=LK, r=1.2, tb='', round_=False, lamp=None, rz=0):
        g = s.g; L = A.label(w, h); g.use('Key' if lamp is None else 'Lamp', c, .42 if lamp is None else lamp); L.text(0, 1.6 if tb else 0, t, sz, col, rz=rz); L.text(0, -h*.23, tb, sz*.95, col)
        F = sub(s.F, u, v); g2 = (g.mi, g.c, g.r); g.use('Paint', SOOT, .7); prism(g, F, circ(w/2+1., 5) if round_ else rr(w+1.8, h+1.8, r+.6, 2), .5, .2); g.mi, g.c, g.r = g2
        if round_: prism(g, F, circ(w/2, 5), ht, .7, uvf=L.uvf)
        else: prism(g, F, rr(w, h, r, 2), ht, .8, uvf=L.uvf)
    def rocker(s, u, v, w, h, c=KEYC, t='', arrows=True):
        g = s.g; L = A.label(w, h); g.use('Paint', SOOT, .7); prism(g, sub(s.F, u, v), rr(w+2, h+2, 1.6, 2), .5, .2); g.use('Key', c, .42)
        if arrows: [L.poly([(0, sg*(h/2-1.6)), (-w*.2, sg*(h/2-4.2)), (w*.2, sg*(h/2-4.2))], LK) or L.line([(0, sg*(h/2-4)), (0, sg*(h/2-7))], .6, LK) for sg in (-1, 1)]
        for sg in (-1, 1): prism(g, sub(s.F, u, v+sg*h/4, .4, rx=-sg*9), rr(w, h/2, 1., 2), 3., .7, uvf=lambda p, q=sg: L.uvf(p+np.array([0, q*h/4])))
    def guard(s, u, v, c=RED, name='', w=13., l=25., sub_=''):
        g = s.g; g.use('Paint', c, .45); F = sub(s.F, u, v); prism(g, F, rr(w, l, 2.2, 3), 11.5, 2.0); g.use('Paint', tuple(q*.55 for q in c), .5); prism(g, sub(F, 0, -l*.12, 11.4), rr(w*.62, l*.45, 1., 2), .7, .4)
        g.use('Metal', STEEL, .35); lathe(g, sub(F, -w/2-1, l/2+.5, 3.5, ry=90), [(1.6, 0), (1.6, w+2)], 8, base=True); s.text(u, v+l/2+5, name, 2.2); s.text(u, v-l/2-3, sub_, 2.2)
    def lamp(s, u, v, w, h, t, c, on, sz=2.3, col=LEG, rz=0): s.key(u, v, w, h, t, c, 2.0, sz, col, .8, lamp=on, rz=rz)
    def plug(s, u, v, r=8., gold=False):
        g = s.g; g.use('Metal', (.55, .38, .12) if gold else (.30, .30, .29), .35); lathe(g, sub(s.F, u, v), [(r*1.2, 0), (r*1.2, 2), (r, 2.4), (r, 8), (r*1.08, 8.4), (r*1.08, 11), (r*.9, 11.6), (r*.82, 11.6), (r*.82, 6)], 24, flute=(.35, 5, 6), cap=True)
def module(g, F, u, v, w, h, hole, depth, front=6., c=MOD, L=None, r=4., back=24., scr=5.2, mat='Paint'):
    F2 = sub(F, u, v, front); n = 7; g.use('Paint A' if L else mat, c, .52); ring(g, F2, rr(w, h, r, n) if w else hole[1], hole[0], front+back, .9, depth, -(front+back), .5, uvf=L.uvf if L else None)
    if scr: [screw(g, F2, a*(w/2-scr), b*(h/2-scr)) for a in (-1, 1) for b in (-1, 1)]
    return F2
def live_uv(name, w, h):
    """part of the picture that live.py redraws for every frame"""
    x, y, a, b = live.PLAN[name]; return lambda p: np.c_[(x+(p[:, 0]/w+.5)*a)/live.SIZE, 1-(y+(.5-p[:, 1]/h)*b)/live.SIZE]
def hand(g, F, ang, L, w, tail=0., z=0., c=WHT, hub=3., tip=.35, name=None):
    if name: g = Geo('Live '+name, pivot=sub(F, 0, 0, 0)); ang = 0.
    g.use('Paint', c, .5); prism(g, sub(F, 0, 0, z, rz=-ang), [(-w/2, -tail), (w/2, -tail), (w/2*.9, L*.72), (w*tip/2, L), (-w*tip/2, L), (-w/2*.9, L*.72)], .5, .15); 
    if hub: g.use('Paint', SOOT, .4); lathe(g, sub(F, 0, 0, z), [(hub, 0), (hub, 1.1), (hub*.7, 1.6)], 12)
def pane(g, F, r, w=-1.2, o=None):
    g.use('Instrument glass')
    if o is None: lathe(g, sub(F, 0, 0, w), [(r, -.6), (r*.85, -.25), (r*.6, .1), (r*.3, .3), (.05, .35)], 28, cap=False)
    else: disc(g, F, o, w)
def dial(g, F, u, v, w, h, r, key, needles=(), depth=9., front=6., c=MOD, hub=3., knob=None, scr=5.2, L=None, round_=False, names=()):
    F2 = module(g, F, u, v, w, h, (circ(r, 7), circ(r+4.5, 7)), depth, front, c, L, scr=0 if round_ else scr) if not round_ else module(g, F, u, v, 0, 0, (circ(r, 7), circ(r+4., 7)), depth, front, c, None, scr=0)
    k = D[key].w/2/r; g.use('Dials'); disc(g, F2, circ(r+.6, 7), -depth+.3, lambda p: D[key].uvf(np.clip(p*k, -D[key].w/2+.1, D[key].w/2-.1)))
    for i, n in enumerate(needles): hand(g, F2, n[0], n[1]*r, n[2], n[3]*r if len(n) > 3 else 0., -depth+2.+i*.9, n[4] if len(n) > 4 else WHT, hub if i == len(needles)-1 else 0, name=names[i] if i < len(names) else None)
    pane(g, F2, r); 
    if knob: g.use('Rubber', SOOT, .4); lathe(g, sub(F2, *knob), [(4.6, 0), (4.6, 5), (4., 6)], 20, flute=(.4, 0, 1))
    return F2
def sphere_cap(g, F, R, w, key, lon=80, lat=78, n=40, name=None):
    if name: g = Geo('Live '+name, pivot=sub(F, 0, 0, w-R))
    L = D[key]; a, b = np.meshgrid(np.radians(np.linspace(-lon, lon, n)), np.radians(np.linspace(-lat, lat, n))); P = np.stack([R*np.sin(a)*np.cos(b), R*np.sin(b), w-R+R*np.cos(a)*np.cos(b)], -1); uv = L.uvf(np.clip(np.c_[np.degrees(a).ravel()*L.w/120, np.degrees(b).ravel()*L.h/100], (-L.w/2+.1, -L.h/2+.1), (L.w/2-.1, L.h/2-.1))); g.use('Dials'); grid(g, TF(F, P.reshape(-1, 3)).reshape(n, n, 3), uv)

# ================================================================== instrument panel
def mfd(name, x):
    g = Geo(name); L = A.label(150, 156); F = module(g, MP, x, 0, 150, 156, (rr(104, 104, 3, 7), None), 5., 6., MOD, L, 5., scr=4.6); s = Panel.__new__(Panel); s.g, s.F, s.L, s.A = g, F, L, A; s.text, s.line, s.rect = L.text, L.line, L.rect
    g.use('Paint', SOOT, .6)
    for sg in (-1, 1): [prism(g, sub(F, 0+i*18-27, sg*65.5), rr(1.6, 9, .6, 2), 1.6, .4) or prism(g, sub(F, sg*64, i*18-27), rr(9, 1.6, .6, 2), 1.6, .4) for i in range(4)]
    for i in range(5):
        q = (i-2)*18.; s.key(q, 65.5, 10, 9, '', KEYC, 2.8); s.key(q, -65.5, 10, 9, '', KEYC, 2.8); s.key(-64, q, 9, 10, '', KEYC, 2.8); s.key(64, q, 9, 10, '', KEYC, 2.8)
    for u, v, t in ((-64, 57, 'GAIN'), (64, 57, 'SYM'), (-64, -57, 'BRT'), (64, -57, 'CON')): s.rocker(u, v, 7, 17, (.16, .165, .16)); s.text(u, v+(13.5 if v > 0 else -13.5), t, 2.2)
    g.use('Live'); disc(g, F, rr(104.4, 104.4, 3, 7), -4.4, live_uv(name, 104.6, 104.6)); pane(g, F, 0, -1.6, rr(104.2, 104.2, 3, 7)); return g
def main_panel():
    g = Geo('Main panel structure'); g.use('Paint', GREY, .6)
    o = np.array([(-336, -138), (-108, -138), (-108, 40), (108, 40), (108, -138), (336, -138), (336, 45), (228, 188), (-228, 188), (-336, 45)], float); prism(g, MP, o, 3, .6, -26)
    for sg in (-1, 1):
        for q in np.linspace(-120, 40, 7): screw(g, MP, sg*274, q, -22.6)
        box(g, MP, sg*197, -96, 150, 34, 14, -23, 1., 3); [screw(g, MP, sg*197+a, -100, -9) for a in (-66, -22, 22, 66)]        # chin below each display
    mfd('MFD left', -197); mfd('MFD right', 197)
    # ---- threat warning scope and push-button panel
    g = Geo('Threat warning'); L = A.label(88, 86); F = module(g, MP, -160, 125, 88, 86, (circ(35.5, 7), None), 7, 6, MOD, L, 5); g.use('RWR'); lathe(g, F, [(36, -6.8), (28, -5.8), (16, -5.1), (.05, -4.8)], 32, uvf=lambda p: p/73.+.5, cap=False); pane(g, F, 35.5); g.use('Rubber', SOOT, .4); lathe(g, sub(F, 36, -35.5), [(4., 0), (4., 6), (3.4, 6.8)], 18, flute=(.4, 0, 1)); L.text(-30, -38, 'AZIMUTH IND', 2.2); L.text(24, -39, 'INT', 2.2)
    p = Panel(g, sub(MP, -227, 125), 42, 86, t=26, w0=-21, screws=3.6, r=3); [p.lamp(sgu*9.5, 27-i*13.5, 15, 10.5, t, c, on, 2.3) for i, r in enumerate((('HAND\nOFF', 'LAUNCH'), ('PRI\nMODE', 'NAVAL'), ('SYS\nTEST', 'TGT\nSEP'), ('SRCH', 'ALT'))) for sgu, t, c, on in ((-1, r[0], (.012, .05, .03), .9), (1, r[1], (.05, .012, .01) if i == 0 else (.012, .05, .03), .5))]; p.text(0, -33, 'THREAT WARNING\nPRIME', 2.3)
    # ---- data entry display, standby attitude, fuel flow
    g = Geo('Data entry display'); F = module(g, MP, 187, 153, 118, 42, (rr(112, 32, 2, 7), None), 4, 8, BLK, None, 4, scr=0); g.use('Live'); disc(g, F, rr(112.4, 32.4, 2, 7), -3.4, live_uv('ded', 112.4, 32.6)); pane(g, F, 0, -1.4, rr(112.2, 32.2, 2, 7))
    g = Geo('Standby attitude'); F = module(g, MP, 158, 103, 62, 56, (circ(24, 7), None), 5, 7, MOD, None, 5, scr=4.6); sphere_cap(g, F, 29, -3.5, 'ball2', name='standby ball'); g.use('Paint', YEL, .4); [prism(g, sub(F, sg*13, 0, -2.6), rr(12, 1.6, .5, 1), .7, .2) for sg in (-1, 1)]; box(g, F, 0, 0, 2.2, 2.2, .7, -2.6, .2, .6); pane(g, F, 24, -.8); g.use('Rubber', SOOT, .4); lathe(g, sub(F, 25, -22), [(4.4, 0), (4.4, 7), (3.8, 8)], 18, flute=(.4, 0, 1)); g.use('Paint', RED, .4); lathe(g, sub(F, 25, -22, 8), [(3, 0), (2.8, .4)], 14)
    F = module(g, MP, 218, 107, 54, 40, (rr(34, 11, 1.2, 7), None), 4, 6, MOD, (L := A.label(54, 40)), 4, scr=4.); g.use('Live'); disc(g, F, rr(34.4, 11.4, 1, 7), -3., live_uv('flow', 34.4, 11.4)); pane(g, F, 0, -1., rr(34.2, 11.2, 1, 7)); L.text(0, 11.5, 'FUEL FLOW', 2.7); L.text(0, -11.5, 'PPH', 2.5)
    # ---- left strip: miscellaneous armament
    g = Geo('Misc armament panel'); p = Panel(g, sub(MP, -309, -36), 64, 188, t=22, w0=-18, r=3, c=MOD)
    p.tog(12, 70, 'QUIET', 'SILENT', 'RF', 1, 17, 'NORM'); p.key(-16, 68, 14, 14, 'ECM', (.020, .055, .035), 2.5, 2.8, LEG, lamp=.7); p.tog(-14, 34, 'LASER ARM', 'OFF', '', -1, 17); p.rect(15, 33, 21, 21, .5, LR); g.use('Paint', (.50, .018, .012), .35); lathe(g, sub(p.F, 15, 33), [(7.4, 0), (7.4, 5), (6.6, 6.2), (3, 6.8), (.1, 7)], 24); p.text(15, 47, 'ALT REL', 2.4)
    p.tog(0, 2, 'MASTER ARM', 'SIMULATE', '', 1, 17, 'OFF'); p.line([(-27, -14), (27, -14)], .5); p.lamp(-13, -27, 20, 13, 'ADV MODE\nACTIVE', (.02, .06, .035), .9, 2.4); p.text(16, -27, 'ADV\nMODE', 2.4); p.tog(-15, -60, 'HDG SEL', 'STRG SEL', 'ROLL', 0, 15, sz=2.); p.tog(16, -60, 'ALT HOLD', 'ATT HOLD', 'PITCH', 1, 15, sz=2.); p.text(0, -83, 'M I S C', 2.8); p.text(1, -60, 'A/P', 2.2)
    # ---- right strip: engine gauges
    g = Geo('Engine gauges'); g.use('Paint A', MOD, .55); L = A.label(64, 188)
    for v, r, k, val, w in ((36+36, 17.5, 'oil', 52, 3), (28.+4, 19, 'noz', 14, 3), (-17, 23.5, 'rpm', 94, 3.4), (-68, 25.5, 'ftit', 8.6, 3.6)):
        dial(g, MP, 309, v-36, 0, 0, r, k, [(D[k+'_f'](val), .80, w, .22)], 9, 9, BLK, 3.4, round_=True, names=(k,))
    p = Panel(g, sub(MP, 309, -36), 64, 188, t=20, w0=-21.5, r=3, screws=4)
KEYW, KEYB, CREAM = (.335, .340, .325), (.270, .315, .350), (.56, .475, .315)     # digit keys warm grey, RCL / ENTR / rockers bluish grey, wheels cream (photo of the real panel)
def icp():
    """up-front controls: tall round mode buttons with black faces, pillow-shaped keys with large lettering, thick cream wheels, long bat-handle levers"""
    g = Geo('Up-front controls'); p = Panel(g, IC, 200, 150, t=92, w0=-92, r=6, b=1.6, c=(.036, .036, .035), screws=6); F = p.F; W_ = (226, 226, 216); K_ = (14, 15, 17); DJ = ROOT_+'/fonts/DejaVuSansCondensed-Bold.ttf'
    def well(u, v, o): g.use('Paint', SOOT, .7); prism(g, sub(F, u, v), o, .5, .2)
    def mode(u, v, t, r=8.8, h=10.5):
        well(u, v, circ(r+1.1, 6)); g.use('Rubber', (.40, .41, .39), .40); lathe(g, sub(F, u, v), [(r-.4, 0), (r, 1.), (r, h-1.0), (r-.35, h-.25), (r-1.0, h), (r-1.5, h), (r-1.7, h-.7)], 36); L = A.label(2*r-3, 2*r-3, 1.6); L.text(0, .2, t, 4.5 if len(t) < 5 else 3.7, W_); g.use('Paint A', (.012, .012, .013), .35); prism(g, sub(F, u, v, h-1.4), circ(r-1.6, 6), .8, .15, uvf=L.uvf)
    def ky(u, v, big, small='', w=19.5, h=18., c=KEYW, ht=6.2, rnd=False):
        o = circ(w/2, 6) if rnd else rr(w, h, 2.4, 3); well(u, v, circ(w/2+1., 6) if rnd else rr(w+1.8, h+1.8, 3., 3)); L = A.label(w, h, 1.6)
        if small: L.text(0, 3.9, small, 4.2 if len(small) < 5 else 3.7, K_); L.text(0, -3.3, big, 7.4, K_)
        else: L.text(0, 0, big, 8.6 if len(big) < 2 else 5.4, K_)
        g.use('Key', c, .42); prism(g, sub(F, u, v), o, ht, 1.7, uvf=L.uvf)
    def rock(u, v, w=13.5, h=27.):
        well(u, v, rr(w+1.8, h+1.8, 3., 3)); L = A.label(w, h, 1.4); L.text(0, h*.27, '\u25b2', 5.2, K_, f=DJ); L.text(0, -h*.27, '\u25bc', 5.2, K_, f=DJ); g.use('Key', KEYB, .42); q = np.linspace(-1, 1, 15); ht = lambda y: 4.6+2.0*np.abs(y)**1.3; pr = rr(w, h, 2.6, 4)
        prism(g, sub(F, u, v), pr, 5.0, 1.5, uvf=L.uvf); [prism(g, sub(F, u, v+sg*(h/2-3.2), 4.6), rr(w-3.6, 2.2, .9, 2), 1.5, .6) for sg in (-1, 1)]
    def lever(u, v, rx, ry=0., L_=23., c=(.40, .365, .285)):
        """long bat handle on a round nut"""
        g.use('Metal', (.34, .33, .30), .36); lathe(g, sub(F, u, v), [(8.4, 0), (8.4, 1.2), (7.4, 1.8)], 28); lathe(g, sub(F, u, v), [(6.4, 1.6), (6.4, 4.2), (5.6, 5.0), (4.2, 5.2)], 6); lathe(g, sub(F, u, v), [(4.4, 5.0), (4.2, 7.2), (3.2, 8.2)], 20); g.use('Rubber', c, .36); lathe(g, sub(F, u, v, 6.2, rx=rx, ry=ry), [(2.1, 0), (2.25, 5), (3.2, L_-6), (3.75, L_-2.4), (3.5, L_-.8), (2.4, L_-.1), (.1, L_)], 20)
    for u, t in zip((-72, -44.5, -17, 10.5, 38, 65.5), ('COM\n1', 'COM\n2', 'IFF', 'LIST', 'A-A', 'A-G')): mode(u, 57, t)
    for i, (d_, t) in enumerate((('1', 'T-ILS'), ('2', 'ALOW'), ('3', ''), ('4', 'STPT'), ('5', 'CRUS'), ('6', 'TIME'), ('7', 'MARK'), ('8', 'FIX'), ('9', 'A-CAL'))): ky(-64+27.*(i % 3), 28-24.5*(i//3), d_, t)
    ky(22, 28, 'RCL', c=KEYB); ky(22, 3.5, 'ENTR', c=KEYB); ky(17.5, -21, '0', 'M-SEL'); p.line([(43, 42), (43, -64)], .8); ky(64, 31, 'WX', w=15.5, c=KEYB, rnd=True); rock(64, 4); p.text(50.5, 6, 'F\nL\nI\nR', 3.8); rock(-67, -52)
    # data control switch: square grey dobber that is pushed four ways
    g.use('Metal', (.34, .33, .30), .36); lathe(g, sub(F, -29, -52), [(8.6, 0), (8.6, 1.4), (7.2, 2.2)], 28); g.use('Rubber', (.36, .355, .33), .42); S_ = sub(F, -29, -52, 1.6); prism(g, S_, rr(6.6, 6.6, 1.4, 2), 10, .6); prism(g, sub(S_, 0, 0, 9.5), rr(10.6, 10.6, 2.2, 3), 9.5, 1.6, base=True); [prism(g, sub(S_, 0, q, 18.8), rr(8, 1., .4, 1), .7, .25) for q in (-2.6, 0, 2.6)]
    p.text(-43.5, -52, 'RTN', 3.6); p.text(-14.5, -52, 'SEQ', 3.6); p.text(-29, -39.3, '\u25b2', 3.4, f=DJ); p.text(-29, -64.6, '\u25bc', 3.4, f=DJ)
    lever(19, -50, 7.); p.text(19, -37.2, 'DRIFT C/O', 3.5); p.text(29.5, -50, 'NORM', 3.5, anchor='lm'); p.text(19, -65.2, 'WARN RESET', 3.5); lever(66, -42, 13., 3.); p.text(66, -28.6, 'GAIN', 3.5); p.text(56, -42, 'LVL', 3.5, anchor='rm'); p.text(66, -57, 'AUTO', 3.5)
    for u, v, t in ((-91, 34, 'SYM'), (-91, -28, 'BRT'), (91, 34, 'RET DEPR'), (91, -28, 'CONT')):
        g.use('Paint', SOOT, .7); prism(g, sub(F, u, v), rr(14, 52, 1.5, 2), .6, .2); g.use('Rubber', CREAM, .46); R = 30.; al = math.asin(23.5/R); lathe(g, sub(F, u-5.2, v, 13.-R, ry=90), [(R-1.2, 0), (R-.2, .9), (R, 1.8), (R, 8.6), (R-.2, 9.5), (R-1.2, 10.4)], 45, flute=(.75, 1, 4), arc=(math.pi-al, math.pi+al), base=True); p.text(u*(.888), v, t, 3.4, rz=90)
    p.text(-81, 5, 'ICP', 3.4, rz=90); g.use('Paint', BLK, .5); prism(g, sub(IC, 0, 0), rr(204, 154, 7, 4), 86, 1.5, -90)
def pedestal():
    g = Geo('Centre pedestal'); g.use('Paint', BLK, .5); H = 334
    prism(g, PD, rr(196, H, 5, 3), 150, 1.5, -176); [prism(g, sub(PD, sg*96.5, 0), rr(5, H, 1.5, 2), 34, 1.2, -26) for sg in (-1, 1)]
    g.use('Paint', BLK, .45); prism(g, sub(PD, 0, 170, 0, rx=-26), rr(200, 26, 6, 4), 26, 5, -8)                       # hood lip under the ICP
    f = D['ias_f']; dial(g, PD, -47, 112, 92, 92, 39.5, 'ias', [(f(486), .86, 4., .2)], 10, 6, MOD, 4., knob=(38, -38), names=('ias',)); dial(g, PD, 47, 112, 92, 92, 39.5, 'alt', [(180/1000*360, .84, 4.2, .12)], 10, 6, MOD, 2.8, knob=(-38, -38), names=('alt',)); g.use('Live'); disc(g, sub(PD, -47, 112, 6), rr(17, 7, .4, 1, 0, 14.5*41/39.5), -9.3, lambda q: live_uv('mach', 17, 7)(q-(0, 14.5*41/39.5))); disc(g, sub(PD, 47, 112, 6), rr(21, 9, .4, 1, -13, 1), -9.3, lambda q: live_uv('drum', 21, 9)(q-(-13, 1)))
    # attitude director
    L = A.label(98, 100); F = module(g, PD, 0, 13, 98, 100, (circ(36.5, 7), None), 7, 8, MOD, L, 5, scr=5); sphere_cap(g, F, 45, -5, 'ball', name='main ball'); g.use('Paint', BLK, .4); ring(g, sub(F, 0, 0, -5), circ(37, 7), circ(33.5, 7), 2.4, .4, 0)
    g.use('Paint', YEL, .4)
    for sg in (-1, 1): prism(g, sub(F, sg*17.5, 0, -2.4), [(-9, -.9), (9, -.9), (9, .9), (-9, .9)], .9, .2); prism(g, sub(F, sg*6, -2.7, -2.4, rz=sg*45), rr(1.6, 8, .4, 1), .9, .2)
    box(g, F, 0, 0, 2, 2, .9, -2.4, .2, .6); g.use('Paint', WHT, .5); [prism(g, sub(F, *ck_tex.P(31.4, a), -2.5, rz=-a), [(-1.8, -2.6), (1.8, -2.6), (0, 2.2)] if a % 90 == 0 else rr(1.1, 4.4, .3, 1), .5, .1) for a in (150, 160, 170, 180, 190, 200, 210, 120, 240)]
    pane(g, F, 36.5, -.8); g.use('Rubber', SOOT, .4); lathe(g, sub(F, 38, -39), [(5, 0), (5, 6), (4.3, 7)], 20, flute=(.45, 0, 1)); [L.text(sg*41, y, t, 2.4) for sg, y, t in ((-1, 32, 'GS'), (1, 32, 'OFF'), (-1, -34, 'LOC'), (1, 20, 'AUX'))]
    # angle of attack and vertical velocity tapes
    for sg, k in ((-1, 'aoa'), (1, 'vvi')):
        L = A.label(42, 100); F = module(g, PD, sg*72.5, 13, 42, 100, (rr(24, 58, 2, 7), None), 7, 6, MOD, L, 4, scr=4.4); a = np.linspace(-1, 1, 14); R = 46.; th = a*np.radians(37); V = np.stack([np.stack([np.full(14, x), R*np.sin(th), -4.5-R+R*np.cos(th)], -1) for x in (-13., 13.)], 1); uv = np.stack([np.stack([np.full(14, x), a*30], -1) for x in (-13., 13.)], 1).reshape(-1, 2); g.use('Live'); grid(g, TF(F, V.reshape(-1, 3)).reshape(14, 2, 3), live_uv(k, 26, 60)(uv))
        g.use('Paint', WHT if sg < 0 else (.8, .25, .03), .4); prism(g, sub(F, 0, 0, -3.6), rr(25, 1.1, .3, 1), .5, .1); prism(g, sub(F, -sg*11, 0, -3.4), [(-3, -2.5), (3, 0), (-3, 2.5)] if sg > 0 else [(3, 2.5), (-3, 0), (3, -2.5)], .6, .1); pane(g, F, 0, -.9, rr(24.2, 58.2, 2, 7)); L.text(0, 38, 'AOA' if sg < 0 else 'VERT VEL', 2.7); L.text(0, -38, 'DEG' if sg < 0 else 'FPM X1000', 2.4)
    # horizontal situation indicator
    L = A.label(98, 98); F = module(g, PD, 0, -88, 98, 98, (circ(38, 7), None), 9, 7, MOD, L, 5, scr=0); gm = g; g = Geo('Live compass card', pivot=sub(F, 0, 0, 0)); g.use('Dials'); disc(g, F, circ(38.4, 7), -8.6, lambda p: D['hsi'].uvf(p*1.08)); card = g; g = gm
    g.use('Paint', WHT, .5); prism(g, sub(F, 0, 0, -6.4), rr(1.5, 17, .4, 1), .5, .1); prism(g, sub(F, 0, 1.5, -6.4), rr(12, 1.5, .4, 1), .5, .1); prism(g, sub(F, 0, -6, -6.4), rr(5, 1.3, .4, 1), .5, .1); prism(g, sub(F, 0, 33, -5.6), [(-2.4, 4), (0, -2.4), (2.4, 4)], .6, .1)
    g = card; F3 = sub(F, 0, 0, -7.6); g.use('Paint', (.75, .40, .03), .45); [prism(g, sub(F3, 0, v), rr(1.7, l, .4, 1), .6, .15) for v, l in ((23, 12), (-23, 12))]; prism(g, sub(F3, 0, 29), [(-3.4, -2), (3.4, -2), (0, 4)], .6, .15); prism(g, sub(F3, 5, 0), rr(1.6, 28, .4, 1), .6, .15); g.use('Paint', (.05, .42, .62), .45); prism(g, sub(F, *ck_tex.P(34.5, 0), -6.6), rr(6, 3.4, .5, 1), .8, .2); g = gm
    pane(g, F, 38, -.8)
    for sg, k, t in ((-1, 'miles', 'MILES'), (1, 'course', 'COURSE')): q = sub(F, sg*36.5, 41, 0); g.use('Paint', BLK, .4); ring(g, q, rr(21, 9.6, 1, 3), rr(17.5, 6.6, .6, 3), 1.2, .3, 0); g.use('Live'); disc(g, q, rr(17.6, 6.8, .5, 3), .35, live_uv(k, 17.6, 6.8)); L.text(sg*36.5, 33.6, t, 2.1); g.use('Rubber', SOOT, .4); lathe(g, sub(F, sg*39, -39), [(6.4, 0), (6.4, 7), (5.6, 8)], 22, flute=(.5, 0, 1)); L.text(sg*39, -30.5, 'HDG' if sg < 0 else 'CRS', 2.3)
    p = Panel(g, sub(PD, -72.5, -88), 42, 98, t=30, w0=-24, screws=4); p.knob(0, 14, 9, 12, -40, ('ILS\nTCN', 'TCN', 'NAV', 'ILS\nNAV'), 'MODE', -80, 53, sz=2.); p.text(0, 40, 'INSTR', 2.6); p.knob(0, -26, 6.5, 10, 60, (), 'INSTR HDG')
    p = Panel(g, sub(PD, 72.5, -88), 42, 98, t=30, w0=-24, screws=4); p.knob(0, 16, 8.4, 12, 0, ('TEST', 'NORM', 'RSVR', 'INT', 'EXT'), '', -100, 50, sz=2.); p.text(0, 40, 'FUEL QTY SEL', 2.4); p.tog(0, -26, 'NORM', 'WING FIRST', 'EXT FUEL TRANS', 1, 14, sz=2.)
    # vent and rudder pedal adjust under the pedestal
    F = module(g, PD, 0, -157, 42, 38, (circ(14.5, 7), None), 14, 8, BLK, None, 6, 30, 4.); g.use('Rubber', SOOT, .6); [prism(g, sub(F, 0, v, -11, rx=35), rr(27, 6, .5, 1), 1.2, .3) for v in (-9, -3, 3, 9)]; disc(g, F, circ(15, 7), -13.6); lathe(g, sub(PD, -58, -155, 4), [(8.5, 0), (8.5, 8), (7, 10)], 28, flute=(.8, 0, 1))

# ================================================================== glareshield and head-up display
# folds of the hood, right half, from the rear edge (0) to the front corner (6) and the nose (7): top fold, upper and lower side crease, two corners of the rear cut-out, foot
HD = lambda y: .697-.2126*(y-3.04)                                    # flat top deck, falls 12 degrees towards the nose
HY = (3.040, 3.105, 3.235, 3.37, 3.50, 3.595, 3.685); HX = np.interp(HY, (3.04, 3.685), (.249, .132))
HOOD = np.array([[(x, y, HD(y)) for x, y in zip(HX, HY)]+[(.135, 3.812, .450)],
    [(.371, 2.989, .553), (.363, 3.09, .545), (.347, 3.235, .533), (.322, 3.37, .530), (.294, 3.50, .528), (.265, 3.60, .524), (.230, 3.70, .516), (.176, 3.812, .4475)],
    [(.367, 2.989, .476), (.3595, 3.09, .488), (.345, 3.235, .515), (.3195, 3.37, .508), (.2915, 3.50, .506), (.2625, 3.60, .502), (.2275, 3.70, .495), (.175, 3.810, .444)],
    [(.3585, 3.026, .454), (.3565, 3.095, .462), (.342, 3.235, .479), (.317, 3.37, .480), (.289, 3.50, .480), (.260, 3.60, .479), (.225, 3.70, .478), (.174, 3.806, .441)],
    [(.355, 3.061, .433), (.353, 3.10, .440), (.339, 3.235, .452), (.314, 3.37, .456), (.286, 3.50, .458), (.257, 3.60, .460), (.222, 3.70, .463), (.173, 3.802, .439)],
    [(.351, 3.063, .395), (.347, 3.105, .395), (.332, 3.235, .400), (.307, 3.37, .410), (.279, 3.50, .420), (.251, 3.60, .430), (.216, 3.70, .440), (.171, 3.796, .436)]])
def hood_rows():
    """fine rows of the right half, (rows, points, 3): first point = edge of the opening in the deck"""
    ts = np.r_[0, .04, np.linspace(.2, 4.4, 22), 4.505, 4.75, 5, 5.2, 5.5, 5.8, np.linspace(5.9, 6.1, 7), 6.3, 6.65, 7]; pc = [PC(np.arange(7), f[:7]) for f in HOOD]
    at_ = lambda i, t: pc[i](t) if t <= 6 else HOOD[i, 6]*(7-t)+HOOD[i, 7]*(t-6)
    def bend(i, t):                                                    # soft fold where deck and sides turn down to the nose
        if not 5.9 < t < 6.1: return at_(i, t)
        u = (t-5.9)/.2; return (1-u)**2*at_(i, 5.9)+2*u*(1-u)*at_(i, 6.)+u*u*at_(i, 6.1)
    R = []
    for t in ts:
        P = [bend(i, t) for i in range(6)]; y = P[0][1]; P = [np.array((min(P[0][0]-.012, np.interp(y, (3.548, 3.595), (.122, .088))), *P[0][1:]))]+P; R.append(fillet(P, (.009, .013, .013, .012, .010), 5))
    R = np.array(R); L_, S_ = np.gradient(R, axis=0), np.gradient(R, axis=1); n = np.cross(S_, L_); return ts, R, n/np.linalg.norm(n, axis=2)[..., None]
def glare():
    from scipy.interpolate import LinearNDInterpolator as LN
    g = Geo('Glareshield'); ts, R, nn = hood_rows(); m, n = R.shape[:2]; k = R[:, :, 1].argmax(); w = np.zeros((m, n)); w[0] = .55; w[1:5, 3:16] = .10; q = R[:, 2:].reshape(-1, 3); side = LN(q[:, 1:], np.c_[q[:, 0], nn[:, 2:].reshape(-1, 3)])
    for sg in (-1, 1):
        S = np.array((sg, 1, 1)); g.use('Anti-glare'); grid(g, R*S, flip=sg < 0, wear=w.ravel())
        T = 4.5*mm; I = R-nn*T; I[0] = R[0]-nn[1]*T; j = int(np.searchsorted(ts, 3.)); g.use('Paint', (.105, .100, .090), .55); e = np.array([R[0], R[0]*.8+I[0]*.2+[0, -.0007, 0], R[0]*.2+I[0]*.8+[0, -.0007, 0], I[0]]); grid(g, e*S, flip=sg > 0, wear=np.repeat([.45, .60, .40, .1], n)); g.use('Paint', (.013, .013, .013), .75); grid(g, I[:j]*S, flip=sg > 0)      # bare metal shows along the edge
    i = int(np.searchsorted(ts, 5.)); g.use('Anti-glare'); a = R[i:, 0]; b = nn[i:, 0]; grid(g, np.stack([a*[-1, 1, 1], a*[0, 1, 1], a], 1), flip=False)                                                    # bridge in front of the opening
    # opening in the deck, with the back of the HUD inside
    o = np.array([(-.122, 3.046), (-.122, 3.548), (-.088, 3.595), (.088, 3.595), (.122, 3.548), (.122, 3.046)]); z = HD(o[:, 1]); g.use('Paint', (.012, .012, .012), .7); grid(g, np.array([np.c_[o, z], np.c_[o, z-.004], np.c_[o*[.985, 1], z-.0045], np.c_[o*[.985, 1], z-.075]]), flip=False, smooth=False, wear=np.repeat([.45, .2, 0, 0], 6)); g.add(np.c_[o*[.985, 1], z-.075], [np.arange(6)[::-1]], smooth=False)
    def deck(x, y): return frame((x, y, HD(y)), X, (0, 1, -.2126))
    def wall(sg, y, z, up=(0, 0, 1), right=None):
        v = side(y, z); p, nx = np.array((sg*v[0], y, z)), nrm(v[1:]*[sg, 1, 1]); r = np.cross(up, nx) if right is None else np.asarray(right, float); return frame(p, r-nx*r.dot(nx), np.cross(nx, r))
    def rivet(F, r=2.9, bare=.6):
        g.use('Metal', (.46, .44, .40) if RNG.random() < bare else (.06, .06, .058), .42); lathe(g, F, [(r, -.4), (r*.97, .28), (r*.52, .32), (r*.40, .05)], 12)
    px = lambda u, v: (3.04+(1015-u)*.783*mm, .697-(v-310)*.76*mm)           # measured on a side view
    for sg in (-1, 1):
        for u, v in ((743, 390), (808, 415), (877, 397), (917, 405), (957, 397), (937, 457), (973, 445), (1027, 447), (1055, 538), (717, 498), (744, 492), (757, 528), (777, 479), (809, 575), (839, 574), (822, 623), (772, 580), (790, 650), (833, 677), (686, 410)): rivet(wall(sg, *px(u, v)))
        for y in np.linspace(3.13, 3.53, 7): rivet(deck(sg*.131, y), 2.8)
        for y, x in ((3.30, .178), (3.255, .150), (3.255, .205), (3.42, .160)): rivet(deck(sg*x, y), 2.8, .5)
        # row of small vents along the crease
        for j, u in enumerate(np.linspace(576, 215, 10)):
            y = px(u, 0)[0]; z = float(np.interp(y, HOOD[1, :7, 1], HOOD[1, :7, 2]))-.006; d = np.array(side(y-.012, z+.0005)[0]-side(y+.012, z-.0005)[0]); F = wall(sg, y, z, right=(sg*d, -.024, .0008) if sg > 0 else (-d*sg, .024, -.0008)); g.use('Paint', (.0015, .0015, .0015), .95); prism(g, F, rr(23, 5., 2.4, 3), 1.5, .2, -.8, wear=0); g.use('Anti-glare'); prism(g, sub(F, 0, -3.3), rr(24, 1.5, .7, 1), 1.7, .5, -.6, wear=.9)
        # joint between the front and rear part
        s = np.array([(3.274, .6455), (3.262, .619), (3.246, .583), (3.230, .545), (3.224, .528), (3.219, .508), (3.206, .452), (3.196, .410)]); s = np.c_[np.interp(np.linspace(0, 7, 40), np.arange(8), s[:, 0]), np.interp(np.linspace(0, 7, 40), np.arange(8), s[:, 1])]; F = [wall(sg, *q) for q in s]; P = np.array([f[:3, 3]+f[:3, 2]/mm*.00025 for f in F]); N_ = np.array([f[:3, 2]/mm for f in F]); P = np.vstack([[(sg*.124, 3.275, HD(3.275)+.0003)], P]); N_ = np.vstack([[(0, .2, .98)], N_]); g.use('Paint', (.003, .003, .003), .9); sweep(g, P, rsec(1.5, .5, .1), up=N_); g.use('Paint', (.03, .03, .03), .6); sweep(g, P+[0, -.0012, 0]+N_*.0001, rsec(.7, .7, .1), up=N_, wear=.72*np.ones(len(rsec(.7, .7, .1))))
    for v, y in ((0, 3.622), (0, 3.660)): [rivet(deck(x, y), 2.7, .95) for x in (-.0345, -.0125, .0125, .0345)]
    g.use('Paint', (.003, .003, .003), .9); sweep(g, [(0, 3.597, HD(3.597)+.0002), (0, 3.676, HD(3.676)+.0002)], rsec(1.2, .5, .1), up=(0, .2, .98))
    # eyebrow warning lights, just inside the sloping edge
    g = Geo('Eyebrow lights'); LQ, off, lg = (150, 146, 128), (.215, .178, .125), (34, 28, 21); T0, C0, D0 = R[0, 2], np.array((.3685, 2.993, .550)), HOOD[2, 0]
    def lamp(sg, p, tan, out, w, h, t, c=off, on=.10, col=lg, sz=2.7, split=0):
        F = frame(p*[sg, 1, 1], tan*np.array((sg, 1, 1))*sg, out*np.array((sg, 1, 1))); s = Panel.__new__(Panel); s.g, s.A = g, A; g.use('Paint', SOOT, .6); prism(g, F, rr(w+3.6, h+3.6, 1.2, 2), 20, .6, -19); s.F = sub(F, 0, 0, 1.)
        s.key(0, 0, w, h, t, c, 3.2, sz, col, 1.2, lamp=on); g.use('Paint', SOOT, .6); split and prism(g, sub(s.F, 0, 0, 3.6), rr(w, .7, .2, 1), .5, .1)
    tn = nrm(C0-T0); out = nrm(np.array((-tn[2], 0, tn[0]))); org = T0-out*.0205+[0, .012, 0]
    for sg, L in ((-1, ((28, 42, 26, 'MASTER\nCAUTION', off, .1, lg, 5.2, 0), (82, 30, 21, 'TF\nFAIL', off, .1, lg, 4.6, 0), (114, 17, 18, 'F-ACK', KEYC, .06, LK, 4., 0), (136.5, 17, 18, '', KEYC, .06, LK, 4., 0))), (1, [(60+20.6*i, 18.4, 26, t, off, .1, lg, sz*.8, 1) for i, (t, sz) in enumerate((('ENG FIRE\nENGINE', 4.0), ('HYD/OIL\nPRESS', 4.2), ('FLCS\nDBU ON', 4.4), ('TO/LDG\nCONFIG', 4.2), ('CANOPY\nOXY LOW', 4.0)))])):
        for u, w, h, t, c, on, col, sz, sp in L: lamp(sg, org+tn*(u+6)*mm, tn, out, w, h, t, c, on, col, sz, sp)
        g.use('Metal', (.4, .4, .38), .4); [lathe(g, frame((org+tn*u*mm+out*.004)*[sg, 1, 1], X, Z), [(3, 0), (3, 1), (1.6, 1.6)], 10) for u in ((-2, 55) if sg < 0 else (40, 160))]
    dn = np.array((-.05, 0, -1.)); ot = np.array((1., 0, -.05))
    for z, t in ((.5325, ''), (.5095, 'IFF\nIDENT')):
        F = frame((-.3525, 3.004, z), X, Z); s = Panel.__new__(Panel); s.g, s.F, s.A = g, sub(F, 0, 0, 1), A; g.use('Paint', SOOT, .6); prism(g, F, rr(21.6, 21.6, 1.2, 2), 20, .6, -19); s.key(0, 0, 18, 18, t, KEYC, 3.2, 4.2, LK, 1.2, lamp=.06)
def hudset():
    g = Geo('HUD unit'); g.use('Paint', BLK, .5); xs = lambda pts, x0, x1, **k: prism(g, frame((x0, 0, 0), Y, Z), np.array(pts)*1000, (x1-x0)*1000, **k)          # side-view profile extruded towards +x
    xs([(3.022, .600), (3.330, .585), (3.330, .652), (3.285, .668), (3.240, .670), (3.238, .655), (3.052, .655), (3.050, .690), (3.022, .692)], -.106, .106, b=1.5, base=True)
    [xs([(3.030, .60), (3.315, .60), (3.300, .676), (3.030, .698)], *((x, x+.0045) if x > 0 else (x-.0045, x)), b=1., base=True) for x in (-.1065, .1065)]
    # lens under the glass
    # exit lens of the projector: 6.7 in (170 mm) across, domed, coated, tilted towards the pilot; the lip covers its near edge
    F = frame((0, 3.129, .6835), X, (0, 1, .10)); g.use('Paint', BLK, .40); ring(g, F, rr(209, 180, 5, 18), rr(172, 172, 85.9, 18), 12, 1.2, -10); g.use('Paint', (.020, .020, .020), .30); ring(g, F, rr(177, 177, 88.4, 18), rr(171, 171, 85.4, 18), 5, .9, 0); O_ = rr(171, 171, 85.4, 18); g.use('Paint', (.003, .003, .003), .8); disc(g, F, O_, -6.)
    q = np.linspace(1, .004, 26); g.use('HUD exit lens'); grid(g, TF(F, np.vstack([np.c_[O_*t, np.full(len(O_), 2+20*(1-t*t))] for t in q])).reshape(26, len(O_), 3)[:, np.r_[:len(O_), 0]], np.stack([np.repeat(q[:, None], len(O_)+1, 1), np.repeat(np.linspace(0, 1, len(O_)+1)[None], 26, 0)], -1).reshape(-1, 2))
    g.use('Metal', (.20, .20, .19), .45); [lathe(g, sub(F, x, y, 2), [(2.6, 0), (2.4, .6), (1.3, .8)], 10) for x in (-96, 96) for y in (-40, 40, 78)]
    # combiner glass: leans 45 degrees, top edge towards the pilot
    b0, b1 = np.array((3.270, .687)), np.array((3.032, .9195)); g2 = Geo('HUD_Glass'); g2.use('HUD glass'); nu, nv = 34, 22; U, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv)); d = nrm(b1-b0); nm_ = np.array((d[1], -d[0]))
    LEAN = .030                                                                   # side plates open upwards: top about 6 % wider than the base (straight-on photo of an F-16C panel)
    BU = .021                                                                     # glass and side plates bulge forward, 7 % of their length (side photograph of a Block 50)
    def surf(U, V, o=0.): a = V*(1+.030*(1-U**2)*V); bow = (.006+.0095*V)*(1-U**2)+BU*4*V*(1-V)+o; return np.stack([(.1255-(.0148-.2325*LEAN)*V)*U, b0[0]+(b1-b0)[0]*a+bow*nm_[0], b0[1]+(b1-b0)[1]*a+bow*nm_[1]], -1)
    G_ = surf(U, V); grid(g2, G_); S_ = surf(U, V, -.0016)
    g3 = Geo('HUD_Symbols'); g3.use('HUD symbols'); d = S_-E; az, el = d[..., 0]/d[..., 1], d[..., 2]/d[..., 1]; grid(g3, S_, np.stack([az/live.HA+.5, (el-live.HC)/live.HA+.5], -1).reshape(-1, 2)); print('  HUD glass seen from the eye: x', az[:, 0].max().round(3), az[:, -1].min().round(3), 'z', el[0].max().round(3), el[-1].min().round(3))
    g.use('HUD glass edge'); T_ = surf(np.linspace(-1.03, 1.03, 31), np.ones(31)); sweep(g, T_+[0, -.0005, .0008], rsec(3.0, 9.5, .8, 2), up=(0, .72, .69)); g.use('Paint', (.05, .12, .09), .2); sweep(g, G_[0], csec(1.6, 6), up=(0, .6, .8))
    for sg in (-1, 1):                                                            # fin-like side plates, their rear edge is the slender upright that the pilot sees; both lean in at the top and open towards the nose
        i0 = len(g.V); g.use('Paint', BLK, .45); pr = [(3.020, .688), (3.274, .672), (3.2835, .690)]+[tuple(b0+(b1-b0)*v+nm_*(BU*4*v*(1-v)+.0035)) for v in np.linspace(.08, 1., 15)]+[(3.028, .9275), (3.006, .9270), (3.0015, .919), (3.0195, .876), (3.0265, .867), (3.020, .857)]; xs(pr, *sorted((sg*.0042, 0.)), b=1., base=True, wear=.8)
        for q, wd, dp, c in (([(3.0185, .690), (3.0165, .780), (3.0185, .8580)], 13, 9, (.060, .058, .054)), ([(3.0225, .8640), (3.0115, .894), (3.0000, .9245)], 14, 10, (.040, .039, .038))): g.use('Paint', c, .42); sweep(g, spl([(-sg*(wd/2-4.2)*mm, b, e) for b, e in q], 9), rsec(wd, dp, 1.6, 2), up=(0, 1, 0), wear=.5*np.ones(12))
        g.use('Metal', (.28, .28, .27), .35); [lathe(g, frame((sg*.0042, y, z), Y*sg, Z), [(3.2, 0), (3., .7), (1.6, 1.)], 12) for y, z in ((3.045, .72), (3.045, .83), (3.13, .72), (3.236, .705))]
        cv = lambda v, o: tuple(b0+(b1-b0)*v+nm_*(BU*4*v*(1-v)+o)); bd = [cv(v, .0050) for v in np.linspace(.05, 1., 18)]+[(3.030, .9300), (3.0035, .9295), (2.9985, .919), (3.0165, .8765), (3.0270, .8700)]+[cv(v, -.0370) for v in np.linspace(.86, .05, 15)]
        g.use('Paint', BLK, .42); xs(bd, *sorted((sg*.0112, sg*.0040)), b=1.6, base=True, wear=.8); g.use('Metal', (.28, .28, .27), .35); [lathe(g, frame((sg*.0112, *cv(v, o)), Y*sg, Z), [(2.6, 0), (2.4, .6), (1.3, .8)], 10) for v, o in ((.12, -.006), (.14, -.029), (.84, -.006), (.80, -.029))]
        g.use('Paint A', (.012, .012, .012), .5); L = A.label(150, 14); L.rect(0, 0, 148, 12, .9, (212, 210, 200)); L.text(0, 0, 'CLEAN GLASS WITH LENS TISSUE AND ALCOHOL ONLY', 4.6, (212, 210, 200)); dv = nrm(np.array((0, *(b1-b0))))*(1 if sg < 0 else -1); prism(g, frame((sg*.0113, *cv(.47, -.0155)), dv, np.cross((sg, 0, 0), dv)), rr(150, 14, .8, 1), .3, .1, uvf=L.uvf)
        for v in g.V[i0:]: v[:, 0] += sg*(.1123+.0575*(v[:, 1]-3.018)+LEAN*(v[:, 2]-.69))
        [box(g, frame((sg*.1235, 3.10+.10*i, .685-.012*i), X, Y), 0, 0, 11, 34, 10, -6, 1.5, 2) for i in (0, 1)]
    # lip above the control panel: a solid chamfered bar with three screws
    g.use('Paint', BLK, .5); xs([(3.0125, .6935), (3.0470, .6880), (3.0470, .7090), (3.0290, .7115), (3.0165, .7050)], -.1055, .1055, b=1.2, base=True, wear=.7); g.use('Metal', (.42, .42, .40), .35); [lathe(g, frame((x, 3.0385, .7101), X, (0, 1, -.139)), [(4.6, -.5), (4.6, .5), (4., .9), (2.2, .9), (2.0, .1), (.02, .1)], 18) for x in (-.079, 0, .079)]
    # cheeks of the housing beside the control panel, with a latch pocket and a joint line
    for sg in (-1, 1):
        g.use('Paint', BLK, .5); xs([(2.972, .553), (3.100, .545), (3.108, .6845), (3.013, .6945)], *sorted((sg*.1005, sg*.1062)), b=1.6, base=True, wear=.7); F = frame((sg*.1062, 3.052, .632), Y*sg, Z); ring(g, F, rr(34, 62, 3, 3), rr(29, 57, 2, 3), 1.4, .5, -.2); g.use('Paint', (.006, .006, .006), .7); disc(g, F, rr(30, 58, 2, 3), .15); g.use('Metal', (.25, .25, .24), .4); lathe(g, sub(F, 0, -18, 0), [(4.5, 0), (4.2, 1.4), (2, 1.6)], 12); g.use('Paint', (.004, .004, .004), .9); prism(g, sub(F, sg*-26, 0, 0), rr(1.2, 118, .4, 1), .15, 0.)
    # what stands in the deck opening in front of the glass: second camera, plugs, cooling box, cable loom
    dz = lambda x, y, h: (x, y, HD(y)+h); g.use('Paint', BLK, .5); xs([(3.330, .60), (3.545, .555), (3.545, .575), (3.42, .604), (3.40, .622), (3.330, .634)], -.112, .112, b=1.2, base=True); box(g, frame(dz(0, 3.478, -.024), X, (0, 1, -.2126)), 0, 0, 56, 96, 24, 0, 5, 3); box(g, frame(dz(0, 3.348, -.004), X, (0, 1, -.2126)), 0, 0, 44, 40, 22, 0, 2, 3); lathe(g, frame(dz(0, 3.345, .022), X, (0, .25, 1)), [(12, -52), (12, 0), (10.8, .8), (9.4, .8), (9., -3)], 24, base=True); g.use('HUD lens'); lathe(g, sub(frame(dz(0, 3.345, .022), X, (0, .25, 1)), 0, 0, -52, ry=180), dome(10.5, 3, 5), 20, cap=False)
    g.use('Metal', (.33, .33, .31), .42); box(g, frame(dz(0, 3.398, .002), X, (0, 1, -.2126)), 0, 0, 104, 13, 10, 0, 1.2, 2); [lathe(g, frame(dz(x, 3.392, .005), -X, (0, .2126, 1)), [(8.5, 0), (8.5, 16), (10.2, 17), (10.2, 29), (8, 31), (6.6, 44)], 20, flute=(.5, 2, 3)) for x in (-.086, .086)]
    g.use('Rubber', SOOT, .5); tube(g, [dz(0, 3.404, .010), dz(-.012, 3.430, .015), dz(-.042, 3.462, .012), dz(-.052, 3.505, .006), dz(-.032, 3.545, .004), dz(.012, 3.565, .001), dz(.055, 3.575, -.012), dz(.085, 3.580, -.035)], 7.4, 12, 40); [tube(g, [dz(x, 3.435, .005), dz(x*.97, 3.480, .003), dz(x*.90, 3.525, -.010), dz(x*.7, 3.560, -.040)], 4.6, 9, 20) for x in (-.086, .086)]; g.use('Cloth', (.34, .33, .29)); [tube(g, [dz(-.0425-.0095*t, 3.463+.030*t, .012-.004*t), dz(-.0455-.0095*t, 3.470+.030*t, .0112-.004*t)], 8., 10) for t in (0, 1.05)]
    # angle-of-attack indexer (left) and refuelling / nose-wheel steering indicator (right): slim boxes, long fore and aft
    g = Geo('Indexers'); a8 = math.radians(12.5)
    for sg in (-1, 1):
        F = frame((sg*.171, 3.108, .7265), (math.cos(a8), -sg*math.sin(a8), 0), (0, .10, 1)); s = Panel.__new__(Panel); s.g, s.F, s.A = g, F, A; g.use('Paint', BLK, .45); prism(g, F, rr(25, 55, 1.6, 2), 108, 1.1, -108, base=True, wear=.8)
        ring(g, F, rr(23, 52, 1.4, 2), rr(17.6, 47.6, 1., 2), 1.6, .5, .4); g.use('Paint', (.0035, .0035, .0035), .16); disc(g, F, rr(17.8, 47.8, 1., 2), .25)
        for i, (on, y) in enumerate(((.05, (150, 30, 20)), (.05, (40, 150, 70)), (3.2, (255, 140, 14))) if sg < 0 else ((.05, (70, 120, 190)), (.05, (50, 150, 80)), (.05, (190, 130, 40)))):       # only the drawn symbol lights up: jet is fast, so amber caret steady, refuelling lights out
            L = A.label(16, 14, 2.); g.use('Lamp', (.002, .002, .002), on)
            if sg < 0: L.arc(0, 0, 4.7, 0, 360, 1.9, y) if i == 1 else [L.line([(-5., 3.4*k), (0, -3.4*k), (5., 3.4*k)], 2.2, y) for k in ((1-i),)]
            else: L.text(0, 0, ('RDY', 'AR\nNWS', 'DISC')[i], (5.0, 4.6, 5.0)[i], y)
            disc(g, sub(F, 0, 15.8-15.8*i), rr(16, 14, .8, 2), .55, L.uvf)
        # sheet metal hood: open towards the pilot, the lights sit 42 mm deep in it; slot with dimmer lever on the outer side (photos of the 179th and of the cockpit from above)
        HM = (.205, .190, .170); cw = lambda o: o if (o[:, 0]@np.roll(o[:, 1], -1)-o[:, 1]@np.roll(o[:, 0], -1)) > 0 else o[::-1]; rt = lambda w: 35.5+(w-42)*.049
        for k in (-1, 1):
            Q_ = sub(F, k*15., 0, 0, ry=k*90); o = lambda P, k=k: cw(np.array(P, float)*[-k, 1]); g.use('Metal', HM, .50); prism(g, Q_, o(fillet([(42, 0), (42, -31), (-122, -23), (-122, rt(-122)), (42, rt(42)), (42, 0)], 3, 3)[:-1]), 1.3, .3, base=True, wear=.5); g.use('Paint', (.010, .010, .010), .75); prism(g, sub(F, k*14.9, 0, 0, ry=-k*90), cw(np.array([(41.5, -30), (-121, -22), (-121, rt(-121)-1.6), (41.5, rt(41)-1.6)], float)*[k, 1]), .35, 0.)
            if k == sg: g.use('Metal', tuple(c*1.12 for c in HM), .46); prism(g, sub(Q_, 0, 0, 1.3), o([(42, rt(42)-12), (42, rt(42)+.4), (-126, rt(-126)+.4), (-126, rt(-126)-12)]), .9, .3, wear=.8); [screw(g, Q_, -k*w, rt(w)-6, 2.2, 2.2) for w in (-116, 30)]; g.use('Metal', (.10, .092, .084), .5); prism(g, sub(Q_, 0, 0, 1.3), o([(-20, -29.5), (-20, -23), (-118, -18), (-118, -25)]), 2.4, .8, base=True); [prism(g, sub(Q_, 0, 0, 1.3), o([(w, -34), (w, -26), (w-18, -26), (w-18, -34)]), 5., 1.4, base=True) for w in (-24, -52, -80)]
        g.use('Metal', HM, .50); prism(g, sub(F, -16.3, 0, 0, ry=90), cw(np.array([(42, rt(42)), (-122, rt(-122)), (-122, rt(-122)-1.3), (42, rt(42)-1.3)], float)*[-1, 1]), 32.6, .3, base=True, wear=.6); g.use('Paint', (.010, .010, .010), .75); prism(g, sub(F, -14.8, 0, 0, ry=90), cw(np.array([(41.5, rt(41)-1.35), (-121, rt(-121)-1.35), (-121, rt(-121)-1.7), (41.5, rt(41)-1.7)], float)*[-1, 1]), 29.6, 0.)
        g.use('Paint', (.010, .010, .010), .75); prism(g, sub(F, 0, 1.6, -5.), rr(29.6, 64, 1., 1), 1.2, .1, base=True)          # back wall round the light unit: no daylight through the hood
        # dimmer: curved white scale, slot, pivot plate with two screws, lever that sticks out
        q = sub(F, sg*16.3, -2, -38, ry=sg*90); ar = np.radians(np.linspace(-52, 52, 26)); hx = -sg; crc = lambda R0, R1: np.r_[np.c_[hx*R0*np.cos(ar), R0*np.sin(ar)], np.c_[hx*R1*np.cos(ar), R1*np.sin(ar)][::-1]]
        g.use('Paint', (.55, .54, .50), .5); prism(g, q, cw(crc(33.5, 36.)), .25, .05); g.use('Paint', (.006, .006, .006), .8); prism(g, q, cw(crc(28.5, 32.)), .3, .05); g.use('Metal', (.13, .10, .085), .5); prism(g, q, rr(17, 35, 8.4, 6), 1.8, .6, base=True); [screw(g, q, 0, v_, 1.8, 2.2) for v_ in (-11, 11)]; lathe(g, q, [(6.4, 1.6), (6.4, 3.6), (5.4, 4.4), (.1, 4.5)], 24)
        tl = math.radians(24); lv = np.array([(0, 0, 3.4), (hx*14*math.cos(tl), 14*math.sin(tl), 3.6), (hx*30*math.cos(tl), 30*math.sin(tl), 3.8), (hx*33*math.cos(tl), 33*math.sin(tl), 10.), (hx*33.4*math.cos(tl), 33.4*math.sin(tl), 15.)]); sweep(g, spl([at(q, *k_) for k_ in lv], 18), rsec(5.6, 1.6, .6, 2), up=q[:3, 2]); g.use('Rubber', SOOT, .45); box(g, sub(q, hx*33.4*math.cos(tl), 33.4*math.sin(tl), 0, rz=sg*-24), 0, 0, 7, 5, 9, 12, 1.4, 2)
        q = sub(F, sg*12.5, 0, -30, ry=sg*90); L = None
        L = A.label(38, 24); L.rect(0, 0, 36, 22, .3, (190, 190, 180), (24, 25, 27), .6); [L.text(-16, 7-4.7*j, t, 2.7, (205, 205, 196), anchor='lm') for j, t in enumerate(('INDICATOR, ANGLE OF ATTACK' if sg < 0 else 'INDICATOR, REFUELING', 'PART NO   4 1 6 7', 'SERIAL    0 0 5 2', '28 V DC'))]; g.use('Paint A', BLK, .45); disc(g, sub(F, -sg*12.5, 6, -80, ry=-sg*90), rr(38, 24, .6, 1), .2, L.uvf)
        # foot on the deck and flat lead
        g.use('Paint', BLK, .5); u0 = np.array((math.cos(a8), 0, 0)); D_ = frame((sg*.1775, 3.166, HD(3.166)), (math.cos(a8), -sg*math.sin(a8), 0), (0, 1, -.2126)); prism(g, D_, rr(36, 92, 4, 3), 4, 1, -2, wear=.35); [screw(g, D_, i*13, j*41, 4, 2.6) for i in (-1, 1) for j in (-1, 1)]; box(g, D_, 0, -2, 17, 72, 26, 1, .8, 2, wear=.4); g.use('Metal', (.42, .42, .40), .4); box(g, D_, sg*10.5, -14, 4, 22, 13, 3, .8, 1)
        e = (F@np.array((0, 4, -108, 1)))[:3]; g.use('Rubber', SOOT, .5); lathe(g, sub(F, 0, 4, -108, ry=180), [(6, 0), (6, 5), (4.4, 6.5), (4.4, 10)], 16); tube(g, [e, e+[sg*.0012, .022, -.002], e+[sg*.003, .040, -.022], np.array((sg*.190, 3.272, HD(3.272)+.012)), np.array((sg*.193, 3.300, HD(3.300)+.003)), np.array((sg*.196, 3.322, HD(3.322)-.004))], 2.7, 8, 30)

# ================================================================== auxiliary consoles
def aux():
    g = Geo('Left auxiliary console'); F = AUX(-1); g.use('Paint', GREY, .6); prism(g, F, rr(146, 182, 3), 60, 1.2, -66)
    p = Panel(g, sub(F, 0, 34), 142, 108, t=8, w0=-6, c=MOD)
    p.L.rect(-46, 32, 25, 25, .1, LY, LY, 1); p.L.stripes(-46, 32, 24, 24, 4.); p.L.dot(-46, 32, 9.4, LK); g.use('Paint', (.32, .32, .30), .4); lathe(g, sub(p.F, -46, 32), [(8.6, 0), (8.6, 4), (7.4, 5.2), (6.8, 4.2), (.1, 4.2)], 26); p.text(-46, 48, 'EMER STORES JETTISON', 2.3)
    p.tog(-56, 2, 'CAT III', 'CAT I', 'STORES CONFIG', -1, 14); p.tog(-30, 2, 'ENABLE', 'OFF', 'GND JETT', -1, 14); p.tog(-6, 2, 'UP', 'DN', 'HOOK', 1, 17, c=(.6, .36, .03)); p.tog(-56, -34, 'CHAN 1', 'CHAN 2', 'BRAKES', 1, 14); p.tog(-28, -34, 'PARKING BRAKE', 'OFF', '', -1, 14, side='ANTI\nSKID'); p.tog(4, -34, 'LANDING', 'TAXI', 'LIGHTS', 0, 14, side='OFF')
    for u, v, t in ((-14, 42, 'NOSE'), (-22, 27, 'LEFT'), (-6, 27, 'RIGHT')): p.key(u, v, 9, 9, '', (.02, .09, .035), 3, lamp=.35, round_=True); p.text(u, v-7, t, 1.9)
    p.text(-14, 50, 'WHEELS DOWN', 2.2); p.key(22, 42, 11, 11, 'HORN\nSIL', KEYC, 4, 1.9); p.text(22, 33.5, 'SILENCER', 1.9); p.key(58, 40, 9, 9, '', KEYC, 4, round_=True); p.text(58, 32, 'DN LOCK\nREL', 1.9)
    Q = sub(p.F, 40, -2); p.L.rect(40, 2, 15, 66, .6, LEG, (5, 5, 5), 3); p.text(40, 39, 'UP', 2.6); p.text(53, -26, 'DN', 2.6)            # landing gear handle, up and dark
    g.use('Metal', (.55, .55, .53), .35); tube(g, [at(Q, 0, 4, -4), at(Q, 0, 14, 16), at(Q, 0, 26, 34)], 4.4, 10, 14); W_ = sub(Q, -9, 31, 40, ry=90); g.use('Rubber', (.035, .035, .036), .5); lathe(g, W_, [(12, 0), (15, 2), (16, 5), (16, 13), (15, 16), (12, 18)], 36, flute=(.5, 2, 3), base=True); g.use('Lamp', (.55, .03, .015), .25); [lathe(g, sub(Q, sg*8.8, 31, 40, ry=90*sg), [(7.5, 0), (7., 1.6), (4, 2.8), (.1, 3.2)], 20) for sg in (-1, 1)]
    p = Panel(g, sub(F, 0, -55), 142, 66, t=8, w0=-6, c=MOD); g.use('Paint', SOOT, .25); q = sub(p.F, -10, 21); g.use('Paint', BLK, .4); ring(g, q, rr(94, 18, 2, 3), rr(86, 11, 1.2, 3), 2.4, .5, 0); L = A.label(86, 11); g.use('Lamp', (.004, .008, .004), 1.3); L.text(0, 0, 'LO  30    30    02     10', 5.0, (120, 255, 110), FM); disc(g, q, rr(86.2, 11.2, 1, 3), .5, L.uvf); g.use('Instrument glass'); disc(g, q, rr(86.2, 11.2, 1, 3), 1.6)
    [p.lamp(48+9*i, 24, 8, 9, t, (.02, .06, .035), .6, 1.7) for i, t in enumerate(('NO\nGO', 'GO'))]; p.lamp(52.5, 12, 17, 8, 'DISP RDY', (.02, .06, .035), .6, 1.9)
    for u, t in ((-52, 'RWR'), (-34, 'JMR'), (-16, 'MWS'), (2, 'JETT')): p.tog(u, 0, 'ON', 'OFF', t, 1 if t != 'JETT' else -1, 12, sz=1.9)
    p.knob(28, -9, 7, 11, 30, ('OFF', '1', '2', '3', '4', 'BYP'), 'PRGM', -120, 48, sz=1.9); p.knob(56, -10, 7, 11, -30, ('OFF', 'STBY', 'MAN', 'SEMI', 'AUTO'), 'MODE', -110, 52, sz=1.9); [p.knob(u, -22, 4.2, 9, a, ()) for u, a in ((-52, 20), (-34, -70), (-16, 40), (2, 10))]; p.text(-25, -29, 'CMDS   01   02   CH   FL', 2.0)
    # right
    g = Geo('Right auxiliary console'); F = AUX(1); g.use('Paint', GREY, .6); prism(g, F, rr(146, 182, 3), 60, 1.2, -66); g.use('Paint', MOD, .55); prism(g, F, rr(142, 178, 3), 3, .8, -6)
    f = D['fuel_f']; dial(g, F, 32, 52, 70, 70, 29.5, 'fuel', [(f(24), .86, 3.4, .2), (f(28), .70, 3.4, .2, (.72, .40, .03))], 9, 7, BLK, 3.4, names=('fuel a', 'fuel b')); g.use('Live'); disc(g, sub(F, 32, 52, 7), rr(26, 8, .4, 1, 0, -17), -8.3, lambda q: live_uv('total', 26, 8)(q-(0, -17)))
    q = module(g, F, -40, 56, 62, 46, (rr(48, 24, 6, 7), None), 9, 10, BLK, None, 6, scr=4.6); g.use('Live'); a = np.linspace(-1, 1, 14); V = np.stack([np.stack([26*np.sin(a*1.2)/s_(68.7), np.full(14, y), -9+9*np.cos(a*1.2)-7], -1) for y in (-13., 13.)]); uv = np.stack([np.stack([a*28, np.full(14, y*.9)], -1) for y in (-13., 13.)]).reshape(-1, 2); grid(g, TF(q, V.reshape(-1, 3)).reshape(2, 14, 3), live_uv('compass', 60, 24)(uv)); g.use('Paint', (.8, .25, .03), .4); prism(g, sub(q, 0, 0, -4), rr(.8, 25, .2, 1), .5, .1); pane(g, q, 0, -.8, rr(48.2, 24.2, 6, 7))
    p = Panel(g, sub(F, -22, -30), 96, 106, t=6, w0=-4, c=MOD, screws=4.); cap = ('FLCS FAULT', 'ENGINE\nFAULT', 'AVIONICS\nFAULT', 'SEAT NOT\nARMED', 'ELEC SYS', 'SEC', 'EQUIP HOT', 'NWS FAIL', 'PROBE\nHEAT', 'FUEL/OIL\nHOT', 'RADAR ALT', 'ANTI SKID', 'CADC', 'INLET\nICING', 'IFF', 'HOOK', 'STORES\nCONFIG', 'OVERHEAT', 'NUCLEAR', 'OBOGS', 'ATF NOT\nENGAGED', 'EEC', '', 'CABIN\nPRESS', 'FWD FUEL\nLOW', 'BUC', '', '', 'AFT FUEL\nLOW', '', '', '')
    for i, t in enumerate(cap): on = False; p.lamp(-33+22*(i % 4), 41-11.4*(i//4), 20.4, 9.8, t, (.55, .28, .03) if on else (.020, .019, .017), 1.0 if on else .32, 2.1, LK if on else (150, 132, 92))
    p.text(0, -48, 'CAUTION LIGHTS', 2.4)
    for v, k in ((-3, 'hyda'), (-42, 'hydb')): dial(g, F, 49, v, 0, 0, 14.5, k, [(D[k+'_f'](3.05), .82, 2.4, .2)], 7, 7, BLK, 2.4, round_=True)

# ================================================================== side consoles
def col(g, At, sg, x, y, specs, w=84.):
    """stack DZUS panels from y towards the tail"""
    for h, fn in specs: p = Panel(g, frame((x, y-h/2000, .300), X, Y), w, h-1.2, At, 3., MOD if RNG.random() < .75 else DGR, 2., .7, screws=4.); fn(p); y -= h/1000
    return y
def consoles():
    for sg, nm in ((-1, 'Left'), (1, 'Right')):
        g = Geo(nm+' console structure'); g.use('Paint', GREY, .6); yy0, yy1 = 1.985, 2.872; F = frame((sg*.300, (yy0+yy1)/2, .300), X, Y); prism(g, F, rr(176, (yy1-yy0)*1000, 3), 40, 1.2, -42); g.use('Paint', GREY, .6)
        W = frame((sg*.2125, 0, 0), Y if sg < 0 else -Y, Z); f = 1 if sg < 0 else -1; prism(g, W, np.array([(1985, -215), (2874, -215), (2874, 262), (1985, 262)]) if f > 0 else np.array([(-2874, -215), (-1985, -215), (-1985, 262), (-2874, 262)]), 2.5, .6, -2.5)
        K_ = frame((sg*.322-.070, 0, 0), Y, Z); prism(g, K_, np.array([(2866, -215), (3024, -215), (3024, 334), (2866, 262)]), 140, 2, base=True); [prism(g, frame((sg*.250, 0, 0), Y if sg < 0 else -Y, Z), rr(12, 420, 2, 2, f*y, 40), 5, 1.5) for y in (2900, 2990)]
        for y in np.arange(2010, 2860, 55): screw(g, W, f*y, 254, 0, 2.2); screw(g, W, f*y, 120, 0, 1.6)
        for y in (2180, 2420, 2660): prism(g, sub(W, f*y, 20), rr(14, 420, 2), 6, 1.5)
        g.use('Rubber', SOOT, .55); tube(g, [(sg*.206, y, .235+.004*math.sin(y*19)) for y in np.linspace(2.0, 3.0, 40)], 4.5, 7); tube(g, [(sg*.207, y, .215+.005*math.sin(y*13+1)) for y in np.linspace(2.0, 3.0, 40)], 3.2, 7); g.use('Metal', STEEL, .4); [sweep(g, [(sg*.2125, y, .205), (sg*.2, y, .212), (sg*.2, y, .240), (sg*.2125, y, .248)], rsec(10, 1.2, .3), up=(0, 1, 0)) for y in np.arange(2.08, 3.0, .15)]
    # ---- left, inboard of the throttle
    g = Geo('Left console panels')
    def flt(p): p.text(0, 36, 'FLT CONTROL', 3.); p.tog(-38, 18, 'BACKUP', 'OFF', 'DIGITAL', -1); p.tog(-13, 18, 'EXTEND', 'NORM', 'ALT FLAPS', -1); p.tog(13, 18, 'ENABLE', 'DISABLE', 'TF FLYUP', 1); p.tog(38, 18, 'AUTO', 'LOCK', 'LE FLAPS', 1); p.tog(-30, -20, 'RESET', 'OFF', 'FLCS', 0); p.tog(-4, -20, 'BIT', 'OFF', '', -1); [p.key(18+12*i, -20, 9, 9, t, c, 2.6, 1.9, LEG, lamp=.6, round_=True) for i, (t, c) in enumerate((('FAIL', (.10, .02, .01)), ('RUN', (.02, .09, .04))))]; p.line([(-48, 0), (48, 0)], .4)
    def test(p): p.text(0, 36, 'TEST', 3.); p.key(-38, 16, 10, 10, '', KEYC, 4, round_=True); p.text(-38, 25, 'FIRE & OHEAT\nDETECT', 1.9); p.key(-12, 16, 10, 10, '', KEYC, 4, round_=True); p.text(-12, 25, 'MAL & IND\nLTS', 1.9); p.tog(14, 14, 'PROBE HEAT', 'TEST', '', 1, mid=''); p.tog(38, 14, 'EPU/GEN', 'TEST', '', -1); p.tog(38, -20, 'TEST', 'NORM', 'FLCS PWR', -1); [p.lamp(-40+15*i, -20, 11, 10, t, (.02, .08, .035), .7, 2.4) for i, t in enumerate('ABCD')]; p.text(-17, -31, 'FLCS PWR', 2.2)
    def trim(p): p.text(0, 36, 'MANUAL TRIM', 3.); p.knob(-30, 12, 9, 12, 0, ('L', '', 'R'), 'ROLL', -50, 50, sz=2.4); p.knob(30, 12, 9, 12, 8, ('L', '', 'R'), 'YAW', -50, 50, sz=2.4); p.tog(0, 14, 'DISC', 'NORM', 'TRIM/AP', -1); p.g.use('Rubber', SOOT, .45); lathe(p.g, sub(p.F, -11, -22, -14, ry=90), [(20, 0), (21, 1), (21, 8), (20, 9)], 44, flute=(.9, 0, 3), base=True); p.text(-24, -22, 'PITCH', 2.4); p.text(12, -14, 'NOSE DN', 2.1); p.text(12, -30, 'NOSE UP', 2.1)
    y = 2.866
    for h, fn in ((92, flt), (92, test), (88, trim)): p = Panel(g, frame((-.2665, y-h/2000, .300), X, Y), 104, h-1.2, B, 3., MOD, 2., .7, screws=4.); fn(p); y -= h/1000
    yb = y
    def ext(p): p.text(0, 52, 'EXT LIGHTING', 3.); p.knob(-22, 28, 7, 11, 0, ('OFF', '1', '2', '3', '4', 'A', 'B', 'C'), 'ANTI-COLLISION', -130, 37, sz=1.9); p.tog(18, 28, 'FLASH', 'STEADY', '', 1); p.tog(-26, -4, 'BRT', 'DIM', 'WING/TAIL', 1, mid=''); p.tog(-4, -4, 'BRT', 'DIM', 'FUSELAGE', 1); p.knob(24, -6, 6.5, 10, -20, ('OFF', '', 'BRT'), 'FORM', -110, 110, sz=1.9); p.knob(-20, -36, 7, 11, 50, ('OFF', 'NORM', 'ALL'), 'MASTER', -70, 70, sz=1.9); p.knob(22, -38, 6.5, 10, -80, ('OFF', '', 'BRT'), 'AERIAL REFUEL', -110, 110, sz=1.9)
    def epu(p): p.text(0, 24, 'EPU', 3.); p.guard(-22, 0, YEL, 'ON', 12, 22, 'OFF'); [p.lamp(4+15*i, 12, 13, 8, t, (.02, .08, .035), .5, 2.0) for i, t in enumerate(('HYDRA-\nZN', 'AIR', 'RUN'))]; p.tog(12, -9, 'NORM', '', '', 0)
    def elec(p): p.text(0, 36, 'ELEC', 3.); p.key(-26, 10, 11, 11, '', KEYC, 4, round_=True); p.text(-26, 20, 'CAUTION\nRESET', 2.); p.tog(20, 8, 'MAIN PWR', 'OFF', '', 1, 18, side='BATT'); [p.lamp(-30+15*(i % 4), -20-11*(i//4), 13, 8, t, (.02, .07, .035) if i < 4 else (.08, .045, .01), .45, 1.9) for i, t in enumerate(('FLCS\nPMG', 'MAIN\nGEN', 'STBY\nGEN', 'EPU\nGEN', 'ACFT\nBATT', 'TO\nFLCS', 'FLCS\nRLY', 'FAIL'))]
    def fuel(p): p.text(0, 32, 'FUEL', 3.); p.guard(-26, 4, RED, 'MASTER', 13, 24, 'OFF'); p.tog(-2, 4, 'ON', 'OFF', 'TANK INERT', -1); p.knob(24, 6, 7.5, 12, -40, ('OFF', 'NORM', 'AFT', 'FWD'), '', -100, 60, sz=2.); p.text(24, -9, 'ENG FEED', 2.2); p.tog(20, -24, 'OPEN', 'CLOSE', 'AIR REFUEL', -1, 13, sz=1.8)
    def ecm(p): p.text(0, 48, 'ECM', 3.); p.tog(-28, 28, 'OPR', 'OFF', '', 0); p.knob(2, 28, 6, 10, 20, ('OFF', '', 'BRT'), 'DIM', -110, 110, sz=1.9); p.tog(26, 28, 'XMIT 1', '3', '', 1); [p.key(-28+14*(i % 5), 2-15*(i//5), 11, 12, str(i+1) if i < 6 else ('FRM', 'SPL', 'BIT', 'RST')[i-6], KEYC, 3.2, 2.3) for i in range(10)]; [p.lamp(-28+14*i, -34, 11, 9, 'SAFT'[i], (.02, .07, .035), .6, 2.4) for i in range(4)]
    def avtr(p): p.text(0, 18, 'AVTR', 3.); p.tog(-22, -2, 'ON', 'OFF', '', -1, mid='AUTO'); p.knob(18, -2, 6.4, 10, 0, ('HMCS', 'HUD', 'MFD'), '', -60, 60, sz=2.)
    def jet(p): p.text(0, 32, 'ENG & JET START', 3.); p.tog(-26, 6, 'START 1', 'START 2', 'JFS', 0, 18); p.lamp(0, 14, 13, 8, 'RUN', (.02, .10, .04), .5, 2.4); p.guard(24, 4, (.05, .05, .05), 'AB RESET', 12, 22, 'ENG DATA'); p.tog(-26, -26, 'PRI', 'SEC', 'ENG CONT', 1, 13, sz=1.9); p.tog(4, -26, 'MAX PWR', 'OFF', '', -1, 13, sz=1.9)
    def aud1(p): p.text(0, 42, 'AUDIO 1', 3.); [p.knob(-26+26*i, 20, 7, 11, a, ('', '', ''), t, -110, 110, sz=2.) for i, (t, a) in enumerate((('COMM 1', 30), ('COMM 2', -20), ('SECURE', 70)))]; [p.knob(-26+26*i, -12, 6, 10, a, (), t, sz=2.) for i, (t, a) in enumerate((('MSL', 0), ('TF', 50), ('THREAT', -70)))]; p.tog(-24, -34, 'SQL', 'OFF', '', 1, 12, sz=1.9); p.tog(22, -34, 'GD', 'OFF', '', -1, 12, sz=1.9)
    def aud2(p): p.text(0, 30, 'AUDIO 2', 3.); p.knob(-24, 8, 7, 11, 30, (), 'INTERCOM', sz=2.); p.knob(2, 8, 7, 11, -30, (), 'TACAN', sz=2.); p.knob(27, 8, 7, 11, 80, (), 'ILS', sz=2.); p.tog(0, -20, 'HOT MIC', 'OFF', '', -1, 12, sz=1.9)
    def mpo(p): p.text(0, 17, 'MANUAL PITCH OVERRIDE', 2.4); p.tog(0, -4, 'OVRD', 'NORM', '', -1, 18)
    def uhf(p):
        p.text(0, 62, 'UHF  BACK UP', 3.); p.rect(8, 46, 58, 15, .5, LEG, (4, 5, 4)); L = A.label(52, 11); p.g.use('Lamp', (.004, .008, .004), 1.1); L.text(0, 0, '292.300', 8., (120, 255, 110), FMB); disc(p.g, sub(p.F, 8, 46), rr(52, 11, 1, 2), .4, L.uvf); p.lamp(-31, 46, 12, 12, 'CHAN\n10', (.02, .07, .035), .5, 2.3)
        for i in range(5): p.knob(-30+15*i, 24, 5.6, 9, RNG.uniform(-90, 90), ())
        p.text(0, 14, 'A - 3 - 2 - T      0 - 9      0 - 9      0 - 9      00 - 75', 1.8); p.knob(-24, -14, 9, 12, 20, ('OFF', 'MAIN', 'BOTH', 'ADF'), 'FUNCTION', -90, 60, sz=2.); p.knob(20, -14, 9, 12, -40, ('MNL', 'PRESET', 'GRD'), 'MODE', -60, 60, sz=2.); p.key(0, -42, 9, 9, '', KEYC, 4, round_=True); p.text(0, -50, 'TEST DISPLAY', 1.9); p.knob(-28, -44, 6, 10, 0, (), 'VOL', sz=2.); p.tog(28, -42, 'SQUELCH', 'OFF', '', 1, 12, sz=1.9)
    def gvalve(p): p.plug(-16, 4, 13); p.text(-16, -18, 'ANTI-G', 2.4); p.g.use('Rubber', SOOT, .5); lathe(p.g, sub(p.F, 20, 6), [(8, 0), (8, 10), (6, 12)], 20, flute=(.6, 0, 1)); p.text(20, -8, 'PRESS TO TEST', 2.)
    def blank(p): p.line([(-34, 0), (34, 0)], .2, (70, 72, 70))
    e1 = col(g, B, -1, -.3435, yb, ((82, fuel), (120, ext), (62, epu), (88, elec), (50, avtr), (110, ecm), (84, gvalve))); e2 = col(g, B, -1, -.2575, yb, ((82, jet), (100, aud1), (74, aud2), (48, mpo), (140, uhf), (70, gvalve), (80, blank))); print('left console ends', round(e1, 3), round(e2, 3))
    # throttle quadrant
    g = Geo('Throttle quadrant'); F = frame((-.3545, 2.725, .300), X, Y); p = Panel(g, F, 64, 278, B, t=13, c=DGR, r=4, b=1.8, screws=5); g.use('Rubber', (.012, .012, .012), .6); prism(g, sub(p.F, 6, 0), rr(15, 238, 6, 4), .6, .2); p.line([(-6, 118), (-6, -118)], .4)
    for v, t in ((-108, 'OFF'), (-78, 'IDLE'), (-20, ''), (38, 'MIL'), (52, ''), (112, 'MAX AB')): p.line([(-9, v), (-3, v)], .7); p.text(-19, v, t, 2.9)
    p.text(-25, 0, 'THROTTLE', 3., rz=90); p.g.use('Paint', BLK, .5); p.text(23, -122, 'FRICTION', 2.2); lathe(g, sub(p.F, 23, -108), [(6, 0), (6, 9), (5, 10)], 20, flute=(.5, 0, 1))
    # ---- right console
    g = Geo('Right console panels')
    def sens(p): p.text(0, 28, 'SNSR PWR', 3.); [p.tog(-30+20*i, 2, t, 'OFF', '', 1, sz=1.9) for i, t in enumerate(('LEFT HDPT', 'RIGHT HDPT', 'FCR', 'RDR ALT'))]
    def hud(p): p.text(0, 36, 'HUD', 3.); [p.tog(-30+20*(i % 4), 14-34*(i//4), a, b, '', RNG.integers(-1, 2), 13, sz=1.7) for i, (a, b) in enumerate((('VV/VAH', 'OFF'), ('ATT/FPM', 'OFF'), ('DED', 'OFF'), ('DEPR RET', 'OFF'), ('CAS', 'GND SPD'), ('RADAR', 'AUTO'), ('DAY', 'NIGHT'), ('TEST', 'OFF')))]
    def light(p): p.text(0, 46, 'INTERIOR LIGHTING', 3.); [p.knob(-26+26*(i % 3), 24-34*(i//3), 6.6, 10, a, ('OFF', '', 'BRT'), t, -120, 120, sz=1.8) for i, (t, a) in enumerate((('PRI CONSOLES', 20), ('PRI INST PNL', 50), ('DED', 80), ('FLOOD CONSOLES', -80), ('FLOOD INST', -100), ('MAL & IND', 0)))]; p.tog(0, -38, 'BRT', 'DIM', '', 1, 12)
    def air(p): p.text(0, 24, 'AIR COND', 3.); p.knob(-20, 0, 8.4, 12, 10, ('MAN', 'COLD', '', 'AUTO', '', 'HOT'), 'TEMP', -130, 48, sz=1.9); p.knob(22, 0, 8, 12, -30, ('OFF', 'NORM', 'DUMP', 'RAM'), 'AIR SOURCE', -90, 60, sz=1.9)
    def oxy(p):
        p.text(0, 58, 'OXYGEN REGULATOR', 3.); d_ = dial(p.g, p.F, 18, 30, 0, 0, 15, 'lox', [(D['lox_f'](3.4), .82, 2.6, .2)], 6, 5, BLK, 2.4, round_=True); p.text(18, 11, 'SUPPLY', 2.); p.g.use('Paint', SOOT, .3); box(p.g, p.F, -20, 32, 16, 8, 2, 0, .5, 1); p.g.use('Paint', WHT, .5); box(p.g, p.F, -20, 32, 11, 3.4, 2.3, 0, .2, .6); p.text(-20, 41, 'FLOW', 2.2)
        for u, t, a, b, c in ((-24, 'EMER', 'NORM', 'TEST', RED), (0, '100%', 'NORM', 'OXYGEN', WHT), (24, 'ON', 'OFF', 'SUPPLY', (.05, .30, .10))): p.g.use('Metal', STEEL, .35); lathe(p.g, sub(p.F, u, -18, 0, rx=-20), [(2, 0), (2, 14)], 8); p.g.use('Paint', c, .4); prism(p.g, sub(p.F, u, -13, 12, rx=-20), rr(8, 13, 2, 2), 3.5, .9, base=True); p.text(u, 0, t, 2.2); p.text(u, -36, a, 2.2); p.text(u, -44, b, 2.)
    def avp(p): p.text(0, 52, 'AVIONICS POWER', 3.); [p.tog(-30+20*(i % 4), 26, t, 'OFF', '', 1, 14, sz=1.8) for i, t in enumerate(('MMC', 'ST STA', 'MFD', 'UFC'))]; [p.tog(-30+20*i, -8, t, 'OFF', '', 1, 14, sz=1.8) for i, t in enumerate(('GPS', 'MIDS', 'DL', 'MAP'))]; p.knob(0, -36, 8.6, 12, 60, ('OFF', 'STOR HDG', 'NORM', 'NAV', 'CAL'), 'INS', -110, 55, sz=1.9)
    def anti(p): p.text(-12, 17, 'ENG ANTI ICE', 2.5); p.tog(-18, -5, 'ON', 'OFF', '', 0, side='AUTO'); p.tog(20, -5, 'UPPER', 'LOWER', 'ANT SEL', 0)
    def ky(p): p.text(0, 30, 'KY-58', 3.); p.knob(-22, 6, 8, 12, 10, ('1', '2', '3', '4', '5', '6'), 'FILL', -100, 40, sz=2.); p.knob(18, 6, 8, 12, -50, ('P', 'C', 'LD', 'RV'), 'MODE', -80, 50, sz=2.); p.tog(0, -24, 'OP', 'OFF', '', 1, 12)
    def zer(p): p.text(0, 24, 'ZEROIZE', 3.); p.guard(-20, -2, RED, 'OFP', 12, 22, 'DATA'); p.guard(20, -2, (.05, .05, .05), 'INHIBIT', 12, 22, 'VOICE MSG')
    def nuc(p): p.text(0, 24, 'PLAIN / CIPHER', 2.5); p.tog(-20, 0, 'CRAD 1', 'CRAD 2', '', 0); p.guard(18, -2, YEL, 'CONSENT', 12, 22, 'OFF')
    y = 2.868; p = Panel(g, frame((.2990, 2.7915, .300), X, Y), 170, 150, B, 5., DGR, 4, 1.2, screws=6); p.line([(-78, 60), (-78, -60), (78, -60)], .3, (80, 82, 80)); p.text(-62, 66, 'STICK CONTROL', 2.4); p.tog(-66, 40, 'BOTH', 'FWD', '', 1, 13); p.tog(66, 46, 'ON', 'OFF', 'VMS', 1, 13)
    y = 2.713; y0 = 2.510; e1 = col(g, B, 1, .3435, y, ((60, sens),)); e1 = col(g, B, 1, .3435, y0, ((88, hud), (104, light), (62, air), (62, nuc), (128, oxy), (60, blank))); e2 = col(g, B, 1, .2575, y0, ((62, zer), (124, avp), (48, anti), (78, ky), (70, gvalve), (120, blank))); print('right console ends', round(e1, 3), round(e2, 3))
    p = Panel(g, frame((.2575, 2.6830, .300), X, Y), 84, 58.8, B, 3., MOD, 2., .7, screws=4.); zer(p)
    # wrist and arm rest
    g = Geo('Arm rest'); g.use('Paint', BLK, .5); [prism(g, frame((.300+q, 2.585, .300), X, Y), rr(12, 60, 3, 3), 34, 1.5) for q in (-.045, .045)]; F = frame((.300, 2.583, .334), X, (0, 1, .10)); prism(g, F, rr(98, 132, 10, 4), 6, 1.5, base=True); g.use('Cloth', (.030, .031, .031)); cushion(g, sub(F, 0, 0, 22), 94, 128, 17, lambda u, v: -4*np.exp(-(u/.5)**2)-1.2*np.exp(-((np.abs(u)-.93)/.03)**2), 26, 26)
def cushion(g, F, w, h, t, hf=None, nu=30, nv=30, p=7., lap=0.):
    u = np.linspace(-1, 1, nu); v = np.linspace(-1, 1, nv); u, v = np.sign(u)*(1-(1-abs(u))**1.7), np.sign(v)*(1-(1-abs(v))**1.7); U, V = np.meshgrid(u, v); e = np.clip(1-np.abs(U)**p, 0, 1)**.42*np.clip(1-np.abs(V)**p, 0, 1)**.42; W = -t+t*e+(hf(U, V)*e if hf is not None else 0); n = TF(F, np.stack([U*w/2, V*h/2, W], -1).reshape(-1, 3)).reshape(nv, nu, 3); grid(g, n)

# ================================================================== throttle and side stick
def sup(hx, hz, ex, n=28): a = np.linspace(0, TAU, n, endpoint=False); c, s = np.cos(a), np.sin(a); return hx*np.sign(c)*np.abs(c)**(2/ex), hz*np.sign(s)*np.abs(s)**(2/ex)
def tab(rows, n): r = np.array(rows, float); t = np.linspace(0, len(r)-1, n); return PC(np.arange(len(r)), r)(t)
def hat(g, F, r=5.5, c=(.030, .031, .032), h=6., n=4):
    g.use('Rubber', SOOT, .5); lathe(g, F, [(r*1.25, -1), (r*1.25, .8), (r*.9, 1.4)], 20); g.use('Rubber', c, .4); a = np.linspace(0, TAU, 32, endpoint=False); R = r*(1-.20*np.abs(np.cos(a*n/2+math.pi/2))**3); o = np.c_[R*np.cos(a), R*np.sin(a)]; prism(g, F, o, h, 1., 1.); g.use('Rubber', tuple(q*.6 for q in c), .5); lathe(g, sub(F, 0, 0, h+1), [(r*.45, -.05), (r*.40, .5), (.05, .15)], 12)
def _sdf():
    import sys as _s; _s.path.append(ROOT_+'/assets/pilot'); import sdf; return sdf
def solid(g, f, lo, hi, R, C, h=.0010, n=16000):
    """mesh of a distance field given in the grip's own axes (metres), placed at C"""
    S = _sdf(); v, F = S.surf(f, lo, hi, h); v, F = S.decimate(v, F, n); g.add(v@np.asarray(R).T+C, F)
def poly2(P, y, z):
    """signed distance to a polygon in the y-z plane"""
    P = np.asarray(P, float)*mm; d = np.full(len(y), 1e9); s = np.zeros(len(y), bool); q = np.stack([y, z], 1).astype(float)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b-a; w = q-a; t = np.clip(w@e/(e@e), 0, 1); d = np.minimum(d, ((w-t[:, None]*e)**2).sum(1)); c = ((a[1] <= q[:, 1]) & (b[1] > q[:, 1])) | ((b[1] <= q[:, 1]) & (a[1] > q[:, 1])); x = a[0]+(q[:, 1]-a[1])/np.where(abs(e[1]) < 1e-12, 1e-12, e[1])*e[0]; s ^= c & (q[:, 0] < x)
    return np.sqrt(d)*np.where(s, -1, 1)
def sfr(R, C, o, right, up): R = np.asarray(R); return frame(np.asarray(C)+R@(np.asarray(o, float)*mm), R@np.asarray(right, float), R@np.asarray(up, float))
STK = (np.array((.295, 2.800, .395)), 6.); THR = (np.array((-.295, 2.760, .400)), 10., 55.)
def stick():
    """side stick grip after the flight manual drawing: slim column on a round flange, head leaning forward, four switches on the sloping back face"""
    S = _sdf(); C, l = STK; a = math.radians(l); R = np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]]); GR = (.058, .062, .066)
    HEAD = [(-14, 38), (22, 91), (30, 96.5), (41, 96), (69, 63), (71, 56), (66, 50.5), (56, 49), (30, 47.5), (16, 38)]
    def f(p):
        x, y, z = p[:, 0].astype(float), p[:, 1].astype(float), p[:, 2].astype(float); hw = (28.5-7.5*S.ss(25*mm, 70*mm, y))*mm; r = 6.5*mm; w1 = poly2(HEAD, y, z)+r; w2 = np.abs(x+6*mm)-hw+r; hd = np.hypot(np.maximum(w1, 0), np.maximum(w2, 0))+np.minimum(np.maximum(w1, w2), 0)-r
        hx = (17.5+1.8*np.exp(-((z+.050)/.013)**2))*mm; hy = (21.5+2.5*np.exp(-((z+.050)/.013)**2))*mm; yc = -1.5*mm+.05*np.minimum(z, 0); co = (((np.abs(x)/hx)**2.9+(np.abs(y-yc)/hy)**2.9)**(1/2.9)-1)*.0185; co = S.smax(co, np.maximum(z-.056, -.0585-z), .003); d = S.smin(hd, co, .013)
        d = S.smin(d, S.cone(p, (-.012, -.009, -.006), (-.0245, -.0095, .0185), .0062, .0078), .005); return d.astype(np.float32)
    g = Geo('Side stick', pivot=frame((.295, 2.796, .310), X, Y)); g.use('Paint', GR, .44); solid(g, f, (-.045, -.032, -.064), (.035, .080, .102), R, C, .0010, 18000)
    # flange, collar, neck and the ring on the console
    b = np.array((.295, 2.7935, .3005)); g.use('Paint', GR, .42); lathe(g, frame(b+(0, .001, .0335), X, Y), [(24, 0), (38.5, 0), (40, 1.2), (40, 4.2), (38.6, 5.6), (17, 5.8)], 48, wear=(0, 0, 1, 1, 0, 0), cap=False); lathe(g, frame(b+(0, 0, .0225), X, Y), [(25, 0), (27.5, 1.2), (27.5, 11.5)], 40, cap=False)
    g.use('Metal', (.36, .37, .37), .34); lathe(g, frame(b, X, Y), [(21.5, 3), (21.5, 9), (20.6, 9.6), (20.6, 11.4), (21.5, 12), (21.5, 23)], 40, cap=False); g.use('Paint', DGR, .5); lathe(g, frame(b, X, Y), [(36, 0), (36, 3), (34.6, 4.4), (24, 4.8), (22, 6.2)], 44, wear=(0, 1, 1, 0, 0), cap=False)
    for k in range(6): lathe(g, sub(frame(b, X, Y), 30*math.cos(k*TAU/6+.3), 30*math.sin(k*TAU/6+.3), 4.6), [(2.6, -.4), (2.6, .7), (1.6, 1.3)], 10)
    # switches on the back face
    up = np.array((0, 36, 53.))/math.hypot(36, 53); F0 = lambda u, z, w=0.: sub(sfr(R, C, (0, -14+36*(z-38)/53., z), (1, 0, 0), up), u, 0, w)
    q = F0(8.5, 84, -.4); g.use('Rubber', SOOT, .5); lathe(g, q, [(12.4, -1), (12.4, 1.2), (11.4, 2)], 32); g.use('Rubber', (.50, .50, .47), .42); lathe(g, q, [(9.8, 1.6), (10.4, 3.4), (10., 5.0), (8.6, 5.4), (8.4, 6.6), (6.8, 7.), (6.6, 8.2), (4.9, 8.6), (4.7, 9.6), (2.8, 9.9), (.1, 9.6)], 32)            # trim: stepped cone
    q = F0(-22, 84.5, -.4); g.use('Paint', GR, .42); lathe(g, q, [(9.4, -1), (9.2, 2.4), (7.8, 3.6), (6.6, 3.6)], 28); g.use('Paint', (.50, .018, .012), .34); lathe(g, q, [(6.0, 1), (6.0, 6.6), (5.2, 7.7), (2.6, 8.2), (.1, 8.3)], 24)            # weapon release
    q = F0(-21.5, 62, -.4); g.use('Rubber', SOOT, .48); lathe(g, q, [(10.6, -1), (10.6, 1.4), (9.6, 2.2)], 30); g.use('Rubber', (.050, .052, .054), .42); prism(g, sub(q, 0, 0, 1.6, rz=20), rr(13.5, 13.5, 3.2, 4), 4.6, 1.2, base=False); [prism(g, sub(q, 0, 0, 6.0, rz=20), rr(12, 1.5, .6, 2, 0, v), .9, .3) for v in (-4.4, -2.2, 0, 2.2, 4.4)]            # target management
    q = F0(8.5, 60, -.4); g.use('Rubber', SOOT, .48); lathe(g, q, [(10.2, -1), (10.2, 1.4), (9.2, 2.2)], 30); g.use('Rubber', (.050, .052, .054), .42); lathe(g, q, [(7.6, 1.6), (7.8, 3.6), (6.8, 4.2), (.1, 3.6)], 28); [prism(g, sub(q, 5.6*math.cos(t), 5.6*math.sin(t), 3.4, rz=math.degrees(t)), rr(3.2, 5., .9, 2), 2.6, .6) for t in np.arange(4)*TAU/4]            # display management
    # countermeasures switch on the inboard side, missile step button on the outboard side, trigger, paddle, pinky switch
    ax = nrm(np.array((-12.5, -.5, 24.5))); s = sfr(R, C, np.array((-24.5, -9.5, 18.5))+ax*6.2, np.cross((0, 1., 0), ax), (0, 1, 0)); g.use('Rubber', SOOT, .5); lathe(g, s, [(7.4, -2), (7.4, 1.2), (6.6, 1.9)], 24); g.use('Rubber', (.46, .46, .43), .42); prism(g, sub(s, 0, 0, 1.4), rr(10, 6, 2, 3), 4.6, 1.); prism(g, sub(s, 0, 0, 1.4), rr(5.2, 10.5, 2, 3), 3.6, .9)
    g.use('Paint', GR, .42); s = sfr(R, C, (20.5, 27, 80), (0, 1, 0), (0, 0, 1)); lathe(g, s, [(7.6, -2), (7.4, 1.6), (6.4, 2.4)], 24); g.use('Rubber', SOOT, .45); lathe(g, s, [(5, 1), (5, 5.4), (4, 6.2), (.1, 6.3)], 20)
    L = lambda P: [C+R@(np.array(p, float)*mm) for p in P]; g.use('Metal', (.20, .20, .20), .38); sweep(g, spl(L([(-2, 25.5, 47), (-2, 29.5, 41), (-2, 28.5, 33), (-2, 23, 26.5), (-2, 18, 24)]), 18), rsec(11.5, 4, 1.4, 2), up=(0, 1, .1))
    g.use('Paint', GR, .45); sweep(g, spl(L([(0, 34, -57), (0, 47, -57), (0, 51.5, -49), (0, 53, -34), (0, 57, -17)]), 16), rsec(20, 3.2, 1.2, 2), up=(0, 1, .1)); g.use('Metal', (.40, .40, .39), .36); s = sfr(R, C, (-12, 47.5, -54), (0, 1, 0), (0, 0, 1)); s = sub(s, 0, 0, 0); lathe(g, s, [(3.2, -1), (3.2, 25), (2.4, 25.6)], 14)
def throttle():
    """throttle grip after the flight manual drawing: mount on the outboard side, handle rising inboard, horn with the switches"""
    S = _sdf(); C, l, th = THR; a = math.radians(l); t = math.radians(th); Ry = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]); R = Ry@np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]]); GR = (.030, .031, .033)      # own axes: z along the handle (inboard and up), y forward, x inboard-down
    HB = np.array((-5., -2., 61.))*mm; T = np.array((-.0535, -.004, -.0215))
    def f(p):
        d = S.cone(p, (0, 0, -.046), (0, 0, .046), .0215, .0205); w = p@R.T.astype(np.float32); d = S.smin(d, S.rbox(w, T+[.0040, 0, 0], (.0115, .0215, .0300), .0085), .014)
        d = S.smin(d, S.rbox(p, HB, (.0245, .0190, .0150), .0095), .011); d = S.smin(d, S.ell(p, (-.004, -.003, .070), (.0190, .0155, .0100)), .008); return S.smax(d, np.float32(T[0])-w[:, 0], .0012).astype(np.float32)
    g = Geo('Throttle grip'); g.use('Rubber', GR, .46); solid(g, f, (-.050, -.034, -.078), (.050, .034, .088), R, C, .0010, 18000)
    W = lambda *p: C+np.array(p, float)*mm
    # mount: clamp plate and tube, ear with a hole, lever down into the quadrant slot
    m = frame(C+T, -Y, Z); g.use('Paint', DGR, .45); prism(g, sub(m, 0, 0, -.5), rr(38, 56, 8, 5), 4.5, 1., base=True); g.use('Metal', (.33, .33, .32), .36); lathe(g, sub(m, 0, -2, 3), [(15, 0), (15, 5.5), (13.6, 6.2)], 32); g.use('Paint', DGR, .5); lx = C[0]+T[0]-.0125; sweep(g, spl([(lx+.0035, C[1]-.0165, .3085), (lx+.003, C[1]-.013, .338), (lx+.001, C[1]-.004, C[2]-.030), (lx, C[1]-.002, C[2]-.004)], 18), rsec(30, 7, 2, 2), up=(-1, 0, 0)); prism(g, frame((lx+.0035, C[1]-.016, .3135), X, Y), rr(15, 40, 4, 3), 6, 2)
    prism(g, sub(m, 9, 30, 0), rr(13, 17, 5, 5), 4, 1., base=True); g.use('Rubber', SOOT, .6); lathe(g, sub(m, 9, 33, 4), [(2.6, -.3), (2.6, .2), (.1, .1)], 14); g.use('Metal', (.30, .30, .29), .4); [screw(g, sub(m, 0, 0, 4), u, v, .1, 2.) for u, v in ((-13, -21), (13, -21), (-13, 21))]
    # switches (o in the grip's own axes, mm)
    L = lambda o, right, up: sfr(R, C, o, right, up)
    s = L((-27.0, -3, 58), (0, 1, 0), (0, 0, 1)); s = L((-28.5, -3, 57), (0, -1, 0), (0, 0, 1)); g.use('Rubber', SOOT, .5); lathe(g, s, [(9.6, -4), (9.6, 1.4), (8.4, 2.2)], 28); g.use('Rubber', (.055, .056, .058), .42); prism(g, sub(s, 0, 0, 1.6, rz=45), rr(9.5, 9.5, 1.2, 2), 8.5, 1.4)                                      # communications: small cube on a round base, on top
    ax = nrm(np.array((-.62, -.10, .78))); u = nrm(np.cross((0, 1., 0), ax)); s = L(np.array((-19, -3, 73.))+ax*1.0, u, np.cross(ax, u)); g.use('Rubber', GR, .46); lathe(g, s, [(11.2, -7), (10.8, 1.0), (9.8, 1.8)], 30); g.use('Rubber', (.020, .020, .021), .42); lathe(g, s, [(8.6, 1.5), (8.6, 11), (7.4, 12.2), (.1, 12.3)], 36, flute=(.7, 0, 1))                                     # manual range knob
    s = L((1.0, 6, 74.), (0, 0, 1), (1, 0, 0)); s = L((1.0, 4, 72.5), (0, 0, 1), (1, 0, 0)); g.use('Rubber', (.020, .020, .021), .45); lathe(g, sub(s, 0, 0, -4), [(10.4, 0), (10.8, .6), (10.8, 7.4), (10.4, 8)], 40, flute=(.6, 0, 1))                                                                      # antenna elevation wheel
    s = L((9, -18.6, 65), (1, 0, 0), (0, 0, 1)); g.use('Paint', (.040, .041, .043), .4); prism(g, s, rr(12, 17, 3, 3), 2, .6, base=True); g.use('Rubber', (.055, .056, .058), .42); prism(g, sub(s, 0, 2, 1.6), rr(8, 7, 1.5, 2), 4.6, 1.); [prism(g, sub(s, 0, 2+q, 5.8), rr(7, .9, .3, 1), .7, .2) for q in (-2, 0, 2)]                # dogfight switch
    s = L((17.5, -7, 58), (0, 1, 0), (0, 0, 1)); s = L((18.6, -8, 57), (0, 1, 0), (0, 0, 1)); g.use('Rubber', SOOT, .5); lathe(g, s, [(10., -4), (10., 1.6), (9., 2.4)], 30); g.use('Rubber', (.045, .046, .048), .4); lathe(g, s, [(7.4, 1.6), (7.6, 4.0), (6.4, 5.), (.1, 4.4)], 28)                                             # cursor control under the thumb
    g.use('Paint', WHT, .5); [prism(g, L((o, -20.9, z), (.819, 0, -.574), (-.574, 0, -.819)), rr(w_, .5, .2, 1), .15, .05) for o, z, w_ in ()]
def rail(sg, y): w_, z_ = [float(q) for q in CAN(y)[:2]]; return np.array((sg*(w_-.050), y, z_))
def mtu():
    """magnetic transmitter of the helmet sight: small cube with cut corners on a curved arm on the left canopy frame, just behind the pilot's shoulder; cable loops down to an in-line plug on the frame"""
    g = Geo('Magnetic transmitter'); B0 = rail(-1, 2.360)+np.array((-.002, 0, .004)); MG = (.082, .080, .076); g.use('Paint', MG, .46)
    H = np.array([(0, 46, 8.5, 0, 0, 2.6), (10, 44, 9, 0, 1, 2.6), (26, 37, 10.5, 1.5, 0, 2.5), (44, 27, 12, 3.5, -3, 2.4), (62, 19.5, 12.5, 6., -5, 2.4), (80, 15.5, 12, 9., -6, 2.5), (98, 14, 11.5, 13, -6, 2.8), (112, 14, 11.5, 17, -6, 3.2)]); T = PC(np.arange(len(H)), H)(np.linspace(0, len(H)-1, 40)); rings = []
    for h, hy, hx, cx, cy, ex in T: a, b = sup(hx, hy, ex, 30); rings.append(np.c_[B0[0]+(cx+a)*mm, B0[1]+(cy+b)*mm, np.full(30, B0[2]+(h-6)*mm)])
    loftr(g, rings); F = frame(B0+np.array((.024, -.006, .124)), (1, 0, .06), (0, 1, 0)); o = np.array([(-24, -15), (-18, -21), (18, -21), (24, -15), (24, 13), (15, 21), (-15, 21), (-24, 13)], float); prism(g, F, o, 38, 3., -19, base=True, wear=1.); prism(g, sub(F, 0, 0, -20), o*.90, 40, 5., 0, base=True, wear=1.)
    g.use('Paint', tuple(c*.80 for c in MG), .5); prism(g, sub(F, 0, 20.2, 0, rx=-90), rr(26, 25, 3, 3), 1.6, .6, base=True); g.use('Metal', (.42, .42, .40), .36); [lathe(g, sub(F, x, 21.4, z, rx=-90), [(3.4, 0), (3.4, 1.6), (2.2, 2.2)], 6) for x, z in ((-8, 7), (8, -7))]
    # foot plate with its bolts on the frame
    g.use('Paint', MG, .5); prism(g, frame(B0+np.array((-.008, 0, -.010)), Y, Z), rr(104, 26, 10, 5), 5, 1.4, base=True, wear=.7); g.use('Metal', (.42, .42, .40), .36); [lathe(g, sub(frame(B0+np.array((-.008, 0, -.010)), Y, Z), u, 0, 5), [(5., 0), (5., 2.6), (3.2, 3.4)], 6) for u in (-43, 43)]
    # cable: out of the back of the cube, down in a loop, in-line plug lying on the frame, on towards the seat
    e = at(F, 12, -21, 2); r_ = lambda y, h, dx=0.: rail(-1, y)+np.array((.004+dx, 0, h)); P = [e, e+np.array((.004, -.020, .004)), e+np.array((.010, -.040, -.016)), e+np.array((.008, -.046, -.060)), r_(2.255, .034, .006), r_(2.232, .020), r_(2.205, .017)]; g.use('Rubber', (.014, .014, .015), .42); tube(g, spl(P, 60), 3.6, 12)
    ax = nrm(r_(2.05, .018)-r_(2.205, .017)); K = lambda d: frame(r_(2.205, .017)+ax*d, np.cross((0, 0, 1.), ax), np.cross(ax, np.cross((0, 0, 1.), ax))); g.use('Metal', (.40, .40, .38), .36); lathe(g, K(-.004), [(4.4, 0), (5.2, 1), (5.2, 8), (4.4, 9)], 18); g.use('Rubber', (.013, .013, .014), .5); lathe(g, K(.004), [(5, 0), (9.6, 5), (10.6, 9), (10.6, 62), (9.4, 68), (5.6, 72)], 28)
    g.use('Rubber', (.20, .20, .19), .6); lathe(g, K(.074), [(5.4, 0), (5.4, 22)], 16); g.use('Metal', (.46, .455, .43), .34); lathe(g, K(.096), [(6, 0), (9.4, 1.5), (9.4, 9), (10.6, 10), (10.6, 22), (9.2, 23), (9.2, 30), (6, 31)], 24, flute=(.3, 3, 4)); q = r_(2.205, .017)+ax*.126; g.use('Rubber', (.016, .016, .017), .55); tube(g, spl([q, q+ax*.025, r_(1.98, .012, .004), r_(1.84, .008, .010), r_(1.70, .000, .016)], 30), 5., 10); g.use('Metal', (.40, .40, .38), .4); [box(g, frame(r_(y, .004), X, Y), 0, 0, 17, 11, 10, 0, 1.4, 2) for y in (2.17, 1.95, 1.80)]
def handles():
    """body handles ('towel racks') on the canopy frame, and the utility light clipped on the right one"""
    g = Geo('Canopy handles')
    for sg, y0, y1 in ((-1, 2.600, 2.945), (1, 2.575, 2.945)):
        p = lambda y, i, h: rail(sg, y)+np.array((-sg*(.012+i), 0, h)); g.use('Paint', (.040, .041, .046), .42); c = [p(y0, 0, -.012), p(y0+.002, .022, -.010), p(y0+.018, .036, -.008), p(y0+.060, .040, -.006), p((y0+y1)/2, .041, -.005), p(y1-.060, .040, -.006), p(y1-.018, .036, -.008), p(y1-.002, .022, -.010), p(y1, 0, -.012)]; tube(g, spl(c, 90), 10.2, 18)
        for y in (y0, y1): F = frame(p(y, 0, -.012), Y, Z); F = frame(p(y, -.002, -.012), Y*(-sg), Z); prism(g, F, rr(46, 27, 6, 4), 6.5, 1.6, base=True, wear=.8); lathe(g, sub(F, 0, 0, 5), [(13.6, 0), (12.6, 5), (10.6, 8)], 28); [screw(g, F, u, 0, 6.5, 2.8) for u in (-17.5, 17.5)]
    # utility light: black cylinder with a lens, held by a sliding clamp on the right handle, coiled cord down to the console
    g = Geo('Utility light'); y = 2.735; H = rail(1, y)+np.array((-.0525, 0, -.0055)); ax = nrm(np.array((-.34, 1., -.30))); C = H+np.array((-.010, .002, .0335)); F = frame(C, np.cross((0, 0, 1.), ax), np.cross(ax, np.cross((0, 0, 1.), ax)))
    g.use('Rubber', (.013, .014, .017), .34); lathe(g, F, [(16.2, -20), (17., -18), (17., 30), (17.6, 31), (17.6, 43), (16.8, 45), (15.2, 45), (14.8, 41)], 48, cap=False, flute=(.35, 4, 5)); lathe(g, F, [(17.2, -44), (18.2, -42), (18.2, -27), (17.2, -26)], 40, flute=(.35, 1, 3)); lathe(g, F, [(0.1, -44.2), (17.2, -44)], 40); g.use('Metal', (.46, .46, .45), .16); lathe(g, F, [(.1, 22), (6, 24), (11, 30), (14.6, 41)], 40, cap=False); g.use('Paint', (.62, .60, .50), .2); lathe(g, F, [(3.2, 23), (3.4, 29), (2.2, 32), (.1, 33)], 18); g.use('HUD lens'); lathe(g, F, [(14.9, 42.2), (10, 43.4), (5, 44.1), (.1, 44.4)], 40, cap=False)
    g.use('Rubber', (.014, .014, .015), .5); lathe(g, F, [(17.4, -25), (21., -24), (21.4, -22.5), (21.4, -13), (20.8, -11.5), (17.4, -11)], 48); B_ = frame(H, X, Y); g.use('Paint', (.030, .031, .033), .45); box(g, frame(H+np.array((-.002, 0, .003)), X, Y), 0, 0, 27, 20, 27, -14, 2.4, 3); g.use('Metal', (.40, .40, .38), .36); lathe(g, sub(frame(H+np.array((-.016, 0, -.004)), Y, Z), 0, 0, 0, ry=180), [(6.4, 0), (6.4, 8), (5.6, 9.4), (.1, 9.6)], 22, flute=(.5, 0, 2))
    e = at(F, 0, 0, -44); q0 = e+np.array((.006, -.018, -.004)); q1 = np.array((.372, 2.640, .420)); n = 260; t = np.linspace(0, 1, n); ax2 = nrm(q1-q0); u_ = nrm(np.cross(ax2, (1., 0, 0))); v_ = np.cross(ax2, u_); k = np.minimum(np.minimum(t, 1-t)/.05, 1); a = TAU*15*t; cl = q0+(q1-q0)*t[:, None]+np.array((-1., 0, 0))*(np.sin(np.pi*t)*.004)[:, None]; g.use('Rubber', (.015, .015, .016), .45); tube(g, np.r_[[e, e+(q0-e)*.6], cl+(u_*np.cos(a)[:, None]+v_*np.sin(a)[:, None])*(.0055*k)[:, None]], 1.7, 8)
def grips(): stick(); throttle(); mtu(); handles()

# ================================================================== tub, sills, pedals
def tub():
    g = Geo('Cockpit tub'); g.use('Paint', GREY, .62); ys = np.linspace(1.33, 3.925, 60); zf = -.228
    for sg in (-1, 1):
        w, zs = CAN(ys)[:, 0]-.036, CAN(ys)[:, 1]-.012; xl = np.minimum(.400, .400-.0*ys); x1 = np.where(ys > 3.05, np.interp(ys, [3.05, 3.92], [.400, .30]), .400); rows = [np.c_[sg*x1*k, ys, z] for k, z in ((1., np.full(60, zf)), (1., np.full(60, .16)), (1., zs-.09), (.0+1., zs-.05))]; rows[2][:, 0] = sg*np.minimum(x1, np.maximum(w+.03, .0)); rows[3][:, 0] = sg*np.minimum(x1, w+.012); rows.append(np.c_[sg*np.minimum(w, x1), ys, zs]); grid(g, np.array(rows), flip=sg > 0, smooth=False)
        g.use('Paint', GREY, .55)
        for y in np.arange(1.44, 3.9, .15):                                                        # frames
            i = np.array([[np.interp(y, ys, r[:, k]) for k in (0, 1, 2)] for r in rows[1:]]); i[:, 0] -= sg*.006; sweep(g, i, rsec(22, 9, 1.5, 1), up=(sg, 0, 0))
        for z in (.36, .43):
            P = np.array([(sg*(min(np.interp(y, ys, x1), CAN(y)[0]-.004 if z > .40 else 9)-.012), y, z) for y in np.linspace(1.4, 3.55, 40)]); g.use('Rubber', SOOT, .5); tube(g, P+[0, 0, .010], 3.6, 7); tube(g, P+[-sg*.002, 0, .002], 2.6, 7); g.use('Metal', (.45, .45, .43), .4); tube(g, P+[0, 0, -.010], 3., 8); g.use('Rubber', (.05, .045, .035), .5); [box(g, frame(P[i]+[-sg*.004, 0, 0], Y, Z) if sg < 0 else frame(P[i]+[-sg*.004, 0, 0], -Y, Z), 0, 0, 12, 34, 3, 0, .8, 2) for i in range(2, 40, 5)]; g.use('Paint', GREY, .55)
        # sill rail, seal and latches
        P = np.c_[sg*(CAN(ys)[:, 0]-.050), ys, CAN(ys)[:, 1]-.010]; g.use('Paint', BLK, .5); sweep(g, P, rsec(26, 15, 2, 2), up=(0, 0, 1), wear=[0, 1, 0]*4); g.use('Rubber', (.012, .012, .012), .55); sweep(g, P+[sg*.009, 0, .0105], csec(4.6, 9)); g.use('Metal', (.30, .30, .29), .4)
        for i in range(1, 59, 2): lathe(g, frame(P[i]+[-sg*.007, 0, .0075], X, Y), [(2.8, 0), (2.6, .8), (1.5, 1.3)], 8)
        for y in (2.12, 2.62, 3.12): q = [np.interp(y, ys, P[:, k]) for k in range(3)]; g.use('Metal', (.42, .42, .40), .35); box(g, frame((q[0]-sg*.018, y, q[2]-.012), Y if sg > 0 else -Y, Z), 0, 0, 34, 20, 7, 0, 1.4, 3); lathe(g, frame((q[0]-sg*.026, y, q[2]-.012), Y if sg > 0 else -Y, Z), [(5, 0), (5, 3), (3.5, 4)], 14); g.use('Paint', GREY, .55)
        # canted trim panel between the console and the sill
        g.use('Paint', DGR, .6); yy = np.linspace(2.0, 3.0, 24); a = np.c_[np.full(24, sg*.388), yy, np.full(24, .302)]; b = np.c_[sg*(CAN(yy)[:, 0]-.066).clip(0, .391), yy, CAN(yy)[:, 1]-.024]; grid(g, np.array([a, a*.5+b*.5+[sg*.001, 0, 0], b]), flip=sg > 0, smooth=False); g.use('Paint', GREY, .55)
        T_ = frame((0, 0, 0), X, Y)
        for y in np.linspace(2.03, 2.97, 14): k = np.array((sg*.3865, y, .325)); screw(g, frame(k, Y*(1 if sg > 0 else -1), Z), 0, 0, 0, 2.2); q = np.array((sg*.3870, y, float(CAN(y)[1])-.040)); screw(g, frame(q, Y*(1 if sg > 0 else -1), Z), 0, 0, 0, 2.2)
    # utility light with a coiled cord, placards
    g = Geo('Side wall fittings'); g.use('Paint', BLK, .45); q = frame((.372, 2.30, .455), -Y, (.1, 0, 1)); box(g, q, 0, 0, 34, 26, 12, 0, 2, 4); lathe(g, sub(q, 0, 4, 14, ry=0), [(9, 0), (11, 3), (11, 34), (12.5, 36), (12.5, 44), (10.5, 45)], 24, flute=(.5, 4, 4)); g.use('HUD lens'); lathe(g, sub(q, 0, 4, 58.5), dome(10, 3, 4), 18, cap=False); g.use('Rubber', SOOT, .5); t = np.linspace(0, 1, 420); tube(g, np.c_[.366+.006*np.cos(t*TAU*30)-.012*np.sin(t*math.pi), 2.31-.19*t, .435-.085*np.sin(t*math.pi)+.006*np.sin(t*TAU*30)], 1.5, 6)
    for sg, y, z, w, h, s, cc in ((-1, 2.48, .455, 86, 30, 'CANOPY HANDLE MUST BE DOWN\nAND LOCKED BEFORE TAXI', LEG), (-1, 2.27, .46, 64, 34, 'WARNING\nSEAT ARMED WHEN\nLEVER IS AFT', LR), (1, 2.55, .455, 78, 28, 'OXYGEN  HOSE  CONNECT\nCHECK FLOW BEFORE FLIGHT', LEG), (1, 2.76, .46, 60, 28, 'MAX  +9.0 G\nSEE FLIGHT MANUAL', LEG)):
        k = .5; wt = float(CAN(y)[0]); xi = min(.391, wt-.066); zi = float(CAN(y)[1])-.024; f = (z-.302)/(zi-.302); p = Panel(g, frame((sg*(.388+(xi-.388)*f-.0012), y, z), (0, -sg, 0), (sg*(xi-.388), 0, zi-.302)), w, h, B, .7, SOOT, 2, .2, screws=0); p.text(0, 0, s, 3.6, cc); p.rect(0, 0, w-3, h-3, .5, cc)
    g = [q for q in Geo.all if q.name == 'Cockpit tub'][0]
    # floor and ends
    g.use('Paint', GREY, .7); prism(g, frame((0, 0, zf), X, Y), [(-406, 1322), (406, 1322), (406, 3050), (308, 3930), (-308, 3930), (-406, 3050)], 4, 1); g.use('Paint', BLK, .75); [prism(g, frame((sg*.13, 3.42, -.196), X, (0, 1, .10)), rr(118, 520, 6), 6, 1.5, -12) for sg in (-1, 1)]
    for sg in (-1, 1):
        for i in range(9): box(g, frame((sg*.13, 3.42, -.196), X, (0, 1, .10)), 0, -160+i*46, 96, 6, 2.2, 6, .8, 2)
    F = frame((0, 3.918, .13), X, Z); g.use('Paint', GREY, .7); prism(g, F, [(-308, -358), (308, -358), (308, 258), (180, 342), (-180, 342), (-308, 258)], 6, 1, -6); g.use('Paint', BLK, .7); prism(g, frame((0, 0, .464), X, Y), [(-212, 3780), (212, 3780), (166, 3944), (-166, 3944)], 9, 2, base=True); g.use('Paint', GREY, .7); [prism(g, sub(F, x, -20), rr(16, 560, 3), 14, 2) for x in (-220, -80, 80, 220)]; prism(g, sub(F, 0, -190), rr(560, 60, 4), 40, 4)
    # canopy handle, left; canopy jettison and vent hose, right
    g = Geo('Canopy controls'); p = Panel(g, frame((-.3835, 2.915, .420), (0, 1, 0), (.06, 0, 1)), 96, 74, A, 5, DGR, 4); p.text(0, 30, 'CANOPY', 3.4); p.text(-28, 14, 'OPEN', 2.6); p.text(-28, -22, 'CLOSE', 2.6); p.tog(-28, -4, '', '', '', 1, 16); p.L.stripes(20, -2, 40, 44, 5.); H = sub(p.F, 20, -2)
    pts = [at(H, -14, -14, 0), at(H, -15, -13, 14), at(H, -13, -12, 20), at(H, 13, 12, 20), at(H, 15, 13, 14), at(H, 14, 14, 0)]; Q = spl(pts, 40); strip_tube(g, Q, 4.2)
    p = Panel(g, frame((.3835, 2.960, .420), (0, -1, 0), (-.06, 0, 1)), 80, 74, A, 5, DGR, 4); p.text(0, 30, 'CANOPY JETTISON', 2.8); p.L.stripes(0, -4, 52, 40, 5.); H = sub(p.F, 0, -4); strip_tube(g, spl([at(H, -17, 0, 0), at(H, -18, 0, 16), at(H, -14, 0, 23), at(H, 14, 0, 23), at(H, 18, 0, 16), at(H, 17, 0, 0)], 44), 4.4)
    # oxygen / intercom connector and hose along the right console edge
    g.use('Metal', (.36, .37, .36), .4); lathe(g, frame((.232, 2.470, .303), X, Y), [(17, 0), (17, 5), (13, 7), (13, 20), (15, 21), (15, 27), (12, 28)], 28, flute=(.5, 4, 5)); g.use('Rubber', (.035, .038, .030), .55); P = spl([(.232, 2.47, .325), (.229, 2.455, .352), (.222, 2.40, .352), (.216, 2.32, .318), (.210, 2.24, .262), (.206, 2.12, .235), (.206, 2.02, .23)], 170); sweep(g, P, csec(10.5, 14), up=(0, .1, 1), scale=1+.10*np.sin(np.arange(170)*1.7)); g.use('Rubber', SOOT, .5); tube(g, P[::6]+[.008, .0, .010], 2.4, 7)
    # rudder pedals
    g = Geo('Rudder pedals')
    for sg in (-1, 1):
        F = frame((sg*.130, 3.672, .010), X, (0, .30, 1)); g.use('Metal', (.33, .33, .32), .45); prism(g, F, rr(108, 170, 14, 4), 6, 1.6, base=True, wear=0); g.use('Rubber', (.02, .02, .02), .6); [prism(g, sub(F, 0, -66+i*22, 6), rr(94, 9, 3, 2), 3.4, 1.) for i in range(7)]; g.use('Paint', GREY, .5); [prism(g, sub(F, q, 0), rr(6, 180, 2), 26, 1.5, 0) for q in (-57, 57)]; prism(g, sub(F, 0, -92), rr(116, 10, 3), 30, 2)
        g.use('Metal', STEEL, .35); tube(g, [at(F, 0, -30, -4), (sg*.128, 3.75, .10), (sg*.125, 3.80, .28)], 9, 12, 16); tube(g, [at(F, -40, 60, -2), at(F, 40, 60, -2)], 7, 10)
    g.use('Metal', STEEL, .35); tube(g, [(-.20, 3.80, .28), (.20, 3.80, .28)], 11, 14); g.use('Paint', GREY, .55); prism(g, frame((0, 3.70, -.05), X, Z), rr(90, 340, 6), 120, 3, -60)
def strip_tube(g, P, r, n=12, step=5):
    """yellow and black striped handle"""
    P = np.asarray(P); g.use('Paint', YEL, .45); k = 0
    for i in range(0, len(P)-1, step): g.c = YEL if k % 2 == 0 else (.022, .022, .022); sweep(g, P[i:min(i+step+1, len(P))], csec(r, n), up=(.31, .2, .93), caps=(i == 0 or i+step >= len(P)-1)); k += 1

# ================================================================== behind the seat
def aft():
    g = Geo('Aft bulkhead and shelf'); BK = frame((0, 2.29, .36), -X, (0, -.5, .866)); g.use('Paint', GREY, .65); prism(g, frame((0, 1.957, .171), X, Z), rr(796, 798, 4), 4, 1)
    for x in (-300, -170, 170, 300): prism(g, frame((0, 1.957, .171), X, Z), rr(18, 770, 3, 3, x), 16, 2, 4)
    q = frame((0, 1.957, .171), X, Z); g.use('Paint', GREY, .6); [prism(g, sub(q, 0, v, 4), rr(780, 14, 3), 9, 2) for v in (330, 180, 20)]; [screw(g, q, x, 372, 4.2, 2.4) for x in range(-360, 361, 40)]
    g.use('Rubber', SOOT, .5); [tube(g, [(x, 1.984, .50), (x+.012, 1.990, .40), (x-.01, 1.990, .25), (x+.03, 1.990, .05), (x+.03, 1.99, -.15)], rr_, 7, 30) for x, rr_ in ((-.35, 5), (-.337, 3.5), (.335, 4.5), (.35, 6), (.30, 3))]; g.use('Paint', DGR, .5); prism(g, sub(q, -245, 250, 4), rr(110, 130, 5, 3), 34, 3); prism(g, sub(q, 245, 262, 4), rr(110, 100, 5, 3), 28, 3)
    # deck stepping up under the canopy, y 1.95 to 1.33
    ys = np.linspace(1.965, 1.335, 16); w = CAN(ys)[:, 0]-.066; z = CAN(ys)[:, 1]-.022; g.use('Paint', BLK, .7); xs_ = np.linspace(-1, 1, 21); V = np.array([[(x*wi, y, zi) for x in xs_] for y, wi, zi in zip(ys, w, z)]); grid(g, V, flip=True); g.use('Paint', GREY, .65)
    f = lambda x, y, sx, sy, h, **k: prism(g, frame((x, y, float(CAN(y)[1])-.022), X, (0, 1, -.17)), rr(sx, sy, 5, 3), h, 2.5, -6)
    g.use('Paint', BLK, .5); f(0, 1.70, 250, 300, 96); g.use('Paint', DGR, .5); f(-.20, 1.74, 120, 230, 60); f(.205, 1.72, 116, 260, 74); g.use('Paint', BLK, .55); f(-.17, 1.47, 150, 150, 70); f(.14, 1.46, 190, 160, 58)
    F = frame((0, 1.70, float(CAN(1.70)[1])-.022), X, (0, 1, -.17)); g.use('Paint', SOOT, .5); [prism(g, sub(F, -105+i*15, 0, 90), rr(5, 240, 2, 2), 9, 1) for i in range(15)]
    for x, y in ((-.24, 1.84), (-.16, 1.84), (.17, 1.86), (.24, 1.86)): q = frame((x, y, .665), X, (0, .3, 1)); g.use('Metal', (.52, .37, .13), .38); lathe(g, q, [(11, -6), (11, 3), (9, 4), (9, 16), (10, 17), (10, 22), (7, 23)], 22, flute=(.5, 5, 6)); g.use('Rubber', SOOT, .5); tube(g, [at(q, 0, 0, 22), at(q, 4, -10, 48), at(q, -8, -60, 52), at(q, -14, -110, 20), at(q, -10, -150, -6)], 5, 9, 24)
    r = np.random.default_rng(5); g.use('Rubber', (.02, .02, .021), .5)
    for i in range(9): x = r.uniform(-.30, .30); tube(g, [(x, 1.94, .56), (x+r.uniform(-.03, .03), 1.90, .66+r.uniform(0, .03)), (x*.8, 1.80, .68), (x*.7+r.uniform(-.04, .04), 1.62, .70), (x*.5, 1.42, .745)], r.uniform(2.2, 4.4), 7, 30)
    g.use('Paint', BLK, .5)                                                          # (no hoop over the shelf: the single-seater has only the canopy's own aft frame)
    for y in (): c = CAN(y); a = np.linspace(.10, math.pi-.10, 34); P = np.c_[(c[0]-.045)*np.cos(a), np.full(34, y), c[1]-.02+(c[2]-c[1]-.045)*np.sin(a)**.93]; sweep(g, P, rsec(34, 14, 2, 2), up=(0, 1, 0), wear=[0, 1, 0]*4)

# ================================================================== ACES II
SF = frame((0, 2.675, .200), -X, (0, -.5, math.sqrt(.75)))          # back plane: u towards the left, v up the back, w towards the pilot
PF = frame((0, 2.800, .104), X, (0, c_(10.8), s_(10.8)))             # seat pan surface
def seat():
    import seat_aces; seat_aces.seat(globals())

# ================================================================== assemble
def build():
    global A, B, D
    ck_tex.pages(); plan = [None]*3
    for n in ('labels_a', 'labels_b', 'dials'):                           # the seat loads its label sheet before it is drawn: on a first build an empty one stands in
        if not os.path.exists(TX+n+'.png'): ck_lib.Image.new('RGBA', (8, 8)).save(TX+n+'.png')
    for ps in range(2):                                                  # first pass measures the label sheets, second pass draws them
        Geo.all.clear(); globals()['RNG'] = np.random.default_rng(16); A = Atlas('labels_a', 4096, 7.2, plan[0]); B = Atlas('labels_b', 4096, 5.4, plan[1]); Dl = Atlas('dials', 4096, 12., plan[2]); D = ck_tex.dials(Dl)
        main_panel(); icp(); pedestal(); glare(); hudset(); aux(); consoles(); grips(); tub(); aft(); seat()
        if ps == 0: plan = [a.pack() for a in (A, B, Dl)]
    for a in (A, B, Dl): a.save()
    for i in bpy.data.images: i.reload() if i.filepath else None
    sc = bpy.context.scene; cols = {}
    for n in ('F16_Cockpit', 'F16_Seat'): c = bpy.data.collections.new(n); sc.collection.children.link(c); cols[n] = c
    materials(); root = bpy.data.objects.new('F-16 cockpit', None); root.empty_display_size = .3; cols['F16_Cockpit'].objects.link(root); tot = {}
    for g in Geo.all: g.build(root); tot[g.col] = tot.get(g.col, 0)+g.tris
    for i in bpy.data.images: i.pack() if i.filepath and not i.packed_file else None
    print('triangles', tot, 'objects', len(Geo.all)); check(); asset_mark(cols.values(), {'F16_Cockpit': 'F-16C Block 50/52 cockpit interior: panel, displays, HUD, consoles, stick, throttle, tub.', 'F16_Seat': 'ACES II ejection seat, reclined 30 degrees.'}); return root, cols
def check():
    """nothing may come closer than 3 cm to the canopy, or leave the cockpit volume"""
    for g in Geo.all:
        P = np.vstack(g.V); w, zs, zt = CAN(P[:, 1]).T; up = P[:, 2] > zs+.004; t = np.clip((P[:, 2]-zs)/(zt-.03-zs), 0, None); lim = np.where(t < 1, (w-.03)*np.clip(1-np.clip(t, 0, 1)**2.15, 0, 1)**(1/2.15), 0); bad = up & (np.abs(P[:, 0]) > lim+.0025); low = ~up & (np.abs(P[:, 0]) > .4105); y = (P[:, 1] < 1.30) | (P[:, 1] > 3.951) | (P[:, 2] < -.2405)
        if bad.any() or low.any() or y.any(): i = np.argmax(np.where(bad, np.abs(P[:, 0])-lim, -1)); print('  CHECK', g.name, 'canopy', int(bad.sum()), 'worst', P[i].round(3), 'lim', round(float(lim[i]), 3), 'wide', int(low.sum()), 'ends', int(y.sum()), P[y][:1].round(3) if y.any() else '')

VIEWS = dict(hud2=((-.35, 2.9, 1.0), (0, 3.25, .80), 45), osh=((.245, 2.285, 1.035), (0, 3.30, .62), 17), eye=((0, 2.49, .885), (0, 3.5, .84), 20), down=((0, 2.49, .885), (0, 3.05, .45), 24), out=((.6, 4.4, 1.5), (0, 2.6, .5), 45), back=((.10, 3.07, .855), (0, 2.5, .72), 25), lcon=((-.10, 2.52, .86), (-.31, 2.72, .33), 26), rcon=((.10, 2.52, .86), (.31, 2.74, .33), 26), laux=((-.18, 2.60, .72), (-.31, 2.98, .40), 32), raux=((.16, 2.60, .72), (.30, 2.98, .40), 32), ped=((0, 2.62, .60), (0, 3.02, .36), 30), icp=((0, 2.66, .72), (0, 3.02, .61), 40), seat=((-1.1, 3.75, 1.25), (0, 2.50, .52), 45), side=((-1.6, 2.6, 1.15), (0, 2.65, .55), 40), hud=((0, 2.50, .865), (0, 3.25, .83), 42), rear=((-.9, .9, 1.7), (0, 2.3, .7), 45))
def studio(film=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc = bpy.context.scene; r = build(); w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True; n = N(w); z = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
    rp = n('ShaderNodeValToRGB', {0: n.m('ADD', n.m('MULTIPLY', z, .5), .5)}); e = rp.color_ramp.elements; e[0].color = (.16, .15, .13, 1); e[0].position = .44; e[1].color = (.40, .56, .82, 1); e[1].position = .80; q = e.new(.505); q.color = (.80, .84, .88, 1); n('ShaderNodeOutputWorld', {0: n('ShaderNodeBackground', {0: rp.outputs[0], 1: .85}).outputs[0]})
    st = bpy.data.collections.new('Studio'); sc.collection.children.link(st); L = bpy.data.lights.new('Sun', 'SUN'); L.energy = 4.; L.angle = .02; L.color = (1, .93, .82); o = bpy.data.objects.new('Sun', L); st.objects.link(o); o.rotation_euler = Vector((.62, .55, .72)).to_track_quat('Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 4; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .35
    for k, (p, t, l) in VIEWS.items():
        cd = bpy.data.cameras.new('View '+k); cd.lens = l; cd.clip_start = .01; o = bpy.data.objects.new('View '+k, cd); st.objects.link(o); o.location = p; o.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    return sc, r
if __name__ == '__main__':
    t0 = time.time(); a = sys.argv[1:]
    if a and a[0] == 'open': bpy.ops.wm.open_mainfile(filepath=HERE+'/F-16 cockpit.blend'); addon_utils.enable('cycles'); sc = bpy.context.scene; a = a[1:]
    else: sc, _ = studio(); print('built', round(time.time()-t0, 1), flush=True)
    if a[0] == 'build':
        sc.camera = bpy.data.objects['View osh']; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.cycles.samples = 96; bpy.ops.wm.save_as_mainfile(filepath=HERE+'/F-16 cockpit.blend', compress=True); print('saved', round(time.time()-t0, 1)); a = a[1:]
    if len(a) > 2:
        if len(a) > 4: q = [float(v) for v in a[4].split(',')]; sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = q
        if len(a) > 3 and a[3] != 'OFF': sc.render.use_simplify = True; sc.cycles.texture_limit_render = a[3]
        W, spp = int(a[0]), int(a[1])
        for k in a[2].split(','): t = time.time(); sc.camera = bpy.data.objects['View '+k]; sc.render.resolution_x = W; sc.render.resolution_y = int(W*(.5625 if k != 'icp' else .75)); sc.cycles.samples = spp; sc.render.filepath = HERE+f'/st/{k}.png'; bpy.ops.render.render(write_still=True); print(k, round(time.time()-t, 1), flush=True)
