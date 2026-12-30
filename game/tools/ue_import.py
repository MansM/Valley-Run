"""Runs inside Unreal (python game/game.py py game/tools/ue_import.py [group ...]): brings game/export into the project. Models as Nanite or, with shape keys, as skeletal meshes; textures; materials."""
import unreal as U, glob, json, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.dirname(HERE); EXP = os.path.join(GAME, 'export'); FILM = os.path.join(os.path.dirname(GAME), 'film'); DATA = os.path.join(GAME, 'Content', 'Data')
EA = U.EditorAssetLibrary; AT = U.AssetToolsHelpers.get_asset_tools(); ME = U.MaterialEditingLibrary; T0 = time.time()
def log(*a):
    t = 'IMPORT %6.1fs %s' % (time.time()-T0, ' '.join(map(str, a))); U.log(t)
    if os.environ.get('VR_LOG'): print(t, file=open(os.environ['VR_LOG'], 'a', encoding='utf-8'))
def task(files, dest, options=None):
    L = []
    for f in files: t = U.AssetImportTask(); t.filename = f; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = False; t.replace_existing_settings = True; t.options = options; L.append(t)
    AT.import_asset_tasks(L); return [list(t.imported_object_paths) for t in L]
# ------------------------------------------------------------------ textures
def texture(path, dest, kind, size=None):
    """kind: colour, normal, mask, glow, grey"""
    task([path], dest); n = os.path.splitext(os.path.basename(path))[0]; t = EA.load_asset(f'{dest}/{n}')
    if not t: log('NOT IMPORTED', path); return None
    t.set_editor_property('srgb', kind in ('colour', 'glow')); C = U.TextureCompressionSettings; t.set_editor_property('compression_settings', {'normal': C.TC_NORMALMAP, 'mask': C.TC_MASKS, 'grey': C.TC_GRAYSCALE}.get(kind, C.TC_BC7 if kind == 'colour' else C.TC_DEFAULT)); t.set_editor_property('lod_group', U.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if kind == 'normal' else U.TextureGroup.TEXTUREGROUP_WORLD); t.set_editor_property('mip_gen_settings', U.TextureMipGenSettings.TMGS_SHARPEN1 if kind == 'colour' else U.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    if size: t.set_editor_property('max_texture_size', size)
    if '/Jet/' in dest: t.set_editor_property('never_stream', True)          # always sharp in the cockpit
    EA.save_loaded_asset(t); return t
# ------------------------------------------------------------------ materials
class Mat:
    """a small helper to write a material as code"""
    def __init__(s, path, **kw):
        if EA.does_asset_exist(path): EA.delete_asset(path)
        d, n = path.rsplit('/', 1); s.m = AT.create_asset(n, d, U.Material, U.MaterialFactoryNew()); s.x = -400; s.y = 0
        for k, v in kw.items(): s.m.set_editor_property(k, v)
    def __call__(s, cls, inputs=None, **kw):
        s.y += 140; e = ME.create_material_expression(s.m, getattr(U, 'MaterialExpression'+cls), s.x-(s.y//2000)*350, s.y % 2000)
        for k, v in kw.items(): e.set_editor_property(k, v)
        for k, v in (inputs or {}).items():
            if isinstance(v, (int, float)): v = s('Constant', r=float(v))
            elif isinstance(v, tuple) and all(isinstance(q, (int, float)) for q in v): v = s('Constant3Vector', constant=U.LinearColor(*v, 1.)) if len(v) == 3 else s('Constant2Vector', r=v[0], g=v[1])
            n, out = v if isinstance(v, tuple) else (v, ''); ok = ME.connect_material_expressions(n, out, e, k)
            if not ok: log('NOT CONNECTED', s.m.get_name(), cls, k, out)
        return e
    def code(s, text, out=3, **inputs):
        """a few lines of HLSL. inputs by name; out = number of channels"""
        e = s('Custom'); O = U.CustomMaterialOutputType; e.set_editor_property('code', text); e.set_editor_property('output_type', {1: O.CMOT_FLOAT1, 2: O.CMOT_FLOAT2, 3: O.CMOT_FLOAT3, 4: O.CMOT_FLOAT4}[out]); L = []
        for k in inputs: c = U.CustomInput(); c.set_editor_property('input_name', k); L.append(c)
        e.set_editor_property('inputs', L)
        for k, v in inputs.items():
            if isinstance(v, (int, float)): v = s('Constant', r=float(v))
            n, o = v if isinstance(v, tuple) else (v, '')
            if not ME.connect_material_expressions(n, o, e, k): log('NOT CONNECTED', s.m.get_name(), 'code', k)
        return e
    def out(s, **kw):
        P = U.MaterialProperty; names = dict(colour=P.MP_BASE_COLOR, rough=P.MP_ROUGHNESS, metal=P.MP_METALLIC, normal=P.MP_NORMAL, glow=P.MP_EMISSIVE_COLOR, opacity=P.MP_OPACITY, mask=P.MP_OPACITY_MASK, spec=P.MP_SPECULAR, ao=P.MP_AMBIENT_OCCLUSION, wpo=P.MP_WORLD_POSITION_OFFSET, sub=P.MP_SUBSURFACE_COLOR, refraction=P.MP_REFRACTION)
        for k, v in kw.items():
            if isinstance(v, (int, float)): v = s('Constant', r=float(v))
            n, o = v if isinstance(v, tuple) else (v, '')
            if not ME.connect_material_property(n, o, names[k]): log('NOT CONNECTED', s.m.get_name(), k)
        ME.recompile_material(s.m); EA.save_loaded_asset(s.m); return s.m
    def usage(s, *u):
        for q in u: ME.set_base_material_usage(s.m, getattr(U.MaterialUsage, 'MATUSAGE_'+q))
def baked(group):
    """the material of a baked group"""
    d = f'/Game/Jet/{group}'; e = os.path.join(EXP, group, f'{group}_e.png'); T = {k: texture(os.path.join(EXP, group, f'{group}_{k}.png'), d, v) for k, v in (('bc', 'colour'), ('n', 'normal'), ('orm', 'mask')) if os.path.exists(os.path.join(EXP, group, f'{group}_{k}.png'))}
    m = Mat(f'{d}/M_{group}', two_sided=True); m.usage('NANITE', 'SKELETAL_MESH', 'MORPH_TARGETS'); S = U.MaterialSamplerType; O = {}
    if 'bc' in T: O['colour'] = (m('TextureSample', texture=T['bc'], sampler_type=S.SAMPLERTYPE_COLOR), 'RGB')
    if 'n' in T: O['normal'] = (m('TextureSample', texture=T['n'], sampler_type=S.SAMPLERTYPE_NORMAL), 'RGB')
    if 'orm' in T: q = m('TextureSample', texture=T['orm'], sampler_type=S.SAMPLERTYPE_MASKS); O['rough'] = (q, 'G'); O['metal'] = (q, 'B')
    if os.path.exists(e): t = texture(e, d, 'glow'); q = m('TextureSample', texture=t, sampler_type=S.SAMPLERTYPE_COLOR); O['glow'] = m('Multiply', {'A': (q, 'RGB'), 'B': m('ScalarParameter', parameter_name='Glow', default_value=3.)})
    return m.out(**O), T
def specials():
    """glass, HUD symbols, live displays, flames"""
    d = '/Game/Jet/special'; B = U.BlendMode; SH = U.MaterialShadingModel; R = {}; TL = U.TranslucencyLightingMode
    # HUD symbols: focused at infinity. Which symbol a point of the glass shows depends only on the direction the eye looks through it (film/rig.py)
    m = Mat(d+'/M_HudSymbols', blend_mode=B.BLEND_ADDITIVE, shading_model=SH.MSM_UNLIT, two_sided=False, translucency_pass=U.MaterialTranslucencyPass.MTP_AFTER_MOTION_BLUR); m.usage('SKELETAL_MESH')
    cam, pos = m('CameraPositionWS'), m('WorldPosition'); P = {k: m('VectorParameter', parameter_name=k, default_value=U.LinearColor(*v, 0)) for k, v in (('Right', (0, 1, 0)), ('Nose', (1, 0, 0)), ('Up', (0, 0, 1)))}
    uv = m.code('float3 v = normalize(P-C); float f = max(dot(v, N), .01); return float2(dot(v, R)/f/.38+.5, .5-(dot(v, U)/f+.055)/.38);', 2, P=pos, C=cam, R=P['Right'], N=P['Nose'], U=P['Up'])
    t = m('TextureSampleParameter2D', {'UVs': uv}, parameter_name='Picture', texture=U.load_asset('/Engine/EngineResources/Black'), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR)
    g = m.code('float2 q = step(0, UV)*step(UV, 1); return float3(.03, 1., .14)*S*q.x*q.y*Bright;', 3, UV=uv, S=(t, 'R'), Bright=m('ScalarParameter', parameter_name='Bright', default_value=9.)); R['HudSymbols'] = m.out(glow=g)
    m = Mat(d+'/M_Live', shading_model=SH.MSM_UNLIT if False else SH.MSM_DEFAULT_LIT); m.usage('NANITE'); c = m('TextureCoordinate', coordinate_index=1); t = m('TextureSampleParameter2D', {'UVs': c}, parameter_name='Picture', texture=U.load_asset('/Engine/EngineResources/Black'), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR); R['Live'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.008, .008, .009, 1)), rough=.28, glow=m('Multiply', {'A': (t, 'RGB'), 'B': m('ScalarParameter', parameter_name='Bright', default_value=4.)}))
    def glass(n, tint, refl, power, rough=.04, col=(1, 1, 1)):
        m = Mat(f'{d}/M_{n}', blend_mode=B.BLEND_TRANSLUCENT, shading_model=SH.MSM_DEFAULT_LIT, translucency_lighting_mode=TL.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False); m.usage('SKELETAL_MESH')
        fr = m('Fresnel', exponent=power, base_reflect_fraction=refl); R[n] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(*[c*.02 for c in col], 1)), metal=0., spec=.5, rough=rough, opacity=m('Add', {'A': fr, 'B': m('Constant', r=tint)}))
    glass('Canopy', .035, .02, 4.5, .03, (1.2, 1., .6)); glass('Glass', .03, .03, 4.); glass('DialGlass', .0, .025, 4.); glass('HudGlass', .02, .015, 4.5, .02, (.6, 1.2, .8))
    m = Mat(d+'/M_Visor', shading_model=SH.MSM_DEFAULT_LIT); m.usage('NANITE'); fr = m('Fresnel', exponent=3., base_reflect_fraction=.3); R['Visor'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.30, .15, .035, 1)), metal=1., rough=.09)
    for n, c in (('GearGreen', (.02, 1., .16)), ('GearRed', (1., .04, .02))): m = Mat(f'{d}/M_{n}'); m.usage('NANITE'); R[n] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(*[q*.10 for q in c], 1)), rough=.3, glow=m('Multiply', {'A': m('Constant3Vector', constant=U.LinearColor(*c, 1)), 'B': m('ScalarParameter', parameter_name='Glow', default_value=0.)}))
    m = Mat(d+'/M_Rwr', shading_model=SH.MSM_DEFAULT_LIT); m.usage('NANITE'); p = os.path.join(FILM, 'assets', 'cockpit', 'tex', 'rwr.png')
    if os.path.exists(p): t = texture(p, '/Game/Jet/live', 'colour'); q = m('TextureSample', {'UVs': m('TextureCoordinate', coordinate_index=1)}, texture=t, sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR); R['Rwr'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.008, .008, .008, 1)), rough=.28, glow=m('Multiply', {'A': (q, 'RGB'), 'B': m('Constant', r=2.5)}))
    # afterburner: light only. UV 1: round the flame, along it (0 at the nozzle). Edges fade with the angle of view
    looks = {'nozzleheat': ((1., .34, .09), 7., 0, 1.6), 'combustion': ((1., .62, .30), 16., 1, 1.2), 'sheath': ((.95, .30, .12), .75, 2, 2.2), 'flame': ((1., .42, .16), 2.6, 2, 1.8), 'core': ((1., .70, .42), 5.5, 2, 1.5), 'diamond': ((1., .74, .46), 9., 3, 1.3)}
    for n, (c, st, kind, pw) in looks.items():
        m = Mat(f'{d}/M_Flame_{n}', blend_mode=B.BLEND_ADDITIVE, shading_model=SH.MSM_UNLIT, two_sided=True); m.usage('SKELETAL_MESH', 'MORPH_TARGETS'); uv, burn, cv, nm, tm = m('TextureCoordinate'), m('ScalarParameter', parameter_name='Burn', default_value=0.), m('CameraVectorWS'), m('PixelNormalWS'), m('Time')
        body = 'float a = saturate(abs(dot(V, N))); float e = pow(a, %s); float y = UV.y; float n = .5+.5*sin(UV.x*37.7+T*31+y*9)*sin(UV.x*62.8-T*47+y*14); float w = %s; return float3(%s, %s, %s)*(%s*w*e*(.82+.18*n)*B);' % (pw, {0: '1.', 1: 'pow(1-y, .6)', 2: 'pow(saturate(1-y), 1.6)*smoothstep(0, .03, y)', 3: '1.'}[kind], *c, st)
        R['Flame_'+n] = m.out(glow=m.code(body, 3, UV=uv, V=cv, N=nm, T=tm, B=burn))
    return R
