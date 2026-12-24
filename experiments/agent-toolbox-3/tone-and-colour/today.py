"""Today's Develop re-computed in numpy: place, global tone, Adaptive, highlight shoulder, gamut knee and grey blend, display contrast.
The first half is the port of lane qf-plates (dev.py), checked there against the product's export; `sdr` follows image.rs
display_linear and display_finish and gamut.rs. Not a new tool: it draws the "today" side of every pair.
"""
import json

import numpy as np
from scipy import ndimage as nd

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def hexf(s):
    return np.frombuffer(bytes.fromhex(s[7:]), '>f4').astype(np.float32)


def lum(v):
    return v @ LUMA


def place(v, b):
    n = np.maximum(lum(v), 0.0722 * v.max(-1))
    s = 1 / (b['white'] - b['black'])
    y = (n - b['black']) * s
    soft = 0.5 * (y + np.sqrt(y * y + 0.004 ** 2))
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.where(n > 0, np.minimum(soft / n, s), 0) * b['exposure_gain']
    return v * g[..., None].astype(np.float32)


def tone(v, a):
    if all(x == 0 for x in a.values()):
        return v
    v = v * np.float32(2.0 ** a['exposure'])
    assert a['temperature'] == 0 and a['tint'] == 0
    y = np.maximum(lum(v), 0)
    t = y / (y + 0.18)
    stops = (a['shadows'] * (1 - t) ** 2 + a['highlights'] * t ** 2 + a['blacks'] * (1 - t) ** 6
             + a['whites'] * t ** 6) * 0.02
    c = 2 ** (a['contrast'] * 0.005)
    with np.errstate(divide='ignore', invalid='ignore'):
        sc = np.where(y > 1e-12, 0.18 * (y / 0.18) ** c * 2 ** stops / y, 1)
    v = v * sc[..., None].astype(np.float32)
    y = lum(v)
    mx, mn = v.max(-1), v.min(-1)
    with np.errstate(divide='ignore', invalid='ignore'):
        ch = np.where(mx > 1e-8, (mx - mn) / mx, 0)
    sat = max(1 + a['saturation'] * 0.01, 0) * np.maximum(1 + a['vibrance'] * 0.01 * np.clip(1 - ch, 0, 1), 0)
    return y[..., None] + (v - y[..., None]) * sat[..., None]


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def spatial(v, u, w, f):
    """u, w: normalised photograph coordinates of each sample."""
    tl, cg = f['_t'], f['_c']
    y = lum(v)
    mx = np.maximum(v.max(-1), 0)
    (x0, y0), (x1, y1) = f['bounds']
    gx = np.clip((u - x0) / (x1 - x0) * (f['width'] - 1), 0, f['width'] - 1)
    gy = np.clip((w - y0) / (y1 - y0) * (f['height'] - 1), 0, f['height'] - 1)
    gz = np.clip((np.log2(np.maximum(y, 1e-12)) - f['log_min']) / (f['log_max'] - f['log_min'])
                 * (f['levels'] - 1), 0, f['levels'] - 1)
    c = [gy.ravel(), gx.ravel(), gz.ravel()]
    ev = nd.map_coordinates(tl, c, order=1, mode='nearest').reshape(y.shape) + f['centering_ev']
    color = nd.map_coordinates(cg, c, order=1, mode='nearest').reshape(y.shape)
    floor = smooth((y - 0.002) / 0.025)
    dc = f['delivery_ceiling']
    head = np.where(ev > 0, smooth((dc - mx) / (dc * 0.45)), 1)
    g = 2 ** (ev * f['amount'] * floor * head)
    g = np.where(mx <= dc, np.minimum(g, dc / np.maximum(mx, 1e-12)), np.minimum(g, 1))
    g = np.where(y > 0, g, 1)
    t = v * g[..., None]
    ny = y * g
    m2, mi = np.maximum(t.max(-1), 0), np.maximum(t.min(-1), 0)
    s = (m2 - mi) / np.maximum(m2, 1e-12)
    inc = (color - 1) * f['amount'] * floor * np.maximum(1 - s, 0)
    ceil = np.maximum(dc, m2)
    for k in range(3):
        d = t[..., k] - ny
        with np.errstate(divide='ignore', invalid='ignore'):
            inc = np.where(d > 0, np.minimum(inc, np.maximum((ceil - t[..., k]) / d, 0)), inc)
            inc = np.where(d < 0, np.minimum(inc, np.maximum(-t[..., k] / d, 0)), inc)
    inc = np.where(y > 0, inc, 0)
    return t + (t - ny[..., None]) * inc[..., None]


