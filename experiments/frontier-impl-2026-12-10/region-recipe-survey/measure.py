"""Region-recipe survey: native crops and numbers, the weevil as it was (asis) against as a first stack (first).

  python -I measure.py <rr out dir> <pictures dir> <results json>

Reads <out>/<arm>/master.tiff (linear, float RGB) and <out>/<arm>/developed.tiff (the owner's saved edits applied by
`strehl develop`, SDR sRGB) for arm in asis, first. The two arms are renders of the same capture with the same
alignment; their frames are checked against each other by phase correlation over the chosen windows (expected 0 px).

Places, chosen by rule on the first arm's linear master before any comparison (384 px windows on a 64 px grid,
inside the frame by 384 px):
1. detail: the subject window (luma over 0.1 of the frame's 99.9th percentile over most of the window) with the
   highest green power in 0.30-0.41 cycles/px over its level squared (the finest band the merge keeps);
2. edge: the window with the highest share of chroma (red minus green, blue minus green, each over luma) power in
   0.15-0.41 cycles/px, among windows holding a luma edge (luma 90th over 10th percentile at least 4);
3. ground: the window with the lowest luma 99th percentile (the darkest, flattest ground).
Numbers per place and arm, on the linear master: green power in B2 0.15-0.30 and B3 0.30-0.41 cycles/px (Hann window,
mean removed); chroma power in 0.15-0.41 cycles/px over luma power there (the colour-fringe measure: false colour from
single-shot demosaicking shows here); the window's mean luma and its standard deviation (the ground's level and noise).
Crops: the developed pictures, native, 384 px, side by side (asis | first), no further transform (the owner's
development is the one display transform). Origins and the frame shift are written beside each crop.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

S = 384
G = 64
f = np.fft.fftfreq(S)
FR = np.hypot(f[:, None], f[None, :])
HANN = np.outer(np.hanning(S), np.hanning(S))
B2 = (FR >= 0.15) & (FR < 0.30)
B3 = (FR >= 0.30) & (FR < 0.41)
BC = (FR >= 0.15) & (FR < 0.41)
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def power(t, mask):
    t = t - t.mean()
    return float((np.abs(np.fft.fft2(t * HANN)) ** 2)[mask].sum())


def phase(a, b):
    A = np.fft.fft2((a - a.mean()) * HANN)
    B = np.fft.fft2((b - b.mean()) * HANN)
    R = B * np.conj(A)
    R /= np.maximum(np.abs(R), 1e-20)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)
    return [int(iy if iy <= S // 2 else iy - S), int(ix if ix <= S // 2 else ix - S)]


def main(out, pics, res):
    out, pics = pathlib.Path(out), pathlib.Path(pics)
    pics.mkdir(parents=True, exist_ok=True)
    M = {a: tifffile.imread(str(out / a / 'master.tiff')).astype(np.float32)[..., :3] for a in ('asis', 'first')}
    D = {a: tifffile.imread(str(out / a / 'developed.tiff')) for a in ('asis', 'first')}
    F = M['first']
    h, w = F.shape[:2]
    L = F @ LUMA
    top = float(np.percentile(L[::4, ::4], 99.9))
    best = {'detail': (-1, None), 'edge': (-1, None), 'ground': (np.inf, None)}
    for y in range(S, h - 2 * S, G):
        for x in range(S, w - 2 * S, G):
            l = L[y:y + S, x:x + S]
            p10, p90, p99 = np.percentile(l[::4, ::4], [10, 90, 99])
            if p99 < best['ground'][0]:
                best['ground'] = (p99, (y, x))
            if np.mean(l[::4, ::4] > 0.1 * top) > 0.8:
                g = F[y:y + S, x:x + S, 1]
                v = power(g, B3) / max(float(g.mean()) ** 2, 1e-12)
                if v > best['detail'][0]:
                    best['detail'] = (v, (y, x))
            if p10 > 0 and p90 / p10 >= 4:
                t = F[y:y + S, x:x + S]
                ll = t @ LUMA
                c = power(t[..., 0] - t[..., 1], BC) + power(t[..., 2] - t[..., 1], BC)
                v = c / max(power(ll, BC), 1e-12)
                if v > best['edge'][0]:
                    best['edge'] = (v, (y, x))
    results = {}
    for n, name in enumerate(('detail', 'edge', 'ground'), 1):
        y, x = best[name][1]
        row = {'origin': [y, x], 'size': S}
        row['shift_first_on_asis'] = phase(M['asis'][y:y + S, x:x + S, 1], M['first'][y:y + S, x:x + S, 1])
        for a in ('asis', 'first'):
            t = M[a][y:y + S, x:x + S]
            ll = t @ LUMA
            row[a] = dict(
                green_B2=power(t[..., 1], B2), green_B3=power(t[..., 1], B3),
                fringe=(power(t[..., 0] - t[..., 1], BC) + power(t[..., 2] - t[..., 1], BC)) / max(power(ll, BC), 1e-12),
                luma_mean=float(ll.mean()), luma_std=float(ll.std()))
        row['first_over_asis'] = {k: row['first'][k] / row['asis'][k] if row['asis'][k] else None
                                  for k in ('green_B2', 'green_B3', 'fringe', 'luma_mean', 'luma_std')}
        results[name] = row
        crops = []
        for a in ('asis', 'first'):
            c = D[a][y:y + S, x:x + S]
            if c.dtype == np.uint16:
                c = (c.astype(np.float32) / 257.0 + 0.5).astype(np.uint8)
            crops.append(c[..., :3])
        gap = np.full((S, 4, 3), 255, np.uint8)
        Image.fromarray(np.concatenate([crops[0], gap, crops[1]], 1)).save(pics / ('%d-weevil-%s.png' % (n, name)))
        (pics / ('%d-weevil-%s.json' % (n, name))).write_text(json.dumps(dict(
            place=name, panels=['left: as it was (--region-recipe; no colour carry, no restoration)',
                                'right: as a first stack (colour carry, restoration)'],
            origin=[y, x], size=S, transform='the owner\'s saved edits (strehl develop --recipe), SDR sRGB, native',
            numbers=row), indent=1) + '\n')
        print(name, (y, x), json.dumps(row['first_over_asis']), 'shift', row['shift_first_on_asis'])
    pathlib.Path(res).write_text(json.dumps(results, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:4])
