"""Two masters sample for sample: file SHA-256, samples that differ, max |a - b| and its place.

  python diff-masters.py <a.tiff> <b.tiff>

Float masters are also compared in units of the last place (ulp of the larger magnitude), so a
round trip's rounding can be told from a real change.
"""
import hashlib
import sys

import numpy as np
import tifffile


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest().upper()


a_path, b_path = sys.argv[1], sys.argv[2]
a, b = tifffile.imread(a_path), tifffile.imread(b_path)
print('a', a_path, a.shape, a.dtype, sha(a_path))
print('b', b_path, b.shape, b.dtype, sha(b_path))
assert a.shape == b.shape, 'shapes differ'
af, bf = a.astype(np.float64), b.astype(np.float64)
d = np.abs(af - bf)
n = int((a != b).sum())
print(f'differing samples {n} of {a.size} ({100 * n / a.size:.4f} %)')
if n:
    i = np.unravel_index(int(np.argmax(d)), d.shape)
    print(f'max |a-b| {d[i]:.6g} at {tuple(int(v) for v in i)} (a {af[i]:.6g}, b {bf[i]:.6g}); mean over differing {d[a != b].mean():.4g}')
    if np.issubdtype(a.dtype, np.floating):
        ulp = np.spacing(np.maximum(np.abs(a), np.abs(b)).astype(a.dtype)).astype(np.float64)
        u = d / np.where(ulp > 0, ulp, 1)
        print(f'max ulps {u.max():.1f}; samples over 4 ulps {int((u > 4).sum())}')
    for c in range(a.shape[-1] if a.ndim == 3 else 1):
        dc = d[..., c] if a.ndim == 3 else d
        print(f'  channel {c}: differing {int((dc > 0).sum())}, max {dc.max():.6g}')
