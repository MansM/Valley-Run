"""Everything in the cockpit that is lit up or printed on moving tape, redrawn from the flight for every frame.
hud(st)  -> grey picture of the head-up symbols, angles seen from the pilot's eye (HA wide, HC up/down centre), boresight at 0
panel(st) -> one sheet with both displays, data display, tapes, compass and counters (PLAN)
st: M (3x3 aircraft -> world), kt, mach, msl (ft), agl (ft), g, gmax, alpha, vz (m/s), t (s of film), step (s, digits refresh at 8 Hz), dist (m to the bridge), tgt (vector eye -> bridge gap in the aircraft frame), x, y, psi, fuel, flow, brg (deg, to the bridge), cas (kt; read from step if it is there)"""
import math, os, numpy as np
try: from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError: pass                         # only needed to draw the pictures, not to use them
SIZE = 2048; HA, HC = .38, -.055
PLAN = {'MFD left': (0, 0, 900, 900), 'MFD right': (900, 0, 900, 900), 'ded': (0, 904, 1344, 388), 'aoa': (1350, 904, 260, 600), 'vvi': (1614, 904, 260, 600), 'flow': (0, 1296, 344, 114), 'drum': (348, 1296, 210, 90), 'mach': (562, 1296, 170, 70), 'miles': (736, 1296, 176, 68), 'course': (916, 1296, 176, 68), 'total': (1096, 1296, 250, 77), 'compass': (0, 1414, 600, 240)}
G = (92, 255, 128); CY = (70, 214, 240); WH = (236, 240, 236); AM = (255, 186, 50); DW = (226, 230, 222); BK = (3, 3, 3)
_F = {}
def font(p, px):
    k = (p, int(px)); 
    if k not in _F: import ck_lib; _F[k] = ck_lib.font(p, int(px))
    return _F[k]
def fonts():
    import ck_lib as c; return c.FM, c.FMB, c.FS
hdg = lambda M: math.degrees(math.atan2(M[0][1], M[1][1])) % 360                       # nose heading, clockwise from north (+Y)
def euler(M):
    """bank (+ right wing down) and pitch of the aircraft"""
    M = np.asarray(M); return math.degrees(math.atan2(-M[2][0], M[2][2])), math.degrees(math.asin(max(-1, min(1, M[2][1]))))
# ---- head-up display. Numbers are milliradians, measured on real F-16C HUD tapes and checked with the manual text (NOTES.md). Symbol sizes are the real ones.
# Real spacing: the pointer line of the scales (E0) is .105 below the gun cross, the scales stand .110 out, the bank arc has a radius of .070. The rebuilt glass (+.135 to -.231, half width .17-.19) shows all of it.
E0, SX, ARC = -.105, .110, 1.0; LIM = (0, -.060, .150)      # LIM: circle (x, z, radius) in which the marker and the diamond stay visible
TIDY = True                                                                              # climb bars stay out of the corner texts. The real HUD lets them run through (only the three readout boxes are kept clear); False does the same
GL = {'0': '10 30 41 45 36 16 05 01 10', '1': '15 26 20,10 30', '2': '05 16 36 45 44 00 40', '3': '05 16 36 45 44 33 13,33 42 41 30 10 01', '4': '30 36 02 42', '5': '46 06 03 33 42 41 30 10 01', '6': '36 26 03 01 10 30 41 42 33 03', '7': '06 46 45 10', '8': '13 04 05 16 36 45 44 33 13 02 01 10 30 41 42 33', '9': '10 20 43 45 36 16 05 04 13 43',
      'A': '00 04 26 44 40,02 42', 'B': '03 33 42 41 30 00 06 36 45 44 33', 'C': '45 36 16 05 01 10 30 41', 'E': '46 06 00 40,03 33', 'F': '46 06 00,03 33', 'G': '45 36 16 05 01 10 30 41 43 23', 'I': '16 36,26 20,10 30', 'L': '06 00 40', 'M': '00 06 23 46 40', 'N': '00 06 40 46', 'P': '00 06 36 45 44 33 03', 'R': '00 06 36 45 44 33 03,23 40', 'S': '45 36 16 05 04 13 33 42 41 30 10 01', 'T': '06 46,26 20', 'U': '06 01 10 30 41 46', 'V': '06 20 46', 'X': '00 46,06 40',
      '-': '03 43', '>': '15 33 11', '.': '00 00', ',': '', ':': '01 01,04 04', ' ': ''}                    # one-line letters on a grid 4 wide, 6 high
