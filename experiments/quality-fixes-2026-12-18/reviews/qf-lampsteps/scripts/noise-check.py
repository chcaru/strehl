"""qf-review-lampsteps: check the noise-matched route on one frame, independently of the route.

    python -I noise-check.py <original .straw> <noise-matched copy .straw> <gain of site 0..3, four values>

Restores and decodes both (rawpy, raw_image_visible copied inside the context). Per site, over photosites with the
original between black + 20 and KEEP, the residual r = new - (g (old - 512) + 512) must have mean about 0 and
variance A g S (1 - g) + R2 (1 - g^2) + 1/12 (rounding), in bins of S = old - 512. Prints measured against
predicted per bin. Failing input: the lane's route (no added noise) gives variance of about 1/12 in every bin.
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-lampsteps/scripts')
import importlib  # noqa: E402

rc = importlib.import_module('route-check')
A, R2, KEEP = 0.4, (0.4 * 3.3) ** 2, 512 + 0.95 * (15360 - 512)


def main():
    old, _ = rc.decode(sys.argv[1], 'C:/strehl-scratch/impl/qf-review-lampsteps/tmp')
    new, _ = rc.decode(sys.argv[2], 'C:/strehl-scratch/impl/qf-review-lampsteps/tmp')
    gains = [float(x) for x in sys.argv[3:7]]
    for site, (sy, sx) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        g = gains[site]
        o, n = old[sy::2, sx::2].ravel(), new[sy::2, sx::2].ravel()
        s = o - 512
        ok = (s > 20) & (o < KEEP)
        r = n[ok] - (g * s[ok] + 512)
        line = []
        for lo, hi in ((20, 100), (100, 400), (400, 1600), (1600, 6000), (6000, 14000)):
            b = (s[ok] >= lo) & (s[ok] < hi)
            if b.sum() < 1000:
                continue
            sm = s[ok][b].mean()
            pred = A * g * sm * (1 - g) + R2 * (1 - g * g) + 1 / 12
            line.append('S %d..%d: mean %+.3f var %.2f pred %.2f' % (lo, hi, r[b].mean(), r[b].var(), pred))
        print('site %d (g %.4f): %s' % (site, g, '; '.join(line)))


if __name__ == '__main__':
    main()
