"""shot list used by the film. Every aeroplane position and attitude comes from the flight (flight.py); every shot is a window in one of its takes. The cameras come from shots2.py unless changed here.
Re-read before every round, so a camera or exposure can be corrected without rebuilding the valley."""
import math, numpy as np
from mathutils import Matrix, Quaternion, Vector
import flight as F
V, SB = F.V, F.SB; K_SLOPE = .0052
CUR = dict(n=1., p=0., buffet=0.)
# shot: (take, the jet passes this place ..., ... at this second of the shot). 16 is in slow motion
PLACE = {'01': ('main', 48, 0), '02': ('low', 1000, 0), '03': ('main', 1625, 0), '04a': ('main', 2397.7, 0), '04b': ('main', 2611.3, 0), '04': ('main', 3031.4, 0), '05': ('main', 3344.7, 0), '06': ('main', 3625, 0), '07': ('main', 4250, 0), '08': ('main', 4875, 0), '09': ('main', 5375, 0), '10': ('main', 6125, 0), '11': ('main', 6650, 0),
         '12': ('main', 7625, 0), '13': ('main', 8300, 0), '14': ('main', 8470, 0), '15': ('main', SB-126, .8), '16': ('main', SB+23, .7), '17': ('main', SB+38, .45), '18': ('exit', SB+45, 0), '19': ('sun', 125, 0)}
RATE = {'16': .4}
START = {nm: F.when(tk, s)-RATE.get(nm, 1.)*t for nm, (tk, s, t) in PLACE.items()}
def ease(a, b, s): s = max(0, min(1, s)); return a+(b-a)*s*s*(3-2*s)
def clock(nm, t): return START[nm]+RATE.get(nm, 1.)*t                     # second of the shot -> second of its take
def state(nm, t):
    """flight numbers at time t of a shot"""
    d = F.at(PLACE[nm][0], clock(nm, t)); d['rate'] = RATE.get(nm, 1.); d['take'] = PLACE[nm][0]; return d
def jet(nm, t):
    """where the jet is at time t of a shot, as a matrix; the cameras shake with what it feels"""
    d = state(nm, t); CUR.update(n=d['n'], p=d['p'], buffet=d['buffet']); m = Quaternion(F.quat(d['take'], clock(nm, t))).to_matrix().to_4x4(); m.translation = Vector((d['x'], d['y'], d['z'])); return m
def head(nm, t):
    """where the pilot's own eye goes: pressed down by g, thrown against the roll, head tipped a little towards the horizon. metres in the jet's frame, roll in degrees"""
    d = state(nm, t); l = state(nm, t-.05); return Vector((-.0000062*l['pdot']-.00003*l['p'], 0, -.0021*(l['nm']-1))), max(-7, min(7, -.05*l['bank']-.012*l['p']))
def calm(nm, t, key, sec, late=0.):
    """a number of the flight as a follower with a slow hand sees it: averaged over sec seconds, late seconds ago"""
    c = clock(nm, t)-late; w = (.5, 1., 1.5, 2., 1.5, 1., .5); return sum(a*F.at(PLACE[nm][0], c+sec*(i-3)/6)[key] for i, a in enumerate(w))/8
def install(Q):
    if getattr(Q, '_flown', False): return
    Q._flown = True; base = Q.shake; Q.shake = lambda t, a: base(t, a*(.45+.14*max(0, CUR['n']-1)+.9*CUR['buffet']+.0022*abs(CUR['p'])))          # the airframe shakes with the load, more when the air over the wing gets rough
