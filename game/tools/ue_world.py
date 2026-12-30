"""Runs inside Unreal: builds the level /Game/Maps/Valley from game/export/world. python game/game.py py game/tools/ue_world.py [assets] [things] [level]"""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal as U, ue_import as I
from ue_import import EA, log, Mat, texture, EXP
W = os.path.join(EXP, 'world'); G = '/Game/World'; SOIL = dict(forest_floor=6., gravel_bar=6., riverbed=6., scree=8., cliff_rock=12.); INFO = json.load(open(os.path.join(W, 'world.json'))); L = INFO['land']
S = U.MaterialSamplerType; SRC = U.SamplerSourceMode; EL = U.get_editor_subsystem(U.LevelEditorSubsystem); A = U.get_editor_subsystem(U.EditorActorSubsystem)
def ue(x, y, z): return U.Vector(y*100, x*100, z*100)                 # film -> Unreal
NOISE = '''struct F {
 static float h(float2 p) { p = frac(p*float2(.1031, .1030)); p += dot(p, p.yx+33.33); return frac((p.x+p.y)*p.x); }
 static float n(float2 p) { float2 i = floor(p), f = frac(p); f = f*f*(3-2*f); return lerp(lerp(h(i), h(i+float2(1, 0)), f.x), lerp(h(i+float2(0, 1)), h(i+float2(1, 1)), f.x), f.y); }
 static float fb(float2 p) { return n(p)*.5+n(p*2.03+17.1)*.25+n(p*4.01+5.7)*.125+n(p*8.1+3.3)*.0625+.03; }
 static float ed(float f, float nz, float k) { return saturate((f+(nz-.5)*1.4-(.5-k/2))/k); }
}; '''
def land_material(far=False):
    """ground of the film (film3.py, ground_material): forest floor, cliff, scree, gravel bar and river bed, mixed by the masks of make_world.py; new: meadow grass, snow, and coarser rock detail for the distance"""
    m = Mat(G+('/M_Far' if far else '/M_Land'), tangent_space_normal=False); m.usage('NANITE'); T = {}
    pos = m('WorldPosition'); N = m('VertexNormalWS'); cam = m('CameraPositionWS'); P = m.code('return LWCToFloat(p)*.01;', 3, p=pos); D = m.code('return length(LWCToFloat(p)-LWCToFloat(c))*.01;', 1, p=pos, c=cam)
    uv = m.code('return float2((P.x-(%f))/%f, (P.y-(%f))/%f);' % (L['y0'], (L['nx']-1)*L['step'], L['x0'], (L['ny']-1)*L['step']), 2, P=P); kw = {k: m('TextureObject', texture=EA.load_asset(f'{G}/{k}'), sampler_type=S.SAMPLERTYPE_LINEAR_COLOR) for k in ('mask', 'tint')} if not far else {}
    for k in SOIL:
        for e in 'cn': kw[f'{k[:2]}_{e}'] = m('TextureObject', texture=EA.load_asset(f'{G}/soil_{k}_{e}'), sampler_type=S.SAMPLERTYPE_COLOR if e == 'c' else S.SAMPLERTYPE_LINEAR_COLOR)
    head = NOISE+'''
#define SM(t, uv) Texture2DSample(t, t##Sampler, uv)
#define TOP(t, s) SM(t, P.xy/s)
#define SIDE(t, s) (SM(t, float2(P.y, -P.z)/s)*wx+SM(t, float2(P.x, -P.z)/s)*wy)
float3 a = abs(N); float wz = saturate((a.z-.55)*4), sx = a.x/(a.x+a.y+1e-4); sx = saturate((sx-.5)*3+.5); float wx = (1-wz)*sx, wy = (1-wz)*(1-sx);
float n1 = F::fb(P.xy*.021), n2 = F::fb(P.xy*.11+P.z*.07), n3 = F::fb(P.xy*.0045+9.);
'''+('float4 k = SM(mask, UV), t = SM(tint, UV); float rock = k.r, bar = k.g, wet = k.b, snow = k.a, meadow = t.a; float3 tnt = t.rgb*1.4;' if not far else
     'float slp = sqrt(saturate(1-N.z*N.z))/max(N.z, .05), rl = P.z-.0052*(2600-P.x); float rock = saturate((slp+(n2-.5)*.8-.45)/.5+.8*saturate((rl-700+200*(n3-.5))/180)), bar = 0, wet = 0, meadow = saturate(1-rl/260)*(1-rock); float snow = saturate((rl-900+220*(n3-.5))/140)*(1-saturate((slp-.8)/.6)); float3 tnt = lerp(float3(.75, .92, .62), float3(1.12, 1.03, .92), rock);')+'''
float fr = F::ed(rock, n2, .35), fb = F::ed(bar, n2, .25), fw = saturate((wet-.3)/.4), fs = F::ed(rock*(1-rock)*3.4, n2, .3), gr = saturate((meadow+(n2-.5)*.5-.25)/.4)*(1-fr)*(1-fb)*(1-fw), sn = saturate((snow+(n2-.5)*.9-.35)/.3); float fade = saturate((D-120)/700), fade2 = saturate((D-900)/2600);
'''
    colour = m.code(head+'''
float4 cl = SIDE(cl_c, 12.)+TOP(cl_c, 12.)*wz, cb = SIDE(cl_c, 47.)+TOP(cl_c, 47.)*wz, cm = SIDE(cl_c, 190.)+TOP(cl_c, 190.)*wz; float3 cr = lerp(cl.rgb, cb.rgb, saturate((n1-.35)/.3)); cr = lerp(cr, cb.rgb*(.55+.9*cm.g/.25*.5), fade*.6); cr *= lerp(1, .55+1.8*cm.a, .35+.45*fade); cr *= 1+.16*sin(P.z*.23+n1*14)*(1-wz);
float3 x = lerp(TOP(fo_c, 6.).rgb*lerp(1, .6+1.6*F::fb(P.xy*.06), fade), cr, fr); x = lerp(x, (SIDE(sc_c, 8.)+TOP(sc_c, 8.)*wz).rgb, fs); x = lerp(x, TOP(gr_c, 6.).rgb, fb); x = lerp(x, TOP(ri_c, 6.).rgb, fw); x *= tnt*lerp(.72, 1.28, saturate((n1-.3)/.4));
float gn = F::fb(P.xy*1.7), g2 = F::fb(P.xy*.33); float3 gc = lerp(float3(.052, .078, .020), float3(.150, .158, .052), saturate(g2*1.5-.25+.35*(n3-.5)))*(.62+.9*gn*(1-fade)+.38*fade); x = lerp(x, gc, gr); x *= 1-.34*saturate(wet*1.6)*(1-fw*.3); return lerp(x, float3(.80, .84, .90)*(.86+.2*n2), sn);''', 3, P=P, N=N, D=D, UV=uv, **kw)
    normal = m.code(head+'''
#define NT(t, s) ((TOP(t, s).rg-.5)*3)
float3 o = 0; float2 q; float ck = lerp(1, .15, fade);
q = NT(fo_n, 6.); o += float3(q, 0)*(1-fr)*(1-fs)*(1-fb)*(1-gr*.7)*ck; q = NT(gr_n, 6.); o += float3(q, 0)*fb*ck; q = NT(ri_n, 6.); o += float3(q, 0)*fw*ck*.6;
float2 a1 = (SM(cl_n, float2(P.y, -P.z)/12.).rg-.5)*3, a2 = (SM(cl_n, float2(P.x, -P.z)/12.).rg-.5)*3, b1 = (SM(cl_n, float2(P.y, -P.z)/47.).rg-.5)*3, b2 = (SM(cl_n, float2(P.x, -P.z)/47.).rg-.5)*3, d1 = (SM(cl_n, float2(P.y, -P.z)/190.).rg-.5)*3, d2 = (SM(cl_n, float2(P.x, -P.z)/190.).rg-.5)*3; float2 u1 = a1*ck+b1*.9*(1-.5*fade2)+d1*.9, u2 = a2*ck+b2*.9*(1-.5*fade2)+d2*.9; float2 tp = NT(cl_n, 12.)*ck+NT(cl_n, 47.)*.8+NT(cl_n, 190.)*.8;
o += (float3(0, u1.x, -u1.y)*wx+float3(u2.x, 0, -u2.y)*wy+float3(tp, 0)*wz)*max(fr, fs)*(1-fb)*(1-fw); float e = .9; float g0 = F::fb(P.xy*2.3); o += float3(F::fb((P.xy+float2(e, 0))*2.3)-g0, F::fb((P.xy+float2(0, e))*2.3)-g0, 0)*1.1*gr*(1-fade); return normalize(N+o*.85*(1-.75*sn));''', 3, P=P, N=N, D=D, UV=uv, **kw)
    rough = m.code(head+'float r = lerp(TOP(fo_n, 6.).b, (SIDE(cl_n, 12.)+TOP(cl_n, 12.)*wz).b, fr); r = lerp(r, TOP(gr_n, 6.).b, fb); r = lerp(r, .93, gr); r = lerp(r, .55, sn); return clamp(max(r-.5*saturate(wet*1.6), .16), .16, 1);', 1, P=P, N=N, D=D, UV=uv, **kw)
    return m.out(colour=colour, normal=normal, rough=rough, spec=.3)
