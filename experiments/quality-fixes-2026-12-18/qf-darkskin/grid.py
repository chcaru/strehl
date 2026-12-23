"""The same decision taken on a grid of 4 px cells (a cell is black when all its pixels are), as a product could take it in one pass.

    python grid.py        share of the black pixels in such cells that the two grids judge differently, and which way
"""
import cv2
import numpy as np

import arms as A
import common as K

for s in [*K.SUBJ, *K.HELD]:
    b = np.load(K.S / 'prep' / (s + '-m.npy')) >= 1
    lab, skin, area, joined = A.judge(s, b)
    q = b.reshape(K.H // 4, 4, K.W // 4, 4).all((1, 3))
    n, l, st, _ = K.label(q, 4)
    g = np.zeros(n, bool)
    r = K.up(np.load(K.S / 'prep' / (s + '-inner.npy')), 8)
    g[np.unique(l[:r.shape[0], :r.shape[1]][r])] = True
    d = cv2.distanceTransform(cv2.copyMakeBorder(q.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5)[1:-1, 1:-1]
    g[np.unique(l[d >= A.THICK / 4])] = True
    small = K.up(~g[l] & q, 4)
    full = skin[lab]
    c = K.up(q, 4)
    print('%-6s black in such cells %.2f %% of the frame; given back by the grid alone %.3f %%, by full size alone %.3f %%'
          % (s, 100 * c.mean(), 100 * (small & ~full).mean(), 100 * (full & c & ~small).mean()), flush=True)
