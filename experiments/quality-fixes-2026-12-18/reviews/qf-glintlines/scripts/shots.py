"""The kept shots at a list of places: which is sharpest on the changed pixels, which on the brightest thing near by, and crops of them through the restoration."""
from w import *; from scipy import ndimage as nd
def green_all(name):
    d = WIN[name]; h = head(d); g = [i for i, s in enumerate(h['sites']) if s[2] == 1]; W, H = 2*h['rect'][2], 2*h['rect'][3]
    for k in range(len(h['frames'])):
        p = plane(d, h, k); r = np.empty((H, W), np.float32)
        for i in g: dx, dy, _ = h['sites'][i]; r[dy::2, dx::2] = p[i]
        yield k, up(r)
hp = lambda v: (lambda r: nd.gaussian_filter(r, .7)-nd.gaussian_filter(r, 2.0))(np.sqrt(np.maximum(v, 0)/14848+2e-4))
def choose(name, P, layer):
    """P: [(x, y)] upright. For each: the shot with the most fine structure within 7 px, and the shot with the most of it within 7 px of the brightest thing of `layer` within 16 px."""
    X, Y = corner(WIN[name]); best = np.zeros((len(P), 2)); at = np.zeros((len(P), 2), int); Q = []
    for x, y in P:
        c = nd.gaussian_filter(layer[y-Y-16:y-Y+17, x-X-16:x-X+17, 1], 1.5); j, i = np.unravel_index(c.argmax(), c.shape); Q.append((x+i-16, y+j-16))
    for k, r in green_all(name):
        for n in range(len(P)):
            for q, (x, y) in enumerate((P[n], Q[n])):
                e = float((hp(r[y-Y-14:y-Y+15, x-X-14:x-X+15])[7:22, 7:22]**2).mean())
                if e > best[n, q]: best[n, q], at[n, q] = e, k
    return [tuple(int(v) for v in a) for a in at], Q
def crops(name, want, half=40):
    """want: {k: [(x, y)]} -> {(k, x, y): crop}, each shot through the restoration, no layer."""
    d = WIN[name]; h = head(d); X, Y = corner(d); out = {}
    for k, L in sorted(want.items()):
        a = up(finish(d, 'shot', LAYEROFF, R/f'qf-glintlines/work/{name}-finish.json', plane(d, h, k)[:12], exe=G/'bin/strehl.exe')[0])
        for x, y in L: out[k, x, y] = a[y-Y-half:y-Y+half, x-X-half:x-X+half].copy()
    return out
