"""How thick are the unjoined black pieces? The radius of the largest disc a piece holds, for every piece over 5000 px.

    python thick.py        eight pictures; where a hand outline fits, skin says the piece's share inside it
"""
import cv2
import numpy as np

import arms as A
import common as K

for s in [*K.SUBJ, *K.HELD]:
    b = np.load(K.S / 'prep' / (s + '-m.npy')) >= 1
    n, lab, area, j = A.parts(s, b)
    d = cv2.distanceTransform(cv2.copyMakeBorder(b.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5)[1:-1, 1:-1]
    o = np.argsort(d.ravel())
    r = np.zeros(n)
    r[lab.ravel()[o]] = d.ravel()[o]
    h = {'stern': 'stern', 'sternB': 'stern', 'jav': 'jav', 'u3hs': 'jav'}.get(s)
    t = K.up(np.load(K.S / 'prep' / (h + '-hand.npy')), 8) if h else None
    print(s, 'all unjoined: largest radius under 5000 px of area %.0f' % r[~j & (area < 5000) & (np.arange(n) > 0)].max())
    for i in np.argsort(-r):
        if i and not j[i] and (area[i] > 5000) and r[i] > 14:
            y, x = np.nonzero(lab == i)
            print('   radius %5.1f area %7d at %5d %5d' % (r[i], area[i], x.mean(), y.mean()), '' if t is None else 'skin %.2f' % t[lab == i].mean(), flush=True)
