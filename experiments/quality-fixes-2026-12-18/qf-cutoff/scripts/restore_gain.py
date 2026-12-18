"""Lane qf-cutoff: how hard each close-up render's restoration lifts the fine bands, at the club and the pronotum.

    python -I restore_gain.py <out.txt> "<label>=<restored render dir>|<unrestored render dir>" ...

The qh-shadow review's measure (reviews/qh-shadow/scripts/restore_gain.py, its places and bands; its band_power copied
from qh-shadow/scripts/shadow.py): per 96 px tile of a region, sqrt(P restored / P unrestored) of green clipped at
0.5, by band; the median over tiles whose unrestored level is over 0.02. The two renders of a pair share their frames
and alignment (the same map), so the ratio is the restoration's own lift.

Control first (run with CONTROL=1 in the environment): a pair of one master with itself reads 1.000 in every band,
and the master against itself blurred by a 0.6 px Gaussian reads under 1 in the fine bands (the measure sees a
softer picture).
"""
import os
import sys

import numpy as np
import tifffile

PLACES = {'club': (1450, 1930, 1450, 2410), 'pronotum': (3400, 3880, 5050, 5530)}
BANDS = [(0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.45)]


def hann2(h, w):
    return np.outer(np.hanning(h), np.hanning(w))


def freq_grid(h, w):
    return np.hypot(np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :])


def band_power(t, lo, hi):
    t = t - t.mean()
    win = hann2(*t.shape)
    p = np.abs(np.fft.fft2(t * win)) ** 2 / (win ** 2).sum()
    f = freq_grid(*t.shape)
    m = (f >= lo) & (f < hi)
    return float(p[m].mean())


def gains(a, b, region):
    x0, x1, y0, y1 = region
    g = []
    for y in range(y0, y1 - 96 + 1, 96):
        for x in range(x0, x1 - 96 + 1, 96):
            ta = np.minimum(np.asarray(a[y:y + 96, x:x + 96, 1], np.float64), 0.5)
            tb = np.minimum(np.asarray(b[y:y + 96, x:x + 96, 1], np.float64), 0.5)
            if tb.mean() < 0.02:
                continue
            g.append([np.sqrt(band_power(ta, lo, hi) / band_power(tb, lo, hi)) for lo, hi in BANDS])
    return len(g), np.median(g, 0)


def blur(img, sigma):
    from scipy.ndimage import gaussian_filter
    out = np.array(img, np.float64)
    out[..., 1] = gaussian_filter(out[..., 1], sigma)
    return out


def main():
    out = open(sys.argv[1], 'w', encoding='utf-8')

    def say(s):
        print(s, flush=True)
        out.write(s + '\n')

    say('bands %s' % BANDS)
    for item in sys.argv[2:]:
        lab, pair = item.split('=', 1)
        ra, rb = pair.split('|', 1)
        A = tifffile.memmap(os.path.join(ra, 'master.tiff'))
        B = tifffile.memmap(os.path.join(rb, 'master.tiff'))
        if os.environ.get('CONTROL') == '1':
            for reg, r in PLACES.items():
                x0, x1, y0, y1 = r
                sub = np.asarray(B[y0 - 8:y1 + 8, x0 - 8:x1 + 8, :3], np.float64)
                shifted = (8, 8 + (x1 - x0), 8, 8 + (y1 - y0))
                n, same = gains(sub, sub, shifted)
                n, soft = gains(blur(sub, 0.6), sub, shifted)
                say('CONTROL %s %s identity %s blur0.6 %s (tiles %d)' % (
                    lab, reg, np.round(same, 3).tolist(), np.round(soft, 3).tolist(), n))
            continue
        for reg, r in PLACES.items():
            n, g = gains(A, B, r)
            say('%s %s tiles %d median gain %s' % (reg, lab, n, np.round(g, 3).tolist()))


if __name__ == '__main__':
    main()
