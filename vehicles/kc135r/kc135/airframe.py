"""KC-135R geometry. build(detail) returns a list of Parts in (FS, BL, WL)."""
import math
import numpy as np
from . import spec as S
from .meshlib import Part, patch, pchip, revolve, tube, box

rad = math.radians
T = lambda d: math.tan(rad(d))

# --------------------------------------------------------------------------- UV
PALETTE = ['hull', 'hull_dark', 'black', 'rubber', 'steel', 'alu', 'gear_white', 'bronze',
           'dark_metal', 'yellow', 'red', 'green', 'white', 'fan', 'intake', 'interior']


def pal(name):
    i = PALETTE.index(name)
    return ((i % 4 + 0.5) / 4, 1 - (i // 4 + 0.5) / 4)


WING_FS0, QUAD = 13.0, 20.2         # each wing-atlas quadrant is 20.2 m square
FIN_FS0, FIN_WL0, STAB_FS0 = 33.6, 6.9, 36.9


def atlas(qx, qy, a, b):
    return ((qx + a / QUAD) / 2, 1 - (qy + b / QUAD) / 2)


def wing_uv(side, upper):           # side +1 left, -1 right
    q = (0 if side > 0 else 1, 0 if upper else 1)
    return lambda fs, bl, wl: atlas(*q, fs - WING_FS0, abs(bl))


def fin_uv(side):
    return lambda fs, bl, wl: atlas(0 if side > 0 else 1, 0, max(0.02, fs - FIN_FS0 + 0.05),
                                    12.05 + wl - FIN_WL0)


def stab_uv(upper):
    return lambda fs, bl, wl: atlas(0 if upper else 1, 1, fs - STAB_FS0 + 0.1, 13.50 + abs(bl))


def fus_uv(fs, phi):
    return ((fs - S.NOSE_FS) / (S.TAIL_FS - S.NOSE_FS), 1 - phi / (2 * math.pi))


# --------------------------------------------------------------------- fuselage
def _root(knots):                   # interpolate in sqrt(distance) for a round nose
    f = pchip([(math.sqrt(x - S.NOSE_FS), y) for x, y in knots])
    return lambda fs: f(np.sqrt(np.maximum(np.asarray(fs, float) - S.NOSE_FS, 0)))


_top, _bot, _hw, _mid = map(_root, (S.TOP_LINE, S.BOT_LINE, S.HALF_W, S.MID_LINE))
_bub = _root(S.BUBBLE)
_zc = S.ORIGIN_WL                   # lobe crease at WL 208
_h2 = S.FUS_R ** 2 - (S.FUS_WL_UP - _zc) ** 2
LOBE_R = (_h2 + (_zc - S.FUS_BOT) ** 2) / (2 * (_zc - S.FUS_BOT))
_off = S.FUS_WL_UP - (S.FUS_BOT + LOBE_R)


def fus_point(fs, phi):
    """Skin point. phi runs crown -> left side -> keel -> right side. Broadcasts."""
    fs, phi = np.broadcast_arrays(np.asarray(fs, float), np.asarray(phi, float))
    zt, zb, hw, zm, b = _top(fs), _bot(fs), _hw(fs), _mid(fs), _bub(fs)
    s, c = np.sin(phi), np.cos(phi)
    up = c >= 0
    y = hw * s
    z = np.where(up, zm + (zt - zm) * c, zm + (zm - zb) * c)
    # double bubble: radial distance from the upper-lobe centre
    t2 = -_off * c + np.sqrt(np.maximum(LOBE_R ** 2 - (_off * s) ** 2, 0))
    r = np.maximum(S.FUS_R, t2)
    y = np.where(up, y, (1 - b) * y + b * r * s * hw / S.FUS_R)
    z = np.where(up, z, (1 - b) * z + b * (zm + r * c * (zm - zb) / (S.FUS_WL_UP - S.FUS_BOT)))
    u = np.clip((fs - (S.TAIL_FS - S.TAIL_CAP)) / S.TAIL_CAP, 0, 1)
    k = np.sqrt(1 - u * u)
    return np.stack([fs, y * k, zm + (z - zm) * k], -1)


def fus_surf(fs, phi):
    e = 1e-3
    p = fus_point(fs, phi)
    a = fus_point(fs + e, phi) - fus_point(fs - e, phi)
    b = fus_point(fs, phi + e) - fus_point(fs, phi - e)
    n = np.cross(a, b)
    n /= np.linalg.norm(n) + 1e-12
    c = np.array([p[0], 0, float(_mid(fs))])
    return p, n if np.dot(n, p - c) >= 0 else -n


def _bisect(f, lo, hi, n=40):
    flo = f(lo)
    for _ in range(n):
        m = 0.5 * (lo + hi)
        if (f(m) > 0) == (flo > 0):
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def side_surf(side):                # (FS, WL) -> skin
    def f(fs, wl):
        phi = _bisect(lambda p: float(fus_point(fs, p)[2]) - wl, 0.0, math.pi)
        return fus_surf(fs, phi if side > 0 else 2 * math.pi - phi)
    return f


def front_surf(bl, wl):             # (BL, WL) seen from ahead -> skin
    def half(fs):
        if not _bot(fs) < wl < _top(fs):
            return -1.0
        phi = _bisect(lambda p: float(fus_point(fs, p)[2]) - wl, 0.0, math.pi)
        return float(fus_point(fs, phi)[1]) - abs(bl)
    fs = _bisect(half, S.NOSE_FS + 0.02, 9.0)
    phi = _bisect(lambda p: float(fus_point(fs, p)[2]) - wl, 0.0, math.pi)
    return fus_surf(fs, phi if bl >= 0 else 2 * math.pi - phi)


def belly_surf(fs, bl):             # (FS, BL) seen from below -> skin
    phi = _bisect(lambda p: float(fus_point(fs, p)[1]) - abs(bl), math.pi, math.pi / 2)
    return fus_surf(fs, phi if bl >= 0 else 2 * math.pi - phi)


def belly_uv(fs, bl):
    phi = _bisect(lambda p: float(fus_point(fs, p)[1]) - abs(bl), math.pi, math.pi / 2)
    return fus_uv(fs, phi if bl >= 0 else 2 * math.pi - phi)


def fuselage(d):
    seg = [72, 40, 24][d]
    n1, n2, n3, n4 = [(34, 30, 30, 8), (18, 10, 14, 5), (10, 4, 8, 3)][d]
    r9 = math.sqrt(9.4 - S.NOSE_FS)
    cap = S.TAIL_FS - S.TAIL_CAP
    st = np.concatenate([
        S.NOSE_FS + np.linspace(0, r9, n1 + 1) ** 2,
        np.linspace(9.4, 29.0, n2 + 1)[1:],
        np.linspace(29.0, cap, n3 + 1)[1:],
        cap + S.TAIL_CAP * np.sin(np.linspace(0, math.pi / 2, n4 + 1))[1:]])
    phi = np.linspace(0, 2 * math.pi, seg + 1)
    P = fus_point(st[:, None], phi[None, :])
    P[:, -1] = P[:, 0]
    UV = np.array([[fus_uv(f, p) for p in phi] for f in st])
    return Part('fuselage', 'M_Fuselage').grid(P, UV)


# ------------------------------------------------------------- lifting surfaces
def airfoil(x, tc, camber, upper):
    x = np.asarray(x, float)
    yt = 5 * tc * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3
                   - 0.1015 * x ** 4)
    p = 0.4
    yc = np.where(x < p, camber / p ** 2 * (2 * p * x - x * x),
                  camber / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x * x))
    return yc + yt if upper else yc - yt


