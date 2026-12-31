"""ACES II ejection seat, F-16 version (30 degree back, centre pull handle), for cockpit.py:  def seat(): import seat_aces; seat_aces.seat(globals())
   Seat coordinates in mm: S(x, v, w) on the back plane SF (x to starboard, v up the back, w towards the pilot); K(x, v, w) on the pan plane PF (x to starboard, v forward, w up).
   Proportions were measured on photographs of the F-16 seat and reduced to 93 %, because the consoles of this cockpit leave 425 mm instead of the real 460."""
import numpy as np, math
from ck_lib import *
import ck_lib
from scipy.interpolate import PchipInterpolator as PC
C = 'F16_Seat'; S1, S2, S3 = (.178, .200, .208), (.105, .120, .127), (.27, .29, .30); X = np.array((1., 0, 0))
QUILT, SAGE, WEB, WEBG, FOIL = (.108, .124, .100), (.024, .025, .027), (.130, .152, .148), (.165, .220, .235), (.55, .55, .53); CHUTE = (.66, .36, .02); BOXK = (.024, .025, .026)          # USAF seat: black covers and parachute container, light grey headrest pads (photo of the 179th Fighter Squadron)
V0, V1, V2, V3 = 498, 597, 806, 870           # headrest: lower end of the funnel, pads from, to, top of the frame
HB, HS, HC = 124, 186, 146                    # half widths: headrest box, seat back, back cushion
BS = 196                                      # half width of the bucket
B = SF = PF = screw = strip_tube = None

# ------------------------------------------------------------------ helpers
def S(x, v, w): return at(SF, -x, v, w)
def K(x, v, w): return at(PF, x, v, w)
def side(s, x, F=None):
    """outer face of a side at half width x (s = 1 starboard, -1 port); outline coordinates (s*w, v) on the back"""
    return frame(S(s*x, 0, 0), SF[:3, 2]*s, SF[:3, 1])
def kside(s, x): return frame(K(s*x, 0, 0), PF[:3, 1]*s, PF[:3, 2])                       # outline coordinates (s*v, w)
def level(v): return frame(S(0, v, 0), SF[:3, 2], SF[:3, 0])                                # plane across the seat, normal up the back; coordinates (w, -x)
def ccw(o): o = np.asarray(o, float); a = o[:, 0]@np.roll(o[:, 1], -1)-o[:, 1]@np.roll(o[:, 0], -1); return o if a > 0 else o[::-1]
def plate(g, F, o, h, b=.8, s=1, rad=0, w0=0., **k):
    """sheet from an outline of any direction, mirrored with s, corners rounded with rad"""
    o = np.asarray(o, float)*[s, 1]
    if rad: q = fillet(np.vstack([(o[0]+o[-1])/2, o, (o[0]+o[-1])/2]), rad, 4); o = q[:-1]
    prism(g, F, ccw(o), h, b, w0, base=True, **k)
def solid(g, R, smooth=True, caps=True, wear=None):
    """closed skin over rings of points in any direction; wear = one value per ring point"""
    R = np.asarray(R, float); m, n = R.shape[:2]; f = bridge(m, n); P = R.reshape(-1, 3)-R.mean((0, 1)); t = np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]]; vol = np.einsum('ij,ij->', P[t[:, 0]], np.cross(P[t[:, 1]], P[t[:, 2]])); wr = 0. if wear is None else np.tile(np.asarray(wear, float)[::1 if vol > 0 else -1], m); loftr(g, R if vol > 0 else R[:, ::-1], caps, wr, smooth)
def loft(g, rows, T=None, **k): T = T or S; solid(g, [[T(x, v, w) for x, w in o] for v, o in rows], **k)      # rows [(v, [(x, w)...])...]
def surf(g, XX, VV, WW, T=None, **k):
    """height field seen from the pilot; x must fall along the second axis (rise on the pan)"""
    F = SF if T is None else PF; P = np.stack([-XX if T is None else XX, VV, WW], -1); grid(g, TF(F, P.reshape(-1, 3)).reshape(*P.shape), **k)
def rivets(g, F, P, r=2.1): [lathe(g, sub(F, u, v, 0), [(r, 0), (r*.86, r*.32), (r*.45, r*.5)], 7) for u, v in P]
def waves(seed, sc, n=10):
    """smooth noise about -1..1 from plane waves; sc = wavelength in mm"""
    r = np.random.default_rng(seed); d = r.normal(size=(n, 2)); d *= (TAU/sc*r.uniform(.6, 1.7, n)/np.linalg.norm(d, axis=1))[:, None]; p = r.uniform(0, TAU, n); return lambda a, b, ka=1., kb=1.: sum(np.sin(a*ka*d[i, 0]+b*kb*d[i, 1]+p[i]) for i in range(n))/math.sqrt(n/2)*.6
def puff(x, seams, k=.55):
    """0 at the seams, 1 in the middle of each roll"""
    x = np.asarray(x, float); i = np.clip(np.searchsorted(seams, x)-1, 0, len(seams)-2); q = np.asarray(seams, float); t = np.clip((x-q[i])/(q[i+1]-q[i]), 0, 1); return np.abs(np.sin(t*math.pi))**k
seam = lambda x, c, w: np.exp(-((x-c)/w)**2)
def strap(g, P, w, up, n=40, t=1.8, c=WEB): g.use('Webbing', c); sweep(g, spl(P, n), rsec(w, t, .6, 1), up=up, uvl=1.)
def buckle(g, F, w=52, h=36, c=(.46, .46, .44)): g.use('Metal', c, .3); ring(g, F, rr(w, h, 5, 4), rr(w-13, h-17, 3, 4), 4, 1.2, 0); prism(g, F, rr(w-10, 6.5, 2.5, 3), 6, 1.6); g.use('Metal', (.20, .20, .20), .35); prism(g, sub(F, 0, -h/2-4), rr(w*.62, 17, 4, 4), 6, 1.8)
def mats():
    M = ck_lib.MATS
    if 'Seat quilt' in M: return
    for key, atlas in (('Seat paint', None), ('Seat paint B', 'labels_b')):                          # clean gull grey enamel: little mottling, bare metal on worn edges, dust on what faces up
        n = new(key); c = n.attr('col'); a, b = n.noise(150., 5.), n.noise(7., 4.); v = n.ss(b, .3, .7, .94, 1.05); col = n.mix(1., c.outputs['Color'], n('ShaderNodeCombineColor', {0: v, 1: v, 2: v}).outputs[0], 'MULTIPLY'); ch = n.ss(n.m('ADD', n.m('MULTIPLY', n.attr('wear').outputs['Fac'], .50), n.m('MULTIPLY', a, .80)), .84, .88); scr = n.m('MULTIPLY', n.ss(n.noise(70., 4., (1., 7., 1.)), .74, .76), .25); ch = n.m('MAXIMUM', ch, scr)
        nz = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]; col = n.mix(n.m('MULTIPLY', n.ss(nz, .3, 1.), n.ss(n.noise(24., 5.), .40, .75, .0, .06)), col, (.26, .24, .20)); col = n.mix(ch, col, (.42, .42, .41)); I = {}
        if atlas: t = n.img(ck_lib.TX+atlas+'.png'); col = n.mix(n.m('MULTIPLY', t.outputs[1], n.ss(a, .22, .40, .70, 1.)), col, t.outputs[0])
        bp = n('ShaderNodeBump', {'Strength': .10, 'Distance': .0004, 'Height': n.noise(1100., 2.)}).outputs[0]; bp = n('ShaderNodeBump', {'Strength': .35, 'Distance': .0010, 'Height': n.noise(16., 2.), 'Normal': bp}).outputs[0]; n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': n.m('ADD', c.outputs['Alpha'], n.ss(b, .3, .7, -.05, .05)), 'Metallic': n.m('MULTIPLY', ch, .7), 'Specular IOR Level': .42, 'Normal': bp}).outputs[0])
    n = new('Seat quilt'); c = n.attr('col'); P = n('ShaderNodeTexCoord').outputs['Object']; b = n.noise(26., 5.); rip = [n.m('POWER', n('ShaderNodeTexWave', {'Vector': P, 'Scale': 260., 'Distortion': .3}, bands_direction=d).outputs[1], 14.) for d in 'XZ']; h = n.m('ADD', n.m('MULTIPLY', n.m('ADD', *rip), .10), n.m('ADD', n.m('MULTIPLY', n.noise(110., 4., (1., .5, .5)), 1.6), n.m('MULTIPLY', n.noise(1500., 2.), .22)))
    col = n.mix(1., c.outputs['Color'], n('ShaderNodeCombineColor', {0: (v := n.ss(b, .25, .75, .92, 1.07)), 1: v, 2: v}).outputs[0], 'MULTIPLY'); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .74, 'Specular IOR Level': .32, 'Sheen Weight': .18, 'Sheen Roughness': .45, 'Normal': n('ShaderNodeBump', {'Strength': .55, 'Distance': .0012, 'Height': h}).outputs[0]}).outputs[0])
    n = new('Seat fur'); c = n.attr('col'); b = n.noise(34., 5.); h = n.m('ADD', n.m('MULTIPLY', n.noise(190., 5., None, .7), 1.8), n.noise(900., 3.)); col = n.mix(n.ss(b, .3, .75), c.outputs['Color'], (.046, .046, .050)); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .95, 'Specular IOR Level': .10, 'Sheen Weight': .35, 'Sheen Roughness': .6, 'Sheen Tint': (.5, .5, .52, 1), 'Normal': n('ShaderNodeBump', {'Strength': .9, 'Distance': .004, 'Height': h}).outputs[0]}).outputs[0])
    n = new('Seat pad'); c = n.attr('col'); b = n.noise(30., 5.); h = n.m('ADD', n.noise(900., 2.), n.m('MULTIPLY', n.noise(60., 3.), 1.5)); n.out(n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(n.m('MULTIPLY', n.ss(b, .45, .85), .025), c.outputs['Color'], (.20, .19, .18)), 'Roughness': n.ss(b, .3, .7, .60, .64), 'Specular IOR Level': .30, 'Normal': n('ShaderNodeBump', {'Strength': .20, 'Distance': .0004, 'Height': h}).outputs[0]}).outputs[0])

