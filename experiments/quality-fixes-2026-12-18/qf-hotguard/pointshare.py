"""The least a lens can put on the photosites beside: the share of light.py for one white point of light, by diffraction alone.   python pointshare.py

The point is moved over the site in steps of a tenth of a px; the four-shot means are formed as a group forms them. Counted only where the
site stands over its second largest same-colour neighbour by a tenth of its own excess in all four shots (a weaker one than the finder needs).
A group whose shots slipped is computed too.
Cutoffs in cycles a px at the sensor: the Sternocera's (0.485, 0.544, 0.626), then a lens so sharp that they are 1.0, 1.5 and 2 times as high."""
import numpy as np
from scipy.special import j1

import light

SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]
N, S = 9, 5                                                  # photosites read, samples a px


def psf(r, cut):
    v = np.pi * cut * np.maximum(r, 1e-6)
    return (2 * j1(v) / v) ** 2


o = (np.arange(N * S) + .5) / S - N / 2                      # sample places about the site's middle, in px
CASES = {'as the camera moves it': SEQ, 'two shots at one place': [(0, 0), (1, 0), (0, 0), (0, -1)], 'three shots at one place': [(0, 0), (0, 0), (0, 0), (0, -1)], 'no step at all': [(0, 0)] * 4}
for case, SEQ in CASES.items():
  for scale in (1, 1.5, 2):
    cut = [c * scale for c in (.485, .544, .626)]
    for name, green, own in (('red', False, 0), ('green', True, 1), ('blue', False, 2)):
        best = []
        for py in np.arange(-.5, 1.51, .1):
            for px in np.arange(-1.5, .51, .1):              # the four places the site reads lie at (0..1, -1..0)
                p = np.zeros((1, 4, N, N), np.float32)
                for k, (sy, sx) in enumerate(SEQ):
                    r = np.hypot(o[:, None] + sy - py, o[None] + sx - px)
                    f = [psf(r, c).reshape(N, S, N, S).mean((1, 3)) for c in cut]
                    for y in range(N):
                        for x in range(N):
                            dy, dx = y - 4, x - 4
                            if own == 1:
                                c = 1 if (dy + dx) % 2 == 0 else (0 if dy % 2 == 0 else 2)
                            else:
                                c = 1 if (dy + dx) % 2 else (own if dy % 2 == 0 else 2 - own)
                            p[0, k, y, x] = f[c][y, x] * 1e5
                ring = np.sort(np.stack([p[0, :, 4 + a, 4 + b] for a, b in (light.GR if green else light.RB)], 1), 1)
                e = p[0, :, 4, 4] - np.median(ring, 1)
                if ((p[0, :, 4, 4] - ring[:, 6]) > .1 * e).all() and (e > 0).all():
                    m = p.mean(1)[0]
                    base = [np.median([m[4 + a, 4 + b] for a, b in light.surround(green, dy, dx)]) for dy, dx in light.BESIDE]
                    b = np.sort([m[4 + dy, 4 + dx] - q for (dy, dx), q in zip(light.BESIDE, base)])
                    best.append((b[1] + b[2]) / 2 / (m[4, 4] - np.median([m[4 + a, 4 + c] for a, c in (light.GR if green else light.RB)])))
        print('%-24s cutoffs x%.1f %-5s places %4d share least %s median %s' % (case, scale, name, len(best), *(np.round([np.min(best), np.median(best)], 2) if best else ('-', '-'))))
