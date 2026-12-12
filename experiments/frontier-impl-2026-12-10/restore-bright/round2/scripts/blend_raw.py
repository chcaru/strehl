"""Lane restore-bright, round 2: the blend transfer before its fit and its 1.15 ceiling, from STREHL_RESTORE_THIN records.

  python blend_raw.py <label>=<thin.json> ...

Per record: the green blend ratio sqrt(S_out / S_ref) of the pooled tiles at 0.2 / 0.3 / 0.4 cycles/px (what the
restoration fits, before its monotone fit and its 0.3-1.15 clip), the per-tile spread of the same ratio, and the full
set's estimate (cutoff, blend after the fit, target, designed gain and restored MTF at 0.3).
"""
import json
import sys

import numpy as np

BIN = 0.01


def at(v, f):
    return v[min(int(f / BIN), len(v) - 1)]


for arg in sys.argv[1:]:
    label, path = arg.split('=', 1)
    r = json.load(open(path))
    t = r['per_tile_green']
    so = np.mean([x['out_signal'] for x in t], 0)
    sr = np.mean([x['ref_signal'] for x in t], 0)
    pooled = [np.sqrt(max(at(so, f), 0) / max(at(sr, f), 1e-30)) for f in (0.2, 0.3, 0.4)]
    per = np.array([[np.sqrt(max(at(x['out_signal'], f), 0) / max(at(x['ref_signal'], f), 1e-30))
                     for f in (0.2, 0.3, 0.4)] for x in t])
    q = np.percentile(per, [25, 50, 75], 0)
    print('%-12s tiles %2d mass %5.2f | pooled raw ratio %.2f / %.2f / %.2f | per tile median %.2f / %.2f / %.2f '
          '(IQR %.2f-%.2f at 0.3) | full: cutoff %.3f blend %.2f sigma %.2f gain %.3f restored %.3f' % (
              label, r['tiles'], r['mass'], *pooled, *q[1], q[0][1], q[2][1], *(r['full'] or [np.nan] * 6)[0:1],
              *(r['full'] or [np.nan] * 6)[2:6]))
