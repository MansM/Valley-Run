"""Materials. Principled based, one output each, procedural or packed-image driven."""
import os as _os; ROOT_ = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))), 'film')
import bpy, numpy as np
import sys; sys.path.insert(0, ROOT_)
class N:
    def __init__(s, m): s.t = m.node_tree; s.t.nodes.clear()
    def __call__(s, typ, _in=None, **kw):
        n = s.t.nodes.new('ShaderNode'+typ)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            if hasattr(v, 'is_output'): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    def m(s, op, a, b=0., c=0., clamp=False): return s('Math', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        n = s('Mix', data_type='RGBA', blend_type=blend)
        for k, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'is_output'): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return n.outputs[2]
    def rng(s, v, a, b, c, d): return s('MapRange', {0: v, 1: a, 2: b, 3: c, 4: d}).outputs[0]
    def noise(s, vec, sc, det=3., rough=.55, dist=0.): return s('TexNoise', {'Vector': vec, 'Scale': sc, 'Detail': det, 'Roughness': rough, 'Distortion': dist}).outputs[0]
    def bump(s, h, dist, st=1., nrm=None):
        d = {'Strength': st, 'Distance': dist, 'Height': h}
        if nrm is not None: d['Normal'] = nrm
        return s('Bump', d).outputs[0]
    def out(s, **k): s('OutputMaterial', {0: s('BsdfPrincipled', {q.replace('_', ' '): ((*v, 1) if isinstance(v, tuple) and len(v) == 3 and 'Color' in q or isinstance(v, tuple) and q.endswith('Tint') and len(v) == 3 else v) for q, v in k.items()}).outputs[0]})
def new(name): m = bpy.data.materials.new('Pilot '+name); return m, N(m)
def obj(n): return n('TexCoord').outputs['Object']
def shell():
    m, n = new('helmet shell'); P = obj(n); p = n('SeparateXYZ', {0: P}); x = n.m('ABSOLUTE', p.outputs[0]); up = n.m('GREATER_THAN', p.outputs[2], -.045)
    wob = n.m('MULTIPLY', n.m('SUBTRACT', n.noise(P, 260., 2.), .5), .0006); xw = n.m('ADD', x, wob); edge = lambda r: n.rng(xw, r+.00025, r-.00025, 0., 1.)
    red = n.m('MULTIPLY', edge(.0180), up); band = n.m('MULTIPLY', n.m('SUBTRACT', edge(.0262), edge(.0222)), up)
    fade = n.noise(P, 14., 4.); base = n.mix(n.rng(fade, .3, .7, 0., 1.), (.262, .280, .288), (.305, .320, .325)); col = base
    # scuffs: thin scratches in patches, plus rubbed spots
    v2 = n('Mapping', {0: P, 2: (.4, .9, .3), 3: (1., 9., 1.)}).outputs[0]; sc = n.rng(n.noise(v2, 150., 2., .5, .6), .66, .72, 0., 1.); v3 = n('Mapping', {0: P, 2: (1.2, .1, .8), 3: (8., 1., 1.)}).outputs[0]; sc2 = n.rng(n.noise(v3, 120., 2., .5, .4), .68, .73, 0., 1.); pt = n.rng(n.noise(P, 26., 3.), .54, .66, 0., 1.); scr = n.m('MULTIPLY', n.m('MAXIMUM', sc, sc2), pt); col = n.mix(n.m('MULTIPLY', scr, .40), col, (.52, .53, .53)); grime = n.rng(n.noise(P, 60., 5., .65), .50, .78, 0., .22); col = n.mix(grime, col, (.12, .115, .105))
    h = n.m('ADD', n.m('MULTIPLY', n.noise(P, 420., 2.), .22), n.m('MULTIPLY', scr, -.6)); n.out(Base_Color=col, Roughness=n.m('ADD', n.rng(n.noise(P, 38., 4.), .3, .7, .27, .40), n.m('MULTIPLY', scr, .22)), Coat_Weight=.35, Coat_Roughness=.16, Normal=n.bump(h, .00012, .55)); return m
