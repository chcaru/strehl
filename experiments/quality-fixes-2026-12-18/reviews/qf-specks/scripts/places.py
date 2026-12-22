"""qf-review-specks: strikes by the light round them: how many, repaired, and how many show in the master off and on.

    python -I places.py <strikes npy> <reach npy of the same> <engine sites npy>"""
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import classify
S, R, G = np.load(sys.argv[1]), np.load(sys.argv[2]), np.load(sys.argv[3])
hit = np.array([((G[:, 0] == s[0]) & (G[:, 1] == s[1]) & (abs(G[:, 2] - s[2]) <= 2) & (abs(G[:, 3] - s[3]) <= 2)).any() for s in S])
off, on = R[:, 2] - np.maximum(R[:, 4], 0), R[:, 3] - np.maximum(R[:, 4], 0)
ins = np.isfinite(off)
for lo, hi, n in ((-1e9, 10, 'black ground and shade, under 10 DN'), (10, 60, 'dim body, 10 to 60'), (60, 300, 'lit, 60 to 300'), (300, 1e9, 'bright, over 300'), (-1e9, 1e9, 'all')):
    q = (S[:, 5] >= lo) & (S[:, 5] < hi)
    b = q & (S[:, 4] >= 129)
    k = int((b & hit).sum())
    print('%-38s over 60 DN %3d, over 129 DN %3d, repaired %3d (%2.0f %%, %2.0f to %2.0f) | in the master over 20 DN: off %3d on %3d; over 60: off %3d on %3d; over 200: off %2d on %2d' % (
        n, (q & (S[:, 4] >= 60)).sum(), b.sum(), k, 100 * k / max(b.sum(), 1), *[100 * u for u in classify.upper(k, int(b.sum()))],
        *[(q & ins & (v > t)).sum() for t in (20, 60, 200) for v in (off, on)]))
print('the strongest left in the finished picture with the switch on: X Y, off, on, plane shot x y rise light')
for i in np.argsort(-np.nan_to_num(on, nan=-1e9))[:14]:
    print('  %5.0f %5.0f  %5.0f %5.0f ' % (R[i, 0], R[i, 1], off[i], on[i]), S[i, :6].tolist(), 'repaired' if hit[i] else '')
