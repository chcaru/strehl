"""Lane qh-compute, lead 1: where the signal ends, read from the restoration's own dump (no fit).

    python -I passband_dump.py <dump.json> <out.txt>

The dump holds, per channel and pooled over the restoration's in-focus tiles, the reference pair's
signal and noise (two frames at each tile's focus: signal = their cross-spectrum) and the merged
half-stacks' signal and noise, in rings of 0.01 cycles/px. The band ends where the reference S/N falls
to the level it holds far past any optical cutoff (0.60-0.70 here, the null): reported as the first ring
from 0.30 up where S/N stays under 0.1 for three rings, and under 0.02. The null's own spread is printed.
"""
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
c = np.array(d['centres'])
lines = []
for ch, name in zip(d['channels'], 'RGB'):
    rs, rn = np.array(ch['ref_signal']), np.array(ch['ref_noise'])
    snr = rs / np.maximum(rn, 1e-30)
    null = snr[(c >= 0.60) & (c < 0.70)]

    def end(th):
        for i in range(len(c) - 3):
            if c[i] >= 0.30 and all(snr[i + k] < th for k in range(3)):
                return float(c[i])
        return None
    cr = ch.get('cube_root_cutoff')
    lines.append('%s: engine cutoff fitted %.3f, cube-root %s | reference S/N falls under 0.1 at %s, under 0.02 '
                 'at %s | null 0.60-0.70: mean %.3f sd %.3f' % (name, ch['fitted_cutoff'], 'none' if cr is None else '%.3f' % cr,
                                                               end(0.1), end(0.02), null.mean(), null.std()))
    lines.append('   ref S/N by ring: ' + ' '.join('%.3f:%.3f' % (f, s) for f, s in zip(c, snr) if 0.25 <= f <= 0.60))
open(sys.argv[2], 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