def visor(name='visor', tint=(1., .955, .88)):
    m, n = new(name); P = obj(n); sm = n.rng(n.noise(P, 20., 4., .6), .42, .72, .012, .040); v = n('Mapping', {0: P, 2: (.3, .5, .2), 3: (1., 14., 1.)}).outputs[0]; hair = n.rng(n.noise(v, 90., 2., .5, .3), .735, .76, 0., .10)
    n.out(Base_Color=(.010, .0075, .0055), Roughness=n.m('ADD', sm, hair), IOR=2.05, Specular_Tint=tint, Coat_Weight=0.); return m
def goldvisor():
    """tinted see-through visor: amber glass with a gold mirror on the outside, stronger towards grazing angles; the inside mirrors only a little"""
    m, n = new('visor JHMCS'); P = obj(n); lw = n('LayerWeight', {'Blend': .5}).outputs['Facing']; back = n('NewGeometry').outputs['Backfacing']; sh = n('LightPath').outputs['Is Shadow Ray']; f = n.m('ADD', .27, n.m('MULTIPLY', n.m('POWER', lw, 2.8), .62)); f = n.m('MULTIPLY', f, n.m('SUBTRACT', 1., n.m('MULTIPLY', back, .85))); f = n.m('MULTIPLY', f, n.m('SUBTRACT', 1., sh)); sm = n.rng(n.noise(P, 20., 4., .6), .42, .72, .010, .030)
    tint = n.mix(n.m('POWER', lw, 2.), (.290, .165, .066), (.130, .066, .024)); n('OutputMaterial', {0: n('MixShader', {0: f, 1: n('BsdfTransparent', {0: tint}).outputs[0], 2: n('BsdfGlossy', {0: (1., .735, .335, 1), 'Roughness': sm}).outputs[0]}).outputs[0]}); return m
def lamp(name, col, e): m, n = new(name); n.out(Base_Color=(.02, .002, .001), Roughness=.3, Emission_Color=(*col, 1), Emission_Strength=e); return m
def simple(name, col, rough, metal=0., grain=None, var=.25, vs=30., **k):
    """plain solid: grain = (scale, height in metres)"""
    m, n = new(name); P = obj(n); f = n.rng(n.noise(P, vs, 4., .6), .3, .7, 0., 1.); c = n.mix(f, tuple(x*(1-var) for x in col), tuple(min(x*(1+var), 1.) for x in col)); r = n.rng(n.noise(P, vs*2.3, 4.), .3, .7, rough*.82, min(rough*1.18, 1.)); d = dict(Base_Color=c, Roughness=r, Metallic=metal, **k)
    if grain: d['Normal'] = n.bump(n.noise(P, grain[0], 3.), grain[1], .8)
    n.out(**d); return m
def leather():
    m, n = new('leather'); P = obj(n); v = n('TexVoronoi', {'Vector': P, 'Scale': 620., 'Randomness': 1.}, feature='DISTANCE_TO_EDGE').outputs[0]; g = n.rng(v, .0, .30, 0., 1.); f = n.rng(n.noise(P, 34., 5., .62), .35, .68, 0., 1.); h = n.m('ADD', g, n.m('MULTIPLY', n.noise(P, 170., 3.), 1.6))
    n.out(Base_Color=n.mix(f, (.080, .089, .094), (.138, .150, .156)), Roughness=n.m('ADD', n.rng(f, 0., 1., .52, .40), n.m('MULTIPLY', g, -.06)), Normal=n.bump(h, .00022, .75), Sheen_Weight=.05); return m
