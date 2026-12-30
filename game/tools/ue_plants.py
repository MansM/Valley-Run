"""Runs inside Unreal: trees and boulders of the film (game/export/plants) as Nanite models. python game/game.py py game/tools/ue_plants.py"""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal as U, ue_import as I
from ue_import import EA, log, Mat, texture, EXP
P, G = os.path.join(EXP, 'plants'), '/Game/World/plants'; S = U.MaterialSamplerType
def picture(n, kind):
    t = texture(os.path.join(P, n+'.png'), G, kind)
    if kind == 'normal': t.set_editor_property('flip_green_channel', True)
    if n == 'foliage_colour': t.set_editor_property('adjust_min_alpha', 0.); t.set_editor_property('do_scale_mips_for_alpha_coverage', True); t.set_editor_property('alpha_coverage_thresholds', U.Vector4(0, 0, 0, .4)); t.set_editor_property('compression_settings', U.TextureCompressionSettings.TC_BC7)
    EA.save_loaded_asset(t); return t
def materials():
    R = {}; c, n = picture('foliage_colour', 'colour'), picture('foliage_normal', 'normal'); m = Mat(G+'/M_Foliage', blend_mode=U.BlendMode.BLEND_MASKED, shading_model=U.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, two_sided=True, opacity_mask_clip_value=.38); m.usage('NANITE', 'INSTANCED_STATIC_MESHES'); t = m('TextureSample', texture=c, sampler_type=S.SAMPLERTYPE_COLOR); r = m('PerInstanceRandom')
    col = m.code('float a = frac(R*7.31), b = frac(R*3.17); float3 v = lerp(float3(.72, .80, .62), float3(1.18, 1.06, .72), a)*lerp(.70, 1.15, b); return C.rgb*v;', 3, C=(t, 'RGB'), R=r); R['Tree foliage'] = m.out(colour=col, normal=(m('TextureSample', texture=n, sampler_type=S.SAMPLERTYPE_NORMAL), 'RGB'), rough=.62, spec=.25, mask=(t, 'A'), sub=m.code('return C*float3(1.0, 1.25, .45);', 3, C=col))
    for k, tint in (('spruce', (.85, .80, .74)), ('pine', (1., .85, .72)), ('birch', (.95, .95, .93)), ('wood', (.80, .78, .75))):
        n = 'dead_wood' if k == 'wood' else 'bark_'+k; m = Mat(f'{G}/M_Bark_{k}'); m.usage('NANITE', 'INSTANCED_STATIC_MESHES'); t = m('TextureSample', texture=picture(n, 'colour'), sampler_type=S.SAMPLERTYPE_COLOR); R['Dead wood' if k == 'wood' else 'Bark '+k] = m.out(colour=m.code('return C.rgb*T*lerp(.8, 1.15, R);', 3, C=(t, 'RGB'), T=m('Constant3Vector', constant=U.LinearColor(*tint, 1)), R=m('PerInstanceRandom')), rough=.9, spec=.2)
    m = Mat(G+'/M_Rock', tangent_space_normal=False); m.usage('NANITE', 'INSTANCED_STATIC_MESHES'); T = {k: m('TextureObject', texture=EA.load_asset('/Game/World/soil_'+f), sampler_type=S.SAMPLERTYPE_COLOR if f[-1] == 'c' else S.SAMPLERTYPE_LINEAR_COLOR) for k, f in (('c', 'cliff_rock_c'), ('b', 'cliff_rock_n'))}; pos = m('WorldPosition'); q = m.code('return LWCToFloat(p)*.01;', 3, p=pos); N = m('VertexNormalWS'); r = m('PerInstanceRandom')
    head = 'float3 a = pow(abs(N), 4); a /= a.x+a.y+a.z; float3 Q = P+R*31;\n#define TRI(t) (Texture2DSample(t, t##Sampler, Q.yz/3.1)*a.x+Texture2DSample(t, t##Sampler, Q.xz/3.1)*a.y+Texture2DSample(t, t##Sampler, Q.xy/3.1)*a.z)\n'
    R['Rock_Dry'] = m.out(colour=m.code(head+'float up = saturate((N.z-.45)*2); float g = frac(R*5.3); float3 x = TRI(c).rgb*lerp(float3(.75, .78, .82), float3(1.15, 1.08, .98), g); return x*(1+.12*up);', 3, P=q, N=N, R=r, c=T['c']), normal=m.code(head+'float2 s = (TRI(b).rg-.5)*2.2; float3 t = normalize(cross(N, float3(.3, .8, .52))); return normalize(N+(t*s.x+cross(N, t)*s.y)*.7);', 3, P=q, N=N, R=r, b=T['b']), rough=m.code(head+'return clamp(TRI(b).b, .35, 1);', 1, P=q, N=N, R=r, b=T['b']), spec=.3)
    return R
def main():
    info = json.load(open(os.path.join(P, 'plants.json'))); mats = materials(); log('materials')
    for n, q in info.items():
        tmp = G+'/_in'; EA.delete_directory(tmp); o = U.InterchangePipelineStackOverride(); o.add_pipeline(I.pipeline(False)); I.task([os.path.join(P, n+'.glb')], tmp, o); f = [a for a in EA.list_assets(tmp, True) if isinstance(EA.load_asset(a), U.StaticMesh)]; a = EA.load_asset(f[0]); k = a.get_editor_property('nanite_settings'); k.set_editor_property('enabled', True)
        if not n.startswith('rock'): k.set_editor_property('shape_preservation', U.NaniteShapePreservation.PRESERVE_AREA)          # leaves grow when they become few, so that the crowns stay full in the distance
        a.set_editor_property('nanite_settings', k)
        for i, x in enumerate(a.get_editor_property('static_materials')): s = str(x.get_editor_property('material_slot_name')); a.set_material(i, mats.get(s) or next((v for kk, v in mats.items() if kk.replace(' ', '_') == s), None) or log('NO MATERIAL', n, s))
        to = f'{G}/{n}'; EA.does_asset_exist(to) and EA.delete_asset(to); EA.save_loaded_asset(a); EA.rename_asset(f[0], to); EA.delete_directory(tmp); log(n, q['triangles'], q['high'])
main()