# ------------------------------------------------------------------ headrest: the recovery parachute container and its frame
def cradle(x, v):
    """depth of the grey shell behind the pads: a flat hollow in the middle, sides that come forward, the top curving out to the arch, the funnel below"""
    x = np.abs(x); t = np.clip((V1-v)/(V1-V0), 0, 1); xc = np.where(v < V1, 14+60*t, 43.); wc = -14-34*t; wo = 12-5*t; w = np.where(x < xc, wc, wc+(wo-wc)*np.clip((x-xc)/(108-xc), 0, 1)); q = np.clip((v-V2)/(850-V2), 0, 1); return w+(28-w)*q**1.7
def headrest():
    g = Geo('Seat headrest', C); g.use('Seat paint', S1, .5)
    for s in (-1, 1):
        loft(g, [(v, [(s*x, w) for x, w in ((HB, -64), (HB, wf-10), (HB-1.5, wf-3.5), (HB-6, wf), (HB-13, wf-1), (HB-16, wf-5), (HB-16, -64))]) for v, wf in ((V0, -4), (530, 9), (565, 23), (V1, 33), (640, 38), (850, 38), (864, 36), (V3, 29))], wear=(0, .4, .9, .5, .2, 0, 0))
        F = side(s, HB); plate(g, F, [(-52, 520), (-52, 858), (-30, 866), (-8, 850), (-8, 560), (-22, 528)], 6, 1.6, s, 5); rivets(g, sub(F, 0, 0, 6), [(s*-44, v) for v in range(545, 860, 28)], 1.9); rivets(g, F, [(s*a, v) for v in range(510, 600, 17) for a in (-58, -2 if v > 560 else -18)], 1.9)
        n_ = frame(S(s*(HB-7), 0, 0), SF[:3, 0], SF[:3, 1]); rivets(g, n_, [], 1.8)
    xs = np.r_[108, 92, 76, 60, 44, 42, 28, 14, 0]; xs = np.r_[xs, -xs[-2::-1]]; vs = np.r_[np.linspace(V1, V2, 5), np.linspace(V2, 850, 13)[1:]]; XX, VV = np.meshgrid(xs, vs); surf(g, XX, VV, cradle(XX, VV+.01))
    t = np.linspace(0, 1, 7); fx = lambda q: np.r_[108, 100, 14+60*q, 7+30*q, 0]; XX = np.array([np.r_[a := fx(q), -a[-2::-1]] for q in t]); VV = np.repeat(V1-(V1-V0)*t[:, None], XX.shape[1], 1); surf(g, XX[::-1], VV[::-1], cradle(XX, VV)[::-1], smooth=False)
    prism(g, sub(SF, 0, V1, -15), rr(214, 4, 1.5, 2), 3.2, .8); loft(g, [(V0-26, [(-108, -62), (108, -62), (108, -18), (74, -50), (-74, -50), (-108, -18)]), (V0, [(-108, -62), (108, -62), (108, 4), (74, -49), (-74, -49), (-108, 4)])], smooth=False)
    for s in (-1, 1): Q = frame(S(s*96, 548, cradle(96, 548)+.4), SF[:3, 0], SF[:3, 1]); rivets(g, Q, [(0, a) for a in (-36, -18, 0, 18, 36)], 2.)
    # arched front bracket
    a = np.array([(0, 851, 868), (16, 850, 867), (36, 842, 860), (54, 832, 851), (70, 825, 847), (84, 816, 852), (95, 807, 861), (104, 799, 868), (HB-6, 799, 869)], float); a = np.vstack([a[:0:-1]*[-1, 1, 1], a]); q = np.linspace(0, len(a)-1, 57); a = PC(np.arange(len(a)), a)(q)
    solid(g, [[S(x, lo, 24), S(x, lo+.6, 33.5), S(x, lo+2.6, 35), S(x, hi-3, 35), S(x, hi-.8, 33), S(x, hi, 30), S(x, hi, 8), S(x, hi-6, 8)] for x, lo, hi in a]); Q = frame(S(0, 0, 35), SF[:3, 0], SF[:3, 1]); g.use('Metal', (.34, .35, .35), .4); rivets(g, Q, [(0, 859), (-58, 839), (58, 839), (-100, 834), (100, 834)], 2.9)
    XX, WW = np.meshgrid(np.linspace(118, -118, 25), (10, -30, -64)); g.use('Seat paint', S1, .5); grid(g, np.array([[S(x, np.interp(abs(x), (0, 36, 70, 95, 118), (867, 859, 846, 860, 868)) if w > 0 else 864, w) for x, w in zip(r, q)] for r, q in zip(XX, WW)]), flip=True)
    # pads: two flat black panels, tilted towards each other
    g.use('Seat pad', (.285, .290, .275), .55)
    for s in (-1, 1):
        F = sub(SF, -s*76.5, (V1+V2)/2+1, 1.0, ry=s*19); prism(g, F, rr(67, V2-V1-6, 7, 5), 19.5, 4, levels=[(0, 1.5, 0), (1.5, 0, 0), (14.5, 0, 0), (17.3, .8, 0), (18.9, 2.4, 0), (19.5, 5, 0)], base=True)
        g.use('Seat paint', S2, .5); prism(g, sub(F, 0, -(V2-V1)/2+2, -1), rr(60, 5, 2, 2), 16, 1); g.use('Seat pad', (.285, .290, .275), .55)
    # pitot arms: folded down along the sides of the headrest, they swing out only when the seat fires
    for s in (-1, 1):
        x = HB+7; F = side(s, HB+1); g.use('Metal', (.20, .20, .20), .42); lathe(g, sub(F, s*-34, 846, 0), [(12, -2), (12, 9), (10.5, 10.5), (5.5, 10.5), (5.5, 13), (0.1, 13.4)], 24); g.use('Seat paint', (.030, .031, .033), .45)
        P = spl([S(s*(x+4), 846, -34), S(s*(x+5), 815, -36), S(s*(x+6), 770, -41), S(s*(x+7), 730, -47), S(s*(x+8), 702, -50)], 30); sweep(g, P, rsec(11, 22, 3.5, 4), up=SF[:3, 2]*1000, scale=np.interp(np.linspace(0, 1, 30), (0, .3, 1), (1., .95, .72)))
        Q = sub(SF, -s*(x+9), 694, -58); lathe(g, Q, [(8.6, 0), (10.3, 2.2), (10.3, 31), (9.5, 33), (7.3, 33)], 28, base=True, cap=False); g.use('Seat paint', (.006, .006, .006), .7); lathe(g, Q, [(7.3, 33), (7.0, 10)], 28); g.use('Rubber', (.016, .016, .017), .45); tube(g, [S(s*(x+8), 700, -60), S(s*(x+9), 740, -66), S(s*(x+8), 800, -72), S(s*(HB+2), 838, -84)], 4.6, 10, 24)
        g.use('Metal', (.36, .37, .37), .4); prism(g, sub(F, s*-46, 742, 5), rr(9, 30, 2, 3), 14, 1.5, base=True)
    # strap exit
    F = sub(SF, 0, 579, cradle(0, 579)+.3, rx=19); g.use('Metal', (.34, .35, .35), .35); ring(g, F, rr(66, 21, 8, 5), rr(54, 11, 5, 5), 3.4, 1., 1.); g.use('Seat paint', (.006, .006, .006), .8); prism(g, F, rr(55, 12, 5, 5), .5, 0.)
    # ---- container behind the frame
    g = Geo('Seat parachute container', C); g.use('Seat paint', BOXK, .55); prism(g, side(1, 118), ccw([(-60, 502), (-262, 502), (-262, 806), (-240, 846), (-60, 862)]), 236, 2.5, -236, base=True)
    for s in (-1, 1):
        F = side(s, 118); g.use('Seat paint', BOXK, .55); plate(g, F, [(-62, 690), (-96, 690), (-140, 852), (-62, 860)], 3, 1, s); rivets(g, F, [(s*-72, v) for v in range(580, 690, 18)]+[(s*a, 694) for a in range(-250, -100, 18)], 1.9); rivets(g, sub(F, 0, 0, 3), [(s*(-70-(v-690)*.30), v+4) for v in range(700, 850, 24)]+[(s*-68, v) for v in range(700, 850, 24)], 1.9)
        g.use('Seat paint', SOOT, .55); plate(g, F, [(-112, 700), (-252, 700), (-252, 790), (-232, 826), (-146, 838)], 4, 1.2, s, 4); g.use('Rubber', (.016, .016, .017), .45); tube(g, [S(s*125, 716, -122), S(s*126, 830, -152)], 6.5, 12); tube(g, [S(s*125, 712, -130), S(s*125, 712, -246)], 5.5, 12); g.use('Metal', (.42, .42, .41), .35); [lathe(g, sub(F, s*a, v, 4), [(4, 0), (4, 2), (2.6, 3)], 10) for a, v in ((-240, 780), (-240, 730), (-168, 822), (-218, 816))]
        WH = (222, 222, 214); L = B.label(76, 50, .8); L.text(0, 12, 'PARACHUTE PACKING', 6.6, WH); L.text(0, 3, '& INSPECTION DATA', 6.6, WH); L.line([(-34, -5), (34, -5)], .5, WH); L.text(0, -14, 'DO NOT OPEN IN COCKPIT', 4.6, WH); g.use('Seat paint B', (.026, .027, .029), .55); prism(g, sub(F, s*-190, 752, 4, rz=-s*9), rr(76, 50, 2, 2), .6, .1, uvf=L.uvf)
        g.use('Webbing', (.10, .14, .10)); sweep(g, spl([S(s*123.5, 812, -196), S(s*126, 796, -198), S(s*124, 780, -206), S(s*124.5, 762, -204)], 14), rsec(13, 1.6, .5), up=SF[:3, 0]*-s*1000, uvl=1)
    g.use('Seat paint', S1, .5); R_ = frame(S(0, 0, -262), X, SF[:3, 1]); plate(g, R_, [(-117, 505), (117, 505), (117, 752), (100, 778), (-100, 778), (-117, 752)], 5, 1.2); g.use('Seat paint', S2, .5); [prism(g, sub(R_, u, 628, 5), rr(12, 210, 3), 5, 1.4) for u in (-86, 0, 86)]; [prism(g, sub(R_, 0, v, 5), rr(220, 10, 3), 4, 1.2) for v in (520, 700)]; rivets(g, sub(R_, 0, 0, 5), [(u, v) for u in (-113, 113) for v in range(520, 745, 22)], 1.9)
    cover(g)
