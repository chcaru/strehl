"""qf-specks: where two exports differ by over 5 PQ codes, and what the masters did there.

    python -I lit.py <off avif> <on avif> <off master> <on master> <out txt>"""
import sys
import numpy as np
import tifffile
from scipy import ndimage as ndi
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic


def code(n):
    t = (np.asarray(n, np.float64) / 10000) ** .1593017578125
    return 1023 * ((.8359375 + 18.8515625 * t) / (1 + 18.6875 * t)) ** 78.84375


a, b = pic.nits(sys.argv[1]).max(2), pic.nits(sys.argv[2]).max(2)
A, B = (tifffile.imread(f)[..., :3] for f in sys.argv[3:5])
D = np.abs(A - B).max(2) * 15871
M = A.max(2) * 15871
near = ndi.maximum_filter(D, 9)
e = np.abs(np.round(code(b)) - np.round(code(a)))
L = ['export pixels changed by over 5 codes: %d' % (e > 5).sum()]
for lo, hi in ((0, 1), (1, 10), (10, 100), (100, 2000)):
    s = (e > 5) & (np.maximum(a, b) >= lo) & (np.maximum(a, b) < hi)
    L.append('  %4d to %4d nits: %5d; the masters differ by over 5 DN within 4 px of %d of them, by under 0.1 DN round %d; most codes %d' % (
        lo, hi, s.sum(), (s & (near > 5)).sum(), (s & (near < .1)).sum(), e[s].max() if s.any() else 0))
s = (e > 5) & (np.maximum(a, b) >= 10)
lab, n = ndi.label(ndi.binary_dilation(s, iterations=8))
P = [(np.maximum(a, b)[p][s[p]].max(), p) for p in ndi.find_objects(lab)]
P.sort(key=lambda t: -t[0])
L.append('places over 10 nits: %d; the brightest:' % n)
for _, p in P[:14]:
    q = np.where(s[p], e[p], 0)
    j, i = np.unravel_index(q.argmax(), q.shape)
    y, x = p[0].start + j, p[1].start + i
    L.append('  (%d, %d) %.1f -> %.1f nits, %d codes; masters differ within 4 px by %.3f DN on %.0f' % (x, y, a[y, x], b[y, x], e[y, x], near[y, x], M[y, x]))
open(sys.argv[5], 'w', newline='\n').write('\n'.join(L) + '\n')
print('\n'.join(L))