def water_material():
    """river: single layer water. Waves are carried by the current in the vertex colours (0.5 = still, 1 = 6 m/s), in two phases that fade into each other; foam where the simulation has foam"""
    m = Mat(G+'/M_Water', shading_model=U.MaterialShadingModel.MSM_SINGLE_LAYER_WATER, tangent_space_normal=False); pos = m('WorldPosition'); P = m.code('return LWCToFloat(p)*.01;', 3, p=pos); D = m.code('return length(LWCToFloat(p)-LWCToFloat(c))*.01;', 1, p=pos, c=m('CameraPositionWS')); uv = m('TextureCoordinate'); vc = m('VertexColor'); t = m('Time'); vn = m('VertexNormalWS'); tx = m('TextureObject', texture=EA.load_asset(f'{G}/soil_riverbed_n'), sampler_type=S.SAMPLERTYPE_LINEAR_COLOR)
    flow = '''float2 v = (C.rg-.5)*12, sn = UV*8; float sp = length(v), ph = T*.45, p0 = frac(ph), p1 = frac(ph+.5), w = abs(p0*2-1);
#define WV(o, s, k) (Texture2DSample(R, RSampler, (sn-v*o*2.2)/s+k).rg-.5)
'''
    n = m.code(NOISE+flow+'''float2 a = lerp(WV(p0, 5.3, .13)+.6*WV(p0, 1.7, .37), WV(p1, 5.3, .63)+.6*WV(p1, 1.7, .87), w), b = lerp(WV(p0, 17., .2), WV(p1, 17., .7), w); float k = (.10+.16*saturate(sp/3)+.35*C.b)*lerp(1, .35, saturate((D-150)/900)); float2 s = (a*1.3+b*1.6)*k; return normalize(N+float3(s.y, s.x, 0));''', 3, C=vc, UV=uv, T=t, R=tx, D=D, N=vn)
    foam = m.code(NOISE+flow+'''float2 q0 = sn-v*p0*2.2, q1 = sn-v*p1*2.2; float f = lerp(F::fb(q0*1.6)*.6+F::fb(q0*6.3)*.4, F::fb(q1*1.6+3)*.6+F::fb(q1*6.3+7)*.4, w); return saturate((C.b*1.5+f-.80)/.30)*saturate(C.b*4);''', 1, C=vc, UV=uv, T=t)
    o = m('SingleLayerWaterMaterialOutput'); ME = U.MaterialEditingLibrary
    for k, v in (('ScatteringCoefficients', m('Constant3Vector', constant=U.LinearColor(.0011, .0021, .0019, 1))), ('AbsorptionCoefficients', m('Constant3Vector', constant=U.LinearColor(.0105, .0036, .0030, 1))), ('PhaseG', m('Constant', r=.25))): ME.connect_material_expressions(v, '', o, k)
    return m.out(colour=m.code('return float3(.62, .66, .67)*f;', 3, f=foam), rough=m.code('return lerp(.045, .6, f);', 1, f=foam), normal=n, spec=.255, opacity=foam, refraction=1.33) if False else m.out(colour=m.code('return float3(.62, .66, .67)*f;', 3, f=foam), rough=m.code('return lerp(.045, .6, f);', 1, f=foam), normal=n, spec=.255, opacity=foam)
