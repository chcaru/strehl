"""Lane frame-blur: what leaving smeared frames out does to the finished picture, with the controls.

  python fb_picture.py <out.json> <ref tag> <base tag> <arm tag> [<arm tag> ...]

Masters: C:/strehl-scratch/impl/review-blur/out/<tag>/master.tiff (linear). Green channel, 512 px tiles on a grid (as the
reviewer's master_rings.py). Per tile: the Hann-windowed power spectrum over the tile's mean squared (exposure-free;
a few pixels of drift between captures do not move a 512 px power spectrum), in bands B2 0.15-0.25 and B3 0.25-0.35
cycles/px, split into two orientation sectors of 45 degrees: `y` around the fy axis (detail that varies along y,
what a smear along y removes) and `x` around the fx axis (the internal control: a smear along y leaves it).

Tile classes are set once on the reference (the clean stack) before any arm is read:
- subject: mean over 0.08 of the reference's 99th-percentile tile mean;
- textured: the top quarter of subject tiles by the reference's B2 power;
- flat: the bottom tenth of subject tiles by the reference's B2 power (the flat-ROI control: there the band holds
  mostly noise).

Measures, each the median over tiles of a per-tile ratio, as amplitude (square root of power):
- `Dy`, `Dx`: arm over reference, y and x sectors, textured tiles. A smear lowers Dy; sharpening and added noise
  raise both.
- `A`: the arm's y over x power, over the reference's y over x power, textured tiles. An isotropic filter (sharpening)
  and isotropic noise leave it alone where signal dominates; a smear along y lowers it.
- `N`: arm over base, all sectors, flat tiles, as power: the noise change.
- The blind unsharp mask: the base master's green, u = g + a (g - G_1.0 g) (Gaussian sigma 1 px, chosen before
  any reading), with `a` set by bisection so that u's flat-tile B2 power over the base's equals the arm's (`N`).
  Its Dy, Dx and A are what sharpening alone gives at the arm's noise. An arm recovers detail only by what it gains
  over its matched mask.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

OUT = pathlib.Path('C:/strehl-scratch/impl/review-blur/out')
T = 512
M = 16
f = np.fft.fftfreq(T)
FX, FY = np.meshgrid(f, f)
FR = np.hypot(FX, FY)
ANG = np.degrees(np.arctan2(np.abs(FY), np.abs(FX)))
H = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
BANDS = {'B2': (0.15, 0.25), 'B3': (0.25, 0.35)}
MASK = {}
for b, (lo, hi) in BANDS.items():
    ring = (FR >= lo) & (FR < hi)
    MASK[b] = {'all': ring, 'x': ring & (ANG <= 22.5), 'y': ring & (ANG >= 67.5)}


def grid(h, w):
    return [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]


def tile_spec(t):
    mu = float(t.mean())
    p = np.abs(np.fft.fft2((t - mu) * H)) ** 2 / max(mu, 1e-9) ** 2
    return mu, {b: {k: float(p[m].sum()) for k, m in d.items()} for b, d in MASK.items()}


def spectra(tag, usm=None, only=None):
    m = tifffile.memmap(str(OUT / tag / 'master.tiff'))
    h, w = m.shape[:2]
    mus, sp = [], []
    g = grid(h, w)
    for i, (y, x) in enumerate(g):
        if only is not None and i not in only:
            mus.append(np.nan)
            sp.append({b: {k: np.nan for k in d} for b, d in MASK.items()})
            continue
        if usm is None:
            t = np.asarray(m[y:y + T, x:x + T, 1], np.float32)
        else:
            big = np.asarray(m[y - M:y + T + M, x - M:x + T + M, 1], np.float32)
            big = usm(big) if callable(usm) else big + usm * (big - gaussian_filter(big, 1.0))
            t = big[M:M + T, M:M + T]
        mu, s = tile_spec(t)
        mus.append(mu)
        sp.append(s)
    return np.array(mus), sp


def arr(sp, b, k):
    return np.array([s[b][k] for s in sp])


def classes(mus, sp):
    p99 = np.percentile(mus, 99)
    subj = mus > 0.08 * p99
    b2 = arr(sp, 'B2', 'all')
    idx = np.where(subj)[0]
    order = idx[np.argsort(b2[idx])]
    n = len(order)
    return dict(textured=order[-n // 4:], flat=order[:max(5, n // 10)], subject=idx)


def med_amp(a, b, sel):
    r = a[sel] / np.maximum(b[sel], 1e-30)
    return float(np.sqrt(np.median(r))), [float(np.sqrt(np.percentile(r, q))) for q in (25, 75)]


def measures(sp, ref, base, cls):
    out = {}
    for b in BANDS:
        dy, dyq = med_amp(arr(sp, b, 'y'), arr(ref, b, 'y'), cls['textured'])
        dx, dxq = med_amp(arr(sp, b, 'x'), arr(ref, b, 'x'), cls['textured'])
        an = (arr(sp, b, 'y') / arr(sp, b, 'x')) / (arr(ref, b, 'y') / arr(ref, b, 'x'))
        t = cls['textured']
        out[b] = dict(Dy=dy, Dy_q=dyq, Dx=dx, Dx_q=dxq, A=float(np.sqrt(np.median(an[t]))),
                      N=float(np.median(arr(sp, b, 'all')[cls['flat']] / arr(base, b, 'all')[cls['flat']])),
                      A_flat=float(np.sqrt(np.median(an[cls['flat']]))))
    return out


def main():
    outp, ref_tag, base_tag, arms = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    mus, ref = spectra(ref_tag)
    cls = classes(mus, ref)
    _, base = spectra(base_tag)
    res = dict(ref=ref_tag, base=base_tag, tiles={k: int(len(v)) for k, v in cls.items()}, arms={})
    res['arms'][base_tag] = measures(base, ref, base, cls)
    res['arms'][ref_tag] = measures(ref, ref, base, cls)
    for tag in arms:
        if tag.startswith('@'):
            # controls on the measure itself: @yblur:<tag> a [1 2 1]/4 blur along y; @usm:<tag>:<a> the mask
            kind, src = tag[1:].split(':', 1)
            if kind == 'yblur':
                fn = lambda b: 0.25 * np.roll(b, 1, 0) + 0.5 * b + 0.25 * np.roll(b, -1, 0)
            else:
                src, a = src.split(':')
                fn = (lambda a: lambda b: b + a * (b - gaussian_filter(b, 1.0)))(float(a))
            _, sp = spectra(src, usm=fn)
            res['arms'][tag] = measures(sp, ref, base, cls)
            print(tag, json.dumps(res['arms'][tag]['B2']), flush=True)
            continue
        _, sp = spectra(tag)
        m = measures(sp, ref, base, cls)
        res['arms'][tag] = m
        # the blind unsharp mask on the base, matched to this arm's flat-tile B2 noise power
        target = m['B2']['N']
        lo, hi = 0.0, 4.0
        um = None
        if target > 1.0:
            flat = set(int(i) for i in cls['flat'])
            for _ in range(14):
                a = 0.5 * (lo + hi)
                _, us = spectra(base_tag, usm=a, only=flat)
                n = float(np.median(arr(us, 'B2', 'all')[cls['flat']] / arr(base, 'B2', 'all')[cls['flat']]))
                if n < target:
                    lo = a
                else:
                    hi = a
            a = 0.5 * (lo + hi)
            _, us = spectra(base_tag, usm=a)
            n = float(np.median(arr(us, 'B2', 'all')[cls['flat']] / arr(base, 'B2', 'all')[cls['flat']]))
            res['arms'][tag + ' / usm'] = dict(amount=a, matched_N=n, **measures(us, ref, base, cls))
        else:
            res['arms'][tag + ' / usm'] = dict(amount=0.0, note='arm noise not above base; no mask')
        print(tag, json.dumps(m['B2']), flush=True)
    pathlib.Path(outp).write_text(json.dumps(res, indent=1))
    print('written', outp)


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main()