def cover(g):
    """green fabric cover, arched over the top of the container and laced down at the rear corners"""
    mid = PC(np.linspace(0, 1, 9), np.array([(24, 862), (15, 898), (-14, 919), (-62, 928), (-125, 922), (-185, 901), (-236, 863), (-268, 810), (-280, 742)], float)); edge = PC(np.linspace(0, 1, 9), np.array([(20, 857), (11, 864), (-14, 867), (-62, 868), (-125, 866), (-185, 852), (-236, 826), (-266, 786), (-279, 738)], float))
    a = np.r_[-np.linspace(1.9, 1.06, 9), np.sin(np.linspace(-math.pi/2, math.pi/2, 41)), np.linspace(1.06, 1.9, 9)][::-1]; t = np.linspace(0, 1, 60); AA, TT = np.meshgrid(a, t); q = np.clip(np.abs(AA), 0, 1); d = np.clip(np.abs(AA)-1, 0, 1)/.9; f = (1-q**2.5)**.72; M, E_ = mid(TT), edge(TT); w, v = np.moveaxis(E_+(M-E_)*f[..., None], -1, 0)
    fall = np.interp(TT, (0, .28, .48, .70, .88, 1), (3, 8, 16, 14, 8, 3)); v = v-d*fall; nz, n2 = waves(3, 46), waves(4, 17); r = .35+.65*q**2; tie = 1-.8*np.exp(-((q-.42)/.05)**2); up = np.interp(TT, (0, .55, 1), (1, .8, 0)); g_ = 1.6*np.sin(AA*52+2.2*nz(AA*60, TT*330))*np.exp(-TT/.16)*(q < 1); rough = (2.9*nz(AA*120, TT*330, 1., .55)+1.3*n2(AA*120, TT*330, .5, 1.))*r*tie+g_; x = AA.clip(-1, 1)*(121+1.5*d+np.where(d > 0, 1.3*nz(TT*330, d*90), 0)); v = v+rough*up; w = w-rough*(1-up)*.8
    hi = np.interp(np.abs(x), (0, 16, 36, 54, 70, 84, 95, 104, 118), (868, 867, 860, 851, 847, 852, 861, 868, 869)); v = v-np.exp(-(TT/.07)**2)*np.maximum(0, v-(hi-6))          # the front edge is tucked behind the bracket, no gap
    g.use('Seat quilt', SAGE, .8); grid(g, TF(SF, np.stack([-x, v, w], -1).reshape(-1, 3)).reshape(*x.shape, 3)[:, ::-1], flip=True)
    P = lambda a_, t_, h: S(121*a_, *((lambda e, m, f_: (e+(m-e)*f_)+np.array([-h*(t_ > .8), h])[[0, 1]])(edge(t_), mid(t_), (1-abs(a_)**2.5)**.72))[::-1])
    for s in (-1, 1): g.use('Webbing', (.035, .036, .038)); sweep(g, np.array([P(s*.42, q, 1.2) for q in np.linspace(.03, .97, 44)]), rsec(15, 1.4, .5), up=[SF[:3, 1]*1000*c1+SF[:3, 2]*-1000*c2 for c1, c2 in zip(np.linspace(1, .15, 44), np.linspace(0, 1, 44))], uvl=1)

