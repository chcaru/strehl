"""Fine detail of two masters against the raws' reference in small windows (half size, no full master read).

    python finedetail.py <least light, parts of the pin> <scan> <default master> <arm master> <log with the fitted matrix> <x>,<y>,<n> ...

High pass: sigma 1 less sigma 3 half pixels, camera green, divided by the light. Printed: each master's correlation with the
raws' detail, its strength over the raws' (the fold sharpens, so over 1 is usual), inside the area over the least light."""
import re
import sys

import cv2
import numpy as np
import tifffile

MIN = float(sys.argv.pop(1))
scan, off, arm, log = sys.argv[1:5]
A = np.array([[float(v) for v in re.findall(r'-?\d+\.?\d*', r)] for r in re.search(r'rows R G B\n(.*?)\]\]', open(log).read(), re.S)[1].split('\n')])
ref = np.load('scans/%s/refc.npy' % scan, mmap_mode='r')
G = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
hp = lambda q: (G(q, 1) - G(q, 3)) / np.maximum(G(q, 3), 1e-3)
for a in sys.argv[5:]:
    x, y, n = (int(v) // 2 for v in a.split(','))
    s = np.s_[y:y + n, x:x + n]
    r = np.asarray(ref[1][s])
    m = G(r, 3) > MIN
    out = []
    for f in (off, arm):
        q = np.asarray(tifffile.memmap(f, mode='r')[2 * y:2 * (y + n), 2 * x:2 * (x + n)]).astype(np.float32)
        q = (q[0::2, 0::2] + q[1::2, 0::2] + q[0::2, 1::2] + q[1::2, 1::2]) / 4
        g = q @ A[1]
        h, k = hp(g)[m], hp(r)[m]
        out.append('correlation %.3f, strength %.2f' % (np.corrcoef(h, k)[0, 1], h.std() / k.std()))
    print(a, '%d px;' % m.sum(), 'default:', out[0], '| arm:', out[1])