def bring(name, mat, nanite=True, collide=True, folder=None):
    """one glb of export/world as a static mesh, with the collision of its triangles"""
    d = f'{G}/{folder}' if folder else G; tmp = d+'/_in'; EA.delete_directory(tmp); opt = U.InterchangePipelineStackOverride(); opt.add_pipeline(I.pipeline(False)); I.task([os.path.join(W, name+'.glb')], tmp, opt); f = [a for a in EA.list_assets(tmp, True) if isinstance(EA.load_asset(a), U.StaticMesh)]
    if not f: log('NOT IMPORTED', name); return None
    a = EA.load_asset(f[0]); n = a.get_editor_property('nanite_settings'); n.set_editor_property('enabled', nanite); a.set_editor_property('nanite_settings', n); mats = mat if isinstance(mat, dict) else None
    for i, x in enumerate(a.get_editor_property('static_materials')): a.set_material(i, mats.get(str(x.get_editor_property('material_slot_name')), next(iter(mats.values()))) if mats else mat)
    b = a.get_editor_property('body_setup'); b.set_editor_property('collision_trace_flag', U.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if collide else U.CollisionTraceFlag.CTF_USE_DEFAULT); to = f'{d}/{name}'
    if EA.does_asset_exist(to): EA.delete_asset(to)
    EA.save_loaded_asset(a); EA.rename_asset(f[0], to); EA.delete_directory(tmp); return EA.load_asset(to)
