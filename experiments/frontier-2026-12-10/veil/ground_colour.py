"""Veil lane: the colour of the ground against the colour of the scene's light.

  python ground_colour.py <extract dir> <plane> [<plane> ...]

A lens veil is the scene's light spread out, so it carries the flux-weighted colour of the scene
(raw R/G, B/G of the HDR frame mean, or of the scene near the spot for a short-range veil). Light
the ground itself returns carries the lamp's colour times the ground's. The two differ strongly
when the subject is coloured (the green scarab's raw B/G is about a third of a neutral's).

Per plane, on block-8 means of the half-res planes (16 x 16 photosites a sample):
  - the frame's HDR mean R, G, B and their ratios (the far veil's colour);
  - "ground" blocks: G under GROUND_MAX x the frame's 2nd percentile, and at least FAR blocks from
    any block over SUBJECT x that percentile (the subject, its defocused light and its glow);
  - the ground's R, G, B (medians and means), per distance ring from the subject.
Prints a table; returns nothing else. The neutral reference is printed by wb.py.
"""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

GROUND_MAX = 2.5
SUBJECT = 4.0
RINGS = [(4, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 400)]

d = pathlib.Path(sys.argv[1])


def b8(a):
    h, w = a.shape[-2:]
    return a[..., :h // 8 * 8, :w // 8 * 8].reshape(a.shape[:-2] + (h // 8, 8, w // 8, 8)).mean((-3, -1))


for plane in map(int, sys.argv[2:]):
    base = b8(np.load(d / ('p%03d-base.npy' % plane)))
    hp = d / ('p%03d-hdr.npy' % plane)
    hdr = b8(np.load(hp)) if hp.exists() else base
    g = base[1]
    floor = np.percentile(g, 2)
    subject = g > SUBJECT * floor
    dist = ndi.distance_transform_edt(~subject)
    ground = (g < GROUND_MAX * floor)
    m = hdr.reshape(3, -1).mean(1)
    print('plane %d: floor (2nd pct) %.2f DN; subject share %.3f; frame HDR mean R/G/B %.1f %.1f %.1f  R/G %.3f  B/G %.3f'
          % (plane, floor, subject.mean(), m[0], m[1], m[2], m[0] / m[1], m[2] / m[1]))
    sm = hdr[:, subject].mean(1)
    print('   subject blocks mean R/G %.3f B/G %.3f' % (sm[0] / sm[1], sm[2] / sm[1]))
    print('   ring (blocks)   n     R      G      B     R/G    B/G    (means; medians of G in brackets)')
    for lo, hi in RINGS:
        sel = ground & (dist >= lo) & (dist < hi)
        if sel.sum() < 50:
            continue
        r, gg, b = (base[c][sel].mean() for c in range(3))
        print('   %3d-%3d  %6d  %5.2f  %5.2f  %5.2f   %.3f  %.3f   [%.2f]' % (lo, hi, sel.sum(), r, gg, b, r / gg, b / gg, np.median(base[1][sel])))
