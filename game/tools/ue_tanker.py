"""Runs inside Unreal: brings the KC-135R tanker (vehicles/kc135r/export) into the project as one model with bones, three levels of detail and its own materials. Fan blades, lamp glass and doors are single sheets, so everything is drawn from both sides. python game/game.py build tanker"""
import os, sys, shutil; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal as U, ue_import as I
from ue_import import EA, Mat, log, task, texture
SRC = os.path.join(os.path.dirname(I.GAME), 'vehicles', 'kc135r', 'export'); D = '/Game/Vehicles/kc135r'; ST = U.MaterialSamplerType
def painted(k):
    """colour, roughness, metal and bumps from the painted pictures; Detail has no bumps"""
    T = {n: texture(os.path.join(SRC, 'textures', f'T_{k}_{n}.png'), D+'/textures', w) for n, w in (('BC', 'colour'), ('ORM', 'mask'), ('N', 'normal')) if os.path.exists(os.path.join(SRC, 'textures', f'T_{k}_{n}.png'))}
    m = Mat(f'{D}/M_{k}', two_sided=True); m.usage('SKELETAL_MESH'); q = m('TextureSample', texture=T['ORM'], sampler_type=ST.SAMPLERTYPE_MASKS); O = dict(colour=(m('TextureSample', texture=T['BC'], sampler_type=ST.SAMPLERTYPE_COLOR), 'RGB'), ao=(q, 'R'), rough=(q, 'G'), metal=(q, 'B'))
    if 'N' in T: T['N'].set_editor_property('flip_green_channel', True); EA.save_loaded_asset(T['N']); O['normal'] = (m('TextureSample', texture=T['N'], sampler_type=ST.SAMPLERTYPE_NORMAL), 'RGB')          # painted with green upwards, Unreal wants it downwards
    return m.out(**O)
def lamp(name):
    """every light has its own material, so that the game can switch it: Glow. The 14 signal lights for the pilot behind the tanker (M_PDL_...) start dark"""
    c = (1, .05, .02) if name.endswith(('RED', 'Red', 'Beacon')) else (.05, 1, .16) if name.endswith(('GRN', 'CENTRE', 'Green')) else (1, .86, .6); m = Mat(f'{D}/{name}', two_sided=True); m.usage('SKELETAL_MESH')
    return m.out(colour=m('Constant3Vector', constant=U.LinearColor(*[.25*v for v in c], 1)), rough=.3, glow=m('Multiply', {'A': m('Constant3Vector', constant=U.LinearColor(*c, 1)), 'B': m('ScalarParameter', parameter_name='Glow', default_value=0. if 'PDL' in name else 12.)}))
