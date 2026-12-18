"""Review of qh-code-01 on a whole master's Web renditions (written by `qhr_web_renditions`).

    python -I sharpen_review.py <buffer dir> <owner's Web AVIF or -> <out dir> <prefix> [x,y,s ...]

Numbers: share of visible pixels the sharpening moves by over 0.5 % and rms d ln Y (SDR, HDR today, HDR
prototype); the flat-area control (gradient energy gain on the smoothest decile of visible pixels); the
harness against the owner's delivered file (PQ decoded, luminance); dE ITP (BT.2124) between today and
the prototype, and between plain and today, over visible pixels.
Crops: one display transform for every HDR panel: nits / 203 (reference white -> 1.0), Rec.2020 to
linear sRGB, clipped to 0..1, sRGB-coded, 8 bit.
"""
import pathlib
import sys

import imagecodecs
import numpy as np

src, owner, out, prefix = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]
wins = [tuple(map(int, w.split(','))) for w in sys.argv[5:]]
out.mkdir(parents=True, exist_ok=True)
M2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
Y2020 = np.array([0.2627, 0.6780, 0.0593])
Y709 = np.array([0.2126, 0.7152, 0.0722])


def load(name):
    f = next(src.glob(name + '-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.fromfile(f, '<f4').reshape(h, w, 3).astype(np.float64)


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def dec(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def pq_dec(code):
    e = np.clip(code, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def pq_enc(nits):
    l = (np.clip(nits, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def view(nits):
    return (enc((nits / 203.0) @ M2020_TO_709.T) * 255 + 0.5).astype(np.uint8)


def ictcp(nits):
    """BT.2100 ICtCp of Rec.2020 nits (PQ)."""
    m = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]) / 4096
    lms = pq_enc(nits @ m.T)
    t = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]) / 4096
    return lms @ t.T


def de_itp(a, b):
    p, q = ictcp(a), ictcp(b)
    d = p - q
    return 720 * np.sqrt(d[..., 0] ** 2 + 0.25 * d[..., 1] ** 2 + d[..., 2] ** 2)


b = {k: load(k) for k in ('sdr-plain', 'sdr-sharp', 'hdr-plain', 'hdr-sharp', 'hdr-proto')}
ys = {k: (dec(b[k]) @ Y709 if k.startswith('sdr') else b[k] @ Y2020 / 203.0) for k in b}
vis = (ys['sdr-plain'] > 1 / 256) & (ys['hdr-plain'] > 1 / 256)
print(f'{prefix}: {b["hdr-plain"].shape[1]}x{b["hdr-plain"].shape[0]}, visible {vis.mean() * 100:.1f} %')
for name, p, q in (('SDR', 'sdr-plain', 'sdr-sharp'), ('HDR today', 'hdr-plain', 'hdr-sharp'),
                   ('HDR proto', 'hdr-plain', 'hdr-proto')):
    d = np.log(np.maximum(ys[q], 1e-9)) - np.log(np.maximum(ys[p], 1e-9))
    d = d[vis]
    print(f'  {name:10} moved > 0.5 %: {np.mean(np.abs(d) > 0.005) * 100:5.1f} %  rms d ln Y {np.sqrt(np.mean(d ** 2)):.4f}'
          f'  p99 |d ln Y| {np.percentile(np.abs(d), 99):.4f}')

# Flat-area control: the smoothest decile of visible pixels by local gradient of ln Y in the plain
# rendition; gradient energy of ln Y there, after over before.
lp = np.log(np.maximum(ys['hdr-plain'], 1e-6))
g = np.hypot(np.diff(lp, axis=1)[:-1, :], np.diff(lp, axis=0)[:, :-1])
from scipy.ndimage import uniform_filter
lg = uniform_filter(g, 5)
v2 = vis[:-1, :-1] & (ys['hdr-plain'][:-1, :-1] > 0.02)
flat = v2 & (lg <= np.percentile(lg[v2], 10))
busy = v2 & (lg >= np.percentile(lg[v2], 90))
for name, p, q in (('SDR', 'sdr-plain', 'sdr-sharp'), ('HDR today', 'hdr-plain', 'hdr-sharp'),
                   ('HDR proto', 'hdr-plain', 'hdr-proto')):
    def ge(k):
        l = np.log(np.maximum(ys[k], 1e-6))
        gg = np.diff(l, axis=1)[:-1, :] ** 2 + np.diff(l, axis=0)[:, :-1] ** 2
        return gg
    a, c = ge(p), ge(q)
    print(f'  {name:10} gradient energy gain: flat decile {c[flat].sum() / a[flat].sum():.4f}  '
          f'busy decile {c[busy].sum() / a[busy].sum():.4f}')

d = de_itp(np.clip(b['hdr-sharp'], 0, 1000), np.clip(b['hdr-proto'], 0, 1000))[vis]
d0 = de_itp(np.clip(b['hdr-plain'], 0, 1000), np.clip(b['hdr-sharp'], 0, 1000))[vis]
d1 = de_itp(np.clip(b['hdr-plain'], 0, 1000), np.clip(b['hdr-proto'], 0, 1000))[vis]
for name, x in (('plain vs today', d0), ('plain vs proto', d1), ('today vs proto', d)):
    print(f'  dE ITP {name:15}: p50 {np.median(x):.2f}  p95 {np.percentile(x, 95):.2f}  p99 {np.percentile(x, 99):.2f}'
          f'  share over 1: {np.mean(x > 1) * 100:.1f} %  over 3: {np.mean(x > 3) * 100:.1f} %')

if owner != '-':
    o = imagecodecs.avif_decode(open(owner, 'rb').read()).astype(np.float64) / 1023.0
    on = pq_dec(o)
    print(f'  owner file {o.shape[1]}x{o.shape[0]}')
    if o.shape == b['hdr-plain'].shape:
        yo = on @ Y2020
        m = vis & (yo > 2) & (yo < 950)
        for k in ('hdr-plain', 'hdr-sharp', 'hdr-proto'):
            yk = np.clip(b[k], 0, 1000) @ Y2020
            r = np.log(yo[m] / np.maximum(yk[m], 1e-6))
            hp = lambda a: a - uniform_filter(a, 5)
            # Detail agreement: the high-pass of ln Y in the owner's file against each arm's.
            lo_ = np.log(np.maximum(yo, 1e-3))
            lk = np.log(np.maximum(yk, 1e-3))
            dd = (hp(lo_) - hp(lk))[m]
            print(f'  owner vs {k:9}: median ln ratio {np.median(r):+.4f}  rms {np.sqrt(np.mean(r ** 2)):.4f}'
                  f'  high-pass rms diff {np.sqrt(np.mean(dd ** 2)):.4f}')
        b['owner'] = on

for (x, y, s) in wins:
    for k in ('hdr-plain', 'hdr-sharp', 'hdr-proto', 'owner'):
        if k not in b:
            continue
        imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-s{s}-{k}.png', view(b[k][y:y + s, x:x + s]))
    for k in ('sdr-plain', 'sdr-sharp'):
        imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-s{s}-{k}.png',
                            (np.clip(b[k][y:y + s, x:x + s], 0, 1) * 255 + 0.5).astype(np.uint8))
    # Side by side: today | prototype, with a 4 px black gutter.
    t, p = view(b['hdr-sharp'][y:y + s, x:x + s]), view(b['hdr-proto'][y:y + s, x:x + s])
    gut = np.zeros((s, 4, 3), np.uint8)
    imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-s{s}-today-vs-proto.png', np.concatenate([t, gut, p], 1))
print('crops written to', out)
