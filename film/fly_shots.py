"""shot list used by the film. Every aeroplane position and attitude comes from flight.py; the cameras come from shots2.py unless changed here.
Re-read before every round, so a camera or exposure can be corrected without rebuilding the valley."""
import math, numpy as np
from mathutils import Matrix, Vector
import flight as F
V, SB = F.V, F.SB; K_SLOPE = .0052
CUR = dict(n=1., p=0.)
# metres along the valley line at time t of each shot; 16 is in slow motion
S_OF = {'01': lambda t: 48+V*t, '02': lambda t: 1000+V*t, '03': lambda t: 1625+V*t, '04': lambda t: 2500+V*t, '05': lambda t: 3125+V*t, '06': lambda t: 3625+V*t, '07': lambda t: 4250+V*t, '08': lambda t: 4875+V*t, '09': lambda t: 5375+V*t, '10': lambda t: 6125+V*t,
        '11': lambda t: 6650+V*t, '12': lambda t: 7625+V*t, '13': lambda t: 8300+V*t, '14': lambda t: 8470+V*t, '15': lambda t: SB-126+V*(t-.8), '16': lambda t: SB+23+.4*V*(t-.7), '17': lambda t: SB+38+V*(t-.45), '18': lambda t: SB+45+V*t}
RATE = {'16': .4}
def ease(a, b, s): s = max(0, min(1, s)); return a+(b-a)*s*s*(3-2*s)
def low(t):
    """height over the water, climb speed and extra g of the low pass after the bridge"""
    a, v0 = 16., -17.; te = -v0/a
    if t < te: return 15+v0*t+.5*a*t*t, v0+a*t, a/9.81
    z = 15+v0*te+.5*a*te*te; q = min(max(t-1.3, 0), .33); w = max(t-1.63, 0); return z+.5*9*q*q+9*.33*w, 9*q, .92*(1.3 < t < 1.63)      # holds 6 m, then eases up before the river bends
def attitude(s, gam=0., d=None):
    """flight path -> attitude: heading of the path, climb angle, bank about the path, then the nose up by the angle of attack"""
    d = d or F.at(s); return Matrix.Rotation(d['psi'], 4, 'Z') @ Matrix.Rotation(gam, 4, 'X') @ Matrix.Rotation(math.radians(d['bank']), 4, 'Y') @ Matrix.Rotation(math.radians(d['alpha']), 4, 'X')
def install(Q):
    """replace the old hand-made banking in shots2 by the simulated flight"""
    if getattr(Q, '_flown', False): return
    Q._flown = True
    def jet(s, off=0., z=50., k=1., roll=None, pitch=0.):
        d = F.at(s); CUR.update(d); g = d['vz']/V-K_SLOPE*math.cos(d['psi']); m = attitude(s, g, d); m.translation = Q.pt(s, off+d['e'], z+d['z']); return m
    Q.jet = jet; Q.at_bridge = lambda y, off, z, roll=0, pitch=0.: jet(SB+y-Q.BY, off, z)
    b = -F.arr(Q.R.SS, 'bank'); w = np.hanning(33); Q._B = np.convolve(np.pad(b, 16, 'edge'), w/w.sum(), 'valid')
    def chase(s, back, off, up, z, ahead, tgt=0., lag=.0, offt=0.):                     # the following camera drifts along with the jet's own line
        d = F.at(s); return Q.look(Q.pt(s-back, off+d['e']*.85, z+up+d['z']*.8), Q.pt(s+ahead, offt+d['e']*.7, z+tgt+d['z']), Q.I(s-back, Q._B)*lag)
    Q.chase = chase; base = Q.shake; Q.shake = lambda t, a: base(t, a*(.45+.17*max(0, CUR['n']-1)+.0022*abs(CUR['p'])))          # the airframe shakes with the load
def state(nm, t):
    """flight numbers at time t of a shot"""
    r = RATE.get(nm, 1.)
    if nm == '19':
        d = {k: 0. for k in F.TAB}; roll = 1 if t < 2.2 else .3; d.update(n=2.2, nm=2.2, alpha=3., bank=0, p=-28*roll, da=-3*roll, dt=-.8*roll, de=-2.5, lef=2., gmax=8.5, psi=0.); d['s'] = SB+900+V*t; d['rate'] = 1.; return d
    s = S_OF[nm](t); d = F.at(s); d['s'] = s; d['rate'] = r
    if nm == '18': z, vz, a = low(t); d['n'] += a; d['nm'] += a; d['alpha'] += F.A1*a; d['z'] = 0; d['vz'] = vz
    return d
def head(nm, t):
    """where the pilot's own eye goes: pressed down by g, thrown against the roll, head tipped a little towards the horizon. metres in the jet's frame, roll in degrees"""
    d = state(nm, t); l = state(nm, t-.05); return Vector((-.0000062*l['pdot']-.00003*l['p'], 0, -.0021*(l['nm']-1))), max(-7, min(7, -.05*l['bank']-.012*l['p']))
