"""Lane p4-proto: the brief's bar, pair by pair. For each pair, colour and ring: the exact arm's reading
over the nominal arm's, both scored with the same registration (unbounded or as scored).

  python bar.py <pairs.json> [--use free|acc|matched] [--exact c] [--nominal a] [--out out.json]

Prints per colour the distribution of (exact - nominal) over pairs per ring, the pairs where the exact arm
reads above the nominal arm by more than the reading's own scatter, and the refused-tile pairs.
"""
import json
import sys

import numpy as np

from common_p4 import ea


def reading(r, use):
    if use == 'matched':
        return np.array(r['num_matched']) / np.array(r['pred_matched'])
    return np.array(r['num_' + use]) / np.array(r['pred'])


def main():
    a = sys.argv[1:]
    res = json.load(open(a[0]))
    opt = dict(zip(a[1::2], a[2::2]))
    use = opt.get('--use', 'free')
    ex, no = opt.get('--exact', 'c'), opt.get('--nominal', 'a')
    pos = ea.load_positions()
    worst = [float(np.abs(p - ea.SEQ).max()) for p in pos]
    out = {}
    for colour in ('green', 'red'):
        if ex + '-' + colour not in res['arms']:
            continue
        A = {(r['i'], r['j']): r for r in res['arms'][no + '-' + colour]}
        C = {(r['i'], r['j']): r for r in res['arms'][ex + '-' + colour]}
        keys = sorted(A)
        ra = np.array([reading(A[k], use) for k in keys])
        rc = np.array([reading(C[k], use) for k in keys])
        # scatter of one pair's reading from noise alone: the tiles' spread of the per-tile ratio / sqrt(tiles)
        sc = np.array([np.std([t[use] for t in C[k]['tiles']], 0) / np.sqrt(len(C[k]['tiles'])) for k in keys])
        diff = rc - ra
        worse = [(keys[n], rc[n].round(2).tolist(), ra[n].round(2).tolist()) for n in range(len(keys)) if np.any(diff[n] > 2 * sc[n] + 0.02)]
        out[colour] = {'pairs': len(keys), 'exact_minus_nominal_max': diff.max(0).tolist(), 'exact_minus_nominal_median': np.median(diff, 0).tolist(),
                       'exact_over_nominal_max': (rc / ra).max(0).tolist(), 'exact_max': rc.max(0).tolist(), 'nominal_max': ra.max(0).tolist(),
                       'exact_median': np.median(rc, 0).tolist(), 'nominal_median': np.median(ra, 0).tolist(),
                       'pairs_exact_worse_beyond_scatter': worse,
                       'pairs_exact_above_nominal_any_ring': int(np.sum(np.any(diff > 0, 1)))}
        print('== %s (%s), %d pairs' % (colour, use, len(keys)))
        f = lambda v: ' / '.join('%.3f' % x for x in v)
        print('  exact   median %s  max %s' % (f(out[colour]['exact_median']), f(out[colour]['exact_max'])))
        print('  nominal median %s  max %s' % (f(out[colour]['nominal_median']), f(out[colour]['nominal_max'])))
        print('  exact - nominal: median %s  max %s' % (f(out[colour]['exact_minus_nominal_median']), f(out[colour]['exact_minus_nominal_max'])))
        print('  exact over nominal, max over pairs %s' % f(out[colour]['exact_over_nominal_max']))
        print('  pairs where exact > nominal in some ring: %d; beyond 2 x scatter + 0.02: %d' % (out[colour]['pairs_exact_above_nominal_any_ring'], len(worse)))
        for k, c, n in worse:
            print('    pair %s (worst members %.2f, %.2f): exact %s nominal %s' % (k, worst[k[0]], worst[k[1]], c, n))
    if '--out' in opt:
        json.dump(out, open(opt['--out'], 'w'), indent=1)


if __name__ == '__main__':
    main()
