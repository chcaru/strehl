import sys
import numpy as np
sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import proto as P
tag, name = sys.argv[1], sys.argv[2]
d = P.S / 'dev' / tag
refh = np.load(d / 'web-hdr-nits.npy').astype(np.float64)
h, w, _ = refh.shape
p = np.fromfile(d / 'out' / 'dec' / name, '<u4')[: h * w].reshape(h, w)
c = np.stack([(p >> (10 * i)) & 1023 for i in range(3)], -1).astype(np.float64)
n = P.pq_decode(c / 1023)
def prim2xyz(xy, wp=(0.3127, 0.329)):
    xyz = np.array([[x / y, 1, (1 - x - y) / y] for x, y in xy]).T
    W = np.array([wp[0] / wp[1], 1, (1 - wp[0] - wp[1]) / wp[1]])
    return xyz * np.linalg.solve(xyz, W)
M = {'709': prim2xyz([(0.64, 0.33), (0.3, 0.6), (0.15, 0.06)]), 'p3': prim2xyz([(0.68, 0.32), (0.265, 0.69), (0.15, 0.06)]),
     '2020': prim2xyz([(0.708, 0.292), (0.17, 0.797), (0.131, 0.046)])}
for g in M:
    got = np.einsum('ij,...j->...i', np.linalg.inv(M['2020']) @ M[g], n)
    m = (refh @ P.Y2020) > 5
    rat = [float(np.median(got[m, k] / np.maximum(refh[m, k], 1e-3))) for k in range(3)]
    e = (P.pq_encode(got) - P.pq_encode(refh)) * 1023
    mm = (refh @ P.Y2020) > 1
    print(g, 'channel ratios', np.round(rat, 3), 'rms lum>1nit', round(float(np.sqrt((e[mm] ** 2).mean())), 2))
