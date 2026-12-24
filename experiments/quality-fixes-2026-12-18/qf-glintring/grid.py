"""A pattern of single pixels (a 2 px weave, as when the four shots or the layer's four sites disagree).   python grid.py <subject> <arm> [...]

Per tile of 16 px that is at least a quarter under the layer's mask, on the square root of the green: the strength of the three
patterns that alternate pixel by pixel (along x, along y, both), each the tile's mean of the alternating sum of the value less its
3 x 3 mean, over the tile's level. Counted: tiles over 1 %, and tiles where an arm is over 1 % and more than twice the default, or
the other way round. Control: a 2 % weave planted into the default in 200 of the tiles."""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

G = pathlib.Path('G:/strehl-work/qf-glintring')


def weave(v):
    v = np.sqrt(np.maximum(v, 0) + 1e-3)
    d = v - nd.uniform_filter(v, 3)
    y, x = np.mgrid[:16, :16]
    t = lambda a, s: np.einsum('iyjx,yx->ij', a.reshape(396, 16, 594, 16).astype(np.float64), s) / 256      # noqa: E731
    return np.max([np.abs(t(d, s)) for s in (1 - 2. * (x % 2), 1 - 2. * (y % 2), 1 - 2. * ((x + y) % 2))], 0) / t(v, np.ones((16, 16)))


def main(name, *arms):
    s = json.load(open(G / 'scan' / (name + '.json')))
    d = json.load(open(s['dump'] + '.json'))
    m = np.fromfile(s['dump'] + '-mask.f32', np.float32).reshape(d['h'], d['w'])
    k = (m > 0).reshape(396, 8, 594, 8).mean((1, 3)) > .25
    a = np.array(tifffile.memmap(s['arms']['default'])[..., 1])
    A = weave(a)
    print(name, 'tiles', int(k.sum()), 'default over 1 %%: %d' % (A[k] > .01).sum())
    q = np.random.default_rng(1).permutation(np.flatnonzero(k & (A < .003)))[:200]
    for i in q:
        y, x = i // 594 * 16, i % 594 * 16
        a[y:y + 16, x:x + 16] *= 1 + .04 * (1 - 2. * (np.arange(16) % 2))
    print('  control: planted 200, found', int((weave(a).ravel()[q] > .01).sum()))
    for n in arms:
        B = weave(np.array(tifffile.memmap(s['arms'][n])[..., 1]))
        new, gone = k & (B > .01) & (B > 2 * A), k & (A > .01) & (A > 2 * B)
        o = np.argsort(-(B * new).ravel())[:5]
        print('  %-8s over 1 %%: %d, new %d, gone %d, worst new' % (n, (B[k] > .01).sum(), new.sum(), gone.sum()), [(int(i % 594) * 16 + 8, int(i // 594) * 16 + 8, round(float(B.ravel()[i]), 3)) for i in o])


main(*sys.argv[1:])
