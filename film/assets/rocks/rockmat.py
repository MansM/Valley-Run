"""Shared stone and ground materials (world-scale: patterns stay the same size in metres whatever the instance scale)."""
import os as _os; ROOT_ = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import sys, bpy, json; sys.path[:0] = [ROOT_, ROOT_+'/assets/rocks']; import scene as S; from textures import TYPES, FREQ
import numpy as np; T_ = ROOT_+'/assets/rocks/tex/'; KF, BY = .0052, 2600.
class G(S.N):
    """node builder that also works on groups"""
    def __init__(s, t): s.t = t; t.nodes.clear()
    def m(s, op, *a, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate(a): s.put(n.inputs[i], v)
        return n.outputs[0]
    def put(s, sock, v): s.t.links.new(v, sock) if hasattr(v, 'is_output') else setattr(sock, 'default_value', v)
    def vm(s, op, a, b=None, sc=None):
        n = s.t.nodes.new('ShaderNodeVectorMath'); n.operation = op; s.put(n.inputs[0], a)
        if b is not None: s.put(n.inputs[1], b)
        if sc is not None: s.put(n.inputs['Scale'], sc)
        return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH') else n.outputs[0]
    def ss(s, x, a, b, lo=0., hi=1.): n = s.t.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; [s.put(n.inputs[i], v) for i, v in enumerate((x, a, b, lo, hi))]; return n.outputs[0]
    def noise(s, v, sc, det=3., ro=.55, dist=0.): n = s.t.nodes.new('ShaderNodeTexNoise'); s.put(n.inputs['Vector'], v); s.put(n.inputs['Scale'], sc); n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = ro; n.inputs['Distortion'].default_value = dist; return n.outputs[0]
    def ramp(s, x, pts, mode='LINEAR'):
        n = s.t.nodes.new('ShaderNodeValToRGB'); s.put(n.inputs[0], x); r = n.color_ramp; r.interpolation = mode
        while len(r.elements) < len(pts): r.elements.new(.5)
        for e, (p, c) in zip(r.elements, sorted(pts, key=lambda q: q[0])): e.position = p; e.color = (*c, 1) if isinstance(c, (tuple, list, np.ndarray)) else (c, c, c, 1)
        return n.outputs[0]
    def scale(s, c, k): return s.vm('SCALE', c, sc=k)
    def fr(s, x, k): return s.m('FRACT', s.m('MULTIPLY', x, k))
def group(name, ins, outs):
    t = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    for n, ty in ins: t.interface.new_socket(n, in_out='INPUT', socket_type='NodeSocket'+ty)
    for n, ty in outs: t.interface.new_socket(n, in_out='OUTPUT', socket_type='NodeSocket'+ty)
    g = G(t); gi = g('NodeGroupInput'); go = g('NodeGroupOutput'); return t, g, gi.outputs, go.inputs
def waterline():
    """metres above the river surface. In the valley (within 7 m of the floor plane) this is the real water plane z = .0052*(2600 - y); elsewhere it is the height given as Local. An object property 'water_drop' (m) lowers the water for that object only"""
    t, g, i, o = group('Height above water', [('Local', 'Float')], [('Height', 'Float')]); P = g('ShaderNodeSeparateXYZ', {0: g('ShaderNodeNewGeometry').outputs['Position']}); wd = g('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='water_drop').outputs['Fac']; lv = g('ShaderNodeValue'); lv.label = lv.name = 'Water level offset (m)'; lv.outputs[0].default_value = 0.
    z = g.m('SUBTRACT', g.m('SUBTRACT', P.outputs[2], g.m('MULTIPLY', g.m('SUBTRACT', BY, P.outputs[1]), KF)), g.m('SUBTRACT', lv.outputs[0], wd)); k = g.m('LESS_THAN', g.m('ABSOLUTE', z), 7.); g.t.links.new(g.m('ADD', g.m('MULTIPLY', z, k), g.m('MULTIPLY', i[0], g.m('SUBTRACT', 1., k))), o[0]); return t
def rockbase():
    t, g, i, o = group('Rock surface', [('Vector', 'Vector'), ('Random', 'Float'), ('Hollow', 'Float'), ('Up', 'Float'), ('Lichen', 'Float'), ('Moss', 'Float'), ('Dust', 'Float')], [('Color', 'Color'), ('Roughness', 'Float'), ('Height', 'Float')])
    r = i['Random']; r2, r3, r4, r5 = g.fr(r, 7.137), g.fr(r, 31.71), g.fr(r, 97.31), g.fr(r, 211.7); V = g.vm('ADD', i['Vector'], g('ShaderNodeCombineXYZ', {0: g.m('MULTIPLY', r2, 41.), 1: g.m('MULTIPLY', r3, 37.), 2: g.m('MULTIPLY', r4, 29.)}).outputs[0]); up, hol = i['Up'], i['Hollow']
    cum = np.r_[0, np.cumsum(FREQ)/sum(FREQ)][:-1]; col = g.ramp(r, list(zip(cum, [tuple(c) for c in TYPES.tolist()])), 'CONSTANT'); bw = g.ramp(r, list(zip(cum, [.30, 1., .9, .35, .30, .35, .1, .5])), 'CONSTANT'); sw = g.ramp(r, list(zip(cum, [1., .8, .8, .35, .9, .5, .3, .4])), 'CONSTANT')
    big = g.noise(V, .9, 3.); mot = g.noise(V, 5., 7., .70); gr = g.noise(V, 48., 3., .65); md = g.noise(V, 17., 4., .7)
    vo = g('ShaderNodeTexVoronoi', {'Vector': V, 'Scale': 185.}); cid = g('ShaderNodeSeparateColor', {0: vo.outputs['Color']}).outputs[0]; sp = g.ramp(cid, [(0., .50), (.13, .55), (.16, .90), (.84, 1.10), (.88, 1.30)]); sp = g.m('ADD', 1., g.m('MULTIPLY', g.m('SUBTRACT', sp, 1.), sw))
    ax = g('ShaderNodeVectorRotate', {'Vector': V, 'Axis': (.6, .75, .28), 'Angle': g.m('MULTIPLY', r5, 6.283)}).outputs[0]; bd = g.noise(g.vm('MULTIPLY', ax, (1.6, 1.6, 19.)), 1., 4., .62, .35); band = g.m('ADD', 1., g.m('MULTIPLY', g.ss(bd, .30, .70, -.46, .50), bw))
    k = g.m('MULTIPLY', g.m('MULTIPLY', sp, band), g.m('MULTIPLY', g.ss(mot, .28, .72, .78, 1.22), g.m('ADD', .80, g.m('MULTIPLY', r2, .42)))); c = g.scale(col, k)
    st = g.m('MULTIPLY', g.ss(g.m('ADD', big, g.m('MULTIPLY', g.m('SUBTRACT', mot, .5), .6)), .52, .72), g.ss(r4, .35, .9, .10, .55)); c = g.mix(st, c, g.vm('MULTIPLY', c, (1.22, .92, .64)))                                    # iron stain
    wx = g.m('MULTIPLY', g.ss(g.m('ADD', g.noise(V, 2.3, 7., .74), g.m('MULTIPLY', up, .10)), .49, .62), g.m('MULTIPLY', i['Lichen'], .78)); c = g.mix(wx, c, g.scale(c, .42))                                                      # dark weathering skin, black lichen film
    # map lichens: crusty discs 3 to 12 cm on faces that see the sky
    dv = g.vm('ADD', V, g.scale(g('ShaderNodeTexNoise', {'Vector': V, 'Scale': 26., 'Detail': 3.}).outputs[1], .030)); lv = g('ShaderNodeTexVoronoi', {'Vector': dv, 'Scale': 11.}); lid = g('ShaderNodeSeparateColor', {0: lv.outputs['Color']}); rad = g.m('MULTIPLY', lid.outputs[0], .52); ed = g.ss(lv.outputs['Distance'], g.m('MULTIPLY', rad, .84), rad, 1., 0.)
    lm = g.m('MULTIPLY', g.m('MULTIPLY', ed, g.ss(g.m('ADD', big, g.m('MULTIPLY', r3, .16)), .47, .66)), g.m('MULTIPLY', g.ss(up, -.25, .45), i['Lichen'])); lm = g.m('MULTIPLY', lm, g.ss(gr, .30, .50, .25, .85)); lc = g.ramp(lid.outputs[1], [(0., (.30, .315, .265)), (.45, (.36, .365, .325)), (.62, (.19, .205, .125)), (.80, (.245, .25, .085)), (.93, (.30, .165, .05))], 'CONSTANT'); c = g.mix(lm, c, lc)
    c = g.scale(c, g.ss(md, .30, .70, .84, 1.14)); c = g.scale(c, g.ss(hol, .50, 1., 1., .42)); c = g.scale(c, g.ss(hol, .0, .5, 1.22, 1.))
    du = g.m('MULTIPLY', g.m('MULTIPLY', g.ss(up, .45, .95), g.ss(mot, .40, .62)), i['Dust']); c = g.mix(du, c, (.31, .282, .235))
    mn = g.noise(V, 3.1, 6., .68); mm = g.ss(g.m('ADD', g.m('ADD', mn, g.m('MULTIPLY', g.m('SUBTRACT', up, .75), .38)), g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', hol, .5), .22), g.m('MULTIPLY', g.m('SUBTRACT', i['Moss'], .5), .55))), .60, .69); mc = g.mix(g.ss(gr, .3, .7), (.028, .040, .010), (.105, .125, .030)); c = g.mix(g.m('MULTIPLY', mm, .96), c, mc)
    ht = g.m('ADD', g.m('ADD', g.m('ADD', g.m('MULTIPLY', mot, .009), g.m('MULTIPLY', md, .011)), g.m('MULTIPLY', gr, g.m('ADD', .0034, g.m('MULTIPLY', mm, .009)))), g.m('MULTIPLY', mm, .012)); rg = g.m('ADD', g.m('MULTIPLY', gr, .16), g.m('ADD', .70, g.m('MULTIPLY', mm, .16)))
    for n, v in (('Color', c), ('Roughness', rg), ('Height', ht)): g.t.links.new(v, o[n])
    return t
def coords(g, attr_rand=None):
    ge = g('ShaderNodeNewGeometry'); oi = g('ShaderNodeObjectInfo'); L = g.vm('SUBTRACT', ge.outputs['Position'], oi.outputs['Location']); rnd = oi.outputs['Random']; up = g('ShaderNodeSeparateXYZ', {0: ge.outputs['Normal']}).outputs[2]; return ge, oi, L, rnd, up
def use(g, t, ins):
    n = g('ShaderNodeGroup'); n.node_tree = t
    for k, v in ins.items(): g.put(n.inputs[k], v)
    return n.outputs
def principled(g, col, rough, nrm, spec=.4, **kw): p = g('ShaderNodeBsdfPrincipled'); [g.put(p.inputs[k], v) for k, v in {'Base Color': col, 'Roughness': rough, 'Normal': nrm, 'Specular IOR Level': spec, **kw}.items()]; g('ShaderNodeOutputMaterial', {0: p.outputs[0]}); return p
def bump(g, h, st=1.): return g('ShaderNodeBump', {'Strength': st, 'Distance': 1., 'Height': h}).outputs[0]
def wetting(g, col, rough, hw, V, amount=1.):
    """hw = metres above water. Dark glossy band, algae below it, a pale dried-silt line above it"""
    n = g.noise(V, 2.1, 4., .6); w = g.m('ADD', hw, g.m('MULTIPLY', g.m('SUBTRACT', n, .5), .55)); wet = g.m('MULTIPLY', g.ss(w, .16, .30, 1., 0.), amount); f = g.noise(V, 34., 3., .6)
    line = g.m('MULTIPLY', g.m('MULTIPLY', g.ss(w, .27, .33), g.ss(w, .36, .60, 1., 0.)), .30); c = g.mix(line, col, (.33, .31, .27)); d = g('ShaderNodeGamma', {0: c, 1: 1.18}).outputs[0]; d = g.scale(d, .56); c = g.mix(wet, c, d)
    al = g.m('MULTIPLY', g.m('MULTIPLY', g.ss(w, -.04, .15, 1., 0.), g.ss(g.m('ADD', n, g.m('MULTIPLY', f, .35)), .52, .78, .10, .70)), amount); c = g.mix(al, c, g.mix(g.ss(f, .3, .7), (.020, .024, .008), (.066, .072, .020))); return c, g.m('ADD', g.m('MULTIPLY', rough, g.m('SUBTRACT', 1., wet)), g.m('MULTIPLY', wet, g.ss(f, .3, .7, .10, .34))), wet
def new(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m, G(m.node_tree)
def rock_mats():
    RB, WL = rockbase(), waterline(); out = {}
    for wet in (0, 1):
        m, g = new('Rock_Wet' if wet else 'Rock_Dry'); ge, oi, L, rnd, up = coords(g); hol = g('ShaderNodeAttribute', attribute_name='hollow').outputs['Fac']; b = use(g, RB, dict(Vector=L, Random=g.m('MULTIPLY', rnd, .90), Hollow=hol, Up=up, Lichen=.75, Moss=g.ss(g.fr(rnd, 53.3), .25, 1., .0, .62), Dust=.10)); c, r, kw = b['Color'], b['Roughness'], {}
        if wet: h = use(g, WL, {'Local': g('ShaderNodeSeparateXYZ', {0: L}).outputs[2]})[0]; c, r, w = wetting(g, c, r, h, L); kw = {'Coat Weight': w, 'Coat Roughness': .05, 'Coat IOR': 1.33}
        principled(g, c, r, bump(g, b['Height']), .35, **kw); out[m.name] = m
    m, g = new('Cobble_Stone'); ge, oi, L, rnd, up = coords(g); a = g('ShaderNodeAttribute', attribute_name='stone').outputs['Fac']; b = use(g, RB, dict(Vector=L, Random=g.fr(g.m('ADD', a, g.m('MULTIPLY', rnd, .77)), 1.), Hollow=g('ShaderNodeAttribute', attribute_name='hollow').outputs['Fac'], Up=up, Lichen=.12, Moss=0., Dust=.42)); h = use(g, WL, {'Local': 5.})[0]; c, r, w = wetting(g, b['Color'], b['Roughness'], h, L); principled(g, c, r, bump(g, b['Height'], .55), .35, **{'Coat Weight': w, 'Coat Roughness': .06, 'Coat IOR': 1.33}); out[m.name] = m; return out, RB, WL
IMG = {}
def img(name):
    if name not in IMG: IMG[name] = bpy.data.images.load(T_+name); IMG[name].colorspace_settings.name = 'sRGB' if '_col' in name else 'Non-Color'
    return IMG[name]
def tex(g, name, v, box=False): n = g('ShaderNodeTexImage', {0: v}); n.image = img(name); n.projection = 'BOX' if box else 'FLAT'; n.projection_blend = .25; return n.outputs[0]
def water_mat():
    """studio stand-in only: still, clear water"""
    m, g = new('Studio water'); P = g('ShaderNodeNewGeometry').outputs['Position']; b = bump(g, g.m('ADD', g.m('MULTIPLY', g.noise(P, 1.6, 3.), .05), g.m('MULTIPLY', g.noise(P, 7., 2.), .008)), .55); f = g('ShaderNodeFresnel', {'IOR': 1.33, 'Normal': b}).outputs[0]; lp = g('ShaderNodeLightPath').outputs['Is Shadow Ray']; t = g('ShaderNodeBsdfTransparent', {0: (.84, .92, .885, 1)}); gl = g('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1, 1), 'Roughness': .03, 'Normal': b}); g('ShaderNodeOutputMaterial', {0: g('ShaderNodeMixShader', {0: g.m('MULTIPLY', f, g.m('SUBTRACT', 1., lp)), 1: t.outputs[0], 2: gl.outputs[0]}).outputs[0]}); return m
def ground_group(k, tile, box=False):
    """samples the tile twice with different offsets, blended by large soft patches, so the repeat never shows"""
    t, g, i, o = group('Tile '+k, [('Position', 'Vector')], [('Color', 'Color'), ('Roughness', 'Float'), ('Normal', 'Vector')]); P = i[0]; v1 = g.vm('SCALE', P, sc=1/tile); v2 = g.vm('ADD', v1, (.37, .61, .29)); d = g.noise(P, .21/tile*6, 4., .6); f = g.ss(d, .46, .54); mv = g.ss(g.noise(P, .055, 4., .6), .3, .7, .80, 1.18)
    c = g.mix(f, tex(g, k+'_col.jpg', v1, box), tex(g, k+'_col.jpg', v2, box)); g.t.links.new(g.scale(c, mv), o[0]); g.t.links.new(g.mix(f, tex(g, k+'_rgh.jpg', v1, box), tex(g, k+'_rgh.jpg', v2, box)), o[1])
    if box: R = json.load(open(T_+'meta.json'))[k]['height_range_m']; h = g.mix(f, tex(g, k+'_hgt.png', v1, box), tex(g, k+'_hgt.png', v2, box)); nr = bump(g, g.m('MULTIPLY', h, R))
    else: N = g('ShaderNodeNewGeometry').outputs['Normal']; q = g.mix(f, tex(g, k+'_nrm.png', v1), tex(g, k+'_nrm.png', v2)); nr = g.vm('NORMALIZE', g.vm('ADD', N, g.vm('ADD', g.vm('MULTIPLY', q, (2., 2., 2.)), (-1.004, -1.004, -2.))))
    g.t.links.new(nr, o[2]); return t
def ground_mats(WL):
    M = json.load(open(T_+'meta.json')); GR = {}; out = {}
    for k in ('gravel_bar', 'riverbed', 'scree', 'cliff_rock', 'forest_floor'):
        GR[k] = ground_group(k, M[k]['tile_m'], k == 'cliff_rock'); m, g = new('Ground_'+k); b = use(g, GR[k], {'Position': g('ShaderNodeNewGeometry').outputs['Position']}); principled(g, b[0], b[1], b[2], .3); out[k] = m
    # river bank: dry bar above the water, wet band, submerged bed below. Also the bed of the cobble patches, with sand where the point attribute says so
    for nm in ('Ground_river_bank', 'Cobble_Bed'):
        m, g = new(nm); P = g('ShaderNodeNewGeometry').outputs['Position']; h = use(g, WL, {'Local': 5.})[0]; a, b = use(g, GR['gravel_bar'], {'Position': P}), use(g, GR['riverbed'], {'Position': P}); sub = g.ss(g.m('ADD', h, g.m('MULTIPLY', g.m('SUBTRACT', g.noise(P, .8, 4.), .5), .5)), -.18, .05, 1., 0.); c, r, n = a[0], a[1], a[2]
        if nm == 'Cobble_Bed':
            sd = g('ShaderNodeAttribute', attribute_name='sand').outputs['Fac']; f1, f2 = g.noise(P, 7., 5., .6), g.noise(P, 260., 3., .7); sd = g.ss(g.m('ADD', sd, g.m('MULTIPLY', g.m('SUBTRACT', f1, .5), .9)), .42, .62); pb = g('ShaderNodeTexVoronoi', {'Vector': P, 'Scale': 75.}); pr = g('ShaderNodeSeparateColor', {0: pb.outputs['Color']}).outputs[0]; pk = g.m('MULTIPLY', g.ss(pb.outputs['Distance'], .22, .30, 1., 0.), g.ss(g.m('ADD', pr, g.m('MULTIPLY', f1, .4)), .78, .84))
            sc = g.scale(g.mix(g.ss(f1, .3, .7), (.180, .158, .125), (.300, .268, .218)), g.ss(f2, .25, .75, .62, 1.34)); sc = g.mix(pk, sc, g.scale(g.ramp(pr, [(.78, (.12, .12, .115)), (.88, (.30, .285, .26)), (.95, (.21, .16, .12))]), 1.)); c = g.mix(sd, c, sc); hs = g.m('ADD', g.m('MULTIPLY', f2, .0022), g.m('ADD', g.m('MULTIPLY', pk, .003), g.m('MULTIPLY', f1, .02))); n = g.mix(sd, n, bump(g, hs))
        c = g.mix(sub, c, b[0]); r = g.mix(sub, r, b[1]); n = g.vm('NORMALIZE', g.mix(sub, n, b[2])); c, r, w = wetting(g, c, r, g.m('ADD', h, .10), P, g.m('SUBTRACT', 1., g.m('MULTIPLY', sub, .75))); principled(g, c, r, n, .3, **{'Coat Weight': g.m('MULTIPLY', w, .8), 'Coat Roughness': .10, 'Coat IOR': 1.33}); out[nm] = m
    return out