# ------------------------------------------------------------------ seat back
def pouches(g):
    """fabric covers over the boxes on top of the side panels"""
    for s in (-1, 1):
        n1, n2 = waves(11+s, 38), waves(21+s, 15); R = []; m = 72
        for i, t in enumerate(np.linspace(0, 1, 46)):
            e = min(1., max(0., 1-abs(2*t-1)**16))**.40; w = -30-t*218; a = np.linspace(0, TAU, m, endpoint=False); cx, sx = np.cos(a), np.sin(a); k = .24; hx, hv = (HS+4-HB-6)/2, 61; x = np.sign(cx)*np.abs(cx)**k*hx; v = np.sign(sx)*np.abs(sx)**k*hv; e2 = .55+.45*e; top = 622-6*t
            wk = (1.9*n1(a*42, t*218, 1., .7)+.9*n2(a*42, t*218))*np.where(cx > .5, .45, 1.); out = np.clip(cx*2, -1, 1); R.append([S(s*(HB+6+hx+(x+wk*np.sign(cx)*abs(cx)**.3*(cx > -.2))*e2), top+(v+wk*np.sign(sx)*abs(sx)**.3)*e2, w+.8*n2(x_, v_)*(e < .99)) for x_, v_, x, v, wk, cx, sx in zip(x, v, x, v, wk, cx, sx)])
        g.use('Seat quilt', SAGE, .8); solid(g, R); F = side(s, HS+4.5)
        g.use('Seat quilt', (.040, .041, .043), .8); prism(g, sub(F, s*-228, 616, .2, rz=s*2), rr(17, 104, 4, 3), 2.2, .5); L = B.label(44, 40, .8); L.text(0, 8, 'RISER  COVER', 4.6, (214, 214, 206)); L.text(0, -6, 'STOW FLAT\nCLOSE FLAP', 4.2, (214, 214, 206)); g.use('Seat paint B', (.026, .027, .029), .75); prism(g, sub(F, s*-86, 630, .4), rr(44, 40, 4, 3), 1.6, .4, uvf=L.uvf)
        g.use('Seat paint', S1, .5); plate(g, level(684), [(-28, 112), (-50, HS-6), (-262, HS+1), (-262, 112)], 2.4, .8, 1) if s < 0 else plate(g, level(684), [(-28, -112), (-50, -HS+6), (-262, -HS-1), (-262, -112)], 2.4, .8, 1)
