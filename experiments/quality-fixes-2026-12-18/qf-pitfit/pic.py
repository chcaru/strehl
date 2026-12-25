"""A fold of a kept window as the upright picture [row, column, red green blue] in DN, and its mask."""
import json
import pathlib

import numpy as np

G = pathlib.Path('G:/strehl-work/qf-pitfit')
REF = pathlib.Path('G:/strehl-work/qf-pitdiscs/ref')
CORNER = dict(beetle=(3072, 2560), scarab=(3584, 3916), dragonfly=(1536, 1576))      # upright, master px, of the kept rectangle
INSIDE = dict(beetle=300, scarab=300, dragonfly=684)                                   # px from the cut edges that count


def fold(name, on='processor'):
    d = G / 'folds' / name
    about = json.load(open(d / 'fold.json'))
    w, h = about['size']
    planes = np.fromfile(d / f'light-{on}.f32', '<f4').reshape(-1, h, w)
    out = np.empty((2 * h, 2 * w, 3), np.float32)
    for p, (dx, dy, c) in zip(planes, about['sites']):
        out[dy::2, dx::2, c] = p
    return np.rot90(out)


def mask(name):
    """On the merge's grid, as the window's file lies."""
    d = G / 'folds' / name
    w, h = json.load(open(d / 'fold.json'))['size']
    return np.fromfile(d / 'pits-processor.f32', '<f4').reshape(h, w)


def inner(a, w):
    n = INSIDE[w] // (1 if a.ndim == 3 else 2)
    return a[n:-n, n:-n]
