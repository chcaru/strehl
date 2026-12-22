"""qf-closeupp0 C: the frame every plane covers, from a placement table, by the engine's own rule (cover_scale: the
largest k <= 1 for which the reference frame scaled by k about its centre lies, at its four corners, 3 px (COVER_MARGIN_PX) inside every
placed frame). python -I valid.py <out txt> <frames.csv>[:ord] ...   Rows with 'g' only are read as they are."""
import sys

import numpy as np

W, H = 4752, 3168
L = ['table                                      planes  scale range     k      frame kept   enlarged by   native px kept']
for s in sys.argv[2:]:
    path, p = (s[:-4], 'ord_') if s.endswith(':ord') else (s, '')
    t = np.genfromtxt(path, delimiter=',', names=True)
    A, B = 1 + t[p + 'g'] + 1j * t[p + 'rot'], t[p + 'tx'] + 1j * t[p + 'ty']
    c = np.array([x - W / 2 + 1j * (y - H / 2) for x in (0, W - 1) for y in (0, H - 1)])

    def covers(k):
        q = A[:, None] * k * c[None] + B[:, None]
        x, y = q.real + W / 2, q.imag + H / 2
        return x.min() >= 3 and y.min() >= 3 and x.max() <= W - 4 and y.max() <= H - 4
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if covers(m) else (lo, m)
    L.append('%-42s %5d   %6.2f %%   %.4f   %.1f %%       x %.4f      %d x %d' % (
        path.replace('\\', '/').split('/')[-1] + (' ordinary' if p else ''), len(A), 100 * (abs(A[-1] / A[0]) - 1) if abs(A[-1]) > abs(A[0]) else 100 * (abs(A[0] / A[-1]) - 1),
        lo, 100 * lo * lo, 1 / lo, 9504 * lo, 6336 * lo))
print('\n'.join(L))
open(sys.argv[1], 'w', newline='\n').write('\n'.join(L) + '\n')
