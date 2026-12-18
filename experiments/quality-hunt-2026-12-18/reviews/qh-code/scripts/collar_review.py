"""Second look, qh-code-06: the ground key's collar on a master with the owner's own recipe and key.

    python -I collar_review.py <buffer dir> <pedestal> <threshold> <out dir> <prefix> [x,y,s ...]

Buffers from `qhr_ground_collar`. Subject: linear luma over pedestal + 4 T (the lane's definition).
Open ground: non-subject pixels joined to ground 96 px or more from the subject (enclosed pockets left
out). Per arm and distance from the outline: mean HDR light (nits), mean SDR luminance as an 8-bit
equivalent, the share of pixels whose largest SDR code is 1 or more and 3 or more. Edge: subject pixels
within 3 px of ground. Thin structures: subject pixels removed by an opening of radius 2 (spines, setae,
tips 4 px wide or less); their mean light per arm, and the share that keeps under half its unkeyed light.
Crops: one lifted transform for every arm: HDR light x 2^lift / 203, clipped, sRGB-coded (lift in stops
in the file name), and the SDR codes as exported.
"""
import pathlib
import sys

import imagecodecs
import numpy as np
from scipy import ndimage as ndi

src, ped, thr, out, prefix = pathlib.Path(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), \
    pathlib.Path(sys.argv[4]), sys.argv[5]
wins = [tuple(map(int, w.split(','))) for w in sys.argv[6:]]
out.mkdir(parents=True, exist_ok=True)
arms = ['unkeyed', 'today', 'p1', 'p2', 'p2b']


def load(name, ch):
    f = next(src.glob(name + '-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    a = np.fromfile(f, '<f4')
    return a.reshape(h, w, ch) if ch > 1 else a.reshape(h, w)


luma = load('collar-luma', 1)
nits = {a: load(f'collar-nits-{a}', 1).astype(np.float64) for a in arms}
sdr = {a: load(f'collar-sdr-{a}', 3).astype(np.float64) for a in arms}
subject = luma - ped > 4 * thr
dist = ndi.distance_transform_edt(~subject)
far = (~subject) & (dist >= 96)
lab, _ = ndi.label(~subject)
open_ = (~subject) & np.isin(lab, np.unique(lab[far]))
to_ground = ndi.distance_transform_edt(subject)
edge = subject & (to_ground <= 3)
opened = ndi.binary_opening(subject, structure=np.ones((5, 5), bool))
thin = subject & ~opened
Y = np.array([0.2126, 0.7152, 0.0722])


def dec(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


print(f'{prefix}: {luma.shape[1]}x{luma.shape[0]}; subject {subject.mean() * 100:.1f} %, open ground '
      f'{open_.mean() * 100:.1f} %, thin subject {thin.sum()} px, edge {edge.sum()} px')
bins = [(1, 3), (3, 6), (6, 10), (10, 16), (16, 24), (24, 32), (32, 48), (48, 96), (96, 1e9)]
print('distance px | pixels | HDR nits: ' + ' '.join(f'{a:>8}' for a in arms)
      + ' | SDR luminance code (8 bit): ' + ' '.join(f'{a:>7}' for a in arms)
      + ' | share max code >= 1 / >= 3: today, p1, p2')
for lo, hi in bins:
    m = open_ & (dist >= lo) & (dist < hi)
    if not m.any():
        continue
    hn = ' '.join(f'{nits[a][m].mean():8.4f}' for a in arms)
    sc = ' '.join(f'{255 * enc(dec(sdr[a][m]) @ Y).mean():7.2f}' for a in arms)
    sh = '  '.join(f'{100 * np.mean(np.round(sdr[a][m] * 255).max(-1) >= 1):5.1f}/'
                   f'{100 * np.mean(np.round(sdr[a][m] * 255).max(-1) >= 3):5.1f}' for a in ('today', 'p1', 'p2'))
    print(f'{lo:4.0f}-{hi:<5.0f} | {m.sum():7d} | {hn} | {sc} | {sh}')
for name, m in (('edge (subject within 3 px of ground)', edge), ('thin subject (4 px wide or less)', thin)):
    print(f'{name}: mean nits ' + ', '.join(f'{a} {nits[a][m].mean():.4f}' for a in arms))
    base = nits['unkeyed'][m]
    for a in ('today', 'p1', 'p2', 'p2b'):
        r = nits[a][m] / np.maximum(base, 1e-6)
        print(f'   {a:5}: keeps under half its unkeyed light: {100 * np.mean(r < 0.5):.2f} %; under 0.1: '
              f'{100 * np.mean(r < 0.1):.2f} %; median kept {np.median(r):.3f}')
# The pedestal alone, developed: its light at the edge (what proto 1 removes from the subject).
for (x, y, s) in wins:
    sl = (slice(y, y + s), slice(x, x + s))
    gut = np.full((s, 4, 3), 128, np.uint8)
    for lift in (0, 4):
        panels = [(enc(np.repeat(nits[a][sl][..., None], 3, -1) / 203 * 2 ** lift) * 255 + 0.5).astype(np.uint8)
                  for a in ('today', 'p1', 'p2')]
        imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-s{s}-hdrlum-lift{lift}-today-p1-p2.png',
                            np.concatenate([panels[0], gut, panels[1], gut, panels[2]], 1))
    panels = [(np.clip(sdr[a][sl], 0, 1) * 255 + 0.5).astype(np.uint8) for a in ('unkeyed', 'today', 'p2')]
    imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-s{s}-sdr-unkeyed-today-p2.png',
                        np.concatenate([panels[0], gut, panels[1], gut, panels[2]], 1))
    # SDR lifted 4 stops in display-linear light, for the collar's shape.
    panels = [(enc(dec(sdr[a][sl]) * 16) * 255 + 0.5).astype(np.uint8) for a in ('today', 'p1', 'p2')]
    imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-s{s}-sdr-lift4-today-p1-p2.png',
                        np.concatenate([panels[0], gut, panels[1], gut, panels[2]], 1))
    print(f'window ({x}, {y}) {s}: thin {thin[sl].sum()} px, open ground {open_[sl].mean() * 100:.0f} %')
