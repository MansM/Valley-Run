"""Exports the rigged aircraft.  python build.py tanker

export/fbx/SK_KC135R_LOD{0,1,2}.fbx   centimetres, Z up, X forward, one skinned mesh each
export/KC135R.glb                     metres, for quick viewing or Interchange
export/kc135_tanker_data.json         boom geometry, envelope, attach points, in Unreal axes
"""
import json
import os
import sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kc_blender as K  # noqa: E402

OUT = os.path.join(K.REPO, 'export')
os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)

for lod in (0, 1, 2):
    K.clear_scene()
    # Working in centimetres with a 0.01 scene scale keeps every node scale at 1.0,
    # which is what Unreal wants for skeletal meshes.
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 0.01
    arm, mesh = K.aircraft(lod, 100.0)
    for o in bpy.data.objects:
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, 'fbx', f'SK_KC135R_LOD{lod}.fbx'), use_selection=True,
        object_types={'ARMATURE', 'MESH'}, axis_forward='Y', axis_up='Z', global_scale=1.0,
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', bake_space_transform=False,
        mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False,
        primary_bone_axis='Y', secondary_bone_axis='X', use_armature_deform_only=False,
        bake_anim=False, path_mode='STRIP')
    print('LOD', lod, 'tris', sum(len(p.vertices) - 2 for p in mesh.data.polygons), 'verts', len(mesh.data.vertices))

K.clear_scene()
arm, mesh = K.aircraft(0)
K.gear(arm, True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'KC135R.glb'), export_format='GLB', export_animations=False,
                          export_image_format='JPEG', export_jpeg_quality=88, export_current_frame=False)
with open(os.path.join(OUT, 'kc135_tanker_data.json'), 'w') as f:
    json.dump(K.rig.tanker_data(), f, indent=1)
if '--blend' in sys.argv:
    path = os.path.join(OUT, 'KC135R.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.file.make_paths_relative()          # textures resolve next to the .blend on any machine
    bpy.ops.wm.save_as_mainfile(filepath=path)
    os.path.exists(path + '1') and os.remove(path + '1')
