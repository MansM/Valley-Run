"""Turns the numpy parts into a rigged Blender mesh."""
import os
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from kc135 import airframe, rig, spec  # noqa: E402
from kc135.meshlib import to_model      # noqa: E402

TEX = os.path.join(REPO, 'export', 'textures')
LIGHTS = {'M_Light_Red': (1, .03, .02), 'M_Light_Green': (.02, 1, .18), 'M_Light_White': (1, .95, .85),
          'M_Light_Beacon': (1, .02, .01), 'M_Light_Flood': (1, .97, .9)}


def lin(c):
    return tuple(((v / 255) / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4) for v in c)


def pdl_colour(name):
    if name.endswith('RED'):
        return (1.0, 0.05, 0.02)
    if name.endswith('GRN') or name.endswith('CENTRE'):
        return (0.05, 1.0, 0.16)
    return (1.0, 0.86, 0.6)


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Specular IOR Level'].default_value = 0.4
    key = {'M_Fuselage': 'Fuselage', 'M_Wing': 'Wing', 'M_Nacelle': 'Nacelle', 'M_Boom': 'Boom', 'M_Detail': 'Detail'}.get(name)
    if key:
        def tex(kind, colour):
            n = nt.nodes.new('ShaderNodeTexImage')
            n.image = bpy.data.images.load(os.path.join(TEX, f'T_{key}_{kind}.png'), check_existing=True)
            n.image.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
            return n
        nt.links.new(tex('BC', True).outputs['Color'], b.inputs['Base Color'])
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(tex('ORM', False).outputs['Color'], sep.inputs['Color'])
        nt.links.new(sep.outputs['Green'], b.inputs['Roughness'])
        nt.links.new(sep.outputs['Blue'], b.inputs['Metallic'])
        if key != 'Detail':
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nm.inputs['Strength'].default_value = 0.6
            nt.links.new(tex('N', False).outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    elif name == 'M_Glass':
        b.inputs['Base Color'].default_value = (0.012, 0.016, 0.018, 1)
        b.inputs['Roughness'].default_value = 0.06
        b.inputs['Specular IOR Level'].default_value = 0.7
    else:
        c = LIGHTS.get(name) or pdl_colour(name)
        b.inputs['Base Color'].default_value = (*[0.25 * v + 0.05 for v in c], 1)
        b.inputs['Roughness'].default_value = 0.3
        b.inputs['Emission Color'].default_value = (*c, 1)
        b.inputs['Emission Strength'].default_value = 6.0 if name in LIGHTS else 1.5
    return m


def make_mesh(name, parts, k=1.0):
    """One mesh object, one vertex group per bone, one slot per material."""
    V, F, UV, MI, G, base = [], [], [], [], {}, 0
    mats = []
    for p in parts:
        v, f = p.welded()
        v = to_model(v) * k
        if p.mat not in mats:
            mats.append(p.mat)
        mi = mats.index(p.mat)
        # neighbouring span blocks share an internal wall; drop both copies
        seen = {}
        for face in f:
            seen[frozenset(face)] = seen.get(frozenset(face), 0) + 1
        for face, uv in zip(f, p.uv):
            # to_model mirrors the axes, so winding is reversed here
            face, uv = face[::-1], uv[::-1]
            if len(set(face)) < 3 or seen[frozenset(face)] > 1:
                continue
            F.append([i + base for i in face])
            UV.extend(uv)
            MI.append(mi)
        G.setdefault(p.bone, []).extend(range(base, base + len(v)))
        V.append(v)
        base += len(v)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.vstack(V).tolist(), [], F)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(UV, np.float32).ravel())
    me.polygons.foreach_set('material_index', MI)
    me.polygons.foreach_set('use_smooth', [True] * len(F))
    for m in mats:
        me.materials.append(material(m))
    if hasattr(me, 'use_auto_smooth'):          # Blender < 4.1
        me.use_auto_smooth = True
        me.auto_smooth_angle = np.radians(38)
    else:
        me.set_sharp_from_angle(angle=np.radians(38))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for bone, idx in G.items():
        ob.vertex_groups.new(name=bone).add(idx, 1.0, 'REPLACE')
    return ob


def make_armature(name, k=1.0):
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for n, b in rig.bones().items():
        e = arm.edit_bones.new(n)
        e.head = (0, 0, 0)
        e.tail = (0, 0.5 * k, 0)
        M = Matrix(b['R'].tolist()).to_4x4()
        M.translation = Vector((b['head'] * k).tolist())
        e.matrix = M
        e.length = 0.5 * k
        if b['parent']:
            e.parent = arm.edit_bones[b['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in ob.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return ob


def aircraft(detail=0, k=1.0, name='SK_KC135R'):
    mesh = make_mesh(name, airframe.build(detail), k)
    arm = make_armature('Armature', k)
    mesh.parent = arm
    mod = mesh.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    return arm, mesh


def pose(arm, bone, deg=0.0, x=0.0):
    """Set a bone the way Unreal would: degrees about its own axis, plus local X shift.

    boom_pitch takes the true elevation; its reference pose is the stowed angle."""
    b = rig.bones()[bone] if not hasattr(pose, 'c') else pose.c[bone]
    pb = arm.pose.bones[bone]
    if bone == 'boom_pitch':
        deg = deg - spec.BOOM['stow_deg']
    if b['dof'] in ('pitch', 'yaw', 'roll'):
        pb.rotation_quaternion = Matrix(rig.rot(b['dof'], deg).tolist()).to_quaternion()
    pb.location = (x, 0, 0)


pose.c = rig.bones()


def set_boom(arm, elev, azim, ext_ft):
    pose(arm, 'boom_yaw', azim)
    pose(arm, 'boom_pitch', elev)
    pose(arm, 'boom_extend', x=-ext_ft * spec.FT)


def gear(arm, down):
    """Gear up hides the leg bones, as HideBoneByName does in Unreal."""
    for n in rig.RETRACT:
        arm.pose.bones[n].scale = (1, 1, 1) if down else (1e-4,) * 3
    for n, a in rig.GROUND_POSE.items():
        pose(arm, n, a if down else 0)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