class Surface:
    """Swept tapered surface. pos(s, x, upper) gives the skin point at span s, chord x."""

    def __init__(self, g, vertical=False):
        self.g, self.vertical = g, vertical
        self.semi = g['span'] if vertical else g['semi']
        lam = g['tip_chord'] / g['root_chord']
        if vertical:                # span measured from the fuselage-top root
            mac = self.semi / 3 * (1 + 2 * lam) / (1 + lam)
            self.root_wl = g['qc_mac_wl'] - mac
            self.qc0 = g['qc_mac_fs'] - mac * T(g['sweep_qc'])
        else:
            self.qc0 = g['qc_mac_fs'] - g['qc_mac_bl'] * T(g['sweep_qc'])
            self.wl0 = g['qc_mac_wl'] - g['qc_mac_bl'] * T(g['dihedral'])

    def chord(self, s):
        g = self.g
        return g['root_chord'] + (g['tip_chord'] - g['root_chord']) * s / self.semi

    def edges(self, s):
        """Leading- and trailing-edge FS, with root fillet or dorsal fin."""
        g, c = self.g, self.chord(s)
        le = self.qc0 + s * T(g['sweep_qc']) - 0.25 * c
        te = le + c
        if 'fillet' in g:
            te += g['fillet'] * max(0, (g['fillet_bl'] - max(s, 1.6)) / (g['fillet_bl'] - 1.83)) ** 2.6
        if 'dorsal' in g:
            wl = self.root_wl + s
            k = max(0, (g['dorsal_wl'] - wl) / (g['dorsal_wl'] - g['dorsal_ref_wl']))
            le -= min(g['dorsal'] * k * k, 1.65)
        return le, te

    def pos(self, s, x, upper):
        g, c = self.g, self.chord(s)
        le, te = self.edges(s)
        q = min(1.0, max(0.0, s / self.semi))
        tc = g['tc_root'] + (g['tc_tip'] - g['tc_root']) * q
        y = airfoil(x, tc, g.get('camber', 0), upper) * c
        fs = le + x * (te - le)
        if self.vertical:
            return np.stack([fs, y, np.full_like(fs, self.root_wl + s)], -1)
        wl = self.wl0 + s * T(g['dihedral']) - (fs - (le + 0.25 * c)) * T(g['incidence']) + y
        return np.stack([fs, np.full_like(fs, s), wl], -1)

    def panel(self, part, spans, x0, x1, nx, uvu, uvl, tip_round=False):
        """Closed block between chord fractions x0(s) and x1(s) along the given spans."""
        up, lo = [], []
        for k, s in enumerate(spans):
            a, b = x0(s), x1(s)
            t = np.linspace(0, 1, nx + 1)
            x = a + (b - a) * (1 - np.cos(t * math.pi / 2)) if a == 0 else a + (b - a) * t
            U, L = self.pos(s, x, True), self.pos(s, x, False)
            if tip_round and k >= len(spans) - 4:       # close the tip over ~4 stations
                f = [0.92, 0.72, 0.42, 0.0][k - len(spans) + 4]
                M = (U + L) / 2
                ax = 1 if self.vertical else 2
                U[:, ax] = M[:, ax] + (U[:, ax] - M[:, ax]) * f
                L[:, ax] = M[:, ax] + (L[:, ax] - M[:, ax]) * f
            up.append(U)
            lo.append(L)
        up, lo = np.array(up), np.array(lo)
        UU = np.array([[uvu(*p) for p in r] for r in up])
        UL = np.array([[uvl(*p) for p in r] for r in lo])
        part.grid(up, UU)
        part.grid(lo, UL, True)
        for j, fl in ((0, False), (-1, True)):          # front and rear walls
            part.grid(np.stack([lo[:, j], up[:, j]], 1), np.stack([UL[:, j], UU[:, j]], 1), fl)
        for i, fl in ((0, True), (-1, False)):          # end walls
            part.grid(np.stack([lo[i], up[i]]), np.stack([UL[i], UU[i]]), fl)
        return part


WING, STAB, FIN = Surface(S.WING), Surface(S.STAB), Surface(S.FIN, True)
GAP = 0.012


def spans(a, b, step):
    return np.linspace(a, b, max(2, int(math.ceil((b - a) / step)) + 1))