def window():
    """frame of the boom operator's window: dark olive paint with wear, rubber, bare metal; and the operator"""
    from ue_world import NOISE; mats = {}
    for n, (c, r, mt, w) in dict(metal=((.017, .018, .014), .78, .1, .5), lining=((.040, .042, .027), .72, .1, .45), rubber=((.006, .006, .006), .8, 0, .1), dark=((.002, .002, .002), .9, 0, 0), plate=((.30, .30, .27), .6, .1, .35), handle=((.10, .02, .012), .5, 0, .3),
            skin=((.40, .20, .135), .48, 0, .12), hair=((.013, .0085, .0055), .86, 0, .08), cup=((.026, .031, .025), .34, 0, .25), pad=((.007, .007, .007), .7, 0, .2), band=((.011, .011, .011), .45, 0, .2), steel=((.42, .42, .42), .3, 1, .1), suit=((.060, .066, .042), .92, 0, .28), mirror=((.80, .82, .80), .035, 1, 0), black=((.010, .010, .010), .6, 0, .2)).items():
        m = Mat(f'{D}/window/M_{n}', two_sided=True); P = m.code('return LWCToFloat(p);', 3, p=m('LocalPosition')); k = m.code(NOISE+'return saturate((.6*F::fb(P*.22)+.4*F::fb(P*1.3+7))*1.6-.35);', 1, P=P); mats[n] = m.out(colour=m.code('return C*(1+W*(K*1.7-.6))+W*.05*pow(K, 6);', 3, C=m('Constant3Vector', constant=U.LinearColor(*c, 1)), K=k, W=m('Constant', r=w)), rough=m.code('return saturate(R+(K-.5)*.25);', 1, R=m('Constant', r=r), K=k), metal=mt)
    for file, name in (('pod_window', 'PodWindow'), ('boomer_body', 'BoomerBody'), ('boomer_head', 'BoomerHead')):
        tmp = D+'/window/_in'; EA.delete_directory(tmp); o = U.InterchangePipelineStackOverride(); q = I.pipeline(False); q.mesh_pipeline.build_nanite = False; o.add_pipeline(q); task([os.path.join(SRC, file+'.glb')], tmp, o); f = [a for a in EA.list_assets(tmp, True) if isinstance(EA.load_asset(a), U.StaticMesh)][0]; a = EA.load_asset(f)
        for i, x in enumerate(a.get_editor_property('static_materials')): a.set_material(i, mats.get(str(x.get_editor_property('material_slot_name')).split('.')[0], mats['metal']))
        to = D+'/window/'+name; EA.does_asset_exist(to) and EA.delete_asset(to); EA.save_loaded_asset(a); EA.rename_asset(f, to); EA.delete_directory(tmp); b = a.get_bounds().box_extent; log('window of the boom operator:', name, round(b.x), round(b.y), round(b.z), 'cm')
def main():
    M = {'M_'+k: painted(k) for k in ('Fuselage', 'Wing', 'Nacelle', 'Boom', 'Detail')}; g = Mat(D+'/M_Glass', two_sided=True); g.usage('SKELETAL_MESH'); M['M_Glass'] = g.out(colour=g('Constant3Vector', constant=U.LinearColor(.012, .016, .018, 1)), rough=.06); log('tanker: textures and materials')
    o = U.FbxImportUI(); o.import_mesh = o.import_as_skeletal = True; o.import_animations = o.import_materials = o.import_textures = o.create_physics_asset = False; o.mesh_type_to_import = U.FBXImportType.FBXIT_SKELETAL_MESH; d = o.skeletal_mesh_import_data
    for k, v in dict(normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS, convert_scene=True, force_front_x_axis=False, import_uniform_scale=1.).items(): d.set_editor_property(k, v)          # the file counts in centimetres and its nose already points along +X
    for k in ('KC135R', 'KC135R_Skeleton', 'SK_KC135R_LOD0', 'SK_KC135R_LOD0_Skeleton'): EA.does_asset_exist(f'{D}/{k}') and EA.delete_asset(f'{D}/{k}')
    a = next(q for q in (EA.load_asset(p) for p in task([os.path.join(SRC, 'fbx', 'SK_KC135R_LOD0.fbx')], D, o)[0]) if isinstance(q, U.SkeletalMesh)); s = U.get_editor_subsystem(U.SkeletalMeshEditorSubsystem); [s.import_lod(a, l, os.path.join(SRC, 'fbx', f'SK_KC135R_LOD{l}.fbx')) for l in (1, 2)]
    L = []
    for q in a.get_editor_property('materials'): n = str(q.get_editor_property('material_slot_name')); M[n] = M.get(n) or lamp(n); q.set_editor_property('material_interface', M[n]); L.append(q)
    a.set_editor_property('materials', L); EA.save_loaded_asset(a); EA.rename_asset(a.get_path_name(), D+'/KC135R'); EA.save_directory(D, only_if_is_dirty=True, recursive=True); b = a.get_bounds().box_extent
    os.makedirs(os.path.join(I.DATA, 'kc135r'), exist_ok=True); shutil.copy(os.path.join(SRC, 'kc135_tanker_data.json'), os.path.join(I.DATA, 'kc135r', 'tanker.json')); log('tanker:', len(L), 'materials,', s.get_lod_count(a), 'levels of detail, half size in cm', round(b.x), round(b.y), round(b.z), 'done')
if __name__ == '__main__': 'window' in sys.argv or main(); window()
