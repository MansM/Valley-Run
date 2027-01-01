"""Runs inside Unreal (python game/game.py py game/tools/ue_import.py [group ...]): brings the F-16 (game/export/f16c) into the project; the other ue_*.py scripts use its helpers. Models as Nanite or, with shape keys, as skeletal meshes; textures; materials."""
import unreal as U, glob, json, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.dirname(HERE); EXP = os.path.join(GAME, 'export'); F16 = os.path.join(os.path.dirname(GAME), 'vehicles', 'f16c'); EJ = os.path.join(EXP, 'f16c'); DATA = os.path.join(GAME, 'Content', 'Data')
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
    if dest.startswith('/Game/Vehicles/f16c/'): t.set_editor_property('never_stream', True)          # always sharp in the cockpit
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
    d = f'/Game/Vehicles/f16c/{group}'; e = os.path.join(EJ, group, f'{group}_e.png'); T = {k: texture(os.path.join(EJ, group, f'{group}_{k}.png'), d, v) for k, v in (('bc', 'colour'), ('n', 'normal'), ('orm', 'mask')) if os.path.exists(os.path.join(EJ, group, f'{group}_{k}.png'))}
    if len(T) < 3: raise SystemExit(f'{group}: textures are missing, only {sorted(T)} found. Bake it first (game.py build)')
    m = Mat(f'{d}/M_{group}', two_sided=True); m.usage('NANITE', 'SKELETAL_MESH', 'MORPH_TARGETS'); S = U.MaterialSamplerType; O = {}
    if 'bc' in T: O['colour'] = (m('TextureSample', texture=T['bc'], sampler_type=S.SAMPLERTYPE_COLOR), 'RGB')
    if 'n' in T: O['normal'] = (m('TextureSample', texture=T['n'], sampler_type=S.SAMPLERTYPE_NORMAL), 'RGB')
    if 'orm' in T: q = m('TextureSample', texture=T['orm'], sampler_type=S.SAMPLERTYPE_MASKS); O['rough'] = (q, 'G'); O['metal'] = (q, 'B')
    if os.path.exists(e): t = texture(e, d, 'glow'); q = m('TextureSample', texture=t, sampler_type=S.SAMPLERTYPE_COLOR); O['glow'] = m('Multiply', {'A': (q, 'RGB'), 'B': m('ScalarParameter', parameter_name='Glow', default_value=3.)})
    f = os.path.join(EJ, group, f'{group}_ao.png'); shade = None
    if os.path.exists(f) and 'colour' in O:          # soft shadows in the corners: less colour, less shine and less light from the sky there
        q = m('TextureSample', texture=texture(f, d, 'grey'), sampler_type=S.SAMPLERTYPE_LINEAR_GRAYSCALE); shade = (q, 'R'); O['ao'] = shade; O['colour'] = m.code('return C*lerp(.30, 1, smoothstep(0, 1, A));', 3, C=O['colour'], A=shade)
    if group in ('panel', 'sides', 'cockpit'): O['spec'] = m.code('return .2*A;', 1, A=shade) if shade else .2          # matte black paint: with the usual .5 the hood above the panel shone beige in the sun
    return m.out(**O), T
