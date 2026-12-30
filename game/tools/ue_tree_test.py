"""A small level with our trees (left) beside the conifer that comes with Unreal 5.9 (right), for comparison"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal as U, ue_import as I, ue_simple_map as M
L = U.get_editor_subsystem(U.LevelEditorSubsystem); A = U.get_editor_subsystem(U.EditorActorSubsystem); I.log('level', M.empty(L, A, '/Game/Maps/TreeTest')); M.light(A, (11., 29.))
g = A.spawn_actor_from_class(U.StaticMeshActor, U.Vector(0, 0, -50)); g.static_mesh_component.set_static_mesh(U.load_asset('/Engine/BasicShapes/Cube')); g.set_actor_scale3d(U.Vector(4000, 4000, 1)); g.static_mesh_component.set_material(0, U.load_asset('/Game/World/M_TestGrass'))
X = 60000; S = '/ProceduralVegetationEditor/SampleAssets/StarterContent/ConiferTree_01/PVE_Conifer_01'
for i, n in enumerate(('spruce_old', 'spruce_mid', 'pine_b', 'spruce_ragged')): a = A.spawn_actor_from_class(U.StaticMeshActor, U.Vector(X+(i % 2)*500, -4200+i*1000, 0)); a.static_mesh_component.set_static_mesh(U.load_asset('/Game/World/plants/'+n))
t = U.load_asset(S); b = t.get_bounds(); I.log('conifer height m', b.box_extent.z*2/100, 'bones', t.get_editor_property('skeleton') is not None)
for i in range(4): a = A.spawn_actor_from_class(U.SkeletalMeshActor, U.Vector(X+(i % 2)*500, 600+i*1000, 0)); a.skeletal_mesh_component.set_skeletal_mesh_asset(t); a.set_actor_rotation(U.Rotator(roll=0, pitch=0, yaw=i*97), False); a.set_actor_scale3d(U.Vector(1, 1, 1)*(1.+.12*i))
I.log('saved', L.save_current_level())
