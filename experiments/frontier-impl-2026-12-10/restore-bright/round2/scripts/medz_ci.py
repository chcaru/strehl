"""Lane restore-bright, round 2: 95 % bootstrap interval of each level's median z (gain_0.3), over its 40 subsets."""
import json
import sys

import numpy as np

for path in sys.argv[1:]:
    r = json.load(open(path))
    k = 4
    full = r['full'][k]
    rng = np.random.default_rng(1)
    for lv in r['levels']:
        z = []
        for d in lv['draws']:
            bs = [b[k] for b in d['boot'] if b]
            s = np.std(bs, ddof=1)
            z.append(abs(d['estimate'][k] - full) / s if s > 0 else np.inf)
        z = np.array(z)
        bm = [np.median(rng.choice(z, len(z))) for _ in range(500)]
        print('%s level %5.1f median z %.2f [%.2f, %.2f]' % (path, lv['level'], np.median(z),
                                                         *np.percentile(bm, [2.5, 97.5])))
