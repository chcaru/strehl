"""Do the photosites beside a place that stands out in one group see it too?   python light.py NAME=SCAN.npz,GLINTS.npz [...] [--dump OUT.npz]

Two populations, group by group: places that stand out in ONE of the eight groups (light, but for a few weak or late sites) and sites that stand
out in five or more and are no false find (`FALSE`: their neighbours are clipped, or the dark set denies them). For each entry, of means over the
group's four shots, which do not depend on the order of the shots:
  own    the site's excess over the median of its eight same-colour neighbours; the ring's own spread is not used
  beside for each of the four photosites that touch it: its excess over the median of its colour's photosites two and three px from the site,
         brought to the site's colour by the ratio of the two surroundings, or by the lamp's where that is more (after the review; LAMP = none
         gives the ratio of the surroundings alone); the second largest and the second least of the four averaged
  sigma  of `beside` by the injected noise model
  clip   whether any photosite within two px reads over 0.95 of the range in a shot
The share beside / own is about one half and more for light and zero for a hot site."""
import os
import sys

import numpy as np

RB = [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
GR = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]
G, R0, CLIP = .404, 1.334, .95 * (15360 - 512)
var = lambda v: G * np.maximum(v, 0) + R0 ** 2      # noqa: E731
# What white gives R, G, B: one over the as-shot gains of every capture here, 1.7842, 1, 2.5732.
LAMP = None if os.environ.get('LAMP') == 'none' else (1 / 1.7842, 1., 1 / 2.5732)
BESIDE = [(0, -1), (0, 1), (-1, 0), (1, 0)]


def surround(green, dy, dx):
    """The photosites of the colour at (dy, dx) two to three px from the site: twelve for a red or blue site's greens, six for a green's."""
    far = [(y, x) for y in range(-3, 4) for x in range(-3, 4) if 4 <= y * y + x * x <= 9 and (y + x) % 2]
    if not green:
        return far
    return [(y, x) for y, x in far if (y % 2) == (dy % 2)]


def read(p, green, red=False):
    """p: n, 4, 9, 9. own, level, beside, its sigma, clip, and the four."""
    m = p.astype(np.float32).mean(1)
    ring = np.stack([m[:, 4 + y, 4 + x] for y, x in (GR if green else RB)], 1)
    level = np.median(ring, 1)
    own = m[:, 4, 4] - level
    b, s = [], []
    for dy, dx in BESIDE:
        base = np.median(np.stack([m[:, 4 + y, 4 + x] for y, x in surround(green, dy, dx)], 1), 1)
        k = (np.maximum(level, 0) + R0) / (np.maximum(base, 0) + R0)
        if LAMP:
            # `red`: the site is red, or a green one with red beside it in its row
            own_c = 1 if green else (0 if red else 2)
            their = 1 if not green else (0 if red == (dy == 0) else 2)
            k = np.maximum(k, LAMP[own_c] / LAMP[their])
        b.append((m[:, 4 + dy, 4 + dx] - base) * k)
        s.append(np.sqrt(var(base) / 4 * 1.2) * k)
    b, s = np.sort(np.stack(b, 1), 1), np.sort(np.stack(s, 1), 1)
    near = p[:, :, 2:7, 2:7]
    return own, level, (b[:, 1] + b[:, 2]) / 2, s.mean(1) * .6, near.max((1, 2, 3)) >= CLIP, b


def both(p, x, y):
    g = (x + y) % 2 == 1
    row = y % 2 == 0                                         # rows with red photosites
    out = [np.empty(len(p), np.float32) for _ in range(4)] + [np.zeros(len(p), bool), np.empty((len(p), 4), np.float32)]
    for k in (True, False):
        for e in (True, False):
            w = (g == k) & (row == e)
            if w.any():
                for o, v in zip(out, read(p[w], k, e)):
                    o[w] = v
    return out + [g]


if __name__ == '__main__':
    q = [0, 1, 5, 25, 50, 75, 95, 99, 99.9, 100]
    keep = {}
    for a in sys.argv[1:]:
        if '=' not in a:
            continue
        name, f = a.split('=')
        z, c = (np.load(v) for v in f.split(','))
        r = z['rows']
        x, y = r[:, 1].astype(int), r[:, 2].astype(int)
        n = z['count'][np.searchsorted(z['key'], y.astype(np.int64) * 9504 + x)]
        own, level, beside, sg, clip, four, green = both(c['p'], x, y)
        ok = np.isfinite(own) & (x >= 4) & (y >= 4) & (x < 9500) & (y < 6332)
        share = beside / own
        print('==', name, 'entries', len(r), 'one group', (n == 1).sum(), 'five or more', (n >= 5).sum(), 'with clipped neighbours', (clip & (n == 1)).sum(), (clip & (n >= 5)).sum())
        for label, k in (('one group, not clipped', (n == 1) & ~clip), ('five or more, not clipped', (n >= 5) & ~clip)):
            for col, g in (('green', green), ('red, blue', ~green)):
                for lo, hi in ((0, 20), (20, 60), (60, 1e9)):
                    w = k & g & ok & (own >= lo) & (own < hi)
                    if w.sum():
                        print('%-26s %-9s own %3d to %-5g %6d  share %s' % (label, col, lo, min(hi, 99999), w.sum(), np.percentile(share[w], q).round(2).tolist()))
        keep.update({name + '_' + k: v for k, v in dict(n=n, own=own, level=level, beside=beside, sg=sg, clip=clip, green=green, x=x, y=y, g=r[:, 0], ok=ok).items()})
    if '--dump' in sys.argv:
        np.savez_compressed(sys.argv[-1], **keep)
