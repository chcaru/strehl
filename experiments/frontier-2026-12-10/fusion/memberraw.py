"""Fusion lane, 3.9: where the four shots of a group really sit, from the RAWs alone (no engine).

  python memberraw.py <capture folder> <group index> [<group index> ...]

Each member's CFA is binned 2 x 2 (one value per Bayer cell), and members 2-4 are registered to member 1 by
phase correlation (up-sampling 100) on the in-focus tiles of results/member-tiles.json. Printed in photosites:
the measured displacement of each member, and the camera's nominal sequence (audit register.A7CR_SEQUENCE).
Good to about 0.1 photosite (the binned cell's centroid depends on colour); enough to see a whole-photosite slip.
"""
import json
import pathlib
import sys

import numpy as np
from skimage.registration import phase_cross_correlation

import rawstack as rs

HERE = pathlib.Path(__file__).resolve().parent
stack = sys.argv[1]
meta = json.load(open(HERE / 'results' / 'member-tiles.json'))
tex = [t for t, k in zip(meta['tiles'], meta['kind']) if k == 'textured'][:10]
groups = rs.base_groups(stack)
print('nominal sequence (audit):', rs.register.A7CR_SEQUENCE)
for gi in [int(v) for v in sys.argv[2:]]:
    g = groups[gi]
    tmp = rs.common.SCRATCH / 'tmp' / 'memberraw'
    bins = []
    for nm in g['files']:
        c, k, pattern, m = rs.common.decode(g.get('stack', stack), nm, tmp)
        c = np.asarray(c, np.float32)
        H, W = (c.shape[0] // 2) * 2, (c.shape[1] // 2) * 2
        bins.append(c[0:H:2, 0:W:2] + c[1:H:2, 0:W:2] + c[0:H:2, 1:W:2] + c[1:H:2, 1:W:2])
    out = []
    for k in (1, 2, 3):
        sh = []
        for y0, x0 in tex:
            y, x = (y0 + 64) // 2 - 64, (x0 + 64) // 2 - 64          # a 256 x 256 binned window about the tile
            a = bins[0][y:y + 256, x:x + 256]
            b = bins[k][y:y + 256, x:x + 256]
            w = np.hanning(256)[:, None] * np.hanning(256)[None, :]
            s, _, _ = phase_cross_correlation((a - a.mean()) * w, (b - b.mean()) * w, upsample_factor=100, normalization=None)
            sh.append(2 * np.array(s))
        sh = np.array(sh)
        out.append('m%d (%+.2f, %+.2f) +- (%.2f, %.2f)' % (k + 1, np.median(sh[:, 0]), np.median(sh[:, 1]), sh[:, 0].std(), sh[:, 1].std()))
    print('group %d (%s): displacement of the scene against member 1, photosites (y, x), median over %d tiles +- spread: %s' % (gi, g.get('group', ''), len(tex), '; '.join(out)), flush=True)