def wing(d):
    """Left wing, split into fixed structure and moving surfaces."""
    step, nx = [0.55, 1.4, 3.0][d], [16, 9, 6][d]
    uu, ul = wing_uv(1, True), wing_uv(1, False)
    main = Part('wing_l', 'M_Wing')
    cuts, prev = [], 0.0
    for name, (a, b, h) in sorted(S.SURFACES.items(), key=lambda kv: kv[1][0]):
        cuts += [(prev, a, None, 1.0), (a, b, name, h)]
        prev = b
    cuts.append((prev, WING.semi, None, 1.0))
    parts = [main]
    one, zero = (lambda s: 1.0), (lambda s: 0.0)
    for a, b, name, h in cuts:
        if name is None:
            if a == 0:
                st = np.concatenate([spans(0, 1.6, 2)[:-1], spans(1.6, 3.9, [0.2, 0.45, 0.8][d])[:-1], [b]])
                WING.panel(main, st, zero, one, nx, uu, ul)
            elif b == WING.semi:
                st = np.concatenate([spans(a, b - 0.16, step), b - 0.16 + 0.16 * np.array([0.45, 0.75, 0.93, 1.0])])
                WING.panel(main, st, zero, one, nx, uu, ul, tip_round=True)
            else:
                WING.panel(main, [a, b], zero, one, nx, uu, ul)
        else:
            hf = lambda s, h=h: h
            WING.panel(main, spans(a, b, step), zero, hf, nx, uu, ul)
            sp = Part(name + '_l', 'M_Wing', name + '_l')
            WING.panel(sp, spans(a + GAP, b - GAP, step),
                       lambda s, h=h: h + GAP / WING.chord(s), one, max(3, nx // 3), uu, ul)
            parts.append(sp)
    return parts


def stabiliser(d):
    step, nx = [0.6, 1.5, 3.0][d], [12, 7, 5][d]
    uu, ul = stab_uv(True), stab_uv(False)
    h, g = S.STAB['elevator'], GAP
    one, zero, hf = (lambda s: 1.0), (lambda s: 0.0), (lambda s: h)
    a, b = 0.62, STAB.semi - 0.32
    m = Part('stabiliser_l', 'M_Wing', 'stabiliser')
    STAB.panel(m, spans(0.0, a, 1), zero, one, nx, uu, ul)
    STAB.panel(m, spans(a, b, step), zero, hf, nx, uu, ul)
    tip = STAB.semi
    st = np.concatenate([[b], tip - 0.14 + 0.14 * np.array([0, 0.45, 0.75, 0.93, 1.0])])
    STAB.panel(m, st, zero, one, nx, uu, ul, tip_round=True)
    e = Part('elevator_l', 'M_Wing', 'elevator_l')
    STAB.panel(e, spans(a + g, b - g, step), lambda s: h + g / STAB.chord(s), one, max(3, nx // 3), uu, ul)
    return [m, e]


def fin(d):
    step, nx = [0.5, 1.4, 3.0][d], [14, 8, 5][d]
    ul, ur = fin_uv(1), fin_uv(-1)
    h, top = S.FIN['rudder'], S.FIN['rudder_top'] * FIN.semi
    base = S.FIN['base_wl'] - FIN.root_wl
    r0 = 0.10                       # rudder starts just above the tail cone
    tip = S.FIN_TIP_WL - 0.09 - FIN.root_wl
    one, zero, hf = (lambda s: 1.0), (lambda s: 0.0), (lambda s: h)
    m = Part('fin', 'M_Wing')
    FIN.panel(m, spans(base, r0, 0.6), zero, one, nx, ul, ur)
    FIN.panel(m, np.unique(np.concatenate([spans(r0, 1.2, [0.14, 0.3, 0.6][d]), spans(1.2, top, step)])),
              zero, hf, nx, ul, ur)
    FIN.panel(m, [top, tip], zero, one, nx, ul, ur)
    r = Part('rudder', 'M_Wing', 'rudder')
    FIN.panel(r, spans(r0 + GAP, top - GAP, step), lambda s: h + GAP / FIN.chord(s), one,
              max(3, nx // 3), ul, ur)
    # HF antenna: dark cap along the fin tip with a forward probe
    a = Part('hf_probe', 'M_Detail')
    z, seg = S.FIN_TIP_WL - 0.10, [14, 8, 6][d]
    revolve(a, (40.55, 0, z), (1, 0, 0), [(0, 0.03), (0.3, 0.075), (1.0, 0.10), (2.4, 0.10), (3.0, 0.06), (3.4, 0.0)],
            seg, lambda k, t: pal('black'))
    revolve(a, (38.40, 0, z), (1, 0, 0), [(0, 0.0), (0.02, 0.028), (2.2, 0.034), (2.3, 0.0)],
            max(6, seg // 2), lambda k, t: pal('white'))
    return [m, r, a]


# ---------------------------------------------------------------------- engines
_k, _l = S.NAC_RMAX / 1.10, S.NAC_LEN / 4.2           # profile drawn at 1.10 x 4.20 m
COWL = [(x * _l, r * _k) for x, r in (
    (0.0, 0.930), (0.02, 0.965), (0.06, 0.992), (0.16, 1.025), (0.45, 1.068), (0.95, 1.094), (1.5, 1.10),
    (2.1, 1.094), (2.7, 1.060), (3.3, 0.990), (3.8, 0.905), (4.2, 0.825))]


def cowl_r(x):
    return np.interp(x, *zip(*COWL))


def engine(n, d):
    bl, fs, wl = S.ENGINES[n]
    o, ax = (fs, bl, wl), (1, 0, 0)
    seg = [48, 24, 14][d]
    c = Part(f'cowl_{n}', 'M_Nacelle')
    prof = COWL if d < 2 else COWL[::2] + [COWL[-1]]
    revolve(c, o, ax, prof, seg, lambda k, t: (prof[k][0] / S.NAC_LEN, 1 - t))
    q = Part(f'nacelle_inner_{n}', 'M_Detail')
    intake = [(0.0, 0.930 * _k), (0.015, 0.905 * _k), (0.06, 0.876 * _k), (0.18, 0.848 * _k)]
    revolve(q, o, ax, intake, seg, lambda k, t: pal('alu'), flip=True)
    revolve(q, o, ax, [(0.18, 0.848 * _k), (0.5, 0.835 * _k), (0.9, 0.858 * _k), (1.25, 0.872 * _k)], seg,
            lambda k, t: pal('intake'), flip=True)
    revolve(q, o, ax, [(1.42, 0.872 * _k), (1.42, 0.0)], seg, lambda k, t: pal('black'), flip=True)
    revolve(q, o, ax, [(1.25, 0.872 * _k), (1.42, 0.872 * _k)], seg, lambda k, t: pal('black'), flip=True)
    # fan duct exit, core cowl, primary nozzle and plug
    L = S.NAC_LEN
    revolve(q, o, ax, [(L, 0.825 * _k), (L, 0.800 * _k), (L - 0.6, 0.810 * _k), (L - 0.6, 0.60)], seg,
            lambda k, t: pal('dark_metal'))
    revolve(q, o, ax, [(L - 0.6, 0.62), (L - 0.05, 0.60), (L + 0.35, 0.525), (L + 0.80, 0.425)], seg,
            lambda k, t: pal('bronze'))
    revolve(q, o, ax, [(L + 0.80, 0.425), (L + 0.80, 0.400), (L + 0.55, 0.39), (L + 0.55, 0.20)], seg,
            lambda k, t: pal('dark_metal'))
    revolve(q, o, ax, [(L + 0.55, 0.27), (L + 0.80, 0.255), (L + 1.10, 0.15), (L + 1.40, 0.02), (L + 1.41, 0)],
            max(8, seg // 2), lambda k, t: pal('bronze'))
    # rotating fan
    f = Part(f'fan_{n}', 'M_Detail', f'fan_{n}')
    revolve(f, o, ax, [(0.78, 0.0), (0.80, 0.045), (0.92, 0.15), (1.06, 0.225), (1.22, 0.27), (1.34, 0.27)],
            max(10, seg // 2), lambda k, t: pal('hull_dark'))
    if d < 2:
        nr = [4, 2][d]
        rs = np.linspace(0.25, 0.862 * _k, nr + 1)
        for b in range(S.FAN_BLADES):
            P = np.zeros((nr + 1, 3, 3))
            for i, r in enumerate(rs):
                tw = rad(28 + 32 * i / nr)              # stagger grows to the tip
                ch = 0.15 + 0.05 * i / nr
                for j, e in enumerate((-0.5, 0.0, 0.5)):
                    ang = 2 * math.pi * b / S.FAN_BLADES + e * ch * math.sin(tw) / r
                    x = 1.12 + e * ch * math.cos(tw) + (0.012 if j == 1 else 0)
                    P[i, j] = (fs + x, bl + r * math.sin(ang), wl + r * math.cos(ang))
            uv = np.tile(np.array(pal('fan')), (nr + 1, 3, 1))
            f.grid(P, uv)                           # thin two-sided blade
            f.grid(P + [0.006, 0, 0], uv, True)
    else:
        revolve(f, o, ax, [(1.12, 0.862 * _k), (1.10, 0.25)], seg, lambda k, t: pal('fan'), flip=True)
    return [c, q, f, pylon(n, d)]


def pylon(n, d):
    bl, fs0, zc = S.ENGINES[n]
    s = abs(bl)
    le, te = WING.edges(s)
    c = WING.chord(s)
    zle = float(WING.pos(s, np.array(0.0), True)[2])
    x_end = le + 0.50 * c

    def under(fs):                  # wing lower skin
        return float(WING.pos(s, np.clip((fs - le) / (te - le), 0, 1), False)[2])

    top = pchip([(fs0 + 0.85, zc + 0.95), (fs0 + 1.4, zc + 1.12), (fs0 + 2.4, zc + 1.26),
                 (le - 0.45, zle + 0.20), (le + 0.10, zle + 0.29), (le + 0.55, zle + 0.355), (le + 1.4, zle + 0.27),
                 (x_end, zle - 0.02)])
    bot = pchip([(fs0 + 0.85, zc + 0.86), (fs0 + 1.4, zc + 0.84), (fs0 + 3.3, zc + 0.66), (fs0 + 3.85, zc + 0.54),
                 (fs0 + 4.6, zc + 0.50), (le + 0.22 * c, under(le + 0.22 * c) - 0.30), (x_end, under(x_end) - 0.005)])
    wid = pchip([(fs0 + 0.85, 0.03), (fs0 + 1.3, 0.13), (fs0 + 2.2, 0.22), (le, 0.23), (le + 0.2 * c, 0.17),
                 (x_end, 0.02)])
    st = np.linspace(fs0 + 0.85, x_end, [30, 14, 8][d])
    m = [20, 12, 8][d]
    th = np.linspace(0, 2 * math.pi, m + 1)
    sq = lambda v, e: np.sign(v) * np.abs(v) ** e
    P = []
    for f in st:
        zt, zb, w = float(top(f)), float(bot(f)), float(wid(f))
        P.append(np.stack([np.full(m + 1, f), bl + w * sq(np.sin(th), 0.55),
                           (zt + zb) / 2 + (zt - zb) / 2 * sq(np.cos(th), 0.75)], -1))
    P = np.array(P)
    P[:, -1] = P[:, 0]
    p = Part(f'pylon_{n}', 'M_Detail')
    uv = np.tile(np.array(pal('hull')), (len(st), m + 1, 1))
    p.grid(P, uv)
    p.fan(P[0, :-1], pal('hull'), True)
    p.fan(P[-1, :-1], pal('hull'))
    return p


# ------------------------------------------------------------- boom and boom pod
def boom_xyz(s, y, n, elev=None):
    """Boom frame (aft along boom, left, up) -> aircraft, at a given elevation."""
    e = rad(S.BOOM['stow_deg'] if elev is None else elev)
    p = S.BOOM['pivot']
    s, y, n = np.broadcast_arrays(*(np.asarray(q, float) for q in (s, y, n)))
    return np.stack([p[0] + s * math.cos(e) + n * math.sin(e), p[1] + y,
                     p[2] - s * math.sin(e) + n * math.cos(e)], -1)


#          s     half-w half-h  centre offset
SHEATH = [(0.00, 0.10, 0.12, 0.0), (0.12, 0.15, 0.17, 0.0), (0.60, 0.175, 0.20, 0.0), (2.5, 0.175, 0.20, 0.0),
          (4.9, 0.175, 0.20, 0.0), (5.5, 0.20, 0.23, 0.0), (6.0, 0.28, 0.31, -0.02), (6.6, 0.35, 0.37, -0.03),
          (7.2, 0.36, 0.37, -0.02), (7.6, 0.30, 0.32, 0.0), (8.0, 0.22, 0.25, 0.01), (S.BOOM['sheath'], 0.165, 0.205, 0.02)]


def boom(d):
    B, seg = S.BOOM, [24, 14, 8][d]
    th = np.linspace(0, 2 * math.pi, seg + 1)
    L = B['sheath']
    st = np.unique(np.concatenate([np.linspace(0, L, [26, 14, 9][d]), [0.12, L]]))
    prof = [pchip([(k[0], k[i]) for k in SHEATH]) for i in (1, 2, 3)]
    P, UV = [], []
    for s in st:
        w, h, c = (float(f(s)) for f in prof)
        n = c + h * np.cos(th)
        cut = 0.45 * (n - c) * np.clip((s - 7.6) / (L - 7.6), 0, 1)     # raked end
        P.append(boom_xyz(s + cut, w * np.sin(th), n))
        UV.append([(s / L, 1 - 0.5 * t) for t in th / (2 * math.pi)])
    P = np.array(P)
    P[:, -1] = P[:, 0]
    b = Part('boom_sheath', 'M_Boom', 'boom_pitch').grid(P, np.array(UV))
    b.fan(P[0, :-1], (0.01, 0.99), True)
    b.fan(P[-1, :-1], (0.999, 0.52))
    out = [b]
    # telescoping tube and nozzle
    a = (boom_xyz(1, 0, 0) - boom_xyz(0, 0, 0))
    tip = L + B['tube_stub']
    t0, t1 = tip - 0.36 - B['travel'] - 0.25, tip - 0.36
    t = Part('boom_tube', 'M_Boom', 'boom_extend')
    k = [2, 1, 1][d]
    xs = np.unique(np.concatenate([[t0, t1], [t1 + 0.36 - B['tube_stub'] - q[0] * S.FT for q in S.TUBE_BANDS]]))
    xs = xs[(xs >= t0) & (xs <= t1)]
    ts = max(8, seg * 2 // 3) if d else 40
    revolve(t, boom_xyz(0, 0, 0), a, [(x, 0.078) for x in xs], ts,
            lambda i, q: ((xs[i] - t0) / (t1 - t0), 0.49 - 0.08 * q))
    t.fan(np.array([boom_xyz(t0, 0.078 * math.sin(v), 0.078 * math.cos(v)) for v in np.linspace(0, 2 * math.pi, ts + 1)[:-1]]),
          (0.01, 0.45), True)
    z = Part('boom_nozzle', 'M_Detail', 'boom_extend')
    # from the tip backwards: metres, radius, colour. Slim tip that goes 7 cm into the hole of the receiver, groove for its latches, rubber sleeve, steel body, collar (seen close by when it slides in)
    noz = [(0, 0, 'dark_metal'), (0, .036, 'dark_metal'), (.006, .044, 'steel'), (.058, .050, 'dark_metal'), (.063, .045, 'dark_metal'), (.076, .045, 'steel'), (.081, .055, 'rubber'), (.105, .061, 'rubber'), (.155, .065, 'dark_metal'), (.162, .058, 'dark_metal'), (.178, .058, 'steel'), (.186, .070, 'steel'), (.215, .076, 'steel'), (.262, .081, 'dark_metal'), (.266, .076, 'dark_metal'), (.276, .076, 'steel'), (.280, .096, 'steel'), (.286, .099, 'steel'), (.345, .099, 'steel'), (.352, .095, 'steel'), (.380, .095, 'steel'), (.380, 0, 'steel')][::-1]
    two = [(x, r, noz[k][2]) for k in range(len(noz) - 1) for x, r, _ in noz[k:k + 2]]               # every band has rings of its own, or the colours in between on the palette show up as yellow and white stripes
    revolve(z, boom_xyz(0, 0, 0), a, [(tip - x, r) for x, r, _ in two], [48, 20, 10][d], lambda i, q: pal(two[min(i, len(two) - 1)][2]))
    out += [t, z]
    # ruddevators
    g = rad(B['rud_dihedral'])
    for side, nm in ((1, 'l'), (-1, 'r')):
        r = Part('ruddevator_' + nm, 'M_Boom', 'ruddevator_' + nm)
        nx = [10, 6, 4][d]
        x = 0.5 * (1 - np.cos(np.linspace(0, math.pi, nx + 1)))
        r0, r1 = 0.24, B['rud_span']
        S0 = [r0, (r0 + r1) / 2, r1 - 0.05, r1]
        U, V, uu, vv = [], [], [], []
        for i, q in enumerate(S0):
            yt = airfoil(x, 0.12, 0, True) * B['rud_chord'] * (0.0 if i == 3 else 1.0)
            sx = B['ruddevator_at'] + (x - 0.35) * B['rud_chord']
            # spanwise axis (cos g, sin g), thickness axis (-sin g, cos g)
            U.append(boom_xyz(sx, side * (q * math.cos(g) - yt * math.sin(g)), 0.04 + q * math.sin(g) + yt * math.cos(g)))
            V.append(boom_xyz(sx, side * (q * math.cos(g) + yt * math.sin(g)), 0.04 + q * math.sin(g) - yt * math.cos(g)))
            f = (q - r0) / (r1 - r0)
            base = 0.02 if side > 0 else 0.52
            uu.append([(base + 0.22 * xx, 0.03 + 0.34 * f) for xx in x])
            vv.append([(base + 0.24 + 0.22 * xx, 0.03 + 0.34 * f) for xx in x])
        r.grid(np.array(U), np.array(uu))
        r.grid(np.array(V), np.array(vv), True)
        r.grid(np.stack([V[0], U[0]]), np.stack([np.array(vv[0]), np.array(uu[0])]), True)
        out.append(r)
    return out


POD = [(30.6, 0.05, 0.00), (31.2, 0.40, 0.10), (32.1, 0.66, 0.26), (33.1, 0.76, 0.36), (33.9, 0.70, 0.38),
       (34.4, 0.56, 0.27), (34.8, 0.40, 0.10), (35.0, 0.28, 0.00)]
_podw, _podh = (pchip([(k[0], k[i]) for k in POD]) for i in (1, 2))


def pod_surf(fs, a):
    """Boom-operator pod skin; a = -1..1 across the bottom."""
    def p(f, q):
        w, h = float(_podw(f)), float(_podh(f)) + 0.35
        return np.array([f, w * math.sin(q * math.pi / 2), float(_bot(f)) + 0.35 - h * math.cos(q * math.pi / 2)])
    e = 1e-3
    n = np.cross(p(fs, a + e) - p(fs, a - e), p(fs + e, a) - p(fs - e, a))
    n /= np.linalg.norm(n)
    return p(fs, a), n if n[2] < 0 else -n


def pod(d):
    p = Part('boom_pod', 'M_Fuselage')
    st, q = np.linspace(30.6, 35.0, [22, 12, 7][d]), np.linspace(-1, 1, [17, 9, 7][d])
    P = np.array([[pod_surf(f, a)[0] for a in q] for f in st])
    UV = np.array([[belly_uv(f, y[1]) for y in r] for f, r in zip(st, P)])
    p.grid(P, UV)
    # close over the top, inside the fuselage
    p.grid(np.stack([P[:, -1], P[:, 0]], 1), np.stack([UV[:, -1], UV[:, 0]], 1))
    p.fan(P[0], tuple(UV[0, 0]))
    p.fan(P[-1], tuple(UV[-1, 0]), True)
    # pivot fairing that carries the boom yoke
    y = Part('boom_yoke', 'M_Detail', 'boom_yaw')
    m = [16, 10, 8][d]
    th = np.linspace(0, 2 * math.pi, m + 1)
    pv = S.BOOM['pivot']
    ring = [(f + pv[0], w, h, c) for f, w, h, c in ((-1.60, 0.10, 0.10, 0.12), (-1.25, 0.22, 0.20, 0.09), (-0.6, 0.27, 0.25, 0.05),
                                                    (-0.1, 0.25, 0.25, 0.02), (0.18, 0.19, 0.20, 0.03), (0.30, 0.08, 0.09, 0.05))]
    R = np.array([[(f, w * math.sin(t), pv[2] + c + (float(_bot(f)) - float(_bot(pv[0]))) * 0.45 + h * math.cos(t)) for t in th]
                  for f, w, h, c in ring])
    y.grid(R, np.tile(np.array(pal('hull')), (len(ring), m + 1, 1)))
    y.fan(R[0, :-1], pal('hull'), True)
    y.fan(R[-1, :-1], pal('hull'))
    g = Part('pod_glass', 'M_Glass')
    n = [6, 3, 2][d]
    patch(g, pod_surf, [(34.02, -0.34), (34.70, -0.40), (34.70, 0.40), (34.02, 0.34)], n, n, 0.006, (0.5, 0.5))
    for sg in (1, -1):
        patch(g, pod_surf, [(34.02, sg * 0.44), (34.62, sg * 0.52), (34.50, sg * 0.80), (34.02, sg * 0.72)], n, n, 0.006, (0.5, 0.5))
    return [p, y, g]


# ----------------------------------------------------------------- cockpit glass
#        front panes as (BL, WL) seen from ahead, side panes as (FS, WL)
WINDOWS_FRONT = [[(0.035, 6.40), (0.62, 6.38), (0.60, 6.75), (0.035, 6.78)]]
WINDOWS_SIDE = [[(4.81, 6.33), (5.30, 6.30), (5.66, 6.75), (5.44, 6.76)],
                [(5.37, 6.30), (6.02, 6.34), (6.22, 6.72), (5.73, 6.75)],
                [(5.44, 6.88), (5.70, 6.88), (5.76, 7.00), (5.56, 7.01)],
                [(5.78, 6.88), (6.04, 6.86), (6.08, 6.97), (5.84, 6.99)]]


def cockpit(d):
    g = Part('cockpit_glass', 'M_Glass')
    n = [8, 4, 2][d]
    for q in WINDOWS_FRONT:
        for sg in (1, -1):
            patch(g, front_surf, [(sg * a, b) for a, b in q], n, n, 0.007, (0.5, 0.5))
    for q in WINDOWS_SIDE:
        for sg in (1, -1):
            patch(g, side_surf(sg), q, n, n // 2 or 1, 0.007, (0.5, 0.5))
    return [g]


# --------------------------------------------------------- pilot director lights
LETTERS = {                         # strokes on a unit cell, x right, y up
    'U': [((0, 1), (0, 0)), ((0, 0), (1, 0)), ((1, 0), (1, 1))],
    'D': [((0, 0), (0, 1)), ((0, 1), (0.7, 1)), ((0.7, 1), (1, 0.7)), ((1, 0.7), (1, 0.3)), ((1, 0.3), (0.7, 0)), ((0.7, 0), (0, 0))],
    'F': [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((0, 0.52), (0.75, 0.52))],
    'A': [((0, 0), (0, 0.8)), ((0, 0.8), (0.3, 1)), ((0.3, 1), (0.7, 1)), ((0.7, 1), (1, 0.8)), ((1, 0.8), (1, 0)), ((0, 0.45), (1, 0.45))]}


def pdl(d):
    """Each lens is its own material slot so the game can drive it directly."""
    out, (f0, f1), hw = [], S.PDL['fs'], S.PDL['half_w']
    back = Part('pdl_housing', 'M_Detail')
    for row, bl, names in (('ELEV', S.PDL['bl'], S.PDL_ELEV), ('TELE', -S.PDL['bl'], S.PDL_TELE)):
        patch(back, belly_surf, [(f0 - 0.1, bl - hw - 0.05), (f1 + 0.1, bl - hw - 0.05), (f1 + 0.1, bl + hw + 0.05),
                                 (f0 - 0.1, bl + hw + 0.05)], [24, 10, 5][d], 2, 0.006, pal('black'))
        cell = (f1 - f0) / len(names)
        for i, nm in enumerate(names):
            c, h = f0 + (i + 0.5) * cell, 0.38 * cell
            p = Part(f'pdl_{row}_{nm}'.lower(), f'M_PDL_{row}_{nm}')
            if nm in LETTERS:
                w = 0.045           # receiver looks forward and up: letter tops point aft, right = aircraft right
                loc = lambda q: np.array([c - h + 2 * h * q[1], bl + hw - 2 * hw * q[0]])
                for a, b in LETTERS[nm]:
                    a, b = loc(a), loc(b)
                    t = (b - a) / np.linalg.norm(b - a)
                    s = np.array([-t[1], t[0]]) * w / 2
                    a, b = a - t * w / 2, b + t * w / 2
                    patch(p, belly_surf, [a - s, b - s, b + s, a + s], 2, 1, 0.012, (0.5, 0.5), 0.01)
            elif nm == 'CENTRE':
                patch(p, belly_surf, [(c - h * 0.55, bl - hw), (c + h * 0.55, bl - hw), (c + h * 0.55, bl + hw), (c - h * 0.55, bl + hw)],
                      3, 3, 0.012, (0.5, 0.5), 0.01)
            else:                   # triangles point at the letter they lead to
                tip, base = (c - h, c + h) if i < 3 else (c + h, c - h)
                patch(p, belly_surf, [(base, bl - hw), (tip, bl - 0.004), (tip, bl + 0.004), (base, bl + hw)], 4, 2, 0.012, (0.5, 0.5), 0.01)
            out.append(p)
    return [back] + out


# ------------------------------------------------------------------ landing gear
def wheel(p, c, r, w, seg):
    prof = [(-w * 0.34, 0.0), (-w * 0.34, r * 0.50), (-w * 0.44, r * 0.56), (-w * 0.5, r * 0.80), (-w * 0.36, r * 0.96),
            (-w * 0.15, r), (w * 0.15, r), (w * 0.36, r * 0.96), (w * 0.5, r * 0.80), (w * 0.44, r * 0.56),
            (w * 0.34, r * 0.50), (w * 0.34, 0.0)]
    cell = ['gear_white'] * 2 + ['rubber'] * 8 + ['gear_white'] * 2
    revolve(p, c, (0, 1, 0), prof, seg, lambda k, t: pal(cell[k]))


def gear(d):
    seg, ts = [28, 16, 10][d], [12, 8, 6][d]
    out = []
    G = S.NOSE_GEAR
    n = Part('gear_nose', 'M_Detail', 'gear_nose')
    zw = S.GROUND_WL + G['tyre_r']
    for s in (1, -1):
        wheel(n, (G['fs'], s * G['track'] / 2, zw), G['tyre_r'], G['tyre_w'], seg)
    tube(n, (G['fs'], 0, G['pivot_wl']), (G['fs'], 0, zw + 0.55), 0.095, seg=ts, uv=pal('gear_white'))
    tube(n, (G['fs'], 0, zw + 0.6), (G['fs'], 0, zw - 0.05), 0.062, seg=ts, uv=pal('alu'))
    tube(n, (G['fs'], -0.26, zw), (G['fs'], 0.26, zw), 0.05, seg=ts, uv=pal('gear_white'))
    tube(n, (G['fs'] + 0.9, 0, G['pivot_wl'] - 0.15), (G['fs'], 0, zw + 0.7), 0.045, seg=ts, uv=pal('gear_white'))
    tube(n, (G['fs'] - 0.13, 0, zw + 0.62), (G['fs'] - 0.13, 0, zw + 0.12), 0.03, seg=ts, uv=pal('gear_white'))
    out.append(n)
    M = S.MAIN_GEAR
    for sg, nm in ((1, 'l'), (-1, 'r')):
        m = Part('gear_main_' + nm, 'M_Detail', 'gear_main_' + nm)
        zw, b = S.GROUND_WL + M['tyre_r'], sg * M['bl']
        for e in (-0.5, 0.5):
            f = M['fs'] + e * M['axle']
            for s in (1, -1):
                wheel(m, (f, b + s * M['track'] / 2, zw), M['tyre_r'], M['tyre_w'], seg)
            tube(m, (f, b - 0.32, zw), (f, b + 0.32, zw), 0.07, seg=ts, uv=pal('gear_white'))
        tube(m, (M['fs'] - M['axle'] / 2, b, zw), (M['fs'] + M['axle'] / 2, b, zw), 0.10, seg=ts, uv=pal('gear_white'))
        tube(m, (M['fs'], b, M['pivot_wl'] + 0.05), (M['fs'], b, zw + 0.75), 0.15, seg=ts, uv=pal('gear_white'))
        tube(m, (M['fs'], b, zw + 0.8), (M['fs'], b, zw), 0.10, seg=ts, uv=pal('alu'))
        tube(m, (M['fs'], b - sg * 1.1, M['pivot_wl'] - 0.1), (M['fs'], b, zw + 0.85), 0.06, seg=ts, uv=pal('gear_white'))
        tube(m, (M['fs'] + 1.0, b, M['pivot_wl'] - 0.05), (M['fs'], b, zw + 0.80), 0.06, seg=ts, uv=pal('gear_white'))
        out.append(m)
    # doors follow the skin and reuse the fuselage paint; dark well liners sit underneath
    well = Part('gear_wells', 'M_Detail')
    k = [8, 4, 2][d]
    for name, (a, b, y0, y1) in DOORS.items():
        for sg, nm in ((1, 'l'), (-1, 'r')):
            q = [(a, sg * y0), (b, sg * y0), (b, sg * y1), (a, sg * y1)]
            patch(well, belly_surf, q, k, k, 0.003, pal('interior'), 0.02)
            p = Part(f'{name}_{nm}', 'M_Fuselage', f'{name}_{nm}')
            patch(p, belly_surf, q, k, k, 0.014, (0, 0), 0.012)
            # paint lookup by position keeps markings continuous across the door
            p.uv = [[belly_uv(p.v[i][0], p.v[i][1]) for i in f] for f in p.f]
            out.append(p)
    out.append(well)
    return out


DOORS = {'door_nose': (6.45, 8.45, 0.012, 0.42), 'door_main': (20.95, 23.85, 0.19, 1.42)}


# ------------------------------------------------------------- antennas and lights
def blade(p, fs, z, up, h, c, bl=0.0):
    s = 1 if up else -1
    x = np.array([0, 0.15, 0.4, 0.7, 1.0])
    y = airfoil(x, 0.14, 0, True) * c
    st = [(0.0, 0.0, 1.0), (h, 0.35 * c, 0.6)]
    A, B = [], []
    for q, sh, k in st:
        f = fs + sh + x * c * k
        A.append(np.stack([f, bl + y * k, np.full(5, z + s * q)], -1))
        B.append(np.stack([f, bl - y * k, np.full(5, z + s * q)], -1))
    uv = np.tile(np.array(pal('hull_dark')), (2, 5, 1))
    p.grid(np.array(A), uv, not up)
    p.grid(np.array(B), uv, up)
    for i in (0, 1):
        p.grid(np.stack([A[i], B[i]]), uv, up if i else not up)


def fittings(d):
    a = Part('antennas', 'M_Detail')
    for fs, h, c in ((10.2, 0.34, 0.42), (16.4, 0.30, 0.36), (27.5, 0.34, 0.42)):
        blade(a, fs, float(_top(fs)) - 0.02, True, h, c)
    for fs, h, c in ((15.72, 0.34, 0.40), (25.6, 0.30, 0.36), (29.4, 0.24, 0.30)):
        blade(a, fs, float(_bot(fs)) + 0.02, False, h, c)
    seg = [14, 8, 6][d]
    revolve(a, (19.4, 0, S.FUS_TOP - 0.05), (0, 0, 1), [(0, 0.42), (0.10, 0.40), (0.19, 0.26), (0.22, 0.0)], seg * 2,
            lambda k, t: pal('hull'))
    for s in (1, -1):               # pitot probes
        q, n = side_surf(s)(4.75, 5.30)
        tube(a, q, q + n * 0.14, 0.022, seg=6, uv=pal('alu'))
        tube(a, q + n * 0.14 + np.array([0.05, 0, 0]), q + n * 0.14 - np.array([0.30, 0, 0]), 0.016, 0.010, seg=6, uv=pal('alu'))
    out = [a]

    def lamp(name, mat, c, r, ax=(0, 0, 1)):
        p = Part(name, mat)
        prof = [(-0.6 * r, 0)] + [(r * math.sin(t), r * math.cos(t)) for t in np.linspace(-0.5, math.pi / 2, 7)]
        revolve(p, c, ax, prof, seg, lambda k, t: (0.5, 0.5))
        out.append(p)
    lamp('beacon_top', 'M_Light_Beacon', (18.2, 0, S.FUS_TOP), 0.10)
    lamp('beacon_bottom', 'M_Light_Beacon', (17.6, 0, S.FUS_BOT), 0.10, (0, 0, -1))
    for s, nm, mat in ((1, 'l', 'M_Light_Red'), (-1, 'r', 'M_Light_Green')):
        q = WING.pos(WING.semi - 0.10, np.array(0.06), True)
        lamp('nav_' + nm, mat, (q[0] - 0.05, s * q[1], q[2] - 0.05), 0.075, (-0.7, s * 0.7, 0))
    lamp('nav_tail', 'M_Light_White', (S.TAIL_FS - 0.02, 0, float(_mid(S.TAIL_FS)) + 0.06), 0.05, (1, 0, 0))
    lamp('tail_flood', 'M_Light_Flood', (S.STAB['qc_mac_fs'] + 3.05, 0, 14.80), 0.055, (1, 0, -0.4))
    return out


# ----------------------------------------------------------------------- assembly
def orient(part):
    """Make each connected shell face outward (positive signed volume, measured from its own middle,
    so that shells with an open end come out right too)."""
    v, faces = part.welded()
    parent = list(range(len(v)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for f in faces:
        for i in f[1:]:
            parent[find(i)] = find(f[0])
    vol, shell = {}, {}
    for f in faces:
        shell.setdefault(find(f[0]), set()).update(f)
    mid = {r: v[sorted(k)].mean(0) for r, k in shell.items()}
    for f in faces:
        r = find(f[0])
        w = v[f] - mid[r]
        for i in range(1, len(f) - 1):
            vol[r] = vol.get(r, 0) + np.dot(w[0], np.cross(w[i], w[i + 1])) / 6
    for n, f in enumerate(faces):
        if vol[find(f[0])] < -1e-9:
            part.f[n] = part.f[n][::-1]
            part.uv[n] = part.uv[n][::-1]
    return part


def build(detail=0):
    d = detail
    parts = [fuselage(d)]
    left = wing(d)
    shift = lambda u: (u[0] + 0.5, u[1])            # right wing uses the right half of the atlas
    parts += left + [p.mirrored(p.name[:-2] + '_r', p.bone if p.bone == 'root' else p.bone[:-2] + '_r', shift) for p in left]
    tail = stabiliser(d)
    parts += tail + [p.mirrored(p.name[:-2] + '_r', p.bone if p.bone == 'stabiliser' else p.bone[:-2] + '_r') for p in tail]
    parts += fin(d)
    for n in S.ENGINES:
        parts += engine(n, d)
    parts += boom(d) + pod(d) + cockpit(d) + pdl(d) + gear(d) + fittings(d)
    skip = ('fan_', 'pdl', 'gear_wells', 'door', 'cockpit_glass', 'pod_glass', 'nacelle_inner', 'cowl')
    for p in parts:
        if not p.name.startswith(skip):
            orient(p)
    return parts
