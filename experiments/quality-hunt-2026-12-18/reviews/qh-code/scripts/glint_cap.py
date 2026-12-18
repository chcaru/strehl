"""Second look, negative "glint layer's weight cap unreachable on real data": the largest 3 x 3 sum of
band-0 cell energies (luma less its sigma-1 Gaussian, mean square over 8 x 8 cells, as
`depth_guide::energies`) on finished masters' green in raw DN above black (master x 14848). The cap binds
when that sum x 2^-10 passes 1e30^(1/4) = 3.16e7, i.e. 3.24e10 DN^2. The restored master is sharper than
any frame, so this overstates a frame's energy (the bound's direction).

    python -I glint_cap.py <master> [...]
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

CAP = 1e30 ** 0.25 / 2 ** -10
for p in sys.argv[1:]:
    m = tifffile.memmap(p, mode='r')
    g = np.asarray(m[..., 1], dtype=np.float32) * 14848.0
    b0 = g - ndi.gaussian_filter(g, 1.0, truncate=3.0)
    h, w = (g.shape[0] // 8) * 8, (g.shape[1] // 8) * 8
    e = (b0[:h, :w].astype(np.float64) ** 2).reshape(h // 8, 8, w // 8, 8).mean((1, 3))
    s = ndi.uniform_filter(e, 3, mode='nearest') * 9
    top = np.sort(s.ravel())[::-1]
    print(f'{p.split("/")[-2]}: peak green {g.max():.3g} DN; largest 3x3 cell-energy sum {top[0]:.3g} '
          f'({top[0] / CAP:.3f} of the cap), 10th {top[9]:.3g}, 100th {top[99]:.3g}; cells over the cap {np.sum(s >= CAP)}')
