"""Are the baked textures sharp enough, and not stretched? python game/test/test_textures.py
Pixels per centimetre on every part, along both directions; a part fails if its pixels are drawn out more than 3 : 1 on half of its surface and it is not very sharp anyway"""
import glob, json, os, struct, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
E = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'export', 'f16c')
def faces(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); d = b[28+n:]
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; t = {5126: 'f4', 5125: 'u4', 5123: 'u2'}[a['componentType']]; return np.frombuffer(d, t, a['count']*k, v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, k)
    for q in j['meshes'][0]['primitives']: I = acc(q['indices']).reshape(-1, 3).astype(int); yield j['materials'][q['material']]['name'] if 'material' in q else '', acc(q['attributes']['POSITION'])[I].astype(float), acc(q['attributes']['TEXCOORD_0'])[I].astype(float)
def size(p): b = open(p, 'rb').read(24); return struct.unpack('>I', b[16:20])[0]
def one(a):
    g, name, f, S = a; Q = [(P, T) for m, P, T in faces(f) if m == 'UE_'+g]
    if not Q: return None
    P, T = map(np.concatenate, zip(*Q)); T = T*S; e, h = P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]; u, v = T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; l = np.linalg.norm(e, axis=1); x = e/np.maximum(l, 1e-9)[:, None]; b = (h*x).sum(1); y = np.linalg.norm(h-b[:, None]*x, axis=1); k = (l > 1e-4) & (y > 1e-4)
    if not k.any(): return None
    l, b, y, u, v = l[k], b[k], y[k], u[k], v[k]; c0 = u/l[:, None]; s = np.linalg.svd(np.stack([c0, (v-c0*b[:, None])/y[:, None]], 2), compute_uv=False)/100; w = l*y; med = lambda z: float(np.interp(.5, np.cumsum(w[(o := np.argsort(z))])/w.sum(), z[o])); return g, name, w.sum()/2, med(s[:, 0]), med(s[:, 1]), med(s[:, 0]/np.maximum(s[:, 1], 1e-9))
if __name__ == '__main__':
    J = []
    for d in sorted(glob.glob(os.path.join(E, '*', 'parts.json'))):
        g = os.path.basename(os.path.dirname(d)); t = os.path.join(E, g, g+'_bc.png')
        if os.path.exists(t): J += [(g, k, os.path.join(E, g, v['file']+'.glb'), size(t)) for k, v in json.load(open(d)).items() if isinstance(v, dict) and 'file' in v]
    with ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(one, J) if r]
    bad = [r for r in R if r[5] > 3 and r[4] < 10]
    for g in sorted({r[0] for r in R}): q = [r for r in R if r[0] == g]; a = sum(r[2] for r in q); print(f'{g:9} {len(q):3} parts {a:6.1f} m2   pixels per cm {sum(r[2]*r[3] for r in q)/a:6.1f} x {sum(r[2]*r[4] for r in q)/a:5.1f}   stretched: {len([r for r in q if r in bad])} parts, {100*sum(r[2] for r in q if r in bad)/a:.0f} % of the surface')
    for r in sorted(bad, key=lambda r: -r[2])[:8]: print(f'FAIL  {r[0]} {r[1]}: {r[3]:.1f} x {r[4]:.1f} pixels per cm, drawn out {r[5]:.0f} : 1')
    print('All checks passed.' if not bad else f'{len(bad)} parts have stretched textures'); sys.exit(bool(bad))
