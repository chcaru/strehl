"""Lane qh-compute, lead 1 prototype: a copy of a Strehl scene-linear master with everything past each
channel's measured band end removed (a zero-phase radial raised cosine from 0.97 fc to 1.07 fc).

    python -I stopband_master.py <master.tiff> <out.tiff> <fcR,fcG,fcB>

The copy keeps the file's tags (the develop step identifies a master by them); only pixel values change.
Processed in 2048 px blocks with a 96 px mirrored margin (the filter's response falls under 1e-4 of its
peak within 40 px). Prints, per channel, the mean square removed over the mean square of the channel's
fine band (>= 0.06 cycles/px is not separated here; see lead1_masters.py for the band shares).
"""
import shutil
import sys

import numpy as np
import tifffile

sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.')
import qhc  # noqa: E402

src, dst, fcs = sys.argv[1:4]
FC = [float(v) for v in fcs.split(',')]
shutil.copyfile(src, dst)
m = tifffile.memmap(dst, mode='r+')
H, W, _ = m.shape
B, P = 2048, 96
for c in range(3):
    g = qhc.stopband(0.97 * FC[c], 1.07 * FC[c])
    removed = 0.0
    for y in range(0, H, B):
        for x in range(0, W, B):
            y0, y1 = max(0, y - P), min(H, y + B + P)
            x0, x1 = max(0, x - P), min(W, x + B + P)
            blk = np.array(m[y0:y1, x0:x1, c], dtype=np.float64)
            out = qhc.radial_filter(blk, g, pad=P)
            iy, ix = y - y0, x - x0
            hb, wb = min(B, H - y), min(W, x + B) - x
            new = out[iy:iy + hb, ix:ix + wb]
            old = blk[iy:iy + hb, ix:ix + wb]
            removed += float(((old - new) ** 2).sum())
            m[y:y + hb, x:x + wb, c] = new.astype(np.float32)
    print('channel', 'RGB'[c], 'fc', FC[c], 'rms removed', (removed / (H * W)) ** 0.5, flush=True)
m.flush()
del m