def specials():
    """glass, HUD symbols, live displays, flames"""
    d = '/Game/Vehicles/f16c/special'; B = U.BlendMode; SH = U.MaterialShadingModel; R = {}; TL = U.TranslucencyLightingMode
    # HUD symbols: focused at infinity. Which symbol a point of the glass shows depends only on the direction the eye looks through it (film/rig.py)
    m = Mat(d+'/M_HudSymbols', blend_mode=B.BLEND_ADDITIVE, shading_model=SH.MSM_UNLIT, two_sided=False, translucency_pass=U.MaterialTranslucencyPass.MTP_AFTER_MOTION_BLUR); m.usage('SKELETAL_MESH')
    cam, pos = m('CameraPositionWS'), m('WorldPosition'); P = {k: m('VectorParameter', parameter_name=k, default_value=U.LinearColor(*v, 0)) for k, v in (('Right', (0, 1, 0)), ('Nose', (1, 0, 0)), ('Up', (0, 0, 1)))}
    uv = m.code('float3 v = normalize(P-C); float f = max(dot(v, N), .01); return float2(dot(v, R)/f/.38+.5, .5-(dot(v, U)/f+.055)/.38);', 2, P=pos, C=cam, R=P['Right'], N=P['Nose'], U=P['Up'])
    t = m('TextureSampleParameter2D', {'UVs': uv}, parameter_name='Picture', texture=U.load_asset('/Engine/EngineResources/Black'), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR)
    g = m.code('float2 q = step(0, UV)*step(UV, 1); return float3(.03, 1., .14)*S*q.x*q.y*Bright;', 3, UV=uv, S=(t, 'R'), Bright=m('ScalarParameter', parameter_name='Bright', default_value=6.)); R['HudSymbols'] = m.out(glow=g)
    # a lamp whose picture is a piece of the sheet of live displays: Box = left, top, width, height as parts of the sheet (refuelling lights)
    m = Mat(d+'/M_Lamp', shading_model=SH.MSM_UNLIT); v = m('VectorParameter', parameter_name='Box', default_value=U.LinearColor(0, 0, 1, 1)); t = m('TextureSampleParameter2D', {'UVs': m.code('return float2(B.x+UV.x*B.z, B.y+UV.y*H);', 2, UV=m('TextureCoordinate'), B=(v, 'RGB'), H=(v, 'A'))}, parameter_name='Picture', texture=U.load_asset('/Engine/EngineResources/Black'), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR); R['Lamp'] = m.out(glow=m('Multiply', {'A': (t, 'RGB'), 'B': m('ScalarParameter', parameter_name='Bright', default_value=2.2)}))
    # glare of a lamp that shines towards the camera: a sharp point with a faint rim, as in a lens; light only
    m = Mat(d+'/M_Glare', blend_mode=B.BLEND_ADDITIVE, shading_model=SH.MSM_UNLIT, two_sided=True); R['Glare'] = m.out(glow=m.code('float r = length(UV-.5)*2; float e = saturate(1-r); return C*G*e*e*(pow(1+r*r*2500, -1.5)*6+pow(1+r*r*160, -1.5)*.12);', 3, UV=m('TextureCoordinate'), C=m('Constant3Vector', constant=U.LinearColor(1, .90, .74, 1)), G=m('ScalarParameter', parameter_name='Glow', default_value=0.)))
    # hot air behind the engine: no colour of its own, only a trembling blur of what lies behind it. Looked at: F-16C in the evening, YouTube m06uWM_tABM, 0:17: lamps behind the standing jet dissolve into boiling blobs. Eight looks at the picture behind, each a little beside the point; what stands in front of the hot air is not taken
    m = Mat(d+'/M_Heat', blend_mode=B.BLEND_TRANSLUCENT, shading_model=SH.MSM_UNLIT, two_sided=True); s = m('ScalarParameter', parameter_name='Strength', default_value=0.); uv = m('TextureCoordinate'); tm = m('Time'); seed = m('ScalarParameter', parameter_name='Seed', default_value=0.); L = {}
    H = 'struct H { static float h(float3 p) { p = frac(p*.1031); p += dot(p, p.zyx+31.32); return frac((p.x+p.y)*p.z); } static float n(float3 p) { float3 i = floor(p), f = frac(p); f = f*f*(3-2*f); return lerp(lerp(lerp(h(i), h(i+float3(1,0,0)), f.x), lerp(h(i+float3(0,1,0)), h(i+float3(1,1,0)), f.x), f.y), lerp(lerp(h(i+float3(0,0,1)), h(i+float3(1,0,1)), f.x), lerp(h(i+float3(0,1,1)), h(i+float3(1,1,1)), f.x), f.y), f.z); } }; '
    MO = U.MaterialSceneAttributeInputMode.OFFSET_FRACTION
    # hot air bends the light: what lies right behind it hardly moves, distant things do (1-Z/D, Z = hot air, D = what is behind). Looks that land on something much nearer than the point itself do not count, or a wing would smear over the sky
    far = m('SceneDepth'); near = lambda i: f'(D{i} > Z && 1-Z/max(D{i}, 1) > .6*(1-Z/max(D, 1)))'
    for i in range(8):
        o = m.code(H+f'float3 p = float3(UV*float2(9, 7)+float2(K*3.1+{i}*.7, K*7.7+T*2.4), T*4.5+K*11+{i}*.31); float2 w = float2(H::n(p), H::n(p+37))+.5*float2(H::n(p*2.7+5), H::n(p*2.7+41))-.75; float a = {i}*2.399; return (w*1.5+float2(cos(a), sin(a))*{(.15+i/8)**.5*.62:.3f})*S*float2(1, 2.4)*saturate(1-Z/max(D, 1));', 2, UV=uv, T=tm, K=seed, S=s, D=far, Z=m('PixelDepth')); L[f'C{i}'] = m('SceneColor', {'': o}, input_mode=MO); L[f'D{i}'] = m('SceneDepth', {'': o}, input_mode=MO)
    R['Heat'] = m.out(glow=m.code('float3 c = 0; float w = 0; '+' '.join(f'if ({near(i)}) {{ c += C{i}.rgb; w += 1; }}' for i in range(8))+' return c/max(w, .001);', 3, Z=m('PixelDepth'), D=far, **L), opacity=m.code('float r = length(UV-.5)*2, k = saturate(1-r); float w = 0; '+' '.join(f'w += {near(i)};' for i in range(8))+' return saturate(k*k*(3-2*k)*1.6)*O*(w > .5);', 1, UV=uv, Z=m('PixelDepth'), D=far, O=m('ScalarParameter', parameter_name='Cover', default_value=1.), **{k: v for k, v in L.items() if k[0] == 'D'}))
    # a soft little cloud for smoke and fuel spray (Puff in VRJet): lit by sun and sky like thin smoke, torn by noise, without a hard line where it meets the ground. Seed: another look; Torn: how ragged; Cover: how thick
    m = Mat(d+'/M_Cloud', blend_mode=B.BLEND_TRANSLUCENT, shading_model=SH.MSM_DEFAULT_LIT, two_sided=True, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL); P = lambda n, v: m('ScalarParameter', parameter_name=n, default_value=v)
    o = m.code(H+'float2 q = UV-.5; float r = length(q)*2; float3 p = float3(UV*3.2+float2(K*.37, K*.73), K*.19); float n = H::n(p)*.55+H::n(p*2.3+7)*.28+H::n(p*5.1+3)*.17; float body = saturate(1-r); body = body*body*(3-2*body); float a = saturate(body*1.25-To*(1-n)*1.15); return saturate(a*C*saturate((D-Z)/S));', 1, UV=m('TextureCoordinate'), K=P('Seed', 0.), To=P('Torn', .4), C=P('Cover', 0.), D=m('SceneDepth'), Z=m('PixelDepth'), S=P('Soft', 14.))
    R['Cloud'] = m.out(colour=m.code('return float3(.94, .98, 1.05)*W;', 3, W=P('White', .6)), rough=1., spec=0., opacity=o)
    # vapour in hard turns (Vapour in VRJet). M_Vapour: pieces of the clouds over the wing roots; At = where the piece lies along the cloud, so the grain runs through from one piece to the next and streams back with the air. M_Trail: the ribbon behind a wing tip, thickness in the alpha of its corners
    m = Mat(d+'/M_Vapour', blend_mode=B.BLEND_TRANSLUCENT, shading_model=SH.MSM_DEFAULT_LIT, two_sided=True, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL); P = lambda n, v: m('ScalarParameter', parameter_name=n, default_value=v)
    o = m.code(H+'float2 q = UV-.5; float r = length(q)*2; float3 p = float3((At+q.x*L)*.9, q.y*W*2.6+K, K*.7+At*.15); float n = H::n(p*1.3)*.5+H::n(p*3.1+7)*.3+H::n(p*6.7+3)*.2; float body = saturate(1-r); body = body*body*(3-2*body); float a = saturate(body*1.2-To*(1-n)); return saturate(a*C*saturate((D-Z)/S));', 1, UV=m('TextureCoordinate'), At=P('At', 0.), L=P('Long', 1.), W=P('Wide', 1.), K=P('Seed', 0.), To=P('Torn', .5), C=P('Cover', 0.), D=m('SceneDepth'), Z=m('PixelDepth'), S=P('Soft', 20.))
    R['Vapour'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.90, .93, .97, 1)), rough=1., spec=0., opacity=o)
    m = Mat(d+'/M_Trail', blend_mode=B.BLEND_TRANSLUCENT, shading_model=SH.MSM_DEFAULT_LIT, two_sided=True, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    o = m.code(H+'float e = saturate(1-abs(UV.y*2-1)); e = pow(e, 1.6); float n = H::n(float3(UV.x*.55, UV.y*1.5, 3))*.6+H::n(float3(UV.x*1.7, UV.y*3, 9))*.4; return saturate(e*A*saturate(.35+(n-.38)*2.2)*saturate((D-Z)/25)*smoothstep(300, 1600, Z));', 1, UV=m('TextureCoordinate'), A=(m('VertexColor'), 'A'), D=m('SceneDepth'), Z=m('PixelDepth'))
    R['Trail'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.90, .93, .97, 1)), rough=1., spec=0., opacity=o)
    m = Mat(d+'/M_Live', shading_model=SH.MSM_UNLIT if False else SH.MSM_DEFAULT_LIT); m.usage('NANITE'); c = m('TextureCoordinate', coordinate_index=1); t = m('TextureSampleParameter2D', {'UVs': c}, parameter_name='Picture', texture=U.load_asset('/Engine/EngineResources/Black'), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR); R['Live'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.008, .008, .009, 1)), rough=.28, glow=m('Multiply', {'A': (t, 'RGB'), 'B': m('ScalarParameter', parameter_name='Bright', default_value=4.)}))
    def glass(n, tint, refl, power, rough=.04, col=(1, 1, 1), mirror=False):
        """mirror: opacity is how much the glass reflects at this angle, and what it adds is a pure mirror picture; otherwise Unreal weakens the reflection twice"""
        m = Mat(f'{d}/M_{n}', blend_mode=B.BLEND_TRANSLUCENT, shading_model=SH.MSM_DEFAULT_LIT, translucency_lighting_mode=TL.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False); m.usage('SKELETAL_MESH')
        fr = m('Fresnel', exponent=power, base_reflect_fraction=refl); R[n] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(*([c*.9 for c in col] if mirror else [c*.02 for c in col]), 1)), metal=1. if mirror else 0., spec=.5, rough=rough, opacity=m('Add', {'A': fr, 'B': m('Constant', r=tint)}))
    glass('Canopy', .0, .055, 4.5, .03, (1., .96, .84), True); glass('Glass', .03, .03, 4.); glass('DialGlass', .0, .025, 4.); glass('HudGlass', .02, .015, 4.5, .02, (.6, 1.2, .8))
    m = Mat(d+'/M_Visor', shading_model=SH.MSM_DEFAULT_LIT); m.usage('NANITE'); fr = m('Fresnel', exponent=3., base_reflect_fraction=.3); R['Visor'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.30, .15, .035, 1)), metal=1., rough=.09)
    for n, c in (('GearGreen', (.02, 1., .16)), ('GearRed', (1., .04, .02))): m = Mat(f'{d}/M_{n}'); m.usage('NANITE'); R[n] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(*[q*.10 for q in c], 1)), rough=.3, glow=m('Multiply', {'A': m('Constant3Vector', constant=U.LinearColor(*c, 1)), 'B': m('ScalarParameter', parameter_name='Glow', default_value=0.)}))
    # position lights and strips of the jet: materials of their own, because in the common texture their light spilled over onto the fan and the nozzle
    for n, c in (('NavGreen', (.03, .75, .22)), ('NavRed', (.85, .035, .02)), ('NavStrip', (.0625, .07, .04125))): m = Mat(f'{d}/M_{n}'); m.usage('NANITE'); R[n] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(*[q*.3 for q in c], 1)), rough=.15, glow=m('Constant3Vector', constant=U.LinearColor(*[q*1.3 for q in c], 1)))
    m = Mat(f'{d}/M_Collar', two_sided=True); m.usage('NANITE'); R['Collar'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.17, .18, .115, 1)), rough=.92)
    # landing lights: a beam, so they are very bright seen from the front and much weaker from the side
    m = Mat(f'{d}/M_GearWhite'); m.usage('NANITE'); R['GearWhite'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.6, .62, .64, 1)), rough=.08, glow=m.code('float c = saturate(dot(V, N)); return float3(1., .95, .86)*G*(.12+pow(c, 10.));', 3, V=m('CameraVectorWS'), N=m('PixelNormalWS'), G=m('ScalarParameter', parameter_name='Glow', default_value=0.)))
    m = Mat(d+'/M_Rwr', shading_model=SH.MSM_DEFAULT_LIT); m.usage('NANITE'); p = os.path.join(F16, 'cockpit', 'tex', 'rwr.png')
    if os.path.exists(p): t = texture(p, '/Game/Vehicles/f16c/live', 'colour'); q = m('TextureSample', {'UVs': m('TextureCoordinate', coordinate_index=1)}, texture=t, sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR); R['Rwr'] = m.out(colour=m('Constant3Vector', constant=U.LinearColor(.008, .008, .008, 1)), rough=.28, glow=m('Multiply', {'A': (q, 'RGB'), 'B': m('Constant', r=2.5)}))
    # afterburner: the layers, colours and formulas of the film (flame(), glow() and materials() in vehicles/f16c/airframe/airframe.py). Light only, added to what is behind it. t = along a layer, 0 at its beginning; s = metres behind the nozzle lip
    info = json.load(open(os.path.join(EJ, 'airframe', 'parts.json'))); lip = info['Flame sheath']['from']+.025; CELL = 1.0195
    def ramp(st): return 'float3 k = float3(%g, %g, %g); ' % st[0][1]+''.join('k = lerp(k, float3(%g, %g, %g), smoothstep(%g, %g, t)); ' % (*c1, a, b) for (a, _), (b, c1) in zip(st, st[1:]))
    N3 = """struct F { static float h(float3 p) { p = frac(p*.1031); p += dot(p, p.zyx+31.32); return frac((p.x+p.y)*p.z); }
 static float n(float3 p) { float3 i = floor(p), f = frac(p); f = f*f*(3-2*f); return lerp(lerp(lerp(h(i), h(i+float3(1,0,0)), f.x), lerp(h(i+float3(0,1,0)), h(i+float3(1,1,0)), f.x), f.y), lerp(lerp(h(i+float3(0,0,1)), h(i+float3(1,0,1)), f.x), lerp(h(i+float3(0,1,1)), h(i+float3(1,1,1)), f.x), f.y), f.z); }
 static float fb(float3 p) { return n(p)*.52+n(p*2.03+7.1)*.26+n(p*4.1+3.7)*.14+n(p*8.3+1.9)*.08; }
 static float g(float v, float a, float b, float c, float d) { return lerp(c, d, saturate((v-a)/(b-a))); } };
"""
    # name: colours along t, strength, edge (c0), base, flicker, shock cells, calmer end-on, spokes, stretch
    looks = {'combustion': (((0, (.35, .12, .03)), (.03, (.95, .44, .13)), (.055, (1., .50, .15)), (.075, (.62, .24, .06)), (.16, (.20, .07, .02)), (.5, (.07, .022, .010)), (1, (0, 0, 0))), .95, 0, 1., .75, 0, 0, 24, (13., 1.5, 13.)),
        'sheath': (((0, (.05, .08, .22)), (.05, (.26, .38, 1.)), (.20, (.34, .38, .80)), (.42, (.42, .25, .30)), (.65, (.38, .16, .09)), (1, (0, 0, 0))), .28, .26, .035, .75, 0, .3, 0, (6.5, .8, 6.5)), 'flame': (((0, (0, 0, 0)), (.05, (.10, .06, .10)), (.12, (.82, .40, .24)), (.35, (.98, .42, .18)), (.65, (.62, .20, .08)), (1, (0, 0, 0))), .30, .42, .12, .75, .85, .4, 0, (6.5, .8, 6.5)),
        'core': (((0, (0, 0, 0)), (.07, (.14, .11, .18)), (.18, (.44, .34, .52)), (.5, (.58, .28, .20)), (1, (0, 0, 0))), .16, .5, .20, .5, .5, .5, 0, (6.5, .8, 6.5)), 'diamond': (((0, (0, 0, 0)), (.12, (.10, .05, .03)), (.34, (.52, .27, .13)), (.50, (1., .60, .32)), (.60, (.62, .31, .14)), (.85, (.16, .07, .03)), (1, (0, 0, 0))), .48, -2.9, 0, .55, 0, .75, 0, (6.5, .8, 6.5)), 'nozzleheat': None}
    for n, q in looks.items():
        m = Mat(f'{d}/M_Flame_{n}', blend_mode=B.BLEND_ADDITIVE, shading_model=SH.MSM_UNLIT, two_sided=True); m.usage('SKELETAL_MESH', 'MORPH_TARGETS'); TS = U.MaterialPositionTransformSource; lp = m('TransformPosition', {'': m('WorldPosition')}, transform_source_type=TS.TRANSFORMPOSSOURCE_WORLD, transform_type=TS.TRANSFORMPOSSOURCE_LOCAL); vl = m('Transform', {'': m('CameraVectorWS')}, transform_source_type=U.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=U.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
        kw = dict(UV=m('TextureCoordinate'), V=m('CameraVectorWS'), N=m('PixelNormalWS'), VL=vl, L=lp, T=m('Time'), B=m('ScalarParameter', parameter_name='Burn', default_value=0.), G=m('ScalarParameter', parameter_name='Bright', default_value=2.4)); head = N3+f'float t = 1-UV.y; float3 P = float3(L.x, -L.y, L.z)*.01; float s = -P.y-({lip:.4f}); float c = saturate(abs(dot(V, N))); float an = atan2(P.x, P.z); '
        if q is None:                                                              # hot metal in the nozzle: rings of the liner, seams between the petals, fading to the lip
            body = 'float z = s+1.038; t = saturate((z+1.25)/2.29); '+ramp(((0, (1., .55, .18)), (.45, (1., .42, .105)), (.735, (.95, .34, .070)), (.775, (1., .33, .062)), (.85, (.58, .140, .026)), (.93, (.21, .036, .010)), (1, (.075, .010, .008))))+'float st = F::fb(P*float3(24, 2, 24)), b = F::fb(P*float3(6, 2, 6)+3); float w = abs(frac(an*15/6.28318)-.5)*2, seam = lerp(.45, 1, saturate((1-w)/.10)); float li = F::g(cos(z*89.12), -1, .4, .45, 1)*F::g(b, .3, .7, .6, 1.15), cv = seam*F::g(st, .3, .7, .75, 1.1), dv = seam*F::g(st, .3, .7, .7, 1.1)*F::g(w-F::g(z, .52, .86, .3, 1.15), .16, -.22, .22, 1); float a = z < .245 ? li : z < .5085 ? cv : dv; a *= F::g(abs(z-.513), .004, .010, .12, 1)*F::g(b, .3, .7, .8, 1.12); return k*(a*.85*G*B);'
        else:
            st, strength, c0, base, noise, cell, endon, spokes, sr = q
            edge = 'float a = 1; ' if c0 == 0 else f'float a = pow(c, {-c0:g}); ' if c0 < 0 else f'float x = c/{c0:g}; float a = x*x*exp(2*(1-x))*{1-base:g}+saturate(x)*{base:g}; '
            body = edge+'float ns = F::fb(P*float3(%g, %g, %g)+float3(T*3.1, T*13., -T*2.3)); a *= F::g(ns, .32, .68, %g, %g); ' % (*sr, 1-noise, 1+noise*.5)+(f'a *= F::g(cos((s-{.52*CELL:g})*{6.28318/CELL:g}), -1, 1, {1-cell:g}, 1); ' if cell else '')+(f'a *= F::g(cos(an*{spokes})+(ns-.5)*5, -.9, .6, .3, 1); ' if spokes else '')+(f'a *= 1-pow(abs(VL.y), 6)*{endon:g}; ' if endon else '')+(f'a *= pow(.8, floor(max(s, 0)/{CELL:g})); ' if n == 'diamond' else '')+ramp(st)+f'return k*(a*{strength:g}*G*B);'
        R['Flame_'+n] = m.out(glow=m.code(head+body, 3, **kw))
    return R
# ------------------------------------------------------------------ models
def pipeline(soft):
    p = U.InterchangeGenericAssetsPipeline(); p.material_pipeline.import_materials = False; p.material_pipeline.texture_pipeline.import_textures = False; p.animation_pipeline.import_animations = False; c = p.common_meshes_properties; c.import_lods = False; c.recompute_normals = False; c.recompute_tangents = True; c.use_mikk_t_space = True; c.use_full_precision_u_vs = True; c.use_high_precision_tangent_basis = True
    c.force_all_mesh_as_type = U.InterchangeForceMeshType.IFMT_SKELETAL_MESH if soft else U.InterchangeForceMeshType.IFMT_STATIC_MESH; q = p.mesh_pipeline; q.import_static_meshes = not soft; q.import_skeletal_meshes = soft; q.combine_static_meshes_behavior = U.InterchangeCombineStaticMeshesBehavior.ALL; q.import_morph_targets = True; q.create_physics_asset = False; q.build_nanite = not soft; return p
def models(group, mats):
    info = json.load(open(os.path.join(EJ, group, 'parts.json'))); dest = f'/Game/Vehicles/f16c/{group}'; n = 0
    for name, q in info.items():
        if name.startswith('_'): continue
        soft = bool(q['keys']); f = os.path.join(EJ, group, q['file']+'.glb'); want = f"{dest}/{q['file']}"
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
    [os.makedirs(os.path.join(DATA, d), exist_ok=True) for d in ('Fonts', 'f16c')]
    for f in ('B612Mono-Regular.ttf', 'B612Mono-Bold.ttf', 'BarlowCondensed-SemiBold.ttf', 'OFL B612Mono.txt', 'OFL Barlow.txt'): shutil.copy(os.path.join(F16, 'cockpit', 'fonts', f), os.path.join(DATA, 'Fonts', f))
    for g in ('airframe', 'gear', 'panel', 'sides', 'cockpit', 'seat', 'pilot'):
        p = os.path.join(EJ, g, 'parts.json')
        if os.path.exists(p): shutil.copy(p, os.path.join(DATA, 'f16c', g+'.json'))
    for n, k in (('mfd_stores', 'colour'), ('valley_map', 'colour')):
        p = os.path.join(EXP, 'world', n+'.png'); p = p if os.path.exists(p) else os.path.join(F16, 'cockpit', 'tex', n+'.png')
        if os.path.exists(p): texture(p, '/Game/Vehicles/f16c/live', k)
def main():
    groups = [a for a in sys.argv[1:] if not a.startswith('-')] or ['special', 'airframe', 'gear', 'panel', 'sides', 'cockpit', 'seat', 'pilot']; data(); mats = specials() if 'special' in groups or not EA.does_directory_exist('/Game/Vehicles/f16c/special') else {n[2:]: EA.load_asset('/Game/Vehicles/f16c/special/'+n) for n in (a.rsplit('/', 1)[1].split('.')[0] for a in EA.list_assets('/Game/Vehicles/f16c/special')) if n.startswith('M_')}; log('materials', *mats); groups = [g for g in groups if g != 'special']
    for g in groups:
        if not os.path.exists(os.path.join(EJ, g, 'parts.json')): log('nothing exported for', g); continue
        m, _ = baked(g); log(g, 'textures'); models(g, {**mats, g: m, 'Decal': m})
    EA.save_directory('/Game/Vehicles/f16c', only_if_is_dirty=True, recursive=True); log('done')
if __name__ == '__main__': main()
