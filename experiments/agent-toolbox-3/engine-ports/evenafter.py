"""The fair control for programs/even.wgsl: the same evening, done once to the finished master instead of to every plane.

    python -B evenafter.py <control master> <out.tiff>
The program counts in DN; `S` is how much of the master's green one DN of green makes, read in the tapped window.
"""
import shutil
import sys
import numpy as np
import tifffile
from scipy.ndimage import uniform_filter
import window as W

src, out = sys.argv[1:]
assert 'tb3-engine-ports' in out
shutil.copyfile(src, out)
m, o = tifffile.memmap(src, mode='r'), tifffile.memmap(out, mode='r+')
dn = W.rgb('none')[..., 1]
here = np.asarray(m[2 * W.Y:2 * (W.Y + W.H), 2 * W.X:2 * (W.X + W.W), 1])
ok = dn > 300
S = float(np.median(here[ok] / dn[ok]))
print('one DN of green is %.3e of the master' % S)
mean = uniform_filter(np.maximum(np.asarray(m[::2, 1::2, 1]), 0), 41, mode='nearest') / S
for y in range(0, m.shape[0], 256):
    rows = np.repeat(np.repeat(mean[y // 2:(y + 256) // 2], 2, 0), 2, 1)
    o[y:y + 256] = m[y:y + 256] * (700 / (rows + 200))[..., None]
o.flush()