def silicone():
    m, n = new('silicone'); P = obj(n); f = n.rng(n.noise(P, 40., 4.), .3, .7, 0., 1.); n.out(Base_Color=n.mix(f, (.150, .180, .186), (.185, .216, .222)), Roughness=n.rng(n.noise(P, 90., 3.), .3, .7, .40, .54), Subsurface_Weight=.12, Subsurface_Scale=.004, Subsurface_Radius=(1., 1., 1.), Normal=n.bump(n.noise(P, 1300., 2.), .00005, .5)); return m
def web(name, col, period=.0042, sheen=.25):
    """woven webbing from UV in metres: u along, v across"""
    m, n = new(name); uv = n('UVMap', uv_map='UV').outputs[0]; s = n('SeparateXYZ', {0: uv}); u, v = s.outputs[0], s.outputs[1]; tri = lambda a: n.m('PINGPONG', a, .5); zig = n.m('MULTIPLY', tri(n.m('DIVIDE', v, period*2.6)), period*2.6*.9); a = n.m('MULTIPLY', tri(n.m('DIVIDE', n.m('ADD', u, zig), period*.42)), 2.); b = n.m('MULTIPLY', tri(n.m('DIVIDE', v, period*.36)), 2.); h = n.m('ADD', n.m('MULTIPLY', a, .65), n.m('MULTIPLY', b, .35)); P = obj(n); f = n.rng(n.noise(P, 45., 4.), .3, .7, .78, 1.2); hz = n.m('MULTIPLY', n.rng(h, .1, .9, .62, 1.18), f); c = n.mix(1., n('CombineColor', {0: hz, 1: hz, 2: hz}).outputs[0], col, 'MULTIPLY')
    n.out(Base_Color=c, Roughness=.78, Sheen_Weight=sheen, Sheen_Roughness=.45, Normal=n.bump(h, .00035, .9)); return m
def velcro():
    m, n = new('velcro'); P = obj(n); h = n.noise(P, 2600., 2., .7); n.out(Base_Color=n.mix(n.rng(h, .3, .7, 0., 1.), (.010, .010, .010), (.040, .041, .040)), Roughness=.95, Sheen_Weight=.35, Sheen_Roughness=.5, Normal=n.bump(h, .0009, 1.)); return m
def img(path, colour=False):
    i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; return i
def fabric(name, col, weave, seams=None, dark=.55, scale=.012, wh=.00022, sheen=.20, rough=.88, patch=None, thread=(1.35, 1.35, 1.25)):
    """woven cloth. UV in metres drives a tiling weave; 'seams' is an atlas (R height, G thread, B wash) on UV map 'Atlas'; 'cav' vertex attribute darkens folds and lightens ridges"""
    m, n = new(name); uv = n('UVMap', uv_map='UV').outputs[0]; w = n('TexImage', {0: n('Mapping', {0: uv, 3: (1/scale,)*3}).outputs[0]}, image=img(weave), interpolation='Cubic').outputs[0]; P = obj(n); f = n.noise(P, 9., 5., .6); f2 = n.noise(P, 70., 4., .6); cav = n('Attribute', attribute_name='cav').outputs['Fac']
    k = n.m('MULTIPLY', n.m('MULTIPLY', n.rng(f, .3, .7, .84, 1.14), n.rng(f2, .3, .7, .92, 1.08)), n.m('MULTIPLY', n.rng(w, 0., 1., .72, 1.18), n.rng(cav, 0., 1., .55, 1.42))); nrm = None; tint = None
    if seams:
        s = n('SeparateColor', {0: n('TexImage', {0: n('UVMap', uv_map='Atlas').outputs[0]}, image=img(seams), interpolation='Cubic').outputs[0]}); k = n.m('MULTIPLY', k, n.rng(s.outputs[2], 0., 1., .60, 1.40)); nrm = n.bump(s.outputs[0], .0032, 1.); tint = s.outputs[1]
    c = n.mix(1., n('CombineColor', {0: k, 1: k, 2: k}).outputs[0], col, 'MULTIPLY')
    if tint is not None: c = n.mix(n.m('MULTIPLY', tint, .75), c, tuple(a*b for a, b in zip(col, thread)))
    nn = n.bump(n.noise(P, 300., 4., .6), .0007, .35, nrm) if nrm is not None else n.bump(n.noise(P, 300., 4., .6), .0007, .35); n.out(Base_Color=c, Roughness=rough, Specular_IOR_Level=.30, Sheen_Weight=sheen, Sheen_Roughness=.42, Sheen_Tint=(.80, .84, .70), Normal=n.bump(w, wh, .85, nn)); return m
