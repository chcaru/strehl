"""Do the tiles of kit 2 change the picture?   python tiles-same.py STACK   (three steps, the same window with two tile sizes)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit2'))
import hand                                                                                             # noqa: E402

for box, k in (((0, 0, 9504, 6336), 8), ((4100, 2700, 1400, 1000), 1)):
    o = []
    for T in (192, 4096):
        hand.TILE = T
        hand._cache.clear()
        hand._size[0] = 0
        p = hand.open_stack(sys.argv[1])
        q = p.detail(60, 1.5).lamp(135, 45, 1).detail(12, 1.4).glow(40, .3, -2)
        o.append(q.shown.at(hand.Win(*box, k)).copy())
    d = np.abs(o[0] - o[1])
    print('k %d: largest difference %.4f codes, mean %.6f' % (k, d.max(), d.mean()))