def get(Q):
    if not hasattr(Q, '_g'): Q._g = (Q.G8, Q.G11)
    install(Q); Q.G8, Q.G11 = Q._g[0]+26, Q._g[1]+14                    # the two long-lens cameras stand clear of the treetops
    E = Q.E
    def s1(t, s):                                           # we fly with the jet, then it pulls away and the valley opens up
        q = 48+V*t; j = Q.jet(q, 2, 150-5*t); k = ease(0, 1, t/4); c = Q.pt(2+214*t, 11-6*k, 163+6*t)
        return j, Q.look(c, j.translation.lerp(Q.pt(q+300, 0, 100), .06+.26*k), 0), None
    def s2(t, s):
        q = 1000+V*t; j = Q.jet(q, -2, 14); c = Q.pt(1405, 5.5, 1.1); return j, Q.look(c, Q.pt(1330, -2, 11).lerp(j.translation, .85)-Vector((0, 0, 1.0)), -5), None
    def s4(t, s):
        j = Q.jet(S_OF['04'](t), 0, 60); return j, Q.mount(j, Vector((.283, 2.285, .990))+Q.shake(t, .0013), Vector((.065, 3.30, .63))), None
    def s5(t, s):                                           # left of the HUD, looking back at him: neck, straps and seat in view
        return Q.jet(3125+V*t, 0, 58), Q.mount(Q.jet(3125+V*t, 0, 58), Vector((-.165, 2.985, .815))+Q.shake(t, .0013), Vector((.02, 2.45, .800))), None
    def eye(nm, q, z, tgt):
        def f(t, s):
            j = Q.jet(S_OF[nm](t), 0, z); o, r = head(nm, t); p = E+Vector((0, -.01, .02))+o+Q.shake(t, .0018); return j, Q.mount(j, p, p+Vector((0, 1, tgt)), r), None
        return f
    def s3(t, s): q = S_OF['03'](t); return Q.jet(q, 0, 62), Q.chase(q, 27-2*s, 3.0, 4.6, 62, 45, -6.6, .20), None
    def s12(t, s): q = S_OF['12'](t); return Q.jet(q, 0, 42), Q.chase(q, 39, 1.2, 2.2, 42, 70, 1.8, .12, 0.), None
    def s16(t, s): j = Q.at_bridge(Q.BY+23+.4*V*(t-.7), -5, 45); return j, Q.look(Vector((Q.X0+7, Q.BY+50, 23)), Vector((Q.X0-1, Q.BY+4, 58)).lerp(j.translation, .40+.42*ease(0, 1, (t-.45)/.75)), -7), None
    def s18(t, s):
        d = F.at(S_OF['18'](t)); z, vz, a = low(t); d['alpha'] += F.A1*a; CUR.update(d); m = attitude(0, vz/V-K_SLOPE, d); m.translation = Q.pt(S_OF['18'](t), d['e']-14., z)
        return m, Q.mount(m, Vector((.62, 1.0, 1.42))+Q.shake(t, .010), (-.55, -9.0, 1.85)), None
    def s19(t, s):                                          # it climbs away from us, straight into the sun
        S = Q.S; d = S.SUN.copy(); side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d); c = Vector((Q.X0-6, Q.BY+330, 22))
        def at(t):
            k = 1-math.exp(-t*.80); return c+d*(95+185*t)+side*(15*(1-k)-1)+up*(-30*math.exp(-t*.72)+1.5)
        p = at(t); f = (at(t+.05)-at(t-.05)).normalized(); r0 = f.cross(Vector((0, 0, 1))).normalized(); u0 = r0.cross(f); a = math.radians(38-52*ease(0, 1, t/3.4)); r = r0*math.cos(a)-u0*math.sin(a); u = r.cross(f)
        m = Matrix((r, f, u)).transposed().to_4x4(); m.translation = p
        return m, Q.look(c, c+d*400-up*(20-7*ease(0, 1, t/4.5))+side*(26-9*ease(0, 1, t/4.5))), None
    ex = {'01': .7, '04': .95, '05': 2.15, '11': 2.0}; ln = {'19': 84, '12': 38, '09': 23, '13': 24, '05': 23}; fn = {'01': s1, '02': s2, '03': s3, '04': s4, '05': s5, '12': s12, '16': s16, '09': eye('09', 5375, 62, -.085), '13': eye('13', 8300, 50, -.055), '18': s18, '19': s19}
    return [(n, d, st, ln.get(n, l), dof, ex.get(n, e), dict(show, fx=1, vap=1), fn.get(n, f)) for n, d, st, l, dof, e, show, f in Q.SHOTS]
