"""Where the rule makes smooth places of the animal much brighter or darker than the default: candidates for patches like the yellow one.   python -B lifted.py <off master> <on master>

Blocks of 16 px, their median light (single bright grains do not count), over 2 DN of green in the brighter of the two; clusters of 4 blocks or more whose light changes by over a half.
It only finds places to look at: haze that goes away and texture's own light that comes back are found too.
"""
import sys

import cv2
import numpy as np
import tifffile

PER = 7.2743e-5         # master's green for one DN (qf-javanicahunt)


def med(p):
    m = tifffile.memmap(p, mode='r')
    h, w = m.shape[0] // 16, m.shape[1] // 16
    return np.concatenate([np.median(np.asarray(m[i * 16:(i + 9) * 16, :w * 16, 1], np.float32)[:min(9, h - i) * 16].reshape(-1, 16, w, 16), (1, 3)) for i in range(0, h, 9)]) / PER


a, b = med(sys.argv[1]), med(sys.argv[2])
ok = np.maximum(a, b) > 2
for n, k in (('brighter', b > 1.5 * np.maximum(a, 1)), ('darker', a > 1.5 * np.maximum(b, 1))):
    c, lab, st, ce = cv2.connectedComponentsWithStats((k & ok).astype(np.uint8), connectivity=8)
    o = sorted(((int(st[i, 4]), int(ce[i][0] * 16), int(ce[i][1] * 16), float(np.median(a[lab == i])), float(np.median(b[lab == i]))) for i in range(1, c) if st[i, 4] >= 4), reverse=True)
    print('%s by over a half: %d blocks of %d, %d clusters of 4 or more' % (n, (k & ok).sum(), ok.sum(), len(o)))
    for q in o[:16]:
        print('   %4d blocks at %d,%d: green %.1f -> %.1f DN' % q)
