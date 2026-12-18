"""qh-code-01: a mirror of `sharpen.rs` in numpy, checked against the product's own HDR output, then the
owner's preset with a lower threshold (no code change) against the lane's SDR-coded prototype.

    python -I sharpen_mirror.py <buffer dir>

Control: the mirror with PQ coding at threshold 0.016 on `hdr-plain` must reproduce `hdr-sharp`.
"""
import pathlib
import sys

import numpy as np
from scipy.ndimage import uniform_filter

src = pathlib.Path(sys.argv[1])
Y2020 = np.array([0.2627, 0.6780, 0.0593])
Y709 = np.array([0.2126, 0.7152, 0.0722])


def load(name):
    f = next(src.glob(name + '-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.fromfile(f, '<f4').reshape(h, w, 3).astype(np.float64)


def pq_enc(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def pq_dec(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def ext_enc(v):
    v = np.maximum(v, 0)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def ext_dec(c):
    c = np.maximum(c, 0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def blur(a, sigma=0.8):
    r = int(np.ceil(3 * sigma))
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma))
    k /= k.sum()
    h, w = a.shape
    t = sum(kv * a[:, np.clip(np.arange(w) + i - r, 0, w - 1)] for i, kv in enumerate(k))
    return sum(kv * t[np.clip(np.arange(h) + i - r, 0, h - 1), :] for i, kv in enumerate(k))


def sharpen(px, enc, dec, amount=0.5, threshold=0.016):
    y = px @ Y2020
    l = enc(np.maximum(y, 0))
    d = l - blur(l)
    cored = np.sign(d) * np.maximum(np.abs(d) - threshold, 0)
    target = dec(l + amount * cored)
    gain = np.where((cored != 0) & (y > 1e-6), np.clip(target / np.maximum(y, 1e-12), 0.5, 2.0), 1.0)
    return px * gain[..., None]


plain, sharp, proto = load('hdr-plain'), load('hdr-sharp'), load('hdr-proto')
sdr_p, sdr_s = load('sdr-plain'), load('sdr-sharp')
pq = lambda v: pq_enc(v)
pqd = lambda c: pq_dec(np.clip(c, 0, 1))
mirror = sharpen(plain, pq, pqd)
rel = np.abs(mirror - sharp) / np.maximum(np.abs(sharp), 1e-3)
print(f'control: mirror (PQ, 0.016) against the product: median relative difference {np.median(rel):.2e}, '
      f'p99.9 {np.percentile(rel, 99.9):.2e}')
srgbw = lambda v: ext_enc(v / 203)
srgbwd = lambda c: ext_dec(c) * 203
mproto = sharpen(plain, srgbw, srgbwd)
rel = np.abs(mproto - proto) / np.maximum(np.abs(proto), 1e-3)
print(f'control: mirror (sRGB of white) against the Rust prototype: median {np.median(rel):.2e}, p99.9 {np.percentile(rel, 99.9):.2e}')


def dec_s(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


yp = plain @ Y2020 / 203
vis = (yp > 1 / 256) & ((dec_s(sdr_p) @ Y709) > 1 / 256)
lp = np.log(np.maximum(yp, 1e-9))
g = np.hypot(np.diff(lp, axis=1)[:-1, :], np.diff(lp, axis=0)[:, :-1])
lg = uniform_filter(g, 5)
v2 = vis[:-1, :-1] & (yp[:-1, :-1] > 0.02)
flat = v2 & (lg <= np.percentile(lg[v2], 10))
from scipy.ndimage import binary_dilation
core = yp > 1
ring = binary_dilation(core, np.ones((3, 3), bool)) & ~core & vis


def report(name, a, b, yfun):
    ya, yb = yfun(a), yfun(b)
    d = np.log(np.maximum(yb, 1e-9)) - np.log(np.maximum(ya, 1e-9))
    ge = lambda y: (np.diff(np.log(np.maximum(y, 1e-6)), axis=1)[:-1, :] ** 2
                    + np.diff(np.log(np.maximum(y, 1e-6)), axis=0)[:, :-1] ** 2)
    fa, fb = ge(ya)[flat].sum(), ge(yb)[flat].sum()
    r = yb[ring] / ya[ring]
    print(f'{name:28} moved > 0.5 %: {100 * np.mean(np.abs(d[vis]) > 0.005):5.1f} %  rms {np.sqrt(np.mean(d[vis] ** 2)):.4f}  '
          f'flat-decile energy x{fb / fa:.3f}  ring darkened > 20 %: {100 * np.mean(r < 0.8):4.1f} %  at clamp {100 * np.mean(r < 0.51):.1f} %')


yh = lambda v: v @ Y2020 / 203
ys = lambda v: dec_s(v) @ Y709
report('SDR (sRGB, 0.016)', sdr_p, sdr_s, ys)
report('HDR today (PQ, 0.016)', plain, sharp, yh)
report('HDR proto (sRGB of white)', plain, proto, yh)
for th in (0.010, 0.008, 0.007, 0.006, 0.005):
    report(f'HDR PQ, threshold {th}', plain, sharpen(plain, pq, pqd, threshold=th), yh)
