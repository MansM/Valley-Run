"""Round-trip check of the FBX files.  <venv python> vehicles/kc135r/tests/check_fbx.py

Fails if units, axes, bone positions, weights or materials are not what the
Unreal notes promise."""
import os
import sys
import bpy
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
import kc_blender as K  # noqa: E402
from io_scene_fbx import parse_fbx  # noqa: E402

bad = []


def check(ok, msg):
    print(('ok    ' if ok else 'FAIL  ') + msg)
    if not ok:
        bad.append(msg)


for lod in (0, 1, 2):
    path = os.path.join(K.REPO, 'export', 'fbx', f'SK_KC135R_LOD{lod}.fbx')
    root, _ = parse_fbx.parse(path)
    g = next(e for e in root.elems if e.id == b'GlobalSettings')
    p70 = next(e for e in g.elems if e.id == b'Properties70')
    prop = {e.props[0].decode(): e.props[-1] for e in p70.elems}
    axes = tuple(prop[k] for k in ('UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign'))
    check(axes == (2, 1, 1, -1, 0, 1), f'LOD{lod} header is right-handed Z up, -Y front (Unreal needs no axis fix): {axes}')
    check(abs(prop['UnitScaleFactor'] - 1) < 1e-9, f'LOD{lod} unit is 1 cm: {prop["UnitScaleFactor"]}')
    objs = next(e for e in root.elems if e.id == b'Objects')
    scales, rots = [], []
    for m in (e for e in objs.elems if e.id == b'Model'):
        pp = next(e for e in m.elems if e.id == b'Properties70')
        for e in pp.elems:
            if e.props[0] == b'Lcl Scaling':
                scales.append(e.props[-3:])
            if e.props[0] == b'Lcl Rotation' and m.props[2] in (b'Null', b'Mesh'):
                rots.append(e.props[-3:])
    check(np.allclose(scales, 1, atol=1e-4), f'LOD{lod} all node scales are 1')
    check(np.allclose(rots, 0, atol=1e-3) if rots else True, f'LOD{lod} mesh and armature nodes are unrotated')

    K.clear_scene()
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False)
    mesh = next(o for o in bpy.data.objects if o.type == 'MESH')
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    v = np.array([mesh.matrix_world @ q.co for q in mesh.data.vertices])
    span = np.ptp(v[:, 1])
    check(abs(span - K.spec.SPAN) < 0.02, f'LOD{lod} span after re-import {span:.3f} m')
    check(v[:, 0].max() > 18.3 and v[:, 0].min() < -23, f'LOD{lod} nose points along +X')
    b = K.rig.bones()
    err = max(np.linalg.norm(np.array(arm.matrix_world @ arm.data.bones[n].head_local) - b[n]['head']) for n in b)
    check(err < 1e-3, f'LOD{lod} {len(b)} bones in place, worst error {err * 1000:.3f} mm')
    check(all(abs(sum(g.weight for g in q.groups) - 1) < 1e-4 and len(q.groups) == 1 for q in mesh.data.vertices),
          f'LOD{lod} every vertex rigidly weighted to one bone')
    names = {m.name for m in mesh.data.materials}
    check(all(f'M_PDL_ELEV_{n}' in names for n in K.spec.PDL_ELEV) and all(f'M_PDL_TELE_{n}' in names for n in K.spec.PDL_TELE),
          f'LOD{lod} all 14 director-light slots present ({len(names)} slots)')
sys.exit(1 if bad else 0)
