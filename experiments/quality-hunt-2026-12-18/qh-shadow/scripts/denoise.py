"""Lane qh-shadow, test 1: two denoisers, each run blind and told the variance. Written from the published
descriptions (no code consulted): the sliding-window empirical Wiener filter (Yaroslavsky 1996) and non-local
means (Buades, Coll and Morel 2005, scikit-image's BSD-3 implementation), with the generalised Anscombe transform
for Poisson-Gaussian noise (Starck, Murtagh and Bijaoui 1998; Makitalo and Foi 2013, the algebraic inverse here).

All functions take one channel of a scene-linear crop (float64) and return the denoised channel.

- wiener(x, nmap, shape, kappa): windows of 16 px, hop 8, sqrt-Hann analysis and synthesis (WOLA, exact
  reconstruction). Per window the noise power per coefficient is N(f) = mean(nmap over the window) x shape(f), the
  gain max(1 - kappa N / P, 0) (spectral subtraction, the Wiener gain's empirical form), DC kept.
  Told the variance: nmap is the per-pixel noise variance from the model. Blind: nmap is one constant over the crop,
  the crop's own finest-band MAD estimate (what a denoiser without a model can know).
- nlm(x, a, b, kappa, told): told the variance, the crop divided by the model's local sigma (var = a level + b, the
  level smoothed) makes the noise unit-variance, NL-means with h = kappa (sigma 1), multiplied back (the variance-
  normalised form; the generalised Anscombe transform, gat / gat_inv, is the same idea for a channel whose noise
  follows its own level); blind, NL-means on the linear crop with one sigma (the MAD estimate) and h = kappa x sigma.
"""
import numpy as np
from skimage.restoration import denoise_nl_means

N = 16
HOP = 8


def _win():
    w = np.sqrt(np.hanning(N + 1)[:-1])
    return np.outer(w, w)


def freq(n=N):
    return np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :])


def wiener(x, nmap, shape_of_f, kappa):
    h0, w0 = x.shape
    pad = N
    xp = np.pad(x, pad, mode='reflect')
    npd = np.pad(nmap, pad, mode='reflect')
    H, W = xp.shape
    H2 = int(np.ceil((H - N) / HOP)) * HOP + N
    W2 = int(np.ceil((W - N) / HOP)) * HOP + N
    xp = np.pad(xp, ((0, H2 - H), (0, W2 - W)), mode='reflect')
    npd = np.pad(npd, ((0, H2 - H), (0, W2 - W)), mode='reflect')
    win = _win()
    wsum = (win ** 2).sum()
    shp = shape_of_f(freq())
    out = np.zeros_like(xp)
    for y in range(0, H2 - N + 1, HOP):
        for xx in range(0, W2 - N + 1, HOP):
            blk = xp[y:y + N, xx:xx + N]
            F = np.fft.fft2(blk * win)
            P = np.abs(F) ** 2 / wsum
            Nf = npd[y:y + N, xx:xx + N].mean() * shp
            g = np.maximum(1 - kappa * Nf / np.maximum(P, 1e-30), 0)
            g[0, 0] = 1.0
            out[y:y + N, xx:xx + N] += np.real(np.fft.ifft2(F * g)) * win
    return out[pad:pad + h0, pad:pad + w0]


def mad_sigma(x):
    """Noise sigma from the finest diagonal differences (a wavelet-free MAD estimate, Donoho's form)."""
    d = (x[1:, 1:] - x[:-1, :-1] - x[1:, :-1] + x[:-1, 1:]) / 2.0
    return float(np.median(np.abs(d - np.median(d))) / 0.6745)


def gat(x, a, b):
    """Generalised Anscombe: var(x) = a x + b -> about unit variance."""
    return 2.0 / a * np.sqrt(np.maximum(a * x + 3.0 / 8.0 * a * a + b, 0))


def gat_inv(z, a, b):
    """Algebraic inverse."""
    return ((a * z / 2.0) ** 2 - 3.0 / 8.0 * a * a - b) / a


def nlm(x, a, b, kappa, told, patch=5, dist=6, level=None):
    """level: the image whose level sets the variance (green's under the colour carry); default x itself. Told the
    variance, x is divided by the model's local sigma at that level (smoothed), NL-means runs at unit sigma, and the
    result is multiplied back: the variance-normalised form of the transform, which keeps a channel whose noise follows
    another channel's level exact."""
    if told:
        from scipy.ndimage import gaussian_filter
        lv = x if level is None else level
        sd = np.sqrt(np.maximum(a * np.maximum(gaussian_filter(lv, 2.0), 0) + b, 1e-20))
        d = denoise_nl_means(x / sd, patch_size=patch, patch_distance=dist, h=kappa, sigma=1.0, fast_mode=True)
        return d * sd
    s = mad_sigma(x)
    return denoise_nl_means(x, patch_size=patch, patch_distance=dist, h=kappa * s, sigma=s, fast_mode=True)