# ------------------------------------------------------------------ models
def pipeline(soft):
    p = U.InterchangeGenericAssetsPipeline(); p.material_pipeline.import_materials = False; p.material_pipeline.texture_pipeline.import_textures = False; p.animation_pipeline.import_animations = False; c = p.common_meshes_properties; c.import_lods = False; c.recompute_normals = False; c.recompute_tangents = True; c.use_mikk_t_space = True; c.use_full_precision_u_vs = True; c.use_high_precision_tangent_basis = True
    c.force_all_mesh_as_type = U.InterchangeForceMeshType.IFMT_SKELETAL_MESH if soft else U.InterchangeForceMeshType.IFMT_STATIC_MESH; q = p.mesh_pipeline; q.import_static_meshes = not soft; q.import_skeletal_meshes = soft; q.combine_static_meshes_behavior = U.InterchangeCombineStaticMeshesBehavior.ALL; q.import_morph_targets = True; q.create_physics_asset = False; q.build_nanite = not soft; return p
def models(group, mats):
    info = json.load(open(os.path.join(EXP, group, 'parts.json'))); dest = f'/Game/Jet/{group}'; n = 0
    for name, q in info.items():
        if name.startswith('_'): continue
        soft = bool(q['keys']); f = os.path.join(EXP, group, q['file']+'.glb'); want = f"{dest}/{q['file']}"
        for old in (want,):
            if EA.does_asset_exist(old): EA.delete_asset(old)
        tmp = f"{dest}/_in"; EA.delete_directory(tmp); opt = U.InterchangePipelineStackOverride(); opt.add_pipeline(pipeline(soft)); got = task([f], tmp, opt)[0]; found = [a for a in EA.list_assets(tmp, True) if isinstance(EA.load_asset(a), (U.StaticMesh, U.SkeletalMesh))]
        if not found: log('NO MESH', name, got); continue
        a = EA.load_asset(found[0])
        if isinstance(a, U.StaticMesh):
            sm = a.get_editor_property('static_materials'); names = [str(x.get_editor_property('material_slot_name')) for x in sm]
            for i, s in enumerate(names): a.set_material(i, pick(s, mats, group))
            nn = a.get_editor_property('nanite_settings'); see = any(k in ''.join(names) for k in ('Glass', 'Canopy', 'HudSymbols')); nn.set_editor_property('enabled', not see); a.set_editor_property('nanite_settings', nn)
        else:
            sm = a.get_editor_property('materials'); L = []
            for x in sm: x.set_editor_property('material_interface', pick(str(x.get_editor_property('material_slot_name')), mats, group)); L.append(x)
            a.set_editor_property('materials', L); names = [str(x.get_editor_property('material_slot_name')) for x in sm]
        EA.save_loaded_asset(a); EA.rename_asset(found[0], want); n += 1; k = [str(m.get_name()) for m in a.get_editor_property('morph_targets')] if soft and isinstance(a, U.SkeletalMesh) else ''
        log(name, type(a).__name__, names, k); EA.delete_directory(tmp)
    log(group, n, 'models')
