"""Sky panorama and a tiling cloud-deck heightfield for the demo video. Pure numpy."""
import math
import numpy as np

RNG = np.random.default_rng(7)
SUN_EL, SUN_AZ = 30.0, 62.0         # degrees; azimuth from the nose towards the left wing


def sun_dir():
    e, a = math.radians(SUN_EL), math.radians(SUN_AZ)
    return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def periodic_fbm(n, beta, lo=1, hi=1e9, seed=0):
    """Tiling noise with a power-law spectrum, zero mean, unit variance."""
    r = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None, :]) * n
    amp = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** (-beta / 2), 0).astype(np.float32)
    s = np.fft.rfft2(r.standard_normal((n, n)).astype(np.float32)) * amp
    x = np.fft.irfft2(s, (n, n)).astype(np.float32)
    return (x - x.mean()) / x.std()


def domes(n, cells, seed, wx, wy):
    """Tiling field of rounded domes (one per jittered cell), 0..1."""
    r = np.random.default_rng(seed)
    px, py = r.random((2, cells, cells)).astype(np.float32)
    rad = (0.62 + 0.45 * r.random((cells, cells))).astype(np.float32)
    g = (np.arange(n, dtype=np.float32) + 0.5) / n * cells
    out = np.zeros((n, n), np.float32)
    step = 512
    for y0 in range(0, n, step):
        gy = (g[y0:y0 + step, None] + wy[y0:y0 + step] * cells) % cells
        gx = (g[None, :] + wx[y0:y0 + step] * cells) % cells
        iy, ix = np.floor(gy).astype(np.int32), np.floor(gx).astype(np.int32)
        best = np.zeros_like(gx)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                cy, cx = (iy + dy) % cells, (ix + dx) % cells
                d2 = ((ix + dx + px[cy, cx] - gx) ** 2 + (iy + dy + py[cy, cx] - gy) ** 2) / rad[cy, cx] ** 2
                best = np.maximum(best, np.sqrt(np.maximum(1 - d2, 0)) * rad[cy, cx])
        out[y0:y0 + step] = best
    return out


def _blur(x, sigma_px):
    """Periodic Gaussian blur."""
    n = x.shape[0]
    f2 = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.rfftfreq(n)[None, :] ** 2
    return np.fft.irfft2(np.fft.rfft2(x) * np.exp(-2 * (math.pi * sigma_px) ** 2 * f2).astype(np.float32), x.shape).astype(np.float32)


def deck(n=4096, tile=12000.0):
    """Stratocumulus seen from above. Returns (height in metres, linear colour) for one tile."""
    px = tile / n
    wx, wy = (periodic_fbm(n, 3.2, 2, 200, s) * 0.007 for s in (1, 2))
    cover = periodic_fbm(n, 3.1, 2, 24, 3) + 0.34 * periodic_fbm(n, 2.9, 14, 600, 5)
    a = _smooth(-1.25, 0.15, cover)                    # cloud opacity, soft edged
    h = np.zeros((n, n), np.float32)
    for k, (cells, amp, soft) in enumerate(((8, 210, 170.0), (19, 170, 75.0), (44, 74, 30.0), (100, 26, 13.0), (230, 8, 6.0))):
        q = 1.0 / (1 + k)
        h += amp * _blur(domes(n, cells, 10 + k, wx * q, wy * q), soft / px)
    h += 5 * periodic_fbm(n, 3.2, 40, 900, 4)
    h = (h - h.min()) * (0.10 + 0.90 * _blur(a, 110.0 / px))
    # sun visibility by marching the height field towards the sun
    s = sun_dir()
    sx, sy = s[0] / math.hypot(s[0], s[1]), s[1] / math.hypot(s[0], s[1])
    tan = s[2] / math.hypot(s[0], s[1])
    occ = np.full_like(h, -1e9)
    d = 2.0
    while d * px < 700:
        ox, oy = int(round(sx * d)), int(round(sy * d))
        occ = np.maximum(occ, np.roll(h, (-oy, -ox), (0, 1)) - d * px * tan)
        d *= 1.15
    lit = 1 - 0.8 * _smooth(-22, 40, occ - h)
    g = _blur(h, 1.5)
    gx = (np.roll(g, -2, 1) - np.roll(g, 2, 1)) / (4 * px)
    gy = (np.roll(g, -2, 0) - np.roll(g, 2, 0)) / (4 * px)
    slope = -gx * sx - gy * sy                          # positive where the cloud faces the sun
    sun = np.clip(0.46 + 0.80 * slope, 0.03, 1.0) * lit
    hollow = np.clip((g - _blur(h, 110 / px)) / 60, -1, 1)
    sky = 0.60 + 0.30 * hollow
    col = sun[..., None] * np.array([1.30, 1.13, 0.94]) + sky[..., None] * np.array([0.30, 0.39, 0.53])
    sea = np.array([0.020, 0.058, 0.105]) * (0.55 + 0.45 * _smooth(0.0, 0.8, 1 - a))[..., None]
    a = a[..., None]
    return h, (sea * (1 - a) + col * a).astype(np.float32)


