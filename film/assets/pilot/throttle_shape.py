"""Shape of the F-16 throttle grip as a distance field, used by the cockpit (the model) and by the pilot (the glove closes round it).
Own axes: u inboard, v forward and up, w towards the pilot's eye; zero in the middle of the collar at the side wall. Metres.
Sizes and directions of the switches were measured on Spock's printable F-16 throttle (printables.com/model/552322) and compared with photos of the real one; no part of that model is used here."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from sdf import smin, smax, ln
TILT = 30.                                                                  # degrees the grip rises towards the front at full power. ESTIMATE
_t = np.radians(TILT); AX = np.array([[1, 0, 0], [0, np.cos(_t), np.sin(_t)], [0, -np.sin(_t), np.cos(_t)]]).T      # columns: u, v, w in the aircraft
CEN = np.array((-.295, 2.760, .400))                                        # middle of the hand, built 3 mm before full power without afterburner
def at(u, v, w=0.): return np.array((u, v, w), float)*1e-3
ZERO = CEN-AX@at(55, 7, -1.5)
LEAN = 27.                                                                  # degrees the handle turns forward from the collar
_a = np.radians(LEAN); HANDLE = AX@np.array((np.cos(_a), np.sin(_a), 0)); AHEAD = AX@np.array((-np.sin(_a), np.cos(_a), 0)); TOP = AX@np.array((0, 0, 1.))      # along the handle, across it towards the front, towards the eye
RAIL = np.array((ZERO[0]-.008, ZERO[2]))                                    # x, z of the rail in the side wall: the grip tips about it to get over the step to the afterburner
RADIUS = .300; HUB = np.array((ZERO[1]-.030, ZERO[2]-np.sqrt(RADIUS**2-.030**2)))         # y, z of the hinge under the console: the throttle travels along an arc, highest a little before full power. ESTIMATE
unit = lambda v: np.asarray(v, float)/np.linalg.norm(v)
OUT = [(-8, -42.5), (8, -42.5), (13, -40), (19, -37.6), (31, -34.1), (43, -30.2), (55, -25.0), (67, -18.4), (79, -13.0), (91, -8.5), (104, -4), (116, 6), (125, 18), (131, 28), (132, 38), (126, 49), (115, 57), (98, 58), (82, 56), (73, 53), (67, 49), (61, 43.3), (55, 37.8), (49, 33.0), (43, 28.8), (37, 25.4), (31, 24.2), (25, 26.2), (19, 30.2), (13, 36.4), (8, 42), (-8, 42)]
_H = np.array([(-10, 28.5, 0), (8, 28.5, 0), (13, 25.4, -2.0), (19, 23.2, -4.0), (25, 21.6, -4.6), (34, 20.4, -4.0), (45, 20.6, -2.8), (56, 22.4, -1.8), (70, 24.4, -1.0), (85, 25.6, 0.), (100, 25.6, 2.), (115, 22.5, 6.), (135, 17., 10.)])*1e-3       # u: half thickness, middle
_U = np.linspace(_H[0, 0], _H[-1, 0], 400); _k = np.hanning(41); _k /= _k.sum(); _H = np.stack([_U]+[np.convolve(np.pad(PchipInterpolator(_H[:, 0], _H[:, i])(_U), 20, 'edge'), _k, 'valid') for i in (1, 2)], 1)
# switches: (middle of the rim, axis pointing out, radius of the boss in mm)
RANGE = at(115, 62, 17), unit((.42, .82, .38)), 13.
DOG = at(134, 33.5, 29), unit((.83, -.20, .52)), 10.2
BRAKE = at(130, 27, 7), unit((.93, -.30, .20)), 9.6
ANT = at(127, 41.5, -11), unit((.31, -.23, -.92)), 14.
CURSOR = at(114, 8, -15.5), unit((.95, -.27, -.18)), 15.
COMM = at(85, 62.5, 3), unit((0., .99, .14)), 11.
HOLE, SCREW = at(107, 23), at(30, -19)
def poly(P, y, z):
    """signed distance to a polygon"""
    P = np.asarray(P, float); d = np.full(len(y), 1e9); s = np.zeros(len(y), bool); q = np.stack([y, z], 1).astype(float)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b-a; w = q-a; t = np.clip(w@e/(e@e), 0, 1); d = np.minimum(d, ((w-t[:, None]*e)**2).sum(1)); c = ((a[1] <= q[:, 1]) & (b[1] > q[:, 1])) | ((b[1] <= q[:, 1]) & (a[1] > q[:, 1])); x = a[0]+(q[:, 1]-a[1])/np.where(abs(e[1]) < 1e-12, 1e-12, e[1])*e[0]; s ^= c & (q[:, 0] < x)
    return np.sqrt(d)*np.where(s, -1, 1)
def soft(P, n=3):
    """rounds the corners of an outline"""
    for _ in range(n): Q = np.roll(P, -1, 0); P = np.stack([.75*P+.25*Q, .25*P+.75*Q], 1).reshape(-1, 2)
    return P
def table(P, lo, hi, h=.0004):
    """distance to a smooth outline, worked out once on a grid and looked up afterwards"""
    lo = np.asarray(lo, float); n = np.ceil((np.asarray(hi)-lo)/h).astype(int)+1; a, b = np.meshgrid(lo[0]+h*np.arange(n[0]), lo[1]+h*np.arange(n[1]), indexing='ij'); T = poly(soft(np.asarray(P, float)), a.ravel(), b.ravel()).reshape(n)
    def f(y, z):
        a, b = (np.asarray(y, float)-lo[0])/h, (np.asarray(z, float)-lo[1])/h; i, j = np.clip(a.astype(int), 0, n[0]-2), np.clip(b.astype(int), 0, n[1]-2); s, t = np.clip(a-i, 0, 1), np.clip(b-j, 0, 1); far = np.hypot(a-np.clip(a, 0, n[0]-1), b-np.clip(b, 0, n[1]-1))*h
        return (T[i, j]*(1-s)+T[i+1, j]*s)*(1-t)+(T[i, j+1]*(1-s)+T[i+1, j+1]*s)*t+far
    return f
def cyl(p, c, ax, r, lo, hi, e=.001):
    """cylinder with rounded edges, from lo to hi along its axis"""
    q = p-np.asarray(c, float); h = q@ax; a = ln(q-h[:, None]*ax)-r+e; b = np.abs(h-(lo+hi)/2)-(hi-lo)/2+e; return np.hypot(np.maximum(a, 0), np.maximum(b, 0))+np.minimum(np.maximum(a, b), 0)-e
_P = table(np.array(OUT)*1e-3, (-.010, -.055), (.150, .075)); X, Y, Z = np.eye(3)
def body(p, cuts=True):
    """distance to the bare grip, points in own axes"""
    p = np.asarray(p, float); u, v, w = p.T; h, c = np.interp(u, _H[:, 0], _H[:, 1]), np.interp(u, _H[:, 0], _H[:, 2]); k = np.clip((.042-u)/.030, 0, 1); h = h*(1-.50*k*k*(3-2*k)*np.clip(np.abs(v+.0005)/.0425, 0, 1)**2.4); r = .86*h          # the collar is oval, the handle nearly round
    a, b = _P(u, v)+r, np.abs(w-c)-h+r; d = np.hypot(np.maximum(a, 0), np.maximum(b, 0))+np.minimum(np.maximum(a, b), 0)-r
    for (c_, ax, rad), deep, soft_ in ((RANGE, .016, .009), (COMM, .012, .009), (CURSOR, .024, .010), (ANT, .030, .009), (BRAKE, .016, .006), (DOG, .026, .008)): d = smin(d, cyl(p, c_, ax, rad*1e-3, -deep, 0, .0019), soft_)
    d = smax(d, -u, .0025)
    if cuts:
        for P, n, r_, deep in RECESS: d = np.maximum(d, -cyl(p, P, n, r_+.0011, -deep-.0012, .010))
    return d
def seat(o):
    """point of the surface above o (u, v) and the direction square to it"""
    p = np.array([[o[0], o[1], .045]])
    for _ in range(60): p[:, 2] -= .8*body(p, False)
    n = np.array([body(p+q, False)[0]-body(p-q, False)[0] for q in np.eye(3)*2e-3]); return p[0], unit(n)
RECESS = [(*seat(HOLE), .0054, .0056), (*seat(SCREW), .0049, .0044)]          # the two round recesses: place, direction, radius, depth
def world(p): return body((np.asarray(p, float)-ZERO)@AX, False)
