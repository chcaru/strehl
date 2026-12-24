"""Places at four times, 80 px each: default, rule, floor from finished HDR exports, and the captured plane.
    python -B four.py <out png> <scan folder> <default> <rule> <floor> <x>,<y> ...      one row a place; one white a row (99.8 % of the default and the floor), gamma 1/2.2"""
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np

out, scan, *fs = sys.argv[1:6]
m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
M = np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]], np.float32)
P = [tuple(map(int, a.split(','))) for a in sys.argv[6:]]
cut = [[] for _ in P]
for f in fs:
    v = imagecodecs.avif_decode(pathlib.Path(f).read_bytes())
    for q, (x, y) in zip(cut, P):
        q.append(np.maximum(LUT[v[y - 40:y + 40, x - 40:x + 40, :3]] @ M.T, 0))
    del v
r = np.load(scan + '/refc.npy', mmap_mode='r')
r = r if r.ndim == 2 else r[1]
rows, cap = [], []
for q, (x, y) in zip(cut, P):
    w = max(np.percentile(np.concatenate([q[0], q[2]]), 99.8), 1e-6)
    c = np.repeat(np.array(r[(y - 40) // 2:(y + 40) // 2, (x - 40) // 2:(x + 40) // 2], np.float32)[..., None], 3, 2)
    c = cv2.resize(c, (80, 80), interpolation=cv2.INTER_NEAREST)
    q = [v / w for v in q] + [c / np.percentile(c, 99.8)]
    rows.append(np.hstack([np.pad(cv2.resize(np.uint8(np.clip(v, 0, 1) ** (1 / 2.2) * 255), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), ((0, 6), (0, 6), (0, 0)), constant_values=255) for v in q]))
    cap.append('row: middle %d,%d, 80 px at four times, white %.3g nits' % (x, y, w))
cv2.imwrite(out, np.vstack(rows)[..., ::-1])
open(out + '.txt', 'w').write('columns: default, rule, floor, captured plane (green)\n' + '\n'.join(cap) + '\n')
print('\n'.join(cap))
