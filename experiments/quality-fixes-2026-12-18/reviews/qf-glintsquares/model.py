"""Alternatives at the cause, on the lane's own planted glint (its plant.py: split, restoration, smoothing, blend), with noise.
python model.py. For three glint sizes: rim = the largest rise of red over the noise-free unsmoothed red anywhere within 10 px
(false light, x1000), dip = the largest fall under it; hollow = how far red just inside the cut's edge stands over red at the
centre when the truth falls outward (0 when it falls outward); purple = the largest min(R, B) - 1.2 G outside the core (x1000, 0 is
none); noise = rms of red - green in the ring 5 to 8 px out, over the engine's. Camera space throughout."""
import numpy as np
from scipy import ndimage as ndi
N = 256
f1 = np.fft.fftfreq(N); fx, fy = np.meshgrid(f1, f1); f = np.hypot(fx, fy)


def gain(fc):
    s = np.minimum(f / fc, 1)
    h = 2 / np.pi * (np.arccos(s) - s * np.sqrt(1 - s * s)) * np.sinc(fx) * np.sinc(fy)
    t = np.exp(-2 * np.pi ** 2 * .7 ** 2 * f * f)
    g = np.where(h > 1e-4, np.maximum(t, h) / np.maximum(h, 1e-4), 0)
    u = np.clip((f - .85 * fc) / (.15 * fc), 0, 1)
    return np.where(f < fc, np.minimum(g, 8) * .5 * (1 + np.cos(np.pi * u)), 0)


K = [gain(c) for c in (.414, .464, .534)]
yy, xx = np.mgrid[:N, :N] - N // 2
r = np.hypot(yy, xx)
body = np.array([.10, .25, .22]); off = .0025; cap = 4 * body
G = lambda v, s: ndi.gaussian_filter(v, s, truncate=3)


def restore(v):
    o = v.copy()
    for c in range(3):
        o[..., c] = np.maximum(np.fft.ifft2(np.fft.fft2(np.sqrt(np.maximum(v[..., c], 0) + off)) * K[c]).real, 0) ** 2 - off
    return o


def smooth(v, g=None):
    o = v.copy(); g = v[..., 1] if g is None else g
    for c in (0, 2):
        o[..., c] = g + G(v[..., c] - g, 1)
    return o


def guided(v, guide, k=.35):
    """The difference smoothed only among samples whose own green (cut or not, before the cut) is alike."""
    o = v.copy(); lg = np.log(np.maximum(guide, 1e-3)); num = np.zeros(v.shape); den = np.zeros(v.shape[:2])
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            s = lambda a: np.roll(a, (dy, dx), (0, 1))
            w = np.exp(-(dx * dx + dy * dy) / 2) * np.exp(-.5 * ((s(lg) - lg) / k) ** 2)
            den += w
            for c in (0, 2):
                num[..., c] += w * s(v[..., c] - v[..., 1])
    for c in (0, 2):
        o[..., c] = v[..., 1] + num[..., c] / den
    return o


def near(cut, keep=3, end=6):
    d = ndi.distance_transform_edt(~cut) if cut.any() else np.full(cut.shape, 99.)
    return np.clip((end - d) / (end - keep), 0, 1)[..., None]


def run(im, how):
    x = im
    if how == 'one mask':                       # every channel cut by the same share, where any is over its cap
        s = np.minimum((cap / x).min(-1), 1)[..., None]; v = x * s; e = x - v
    elif how in ('soft cap', 'soft cap + fix'):  # no kink: rolls into the cap from half of it
        h = cap / 2; v = np.where(x > h, h + h * np.tanh((x - h) / h), x); e = x - v
    else:
        v = np.minimum(x, cap); e = x - v
    cut = (e > .02 * cap).any(-1)
    b = restore(v)
    if how == 'not smoothed':
        return b + e
    if how == 'against full green':
        t = b.copy(); t[..., 1] += e[..., 1]; t[..., 0] += e[..., 0]; t[..., 2] += e[..., 2]
        return smooth(t)
    if how == 'guided':
        return guided(b, G(x[..., 1], .5)) + e
    s = smooth(b)
    if how in ('lane fix', 'soft cap + fix'):
        s = s + near(cut) * (np.stack([b[..., 0], s[..., 1], b[..., 2]], -1) - s)
    if how == 'narrow zone':
        s = s + near(cut, 1, 3) * (np.stack([b[..., 0], s[..., 1], b[..., 2]], -1) - s)
    if how == 'fix, not under green\'s dip':     # as the lane's, but outside the cut never over the smoothed value
        t = s + near(cut) * (np.stack([b[..., 0], s[..., 1], b[..., 2]], -1) - s)
        o = ~ndi.binary_dilation(cut)
        s = np.where(o[..., None], np.minimum(t, s), t)
    return s + e


names = ['engine today', 'lane fix', 'narrow zone', 'not smoothed', 'against full green', 'one mask', 'soft cap', 'soft cap + fix', 'guided', 'fix, not under green\'s dip']
rng = np.random.default_rng(1)
for sig, amp in ((1.0, (.6, 8, 2.5)), (2.0, (.6, 8, 2.5)), (3.5, (.6, 8, 2.5)), (2.0, (2.0, 8, .8))):
    im = np.stack([b + a * np.exp(-r * r / (2 * sig ** 2)) for a, b in zip(amp, body)], -1)
    truth = run(im, 'not smoothed')
    noisy = im * (1 + rng.normal(0, .02, im.shape))
    ref = None
    print('glint sigma %.1f px, peaks R %.1f G %.1f B %.1f over body %s' % (sig, *amp, body))
    for n in names:
        o = run(im, n); d = (o - truth)[..., 0][r < 10]; e = (run(noisy, n) - o)
        p = (np.minimum(o[..., 0], o[..., 2]) - 1.2 * o[..., 1])[(r < 14)].max()
        q = np.sqrt(((e[..., 0] - e[..., 1])[(r >= 5) & (r < 8)] ** 2).mean()); ref = ref or q
        row = o[N // 2, N // 2:N // 2 + 12, 0]; hollow = max(0, max(row[i] - row[:i].min() for i in range(1, 9)))
        print('  %-28s rim %+5.0f  dip %+5.0f  hollow %4.0f  purple %4.0f  noise x%.2f' % (n, 1000 * d.max(), 1000 * d.min(), 1000 * hollow, max(0, 1000 * p), q / ref))
