"""Paired per-tile ratio of two fold_rawref.py outputs (placement lane): arm / base, per band.

  python paired.py <base rr.json> <arm rr.json> [<arm rr.json> ...]

Same reference tiles, same mapping (the map's similarity; the field moves content by under a pixel and
power spectra need no registration), so the per-tile ratio of contrast power is the arm's change in
amplitude transfer against the same RAW group: sqrt(P_arm / P_base). Median and 90 % bootstrap interval
over tiles, and the share of tiles that rose. B3 carries the master's noise (auto power): a fold that
averaged less noise also reads higher there, so B3 is read with ground noise beside it.
"""
import json
import sys

import numpy as np

base = json.load(open(sys.argv[1]))['per_tile']
key = lambda t: (t['i'], t['j'], t['plane'])
bp = {key(t): np.array(t['P_contrast'], float) for t in base}
rng = np.random.default_rng(7)
for path in sys.argv[2:]:
    arm = json.load(open(path))['per_tile']
    r = np.array([np.sqrt(np.array(t['P_contrast'], float) / bp[key(t)]) for t in arm if key(t) in bp])
    out = []
    for b in range(r.shape[1]):
        v = r[:, b]
        boots = [np.median(v[rng.integers(0, len(v), len(v))]) for _ in range(2000)]
        out.append('B%d %.4f [%.4f, %.4f] up %.0f %%' % (b + 1, np.median(v), np.percentile(boots, 5),
                                                         np.percentile(boots, 95), 100 * (v > 1).mean()))
    print(path, len(r), 'tiles:', ';  '.join(out))
