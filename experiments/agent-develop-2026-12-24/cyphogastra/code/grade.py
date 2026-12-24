"""One develop, by tiles at full size. Wide fields are found once on the quarter-size copy, fine ones at the pixel itself, so a crop and the
whole are the same picture.

    python grade.py LOOK out.tiff            the whole picture, 16 bit sRGB
    python grade.py LOOK out.png x,y+x,y S   only S px squares about these places

Units: light in DN of the sensor (1.0 in the master = 14,848). `o` is in stops over 1 DN.
"""
import sys, time, importlib
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from scipy.interpolate import PchipInterpolator
from see import enc
from where import D as W
DN = 14848.
LUMA = np.array([.2126, .7152, .0722], np.float32)
cv2.setNumThreads(1)
H0, W0 = 9504, 6336


def disc(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
def g(x, s): return cv2.GaussianBlur(x, (0, 0), s, borderType=cv2.BORDER_REFLECT)
def lum(v): return v @ LUMA


def norm(v):
    """How much light, for any hue: half luminance, half the largest channel, so deep blue counts too."""
    return np.maximum(.5 * lum(v) + .5 * v.max(-1), 0)


def haze(v, h):
    """The room's haze off (3.0, 3.4, 6.0 DN here; the body hides most of it), softly: nothing goes under zero because of it."""
    n = np.maximum(v.max(-1, keepdims=True), 1e-3)
    return v * np.maximum(1 - h * 5.0 / np.maximum(n, h * 5.0), 0)


def guided(I, x, w, r, eps):
    k = (2 * r + 1,) * 2
    box = lambda a: cv2.blur(a, k, borderType=cv2.BORDER_REFLECT)
    n = np.maximum(box(w), 1e-3)
    mi, mx = box(I * w) / n, box(x * w) / n
    a = (box(I * x * w) / n - mi * mx) / (np.maximum(box(I * I * w) / n - mi * mi, 0) + eps)
    b = mx - a * mi
    return box(a * w) / n * I + box(b * w) / n


def wide(p):
    """Quarter-size fields: the mask, the level of each part, the light round each place."""
    q = np.load(W + 'quarter.npy'); m = np.load(W + 'mask4.npy').astype(np.float32)
    n = norm(haze(q, np.float32(p['haze'])))
    l = np.log2(n + p['eps'])
    med = np.stack([cv2.medianBlur(l.astype(np.float32), 5)] , 0)[0]           # specks do not carry the level of the skin
    B = guided(med, med, m, p['part'], p['edge'] ** 2)
    return dict(alpha=np.load(W + 'alpha.npy', mmap_mode='r'), q=q, m=m, l=l, B=np.where(m > 0, B, B), n=n)


def up(f, x, y, w, h):
    X, Y = np.meshgrid((np.arange(x, x + w, dtype=np.float32) + .5) / 4 - .5, (np.arange(y, y + h, dtype=np.float32) + .5) / 4 - .5)
    return cv2.remap(f, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def opened(l, r):
    """l without its small bright things (narrower than 2 r + 1 px); every larger shape keeps its exact edge (opening by reconstruction)."""
    m, k = cv2.erode(l, disc(r)), np.ones((3, 3), np.uint8)
    for _ in range(5 * r): m = np.minimum(cv2.dilate(m, k), l)
    return m


def pixel(c, F, p, x, y):
    """c: DN, with its margin. Nothing here blurs the light: every step works on the pixel against a level whose edges are the picture's
    own, so no halo is drawn. Only the colour of dark places is taken from round about."""
    h, w = c.shape[:2]
    v = haze(c, np.float32(p['haze']))
    n = norm(v)
    a = F['alpha'][y:y + h, x:x + w] / np.float32(255)
    l = np.log2(n + p['eps'])
    B = up(F['B'], x, y, w, h)
    s = opened(l, p['grain'])
    k = ss(B, p['mirror'][0], p['mirror'][1])                                   # 0 skin, 1 mirror
    t, d = l - s, s - B
    if 'shape_up' in p:                                                          # finished C: what the map lifts keeps the size of its shapes and does not gain grain
        a_ = np.clip(up(F['matched'], x, y, w, h) / 1.2, 0, 1); d = d * (1 + np.where(d > 0, p['shape_up'][0], p['shape_up'][1]) * a_); t = t * (1 - p['grain_down'] * a_)
        c0, c1 = p['crest']; d = np.where(d > c0, c0 + (d - c0) * c1, d)          # single facets far over their part keep their colour instead of going pale
    d = np.where(d > 0, d * (p['form'] * (1 - k) + p['relief'] * k), d * (p['deep'] * (1 - k) + p.get('pits', p['relief']) * k))
    if 'quiet' in F: t = t * up(F['quiet'], x, y, w, h); d = d * up(F['calm'], x, y, w, h) if 'calm' in F else d                          # a sinking end takes its points down with its skin
    o = p['T'](B) + d + t * (p['spark'] * (1 - k) + p['relief'] * k)
    void = 1 - ss(g(n, 4), .3, 5)                                                # where nothing but haze was captured nothing is shown
    o = o - p.get('void', 1.) * void
    if 'gain' in F: o = o + up(F['gain'], x, y, w, h)
    sat = np.full(n.shape, p['sat'], np.float32) * (1 - (1 - p['satlow']) * (1 - ss(n, 2, 14)))
    if 'lift_sat' in p: sat = sat * (1 + p['lift_sat'] * a_)
    if 'own' in p: o, sat = p['own'](o, sat, v, n, l, lambda f: up(f, x, y, w, h), F)
    L = p['tone'](o).astype(np.float32)
    # colour: the pixel's own where there is light, its neighbourhood's where there is noise
    r = np.stack([g(v[..., i], p['csoft']) for i in range(3)], -1); own = (n / (n + p['cnoise']))[..., None]
    u = v / np.maximum(n, .5)[..., None] * own + r / np.maximum(norm(r), .5)[..., None] * (1 - own)
    u = u / np.maximum(lum(u), .12)[..., None]
    grey = np.ones_like(u)
    u = grey + (u - grey) * sat[..., None]
    if p.get('hold'):
        # pure colour first. Each hue is purest on a screen at one lightness (blue 32, rose 58, green 88, yellow 97); above it the LEVEL of a part rises
        # slower, and what stands on that level goes down with it in proportion: the relief stays, the metal keeps its colour, single grains still go pale
        c = 1 / np.maximum(g(np.minimum(u.max(-1), 12), 5), 1.); c = np.where(c > .008856, 116 * np.cbrt(c) - 16, 0)
        LB = np.maximum(p['tone'](p['T'](B) + (up(F['gain'], x, y, w, h) if 'gain' in F else 0)), 1.); e = np.maximum(LB - c - p.get('over', 0), 0)
        L = L * (1 - p['hold'] * e * e / (e + 5) / LB)
        e = np.maximum(L - c - p.get('peak', 8), 0); L = L - p.get('hold2', .5) * e * e / (e + 6)
    u = u + (grey - u) * (ss(L, p['white'][0], p['white'][1]) * p['white'][2])[..., None]
    Y = np.where(L > 8, ((L + 16) / 116) ** 3, L / 903.3).astype(np.float32)
    if 'cut' in F: a = a * (1 - F['cut'][y:y + h, x:x + w] / np.float32(255))
    return into(u * Y[..., None], Y) * a[..., None], a

def into(v, Y, knee=.7):
    """Into the screen's colours along the line to grey at the same light: soft from `knee` of the way."""
    y = np.clip(Y, 1e-6, 1)[..., None]
    d = v - y
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.where(d < 0, y / -d, np.where(d > 0, (1 - y) / d, np.inf)).min(-1, keepdims=True)   # share of d that just fits
    q = 1 / np.maximum(t, 1e-6)
    s = np.where(q < knee, q, knee + (1 - knee) * (1 - np.exp(-(q - knee) / (1 - knee)))) / np.maximum(q, 1e-6)
    return np.clip(y + d * s, 0, 1)


def curve(pts):
    x, y = zip(*pts); f = PchipInterpolator(x, y); lo, hi = x[0], x[-1]
    return lambda v: f(np.clip(v, lo, hi))


PAD = 40


def window(M, F, p, x, y, w, h):
    x0, y0, x1, y1 = max(x - PAD, 0), max(y - PAD, 0), min(x + w + PAD, W0), min(y + h + PAD, H0)
    c = np.asarray(M[y0:y1, x0:x1]).astype(np.float32) * (1 if p.get('dn') else DN)
    if 'before' in p: c = p['before'](c, x0, y0)
    o, a = pixel(c, F, p, x0, y0)
    i = np.s_[y - y0:y - y0 + h, x - x0:x - x0 + w]
    return o[i], a[i]


def run(p, places=None, size=400, out=None):
    M = np.load(W + p.get('source', 'up.npy'), mmap_mode='r')
    F = wide(p)
    if p.get('source', '').startswith('clean'): F['cut'] = np.load(W + p['source'].replace('clean', 'cut'), mmap_mode='r')
    if 'fields' in p: p['fields'](F)
    if places:
        return [enc(window(M, F, p, min(max(x - size // 2, 0), W0 - size), min(max(y - size // 2, 0), H0 - size), size, size)[0]) for x, y in places]
    O = np.empty((H0, W0, 3), np.uint16); A = np.empty((H0, W0), np.uint8)

    def job(t):
        y, x = t; h, w = min(528, H0 - y), min(1056, W0 - x)
        o, a = window(M, F, p, x, y, w, h)
        O[y:y + h, x:x + w] = (enc(o) * 65535 + .5).astype(np.uint16); A[y:y + h, x:x + w] = (a * 255 + .5).astype(np.uint8)
    with ThreadPoolExecutor(4) as e: list(e.map(job, [(y, x) for y in range(0, H0, 528) for x in range(0, W0, 1056)]))
    return O, A


if __name__ == '__main__':
    t = time.time()
    p = importlib.import_module(sys.argv[1]).p
    if len(sys.argv) > 3:
        S = int(sys.argv[4]); r = run(p, [tuple(map(int, q.split(','))) for q in sys.argv[3].split('+')], S)
        cv2.imwrite(sys.argv[2], (np.hstack([np.pad(i, ((0, 0), (0, 6), (0, 0)), constant_values=.4) for i in r])[..., ::-1] * 255 + .5).astype(np.uint8))
    else:
        import tifffile
        from PIL import ImageCms
        SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
        O, A = run(p)
        tifffile.imwrite(sys.argv[2], O, photometric='rgb', iccprofile=SRGB); tifffile.imwrite(sys.argv[2].replace('.tif', '-alpha.tif'), A)
    print('%.0f s' % (time.time() - t))

