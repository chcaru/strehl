"""Reviewer qf-review-hdrneg: decoded HDR files, today against odd, whole frame.

usage: decoded.py <dump name> <today avif> <odd avif>
Splits the frame by the dump's mask (pixels with a channel under zero before
the curve): inside, the curve's change plus the codec; outside, the codec alone.
"""
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
from analyse import load  # noqa: E402

name, fa, fb = sys.argv[1:4]
idx, rec, meta = load(name)
W, H = meta['width'], meta['height']
neg = (idx & 0x80000000) != 0
mask = np.zeros(W * H, bool)
mask[(idx[neg] & 0x7FFFFFFF).astype(np.int64)] = True
mask = mask.reshape(H, W)
a = imagecodecs.avif_decode(open(fa, 'rb').read()).astype(np.int32)
b = imagecodecs.avif_decode(open(fb, 'rb').read()).astype(np.int32)
assert a.shape == (H, W, 3), a.shape
d = np.abs(b - a).max(axis=2)
for lab, m in (('inside the mask', mask), ('outside the mask (codec only)', ~mask)):
    dd = d[m]
    print(f'{name} {lab}: {m.mean() * 100:.2f} % of the frame; moved by >=16 codes {np.mean(dd >= 16) * 100:.2f} %; '
          f'max {dd.max()}; p99 {np.percentile(dd, 99):.0f}')
ba, bb = a.max(axis=2) == 0, b.max(axis=2) == 0
print(f'  black today {ba.mean() * 100:.2f} %; black today not odd {(ba & ~bb).sum()} (in mask {(ba & ~bb & mask).sum()}); '
      f'black odd not today {(bb & ~ba).sum()} (in mask {(bb & ~ba & mask).sum()})')
c = 64
for lab, sl in (('top left', (slice(0, c), slice(0, c))), ('top right', (slice(0, c), slice(W - c, W))),
                ('bottom left', (slice(H - c, H), slice(0, c))), ('bottom right', (slice(H - c, H), slice(W - c, W)))):
    print(f'  corner {lab} {c}x{c}: mean code today {a[sl].mean():.3f} odd {b[sl].mean():.3f}; max today {a[sl].max()} odd {b[sl].max()}')