HAZE = np.array([0.60, 0.71, 0.84])


def sky(w=2048, h=1024, light=False):
    """Linear equirectangular panorama: columns are azimuth from +X, row 0 is the zenith.

    light=True returns the smooth version used for illumination: no sun glow or
    cirrus, and a stronger bounce from the cloud deck, which keeps noise down."""
    el = (0.5 - (np.arange(h) + 0.5) / h)[:, None] * math.pi
    az = ((np.arange(w) + 0.5) / w)[None, :] * 2 * math.pi              # azimuth from +X, counter-clockwise
    d = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el) * np.ones_like(az)], -1)
    s = sun_dir()
    mu = np.clip(d @ s, -1, 1)
    t = np.clip(np.sin(el), 0, 1)
    zen, mid = np.array([0.070, 0.165, 0.40]), np.array([0.21, 0.38, 0.68])
    k1, k2 = np.exp(-t * 9.0)[..., None], np.exp(-t * 2.6)[..., None]
    c = zen * (1 - k2) + mid * (k2 - k1) + HAZE * k1
    c = np.broadcast_to(c, d.shape).copy()
    c += np.exp((mu - 1) * 9)[..., None] * np.array([0.30, 0.22, 0.13])
    if light:
        c = 0.45 * c + 0.55 * c.mean(-1, keepdims=True) + 0.04
        low = np.array([0.50, 0.52, 0.56])
        return np.where(el[..., None] >= 0, c, low).astype(np.float32)
    c += np.exp((mu - 1) * 260)[..., None] * np.array([1.6, 1.3, 0.95])
    # thin cirrus, stretched along one direction on a high plane
    u, v = d[..., 0] / (d[..., 2] + 0.12), d[..., 1] / (d[..., 2] + 0.12)
    n = 1024
    f = periodic_fbm(n, 2.7, 3, 300, 21)
    ix = ((u * 0.16 + v * 0.05) * n).astype(int) % n
    iy = ((v * 0.55 - u * 0.12) * n).astype(int) % n
    ci = _smooth(0.4, 2.4, f[iy, ix]) * _smooth(0.05, 0.28, t) * 0.34
    c += ci[..., None] * (np.array([0.95, 0.92, 0.88]) - c * 0.6)
    # below the horizon: haze fading to the mean brightness of the cloud deck
    g = np.clip(-np.sin(el), 0, 1)
    low = HAZE * np.exp(-g * 7)[..., None] + np.array([0.46, 0.49, 0.54]) * (1 - np.exp(-g * 7))[..., None]
    return np.where(el[..., None] >= 0, c, np.broadcast_to(low, c.shape)).astype(np.float32)
