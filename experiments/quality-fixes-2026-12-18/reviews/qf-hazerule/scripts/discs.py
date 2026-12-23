"""The dragonfly's glint discs in the replay's arms: green in the ring 20 to 45 picture px round each glint over the same ring of the glint's own sharp plane (raws).
python -B discs.py <folder of guards' npy> <scan folder>      light"""
import glob
import re
import sys

import numpy as np

R = {0: (2688, 256, 1408, 1408), 2: (896, 896, 896, 896)}
ref = np.load(sys.argv[2] + '/refc6.npy', mmap_mode='r')
ref = ref if ref.ndim == 2 else ref[1]
yy, xx = np.mgrid[-23:24, -23:24]
ring = (np.hypot(yy, xx) >= 10) & (np.hypot(yy, xx) <= 22.5)
for X, Y, r in ((6772, 1247, 0), (7819, 1412, 0), (2451, 2035, 2)):
    x, y = X // 2, Y // 2
    c = float((np.asarray(ref[y - 23:y + 24, x - 23:x + 24]) * 15872)[ring].mean())
    print('%d,%d: the plane\'s own ring %.0f DN; over it: ' % (X, Y, c) + '; '.join('%s %.2f' % (re.search(r'dfly%d-(.*)\.npy' % r, f)[1], np.load(f, mmap_mode='r')[y - R[r][1] - 23:y - R[r][1] + 24, x - R[r][0] - 23:x - R[r][0] + 24][ring].mean() / c)
                                                                               for f in sorted(glob.glob(sys.argv[1] + '/guard*-dfly%d-*.npy' % r))))
