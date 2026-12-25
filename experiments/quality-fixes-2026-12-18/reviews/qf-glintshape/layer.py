"""The glint layer as glint-layer.rs says it (weight 'excess' to the 4th, core 8 on the held test, conserve 2, grown 4 sites, ring 'lowpass' 0.6 px), in numpy, on a merge's 12 site planes. Left out: the optical restoration and
the chroma smoothing after it (RESTORE=split carries the peak round them). The subject's level is the window's own, not the whole picture's.
   python layer.py <window>   -> out/<window>-layer.npz (the layer's 12 planes, its den)      then: from layer import apply"""
import sys, pathlib, numpy as np, cv2, bench
from orient import SITES
F = np.float32; H = pathlib.Path('G:/strehl-work/qf-review-pitfit')
def taps(s): r = int(np.ceil(3 * s)); x = np.arange(-r, r + 1); k = np.exp(-x * x / 2 / s / s); return (k / k.sum()).astype(F)
def blur(a, s): k = taps(s); return cv2.sepFilter2D(a.astype(F), -1, k, k, borderType=cv2.BORDER_REPLICATE)
def cells(a): h, w = a.shape; return a[:h // 8 * 8, :w // 8 * 8].reshape(h // 8, 8, w // 8, 8).astype(float).mean((1, 3))
def three(a): return cv2.boxFilter(a, -1, (3, 3), normalize=False, borderType=cv2.BORDER_REPLICATE)
def grow(c, h, w):
    f = lambda n, m: np.clip((np.arange(n) - 3.5) / 8, 0, m - 1); y, x = f(h, c.shape[0]), f(w, c.shape[1]); y0, x0 = y.astype(int), x.astype(int); y1, x1 = np.minimum(y0 + 1, c.shape[0] - 1), np.minimum(x0 + 1, c.shape[1] - 1); a, b = (x - x0)[None], (y - y0)[:, None]
    return (c[y0][:, x0] * (1 - a) + c[y0][:, x1] * a) * (1 - b) + (c[y1][:, x0] * (1 - a) + c[y1][:, x1] * a) * b
def make(W):
    w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; k = taps(1.); k0 = k[len(k) // 2]; kv = (1 - 2 * k0 * k0 + (k * k).sum() ** 2) * 1.25; num = None
    for q in range(len(w.frames)):
        d = w._read(q); l = .5 * (d[1] + d[2]); e = cells((l - blur(l, 1.)) ** 2); z = np.maximum(three(e) - kv * three(cells(d[-1])), 0) / 1024; g = grow(np.minimum(z ** 4, 1e30), *l.shape)
        if num is None: num = np.zeros((12, *l.shape)); den = np.zeros(l.shape)
        num += g * d[:12]; den += g
    np.savez(H / f'out/{W}-layer.npz', g=np.where(den > 0, num / np.where(den > 0, den, 1), 0).astype(F), den=den); print(W, 'layer kept', flush=True)
def body(y):
    h, w = y.shape; bh, bw = -(-h // 16), -(-w // 16); med = np.array([[np.sort(y[i * 16:i * 16 + 16, j * 16:j * 16 + 16].ravel())[y[i * 16:i * 16 + 16, j * 16:j * 16 + 16].size // 2] for j in range(bw)] for i in range(bh)]); s = np.sort(med.ravel()); u = s[len(s) * 6 // 10:]; sub = max(u[len(u) // 2], 0)
    g = np.maximum(cv2.dilate(med.astype(F), np.ones((3, 3), np.uint8)), .5 * sub); f = lambda n, m: np.clip((np.arange(n) + .5 - 8) / 16, 0, m - 1); a, b = f(h, bh), f(w, bw); i0, j0 = a.astype(int), b.astype(int); i1, j1 = np.minimum(i0 + 1, bh - 1), np.minimum(j0 + 1, bw - 1); t, v = (b - j0)[None], (a - i0)[:, None]
    return (g[i0][:, j0] * (1 - t) + g[i0][:, j1] * t) * (1 - v) + (g[i1][:, j0] * (1 - t) + g[i1][:, j1] * t) * v, sub
def flat(p): h, w = p.shape[1:]; o = np.empty((2 * h, 2 * w, 3), F); [o.__setitem__(np.s_[dy::2, dx::2, c], x) for x, (dx, dy, c) in zip(p, SITES)]; return o
def apply(W, light, tell='', ring='lowpass', R=4):
    """light: 12 planes as the merge gives them -> the picture as it lies (h, w, 3) with the layer, the mask a site"""
    z = np.load(H / f'out/{W}-layer.npz'); g, den = z['g'], z['den']; ye, yg = .5 * (light[1] + light[2]), .5 * (g[1] + g[2]); b, sub = body(ye); r = lambda v: np.clip((v / b - 4) / 4, 0, 1); box = lambda a, n: cv2.boxFilter(a.astype(F), -1, (2 * n + 1,) * 2, borderType=cv2.BORDER_REFLECT_101)
    c = np.where(den > 0, r(np.maximum(ye, yg)) * np.clip((ye / b - 2) / 2, 0, 1), 0); cand = (c > 0).sum(); c = c * np.clip((2.5 - box(yg, 6) / np.maximum(box(ye, 6), 1e-6)) / .5, 0, 1); left = (c > 0).sum(); big = lambda n: cv2.dilate(c.astype(F), np.ones((2 * n + 1,) * 2, np.uint8)); m = np.where(den > 0, box(big(R), R // 2), 0); k = big(1)
    p, L = flat(light), flat(g); two = lambda a: a.repeat(2, 0).repeat(2, 1)[..., None]; near = two(cv2.dilate((m > 0).astype(F), np.ones((5, 5), np.uint8))) > 0; e = np.dstack([blur(np.where(near[..., 0], p[..., i] - L[..., i], 0), .6) for i in range(3)]); M, K = two(m), two(k)
    t = L if ring == 'layer' else np.where(K >= 1, L, K * L + (1 - K) * (p - np.maximum(e, 0))); print(W, tell, 'layer: cores asked %d, after conservation %d; blended %.2f %% of the sites; subject %.0f' % (cand, left, 100 * (m > 0).mean(), sub), flush=True); return (p + M * (t - p)).astype(F), m
if __name__ == '__main__': make(sys.argv[1])
