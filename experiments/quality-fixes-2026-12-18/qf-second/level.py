"""How two masters part: the ratio of smooth light by brightness, and how many px part at all.   python -B level.py <harsh|crossed> <a> <b>"""
from lib import *
c, a, b = sys.argv[1:]; A, B, n = [], [], np.zeros(4, 'i8'); an = animal(c)
for y in range(0, H, 528):
    u, v = part(c, a, y, y + 528), part(c, b, y, y + 528); d = np.abs(u - v).max(-1); n += [(d > t).sum() for t in (0, 1, 10, 100)]; k = an[y:y + 528][4::8, 4::8]; A.append(gb(u, 4)[4::8, 4::8][k]); B.append(gb(v, 4)[4::8, 4::8][k])
A, B = np.concatenate(A), np.concatenate(B); print(c, b, 'against', a, 'px that part by over 0, 1, 10, 100 DN:', n.tolist())
for lo, hi in ((5, 20), (20, 60), (60, 200), (200, 600), (600, 2000), (2000, 6000), (6000, 1e6)): k = (A[:, 1] > lo) & (A[:, 1] <= hi); k.any() and print('  green %5d to %7d DN, %7d px: ratio of R G B, middle %s; green 5 to 95 %% %s' % (lo, hi, k.sum(), np.median(B[k] / A[k], 0).round(4), np.percentile(B[k, 1] / A[k, 1], (5, 95)).round(3)))
