"""Skeleton definition and the game-facing tanker data, independent of Blender.

Every bone has an explicit frame: X forward, Y left, Z up, then tilted so that the
bone turns about one of its own axes. Unreal mirrors Y on import, so in Unreal the
same bone reads X forward, Y right, Z up and the angles below are FRotator values.
"""
import math
import numpy as np
from . import spec as S
from . import airframe as A
from .meshlib import to_model


def ortho(x=(1, 0, 0), y=None, z=None):
    """Rotation matrix (columns X, Y, Z). The given y or z is kept exactly."""
    x = np.asarray(x, float)
    if y is not None:
        y = np.asarray(y, float) / np.linalg.norm(y)
        x = x - y * np.dot(x, y)
        x /= np.linalg.norm(x)
        return np.stack([x, y, np.cross(x, y)], 1)
    z = np.asarray((0, 0, 1) if z is None else z, float)
    z = z / np.linalg.norm(z)
    x = x - z * np.dot(x, z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def rot(axis, deg):
    """Unreal pitch/yaw/roll expressed as a matrix in the un-mirrored model frame."""
    a = math.radians(deg if axis == 'roll' else -deg)
    c, s = math.cos(a), math.sin(a)
    return np.array({'pitch': [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                     'yaw': [[c, -s, 0], [s, c, 0], [0, 0, 1]],
                     'roll': [[1, 0, 0], [0, c, -s], [0, s, c]]}[axis])


def _hinge(surf, s0, s1, h, side):
    def mid(s):
        return (surf.pos(s, np.array(h), True) + surf.pos(s, np.array(h), False)) / 2
    a, b = to_model(mid(s0)), to_model(mid(s1))
    if side < 0:
        a, b = a * [1, -1, 1], b * [1, -1, 1]
        return a, ortho(y=a - b)            # keep Y pointing left on both sides
    return a, ortho(y=b - a)


def nozzle_at(elev, azim, ext_ft):
    """Model-frame nozzle tip for a boom position (degrees, degrees, feet)."""
    L = S.BOOM['sheath'] + S.BOOM['tube_stub'] + ext_ft * S.FT
    return to_model(S.BOOM['pivot']) + rot('yaw', azim) @ rot('pitch', elev) @ np.array([-L, 0, 0])


def bones():
    """name -> dict(parent, head, R, dof, range, note). Parents come first."""
    I = np.eye(3)
    out = {}

    def add(name, parent, head, R=I, dof='', rng=None, note=''):
        out[name] = dict(parent=parent, head=np.asarray(head, float), R=np.asarray(R, float), dof=dof, range=rng, note=note)
    add('root', None, (0, 0, 0))
    pv = to_model(S.BOOM['pivot'])
    m = S.ENVELOPE
    Rb = rot('pitch', S.BOOM['stow_deg'])
    add('boom_yaw', 'root', pv, I, 'yaw', m['mech_azim'], 'positive swings the nozzle to aircraft left')
    add('boom_pitch', 'boom_yaw', pv, Rb, 'pitch', m['mech_elev'], 'pitch equals boom elevation, positive down; reference pose is stowed')
    L = S.BOOM['sheath'] + S.BOOM['tube_stub']
    tip = pv + Rb @ np.array([-L, 0, 0])
    add('boom_extend', 'boom_pitch', tip, Rb, 'x', (-S.BOOM['travel'] * 100, 0.0),
        'move along local -X by the extension in cm, relative to the reference pose')
    add('att_boom_nozzle', 'boom_extend', tip, Rb)
    for side, nm in ((1, 'l'), (-1, 'r')):
        g = math.radians(S.BOOM['rud_dihedral'])
        ax = Rb @ np.array([0, math.cos(g), side * math.sin(g)])
        add('ruddevator_' + nm, 'boom_pitch', pv + Rb @ np.array([-S.BOOM['ruddevator_at'], 0, 0.04]),
            ortho(x=Rb @ np.array([1, 0, 0]), y=ax), 'pitch', (-30.0, 30.0))
    for side, nm in ((1, 'l'), (-1, 'r')):
        for k, (a, b, h) in S.SURFACES.items():
            head, R = _hinge(A.WING, a, b, h, side)
            flap = k.startswith('flap')
            add(f'{k}_{nm}', 'root', head, R, 'pitch', (0.0, 50.0) if flap else (-20.0, 20.0), 'positive = trailing edge down')
    head, _ = _hinge(A.STAB, 0.0, 1.0, 0.45, 1)
    add('stabiliser', 'root', head * [1, 0, 1], I, 'pitch', (-10.0, 4.0), 'trim')
    for side, nm in ((1, 'l'), (-1, 'r')):
        head, R = _hinge(A.STAB, 0.62, A.STAB.semi - 0.32, S.STAB['elevator'], side)
        add('elevator_' + nm, 'stabiliser', head, R, 'pitch', (-25.0, 20.0), 'positive = trailing edge down')
    a = to_model(A.FIN.pos(0.1, np.array(S.FIN['rudder']), True)) * [1, 0, 1]
    b = to_model(A.FIN.pos(S.FIN['rudder_top'] * A.FIN.semi, np.array(S.FIN['rudder']), True)) * [1, 0, 1]
    add('rudder', 'root', a, ortho(z=b - a), 'yaw', (-25.0, 25.0), 'positive = trailing edge left')
    for n, (bl, fs, wl) in S.ENGINES.items():
        add(f'fan_{n}', 'root', to_model((fs + 1.12, bl, wl)), I, 'roll', None, 'spin')
    G, M = S.NOSE_GEAR, S.MAIN_GEAR
    add('gear_nose', 'root', to_model((G['fs'], 0, G['pivot_wl'])), I, 'pitch', (0.0, 92.0), '0 down, 92 folded forward; hide the bone once up')
    for side, nm in ((1, 'l'), (-1, 'r')):
        add('gear_main_' + nm, 'root', to_model((M['fs'], side * M['bl'], M['pivot_wl'])), I, 'roll',
            tuple(sorted((0.0, -86.0 * side))), f'0 down, {-86 * side} folded inboard; the bay is not modelled, so hide the bone once up')
    for k, (f0, f1, y0, y1) in A.DOORS.items():
        for side, nm in ((1, 'l'), (-1, 'r')):
            y = y1 if k == 'door_nose' else y0          # nose doors hinge outboard, main doors at the keel
            p, _ = A.belly_surf((f0 + f1) / 2, side * y)
            s = side if k == 'door_nose' else -side
            add(f'{k}_{nm}', 'root', to_model(p), I, 'roll', tuple(sorted((0.0, 88.0 * s))), f'0 closed, {88 * s} open')
    e = S.ENVELOPE
    c = nozzle_at(e['ideal_elev'], e['ideal_azim'], e['ideal_ext_ft'])
    ray = rot('pitch', e['ideal_elev']) @ np.array([-1.0, 0, 0])
    add('att_contact', 'root', c, I, note='centre of the refuelling envelope')
    add('att_precontact', 'root', c + ray * 50 * S.FT, I, note='50 ft back along the 30 deg boom line')
    add('att_boom_operator', 'root', to_model((34.25, 0, 4.25)), rot('yaw', 180) @ rot('pitch', -30.0), note='looks aft and 30 deg down')
    return out


RETRACT = {'gear_nose': 92.0, 'gear_main_l': -86.0, 'gear_main_r': 86.0}
GROUND_POSE = {k: v for k, v in (('door_nose_l', 88.0), ('door_nose_r', -88.0), ('door_main_l', -88.0), ('door_main_r', 88.0))}


def ue(v):
    """Model metres -> Unreal centimetres."""
    return [round(float(v[0]) * 100, 2), round(float(-v[1]) * 100, 2), round(float(v[2]) * 100, 2)]


def tanker_data():
    """Everything a refuelling script needs, in Unreal units and axes."""
    e, b = S.ENVELOPE, bones()
    ext = [round(x * S.FT * 100, 1) for x in e['contact_ext_ft']]
    ideal = e['ideal_ext_ft'] * S.FT * 100
    return {
        'units': 'cm, degrees; X forward, Y right, Z up; origin at wing quarter-MAC',
        'overall_cm': dict(length=S.LENGTH * 100, span=S.SPAN * 100, height_on_gear=S.HEIGHT * 100),
        'boom': {
            'pivot': ue(b['boom_pitch']['head']),
            'nozzle_radius_retracted': round((S.BOOM['sheath'] + S.BOOM['tube_stub']) * 100, 1),
            'max_extension': round(S.BOOM['travel'] * 100, 1),
            'stowed_elevation': S.BOOM['stow_deg'],
            'mechanical': {'elevation': e['mech_elev'], 'azimuth': e['mech_azim']},
            'contact_envelope': {'elevation': e['contact_elev'], 'azimuth': e['contact_azim'], 'extension': ext,
                                 'f16_elevation': [e['f16_min_elev'], e['contact_elev'][1]]},
            'ideal': {'elevation': e['ideal_elev'], 'azimuth': e['ideal_azim'], 'extension': round(ideal, 1)},
            'nozzle_formula': 'P = pivot + Yaw(az) * Pitch(el) * (-(nozzle_radius_retracted + ext), 0, 0)'},
        'director_lights': {
            'elevation_row': {'side': 'left', 'forward_to_aft': [f'M_PDL_ELEV_{n}' for n in S.PDL_ELEV]},
            'telescope_row': {'side': 'right', 'forward_to_aft': [f'M_PDL_TELE_{n}' for n in S.PDL_TELE]},
            'note': 'left row commands up/down from boom elevation, right row commands forward/aft from extension'},
        'attach_points': {k: {'parent': v['parent'], 'location': ue(v['head']), 'note': v['note']}
                          for k, v in b.items() if k.startswith('att_')},
        'bones': {k: {'parent': v['parent'], 'location': ue(v['head']), 'axis': v['dof'],
                      'range': None if v['range'] is None else [round(float(q), 1) for q in v['range']], 'note': v['note']}
                  for k, v in b.items() if v['dof']},
        'gear_retract_angles': RETRACT, 'hide_bones_in_flight': list(RETRACT), 'gear_down_door_angles': GROUND_POSE}