def assets():
    for k in ('mask', 'tint'): texture(os.path.join(W, k+'.png'), G, 'mask'); 
    for k in ('mask', 'tint'): t = EA.load_asset(f'{G}/{k}'); t.set_editor_property('compression_settings', U.TextureCompressionSettings.TC_BC7); t.set_editor_property('srgb', False); t.set_editor_property('address_x', U.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', U.TextureAddress.TA_CLAMP); EA.save_loaded_asset(t)
    for k in SOIL:
        texture(os.path.join(W, f'soil_{k}_c.png'), G, 'colour'); t = texture(os.path.join(W, f'soil_{k}_n.png'), G, 'mask'); t.set_editor_property('compression_settings', U.TextureCompressionSettings.TC_BC7); t.set_editor_property('srgb', False); EA.save_loaded_asset(t)
    log('ground textures'); land_material(); far = land_material(True); log('ground materials'); w = water_material(); log('water material'); bring('far', far); log('far mountains'); [bring(k, w, False, True, 'river') for k in json.load(open(os.path.join(W, 'river.json')))]; log('river')
def built(name, colour, rough=.8, metal=0., dirt=.35, kind='', glow=None):
    """plain material for things people built: a colour with dirt at three sizes; kind: slabs (concrete plates with joints), asphalt (cracks, repairs, rubber where the wheels touch down), paint (worn), boards (corrugated walls)"""
    m = Mat(f'{G}/built/M_{name}', two_sided=True); m.usage('NANITE')
    if glow: return m.out(colour=m('Constant3Vector', constant=U.LinearColor(*colour, 1)), rough=.3, glow=m('Constant3Vector', constant=U.LinearColor(*[c*glow for c in colour], 1)))
    pos = m('WorldPosition'); P = m.code('return LWCToFloat(p)*.01;', 3, p=pos); uv = m('TextureCoordinate'); body = {'slabs': 'float2 j = abs(frac(UV/6)-.5)*6; float e = smoothstep(2.985, 2.955, max(j.x, j.y)); float2 c = floor(UV/6); x *= lerp(.45, 1, e)*(.90+.18*F::h(c+3.3)); ',
        'asphalt': 'float cr = abs(F::fb(UV*.10+F::fb(UV*.9)*.12)-.48); x *= lerp(.62, 1, saturate(cr*420+.6*step(.5, F::h(floor(UV*.05))))); x *= .86+.28*step(.5, F::h(floor(UV*float2(.021, .13)))); float r = exp(-pow((abs(UV.x)-1010)/260, 2))*exp(-pow(UV.y/7.5, 2))*(.55+.6*F::fb(UV*float2(.012, 1.9))); x = lerp(x, x*.28, saturate(r)); float2 tr = abs(abs(UV.y)-1.2); x *= 1-.16*exp(-tr.y*tr.y*3); ',
        'paint': 'x = lerp(x, float3(.10, .10, .10), saturate((F::fb(UV*1.3)+.35*F::fb(UV*9)-.72)/.2)*.75); float r = exp(-pow((abs(UV.x)-1010)/260, 2))*exp(-pow(UV.y/7.5, 2)); x = lerp(x, x*.42, saturate(r*1.2)); ', 'boards': 'x *= .80+.24*saturate(sin(UV.x*17.9)*.5+.6); '}.get(kind, '')
    c = m.code(NOISE+'float d = .5*F::fb(P.xy*.05+P.z*.09)+.3*F::fb(P.xy*.6+P.z*.7)+.2*F::fb((P.xy+P.z)*4.1); float3 x = C; '+body+'return x*(1-K*(d*1.5-.35));', 3, P=P, UV=uv, C=m('Constant3Vector', constant=U.LinearColor(*colour, 1)), K=m('Constant', r=dirt)); r = m.code(NOISE+'return saturate(R+(F::fb(P.xy*.7+P.z)-.45)*.25);', 1, P=P, R=m('Constant', r=rough)); return m.out(colour=c, rough=r, metal=metal, spec=.35)
def things(only=None):
    B = built; lamp = lambda n, c, g: B(n, c, glow=g); M = {'white': B('white', (.62, .62, .60), .6, kind='paint'), 'yellow': B('yellow', (.60, .40, .035), .6, kind='paint'), 'asphalt': B('asphalt', (.060, .061, .064), .90, kind='asphalt'), 'shoulder': B('shoulder', (.115, .112, .105), .9, dirt=.5), 'taxiway': B('taxiway', (.21, .205, .195), .85, kind='slabs'), 'concrete': B('concrete', (.33, .325, .305), .8, kind='slabs'), 'shelter': B('shelter', (.215, .225, .170), .9, dirt=.55), 'shelter_in': B('shelter_in', (.40, .40, .38), .85), 'steeldoor': B('steeldoor', (.17, .19, .165), .55, .2, kind='boards'),
        'wall': B('wall', (.46, .45, .41), .75, kind='boards', dirt=.3), 'roof': B('roof', (.20, .215, .22), .6, .3, kind='boards'), 'gravelroof': B('gravelroof', (.26, .25, .235), .95), 'steel': B('steel', (.34, .35, .35), .45, .8), 'tank': B('tank', (.55, .55, .52), .5), 'window': B('window', (.020, .028, .034), .06, .0, dirt=.1), 'van': B('van', (.55, .56, .56), .3, dirt=.15), 'vanb': B('vanb', (.035, .06, .11), .3, dirt=.15), 'vang': B('vang', (.10, .12, .07), .4, dirt=.2), 'sock': B('sock', (.80, .22, .03), .8, dirt=.1),
        'lamp_white': lamp('lamp_white', (1, .95, .82), 26.), 'lamp_yellow': lamp('lamp_yellow', (1, .70, .22), 22.), 'lamp_green': lamp('lamp_green', (.08, 1, .38), 18.), 'lamp_blue': lamp('lamp_blue', (.06, .20, 1), 16.), 'lamp_red': lamp('lamp_red', (1, .05, .03), 20.)}
    global W; w0 = W; W = os.path.join(EXP, 'airfield'); only != 'bridge' and [bring(n, M, True, n in ('pavement', 'buildings'), 'airfield') for n in ('pavement', 'buildings', 'fence', 'lights')]; log('airfield')
    M = {'Asphalt': B('road', (.075, .075, .077), .85, dirt=.3), 'Bridge_steel': B('bridge_steel', (.58, .585, .565), .5, .1, dirt=.3), 'Car_dark': B('car_dark', (.03, .04, .05), .25, .3, dirt=.05), 'Car_red': B('car_red', (.35, .02, .02), .25, .2, dirt=.05), 'Concrete': B('bridge_concrete', (.42, .41, .385), .85, dirt=.5), 'Cable': B('cable', (.60, .60, .58), .5, .2, dirt=.1), 'Truck_white': B('truck_white', (.72, .72, .70), .4, dirt=.1)}; M.update({k.replace('_', ' '): v for k, v in list(M.items())}); W = os.path.join(EXP, 'bridge'); bring('bridge', M, True, True, 'bridge'); M = {'concrete': B('portal', (.36, .355, .335), .9, dirt=.6), 'tunnel_in': B('tunnel_in', (.17, .165, .15), .85, dirt=.4), 'dark': B('dark', (.001, .001, .001), 1., dirt=0.), 'road': M['Asphalt'], 'lamp': B('tunnel_lamp', (1, .72, .38), glow=30.), 'sign': B('sign', (.02, .07, .16), .5, dirt=.1)}; W = os.path.join(EXP, 'tunnels'); [bring(n, M, True, True, 'tunnels') for n in ('west', 'east')]; W = w0; log('bridge and tunnels')
def spawn(mesh, at=(0, 0, 0), yaw=90., tag=None, label=None, shadow=True):
    """places a model that came through glTF: turned by 90 degrees its axes are those of the film"""
    a = A.spawn_actor_from_class(U.StaticMeshActor, ue(*at)); a.set_actor_rotation(U.Rotator(roll=0, pitch=0, yaw=yaw), False); c = a.static_mesh_component; c.set_static_mesh(mesh); c.set_mobility(U.ComponentMobility.STATIC); c.set_cast_shadow(shadow); label and a.set_actor_label(label)
    if tag: c.set_editor_property('component_tags', [tag])
    if label and label.endswith(('fence', 'lights')): c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
    return a
def land():
    E = U.get_editor_subsystem(U.LandscapeEditorSubsystem); q = 254; s = L['step']*100; h = L['half']
    for nm, a, b in (('south', 0, h), ('north', h, L['nx']-1)):
        n = ((b-a)//q, (L['ny']-1)//q); c = U.Vector((L['y0']+(a+b)/2*L['step'])*100, (L['x0']+(L['ny']-1)*L['step']/2)*100, L['z_mid']*100); t = E.create_landscape(c, U.Rotator(0, 0, 0), U.Vector(s, s, L['z_scale']), U.IntPoint(*n), 2, 127, EA.load_asset(G+'/M_Land')); E.import_heightmap_from_file(t, 'Layer', os.path.join(W, f'height_{nm}.png')); t.set_actor_label('Land '+nm); log('land', nm, n)
def level():
    import ue_simple_map as M; log('level', M.empty(EL, A, '/Game/Maps/Valley')); M.light(A, (11., 29.)); land(); spawn(EA.load_asset(G+'/far'), label='Far mountains', shadow=False)
    for k in json.load(open(os.path.join(W, 'river.json'))): spawn(EA.load_asset(f'{G}/river/{k}'), tag='Water', label=k, shadow=False)
    import glob, importlib
    for f in ('airfield', 'bridge', 'tunnels'):
        p = os.path.join(EXP, f, 'place.json')
        if os.path.exists(p):
            for q in json.load(open(p)): m = EA.load_asset(q['mesh']); m and spawn(m, q.get('at', (0, 0, 0)), 90+q.get('turn', 0), q.get('tag'), q['name'])
    log('saved', EL.save_current_level())
if __name__ == '__main__':
    import shutil; os.makedirs(I.DATA, exist_ok=True); [os.path.exists(os.path.join(W, f)) and shutil.copy(os.path.join(W, f), os.path.join(I.DATA, f)) for f in ('world.json', 'trees.bin', 'stones.bin')]
    for p in [a for a in sys.argv[1:] if a in ('assets', 'things', 'bridge', 'level')] or ['assets', 'things', 'level']: things('bridge') if p == 'bridge' else globals()[p]()
