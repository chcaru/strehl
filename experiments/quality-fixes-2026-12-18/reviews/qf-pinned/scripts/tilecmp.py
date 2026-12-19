"""qf-review-pinned: one tile, off against white, in the master and the HDR file.

    python -I tilecmp.py <off master> <white master> <off.npy> <white.npy> <x> <y> <s>

Prints, over the s x s tile at (x, y): master luma white / off (mean of ratios over pixels with off luma >=
0.003, and ratio of the sums), the HDR file's mean |change| and share moved by 4 codes or more, the signed mean
change per channel, and the same for the HDR file's light (PQ -> nits / 203) as a ratio of sums.
"""
import sys

import numpy as np
import tifffile

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-pinned/scripts')
from rv import pq_to_rel  # noqa: E402

offp, whtp, offn, whtn = sys.argv[1:5]
x, y, s = (int(v) for v in sys.argv[5:8])
a = np.asarray(tifffile.memmap(offp, mode='r')[y:y + s, x:x + s], np.float64)
b = np.asarray(tifffile.memmap(whtp, mode='r')[y:y + s, x:x + s], np.float64)
ya = a @ [0.2126, 0.7152, 0.0722]
yb = b @ [0.2126, 0.7152, 0.0722]
lit = ya >= 0.003
ca = np.asarray(np.load(offn, mmap_mode='r')[y:y + s, x:x + s], np.int32)
cb = np.asarray(np.load(whtn, mmap_mode='r')[y:y + s, x:x + s], np.int32)
la, lb = pq_to_rel(ca), pq_to_rel(cb)
print('tile (%d, %d, %d): master luma median %.4f, white/off mean of ratios %.4f, ratio of sums %.4f; max |change| '
      '%.4f' % (x, y, s, np.median(ya), np.mean(yb[lit] / ya[lit]) if lit.any() else np.nan, yb.sum() / ya.sum(),
                np.abs(b - a).max()))
d = cb - ca
print('   HDR: codes median off %s; mean |change| %.2f; moved >= 4 codes %.1f %%; signed mean R G B %s; light ratio '
      'of sums (G) %.4f' % (np.median(ca.reshape(-1, 3), axis=0).tolist(), np.abs(d).mean(),
                             100.0 * (np.abs(d).max(axis=2) >= 4).mean(), np.round(d.reshape(-1, 3).mean(axis=0), 2).tolist(),
                             lb[..., 1].sum() / la[..., 1].sum()))
