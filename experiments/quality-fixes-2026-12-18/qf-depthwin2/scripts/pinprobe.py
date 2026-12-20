"""qf-depthwin2: where a master sits at its fusion ceiling (read only).

    python -I pinprobe.py <master.tiff> [frac] name=x,y,w,h ...

Per channel, the frame's ceiling is its 99.9995th percentile over lit pixels (a fused sample cannot exceed the
companion's pin times the ratio, so the brightest values pile up there). A pixel is at the ceiling when any channel
is at least `frac` (default 0.8) of that channel's ceiling. Prints the ceilings, the share of the frame at the
ceiling, and per box: its largest value per channel over the ceiling and the pixels at the ceiling.
"""
import sys

import numpy as np
import tifffile

m = tifffile.memmap(sys.argv[1], mode='r')
args = sys.argv[2:]
frac = 0.8
if args and '=' not in args[0]:
    frac = float(args.pop(0))
sub = np.asarray(m[::4, ::4]).astype(np.float32)
ceil = np.array([np.percentile(sub[..., c][sub[..., c] > 1.0], 99.9995) if (sub[..., c] > 1.0).any() else np.inf
                 for c in range(3)], np.float32)
at = (sub >= frac * ceil).any(-1)
print('%s: ceilings R G B %s; share of the frame (every 4th px) at the ceiling %.6f' % (
    sys.argv[1], np.round(ceil, 2).tolist(), at.mean()))
for spec in args:
    name, v = spec.split('=')
    x, y, w, h = (int(t) for t in v.split(','))
    a = np.asarray(m[y:y + h, x:x + w]).astype(np.float32)
    mx = a.reshape(-1, 3).max(0)
    n = int((a >= frac * ceil).any(-1).sum())
    print('  %-10s max/ceiling R %.2f G %.2f B %.2f; px at the ceiling %d of %d' % (
        name, *(mx / ceil), n, w * h))