GL = {c: [[(int(q[0]), int(q[1])) for q in l.split()] for l in g.split(',') if l] for c, g in GL.items()}; GL[','] = [[(.5, .6), (.4, -.4), (-.4, -1.5)]]; CW, CH, CA, CN = .0044, .0070, .0061, .0023     # letter width, height, step, step of a point or comma
def _wide(t): return sum(CN if c in '.,:' else CA for c in t)-(CA-CW)
def hud(st, W=4096, out=1024):
    M = np.asarray(st['M'], float); k = W/HA; im = Image.new('L', (W, W), 0); d = ImageDraw.Draw(im); D = math.radians; lw = .0011*k; g = st['step']; V2 = lambda *a: np.array(a, float)
    q = lambda p: (W/2+p[0]*k, W/2-(p[1]-HC)*k)
    def ln(pts, w=1.):                                                                   # a stroke with round ends, as the beam writes it
        P = [q(p) for p in pts]; r = lw*w/2; len(P) > 1 and d.line(P, 255, max(1, round(lw*w)), joint='curve'); [d.ellipse((x-r, y-r, x+r, y+r), fill=255) for x, y in (P[0], P[-1])]
    def tx(p, t, an=0., u=(1., 0.)):                                                     # an: 0 = p is the left end, .5 the middle, 1 the right end; u: direction of writing
        u = V2(*u); n = V2(-u[1], u[0]); o = V2(*p)-u*_wide(t)*an
        for c in t:
            for l in GL[c]: ln([o+u*(x*CW/4)+n*(y*CH/6-CH/2) for x, y in l])
            o = o+u*(CN if c in '.,:' else CA)
    def ring(c, r, n=40): ln([V2(c[0]+r*math.cos(a), c[1]+r*math.sin(a)) for a in np.linspace(0, 2*math.pi, n+1)])
    rect = lambda x0, x1, z, h=.0100: [(x0, z-h/2), (x1, z-h/2), (x1, z+h/2), (x0, z+h/2), (x0, z-h/2)]
    v = np.asarray(st['v'], float); v = v/np.linalg.norm(v); f = np.array((v[0], v[1], 0)); f /= np.linalg.norm(f); r = np.array((f[1], -f[0], 0)); zw = np.array((0, 0, 1.))
    def see(w):                                                                          # world direction -> place on the glass, at infinity
        c = M.T@w; return V2(c[0]/c[1], c[2]/c[1]) if c[1] > .2 else None
    at = lambda el, az=0.: see(math.cos(el)*(math.cos(az)*f+math.sin(az)*r)+math.sin(el)*zw); b, _ = euler(M); up = -V2(M[2][0], M[2][2]); up = -up/np.linalg.norm(up); rt = V2(up[1], -up[0])      # up and right of the horizon, on the glass
    # ---- boxes and corner texts first: the lines fixed to the world have to know where they are
    L, R = -SX, SX; spd, alt = f"{st['step'].get('cas', st.get('cas', st['kt'])):.0f}", round(g['msl']/10)*10; hd = (0, E0-.0613)
    sb = [(L-.0069, E0), (L-.0110, E0-.0050), (L-.0350, E0-.0050), (L-.0350, E0+.0050), (L-.0110, E0+.0050), (L-.0069, E0)]; ab = [(R+.0062, E0), (R+.0108, E0-.0050), (R+.0440, E0-.0050), (R+.0440, E0+.0050), (R+.0108, E0+.0050), (R+.0062, E0)]; hb = rect(-.0108, .0108, hd[1])
    agl = max(0, round(g['agl']/10)*10); dz = float((M@np.asarray(st['tgt'], float))[2]); nm, sl, sec = g['dist']/1852, math.hypot(g['dist'], dz)/1852, max(0, g['dist']/(g['kt']*.514444)); c1 = R-.0235; num = lambda x: f'{x:,.0f}'
    texts = [((L+.0070, E0+.0490), f"{g['g']:.1f}", 0), ((L+.0225, E0-.0581), f"{g['mach']:.2f}", 1), ((L-.0124, E0-.0684), f"{g['gmax']:.1f}", 0), ((L-.0124, E0-.0787), 'NAV', 0),
             ((c1, E0-.0570), 'R', 0), ((R+.0122, E0-.0570), num(agl), 1), ((c1, E0-.0802), f'B{sl:05.1f}', 0), ((c1, E0-.0904), f'{int(sec)//60:03d}:{int(sec)%60:02d}', 0), ((c1, E0-.1005), f'{nm:03.0f}>06', 0)]
    if agl >= 150 or int(st['t']*4) % 2 == 0: texts += [((c1, E0-.0702), 'AL', 0), ((R+.0154, E0-.0702), '150', 1)]                 # low-altitude warning height, flashing when we are below it
    zone = [(L+.0045, L+.0235, E0-.0540, E0-.0635), (L-.0150, L+.0060, E0-.0635, E0-.0835), (L+.0045, L+.0225, E0+.0540, E0+.0440), (R-.0260, R+.0175, E0-.0510, E0-.1050)] if TIDY else []; hid = lambda p, m=0.: any(x0-m < p[0] < x1+m and z1-m < p[1] < z0+m for x0, x1, z0, z1 in zone)
    # ---- climb bars every 5 degrees, centred over the marker: solid with corners down above the horizon, dashed and drooping by half the angle below it
    for p in range(-85, 90, 5):
        c = at(D(p)) if p else None
        if c is None or math.hypot(c[0], c[1]-E0) > .30: continue
        hz = up*(-1 if p > 0 else 1); a = D(p)/2 if p < 0 else 0.
        for s in (-1, 1):
            i = c+rt*s*.0148; w = rt*s*math.cos(a)+up*math.sin(a); e = i+w*.0250; t = e+rt*s*.0018+hz*.0052
            if hid(t, .0045) or sum(hid(i+w*j*.0025) for j in range(11)) > 4: continue
            ln([i+hz*.0048, i])
            if p > 0: ln([i, e])
            else: [ln([i+w*j*.00692, i+w*(j*.00692+.0042)]) for j in range(4)]
            tx(t, str(abs(p)), .5, rt)
    for x0, x1, z0, z1 in zone: d.rectangle((*q((x0, z0)), *q((x1, z1))), fill=0)
    # ---- horizon across the whole field; when it has left the 25 degree field a broken line on an 8 degree circle shows where it is (long dashes in a dive, short ones in a climb)
    n = M.T@zw; o = V2(0, E0-.0200); far = -(n[0]*o[0]+n[1]+n[2]*o[1])/math.hypot(n[0], n[2]); hz = at(0.)
    if abs(far) < math.tan(D(12.5)) and hz is not None: [ln([hz+rt*s*.0148, hz+rt*s*.40]) for s in (-1, 1)]
    else: c = o+up*math.copysign(.140, far); x = .0100 if far > 0 else .0015; [ln([c+rt*(j*.0290-x), c+rt*(j*.0290+x)]) for j in range(-9, 10)]
    def keep(p): o, w = V2(*LIM[:2]), p-V2(*LIM[:2]); l = math.hypot(*w); return (p, False) if l <= LIM[2] else (o+w/l*LIM[2], True)
    cross = lambda p, s=.0046: [ln([p-V2(s, s*j), p+V2(s, s*j)]) for j in (-1, 1)]
    # ---- steerpoint diamond on the gap in the bridge; crossed out at the edge when it is out of sight (then it stays behind the readout boxes)
    c = np.asarray(st['tgt'], float); l = math.hypot(c[0], c[2])+1e-9; x = math.tan(min(math.atan2(l, c[1]), 1.4)); w, off = keep(V2(c[0], c[2])/l*x)
    def diamond(s=.0050): ln([w+V2(-s, 0), w+V2(0, s), w+V2(s, 0), w+V2(0, -s), w+V2(-s, 0)]); off and cross(w, .0042)
    off and diamond()
    for p in (sb, ab, hb): d.polygon([q(x) for x in p], fill=0)
    # ---- fixed symbols: gun cross, scales, texts
    [ln([V2(*a)*.0021, V2(*a)*.0067]) for a in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    for s, X, val, tick, fmt in ((-1, L, float(spd), 10, lambda u: f'{u//10:02d}'), (1, R, g['msl'], 100, lambda u: f'{u//1000:02d},{u%1000//100}')):
        for u in range(max(0, math.ceil((val-8*tick)/tick)*tick), int(val+8*tick)+1, tick):
            z = E0+(u-val)/tick*.0050; B = u % (5*tick) == 0; ln([(X, z), (X+s*(.0055 if B else .0041), z)]); B and abs(z-E0) > .0110 and tx((X+s*.0072, z), fmt(u), (1-s)/2)
        ln([(X-s*.0020, E0), (X-s*.0120, E0)])
    ln(sb); tx((L-.0118, E0), spd, 1); tx((L+.0070, E0+.0056), 'C', .5); ln(ab); tx((R+.0402, E0), num(alt), 1); ln(rect(R-.0176, R+.0147, E0-.0570)); [tx(p, t, an) for p, t, an in texts]
    # ---- heading, 4 mr to a degree, under the scales with the gear up
    h = hdg(M); ln([(0, E0-.0378), (0, E0-.0464)]); ln(hb); tx(hd, f"{round(g.get('hdg', h))%360:03d}", .5)
    for u in range(math.ceil((h-11.5)/5)*5, math.floor(h+11.5)+1, 5): x = (u-h)*.0040; B = u % 10 == 0; ln([(x, E0-.0483), (x, E0-(.0529 if B else .0511))]); B and abs(x) > .0168 and tx((x, E0-.0594), f'{u%360//10:02d}', .5)
    # ---- bank: marks at 0, 10, 20, 30, 45 degrees fixed to the jet; the caret hangs straight down and stops just past 45 with its outer side missing
    o = V2(0, E0-.0475); ray = lambda a: V2(math.sin(D(a)), -math.cos(D(a)))
    for a in (-45, -30, -20, -10, 0, 10, 20, 30, 45): ln([o+ray(a)*ARC*.0660, o+ray(a)*ARC*(.0700 if abs(a) in (10, 20) else .0725)])
    a = max(-47.6, min(47.6, b)); y = ray(a); x = V2(-y[1], y[0])*(1 if a >= 0 else -1); t = o+y*(ARC*.0725+.0008); c0, c1 = t+y*.0066-x*.0040, t+y*.0066+x*.0040; ln([t, c0, c1]+([] if abs(b) > 45 else [t]))      # x: away from the middle
    # ---- where the jet is really going: marker, and beside it the cue that shows the way to the steerpoint
    a = M.T@v; tr = V2(a[0], a[2])/max(a[1], .05); m, _ = keep(tr); ring(m, .0050); [ln([m+V2(*x)*.0050, m+V2(*x)*y]) for x, y in (((1, 0), .0150), ((-1, 0), .0150), ((0, 1), .0100))]; math.hypot(tr[0], tr[1]-E0) > math.tan(D(12.5)) and cross(m)
    e = (st['brg']-math.degrees(math.atan2(v[0], v[1]))+180) % 360-180; x = abs(D(e)); x = x if x < .024 else .024+.010*(1-math.exp((.024-x)/.03)); t = m+rt*math.copysign(x, e); y = up*math.cos(D(e))+rt*math.sin(D(e)); ring(t, .0030, 24); ln([t+y*.0030, t+y*.0150])
    off or diamond()
    im = im.reduce(W//out); w = out//4; glow = im.reduce(4).filter(ImageFilter.GaussianBlur(1.6*out/1024)).resize((out, out), Image.BICUBIC); A = np.asarray(im, np.float32); return Image.fromarray(np.clip(A*1.04+np.asarray(glow, np.float32)*.22, 0, 255).astype('uint8'))
# ------------------------------------------------------------------ panel sheet
_M = {}
def big_map(path=None):
    """shaded map of the valley, drawn once: 8 m per dot"""
    p = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex', 'valley_map.png')
    if 'im' in _M: return _M['im']
    if not os.path.exists(p):
        import terrain3 as T; x, y = np.arange(-5200, 5200, 8.), np.arange(9500, -10500, -8.); out = []
        for i in range(0, len(y), 125):
            X, Y = np.meshgrid(x, y[i:i+125]); o, s = T.locate(X, Y); H = T.height(X, Y, (o, s)).astype('f'); out.append((H, (np.abs(o-T.centre(s)) < 34)))
        H = np.vstack([a for a, _ in out]); riv = np.vstack([b for _, b in out]); gy, gx = np.gradient(H, 8.); sh = np.clip(.62+(gx*.75-gy*.65)*-.62, .22, 1.25); q = np.clip((H-H.min())/(np.percentile(H, 98)-H.min()), 0, 1)[..., None]
        c = np.where(q < .25, np.array([.13, .24, .11])+q*4*np.array([.10, .06, .02]), np.where(q < .6, np.array([.23, .30, .13])+(q-.25)/.35*np.array([.16, .03, .03]), np.array([.39, .33, .16])+(q-.6)/.4*np.array([.10, .12, .16])))*sh[..., None]
        lv = np.floor(H/60.); c[(lv != np.roll(lv, 1, 0)) | (lv != np.roll(lv, 1, 1))] *= .74; c[riv] = (.06, .26, .46); Image.fromarray((np.clip(c, 0, 1)*205).astype('uint8')).save(p)
    _M['im'] = Image.open(p).convert('RGB'); _M['im'].load(); return _M['im']
def _osb(d, W, top=(), bot=(), left=(), right=(), sz=30, col=WH):
    s = W/1024; f = font(fonts()[1], sz*s)
    for i in range(5):
        x = (172+i*170)*s
        for r, y in ((top, 34), (bot, 990)):
            if i < len(r) and r[i]:
                t = r[i]; inv = t[0] == '*'; t = t.lstrip('*'); a = f.getlength(t)/2+8*s
                if inv: d.rectangle((x-a, (y-19)*s, x+a, (y+19)*s), fill=col)
                d.text((x, y*s), t, (0, 0, 0) if inv else col, f, 'mm')
        for r, x, an in ((left, 14, 'lm'), (right, 1010, 'rm')):
            if i < len(r) and r[i]: d.text((x*s, (172+i*170)*s), r[i], col, f, an)
def panel(st, route=None):
    FM, FMB, FS = fonts(); S = Image.new('RGB', (SIZE, SIZE), BK); g = st['step']; h = hdg(st['M']); tm = int(st['t'])
    # ---- left display: moving map, heading up
    W = 900; mp = big_map(); px = 7200/W; psi = math.radians(h); r = lambda a, b: (a*math.cos(psi)+b*math.sin(psi), -a*math.sin(psi)+b*math.cos(psi))      # display right, up (m) -> world east, north
    def mapxy(u, v): a, b = r((u-W/2)*px, (W/2-v)*px+1500); return ((st['x']+a+5200)/8., (9500-st['y']-b)/8.)
    p0, px_, py_ = mapxy(0, 0), mapxy(1, 0), mapxy(0, 1); im = mp.transform((W, W), Image.AFFINE, (px_[0]-p0[0], py_[0]-p0[0], p0[0], px_[1]-p0[1], py_[1]-p0[1], p0[1]), Image.BILINEAR); d = ImageDraw.Draw(im)
    def scr(x, y): a, b = x-st['x'], y-st['y']; return (W/2+(a*math.cos(psi)-b*math.sin(psi))/px, W/2-((a*math.sin(psi)+b*math.cos(psi))-1500)/px)
    cx, cy = W/2, W/2+1500/px
    for R in (1500, 3000): q = R/px; d.ellipse((cx-q, cy-q, cx+q, cy+q), outline=(190, 235, 235), width=3)
    for a in range(0, 360, 90): e = math.radians(a-h); d.line([(cx+1500/px*math.sin(e), cy-1500/px*math.cos(e)), (cx+1720/px*math.sin(e), cy-1720/px*math.cos(e))], (190, 235, 235), 4); a == 0 and d.text((cx+1880/px*math.sin(e), cy-1880/px*math.cos(e)), 'N', (190, 235, 235), font(FMB, 26), 'mm')
    if route is not None: P = [scr(*q) for q in route]; d.line(P, (0, 0, 0), 9); d.line(P, WH, 4, joint='curve')
    c = scr(*st['bridge']); d.rectangle((c[0]-11, c[1]-11, c[0]+11, c[1]+11), (0, 0, 0), AM, 4); d.text((c[0]+26, c[1]), '6', WH, font(FMB, 26), 'mm')
    for s in (-1, 1): d.line([(cx, cy), (cx+s*W*.52, cy-W*.60)], CY, 3)
    d.line([(cx, cy-32), (cx, cy+28)], CY, 6); d.line([(cx-28, cy-4), (cx+28, cy-4)], CY, 6); d.line([(cx-13, cy+24), (cx+13, cy+24)], CY, 5)
    for b in ((0, 0, W, 34), (0, W-34, W, W), (0, 122, 56, 186), (W-66, 282, W, 466)): d.rectangle(b, (4, 8, 9))
    _osb(d, W, ('DEP', 'DCPL', 'NORM', 'MAP', 'CNTL'), ('SWAP', '*HSD', 'SMS', 'TGP', 'DCLT'), ('5',), ('', 'FZ', 'STP', '6', '')); f = font(FMB, 28); d.text((78, 748), f"{round(g['hdg'])%360:03d}", CY, f, 'mm'); d.text((78, 720), f"{g['kt']:.0f}", CY, f, 'mm'); S.paste(im, (0, 0))
    # ---- right display: stores page with live Mach and g
    if 'sms' not in _M: _M['sms'] = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex', 'mfd_stores.png')).convert('RGB').resize((W, W), Image.LANCZOS)
    im = _M['sms'].copy(); d = ImageDraw.Draw(im); d.rectangle((385, 425, 515, 490), (3, 7, 9)); f = font(FMB, 24); d.text((450, 444), 'M '+f"{g['mach']:.2f}"[1:], CY, f, 'mm'); d.text((450, 473), f"{g['g']:.1f} G", CY, f, 'mm'); S.paste(im, (900, 0)); d = ImageDraw.Draw(S)
    def win(n, items):
        x, y, a, b = PLAN[n]; k = b/items[0]; [d.text((x+a/2+u*k, y+b/2-v*k), t, c, font(ft, sz*k*1.36), 'mm') for u, v, t, sz, c, ft in items[1]]
    # ---- data display
    x, y, a, b = PLAN['ded']; f = font(FMB, 71); c = (196, 255, 70); s_ = 14*3600+6*60+18+tm
    for i, t in enumerate((' UHF  292.30  STPT * 6 ', ' VHF    10    %02d:%02d:%02d ' % (s_//3600, s_//60 % 60, s_ % 60), ' M1 3 C  6400  MAN T 75X', '  B%03.0f %05.1f  GS %.0f  ' % (st['brg'] % 360, g['dist']/1852, g['kt']))): d.text((x+24, y+20+i*90), t, c, f)
    q = x+24+f.getlength(' UHF  292.30  STPT ')+22; d.rectangle((q-24, y+20, q+26, y+98), fill=BK); d.polygon([(q, y+26), (q-15, y+54), (q+15, y+54)], c); d.polygon([(q, y+90), (q-15, y+62), (q+15, y+62)], c)
    # ---- counters
    win('flow', (11.4, [(0, 0, f"{round(st['flow']/100)*100:05.0f}", 7.2, DW, FMB)])); win('mach', (7, [(0, 0, f"{g['mach']:.2f}", 4., DW, FM)])); win('miles', (6.8, [(0, 0, f"{g['dist']/1852:05.1f}", 3.9, DW, FMB)])); win('course', (6.8, [(0, 0, f"{round(st['brg'])%360:03d}", 4.4, DW, FMB)])); win('total', (7.7, [(0, 0, f"{round(st['fuel']/100)*100:05.0f}", 5.4, DW, FMB)]))
    x, y, a, b = PLAN['drum']; m = st['msl_i']; T = Image.new('RGB', (a, b), BK); e = ImageDraw.Draw(T); e.rectangle((0, 0, a-1, b-1), outline=(60, 60, 58), width=2)
    for j, u in ((0, m//10000), (1, m//1000 % 10)): X = 32+j*48; (j == 0 and u == 0) and [e.line([(X-24, 6+z), (X+20, 6+z-22)], DW, 5) for z in range(8, 88, 16)] or e.text((X, b/2), str(int(u)), DW, font(FMB, 72), 'mm')
    u = m % 1000/20.; b0 = int(u); [e.text((154, b/2-(j-(u-b0))*42), f'{(b0+j)%50*20:03d}', DW, font(FMB, 44), 'mm') for j in (-1, 0, 1, 2)]; S.paste(T, (x, y))
    # ---- tapes behind their pointers
    x, y, a, b = PLAN['aoa']; T = Image.new('RGB', (a, b), (11, 12, 13)); e = ImageDraw.Draw(T); q = 16.; al = st['alpha']
    for u0, u1, c in ((9., 13., (210, 160, 30)), (12.8, 14.4, (200, 45, 35)), (7.4, 9., (60, 170, 80))): e.rectangle((190, b/2-(u1-al)*q, 260, b/2-(u0-al)*q), fill=c)
    for u in range(-25, 36): Y = b/2-(u-al)*q; e.line([(0, Y), (80 if u % 5 == 0 else 45, Y)], DW, 7 if u % 5 == 0 else 4); u % 5 == 0 and e.text((130, Y), str(u), DW, font(FS, 66), 'mm')
    S.paste(T, (x, y)); x, y, a, b = PLAN['vvi']; T = Image.new('RGB', (a, b), (30, 31, 32)); e = ImageDraw.Draw(T); q = 120.; vv = st['vz']*196.85/1000
    for u in range(-60, 61): Y = b/2-(u/5-vv)*q; e.line([(a, Y), (a-(80 if u % 5 == 0 else 45), Y)], DW, 7 if u % 5 == 0 else 4); u % 5 == 0 and e.text((90, Y), str(abs(u//5)), DW, font(FS, 66), 'mm')
    S.paste(T, (x, y)); x, y, a, b = PLAN['compass']; T = Image.new('RGB', (a, b), (11, 12, 13)); e = ImageDraw.Draw(T); q = 10.
    for u in range(int(h)-40, int(h)+41):
        if u % 5 == 0:
            X = a/2+(u-h)*q; e.line([(X, b), (X, b-(80 if u % 10 == 0 else 50))], DW, 6)
            if u % 30 == 0: v = u % 360; e.text((X, b/2-25), {0: 'N', 90: 'E', 180: 'S', 270: 'W'}.get(v, str(v//10)), DW, font(FS, 78), 'mm')
    S.paste(T, (x, y)); return S
