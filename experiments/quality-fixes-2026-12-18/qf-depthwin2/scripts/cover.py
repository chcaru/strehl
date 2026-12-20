"""qf-depthwin2: an evaluation, never a mask input. How much of a full window's change lies in a confined mask.

    python -I cover.py <today master> <full-window master> <mask-acts.npz> [mask-core.npz]

Glare removed: pixels where the full window's luma is under 0.8 of today's and today's luma is over 0.005 (white
1.0), then 8-connected components of 1000 px or more (the reviewer's glare-set rule). Prints the set's size and the
share of its pixels (and of its removed light, sum of today - window) inside each mask; the masks' frame share.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def luma(p):
    m = tifffile.memmap(p, mode='r')
    y = np.empty(m.shape[:2], np.float32)
    for r in range(0, m.shape[0], 512):
        y[r:r + 512] = np.asarray(m[r:r + 512]).astype(np.float32) @ LUMA
    return y


yt, yw = luma(sys.argv[1]), luma(sys.argv[2])
gone = (yw < 0.8 * yt) & (yt > 0.005)
lab, n = ndi.label(gone, structure=np.ones((3, 3)))
sz = np.bincount(lab.ravel())
big = sz >= 1000
big[0] = False
glare = big[lab]
light = np.where(glare, yt - yw, 0)
print('glare removed by the full window: %d px (%.4f of the frame) in %d components; light %.1f' % (
    glare.sum(), glare.mean(), big.sum(), light.sum()))
for p in sys.argv[3:]:
    z = np.load(p)
    sh = tuple(z['shape'])
    m = np.unpackbits(z['mask'])[:sh[0] * sh[1]].reshape(sh).astype(bool)
    print('%s: %.4f of the frame; holds %.3f of the glare pixels, %.3f of its light' % (
        p, m.mean(), (glare & m).sum() / max(glare.sum(), 1), light[m].sum() / max(light.sum(), 1e-9)))
