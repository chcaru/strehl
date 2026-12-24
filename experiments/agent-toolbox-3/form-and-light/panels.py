"""Two panels.

    python panels.py forms     five animals: picture, facing (as colour), a lamp on the bare surface, shelter   -> out/form-all.jpg
    python panels.py balls     five animals gathered by facing, and how much of their light facing explains     -> out/balls.jpg, balls.json"""
import json
import sys

import numpy as np
from scipy import ndimage as nd

from form import facings, form, gather, shelter, spread, way
from kit import OUT, Y, cv2, picture, row, save, show

NAMES = ['st', 'ggs', 'gw', 'gs', 'p1']


def cells(name, m):
    a = cv2.resize(picture(name), m.shape[::-1], interpolation=cv2.INTER_AREA)
    return a, np.log2(.35 / np.percentile(a.max(-1), 97))      # each animal at its own exposure: these panels compare no arms


def forms():
    o = []
    for name in NAMES:
        F = form(name)
        n, m = F['n'], F['m']
        a, ev = cells(name, m)
        r = row([show(a, ev), (n * .5 + .5) * m[..., None], np.clip(n @ way(45, 135), 0, 1) * m, shelter(F['z'], m) * m])
        o.append(cv2.resize(r, (1600, round(r.shape[0] * 1600 / r.shape[1])), interpolation=cv2.INTER_AREA))
    save(f'{OUT}/form-all.jpg', np.vstack(o))


def balls():
    o, res = [], {}
    for name in NAMES:
        F = form(name)
        m = F['m']
        er = nd.binary_erosion(m, iterations=2)
        a, ev = cells(name, m)
        lg = np.log2(np.maximum(a @ Y, 1e-6))
        b, d = gather(a, F['n'], er * 1., 1.5)
        ok = facings()[1] & (d > d.max() * 2e-4)
        yy, xx = np.mgrid[:m.shape[0], :m.shape[1]]
        h = (yy // 12 + xx // 12) % 2 == 0      # gathered from half of the blocks of 12 cells, tested on the other half

        def share(n):
            p = spread(gather(lg, n, er & h, 1.5)[0], n)
            q = er & ~h
            return float(1 - ((lg - p)[q] ** 2).mean() / lg[q].var())
        n = F['n']
        res[name] = dict(as_it_is=share(n), head_to_tail=share(n[::-1] * [1, -1, 1]), left_to_right=share(n[:, ::-1] * [-1, 1, 1]), moved_40_cells=share(np.roll(n, (40, 40), (0, 1))))
        print(name, {k: round(v, 2) for k, v in res[name].items()})
        o.append(cv2.resize(show(b, ev) * ok[..., None], (330, 330), interpolation=cv2.INTER_NEAREST))
    save(f'{OUT}/balls.jpg', row(o))
    json.dump(res, open('balls.json', 'w'), indent=1)


dict(forms=forms, balls=balls)[sys.argv[1]]()