def decal(name, path, weave, rough=.85, bumpd=.0006):
    m, n = new(name); t = n('TexImage', {0: n('UVMap', uv_map='UV').outputs[0]}, image=img(path, True), interpolation='Cubic'); P = obj(n); g = n('RGBToBW', {0: t.outputs[0]}).outputs[0]; n.out(Base_Color=t.outputs[0], Roughness=rough, Sheen_Weight=.15, Normal=n.bump(n.m('ADD', n.m('MULTIPLY', g, .5), n.m('MULTIPLY', n.noise(P, 1500., 2.), .7)), bumpd, .7)); return m
def skinmat():
    m, n = new('skin'); P = obj(n); f = n.rng(n.noise(P, 60., 5., .6), .3, .7, 0., 1.); n.out(Base_Color=n.mix(f, (.42, .235, .155), (.52, .31, .215)), Roughness=n.rng(n.noise(P, 200., 3.), .3, .7, .42, .58), Subsurface_Weight=.25, Subsurface_Scale=.008, Subsurface_Radius=(1., .35, .2), Normal=n.bump(n.noise(P, 1100., 3.), .00016, .6)); return m
def neckskin():
    """throat and jaw: blotchy red over olive, shaved stubble, short nape hair, creases, pores; 'Strain' value reddens it"""
    m, n = new('neck skin'); P = obj(n); at = lambda a: n('Attribute', attribute_name=a).outputs['Fac']; st = n('Value'); st.name = 'Strain'; st.outputs[0].default_value = 0.; f = n.rng(n.noise(P, 55., 5., .62), .3, .7, 0., 1.); f2 = n.rng(n.noise(P, 210., 4., .6), .32, .68, 0., 1.); c = n.mix(f, (.44, .272, .195), (.53, .355, .268)); c = n.mix(n.m('MULTIPLY', f2, .28), c, (.40, .205, .145))
    red = n.m('ADD', n.m('MULTIPLY', at('red'), .55), n.m('MULTIPLY', st.outputs[0], n.rng(n.noise(P, 34., 3.), .35, .65, .18, .55)), clamp=True); c = n.mix(red, c, (.47, .150, .105)); c = n.mix(n.m('MULTIPLY', at('vein'), .16), c, (.26, .20, .22)); c = n.mix(n.m('MULTIPLY', at('crease'), .42), c, (.24, .085, .055))
    v = n('TexVoronoi', {'Vector': P, 'Scale': 780., 'Randomness': 1.}); dot = n.rng(v.outputs['Distance'], .09, .20, 1., 0.); on = n.rng(n('SeparateColor', {0: v.outputs['Color']}).outputs[0], .20, .32, 0., 1.); b = n.m('MULTIPLY', at('beard'), n.rng(n.noise(P, 90., 3.), .3, .7, .65, 1.)); c = n.mix(n.m('MULTIPLY', b, .34), c, (.21, .160, .138)); sb = n.m('MULTIPLY', n.m('MULTIPLY', dot, on), b); c = n.mix(n.m('MULTIPLY', sb, .80), c, (.030, .020, .016))
    hv = n('Mapping', {0: P, 3: (1., 1., .16)}).outputs[0]; hr = n.rng(n.noise(hv, 1500., 2., .6), .38, .62, 0., 1.); ha = at('hair'); hm = n.m('MULTIPLY', n.rng(ha, .02, .75, 0., 1.), n.m('ADD', n.m('MULTIPLY', hr, .50), .45)); c = n.mix(hm, c, (.030, .020, .014))
    pore = n('TexVoronoi', {'Vector': P, 'Scale': 1250.}, feature='DISTANCE_TO_EDGE').outputs[0]; fine = n.noise(n('Mapping', {0: P, 3: (.35, .6, 1.5)}).outputs[0], 620., 4., .62); h = n.m('ADD', n.m('ADD', n.m('MULTIPLY', n.rng(pore, 0., .22, 0., 1.), .55), n.m('MULTIPLY', fine, 1.1)), n.m('ADD', n.m('MULTIPLY', sb, .9), n.m('MULTIPLY', n.m('MULTIPLY', hr, ha), 3.)))
    n.out(Base_Color=c, Roughness=n.m('ADD', n.rng(n.noise(P, 160., 3.), .3, .7, .40, .55), n.m('MULTIPLY', ha, .2)), Specular_IOR_Level=.45, Coat_Weight=n.m('ADD', .06, n.m('MULTIPLY', st.outputs[0], .14)), Coat_Roughness=.32, Subsurface_Weight=.30, Subsurface_Scale=.0065, Subsurface_Radius=(1., .32, .16), Normal=n.bump(h, .00020, .75)); return m
