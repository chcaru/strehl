"""Near-Nyquist cross power against member placement (the pixel-shift zipper), base groups only.

  python zipper_dose.py <measure folder> [...]

Per base group: its worst member offset about the group mean (px) and, over its bright clip-free
tiles (top 30 % by level), cross/auto in 0.42-0.50 and 0.32-0.40 cy/px. Binned by offset. A group
whose members sit where the fixed sequence says assembles two greens that share their fine detail;
misplaced members make the two greens' near-Nyquist power anti-correlated (negative cross).
Confound: offset may go with focus position (defocused planes hold less fine signal); the 0.32-0.40
column shows how much of the effect is general loss and how much is the sign flip.
"""
import glob
import json
import pathlib
import sys

import numpy as np

for folder in sys.argv[1:]:
    G = json.load(open(pathlib.Path(folder) / 'groups.json'))
    rows = []
    for p in sorted(glob.glob(str(pathlib.Path(folder) / '[0-9][0-9][0-9][0-9].npz'))):
        gi = int(pathlib.Path(p).stem)
        if G[gi]['tier'] != 'base':
            continue
        d = np.load(p)
        g = np.concatenate([np.zeros((1, 2)), d['res_global'].mean(1)])
        worst = np.abs(g - g.mean(0)).max()
        lv = d['pair_level']
        sel = (lv > np.percentile(lv, 70)) & (d['clip_frac'] == 0)
        pc = d['pair_prof_cross'][sel].sum(0)
        pa = d['pair_prof_auto'][sel].sum(0)
        rows.append((worst, pc[20:24].sum() / pa[20:24].sum(), pc[15:19].sum() / pa[15:19].sum()))
    r = np.array(rows)
    for lo, hi in ((0, 0.1), (0.1, 0.2), (0.2, 0.35), (0.35, 9)):
        s = (r[:, 0] >= lo) & (r[:, 0] < hi)
        if s.sum():
            print('%s offset %.2f-%.2f px: base groups %3d, cross/auto 0.42-0.50 median %+.3f, 0.32-0.40 median %+.3f' % (
                pathlib.Path(folder).name, lo, hi, s.sum(), np.median(r[s, 1]), np.median(r[s, 2])))