def pick(slot, mats, group):
    s = slot.replace('UE_', '')
    for k in mats:
        if k.lower() == s.lower() or (k.startswith('Flame_') and s.lower().startswith(k.lower())): return mats[k]
    return mats.get(group)
def data():
    os.makedirs(os.path.join(DATA, 'Fonts'), exist_ok=True)
    for f in ('B612Mono-Regular.ttf', 'B612Mono-Bold.ttf', 'BarlowCondensed-SemiBold.ttf', 'OFL B612Mono.txt', 'OFL Barlow.txt'): shutil.copy(os.path.join(FILM, 'assets', 'cockpit', 'fonts', f), os.path.join(DATA, 'Fonts', f))
    for g in ('airframe', 'gear', 'panel', 'cockpit', 'seat', 'pilot'):
        p = os.path.join(EXP, g, 'parts.json')
        if os.path.exists(p): shutil.copy(p, os.path.join(DATA, g+'.json'))
    for n, k in (('mfd_stores', 'colour'), ('valley_map', 'colour')):
        p = os.path.join(EXP, 'world', n+'.png'); p = p if os.path.exists(p) else os.path.join(FILM, 'assets', 'cockpit', 'tex', n+'.png')
        if os.path.exists(p): texture(p, '/Game/Jet/live', k)
def main():
    groups = [a for a in sys.argv[1:] if not a.startswith('-')] or ['special', 'airframe', 'gear', 'panel', 'cockpit', 'seat', 'pilot']; data(); mats = specials() if 'special' in groups or not EA.does_directory_exist('/Game/Jet/special') else {n[2:]: EA.load_asset('/Game/Jet/special/'+n) for n in (a.rsplit('/', 1)[1].split('.')[0] for a in EA.list_assets('/Game/Jet/special')) if n.startswith('M_')}; log('materials', *mats); groups = [g for g in groups if g != 'special']
    for g in groups:
        if not os.path.exists(os.path.join(EXP, g, 'parts.json')): log('nothing exported for', g); continue
        m, _ = baked(g); log(g, 'textures'); models(g, {**mats, g: m, 'Decal': m})
    EA.save_directory('/Game/Jet', only_if_is_dirty=True, recursive=True); log('done')
if __name__ == '__main__': main()
