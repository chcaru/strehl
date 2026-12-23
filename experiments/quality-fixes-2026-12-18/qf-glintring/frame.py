"""Whole frame: what an arm changes against the default, and where.   python frame.py <subject> <arm> [<arm> ...]

outside   samples that differ where the layer's mask is 0 (must be none), and the same count for masked samples (must not be none).
ring      pixels under the mask and outside the grown core: the median light and the median fine part (green less its Gaussian
          of 1.5 px, magnitude), over the default's; the null is the 24 px outside the mask, where all agree.
dark, light  tiles of 32 px where the arm's mean green falls or rises most against the default, beside their body level:
          the places to look at first.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

G = pathlib.Path('G:/strehl-work/qf-glintring')


def main(name, *arms):
    s = json.load(open(G / 'scan' / (name + '.json')))
    d = json.load(open(s['dump'] + '.json'))
    rd = lambda n: np.fromfile(s['dump'] + '-%s.f32' % n, np.float32).reshape(d['h'], d['w'])      # noqa: E731
    up = lambda v: np.kron(v, np.ones((2, 2), bool))      # noqa: E731
    mask, core = rd('mask'), nd.maximum_filter(rd('core'), 3)
    un, ring, near = up(mask > 0), up((mask > .5) & (core <= 0)), up((mask <= 0) & (nd.maximum_filter(mask, 25) > 0))
    a = np.array(tifffile.memmap(s['arms']['default']))
    fine = lambda g: np.abs(g - nd.gaussian_filter(g, 1.5))      # noqa: E731
    med = lambda g: [float(np.median(v[k])) for k in (ring, near) for v in (g, fine(g))]      # noqa: E731
    A = med(a[..., 1])
    tile = lambda g: g[:6336 // 32 * 32].reshape(198, 32, 297, 32).mean((1, 3))      # noqa: E731
    ta, body = tile(a[..., 1]), np.median(a[..., 1][:6336].reshape(198, 32, 297, 32).swapaxes(1, 2).reshape(198, 297, -1), -1)
    res = {'masked, share of the frame': round(float(un.mean()), 4), 'ring, share': round(float(ring.mean()), 4)}
    for n in arms:
        b = np.array(tifffile.memmap(s['arms'][n]))
        diff = (a.view(np.uint32) != b.view(np.uint32)).any(-1)
        B = med(b[..., 1])
        t = tile(b[..., 1]) - ta
        rel = t / np.maximum(body, .01)
        o = np.argsort(rel.ravel())
        at = lambda i: [int(i % 297) * 32 + 16, int(i // 297) * 32 + 16, round(float(rel.ravel()[i]), 3), round(float(body.ravel()[i]), 3)]      # noqa: E731
        res[n] = {'px that differ outside the mask': int((diff & ~un).sum()), 'under it': int((diff & un).sum()),
                  'ring light, fine part; null light, fine part, over the default': [round(x / max(y, 1e-9), 3) for x, y in zip(B, A)],
                  'tiles most darkened (x, y, change over body, body)': [at(i) for i in o[:6]], 'most lightened': [at(i) for i in o[::-1][:6]]}
        del b
    (G / 'measure').mkdir(exist_ok=True)
    json.dump(res, open(G / 'measure' / (name + '-frame.json'), 'w'), indent=1)
    print(name, json.dumps(res, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
