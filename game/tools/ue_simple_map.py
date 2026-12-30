"""A plain world to test the jet: sun, sky, flat ground, a strip of concrete"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal as U, ue_import as I
def light(world_sub, sun=(151., 34.)):
    """sky of the film: sun low over the valley. sun = (degrees clockwise from north, height)"""
    S = world_sub.spawn_actor_from_class; V, R = U.Vector, U.Rotator; k = S(U.DirectionalLight, V(0, 0, 5000)); k.set_actor_rotation(R(roll=0, pitch=-sun[1], yaw=sun[0]+180), False); c = k.light_component
    for a, v in dict(intensity=9.5, atmosphere_sun_light=True, light_source_angle=.55, temperature=5600., use_temperature=True, dynamic_shadow_distance_movable_light=60000., cast_cloud_shadows=False).items(): c.set_editor_property(a, v)
    c.set_mobility(U.ComponentMobility.MOVABLE); S(U.SkyAtmosphere, V(0, 0, 0)); l = S(U.SkyLight, V(0, 0, 3000)); l.light_component.set_mobility(U.ComponentMobility.MOVABLE); l.light_component.set_editor_property('real_time_capture', True); l.light_component.set_editor_property('intensity', 2.3); l.light_component.set_editor_property('lower_hemisphere_is_black', False); S(U.VolumetricCloud, V(0, 0, 0))
    f = S(U.ExponentialHeightFog, V(0, 0, 0)).component
    for a, v in dict(fog_density=.0045, fog_height_falloff=.02, start_distance=60000.).items(): f.set_editor_property(a, v)
    p = S(U.PostProcessVolume, V(0, 0, 0)); p.set_editor_property('unbound', True); s = p.settings
    for a, v in dict(auto_exposure_min_brightness=0., auto_exposure_max_brightness=4., auto_exposure_bias=.55, auto_exposure_speed_up=4., auto_exposure_speed_down=2., bloom_intensity=.45, motion_blur_amount=.35, motion_blur_max=3., vignette_intensity=.25, ambient_occlusion_intensity=.5, film_grain_intensity=0., indirect_lighting_intensity=1.35, lumen_front_layer_translucency_reflections=True).items(): s.set_editor_property(a, v); s.set_editor_property('override_'+a, True)
    p.set_editor_property('settings', s); return k
def empty(L, A, path):
    if not I.EA.does_asset_exist(path): return L.new_level(path)
    ok = L.load_level(path); [A.destroy_actor(a) for a in A.get_all_level_actors() if not isinstance(a, U.WorldSettings)]; return ok
if __name__ == '__main__':
    L = U.get_editor_subsystem(U.LevelEditorSubsystem); A = U.get_editor_subsystem(U.EditorActorSubsystem); I.log('level', empty(L, A, '/Game/Maps/Valley')); light(A)
    def plate(x, y, z, sx, sy, mat, tag=None):
        a = A.spawn_actor_from_class(U.StaticMeshActor, U.Vector(x, y, z)); c = a.static_mesh_component; c.set_static_mesh(U.load_asset('/Engine/BasicShapes/Cube')); a.set_actor_scale3d(U.Vector(sx, sy, 1)); c.set_material(0, mat)
        if tag: c.set_editor_property('component_tags', [tag])
    def flat(n, c, r): m = I.Mat('/Game/World/'+n); return m.out(colour=m('Constant3Vector', constant=U.LinearColor(*c, 1)), rough=r)
    plate(0, 0, -51, 60000, 60000, flat('M_TestGrass', (.09, .13, .045), .95)); plate(120000, 0, -50, 3000, 45, flat('M_TestConcrete', (.32, .32, .31), .85), 'Concrete'); I.log('saved', L.save_current_level())
