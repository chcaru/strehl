"""Finish-side denoise in the dark body: what a model-aware step could return, with a planted texture.

  python denoise.py <master.tiff> [n windows]

Windows: the 384 px windows of the master with luminance 0.003-0.03 (master units) and the lowest fine-band
rms (dark and smooth: noise shows there). Noise sigma per window from the channel-independent part (the
band of R less its regression on G, and of G on R; scaled to luminance). A texture t (periods 3-8 px) is
planted multiplicatively at 1x and 2x the noise sigma (relative units). Denoisers on log luminance, chroma
ratios carried: G1 Gaussian 1 px (control: removes both); W wavelet soft threshold (a trous, 3 scales,
threshold k sigma per scale with the scale's noise gain, k = 1.5); N non-local means (skimage, h = 0.8 sigma,
patch 5, search 11). Reported: noise power kept in the fine band (from the planted-free window against a
second noise draw is not available on a real picture, so: the fine band's power after over before, an upper
bound on noise kept because real texture is in it), and the planted texture's coherent gain.
A fully synthetic control (flat field + known white noise + the plant) runs first.
"""
import sys
import numpy as np
from scipy import ndimage as ndi
from skimage.restoration import denoise_nl_means
import rl

rng = np.random.default_rng(4)


def atrous(l, sigma, k=1.5, scales=3):
    """Soft-threshold the detail planes of an a trous (B3 spline) decomposition of l."""
    kern = np.array([1, 4, 6, 4, 1], np.float64) / 16
    gains = [0.889, 0.200, 0.086]          # noise gain of each detail plane for unit white noise (Starck & Murtagh)
    c = l.astype(np.float64)
    out = np.zeros_like(c)
    for j in range(scales):
        kj = np.zeros(4 * 2 ** j + 1)
        kj[::2 ** j] = kern
        s = ndi.convolve1d(ndi.convolve1d(c, kj, axis=0, mode='reflect'), kj, axis=1, mode='reflect')
        w = c - s
        t = k * sigma * gains[j]
        out += np.sign(w) * np.maximum(np.abs(w) - t, 0)
        c = s
    return out + c


def nlm(l, sigma):
    return denoise_nl_means(l.astype(np.float64), h=0.8 * sigma, sigma=sigma, patch_size=5, patch_distance=5, fast_mode=True)


def plant_tex(shape):
    t = ndi.gaussian_filter(rng.normal(0, 1, shape), 1.0) - ndi.gaussian_filter(rng.normal(0, 1, shape), 3.0)
    return t / t.std()


def evaluate(l, sigma, label):
    fb = lambda a: a - ndi.gaussian_filter(a, 1)
    t = plant_tex(l.shape)
    rows = []
    for nm, fn in (('Gaussian 1 px', lambda a: ndi.gaussian_filter(a, 1)), ('wavelet k 1.5', lambda a: atrous(a, sigma)), ('non-local means', lambda a: nlm(a, sigma))):
        base = fn(l)
        kept = float((fb(base) ** 2).mean() / (fb(l) ** 2).mean())
        gains = []
        for amp in (1.0, 2.0):
            d = fn(l + amp * sigma * t) - base
            gains.append(float((d * t).sum() / (amp * sigma * (t * t).sum())))
        rows.append((nm, kept, gains))
        print('   %-16s fine-band power kept %.2f | planted texture gain at 1 sigma %.2f, at 2 sigma %.2f' % (nm, kept, gains[0], gains[1]))
    return rows


print('synthetic control: flat field, white noise sigma 0.04 (log units), plant as stated')
evaluate(rng.normal(0, 0.04, (384, 384)), 0.04, 'synthetic')
m = rl.Master(sys.argv[1])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
T = 384
cands = []
for y0 in range(0, m.H - T, T):
    v = np.asarray(m.px[y0:y0 + T], np.float32)
    y = rl.luma(v)
    hp = y - ndi.gaussian_filter(y, 1)
    for x0 in range(0, m.W - T, T):
        yy = y[:, x0:x0 + T]
        if yy.min() <= 0.0015 or not (0.003 <= np.median(yy) <= 0.03):
            continue
        cands.append((float(np.sqrt((hp[:, x0:x0 + T] ** 2).mean()) / np.median(yy)), x0, y0))
cands.sort()
for rel, x0, y0 in cands[:n]:
    v = m.crop(x0, y0, T, T).astype(np.float64)
    fb = lambda a: a - ndi.gaussian_filter(a, 1)
    r, g = fb(v[..., 0]) / v[..., 0].mean(), fb(v[..., 1]) / v[..., 1].mean()
    k1 = (r * g).sum() / (g * g).sum()
    k2 = (r * g).sum() / (r * r).sum()
    sr, sg = np.sqrt(((r - k1 * g) ** 2).mean()) / 0.872, np.sqrt(((g - k2 * r) ** 2).mean()) / 0.872
    # luminance noise if the channels' noises are independent (relative): weights of R, G, B by their share of luminance
    wr, wg, wb = [0.2126 * v[..., 0].mean(), 0.7152 * v[..., 1].mean(), 0.0722 * v[..., 2].mean()]
    tot = wr + wg + wb
    sy = np.sqrt((wr * sr) ** 2 + (wg * sg) ** 2 + (wb * sg) ** 2) / tot
    y = rl.luma(v)
    l = np.log(np.maximum(y, 1e-9))
    print('window x %d y %d: level %.4f, fine band %.3f of level; independent noise R %.3f G %.3f -> luminance sigma %.3f (relative)' % (x0, y0, np.median(y), rel, sr, sg, sy))
    evaluate(l, sy, 'real')
