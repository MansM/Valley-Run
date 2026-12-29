"""F-16C style fighter, modelled from a public-domain USAF three-view. Metres, nose +Y, right wing +X, wing plane z=0."""
import os as _os; ROOT_ = _os.path.dirname(_os.path.abspath(__file__))
import bpy, math, os, numpy as np, scene as S
from mathutils import Vector, Matrix
from scipy.interpolate import PchipInterpolator as PC
HERE = os.path.dirname(os.path.abspath(__file__)); TX = HERE+'/tex/'
E = Vector((0, 2.50, .865))
sl = lambda X, Y: ((760-X)/100., (355-Y)/97.)               # side-view pixels -> (y, z)
tp = lambda X, Y: (7.42-(1393-X)/91.5, (423-Y)/82.2)         # top-view pixels  -> (y, lateral)
L0, L1, HX, Z0, Z1 = -7.8, 7.6, 5.2, -1.6, 3.6               # texture extents

# ------------------------------------------------------------------ painted maps: panel lines, rivets, markings
def textures():
    from PIL import Image, ImageDraw, ImageFont
    W = 8192; k = W/(L1-L0); ft = ROOT_+'/fonts/DejaVuSansCondensed-Bold.ttf'; F = lambda m: ImageFont.truetype(ft, max(8, int(m*k)))
    def rivets(d, pts, P):
        for (a, b), (c, e) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(c-a, e-b)/.05)); nx, ny = -(e-b), c-a; q = math.hypot(nx, ny) or 1
            for i in range(n+1):
                for s in (-1, 1):
                    u, v = P(a+(c-a)*i/n+s*.022*nx/q, b+(e-b)*i/n+s*.022*ny/q); d.ellipse((u-2.2, v-2.2, u+2.2, v+2.2), fill=150)
    # ---- top
    H = int(2*HX*k); g = Image.new('L', (W, H), 255); d = ImageDraw.Draw(g)
    TOP = [[(1140,379),(1140,423)],[(1090,373),(1090,423)],[(928,352),(928,382)],[(854,337),(854,380)],[(790,320),(790,378)],[(731,304),(731,380)],[(678,302),(678,366)],[(634,302),(634,423)],[(523,302),(523,423)],[(449,302),(449,423)],[(376,329),(376,423)],[(288,329),(288,423)],[(239,329),(239,423)],[(205,355),(205,423)],[(168,355),(168,423)],
      [(1090,399),(1138,403)],[(855,380),(1088,388)],[(634,364),(690,368),(731,380),(855,381)],[(445,332),(634,332),(731,335),(854,357)],[(449,369),(634,369)],[(288,380),(449,380)],[(168,380),(239,380)],[(168,394),(239,394)],[(70,355),(376,355)],[(523,405),(634,405)],
      [(471,310),(488,310),(488,326),(471,326),(471,310)],[(420,407),(433,407),(433,423)],[(667,409),(711,409),(711,423)],[(560,310),(600,310),(600,326),(560,326),(560,310)],[(300,390),(360,390),(360,410),(300,410),(300,390)],
      [(500,60),(560,150),(640,240)],[(470,120),(600,290)],[(430,60),(520,180)],[(455,200),(455,290)],[(147,190),(260,320)],[(100,190),(100,329)],[(150,200),(150,329)],[(60,260),(210,260)]]
    HV = [[(634,302),(438,38)],[(441,329),(403,120),(392,38)],[(371,121),(406,121)],[(445,329),(371,329)]]
    P = lambda y, x: ((y-L0)*k, (HX-x)*k)
    for sg in (1, -1):
        for ln, w, c in [(l, 5, 70) for l in TOP]+[(l, 10, 0) for l in HV]:
            pts = [(tp(*q)[0], sg*tp(*q)[1]) for q in ln]; d.line([P(*q) for q in pts], fill=c, width=w, joint='curve'); rivets(d, pts, P)
        for X, Y, r in ((597,286,.075),(560,220,.05),(500,150,.05),(330,345,.045)):
            y, x = tp(X, Y); u, v = P(y, sg*x); q = r*k; d.ellipse((u-q, v-q, u+q, v+q), outline=60, width=5)
    g.resize((W//2, H//2), Image.LANCZOS).save(TX+'top_lines.png')
    # ---- side: upper half of the image = right side, lower half = left side
    H = int((Z1-Z0)*k); g = Image.new('L', (W, 2*H), 255); c = Image.new('RGBA', (W, 2*H), (0, 0, 0, 0)); d = ImageDraw.Draw(g); dc = ImageDraw.Draw(c)
    SD = [[(289,317),(289,389)],[(345,305),(345,390)],[(397,331),(397,386)],[(523,303),(523,350)],[(599,287),(599,325)],[(669,270),(669,350)],[(729,310),(729,438)],[(782,313),(782,338)],[(824,293),(824,312)],[(840,287),(840,340)],[(958,287),(958,338)],[(1038,290),(1038,338)],[(1128,250),(1128,290)],[(1221,290),(1221,345)],[(1227,240),(1227,290)],[(1273,290),(1273,330)],[(1345,290),(1345,418)],
      [(345,331),(397,331)],[(289,331),(345,322)],[(289,360),(345,360)],[(510,303),(600,298),(730,300),(840,311),(1270,313)],[(669,283),(824,293),(958,295)],[(1038,325),(1200,330),(1390,342)],[(669,402),(1240,395),(1345,398)],[(974,434),(974,400)],[(1078,434),(1078,398)],[(600,400),(600,438)],[(815,402),(815,440)],[(540,415),(670,415)],[(850,410),(950,410),(950,430),(850,430),(850,410)],
      [(1128,260),(1227,260)],[(1240,120),(1340,240)],[(1300,200),(1360,200)],[(1330,130),(1430,130)],[(1290,170),(1400,170)],[(1380,240),(1380,170)],[(700,320),(700,345)],[(560,370),(640,370),(640,395),(560,395),(560,370)],[(420,340),(500,340),(500,365),(420,365),(420,340)],[(300,325),(330,322),(330,350),(300,352),(300,325)]]
    SH = [[(1322,290),(1478,55)],[(1227,240),(1427,38)],[(1322,288),(1430,288)]]
    for half, sg in ((0, 1), (1, -1)):
        P = lambda y, z, o=half*H: ((y-L0)*k, o+(Z1-z)*k)
        for ln, w, col in [(l, 5, 70) for l in SD]+[(l, 9, 0) for l in SH]:
            pts = [sl(*q) for q in ln]; d.line([P(*q) for q in pts], fill=col, width=w, joint='curve'); rivets(d, pts, P)
        def text(y, z, s, m, col):
            f = F(m); b = f.getbbox(s); t = Image.new('RGBA', (b[2]+12, b[3]+12), (0, 0, 0, 0)); ImageDraw.Draw(t).text((6, 2), s, font=f, fill=col)
            if sg < 0: t = t.transpose(Image.FLIP_LEFT_RIGHT)
            u, v = P(y, z); c.alpha_composite(t, (int(u-t.width/2), int(v-t.height/2)))
        text(-5.95, 1.78, '016', .34, (205, 205, 196, 235)); text(-6.25, 2.34, 'VR', .46, (205, 205, 196, 235)); text(4.40, .03, '016', .17, (30, 32, 32, 230))
        text(2.05, -.60, 'DANGER', .055, (190, 40, 30, 235)); text(2.05, -.67, 'JET INTAKE', .04, (190, 40, 30, 235)); text(3.0, .36, 'RESCUE', .05, (196, 170, 60, 235)); text(1.0, .02, 'NO STEP', .04, (30, 32, 32, 200)); text(-3.2, .2, 'FUEL VENT', .035, (30, 32, 32, 200))
        a = [P(*q) for q in ((2.36, -.40), (2.02, -.52), (2.26, -.52))]; dc.line(a+[a[0]], fill=(190, 40, 30, 235), width=9)
        a = [P(*q) for q in ((3.22, .34), (3.42, .34), (3.32, .22))]; dc.polygon(a, fill=(196, 170, 60, 235))
        for (y0, z0, y1, z1) in ((4.0, .30, 3.35, .335), (-5.2, 1.02, -5.9, 1.02), (-.3, .43, -.95, .42)): dc.line([P(y0, z0), P(y1, z1)], fill=(182, 196, 128, 255), width=int(.055*k))
    g.resize((W//2, H), Image.LANCZOS).save(TX+'side_lines.png'); c.resize((W//2, H), Image.LANCZOS).save(TX+'side_marks.png')
    # ---- cockpit displays
    G = (90, 255, 140); im = Image.new('RGBA', (1024, 1024), (90, 255, 140, 0)); d = ImageDraw.Draw(im); g = G+(255,)
    for i, a in enumerate((-10, -5, 0, 5, 10)):
        y = 500-a*36; w = 270 if a == 0 else 130
        for s in (-1, 1):
            d.line([(512+s*78, y), (512+s*(78+w), y)], g, 6)
            if a: d.line([(512+s*(78+w), y), (512+s*(78+w), y+(24 if a > 0 else -24))], g, 6); d.text((512+s*(118+w), y), str(abs(a)), g, ImageFont.truetype(ft, 36), 'mm')
    d.ellipse((488, 512, 536, 560), outline=g, width=6); d.line([(488, 536), (450, 536)], g, 6); d.line([(536, 536), (574, 536)], g, 6); d.line([(512, 512), (512, 486)], g, 6)
    f = ImageFont.truetype(ft, 56); s = ImageFont.truetype(ft, 40)
    for x, t in ((120, '486'), (904, '180')): d.rectangle((x-82, 462, x+82, 538), outline=g, width=6); d.text((x, 500), t, g, f, 'mm')
    for i in range(-6, 7): d.line([(512+i*48, 900), (512+i*48, 900-(36 if i % 2 == 0 else 20))], g, 5)
    for i, t in ((-4, '35'), (0, '36'), (4, '01')): d.text((512+i*48, 935), t, g, s, 'mm')
    d.text((70, 330), '7.1 G', g, s); d.text((70, 640), 'M .74', g, s); d.text((70, 690), 'NAV', g, s); d.text((850, 640), 'R 0180', g, s, 'la'); d.arc((262, 250, 762, 750), 55, 125, g, 5); im.save(TX+'hud.png')
    def scr(n, fn):
        im = Image.new('RGB', (512, 512), (2, 7, 8)); fn(ImageDraw.Draw(im)); im.save(TX+n)
    gr, cy, am, wh = (70, 230, 130), (80, 200, 235), (250, 175, 60), (235, 240, 238); sm = ImageFont.truetype(ft, 30)
    def a(d):
        for r in (90, 165, 235): d.ellipse((256-r, 300-r, 256+r, 300+r), outline=(30, 110, 80), width=3)
        d.line([(256+70*math.sin(i/9)+i*.4-50, 505-i*4.6) for i in range(105)], cy, 12); d.polygon([(256, 272), (242, 312), (270, 312)], wh)
        for i, t in enumerate(('HSD', 'NAV', 'TGP', 'SMS')): d.text((70+i*122, 26), t, gr, sm, 'mm')
    def b(d):
        d.rectangle((0, 0, 512, 262), (30, 88, 146)); d.rectangle((0, 262, 512, 512), (96, 64, 32)); d.line([(0, 262), (512, 262)], wh, 6)
        for j in range(-4, 5): d.line([(256-(60 if j % 2 == 0 else 34), 262+j*44), (256+(60 if j % 2 == 0 else 34), 262+j*44)], wh, 4)
        d.line([(110, 268), (205, 268)], am, 12); d.line([(307, 268), (402, 268)], am, 12); d.ellipse((248, 260, 264, 276), fill=am)
    def cc(d):
        d.ellipse((16, 16, 496, 496), outline=wh, width=5)
        for q in range(0, 360, 10): r = 236; t = 26 if q % 30 == 0 else 14; e = math.radians(q); d.line([(256+r*math.cos(e), 256+r*math.sin(e)), (256+(r-t)*math.cos(e), 256+(r-t)*math.sin(e))], wh, 4)
        d.line([(256, 60), (256, 452)], am, 9); d.polygon([(256, 40), (238, 84), (274, 84)], am); d.line([(200, 180), (200, 330)], cy, 6)
    def e(d):
        for i, v in enumerate((.94, .72, .61, .88)): x = 62+i*108; d.rectangle((x, 96, x+56, 420), outline=(60, 95, 95), width=3); d.rectangle((x+5, 416-310*v, x+51, 416), fill=gr if v < .9 else am); d.text((x+28, 62), str(int(v*100)), wh, sm, 'mm')
        d.text((256, 466), 'RPM  NOZ  FTIT  OIL', cy, sm, 'mm')
    for n, fn in (('mfd_nav.png', a), ('mfd_adi.png', b), ('mfd_hsi.png', cc), ('mfd_eng.png', e)): scr(n, fn)

# ------------------------------------------------------------------ paint
def img(name, colour=True):
    i = bpy.data.images.get(name) or bpy.data.images.load(TX+name); i.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    if not i.packed_file: i.pack()
    return i
def mat_skin(name='F-16 paint', scheme=1., radome=True):
    """scheme 1 = green/grey/sand camouflage, 0 = two-tone grey"""
    m = bpy.data.materials.new(name); m.use_nodes = True; n = S.N(m); tc = n('ShaderNodeTexCoord'); P = tc.outputs['Object']; q = n('ShaderNodeSeparateXYZ', {0: P}); X, Y, Z = q.outputs; M = n.math
    nr = n('ShaderNodeSeparateXYZ', {0: tc.outputs['Normal']}); nz = nr.outputs[2]
    u = M('DIVIDE', M('SUBTRACT', Y, L0), L1-L0); vt = M('DIVIDE', M('ADD', X, HX), 2*HX); vs = M('ADD', M('DIVIDE', M('SUBTRACT', Z, Z0), 2*(Z1-Z0)), M('MULTIPLY', M('GREATER_THAN', X, 0.), .5))
    T = lambda im, v, c=False: n('ShaderNodeTexImage', {0: n('ShaderNodeCombineXYZ', {0: u, 1: v}).outputs[0]}, image=img(im, c), extension='EXTEND', interpolation='Cubic')
    flat = n('ShaderNodeMapRange', {0: M('ABSOLUTE', nz), 1: .52, 2: .62}).outputs[0]
    ln = n.mix(flat, T('side_lines.png', vs).outputs[0], T('top_lines.png', vt).outputs[0])
    lines = n('ShaderNodeSeparateColor', {0: ln}).outputs[0]
    nse = lambda s, d, w=0., st=None: n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeVectorMath', {0: n('ShaderNodeVectorMath', {0: P, 1: (w, w*.7, w*1.3)}, operation='ADD').outputs[0], 1: st or (1, 1, 1)}, operation='MULTIPLY').outputs[0], 'Scale': s, 'Detail': d, 'Roughness': .55}).outputs[0]
    step = lambda v, a, b=.008: n('ShaderNodeMapRange', {0: v, 1: a-b, 2: a+b}).outputs[0]
    camo = n.mix(step(nse(.62, 1.6, 3.1), .50), (.070, .078, .080), (.088, .108, .050)); camo = n.mix(step(nse(.70, 1.6, 17.3), .575), camo, (.255, .232, .165)); camo = n.mix(step(nse(.95, 1.4, 41.), .635), camo, (.040, .044, .043))
    grey = n.mix(step(M('ADD', Z, M('MULTIPLY', nse(.5, 1., 7.), .5)), .42, .03), (.215, .235, .25), (.085, .098, .110))
    up = n.mix(scheme, grey, camo); low = (.34, .36, .375)
    under = M('MULTIPLY', n('ShaderNodeMapRange', {0: M('ADD', nz, M('MULTIPLY', nse(1.1, 2., 5.), .5)), 1: -.10, 2: -.02}).outputs[0], 1.); col = n.mix(under, low, up)
    if radome: col = n.mix(step(Y, 4.68, .004), col, (.115, .122, .126))
    mk = T('side_marks.png', vs, True); col = n.mix(M('MULTIPLY', M('MULTIPLY', mk.outputs[1], M('SUBTRACT', 1., flat)), .88), col, mk.outputs[0])
    st = n('ShaderNodeMapRange', {0: nse(2.2, 8., 0., (2.4, .22, 2.4)), 1: .30, 2: .72, 3: .70, 4: 1.14}).outputs[0]; fine = n('ShaderNodeMapRange', {0: nse(14., 6., 9.), 1: .3, 2: .7, 3: .92, 4: 1.06}).outputs[0]
    aft = n('ShaderNodeMapRange', {0: Y, 1: -6.1, 2: -4.2, 3: .62, 4: 1.}).outputs[0]
    col = n('ShaderNodeVectorMath', {0: col, 'Scale': M('MULTIPLY', M('MULTIPLY', st, fine), aft)}, operation='SCALE').outputs[0]
    col = n.mix(1., col, n.mix(lines, (.36, .35, .34), (1., 1., 1.)), 'MULTIPLY')
    bp = n('ShaderNodeBump', {'Strength': .45, 'Distance': .006, 'Height': lines}).outputs[0]
    bp = n('ShaderNodeBump', {'Strength': .10, 'Distance': .02, 'Height': nse(1.7, 2., 3.), 'Normal': bp}).outputs[0]
    ro = n('ShaderNodeMapRange', {0: nse(2.2, 8., 0., (2.4, .22, 2.4)), 1: .3, 2: .7, 3: .64, 4: .48}).outputs[0]
    S.finish(n, n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': ro, 'Metallic': 0., 'Specular IOR Level': .32, 'Coat Weight': .03, 'Coat Roughness': .3, 'Normal': bp}).outputs[0]); return m

# ------------------------------------------------------------------ airframe
def tabf(rows):
    a = np.array(sorted(rows), float); f = PC(a[:, 0], a[:, 1:]); lo, hi = a[0, 0], a[-1, 0]; return lambda y: f(np.clip(y, lo, hi))
BODY = tabf([(6.52,.012,-.155,-.143,-.167,2),(6.45,.05,-.153,-.10,-.186,2),(6.3,.105,-.148,-.03,-.205,2),(6.,.20,-.13,.08,-.25,2),(5.5,.335,-.10,.232,-.30,2.),(4.71,.505,-.05,.39,-.35,2.1),(4.15,.585,-.01,.495,-.365,2.2),(3.6,.62,0,.525,-.37,2.25),(2.4,.635,0,.545,-.37,2.3),(1.9,.635,0,.64,-.37,2.15),(1.4,.63,0,.78,-.38,2.),(.9,.625,0,.875,-.4,1.95),(.5,.625,0,.81,-.4,1.95),(0,.64,0,.75,-.42,2.),(-.9,.68,0,.70,-.5,2.1),(-2.25,.72,0,.69,-.6,2.2),(-4.5,.725,0,.68,-.66,2.15),(-5.6,.70,.01,.67,-.64,2.03),(-6.12,.672,.015,.67,-.645,2.)])
SHELF = tabf([(6.6,.02,.01,2),(4.3,.30,.02,2),(3.95,.52,.03,2),(3.8,.615,.035,1.8),(3.56,.70,.05,1.7),(2.6,.865,.075,1.6),(1.59,1.05,.10,1.6),(.8,1.28,.115,1.9),(.3,1.41,.12,2.4),(-.08,1.47,.125,3.),(-2.80,1.47,.12,4.),(-2.98,1.14,.12,4.5),(-5.9,1.14,.105,5.),(-6.12,1.13,.10,5.)])
TRUNK = tabf([(2.44,.735,-.43,-.905,3.0),(2.2,.755,-.415,-.905,3.1),(1.5,.775,-.35,-.895,3.4),(0,.79,-.2,-.885,3.6),(-2,.79,-.1,-.865,3.4),(-3.4,.785,-.05,-.825,3.),(-4.8,.735,0,-.755,2.5),(-6.0,.665,0,-.648,2.05)])
CAN = tabf([(4.12,.05,.485,.505),(4.0,.165,.488,.572),(3.8,.265,.492,.70),(3.6,.325,.497,.825),(3.2,.398,.512,1.02),(2.8,.436,.528,1.125),(2.45,.450,.54,1.158),(2.,.446,.585,1.125),(1.5,.412,.68,1.03),(1.1,.345,.775,.945),(.82,.25,.845,.89)])
def body_ring(y, m=46):
    wb, zc, zt, zb, nb = BODY(y); xe, t, ex = SHELF(y); zo = float(np.interp(y, [2.5, 4.0, 5.5, 6.52], [0, -.01, -.10, -.155])); p = 4.6
    u = np.linspace(-1, 1, 2*m+1); th = np.sign(u)*np.abs(u)**1.55*math.pi/2; c, s = np.cos(th), np.sin(th); c[0] = c[-1] = 0
    def cast(f):
        a, b = np.zeros_like(th), np.full_like(th, 3.)
        for _ in range(34): h = (a+b)/2; i = f(h*c, zo+h*s); a = np.where(i, h, a); b = np.where(i, b, h)
        return a
    r1 = cast(lambda x, z: np.abs(x/wb)**nb+np.where(z > zc, np.abs((z-zc)/(zt-zc)), np.abs((z-zc)/(zc-zb)))**nb < 1)
    r2 = cast(lambda x, z: (np.abs(z-zo) < t*np.clip(1-(x/xe)**ex, 0, 1)**(.5 if ex > 2.2 else .9)+.004) & (x < xe))
    r = (r1**p+r2**p)**(1/p); r = np.minimum(r, np.maximum(np.maximum(r1, r2)*1.16, .001)); X, Z = r*c, zo+r*s
    return [(x, y, z) for x, z in zip(X, Z)]+[(-x, y, z) for x, z in list(zip(X, Z))[1:-1][::-1]]
def can_ring(y, m=40, k=1., lo=-.03):
    w, zs, zt = CAN(y); a = np.linspace(0, math.pi, m); c, s = np.cos(a), np.sin(a)
    return [(k*w*math.copysign(abs(q)**(2/2.15), q), y, zs+lo*(1 if i in (0, m-1) else 0)+k*(zt-zs)*r**(2/2.15)) for i, (q, r) in enumerate(zip(c, s))]
def strip(name, rings, mat, col, closed=False, smooth=True, sharp=None):
    n = len(rings[0]); v = [p for r in rings for p in r]; f = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(rings)-1) for j in range(n if closed else n-1)]
    return S.pydata(name, v, f, mat, col, smooth, sharp)
def clear(name, tint, base, edge):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = S.N(m); lw = n('ShaderNodeLayerWeight', {0: .5}).outputs['Facing']
    f = n.math('ADD', base, n.math('MULTIPLY', n.math('POWER', lw, 4.), edge)); f = n.math('MULTIPLY', f, n.math('SUBTRACT', 1., n('ShaderNodeLightPath').outputs['Is Shadow Ray']))
    n('ShaderNodeOutputMaterial', {0: n('ShaderNodeMixShader', {0: f, 1: n('ShaderNodeBsdfTransparent', {0: (*tint, 1)}).outputs[0], 2: n('ShaderNodeBsdfGlossy', {'Roughness': .0}).outputs[0]}).outputs[0]}); return m
AF = lambda le, te, tc, up=Vector((0, 0, 1)), n=18: S.airfoil(le, te, tc, up, n)

def build(scheme=1.):
    if not os.path.exists(TX+'mfd_eng.png'): textures()
    root = S.link(bpy.data.objects.new('F-16', None)); root.empty_display_size = 6; root.rotation_mode = 'QUATERNION'; C = {}
    for k, nme in (('ext', 'F-16 airframe'), ('ck', 'F-16 cockpit'), ('pilot', 'F-16 pilot'), ('fx', 'F-16 afterburner'), ('vap', 'F-16 vapour'), ('lights', 'F-16 cockpit lights')): C[k] = bpy.data.collections.new(nme); bpy.context.scene.collection.children.link(C[k])
    x = C['ext']; skin = mat_skin(scheme=scheme); dark = S.mat('Duct dark', (.010, .010, .011), .7); white = S.mat('Duct paint', (.30, .30, .29), .5); metal = S.mat('Nozzle metal', (.155, .135, .12), .36, .92, bump=(26, .3, .006)); hot = S.mat('Hot metal', (.24, .19, .155), .30, .95, bump=(18, .3, .006)); cer = S.mat('Nozzle liner', (.30, .27, .235), .75, .1, bump=(30, .3, .004))
    edge = S.mat('Bare metal', (.42, .42, .41), .35, .8); grey = S.mat('Fairing grey', (.105, .112, .116), .45, .0); seal = S.mat('Canopy frame', (.050, .054, .055), .42)
    # fuselage, with the cockpit opening cut out
    ys = np.unique(np.r_[np.linspace(6.52, 5.6, 26), np.linspace(5.6, -2.7, 200), np.linspace(-2.7, -3.05, 12), np.linspace(-3.05, -6.12, 70)])[::-1]; R = [body_ring(y) for y in ys]; n = len(R[0]); v = [p for r in R for p in r]; f = []
    for i in range(len(R)-1):
        ym = (ys[i]+ys[i+1])/2; wc = float(CAN(ym)[0])
        for j in range(n):
            q = (i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j); xm = sum(v[a][0] for a in q)/4; zm = sum(v[a][2] for a in q)/4
            if 1.92 < ym < 3.78 and abs(xm) < wc-.055 and zm > .2: continue
            f.append(q)
    f += [tuple(range(n)), tuple(range((len(R)-1)*n, len(R)*n))]; S.pydata('Fuselage', v, f, skin, x, True, 50)
    # intake and lower trunk
    sup = lambda y, w, zt, zb, e, sh=0., m=72: S.sup(y, w, (zt-zb)/2, (zt-zb)/2, (zt+zb)/2, e, 0., m, sh)
    rake = lambda y: .55*float(np.clip((y-1.2)/1.24, 0, 1))
    T = [sup(y, *TRUNK(y), rake(y)) for y in np.linspace(2.44, -6.0, 90)]; w, a, b, e = TRUNK(2.44)
    lip = [sup(2.44-.10+d, w-g, a-g, b+g, e, .55) for g, d in ((.042, 0), (.036, .06), (.022, .092), (.010, .10))]
    strip('Intake trunk', [sup(2.44-.10+.10, w-.002, a-.002, b+.002, e, .55)]+T[1:], skin, x, True, sharp=45); strip('Intake lip', lip+[sup(2.44, w-.002, a-.002, b+.002, e, .55)]+[T[1]], edge, x, True)
    strip('Intake duct', [sup(2.34, w-.042, a-.042, b+.042, e, .55), sup(1.7, .62, -.45, -.83, 2.8, .2), sup(.8, .50, -.33, -.80, 2.3), sup(-.3, .44, -.20, -.76, 2.)], white, x, True); S.pydata('Duct end', sup(-.28, .46, -.18, -.78, 2.), [tuple(range(72))], dark, x)
    S.box('Intake strut', (0, 2.12, -.67), (.028, .42, .47), white, x, bevel=.012); S.box('Splitter', (0, 1.95, -.395), (.72, .75, .05), dark, x)
    S.tube('Data link antenna', [(0, 1.72, -.89), (0, 1.62, -1.03)], .022, grey, x, 3)
    for sg in (-1, 1):
        # wing, flaps and control surfaces drawn by the panel map
        strip('Wing', [AF((sg*a, .247-.779*(a-1.05), .0), (sg*a, -3.75, .0), .040*(4.0-.779*(a-1.05))/2) for a in np.linspace(1.05, 4.70, 14)], skin, x, True, sharp=60)
        rl = [(-1.50, .012, .0), (-1.58, .040, .01), (-1.80, .052, .02), (-2.2, .060, .02), (-3.7, .062, .015), (-3.98, .05, .01), (-4.0, .01, .01)]
        S.loft('Tip rail', [S.sup(y, .055*(r/.062), r, r, z, 3.2, sg*4.755, 24) for y, r, z in rl], grey, x)
        missile(sg*4.90, -2.55, .012, x)
        for a in (-3.05, -3.5): S.box('Rail lug', (sg*4.84, a+.6, .012), (.07, .16, .05), grey, x)
        for a in (2.35, 3.45): S.loft('Pylon fairing', [S.sup(y, .035*q, .10*q, .13*q, -.09, 2.2, sg*a, 20) for y, q in ((-.9-.62*(a-2.35)-.1, .05), (-1.15-.62*(a-2.35), .8), (-2.2-.3*(a-2.35), 1), (-3.3, .7), (-3.62, .05))], grey, x)
        for i in range(4): a = 2.9+i*.5; S.tube('Static wick', [(sg*a, -3.74, 0), (sg*a, -3.92, 0)], .0035, dark, x, 1)
        an = math.tan(math.radians(10)); zf = lambda a: -.04-(a-1.0)*an
        strip('Stabilator', [AF((sg*a, -4.62-.856*(a-.95), zf(a)), (sg*a, -7.12, zf(a)), .042*(2.5-.856*(a-.95))/2) for a in np.linspace(.95, 2.72, 9)]+[AF((sg*2.79, -6.32, zf(2.79)), (sg*2.79, -7.03, zf(2.79)), .006)], skin, x, True, sharp=60)
        for y0, y1, z1, z2 in ((-6.05, -7.04, .10, .035),):
            for up in (-1, 1): S.loft('Speed brake', [S.sup(y, .205, .042*q+.004, .042*q+.004, up*(.052*q+.006), 5., sg*.925, 28) for y, q in ((-5.9, 1.), (-6.5, .82), (-7.0, .30), (-7.04, .1))], skin, x)
        cu = Vector((sg*math.sin(math.radians(14)), 0, -math.cos(math.radians(14)))); up = Vector((math.cos(math.radians(14)), 0, sg*math.sin(math.radians(14)))); o = Vector((sg*.60, 0, -.66))
        strip('Ventral fin', [AF(o+cu*h+Vector((0, y0, 0)), o+cu*h+Vector((0, y1, 0)), .017, up, 10) for h, y0, y1 in ((0, -3.30, -4.82), (.30, -3.50, -4.82), (.56, -3.68, -4.80), (.59, -3.78, -4.72))], skin, x, True)
        S.ellipsoid('Nav light', (sg*.78, 1.62, -.55), (.03, .08, .035), S.mat('Nav '+('green' if sg > 0 else 'red'), (0, 0, 0), .4, emis=(((.1, 1., .35) if sg > 0 else (1., .05, .03)), 9.)), x, 16)
        S.ellipsoid('AoA probe', (sg*.375, 5.38, -.06), (.035, .035, .008), edge, x, 12)
        S.ellipsoid('ECM blister', (sg*.10, -5.35, .97), (.045, .34, .055), grey, x, 24)
    S.ellipsoid('Gun fairing', (-.86, 1.75, .115), (.13, .75, .085), skin, x, 36); S.ellipsoid('Gun port', (-.80, 2.22, .155), (.05, .24, .035), dark, x, 24)
    # vertical tail
    strip('Tail base', [S.sup(y, wd, (zt-.45)/2, (zt-.45)/2, (zt+.45)/2, 3.2, 0., 40) for y, wd, zt in ((-2.2, .012, .70), (-2.7, .035, .80), (-3.3, .06, .955), (-3.9, .085, 1.12), (-4.38, .10, 1.225), (-5.2, .115, 1.20), (-6.2, .110, 1.19), (-6.70, .085, 1.17), (-6.82, .02, 1.12))], skin, x, True, sharp=50)
    X_ = Vector((1, 0, 0)); fl = lambda z: (-4.38-(z-1.25)*1.0594, -6.70-(z-1.25)*.4208)
    strip('Tail fin', [AF((0, fl(z)[0], z), (0, fl(z)[1], z), .048*(fl(z)[0]-fl(z)[1])/2, X_) for z in np.linspace(1.0, 3.18, 12)]+[AF((0, -6.52, 3.235), (0, -7.5, 3.235), .012, X_)], skin, x, True, sharp=60)
    S.loft('Fin tip', [S.sup(y, r, r, r, 3.215, 2., 0., 20) for y, r in ((-6.50, .008), (-6.62, .035), (-7.0, .046), (-7.55, .046), (-7.62, .02))], grey, x); S.loft('Fin root light', [S.sup(y, r, r*1.2, r*1.2, .98, 2.4, 0., 20) for y, r in ((-6.6, .07), (-6.95, .065), (-7.0, .02))], grey, x)
    S.ellipsoid('Beacon', (0, -5.9, 3.0), (.001, .001, .001), dark, x, 6)
    # nozzle
    seg = 15*12
    def petal(y, r, d):
        o = []
        for j in range(seg): a = 2*math.pi*j/seg; t = (j % 12)/12; nt = 1 if t < .10 or t > .90 else 0; q = r*(1-d*nt); o.append((q*math.cos(a), y, .012+q*math.sin(a)))
        return o
    strip('Engine band', [petal(-6.02, .664, 0), petal(-6.16, .662, 0), petal(-6.17, .645, 0), petal(-6.24, .642, 0)], metal, x, True, sharp=30)
    strip('Nozzle petals', [petal(y, r, d) for y, r, d in ((-6.22, .650, .0), (-6.25, .645, .02), (-6.6, .598, .03), (-6.95, .535, .035), (-7.28, .455, .04), (-7.33, .440, .04))], metal, x, True, sharp=25)
    strip('Nozzle rim', [petal(-7.33, .440, .04), petal(-7.335, .425, .02), petal(-7.25, .432, .0)], hot, x, True); strip('Nozzle inside', [petal(-7.25, .432, 0), petal(-6.8, .455, .02), petal(-6.45, .43, .03), petal(-5.4, .46, .0), petal(-4.9, .45, 0)], cer, x, True, sharp=30)
    for r in (.12, .24, .36): S.tube('Flame holder', [(r*math.cos(a), -5.15, .012+r*math.sin(a)) for a in np.linspace(0, 2*math.pi, 40)], .014, hot, x, 2)
    S.pydata('Engine end', petal(-4.92, .46, 0), [tuple(range(seg))], dark, x)
    # canopy
    gl = clear('Canopy glass', (.90, .87, .79), .022, .42); bow = lambda a: 2.16-.30*math.sin(a)
    def glass(name, ya, yb, k):
        rings = []
        for t in np.linspace(0, 1, k):
            r = []
            for i, a in enumerate(np.linspace(0, math.pi, 44)):
                A = ya if not callable(ya) else ya(a); B = yb if not callable(yb) else yb(a); y = A+(B-A)*t; r.append(can_ring(y, 44)[i])
            rings.append(r)
        return strip(name, rings, gl, x)
    glass('Canopy', 4.12, lambda a: bow(a)+.045, 46); glass('Rear canopy', lambda a: bow(a)-.045, .84, 22)
    strip('Canopy bow', [[can_ring(bow(a)+d, 44, k)[i] for i, a in enumerate(np.linspace(0, math.pi, 44))] for d, k in ((.055, .985), (.055, 1.006), (-.055, 1.006), (-.055, .985), (.055, .985))], seal, x, False, sharp=40)
    for sg in (-1, 1): S.tube('Canopy sill', [(sg*float(CAN(y)[0])*1.0, y, float(CAN(y)[1])-.012) for y in np.linspace(4.10, .86, 60)], .021, seal, x, 4, lambda t: 1.)
    S.tube('Canopy nose seal', [(float(CAN(4.1)[0])*q, 4.115, .492) for q in (-1, 0, 1)], .02, seal, x, 3)
    # small parts
    S.tube('Pitot probe', [(0, 6.48, -.155), (0, 6.95, -.155), (0, 6.96, -.155), (0, 7.42, -.155)], .024, edge, x, 5, lambda t: 1. if t < .4 else .5)
    S.loft('Spine antenna', [S.sup(y, .012*q, .16*q, .10*q, .80, 2., 0., 16) for y, q in ((-2.36, .1), (-2.44, .7), (-2.55, 1.), (-2.66, .9), (-2.70, .1))], grey, x); S.ellipsoid('Formation light', (0, -1.15, .705), (.03, .06, .02), edge, x, 14)
    for i, y in enumerate((4.62, 4.52, 4.42, 4.32)): S.box('IFF blade', (0, 0, 0), (.001, .001, .001), dark, x) if False else S.pydata('IFF blade', [(q*.006+(i-1.5)*.07, y0, z0) for q in (-1, 1) for y0, z0 in ((4.52, .40), (4.38, .425), (4.41, .515), (4.47, .505))], [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)], grey, x)
    burner(C['fx']); vapour(C['vap']); cockpit(C['ck'], C['pilot'], C['lights'])
    for c in C.values():
        for o in c.objects: o.parent = root
    return root, C
def missile(cx, cy, cz, col):
    w = bpy.data.materials.get('Missile white') or S.mat('Missile white', (.46, .47, .47), .4); k = bpy.data.materials.get('Missile seeker') or S.mat('Missile seeker', (.02, .02, .022), .15); b = bpy.data.materials.get('Missile band') or S.mat('Missile band', (.30, .22, .04), .5)
    r = .0635; f = lambda y, q: S.sup(cy+y, q, q, q, cz, 2., cx, 28)
    S.loft('Missile body', [f(y, q) for y, q in ((1.33, r*.72), (1.18, r), (-1.42, r), (-1.44, r*.8))], w, col, sharp=40); S.loft('Missile seeker', [f(1.33+.085*math.sin(a), r*.72*math.cos(a)+.0004) for a in np.linspace(0, math.pi/2, 9)], k, col)
    for y in (.62, .1): S.loft('Missile band', [f(y, r+.001), f(y-.05, r+.001)], b, col, caps=(False, False))
    for j in range(4):
        a = math.pi/4+j*math.pi/2; d = Vector((math.cos(a), 0, math.sin(a))); up = Vector((-math.sin(a), 0, math.cos(a))); o = Vector((cx, cy, cz))
        for y0, y1, t0, t1, h in ((1.08, .82, .93, .84, .16), (-.92, -1.42, -1.18, -1.42, .23)): strip('Missile fin', [AF(o+d*(r*.9)+Vector((0, y0, 0)), o+d*(r*.9)+Vector((0, y1, 0)), .006, up, 6), AF(o+d*(r+h)+Vector((0, t0, 0)), o+d*(r+h)+Vector((0, t1, 0)), .003, up, 6)], w, col, True)
def burner(c):
    ring = lambda y, r, m=36: S.sup(y, r, r, r, .012, 2., 0., m)
    S.pydata('Burner core', ring(-5.3, .44), [tuple(range(36))], S.mat('Burner core', (0, 0, 0), 1, emis=((1., .32, .07), 2.4)), c)
    S.loft('Burner glow', [ring(-5.4-1.8*t, .40+.02*t) for t in np.linspace(0, 1, 6)][::-1], S.mat_glow('Burner glow', (1., .42, .14), 3.0, 1.0, 0., amt=.35), c, caps=(False, False))
    S.loft('Plume', [ring(-7.2-6.2*t, .41*(1-t)**.60*(1+.09*math.sin(t*30))+.01) for t in np.linspace(0, 1, 60)][::-1], S.mat_glow('Plume', (1., .30, .07), 2.7, 1.4, 2.2, amt=.42), c, caps=(False, False))
    S.loft('Plume core', [ring(-7.0-4.4*t, .25*(1-t)**.65*(1+.16*math.sin(t*34))+.008) for t in np.linspace(0, 1, 70)][::-1], S.mat_glow('Plume core', (.62, .55, 1.), 3.2, 1.4, 1.3, amt=.60), c, caps=(False, False))
def vapour(c):
    v = S.mat_glow('Vapour', (.95, .93, .92), 1.0, 1.5, 1.3, noise=.5, amt=.55)
    for sg in (-1, 1): S.tube('Tip vortex', [(sg*(4.88+.2*math.sin(i*.35)*i/60), -4.1-i*1.5, .012+.18*math.sin(i*.27)*i/60) for i in range(60)], .13, v, c, 5, lambda t: .3+2.6*t)

def cockpit(ck, pl, lt):
    e = E; M = S.mat; blk = M('Panel black', (.022, .023, .025), .82, bump=(70, .15, .002), **{'Specular IOR Level': .25}); gry = M('Cockpit grey', (.115, .125, .130), .55, bump=(80, .12, .002)); knob = M('Knob', (.012, .012, .012), .35); lab = M('Switch', (.55, .55, .52), .4); amb = M('Caution amber', (0, 0, 0), .5, emis=((1., .5, .1), 1.6)); grn = M('Caution green', (0, 0, 0), .5, emis=((.2, 1., .45), 1.2)); rim = M('Bezel rim', (.17, .175, .18), .4, .5)
    sh = [[(q*w, y, z-.05*abs(q)**2.6) for q in np.linspace(-1, 1, 25)]+[(q*w, y, z-.045-.05*abs(q)**2.6) for q in np.linspace(1, -1, 25)] for y, z, w in ((3.00, .645, .325), (3.10, .672, .345), (3.35, .665, .325), (3.62, .615, .275), (3.84, .545, .20))]; S.loft('Glareshield', sh, blk, ck, sharp=35)
    t12 = math.radians(-14); S.box('Main panel', (0, 3.075, .42), (.72, .05, .46), gry, ck, (t12, 0, 0), .01)
    def screen(im, x, z, s, dy=0., key=True, st=1.2):
        y = 3.035+dy; S.box('Bezel', (x, y+.004, z), (s*1.30, .035, s*1.30), blk, ck, (t12, 0, 0), .006); S.quad('Display '+im, (x, y-.0165, z), s, s, S.mat_image('Display '+im, TX+im+'.png', st, False), ck, -t12)
        if key:
            for i in range(5):
                q = (i-2)*s*.2
                for sg in (-1, 1): S.box('Key', (x+sg*s*.585, y-.016+q*.22, z+q), (.011, .010, .013), rim, ck, (t12, 0, 0)); S.box('Key', (x+q, y-.016+sg*s*.585*.22, z+sg*s*.585), (.013, .010, .011), rim, ck, (t12, 0, 0))
    screen('mfd_nav', -.232, .475, .128); screen('mfd_eng', .232, .475, .128)
    S.box('Centre pedestal', (0, 3.03, .33), (.215, .09, .50), blk, ck, (t12, 0, 0), .012); screen('mfd_adi', 0, .455, .098, -.045, False); screen('mfd_hsi', 0, .325, .098, -.072, False)
    for i in range(6): a = [(-.30+.068*(i % 3), .325-.075*(i//3)), (.165+.068*(i % 3), .325-.075*(i//3))]; [S.loft('Gauge', [S.sup(3.0+d, r, r, r, z, 2., x, 20) for d, r in ((.03, .030), (-.004, .030), (-.006, .026))], rim, ck, sharp=30) or S.box('Needle', (x, 2.992, z), (.004, .003, .034), lab, ck, (0, .7*i, 0)) for x, z in a]
    S.box('Up-front control', (0, 2.985, .600), (.150, .06, .10), blk, ck, (math.radians(-30), 0, 0), .008)
    for i in range(12): S.box('Keypad', (-.054+.036*(i % 4), 2.945-.0105*(1-i//4)*-1, .624-.026*(i//4)), (.024, .012, .017), rim if i % 5 else grn, ck, (math.radians(-30), 0, 0), .002)
    for i in range(5):
        for sg in (-1, 1): S.box('Warning light', (sg*(.115+.036*i), 2.993, .628-.05*((.115+.036*i)/.325)**2.6), (.028, .008, .014), amb if (i*sg) in (2, -3) else knob, ck, None, .002)
    # head-up display
    S.box('HUD body', (0, 3.22, .665), (.150, .30, .07), blk, ck, None, .015); g2 = clear('HUD glass', (.90, .97, .91), .02, .20); S.quad('HUD combiner', (0, 3.235, .795), .215, .205, g2, ck, math.radians(-16)); S.quad('HUD symbols', (0, 3.232, .800), .178, .178, S.mat_image('HUD symbols', TX+'hud.png', 2.0, True), ck, 0)
    for sg in (-1, 1): S.box('HUD arm', (sg*.112, 3.24, .775), (.008, .022, .22), blk, ck, (math.radians(16), 0, 0))
    S.tube('HUD rim', [(-.108, 3.262, .893), (.108, 3.262, .893)], .0035, blk, ck, 2)
    for sg in (-1, 1):
        S.box('Side console', (sg*.300, 2.42, .22), (.170, 1.15, .20), gry, ck, None, .01); S.box('Cockpit wall', (sg*.405, 2.55, .22), (.035, 2.3, .56), blk, ck, None, .01)
        for i in range(33): S.box('Switch', (sg*(.245+.040*(i % 4)), 2.94-.105*(i//4)-.02*(i % 2), .333), (.013, .013, .022), lab if i % 5 == 0 else (rim if i % 7 == 0 else knob), ck)
        for i in range(7): S.loft('Rotary knob', [[(sg*.30+r*math.cos(a), 2.86-.14*i+r*math.sin(a), z) for a in np.linspace(0, 2*math.pi, 16, endpoint=False)] for z, r in ((.318, .017), (.340, .015), (.345, .011))], knob, ck, sharp=30)
    S.box('Cockpit floor', (0, 2.7, -.06), (.8, 2.2, .04), blk, ck); S.box('Rear bulkhead', (0, 1.93, .30), (.80, .05, .74), blk, ck); S.box('Avionics shelf', (0, 1.60, .60), (.52, .62, .12), blk, ck, None, .03)
    for i in range(4): S.box('Avionics box', (-.15+.10*i, 1.66, .69), (.08, .28, .07), gry if i % 2 else blk, ck, None, .01)
    # seat, reclined 30 degrees
    rec = math.radians(30); S.box('Headrest', e+Vector((0, -.235, -.03)), (.23, .09, .24), blk, pl, (rec*.4, 0, 0), .03); S.box('Seat back', e+Vector((0, -.17, -.42)), (.40, .11, .66), gry, pl, (rec*.7, 0, 0), .03); S.box('Seat pan', (0, 2.62, .06), (.40, .50, .10), blk, pl, (.16, 0, 0), .03)
    for sg in (-1, 1): S.box('Seat rail', e+Vector((sg*.150, -.275, -.02)), (.035, .07, .44), M('Rail metal', (.30, .30, .30), .35, .8) if sg < 0 else bpy.data.materials['Rail metal'], pl, (rec*.4, 0, 0), .008)
    # pilot
    suit = M('Flight suit', (.072, .080, .046), .88, bump=(70, .30, .003)); shell = S.mat_shell(); rub = M('Mask rubber', (.022, .023, .024), .5); strap = M('Strap', (.16, .15, .11), .8); glove = M('Glove', (.10, .105, .085), .75, bump=(120, .4, .003)); vest = M('Survival vest', (.050, .055, .036), .9, bump=(80, .35, .003))
    vis = M('Visor', (.030, .020, .010), .025, .0, **{'Coat Weight': 1., 'Coat Roughness': .0, 'Specular IOR Level': 1., 'IOR': 2.2}); h = e+Vector((0, -.03, .02)); EL = S.ellipsoid
    EL('Helmet', h, (.132, .158, .150), shell, pl, 96, lambda x, y, z: not (y > .55 and z < .28 and abs(x) < .72)); EL('Visor', h+Vector((0, .006, 0)), (.138, .164, .150), vis, pl, 300, lambda x, y, z: y > .28 and -.30 < z < .50+.10*(1-abs(x))); EL('Visor cover', h+Vector((0, .004, .004)), (.142, .166, .156), shell, pl, 300, lambda x, y, z: y > .05 and z > .46 and abs(x) < .80)
    for sg in (-1, 1): EL('Ear cup', h+Vector((sg*.118, -.01, -.045)), (.030, .055, .062), shell, pl, 28); S.tube('Mask strap', [h+Vector((sg*.070, .115, -.075)), h+Vector((sg*.112, .045, -.055))], .009, strap, pl); S.box('Mask buckle', h+Vector((sg*.108, .055, -.057)), (.012, .03, .02), rim, pl, None, .003)
    S.loft('Oxygen mask', [[(h.x+a*w, h.y+y+b*d*.25, h.z-.085+b*d) for a, b in [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2*math.pi, 28, endpoint=False)]] for y, w, d in ((.085, .078, .066), (.130, .066, .060), (.165, .046, .046), (.182, .030, .032))], rub, pl, sharp=50); EL('Mask valve', h+Vector((0, .183, -.095)), (.022, .012, .022), M('Valve', (.20, .20, .19), .35, .6), pl, 24)
    hose = [Vector((.10*t, .165-.05*t*t, -.115-.30*t+.05*math.sin(t*3))) for t in np.linspace(0, 1, 60)]; S.tube('Hose', [h+q for q in hose], .017, rub, pl, 5, lambda t: 1+.10*math.sin(t*190))
    EL('Neck', h+Vector((0, -.02, -.17)), (.075, .08, .10), suit, pl, 28); EL('Torso', h+Vector((0, .0, -.44)), (.205, .150, .29), suit, pl, 40); EL('Survival vest', h+Vector((0, .018, -.42)), (.190, .150, .22), vest, pl, 40)
    for sg in (-1, 1):
        EL('Shoulder', h+Vector((sg*.175, -.03, -.265)), (.090, .092, .082), suit, pl, 28); S.tube('Harness', [h+Vector(q) for q in ((sg*.080, -.10, -.18), (sg*.092, .06, -.235), (sg*.086, .155, -.38), (sg*.05, .165, -.54))], .017, strap, pl)
        hand = Vector((sg*.300, 2.78, .415)); S.tube('Arm', [h+Vector((sg*.195, -.02, -.28)), h+Vector((sg*.285, .10, -.44)), hand+Vector((0, -.07, 0))], .050, suit, pl, 6); EL('Hand', hand, (.040, .060, .034), glove, pl, 24)
        for q in range(4): S.tube('Finger', [hand+Vector((-.027+.018*q, .032, .012)), hand+Vector((-.027+.018*q, .072, .002)), hand+Vector((-.027+.018*q, .070, -.028))], .0102, glove, pl, 4)
        S.box('Side stick' if sg > 0 else 'Throttle', hand+Vector((0, .052, -.03)), (.05, .04, .12), knob, ck, (.2, 0, 0), .015); S.tube('Thigh', [(sg*.10, 2.42, .14), (sg*.135, 2.78, .235), (sg*.13, 2.92, .20)], .078, suit, pl, 6); S.tube('Shin', [(sg*.13, 2.92, .20), (sg*.11, 3.25, -.02)], .055, suit, pl, 6)
        S.box('Kneeboard' if sg > 0 else 'Map pocket', (sg*.13, 2.76, .318), (.12, .18, .012), lab if sg > 0 else vest, pl, (.16, 0, 0), .004)
    for nm, p, w, sz, cl in (('Cockpit fill', E+Vector((-.22, .50, .40)), 2.4, .45, (1., .90, .78)), ('Cockpit sky', E+Vector((.30, -.35, .42)), 1.6, .4, (.70, .83, 1.))):
        L = bpy.data.lights.new(nm, 'AREA'); L.energy = w; L.size = sz; L.color = cl; o = S.link(bpy.data.objects.new(nm, L), lt); o.location = p; o.rotation_euler = (p-(E+Vector((0, .15, -.15)))).to_track_quat('Z', 'Y').to_euler(); o.visible_glossy = False