def style(v, contrast):
    p = np.maximum(v, 0)
    x = np.where(p <= 0.0031308, p * 12.92, 1.055 * p ** (1 / 2.4) - 0.055)
    s = np.where(x <= 1, x + (x * x * (3 - 2 * x) - x) * contrast, 1 + (x - 1) * max(1 - contrast, 0.01))
    o = np.where(s <= 0.04045, s / 12.92, (np.maximum(s, 0) + 0.055) / 1.055)
    o = np.where(s <= 0.04045, o, np.maximum(o, 0) ** 2.4)
    return np.where(v < 0, v, o)


def prepare(rec):
    fs = []
    for f in rec['spatial']:
        f = dict(f)
        sh = (f['height'], f['width'], f['levels'])
        f['_t'], f['_c'] = hexf(f['tone_ev']).reshape(sh), hexf(f['color_gain']).reshape(sh)
        fs.append(f)
    return fs


def develop(v, u, w, rec, b, fields=None, adj=None):
    """Linear BT.709, 1 = reference white, before the export's peak and gamut step. v is keyed already."""
    fields = fields or prepare(rec)
    v = place(v, b)
    v = tone(v, adj or rec['global'])
    for f in fields:
        v = spatial(v, u, w, f)
    return style(v, b['contrast'])


def enc(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055).astype(np.float32)


def dec(x):
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4).astype(np.float32)


def knee_limit(v, b):
    """GamutKnee::for_picture on placed samples, sRGB."""
    p = place(v.reshape(-1, 3), b)
    p = p[lum(p) >= 1 / 512]
    if len(p) < 100:
        return 1.
    m = p.max(1)
    return float(np.percentile((m - p.min(1)) / m, 99.9))


def knee(v, limit):
    if limit <= 1:
        return v
    limit, t, q = min(limit, 4.), .8, 1.2
    sc = (limit - t) / (((1 - t) / (limit - t)) ** -q - 1) ** (1 / q)
    m = v.max(-1)
    d = (m - v.min(-1)) / np.maximum(m, 1e-12)
    x = np.maximum(d - t, 0) / sc
    r = np.where((d > t) & (m > 0), (t + (d - t) / (1 + x ** q) ** (1 / q)) / np.maximum(d, 1e-12), 1)
    return m[..., None] - (m[..., None] - v) * r[..., None]


def gamut_map(v):
    y = lum(v)
    y = np.clip(np.where(v.min(-1) < 0, np.maximum(y, .0722 * v.max(-1)), y), 0, 1)[..., None]
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.where((v < 0) & (y - v > 1e-6), -v / (y - v), np.where((v > 1) & (v - y > 1e-6), (v - 1) / (v - y), 0)).max(-1)
    return np.clip(v + (y - v) * np.clip(t, 0, 1)[..., None], 0, 1)


def sdr(v, u, w, rec, b, limit=None):
    """The SDR picture, sRGB coded 0..1. v: linear master samples, keyed already; u, w: their places in the photograph, 0..1."""
    limit = knee_limit(v, b) if limit is None else limit
    o = tone(place(v, b), rec['global'])
    for f in prepare(rec):
        o = spatial(o, u, w, f)
    if b.get('shoulder'):
        k = b['shoulder']
        m = o.max(-1)
        r = np.where(m > k, (k + (1 - k) * (1 - np.exp(-(m - k) / (1 - k)))) / np.maximum(m, 1e-12), 1)
        o = o * r[..., None]
    x = enc(gamut_map(knee(o, limit)))
    return x + (x * x * (3 - 2 * x) - x) * b['contrast']


def recipe(path):
    r = json.loads(open(path).read())
    return r.get('recipe', r)


def grid(h, w):
    return np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