def base():
    M = dict(shell=shell(), visor=visor(), visorj=goldvisor(), leather=leather(), silicone=silicone(), velcro=velcro(), skin=skinmat(), neckskin=neckskin(), visoredge=simple('visor edge', (.020, .015, .010), .25), rubber=simple('rubber', (.016, .017, .018), .55, grain=(900., .00004)), plastic=simple('black plastic', (.017, .018, .019), .40, grain=(1500., .00003)), maskshell=simple('mask shell', (.024, .026, .028), .44, grain=(1900., .00004)), greyplastic=simple('grey plastic', (.165, .200, .212), .42, grain=(1500., .00002)), pad=simple('liner', (.018, .019, .019), .85, grain=(500., .0002)), metal=simple('worn metal', (.33, .325, .31), .52, 1., grain=(700., .00005), var=.20), darkmetal=simple('dark metal', (.15, .15, .155), .48, 1., grain=(700., .00003), var=.2), cable=web('helmet cable', (.062, .074, .040), .0032, .20), hole=simple('hole', (.004, .004, .004), .8), glassblack=simple('sight glass', (.006, .006, .009), .06), redlamp=lamp('mask light', (1., .012, .004), .09), redlow=lamp('mask light bars', (1., .07, .010), .012), eyewhite=simple('eye white', (.52, .47, .43), .22), iris=simple('iris', (.060, .055, .030), .15), brow=simple('eyebrow', (.030, .020, .013), .9, grain=(1200., .0005)), browstrip=simple('brow strip', (.036, .029, .060), .92, grain=(1500., .0003)), dullmetal=simple('dull steel', (.300, .285, .262), .50, 1., grain=(700., .00004), var=.24), lampglass=simple('light window', (.004, .016, .009), .12), brass=simple('screw metal', (.55, .47, .30), .34, 1.), label=simple('label', (.55, .55, .52), .5), webblack=web('black webbing', (.018, .019, .020), .0030, .15))
    return M
