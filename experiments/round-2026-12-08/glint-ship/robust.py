"""glint-ship lane: anchor.py's sums over a class with blown-up fits left out.

  python robust.py <anchor result.json> [factor=1.5]

A tile is left out when off's or on's cross-validated explained energy exceeds `factor` x its total
(E_exp > 1.5 E_tot: the 5 x 5 fit blew up on the other fold; joint focus then prefers that frame,
because it maximises the explained share). The rule is symmetric in the arms and was set after
seeing the wing's `all` run (13 of 3,304 ring tiles, one of them E_exp 1,274 against E_tot 2.9).
Prints arm / off ratios of E_exp (90 % bootstrap over tiles, 2,000 resamples) and E_res.
"""
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
f = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
arms = [a for a in d['tiles'][0]['own']['ring'] if a != 'off'] if d['tiles'][0]['own'].get('ring') else ['on', 'split4']
for cls in ('core', 'ring', 'ring_clear', 'core_other'):
    rows = [t['own'][cls] for t in d['tiles']
            if t['own'].get(cls) and all(t['own'][cls].get(a) for a in ['off'] + arms)]
    ok = [r for r in rows if not (r['off'][1] > f * r['off'][0] or r['on'][1] > f * r['on'][0])]
    if not ok:
        continue
    rng = np.random.default_rng(1)
    arr = {a: np.array([r[a][:3] for r in ok]) for a in ['off'] + arms}
    out = []
    for a in arms:
        e = arr[a][:, 1].sum() / arr['off'][:, 1].sum()
        rs = arr[a][:, 2].sum() / arr['off'][:, 2].sum()
        bs = []
        for _ in range(2000):
            i = rng.integers(0, len(ok), len(ok))
            bs.append(arr[a][i, 1].sum() / arr['off'][i, 1].sum())
        lo, hi = np.percentile(bs, [5, 95])
        out.append('%s E_exp %.4f [%.4f, %.4f] E_res %.4f' % (a, e, lo, hi, rs))
    print('%s: %d tiles, %d left out; off E_exp/E_tot %.3f | %s' % (
        cls, len(rows), len(rows) - len(ok), arr['off'][:, 1].sum() / arr['off'][:, 0].sum(), ' | '.join(out)))
