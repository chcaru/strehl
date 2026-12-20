"""qf-review-depthwin: line 11 (noise) and line 6 read inside and outside a composite's mask, from audit.py's saved
tiles (64 px).

    python -I inmask.py <audit tiles.npz> <mask.npz> [share]

A tile counts as inside when at least `share` (default 0.5) of its pixels are in the hard mask. Smooth tiles are the
frame's smoothest lit tenth as audit.py chose them (today's band-1 rms over mean, lit = mean over 0.01).
"""
import sys

import numpy as np

T = 64
z = np.load(sys.argv[1])
m = np.load(sys.argv[2])
share = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
shape = tuple(m['shape'])
hard = np.unpackbits(m['mask'])[:shape[0] * shape[1]].reshape(shape)
ty, tx = z['mt'].shape
cov = hard[:ty * T, :tx * T].reshape(ty, T, tx, T).mean(axis=(1, 3))
mt, b1t, b1a = z['mt'], z['b1t'], z['b1a']
lit = mt > 0.01
rel = np.where(lit, b1t / np.maximum(mt, 1e-9), np.inf)
smooth = lit & (rel <= np.percentile(rel[lit], 10))
r1 = b1a / np.maximum(b1t, 1e-12)
for name, sel in (('inside', cov >= share), ('outside', cov < share)):
    s = smooth & sel
    if s.sum():
        print('%s the mask: smooth tiles %d; band-1 ratio median %.3f p90 %.3f; over 2: %d' % (
            name, s.sum(), np.median(r1[s]), np.percentile(r1[s], 90), int((r1[s] > 2).sum())))
    else:
        print('%s the mask: no smooth tiles' % name)
print('tiles inside the mask: %d of %d lit' % (int(((cov >= share) & lit).sum()), int(lit.sum())))
