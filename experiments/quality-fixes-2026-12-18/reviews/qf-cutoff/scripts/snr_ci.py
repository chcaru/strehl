"""Review qf-cutoff: green's per-bin signal-to-noise near the band end, with a bootstrap interval over tiles.

    python -I snr_ci.py <out.json> <spectra.npz> ...

Same best-position and clipping rules as `band_fit.py`, tiles kept at selection signal-to-noise 1 or more. For the
round 1 / round 2 pair at the same position (rr), the adjacent pair (adj) and the placebo, per 0.01 bin from 0.33
to 0.49: the pooled signal-to-noise (mean cross over mean noise) and its 5th-95th percentile over 400 bootstrap
draws of the tiles. A bin whose interval stays above zero carries green signal.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bandlib as bl  # noqa: E402

out = sys.argv[1]
rep = {}
rng = np.random.default_rng(5)
for src in sys.argv[2:]:
    d = np.load(src)
    adj, rr, plc, maxes = d['adj'], d['rr'], d['plc'], d['maxes']
    T = adj.shape[1]
    SEL = slice(10, 20)
    ok = (maxes[0, :-1] < 15000) & (maxes[0, 1:] < 15000)
    pw = np.where(ok, adj[:-1, :, 0, SEL].mean(-1), -np.inf)
    best = np.argmax(pw, axis=0)
    ar = np.arange(T)
    has = np.isfinite(pw[best, ar]) & (maxes[1, best, ar] < 15000)
    xa = adj[best, ar]
    c, nz = xa[:, 0, SEL].mean(-1), (0.5 * (xa[:, 1, SEL] + xa[:, 2, SEL]) - xa[:, 0, SEL]).mean(-1)
    idx = np.where(has & (c / np.maximum(nz, 1e-30) >= 1.0))[0]
    r = {'tiles': int(len(idx))}
    for label, x in (('rr', rr[best, ar]), ('adj', xa), ('placebo', plc[best, ar])):
        bins = {}
        for b in range(33, 49):
            def snr(i):
                cr = x[i, 0, b].mean()
                return cr / max(0.5 * (x[i, 1, b] + x[i, 2, b]).mean() - cr, 1e-30)
            boot = [snr(rng.choice(idx, len(idx))) for _ in range(400)]
            bins['%.3f' % bl.CENTRES[b]] = [round(float(snr(idx)), 4), round(float(np.percentile(boot, 5)), 4),
                                            round(float(np.percentile(boot, 95)), 4)]
        r[label] = bins
        print(pathlib.Path(src).name, label, ' '.join('%s:%+.3f[%+.3f,%+.3f]' % (k, *v) for k, v in bins.items()
                                                       if k in ('0.375', '0.395', '0.415', '0.425', '0.435', '0.445',
                                                                '0.455', '0.475')), flush=True)
    rep[pathlib.Path(src).name] = r
json.dump(rep, open(out, 'w'), indent=1)
