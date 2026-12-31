"""The aircraft of vehicles/f16c/sim/jet.c with landing gear, flaps, speed brakes and ground, for checks outside Unreal. Same numbers and same order as FJet in Source/ValleyRun/Jet.h"""
import ctypes as C, math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(ROOT, 'vehicles', 'f16c', 'sim'), os.path.join(ROOT, 'film')]
import jet; from jet import Params, State, Out, Controls, LIB, DT, _s
Gear = _s('Gear', 'lever brake_lever toe plane grip down sbrake droop steer spin angle stroke load sink skid off wow', toe=2, plane=9, down=3, spin=3, angle=3, stroke=3, load=3, sink=3, skid=3, off=3); P_ = C.POINTER; KT = 1.943844
LIB.jet_step_gear.argtypes = [P_(Params), P_(State), P_(Controls), P_(Gear), C.c_double, P_(Out)]; LIB.jet_park.argtypes = [P_(Params), P_(State), P_(Gear)]+[C.c_double]*3; _p = (C.c_double*13)()
if LIB.jet_places(_p)*8 != C.sizeof(Gear): raise SystemExit('jet.c and gear.py do not agree about JetGear')
CGY = _p[0]; WHEELS = np.array(_p[1:]).reshape(3, 4)
class Plane:
    """lever, brake_lever, toe and so on are set on .G; ground(x, y) -> height, slope x, slope y"""
    def __init__(s, ground=lambda x, y: (0., 0., 0.), **params):
        s.P, s.S, s.O, s.C, s.G, s.ground = Params(), State(), Out(), Controls(), Gear(), ground; LIB.jet_defaults(C.byref(s.P)); s.G.grip = 1.
        for k, v in params.items(): setattr(s.P, k, v)
    def feel(s):
        q = s.S.quat; R = rot(q)
        for i in range(3): w = R@np.array((WHEELS[i][0], WHEELS[i][1]-CGY, WHEELS[i][2])); x, y = s.S.pos[0]+w[0], s.S.pos[1]+w[1]; h, a, b = s.ground(x, y); s.G.plane[3*i], s.G.plane[3*i+1], s.G.plane[3*i+2] = h-a*x-b*y, a, b
    def park(s, x=0., y=0., heading=0.): h, a, b = s.ground(x, y); [s.G.plane.__setitem__(slice(3*i, 3*i+3), (h-a*x-b*y, a, b)) for i in range(3)]; LIB.jet_park(C.byref(s.P), C.byref(s.S), C.byref(s.G), x, y, heading); return s
    def air(s, speed, z, heading=0., gear=False):
        s.throttle = LIB.jet_trim(C.byref(s.P), C.byref(s.S), speed, z, heading); s.G.lever = float(gear); s.G.down[:] = [float(gear)]*3; s.G.droop = 20.*gear; LIB.jet_out(C.byref(s.P), C.byref(s.S), C.byref(s.O)); return s
    def step(s, pitch=0., roll=0., yaw=0., throttle=0., dt=DT, gust=(0., 0.)): c = s.C; c.pitch, c.roll, c.yaw, c.throttle = pitch, roll, yaw, throttle; c.gust_right, c.gust_up = gust; LIB.jet_step_gear(C.byref(s.P), C.byref(s.S), C.byref(c), C.byref(s.G), dt, C.byref(s.O)); return s.O
    def fly(s, seconds, pilot, every=8, dt=DT):
        """pilot(t, self) -> (pitch, roll, yaw, throttle), 60 times a second; the ground is felt as often, as in the game"""
        rows = []; c = (0., 0., 0., 0.)
        for i in range(round(seconds/dt)):
            if i % every == 0:
                s.feel(); c = pilot(i*dt, s)
                if c is None: break
            o = s.step(*c, dt=dt)
            if i % every == 0: g = s.G; rows.append([i*dt, *s.S.pos, o.speed, o.mach, o.pitch, o.bank, o.alpha, o.g, o.q, o.p, o.climb, o.vz, o.tail, o.power, o.heading, o.gy, *g.down, g.sbrake, g.droop, g.steer, *g.load, *g.stroke, *g.sink, g.wow, *c])
        return dict(zip('t x y z speed mach pitch bank alpha g q p climb vz tail power heading gy down_n down_l down_r sbrake droop steer load_n load_l load_r stroke_n stroke_l stroke_r sink_n sink_l sink_r wow c_pitch c_roll c_yaw c_throttle'.split(), np.array(rows).T))
def rot(q): w, x, y, z = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])
