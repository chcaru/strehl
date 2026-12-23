"""A smaller or softer ring, made from two finished masters without a render.   python replay.py <subject> <form> OUT.tiff

M = D + w (R - D), where D is the default's master, R the one with STREHL_GLINT_LAYER_RING=layer, and w falls with the distance
from the layer's grown core (master px, round):
    hard<r>      1 to r px, 0 beyond
    soft<a>-<b>  1 to a px, falling as a raised cosine to 0 at b px
Under the core D and R agree but for the restoration. Approximate: the engine would restore and smooth the blended ring itself, not
blend two finished ones; the picture outside the mask stays D's bytes. The control `soft99-100` must give R back."""
import json
import pathlib
import shutil
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

G = pathlib.Path('G:/strehl-work/qf-glintring')


def main(name, form, out):
    s = json.load(open(G / 'scan' / (name + '.json')))
    d = json.load(open(s['dump'] + '.json'))
    core = np.fromfile(s['dump'] + '-core.f32', np.float32).reshape(d['h'], d['w'])
    grown = np.kron(nd.maximum_filter(core, 3) > 0, np.ones((2, 2), bool))
    r = nd.distance_transform_edt(~grown).astype(np.float32)
    a, b = (float(form[4:]),) * 2 if form.startswith('hard') else (float(v) for v in form[4:].split('-'))
    w = (r <= a).astype(np.float32) if a == b else .5 + .5 * np.cos(np.pi * np.clip((r - a) / (b - a), 0, 1))
    shutil.copyfile(s['arms']['default'], out)
    m = tifffile.memmap(out, mode='r+')
    R = tifffile.memmap(s['arms']['ring'])
    for y in range(0, m.shape[0], 256):
        D, t = np.array(m[y:y + 256]), np.array(R[y:y + 256])
        k = w[y:y + 256, :, None]
        m[y:y + 256] = np.where(k >= 1, t, np.where(k > 0, D + k * (t - D), D))
    m.flush()


if __name__ == '__main__':
    main(*sys.argv[1:])