def back():
    g = Geo('Seat structure', C)
    for s in (-1, 1):
        F = side(s, HS); L = B.label(166, 712, .55); uv = lambda p: L.uvf(p-np.array([s*-179., 203.])); t = lambda w, v, tx, z, c=LK, **k: L.text(s*(w+179), v-203, tx, z, c, **k); box_ = lambda w, v, a, b, wd, c, f, r: L.rect(s*(w+179), v-203, a, b, wd, c, f, r)
        # lettering of the side panel: serial, sticker, small cautions
        t(-196, 520, '01624' if s > 0 else 'L H', 21 if s > 0 else 12); box_(-196, 484, 38, 27, .1, LK, (226, 226, 220), 1.5); x0 = s*(-196+179); L.poly([(x0-19, 484-203+13.5), (x0+19, 484-203+13.5), (x0+19, 484-203+9), (x0-10, 484-203+4), (x0-19, 484-203-10)], (200, 40, 30)); t(-193, 479, 'WARNING', 4.4, LR); t(-193, 473, 'SEE MANUAL', 3.2); t(-180, 300, 'NO  HAND  HOLD', 5.); t(-150, 60, 'INSPECT  SEALS', 4.4)
        g.use('Seat paint B', S1, .5); plate(g, F, [(-258, -152), (-258, 556), (-100, 556), (-100, -152)], 3, 1, s, 0, -3., uvf=uv); g.use('Seat paint', S1, .5); at3 = sub(F, 0, 0, 0)
        prism(g, sub(at3, s*-179, 418), rr(146, 9, 4, 4), 3.4, 2.6); plate(g, at3, [(-256, 548), (-102, 548), (-102, 556), (-256, 556)], 5, 1.6, s); [prism(g, sub(at3, s*-179, v), rr(150, 10, 4, 4), 3, 2.2) for v in (190, 20)]; plate(g, at3, [(-256, -100), (-256, 175), (-240, 175), (-240, -100)], 2.5, 1, s)
        rivets(g, at3, [(s*a, v) for v in range(-130, 550, 22) for a in (-252, -106) if abs(v-418) > 8]+[(s*a, v) for a in range(-238, -110, 18) for v in (432, 404, 205, 175, 35, 5)], 1.8)
        g.use('Seat paint', (.006, .006, .006), .7); [prism(g, sub(at3, s*w, v), rr(6, 12, 3, 4), .3, 0) for w, v in ((-134, 500), (-150, 498), (-134, 356), (-150, 354))]; g.use('Seat paint', S1, .5)
        # front flange: turns inwards from the side panel to the edge of the cushion
        h = lambda v: np.interp(v, (-110, 60, 556), (-24, -15, -13)); loft(g, [(v, [(s*x, w) for x, w in ((HS, -101), (HS-3, -94), (HC+8, h(v)-7), (HC+5, h(v)-1.5), (HC+2.5, h(v)), (HC, h(v)-1.5), (HC-.5, -60), (HC+2.5, -60), (HC+3.2, h(v)-8), (HS-3, -103))]) for v in np.linspace(-110, 556, 9)], wear=(.7, 0, 0, .6, .95, .4, 0, 0, 0, 0))
        a = nrm(S(s*(HC+4), 0, -14)-S(s*HS, 0, -101)); Fl = lambda q, v: frame(S(s*(HS+(HC+4-HS)*q), v, -101+(87)*q+(h(v)+14)*q), a*s, SF[:3, 1]); [rivets(g, Fl(q, v), [(0, 0)], 2.) for v in range(-95, 550, 19) for q in ((.16, .84) if (v//19) % 2 else (.16, .62))]
        plate(g, level(553), [(-14, -s*(HC-26)), (-14, -s*(HC+3)), (-101, -s*HS), (-258, -s*HS), (-258, -s*112), (-64, -s*112)], 3, .8, 1); g.use('Metal', (.40, .40, .39), .4)
        # rollers on the rear edge
        for v in (-95, 175, 470): g.use('Seat paint', S2, .45); plate(g, side(s, HS-9), [(-250, v-26), (-250, v+26), (-280, v+13), (-280, v-13)], 8, 1.2, s, 5); g.use('Metal', (.52, .52, .50), .3); lathe(g, side(s, HS-12)@np.array([[1, 0, 0, s*-274], [0, 1, 0, v], [0, 0, 1, 0], [0, 0, 0, 1.]]), [(9, -9), (15, -8), (16, -6.5), (16, 6.5), (15, 8), (9, 9), (9, 5), (4, 5), (4, 7)], 28, base=True)
        g.use('Seat paint', S1, .5)
    prism(g, sub(SF, 0, 176), rr(2*HC-2, 644, 6), 4, 1, -62, base=True); Rb = frame(S(0, 0, -258), X, SF[:3, 1]); [prism(g, sub(Rb, 0, v), rr(366, 34, 4), 26, 2, -26, base=True) for v in (-126, 60, 300, 470)]; [prism(g, sub(Rb, 0, v, 0), rr(200, 12, 3), 6, 1.4) for v in (300, 470)]; rivets(g, Rb, [(u, v+a) for v in (-126, 60, 300, 470) for u in range(-170, 171, 20) for a in (-11, 11)], 1.8)
    pouches(Geo('Seat fabric covers', C)); datarec(Geo('Seat equipment', C))
BK = PC([-150, -100, -60, -30, 0, 30, 60, 90, 120, 180, 210, 240, 330, 390, 450, 480, 500], [-32, -31, -31, -28, -23, -20, -19, -12, -8, -10, -12, -14, -16, -16, -15, -13, -13])          # front of the used back cushion: 2 to 4 mm behind the seated pilot
def cushions():
    g = Geo('Seat cushions', C); vb, vt = -168, 494; m, n = 178, 121; u = np.linspace(1, -1, n); u = np.sign(u)*(1-(1-np.abs(u))**1.45); vv = np.linspace(0, 1, m); XX, VV = np.meshgrid(u*HC, vb+(vt-vb)*vv); ax = np.abs(XX)
    top = VV > 428; row = np.where(top, puff(VV, [428, vt+16], .5), puff(VV, [vb-60, 428], .10)); lo = puff(ax, [-22, 22, 63, 104, HC+14], .50); hi = puff(ax, [-60, 60, HC+14], .36); ph = np.where(top, hi, lo)
    side_row = np.where(ax > 104, 1-.85*seam(VV, 352, 5)-.85*seam(VV, 120, 5), 1.); H = 19*(ph*np.minimum(row, side_row)-1)+np.where(ax > 104, 6*np.sin(np.clip((ax-104)/(HC-104), 0, 1)*math.pi)*np.interp(VV, (-60, 60), (.4, 1)), 0)
    n1, n2, n3 = waves(31, 26), waves(32, 70), waves(33, 13); near = 1-ph; H += (1.5*n1(XX, VV, .35, 1.)*(.15+near)+.9*n2(XX, VV)+.8*n3(XX, VV, .3, 1.)*near)
    r = 20.; dx, dv = np.maximum(ax-(HC-r), 0), np.maximum(np.maximum(vb+r-VV, VV-(vt-r)), 0); d = np.clip(r-np.hypot(dx, dv), 0, r)/r; e = np.sqrt(np.clip(1-(1-d)**2, 0, 1)); W = -60+(BK(VV)+60+H)*e; out = np.hypot(dx, dv) > r; k = np.where(out, r/np.maximum(np.hypot(dx, dv), 1e-6), 1.); XX = np.sign(XX)*(np.minimum(ax, HC-r)+dx*k); cv = np.clip(VV, vb+r, vt-r); VV = cv+(VV-cv)*k
    g.use('Seat quilt', QUILT, .8); surf(g, XX, VV, W)
    q = np.array([(x, v) for x, v in fillet([(0, vb), (HC, vb), (HC, vt), (-HC, vt), (-HC, vb), (0, vb)], 20, 8)]); P = np.array([S(x*.987, vb+(v-vb)*.995+1, BK(np.clip(v, vb, vt))-19) for x, v in q]); P = P[np.r_[0, 1+np.flatnonzero(np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-4)]]; dn = [P[0]]
    for a, b in zip(P[:-1], P[1:]): k = max(1, int(np.linalg.norm(b-a)/.02)); dn += [a+(b-a)*i/k for i in range(1, k+1)]
    g.use('Seat quilt', tuple(q*.8 for q in QUILT), .8); sweep(g, np.array(dn[:-1]), csec(2.6, 8), up=SF[:3, 2]/mm, closed=True)
    pan(g)
PN = PC([-120, -90, -60, -30, 0, 30, 60, 90, 120, 150, 200, 240, 275], [-14, -30, -50, -63, -67, -60, -51, -42, -35, -30, -28, -28, -29])          # sheepskin on the pan: hollow under the pilot
def hpan(x, v):
    """height of the pan cushion in PF and its distance from the edge"""
    x = np.abs(x); d = np.minimum(np.minimum(186-x, 268-v), v+112); cx, cv = np.maximum(x-150, 0), np.maximum(v-232, 0); d = np.where((cx > 0) & (cv > 0), np.minimum(d, 36-np.hypot(cx, cv)), d); nx, nv = 46-x, v-168; ins = np.maximum(-nx, -nv); d = np.minimum(d, np.where((nx > 0) & (nv > 0), ins, np.hypot(np.maximum(-nx, 0), np.maximum(-nv, 0)))); e = np.sqrt(np.clip(1-(1-np.clip(d/22, 0, 1))**2, 0, 1)); base = PN(v)+np.interp(x, (0, 110, 150, 186), (0, 0, 6, 22))*np.interp(v, (-60, 60, 120), (1, .6, .15)); fl = np.interp(v, (150, 215), (-96, -74)); return fl+(base-fl)*e, d
def pan(g):
    g.use('Seat fur', (.0145, .0145, .0165), .9); xs, vs = np.linspace(-190, 190, 128), np.linspace(-114, 270, 128); XX, VV = np.meshgrid(xs, vs); W, d = hpan(XX, VV); n1, n2, n3 = waves(41, 62), waves(42, 21), waves(43, 11); W = W+np.clip(d/12, 0, 1)*(1.8*n1(XX, VV)+1.7*n2(XX, VV)+1.0*n3(XX, VV)-3); surf(g, XX, VV, W, PF)
    # pile: small bent tufts
    r = np.random.default_rng(44); N_ = 40000; x, v = r.uniform(-187, 187, N_), np.r_[r.uniform(-92, 269, N_-6000), r.uniform(240, 269, 6000)]; w, d = hpan(x, v); k = d > .4; x, v, w, d = x[k], v[k], w[k], d[k]; n = len(x); gx, gv = (hpan(x+1, v)[0]-w), (hpan(x, v+1)[0]-w); nr = np.c_[-gx, -gv, np.ones(n)]; nr /= np.linalg.norm(nr, axis=1)[:, None]; a = 2.2*n1(x, v)+r.normal(0, .8, n); t = np.c_[np.cos(a), np.sin(a), np.zeros(n)]; t -= nr*(t*nr).sum(1)[:, None]; b = np.cross(nr, t); L = r.uniform(4.5, 8.5, n)[:, None]; hw = r.uniform(.45, 1.0, n)[:, None]; o = np.c_[x, v, w-4.]
    p1, p2 = o+nr*L*.70+t*L*.25, o+nr*L*.92+t*L*.85; V = np.stack([o-b*hw, o+b*hw, p1-b*hw*.8, p1+b*hw*.8, p2], 1).reshape(-1, 3); i = np.arange(n)[:, None]*5; g.add(TF(PF, V), [i+np.array([[0, 1, 3, 2]]), i+np.array([[2, 3, 4]])], 0., None, True)

# ------------------------------------------------------------------ equipment on the sides of the back
def datarec(g):
    """port: data recorder box, emergency oxygen bottle with its hose; starboard: hoses, gas fittings"""
    F = side(-1, HS); L = B.label(104, 78, .9); L.rect(0, 0, 80, 62, .1, LR, (214, 58, 24), 1); L.rect(-13, 12, 38, 32, .1, LK, (240, 192, 36), .5); L.text(-13, 20, 'CAUTION', 6., LK); L.text(-13, 9, 'EXPLOSIVE\nCARTRIDGE\nINSIDE', 4., LK); L.text(18, -20, 'DATA RECORDER', 4.4, (236, 236, 230)); Q = sub(F, 150, 506, 0, rz=-5); g.use('Seat paint B', S3, .45); prism(g, Q, rr(108, 82, 5, 4), 34, 3, 1, uvf=L.uvf); g.use('Metal', (.45, .30, .24), .4); rivets(g, sub(Q, 0, 0, 35), [(a*46, b*34) for a in (-1, 1) for b in (-1, 1)], 3.); g.use('Seat paint', S3, .45); prism(g, sub(Q, 40, -34, 0), rr(40, 24, 4, 3), 40, 2)
    ax = lambda x, v, w, tilt=0: frame(S(x, v, w), X, np.cross(SF[:3, 1], X))                       # lathe axis up the back
    g.use('Seat paint', (.045, .235, .018), .28); lathe(g, ax(-212, 258, -196), [(8, 0), (17, 4), (22.5, 12), (23.5, 20), (23.5, 176), (22.5, 186), (17, 195), (8, 200), (1, 201)], 32, base=True); g.use('Metal', (.52, .42, .22), .35); lathe(g, ax(-207, 236, -196), [(6, 0), (9, 1), (9, 16), (7, 17), (7, 26)], 14, base=True); g.use('Metal', (.50, .50, .48), .3); lathe(g, side(-1, 200)@np.array([[1, 0, 0, 176], [0, 1, 0, 250], [0, 0, 1, 0], [0, 0, 0, 1.]]), [(3, -8), (3, 2), (11, 3), (12, 5), (12, 12), (10, 14)], 22)
    g.use('Seat paint', S1, .45); lathe(g, ax(-212, 346, -196), [(23.6, 0), (25.4, .4), (25.4, 25.6), (23.6, 26)], 32, cap=False); box(g, F, 196, 359, 22, 26, 14, 0, 1.5, 2); hose = (.014, .014, .015); g.use('Rubber', hose, .45); tube(g, [S(-200, 240, -176), S(-194, 252, -160), S(-193, 330, -156), S(-193, 420, -160), S(-194, 448, -178), S(-194, 450, -212), S(-193, 425, -234), S(-192, 372, -238)], 4.4, 10, 60); g.use('Metal', (.50, .50, .48), .3); lathe(g, ax(-192, 336, -238), [(5, 0), (6.5, 1), (6.5, 14), (5, 15), (5, 34)], 12, base=True); g.use('Seat paint', (.40, .05, .02), .5); lathe(g, ax(-193, 392, -236.5), [(5, 0), (5, 14)], 12, cap=False)
    # starboard hoses
    g.use('Rubber', hose, .45); tube(g, [S(192, 60, -150), S(193, 200, -146), S(194, 300, -150), S(195, 356, -168), S(195, 372, -196), S(194, 350, -222), S(193, 296, -230)], 4.8, 10, 70); tube(g, [S(190, 372, -122), S(196, 300, -160), S(193, 160, -168), S(192, 40, -140), S(190, -40, -120)], 3.6, 9, 60)
    for v, w, c in ((330, -227, (.40, .05, .02)), (352, -160, (.40, .05, .02)), (250, -231, (.42, .42, .40))): g.use('Seat paint' if c[0] < .41 else 'Metal', c, .45); lathe(g, ax(194, v, w), [(5.8, 0), (5.8, 12)], 12, base=True)
    g.use('Metal', (.50, .50, .48), .3); [lathe(g, ax(192, v, w), [(5, 0), (7.5, 1), (7.5, 11), (5.6, 12), (5.6, 22), (7, 23), (7, 30), (4, 31)], 6 if k else 14, base=True) for k, (v, w) in enumerate(((262, -230), (196, -146), (236, -196)))]; g.use('Seat paint', (.02, .06, .22), .4); [lathe(g, ax(192, v, -168), [(6, 0), (7, .8), (7, 17), (6, 18)], 14, base=True) for v in (128, 152)]
    g.use('Seat paint', (.006, .006, .006), .7); box(g, side(1, HS), -205, 160, 24, 20, .8, 0, .2, 2); g.use('Seat paint', S1, .5); [prism(g, sub(side(1, HS), a, v), rr(20, 26, 3, 3), 5, 1.4) for a, v in ((-228, 250), (-150, 90))]

# ------------------------------------------------------------------ bucket
def bucket():
    g = Geo('Survival kit and seat pan', C); g.use('Seat paint', S1, .5); topw = PC([-208, -150, -110, -70, -30, 0, 60, 120, 200, 262], [66, 60, 44, 6, -6, -12, -15, -15, -26, -40]); vs = np.linspace(-208, 262, 40)
    for s in (-1, 1):
        F = kside(s, BS); o = [(v, float(topw(v))) for v in vs]+[(262, -120), (236, -176), (-208, -176)]; plate(g, F, o, 3, .8, s, 0, -3.); q = np.array([K(s*(BS+.5), v, float(topw(v))-1) for v in vs]); sweep(g, q, rsec(9, 4, 1.4, 2), up=PF[:3, 2]/mm)
        for i, v in enumerate((-120, -76, -32, 12)): prism(g, sub(F, s*v, -108, rz=s*-8), rr(20, 62-3*i, 9.9, 5), 5, 4.6)
        prism(g, sub(F, s*62, -98), circ(12, 5), 4.5, 4); prism(g, sub(F, s*-20, -52, rz=s*-1.5), rr(260, 9, 4, 4), 3, 2.4); rivets(g, F, [(s*v, w) for v in range(-190, 240, 17) for w in (-164, -40)]+[(s*v, -66) for v in range(-150, 110, 17)]+[(s*-196, w) for w in range(-150, 50, 17)], 1.8)
        # knee guard: a flared plate in front of the bucket side, its lower part cut out
        G = lambda v, w, t=0: K(s*(np.interp(v, (96, 150, 185, 300), (BS+4, BS+30, BS+43.5, BS+45))+t), v, w)
        def sheet(ol, t=3.):
            ol = ccw(ol); q = fillet(np.vstack([(ol[0]+ol[-1])/2, ol, (ol[0]+ol[-1])/2]), 6, 3)[:-1]; solid(g, [[G(v, w, a) for v, w in offset(q, i)] for a, i in ((0, 0), (t-.7, 0), (t, .7))], smooth=False)
        sheet([(96, -48), (150, -28), (172, -14), (196, 0), (222, 9), (236, 8), (243, -1), (268, -74), (240, -122), (150, -134), (96, -126)]); sheet([(262, -52), (300, -180), (294, -190), (282, -188), (246, -92), (240, -122)]); sheet([(290, -170), (284, -188), (196, -128), (210, -112)]); sweep(g, spl([G(v, w, 1.5) for v, w in ((150, -28), (172, -14), (196, 0), (222, 9), (236, 8), (243, -1), (268, -76), (299, -180))], 40), rsec(9, 5, 2, 3), up=X*s*1000)
        rivets(g, frame(G(123, -80, 3), (G(150, 0)-G(96, 0))*s, PF[:3, 2]), [(s*a, w) for a in (-20, -4) for w in (-36, -18, 0, 18, 30)], 2.)
    prism(g, sub(PF, 0, 20, -176), rr(2*BS-6, 452, 6), 5, 1.4, base=True); g.use('Seat paint', (.05, .055, .045), .7); prism(g, sub(PF, 0, 60, -172), rr(370, 330, 12, 4), 74, 4)          # floor, kit
    g.use('Seat paint', S1, .5); f0 = 240; q = lambda x, w: K(x, f0+7*max(0., 1-abs(x)/118-max(0., (w+118))/70)-.04*(w+176), w); XX = np.linspace(-BS+3, BS-3, 45); solid(g, np.array([[K(x, f0-14, -176), K(x, f0-14, -100)]+[q(x, w)[()] for w in (-100, -118, -134, -155, -176)] for x in XX]), smooth=True)
    Fr = lambda v, w: frame(K(0, v, w), X, PF[:3, 2])                                              # faces forward would need -X; bolts are drawn with its mirror
    Ff = lambda x, v, w: frame(K(x, v, w), -X, PF[:3, 2]); g.use('Metal', (.42, .42, .40), .38); [rivets(g, Ff(x, f0+1.5, w), [(0, 0)], 3.4) for x, w in ((-176, -120), (176, -120), (-150, -160), (150, -160), (-60, -112), (60, -112))]
    # thigh supports left and right of the handle, recess with placards and beacon switch between them
    for s in (-1, 1):
        g.use('Seat paint', S1, .48); sec = lambda k: [(212, -112), (252-k*4, -108), (262-k*6, -97), (262-k*7, -72), (252-k*8, -58), (236, -54), (212, -54)]; xs = [(48, 1.3), (52, .3), (60, 0), (150, 0), (178, .3), (188, 1.2)]; solid(g, [[K(s*x, v, w) for v, w in fillet(np.array(sec(k)+sec(k)[:1]), 7, 3)[:-1]] for x, k in xs]); F = Ff(s*122, 262, -86); g.use('Seat paint', S2, .5); [prism(g, sub(F, a, 0), rr(9, 30, 3, 3), 2.5, .8) for a in (-9, 9)]; g.use('Seat paint', (.02, .018, .016), .5); [lathe(g, sub(F, a, -18), [(5.4, 0), (5.4, 3), (3.8, 3.6), (3.8, 1)], 14) for a in (-9, 9)]
    g.use('Seat paint', S1, .5); F = Ff(0, 216, -78); prism(g, F, rr(104, 66, 3), 3, .8, base=True); [None for _ in ()]
    L = B.label(34, 26); L.text(0, 6, 'SEAT KIT', 5.2); L.text(0, -5, 'AUTO  -  MANUAL', 3.4); L.line([(-13, 0), (13, 0)], .6); g.use('Seat paint B', SOOT, .5); prism(g, sub(F, 30, 14, 3), rr(34, 26, 1.5, 2), .8, .2, uvf=L.uvf); L = B.label(34, 14); L.text(0, 0, 'BEACON   SELECT', 3.4); prism(g, sub(F, -30, -24, 3), rr(34, 14, 1.5, 2), .8, .2, uvf=L.uvf); g.use('Seat paint', S2, .45); ring(g, sub(F, -30, 6, 3), circ(15, 6), circ(11, 6), 3, 1, 4); g.use('Seat paint', (.012, .012, .012), .4); lathe(g, sub(F, -30, 6, -1), [(11, 4), (5, 4.2), (4, 8), (1, 8.5)], 20)
    handle(g); controls(g)
def handle(g):
    """the F-16's centre pull handle: a yellow loop with a middle bar on a steel yoke"""
    p0 = np.array(K(0, 254, -72)); up = nrm(np.array(K(0, 182, 54))-p0); H = frame(p0, X, up); q = [(0, 34), (13, 41), (30, 64), (42, 92), (45, 114), (39, 130), (21, 137), (0, 138)]; q = np.array(q+[(-a, b) for a, b in q[-2::-1]], float); P = spl([at(H, a, b, 2.2*math.sin(min(1, b/138)*math.pi)) for a, b in q], 90); g.use('Seat paint', CHUTE, .42); tube(g, P, 5.6, 14); tube(g, spl([at(H, 0, 36, 0), at(H, 0, 86, 3.5), at(H, 0, 135, .5)], 14), 4.6, 12)
    L = B.label(56, 13, 1.4); L.text(0, 0, 'PULL TO EJECT', 6.6, LY); g.use('Seat paint B', (.010, .010, .010), .5); u = np.linspace(-26, 26, 23); yb = lambda x: 138-9*(abs(x)/36)**2.6
    for sg, flip in ((1, False), (-1, True)):                                                       # black flash on both faces of the top bar
        a = np.linspace(-1.15, 1.15, 9); V = np.array([[at(H, x, yb(x)+6.15*math.sin(t), sg*6.15*math.cos(t)+1.5*math.sin(yb(x)/138*math.pi)) for x in u] for t in a]); UV = L.uvf(np.array([(x*sg, 6*t/1.15) for t in a for x in u])); grid(g, V, UV, flip=flip)
    g.use('Metal', (.44, .44, .42), .36); [tube(g, [at(H, s*2, 40, 0), at(H, s*7, 24, 0), at(H, s*11, 4, 0)], 3.6, 10, 10) for s in (-1, 1)]; prism(g, sub(H, 0, 36, -4), rr(26, 17, 5, 3), 8, 1.6, base=True); lathe(g, frame(K(-17, 254, -72), -PF[:3, 1], PF[:3, 2])@np.eye(4) if False else frame(K(-17, 254, -72), PF[:3, 1], PF[:3, 2]), [(5, 0), (5, 34)], 14, base=True); lathe(g, sub(H, 0, 36, 4), [(3.6, 0), (3.6, 2), (2.4, 2.8)], 6)
    g.use('Seat paint', S2, .5); [prism(g, kside(1, x)@np.array([[1, 0, 0, 240], [0, 1, 0, -74], [0, 0, 1, 0], [0, 0, 0, 1.]]), rr(48, 22, 8, 4), 4, 1, base=True) for x in (-22, 18)]
def controls(g):
    # starboard: emergency manual chute handle, a striped grip with three finger holes; its placard on the bucket edge
    T = lambda v, w, x=203.5: K(x, v, w); g.use('Seat paint', CHUTE, .42); [tube(g, [T(v, -26), T(v, 14)], 4, 10) for v in (-72, -46, -20, 6)]; tube(g, [T(-76, -26), T(10, -26)], 4, 10); strip_tube(g, np.array([T(v, 16) for v in np.linspace(-79, 13, 37)]), 6, 12, 3); g.use('Metal', STEEL, .3); tube(g, [T(-34, -28), T(-34, -60)], 3, 9)
    L = B.label(120, 14, 1.2); L.stripes(0, 5.2, 120, 3.6, 6); L.stripes(0, -5.2, 120, 3.6, 6); L.text(0, 0, 'EMERGENCY  MANUAL  CHUTE', 5.2, LY); g.use('Seat paint B', (.012, .012, .012), .5); prism(g, frame(K(BS-5.5, -34, -7), PF[:3, 1], -X), rr(120, 14, 1, 2), .8, .2, uvf=L.uvf)
    # port: shoulder harness lock with its ball, safety lever (armed: flat against the bucket), oxygen pull ring
    g.use('Metal', (.40, .40, .39), .4); tube(g, [K(-BS-4, 96, -40), K(-BS-6, 88, -20), K(-BS-8, 84, -6)], 3.2, 9, 10); g.use('Rubber', (.010, .010, .011), .25); lathe(g, sub(PF, -BS-8, 84, -10), [(3, -2), (6.5, 1), (8.3, 5), (8.6, 8), (7.6, 12), (4.5, 15), (.1, 16.2)], 20); F = kside(-1, BS); g.use('Seat paint', S2, .45); ring(g, sub(F, -150, -50, 0, rz=12), rr(62, 24, 5, 3), rr(46, 11, 3, 3), 7, 1.6, 0); L = B.label(40, 12); L.text(0, 0, 'ARMED', 7., LR); g.use('Seat paint B', (.55, .55, .52), .5); prism(g, sub(F, -150, -76), rr(40, 12, 1, 2), .6, .1, uvf=L.uvf); g.use('Seat paint', (.05, .22, .03), .35); t = np.linspace(0, TAU, 28, endpoint=False); sweep(g, np.array([K(-BS-3, -34+13*math.cos(a), -2+13*math.sin(a)) for a in t]), csec(2, 8), up=X*1000, closed=True)

# ------------------------------------------------------------------ straps
def straps():
    nS, nP = SF[:3, 2]/mm, PF[:3, 2]/mm
    # occupied seat: the reel straps run into the pilot's own risers, which end at SF (+-42, 591, -8); the lap belt ends of the pilot are anchored to the bucket
    g = Geo('Seat straps', C)
    for s in (-1, 1):
        strap(g, [S(s*9, 577, -30), S(s*13, 579, -17), S(s*22, 584, -8), S(s*36, 590, -6.5), S(s*52, 596, 1)], 30, nS, 24); F = frame(S(s*34, 589, -7), S(s*52, 597, 0)-S(s*28, 586, -8), SF[:3, 1]); g.use('Metal', (.46, .46, .44), .32); ring(g, F, rr(15, 42, 3.5, 3), rr(8, 32, 2, 3), 4.6, 1.3, 2)
        strap(g, [K(s*210, -28, 22), K(s*209.5, -36, 8), K(s*207, -44, -6), K(s*204, -52, -18)], 42, X*s*1000, 14, 2., WEBG); g.use('Metal', STEEL, .3); prism(g, sub(kside(s, BS+1), s*-58, -26), rr(30, 40, 6, 3), 4.5, 1.2); lathe(g, sub(kside(s, BS+5), s*-58, -34), [(8, 0), (8, 3), (5, 5)], 6)
        strap(g, [S(s*131, 566, -40), S(s*133, 548, -14), S(s*134, 520, -8), S(s*137, 470, -10), S(s*141, 420, -9), S(s*146, 380, -24), S(s*148, 340, -46)], 40, nS+X*s*.35, 40, 2.4, SAGE)          # parachute risers, stowed past the cushion
    # empty seat: straps as they hang and lie without a pilot (hidden by default)
    g = Geo('Seat straps, empty', C); g.place = lambda o: (setattr(o, 'hide_render', True), setattr(o, 'hide_viewport', True))
    for s in (-1, 1):
        strap(g, [S(s*9, 577, -30), S(s*10, 575, -14), S(s*13, 562, -4), S(s*17, 536, 0), S(s*19, 516, 1)], 24, nS, 24); F = frame(S(s*20, 497, 3), nrm(X*-1), S(s*17, 536, 3)-S(s*20, 497, 2)); g.use('Metal', (.50, .50, .48), .28); ring(g, F, rr(27, 46, 6, 4), rr(17, 30, 4, 4), 5, 1.5, 0); prism(g, sub(F, 0, -9), rr(22, 7, 3, 3), 8, 1.8)
        strap(g, [S(s*20, 486, 6), S(s*22, 460, 8), S(s*25, 420, 8), S(s*28, 372, 8), S(s*29, 340, 9)], 40, nS+X*s*.12, 30, 2.2); g.use('Webbing', (.045, .055, .048)); sweep(g, spl([S(s*23, 446, 10.5), S(s*26, 410, 11), S(s*28.5, 366, 11)], 20), rsec(36, 3.4, 1, 1), up=nS, uvl=.6); koch(g, sub(SF, -s*29.5, 326, 7, rz=s*2))
        strap(g, [S(s*131, 566, -40), S(s*133, 548, -12), S(s*131, 520, 0), S(s*126, 460, 7), S(s*117, 400, 8), S(s*100, 352, 14), S(s*78, 330, 24), S(s*58, 342, 26), S(s*42, 390, 20), S(s*30, 440, 16), S(s*23, 478, 13), S(s*20, 494, 11)], 40, nS+X*s*.45, 90, 2.2); g.use('Seat quilt', SAGE, .8); sweep(g, spl([S(s*132.5, 549, -8), S(s*131.5, 522, 2.6), S(s*127, 462, 9.6), S(s*120, 415, 10.4)], 30), rsec(24, 2.4, 1, 1), up=nS+X*s*.45)
        h = lambda x, v, e=5: K(s*x, v, hpan(np.array([float(x)]), np.array([float(v)]))[0][0]+e); T = lambda P, w, n=60, c=WEBG: strap(g, P, w, nP, n, 2.1, c)
        if s > 0: T([K(192, -58, 24), h(170, -44, 26), h(140, -6, 9), h(122, 52, 7), h(128, 120, 7), h(134, 176, 8), h(136, 214, 9)], 44); T([h(142, 130, 11), h(150, 90, 12), h(166, 60, 13), h(170, 30, 12)], 43, 26); e = h(136, 226, 9); buckle(g, frame(e, -X*1., h(134, 180, 8)-h(137, 232, 9)), 54, 34); T([K(186, -66, 30), h(150, -46, 22), h(112, -26, 8), h(84, 16, 7), h(70, 50, 6)], 34, 34, WEB)
        else: T([K(-192, -58, 24), h(168, -46, 28), h(128, -22, 10), h(88, 20, 7), h(74, 84, 6), h(96, 140, 7), h(110, 176, 8)], 44); buckle(g, frame(h(113, 190, 8), -X, h(96, 140, 7)-h(116, 206, 8)), 54, 34); T([K(-186, -66, 30), h(154, -40, 20), h(150, 10, 9), h(146, 66, 7), h(140, 100, 6)], 34, 34, WEB); g.use('Seat paint', (.03, .22, .05), .35); prism(g, frame(h(139, 112, 4), X, h(139, 130, 4)-h(140, 100, 4)), rr(34, 42, 4, 3), 8, 1.6)
def koch(g, F):
    """female half of the riser release: steel yoke, orange tab"""
    g.use('Metal', (.42, .43, .42), .3); ring(g, F, rr(48, 28, 5, 4), rr(36, 11, 3, 4), 7, 1.6, 0); prism(g, sub(F, 0, -14), rr(34, 14, 5, 4), 8, 2); [prism(g, sub(F, s*15, -23, 0, rz=s*16), rr(7, 18, 3, 3), 6, 1.4) for s in (-1, 1)]; g.use('Seat paint', (.62, .10, .015), .45); prism(g, sub(F, 0, -13, 8), rr(22, 10, 3, 3), 2, .7)

# ------------------------------------------------------------------ rails, catapult, drogue, sequencer: the back of the seat
def rear():
    g = Geo('Seat rails and catapult', C); g.use('Seat paint', S1, .45); nS = SF[:3, 2]/mm
    for s in (-1, 1):                                                                               # channel rails bolted to the bulkhead, taller than the seat back
        o = np.array([(150, -262), (196, -262), (197, -264), (197, -344), (195, -346), (152, -346), (152, -340), (190, -340), (190, -268), (150, -268)], float); loft(g, [(v, [(s*x, w) for x, w in o]) for v in (-282, 748)], smooth=False); F = side(s, 197); g.use('Seat paint', S2, .5); [plate(g, F, [(-272, v-34), (-338, v-34), (-338, v+34), (-272, v+34)], 2.5, .8, s, 5) for v in (90, 420)]; g.use('Metal', (.45, .45, .44), .35); rivets(g, F, [(s*a, v) for v in range(-280, 740, 60) for a in (-275, -335)], 3.); rivets(g, sub(F, 0, 0, 2.5), [(s*a, v+b) for v in (90, 420) for a in (-282, -328) for b in (-24, 24)], 3.4); g.use('Seat paint', S1, .45)
    ax = lambda x, v, w: frame(S(x, v, w), X, np.cross(SF[:3, 1], X)); g.use('Metal', (.36, .36, .35), .36); lathe(g, ax(0, -330, -232), [(27, 0), (30, 4), (30, 520), (33, 526), (33, 552), (25, 560), (25, 800), (29, 806), (29, 826), (20, 834)], 32, base=True)
    # port rear: drogue box with ribbed lid, metallised bridle cover; starboard rear: recovery sequencer, environmental sensor
    Bk = frame(S(0, 0, -262), X, SF[:3, 1]); g.use('Seat paint', S1, .45); prism(g, sub(Bk, -98, 176, -110), rr(120, 236, 8, 3), 128, 3); [prism(g, sub(Bk, u, 170, 18), rr(14, 200, 6.9, 4), 5, 4.6) for u in (-134, -106, -78)]; g.use('Metal', FOIL, .28); wv = waves(61, 30); n = 64
    def foil(cx, cv, su, sv, h, seed):
        u, v = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(-1, 1, 40)); e = (np.clip(1-np.abs(u)**8, 0, 1)*np.clip(1-np.abs(v)**8, 0, 1))**.4; z = h*e+3.2*wv(u*su/2+seed*50, v*sv/2)*e; grid(g, TF(sub(Bk, cx, cv, 0), np.stack([u*su/2, v*sv/2, z], -1).reshape(-1, 3)).reshape(40, 40, 3))
    foil(-100, 400, 116, 118, 24, 1); foil(66, 318, 180, 48, 14, 2); g.use('Webbing', (.55, .55, .53)); sweep(g, spl([at(Bk, -84, 350, 22), at(Bk, -84, 320, 24), at(Bk, -84, 290, 22)], 14), rsec(30, 2.4, .6), up=-nS, uvl=1); g.use('Seat paint', (.34, .35, .33), .4); prism(g, sub(Bk, 92, 170, -100), rr(112, 178, 6, 3), 118, 3); L = B.label(90, 30, .7); L.text(0, 5, 'RECOVERY  SEQUENCER', 7.2, LY); L.text(0, -7, 'R 41 - 0258', 7., LY); g.use('Seat paint B', (.34, .35, .33), .4); prism(g, sub(Bk, 92, 210, 18), rr(90, 30, 2, 2), .5, .1, uvf=L.uvf); g.use('Metal', (.42, .42, .40), .4); rivets(g, sub(Bk, 92, 170, 18), [(a*48, b) for a in (-1, 1) for b in range(-78, 79, 26)], 3.)
    g.use('Seat paint', (.015, .015, .016), .45); lathe(g, sub(Bk, 92, 398, -30), [(34, 0), (36, 2), (36, 22), (33, 24), (33, 44), (30, 47)], 36, base=True); g.use('Seat paint', (.02, .10, .30), .4); lathe(g, sub(Bk, 92, 398, 17), [(27, 0), (27, 1)], 36); g.use('Metal', (.5, .5, .48), .3); lathe(g, sub(Bk, 92, 398, 18), [(5, 0), (5, 5), (3, 6)], 12); lathe(g, ax(40, 96, -272), [(17, 0), (19, 2), (19, 88), (15, 92)], 24, base=True)
    r = np.random.default_rng(8)
    for i in range(12): c = ((.02, .02, .02), (.45, .43, .36), (.34, .03, .015))[i % 3]; g.use('Rubber', c, .5); a = r.uniform(20, 150); tube(g, [at(Bk, a, 440, 2), at(Bk, a*.6+r.uniform(-20, 20), 366, 18), at(Bk, 28+r.uniform(-14, 14), 250, 14), at(Bk, 20+r.uniform(-20, 60), 60, 16), at(Bk, a*.8, -70, 6)], r.uniform(2, 3.6), 7, 44)
def seat(ck):
    """ck = globals() of cockpit.py (atlas B, frames SF and PF, screw, strip_tube)"""
    global B, SF, PF, screw, strip_tube
    B, SF, PF, screw, strip_tube = (ck[k] for k in ('B', 'SF', 'PF', 'screw', 'strip_tube')); mats(); headrest(); back(); cushions(); bucket(); straps(); rear()