def glove():
    """nomex back, leather palm, stitched seam where they meet ('palm' vertex attribute, signed)"""
    m, n = new('glove'); P = obj(n); pa = n('Attribute', attribute_name='palm').outputs['Fac']; cav = n('Attribute', attribute_name='cav').outputs['Fac']; L = n.rng(pa, -.035, .035, 0., 1.); f = n.rng(n.noise(P, 40., 5., .62), .3, .7, 0., 1.); f2 = n.rng(n.noise(P, 170., 4.), .3, .7, .88, 1.12); cv = n.m('MULTIPLY', n.rng(cav, 0., 1., .45, 1.55), f2); g = n('CombineColor', {0: cv, 1: cv, 2: cv}).outputs[0]
    lc = n.mix(f, (.125, .132, .118), (.205, .212, .190)); gc = n.mix(f, (.066, .078, .046), (.092, .104, .062)); seam = n.m('SUBTRACT', 1., n.rng(n.m('ABSOLUTE', pa), .0, .085, 0., 1.)); c = n.mix(1., n.mix(L, gc, lc), g, 'MULTIPLY'); c = n.mix(n.m('MULTIPLY', seam, .55), c, (.028, .030, .020)); v = n('TexVoronoi', {'Vector': P, 'Scale': 1050.}, feature='DISTANCE_TO_EDGE').outputs[0]; w = n('TexWave', {'Vector': n('Mapping', {0: P, 2: (.5, .7, .2)}).outputs[0], 'Scale': 620., 'Distortion': 2., 'Detail': 1.}).outputs[0]; w2 = n('TexWave', {'Vector': n('Mapping', {0: P, 2: (1.2, -.4, 1.1)}).outputs[0], 'Scale': 620., 'Distortion': 2., 'Detail': 1.}).outputs[0]
    h = n.mix(L, n('CombineColor', {0: n.m('MULTIPLY', w, w2)}).outputs[0], n('CombineColor', {0: n.rng(v, 0., .25, 0., 1.)}).outputs[0]); h = n('SeparateColor', {0: h}).outputs[0]; h = n.m('ADD', n.m('MULTIPLY', h, .5), n.m('MULTIPLY', n.noise(P, 420., 3.), .8)); h = n.m('SUBTRACT', h, n.m('MULTIPLY', seam, 1.6)); n.out(Base_Color=c, Roughness=n('MapRange', {0: L, 3: .88, 4: .56}).outputs[0], Specular_IOR_Level=.35, Sheen_Weight=n('MapRange', {0: L, 3: .18, 4: .03}).outputs[0], Sheen_Roughness=.45, Normal=n.bump(h, .00030, .8)); return m
def bootleather():
    m, n = new('boot leather'); P = obj(n); v = n('TexVoronoi', {'Vector': P, 'Scale': 480.}, feature='DISTANCE_TO_EDGE').outputs[0]; f = n.rng(n.noise(P, 28., 5., .65), .4, .7, 0., 1.); n.out(Base_Color=n.mix(f, (.016, .015, .014), (.050, .046, .040)), Roughness=n.rng(f, 0., 1., .38, .62), Normal=n.bump(n.rng(v, 0., .25, 0., 1.), .0002, .6)); return m
SUIT = (.082, .087, .055)
def full(tx):
    M = base(); T, Pn = tx+'twill.png', tx+'plain.png'
    M.update(suit=fabric('flight suit', SUIT, T, tx+'suit.png'), suitplain=fabric('flight suit collar', SUIT, T), gsuit=fabric('g-suit', (.054, .070, .050), Pn, tx+'gsuit.png', sheen=.18, rough=.78), lpu=fabric('life preserver', (.118, .142, .118), Pn, tx+'lpu.png', thread=(2.1, 2.1, 1.95), sheen=.12, rough=.72, scale=.010), pouch=fabric('pouch', (.080, .094, .062), Pn, tx+'pouch.png', sheen=.15, rough=.80), undershirt=fabric('undershirt', (.016, .017, .016), T, sheen=.3), webgreen=web('harness webbing', (.052, .062, .050), .0046), webgreen2=web('webbing tape', (.070, .080, .050), .0034), webgrey=web('riser webbing', (.120, .130, .118), .0050), hose=simple('hose', (.165, .192, .196), .46, grain=(900., .00003), vs=60.), gshose=simple('g-suit hose', (.060, .074, .052), .60, grain=(900., .0001)), glove=glove(), bootleather=bootleather(), nametape=decal('name tape', tx+'nametape.png', Pn), mountain=decal('shoulder patch', tx+'mountain.png', Pn), card=decal('kneeboard card', tx+'card.png', Pn, .6, .00005)); return M
