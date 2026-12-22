"""All lost blocks of the picture against as many held ones: does the finish lie on the least light of all planes?

    python leastall.py <kept folder>
For each block: the share of its pixels whose green light (1 px blur) lies within 0.25 stops of the least light less the block's own
median difference, and that median. In a held block the finish has its own texture, so few pixels lie on one offset.
"""
import sys

import cv2
import numpy as np

F = sys.argv[1]
J = np.load(F + '/judge.npz')
m, low = np.load(F + '/finish.npy', mmap_mode='r'), np.load(F + '/low.npy', mmap_mode='r')
u, k, L = J['use'], J['kept'], J['L']
rng = np.random.default_rng(1)
lost = np.argwhere(u & (k < .3) & (L < 100))
held = np.argwhere(u & (k > .9) & (L < 100))
held = held[rng.choice(len(held), len(lost), replace=False)]
for n, w in (('lost', lost), ('held', held)):
    s, d = [], []
    for y, x in w:
        a = np.s_[max(y * 16 - 4, 0):y * 16 + 20, max(x * 16 - 4, 0):x * 16 + 20]
        g = cv2.GaussianBlur(np.asarray(m[a][..., 1]) / 7.2743e-5, (0, 0), 1)
        q = np.log2(np.maximum(g, .5) / np.maximum(low[a][..., 1].astype(np.float32), .5))
        d.append(np.median(q))
        s.append((np.abs(q - d[-1]) < .25).mean())
    print(n, len(w), 'blocks; share of pixels on the least light, quartiles', np.percentile(s, (25, 50, 75)).round(2), '; offset in stops', np.percentile(d, (25, 50, 75)).round(2))
