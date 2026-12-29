"""ways.py PICTURE : px that stand out from both px beside them, across and down, in greenness (greener, less green) and in brightness. Only where both of those are light."""
import sys
import numpy as np, tifffile
try: a = tifffile.memmap(sys.argv[1], mode='r')
except ValueError: a = tifffile.imread(sys.argv[1])
n = np.zeros((4, 2), np.int64)
for y in range(0, len(a) - 2, 254):
    s = np.asarray(a[y:y + 256]).astype(np.float32) / 257; e = s[..., 1] - (s[..., 0] + s[..., 2]) / 2; l = s.max(-1); q = s.mean(-1)
    for w, t in enumerate((lambda v: (v[1:-1, :-2], v[1:-1, 1:-1], v[1:-1, 2:]), lambda v: (v[:-2, 1:-1], v[1:-1, 1:-1], v[2:, 1:-1]))):
        (e0, e1, e2), (l0, _, l2), (q0, q1, q2) = t(e), t(l), t(q); ok = (l0 >= 128) & (l2 >= 128)
        n[:, w] += [int((ok & m).sum()) for m in (e1 - np.maximum(e0, e2) >= 20, np.minimum(e0, e2) - e1 >= 20, q1 - np.maximum(q0, q2) >= 10, np.minimum(q0, q2) - q1 >= 10)]
for k, v in zip(('greener by 20', 'less green by 20', 'lighter by 10', 'darker by 10'), n): print(f'{k:18} across {v[0]:7}  down {v[1]:7}  ratio {v[0] / max(v[1], 1):.2f}')
