"""How many planes the election's weights spread over, from STREHL_PYRAMID_WEIGHT_DUMP.

    python -I neff.py <dump prefix> [levels]

Per level: the participation ratio n_eff = (sum w)^2 / sum w^2 of the election's weights per coefficient
(1 = one plane, N = a plain mean of N), over the coefficients where any plane was admitted, and over those the
ensemble gate leaves to the election outright (blend 1); the share of coefficients the gate blends toward the
plain mean (blend under 1) and holds at it (blend 0). The weights are shared by all twelve slots, so this is
also what the lifted planes are folded with.
"""
import json
import sys

import numpy as np

prefix = sys.argv[1]
levels = [int(v) for v in sys.argv[2].split(',')] if len(sys.argv) > 2 else [0, 1, 2]
dims = json.load(open(prefix + '-dims.json'))
print('frames %d' % dims['frames'])
for band in dims['bands']:
    k = band['k']
    if k not in levels:
        continue
    n = band['w'] * band['h']
    neff = np.fromfile('%s-b%d-neff.f32' % (prefix, k), np.float32)
    assert neff.size == n
    admitted = np.isfinite(neff)
    line = 'level %d (%d x %d, exponent %.3g): admitted %.3f of coefficients' % (
        k, band['w'], band['h'], band['exponent'], admitted.mean())
    if band['blend']:
        blend = np.fromfile('%s-b%d-blend.f32' % (prefix, k), np.float32)
        outright = admitted & (blend >= 1.0)
        line += '; of the admitted: blend 1 %.3f, 0 < blend < 1 %.3f, blend 0 %.3f' % (
            outright.sum() / admitted.sum(), (admitted & (blend > 0) & (blend < 1)).sum() / admitted.sum(),
            (admitted & (blend <= 0)).sum() / admitted.sum())
    else:
        outright = admitted
    print(line)
    for name, sel in (('admitted', admitted), ('outright', outright)):
        v = neff[sel]
        if v.size:
            q = np.percentile(v, [10, 50, 90, 99])
            print('  n_eff over %s: p10 %.2f, median %.2f, p90 %.2f, p99 %.2f; share under 1.5: %.3f, over 3: %.3f' % (
                name, q[0], q[1], q[2], q[3], (v < 1.5).mean(), (v > 3).mean()))
