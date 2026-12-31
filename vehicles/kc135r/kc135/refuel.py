"""Reference maths for the refuelling logic, in Unreal units and axes (cm, degrees).

Written to be ported to C++ or Blueprint. Points are in the tanker's own space:
X forward, Y right, Z up, origin at the actor root.
"""
import math
from .rig import tanker_data

_D = tanker_data()
_B = _D['boom']
PIVOT, R0 = _B['pivot'], _B['nozzle_radius_retracted']


def nozzle(elev, azim, ext):
    """Nozzle position for bone values boom_pitch=elev, boom_yaw=azim, extension=ext."""
    e, a, r = math.radians(elev), math.radians(azim), R0 + ext
    return (PIVOT[0] - r * math.cos(e) * math.cos(a), PIVOT[1] - r * math.cos(e) * math.sin(a), PIVOT[2] - r * math.sin(e))


def solve(target):
    """Boom elevation, azimuth and extension that put the nozzle on target (the receptacle)."""
    x, y, z = (t - p for t, p in zip(target, PIVOT))
    d = math.sqrt(x * x + y * y + z * z)
    return math.degrees(math.asin(-z / d)), math.degrees(math.atan2(-y, -x)), d - R0


def in_envelope(elev, azim, ext, f16=True):
    c = _B['contact_envelope']
    e = c['f16_elevation'] if f16 else c['elevation']
    return e[0] <= elev <= e[1] and c['azimuth'][0] <= azim <= c['azimuth'][1] and c['extension'][0] <= ext <= c['extension'][1]


# Half-width of the centre zone and of the green zone, as a share of the distance
# from ideal to limit. Chosen for playability; not from a published profile.
CENTRE, GREEN = 0.18, 0.60


def _row(value, ideal, limits, more, less):
    span = (limits[1] - ideal) if value > ideal else (ideal - limits[0])
    t = (value - ideal) / span
    if abs(t) <= CENTRE:
        return 'CENTRE'
    word, letter = more if t > 0 else less
    return letter if abs(t) > 1 else f'{word}_GRN' if abs(t) <= GREEN else f'{word}_RED'


def director_lights(elev, ext):
    """Material slots to light. A steeper boom means the receiver is low: command up.
    A longer boom means the receiver is too far back: command forward."""
    c, i = _B['contact_envelope'], _B['ideal']
    return ('M_PDL_ELEV_' + _row(elev, i['elevation'], c['elevation'], ('UP', 'U'), ('DN', 'D')),
            'M_PDL_TELE_' + _row(ext, i['extension'], c['extension'], ('FWD', 'F'), ('AFT', 'A')))