def get(Q):
    if not hasattr(Q, '_g'): Q._g = (Q.G8, Q.G11)
    install(Q); Q.G8, Q.G11 = Q._g[0]+26, Q._g[1]+14                    # the two long-lens cameras stand clear of the treetops
    E = Q.E
    def chase(nm, t, back, off, up, ahead, tgt, lag):                   # a second aeroplane: it flies the jet's own line behind it, softer, and looks past it down the valley
        s = state(nm, t)['s']; e, h = calm(nm, t, 'e', .8), calm(nm, t, 'high', .8); return Q.look(Q.pt(s-back, off+e*.85, h+up), Q.pt(s+ahead, e*.7, h+tgt), -calm(nm, t, 'bank', .5, back/V)*lag)
    def fixed(nm, cam):                                                 # a camera that stands still: cam(jet, t) -> (place, where it looks, roll)
        def f(t, s): j = jet(nm, t); return j, Q.look(*cam(j, t)), None
        return f
    def riding(nm, p, tgt, amp, roll=0.):                               # a camera bolted to the jet
        def f(t, s): j = jet(nm, t); return j, Q.mount(j, Vector(p)+Q.shake(t, amp), Vector(tgt), roll), None
        return f
    def eye(nm, tgt):                                                   # through the pilot's eye
        def f(t, s): j = jet(nm, t); o, r = head(nm, t); p = E+Vector((0, -.01, .02))+o+Q.shake(t, .0018); return j, Q.mount(j, p, p+Vector((0, 1, tgt)), r), None
        return f
    def s1(t, s):                                                       # we fly with the jet, then it pulls away and the valley opens up
        j = jet('01', t); q = state('01', t)['s']; k = ease(0, 1, t/4); return j, Q.look(Q.pt(2+214*t, 11-6*k, 163+6*t), j.translation.lerp(Q.pt(q+300, 0, 100), .06+.26*k), 0), None
    def s19(t, s):                                                      # it climbs away from us, straight into the sun
        S = Q.S; d = S.SUN.copy(); side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d); c = Vector((Q.X0-6, Q.BY+330, 22)); return jet('19', t), Q.look(c, c+d*400-up*(16-7*ease(0, 1, t/4.5))+side*(20-7*ease(0, 1, t/4.5))), None          # aimed a little away from the tree at the lower right
    def s4a(t, s):                                                      # his left hand: up to full power, over the step, on into the afterburner
        j = jet('04a', t); k = ease(0, 1, (t-.55)/.9); return j, Q.mount(j, Vector((-.05, 2.865+.006*k, .73))+Q.shake(t, .0010), Vector((-.262+.016*k, 2.782+.024*k, .408-.006*k)), 0.), None
    def s4b(t, s):                                                      # a second aeroplane on the inside of the turn: the afterburner lights and the jet pulls away from it
        l = jet('04b', t-.18).to_3x3(); j = jet('04b', t); k = ease(0, 1, (t-.35)/1.9); p = j.translation+l@Vector((6., -20.-3.5*k, 13.5+k))+Q.shake(t, .035); return j, Q.look(p, j@Vector((.9, -5.6-.5*k, 0)), -.10*state('04b', t)['bank']), None
    X0, BY = Q.X0, Q.BY
    fn = {'01': s1, '02': fixed('02', lambda j, t: (Q.pt(1405, 5.5, 1.1), Q.pt(1330, -2, 11).lerp(j.translation, .85)-Vector((0, 0, 1.0)), -5)),
          '03': lambda t, s: (jet('03', t), chase('03', t, 27-2*s, 3.0, 4.6, 45, -6.6, .20), None), '04a': s4a, '04b': s4b, '04': riding('04', (.283, 2.285, .990), (.065, 3.30, .63), .0013),
          '05': riding('05', (-.165, 2.985, .815), (.02, 2.45, .800), .0013),                                              # left of the HUD, looking back at him: neck, straps and seat in view
          '06': fixed('06', lambda j, t: (Q.pt(3925, 30, Q.G6+1.8), Q.pt(3925, -4, 60).lerp(j.translation, .93), 6)), '07': riding('07', (-6.9, -4.4, 1.75), (.55, 3.0, .15), .010),
          '08': fixed('08', lambda j, t: (Q.pt(5130, 205, Q.G8), j.translation)), '09': eye('09', -.085), '10': riding('10', (.0, -5.75, 3.05), (0, 4.2, .1), .010), '11': fixed('11', lambda j, t: (Q.pt(7085, -58, Q.G11), j.translation, 2)),
          '12': lambda t, s: (jet('12', t), chase('12', t, 39, 1.2, 2.2, 70, 1.8, .12), None), '13': eye('13', -.055), '14': riding('14', (2.3, -12.6, 1.55), (-.25, -5.6, .45), .018),
          '15': fixed('15', lambda j, t: (Vector((X0+5, BY+41, Q.DECK+34)), Vector((X0-2, BY-97+.45*V*(t-.8), 57)), 4)),
          '16': fixed('16', lambda j, t: (Vector((X0+7, BY+50, 23)), Vector((X0-1, BY+4, 58)).lerp(j.translation, .40+.42*ease(0, 1, (t-.45)/.75)), -7)),
          '17': riding('17', E+Vector((-.21, .43, -.115)), E+Vector((.10, -.10, .085)), .003), '18': riding('18', (.62, 1.0, 1.42), (-.55, -9.0, 1.85), .010), '19': s19}
    ex = {'01': .7, '04a': 4.5, '04b': .85, '04': .95, '05': 2.15, '11': 2.0}; ln = {'19': 84, '12': 38, '09': 23, '13': 24, '05': 23}
    return [(n, d, st, ln.get(n, l), dof, ex.get(n, e), dict(show, fx=1, vap=1), fn[n]) for n, d, st, l, dof, e, show, f in Q.SHOTS]
