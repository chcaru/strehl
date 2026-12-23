"""The other evidence of focus: `strehl subject`, in units of the injected noise model. Does it see the skin the key takes?

    python noisecheck.py       per 8 px cell of the hand outlines: lost skin, kept skin, ground 96 px clear; and the best single cut
"""
import cv2
import numpy as np

import common as K

for s in ('stern', 'jav'):
    e = K.to_master(s, np.log2(np.maximum(K.evidence(s)[0], 1e-3)))
    t = np.load(K.S / 'prep' / (s + '-hand.npy'))
    m = K.cells(np.load(K.S / 'prep' / (s + '-m.npy')) >= 1)
    skin = cv2.erode(t.astype(np.uint8), np.ones((13, 13), np.uint8), borderValue=1) > 0
    ground = cv2.dilate(t.astype(np.uint8), np.ones((25, 25), np.uint8)) == 0
    a, b, g = e[skin & (m >= .99)], e[skin & (m <= .01)], e[ground]
    for n, v in (('lost skin', a), ('kept skin', b), ('ground', g)):
        print('%-5s %-9s %7d cells, evidence as 2^x: 5/25/50/75/95 %% %s' % (s, n, len(v), np.percentile(v, (5, 25, 50, 75, 95)).round(2)))
    c = np.percentile(np.r_[a, g], np.arange(1, 100))
    r = [((a >= x).mean(), (g >= x).mean(), x) for x in c]
    h = max(r, key=lambda q: q[0] - q[1])
    print('      best cut 2^%.2f keeps %.2f of the lost skin and %.2f of the ground' % (h[2], h[0], h[1]))
    p = max(x for x in np.percentile(g, [99]))
    print('      at the cut that keeps 1 %% of the ground: %.2f of the lost skin' % (a >= p).mean())
