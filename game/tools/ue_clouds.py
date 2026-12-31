"""Runs inside Unreal: the closed layer of cloud for the second film (docs/film2.md, task C). Its top is a height map of domes (game/world/clouds.py) with fine noise, a calm strip along the tanker's course and the furrow its fin draws. The game sets the parameters (VRSky). python game/game.py build clouds"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal as U, ue_import as I
from ue_import import EA, Mat, ME, log
E = '/Engine/EngineSky/VolumetricClouds/'; D = '/Game/World/clouds'
# metres; far away the cloud is thinner, because the steps are long there and would land deep in the shadow (grain); A = height above the round earth, so that the layer follows the horizon (the engine's own value is only good to 64 cm); u behind the tanker, v beside its course
DENSITY = '''
float3 p = LWCToFloat(P)*.01; float A = p.z+dot(p.xy, p.xy)/12720000.; float2 r = p.xy-Tank.xy; float u = -dot(r, Dir.xy), v = dot(r, float2(-Dir.y, Dir.x));
#define W(q) Texture3DSampleLevel(Fine, FineSampler, q, 0).r
float calm = lerp(Calm, 1, smoothstep(45, 420, abs(v)));
float dome = Texture2DSampleLevel(Tops, TopsSampler, p.xy/6144, 0).r, far = Texture2DSampleLevel(Tops, TopsSampler, p.yx/17300+.31, 1).r;
float depth = Top-A+Puff*calm*(dome-.55+.6*(far-.55)); if (depth < -30 || A < Top-Thick-60) return 0;
float3 q = float3(p.xy, A*1.3); depth -= Bump*lerp(.3, 1, calm)*(1-W(q/170))+Fine_*(1-W(q/47));
float s = u-15; if (s > -6) { float w = 2.2+s*.022, f = exp(-s/Trail)*smoothstep(-6, 4, s), k = (abs(v)-1.9*w)/(.8*w); depth += Furrow*f*(.45*exp(-k*k)-exp(-v*v/(w*w))); }
float away = length(p-LWCToFloat(Eye)*.01); return Dens/(1+pow(away/1500, 1.35))*saturate(depth/(Soft*(1+away/2500)))*saturate((A-(Top-Thick))/60);
'''
def deck():
    tops = I.texture(os.path.join(I.EXP, 'clouds', 'tops.png'), D, 'grey'); [tops.set_editor_property(k, U.TextureAddress.TA_WRAP) for k in ('address_x', 'address_y')]; EA.save_loaded_asset(tops)
    m = Mat(D+'/M_Deck', material_domain=U.MaterialDomain.MD_VOLUME, blend_mode=U.BlendMode.BLEND_ADDITIVE); m.usage('VOLUMETRIC_CLOUD'); S = lambda n, v: m('ScalarParameter', parameter_name=n, default_value=v); V = lambda n, c: m('VectorParameter', parameter_name=n, default_value=U.LinearColor(*c))
    T = lambda n: m('TextureObject', texture=U.load_object(None, f'{E}{n}.{n}'), sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    d = m.code(DENSITY, 1, P=m('WorldPosition'), Eye=m('CameraPositionWS'), Tank=(V('Tank', (0, 0, 0, 0)), 'RGB'), Dir=(V('Dir', (1, 0, 0, 0)), 'RGB'), Fine=T('T_VolumeNoiseErosion32'), Tops=m('TextureObject', texture=tops, sampler_type=U.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE),
        **{k: S(k, v) for k, v in dict(Top=4500, Thick=110, Calm=.055, Puff=80, Bump=7, Fine_=2.4, Soft=2.5, Dens=.5, Furrow=3.6, Trail=420).items()})
    P = U.MaterialProperty; ok = [ME.connect_material_property(d, '', P.MP_SUBSURFACE_COLOR), ME.connect_material_property(m('Constant3Vector', constant=U.LinearColor(.995, .995, .995, 1)), '', P.MP_BASE_COLOR)]
    o = m('VolumetricAdvancedMaterialOutput', const_phase_g=.65, const_phase_g2=-.15, const_phase_blend=.35, per_sample_phase_evaluation=False, multi_scattering_approximation_octave_count=1, const_multi_scattering_contribution=.6, const_multi_scattering_occlusion=.42, const_multi_scattering_eccentricity=.45, ground_contribution=False, gray_scale_material=True, ray_march_volume_shadow=True)
    ok.append(ME.connect_material_expressions(d, '', o, 'ConservativeDensity')); ME.recompile_material(m.m); EA.save_loaded_asset(m.m); log('clouds: closed layer', ok, 'done')
if __name__ == '__main__': deck()
