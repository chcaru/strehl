"""Where and how much an arm differs from a reference master.
  python zipper-compare.py <reference> <arm> [--top 10]"""
import sys

import numpy as np
from scipy import ndimage as ndi

import period2 as p2

ref, arm = sys.argv[1], sys.argv[2]
top = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 10
a = p2.load(ref)
b = p2.load(arm)
h, w, _ = a.shape
print(ref, 'vs', arm)
for c, n in enumerate('RGB'):
    A, B = a[..., c], b[..., c]
    d = np.abs(B - A)
    rel = d / np.maximum(np.maximum(np.abs(A), np.abs(B)), 0.01)
    print('  %s mean |d| %.6f  rel>1%% %.4f%%  >5%% %.4f%%  >20%% %.4f%%  max |d| %.4f'
          % (n, d.mean(), 100 * (rel > .01).mean(), 100 * (rel > .05).mean(), 100 * (rel > .2).mean(), d.max()))
    # how much of the difference is period 2 (the part a fix should change) and how much is not
    lowa = ndi.uniform_filter(A, 2, mode='nearest')
    lowb = ndi.uniform_filter(B, 2, mode='nearest')
    dl = np.abs(lowb - lowa)
    print('     after a 2x2 box (period 2 removed): mean |d| %.6f  max %.4f' % (dl.mean(), dl.max()))
    if n == 'G':
        blk = 64
        hh, ww = h // blk, w // blk
        m = rel[:hh * blk, :ww * blk].reshape(hh, blk, ww, blk).mean((1, 3))
        idx = np.argsort(m.ravel())[::-1][:top]
        print('  worst 64 px blocks by mean relative green difference (x, y, mean rel, level):')
        for i in idx:
            y, x = divmod(int(i), ww)
            print('     (%5d, %5d)  %.4f  level %.4f' % (x * blk, y * blk, m[y, x], A[y * blk:(y + 1) * blk, x * blk:(x + 1) * blk].mean()))
