"""Python's door to the aircraft in jet.c.   j = Jet(speed=250); out = j.step(pitch=.3, roll=0., yaw=0., throttle=.8)
Every number of a run: j.fly(seconds, pilot) with pilot(t, out) -> (pitch, roll, yaw, throttle); gives a dict of arrays."""
import ctypes as C, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path.append(os.path.join(ROOT, 'film')); import cc
DT = 1/480.
def _s(name, words, **arrays):
    return type(name, (C.Structure,), dict(_fields_=[(w, C.c_double*arrays[w] if w in arrays else C.c_double) for w in words.split()]))
Controls = _s('Controls', 'pitch roll yaw throttle gust_right gust_up')
Params = _s('Params', 'mass ixx iyy izz ixz xcg mil max cd_extra g_max g_min p_max msl0')
State = _s('State', 'pos quat vel om tail dtail flap rud lef lefx power nozzle gi pi gcmd pcmd time gust', pos=3, quat=4, vel=3, om=3, gust=2)
Out = _s('Out', 'time speed mach alpha beta g gy gx p q r bank pitch heading climb vz tail dtail flaperon rudder lef power burner nozzle thrust drag g_command roll_command')
KEYS = [f[0] for f in Out._fields_]
def _load():
    L = C.CDLL(cc.shared(HERE+'/jet.c', HERE+'/cache/jet')); n = (C.c_int*4)(); L.jet_sizes(n); mine = [C.sizeof(k)//8 for k in (Controls, Params, State, Out)]
    if list(n) != mine: raise SystemExit(f'jet.c and jet.py do not agree about their structures: {list(n)} {mine}')
    L.jet_trim.restype = C.c_double; L.jet_trim.argtypes = [C.POINTER(Params), C.POINTER(State)]+[C.c_double]*3; L.jet_step.argtypes = [C.POINTER(Params), C.POINTER(State), C.POINTER(Controls), C.c_double, C.POINTER(Out)]; return L
LIB = _load()
class Jet:
    def __init__(s, speed=250., z=60., heading=0., **params):
        s.P, s.S, s.O, s.C = Params(), State(), Out(), Controls(); LIB.jet_defaults(C.byref(s.P))
        for k, v in params.items(): getattr(s.P, k); setattr(s.P, k, v)
        s.throttle = LIB.jet_trim(C.byref(s.P), C.byref(s.S), speed, z, heading); LIB.jet_out(C.byref(s.P), C.byref(s.S), C.byref(s.O))
    def step(s, pitch=0., roll=0., yaw=0., throttle=None, dt=DT, gust=(0., 0.)):
        c = s.C; c.pitch, c.roll, c.yaw, c.throttle = pitch, roll, yaw, s.throttle if throttle is None else throttle; c.gust_right, c.gust_up = gust; LIB.jet_step(C.byref(s.P), C.byref(s.S), C.byref(c), dt, C.byref(s.O)); return s.O
    def fly(s, seconds, pilot, dt=DT):
        n = round(seconds/dt); A = np.empty((n, len(KEYS)+7)); o = s.O
        for i in range(n): c = pilot(i*dt, o); s.step(*c, dt=dt); A[i] = [*(getattr(o, k) for k in KEYS), *s.S.pos, *(c if c[3] is not None else (*c[:3], s.throttle))]
        return dict(zip(KEYS+['x', 'y', 'z', 'stick_pitch', 'stick_roll', 'pedal', 'lever'], A.T))
