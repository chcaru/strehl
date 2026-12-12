"""Lane restore-gear, round 2, item 1: the tile count each estimator needs for a relative spread under 5 % and 10 %.

  python item1.py results/round2/thin-summary-item1.json results/round2/split-summary.json > results/round2/item1.txt

Spread: half the 16-84 % range of the draws, over the full set's value, corrected for drawing without replacement
(variance times (N - 1) / (N - k)). Scaled as 1 / sqrt(n) from the largest size k with k <= N / 2 (where the
correction is under a factor of 2); the needed count is n = k (s_k / target)^2. The 1 / sqrt(n) law holds for a mean
of independent tiles; the spectra are power-weighted sums, so one bright tile can break it (the scarab).
"""
import json
import sys

QS = ['cutoff_g', 'blend_g02', 'alpha_g', 'gain_g03', 'rise', 'sigma']


def main(paths):
    seen = set()
    for p in paths:
        s = json.load(open(p))
        for name, v in s.items():
            if name in seen:
                continue
            seen.add(name)
            N = v['N']
            ks = [int(k) for k in v['sizes'] if int(k) <= N / 2]
            k = max(ks) if ks else min(int(k) for k in v['sizes'])
            e = v['sizes'][str(k)]
            print('%s: %d usable tiles (mass %.1f); scaled from %d tiles' % (name, N, v['mass'], k))
            print('  %-10s %8s %8s %8s %8s %8s' % ('quantity', 'full', 'rel sd@8', 'rel sd@k', 'n for 5%', 'n for 10%'))
            for q in QS:
                full = v['full'][q]
                r8 = v['sizes']['8'][q]['rel_sd_iid']
                rk = e[q]['rel_sd_iid']
                if not rk:
                    print('  %-10s %8.3f %8s %8s %8s %8s' % (q, full, '-', '-', 'fixed', 'fixed'))
                    continue
                n5 = k * (rk / 0.05) ** 2
                n10 = k * (rk / 0.10) ** 2
                print('  %-10s %8.3f %8.3f %8.3f %8.0f %8.0f' % (q, full, r8 or float('nan'), rk, max(n5, 1),
                                                                 max(n10, 1)))
            if 'only_cutoff' in e:
                print('  under thinning at %d tiles, designed green gain at 0.3 cycles/px moves (rel sd) by: cutoff '
                      'alone %.3f, blend alone %.3f, spectra alone %.3f; all %.3f' % (
                          k, e['only_cutoff']['gain03_rel_sd'], e['only_blend']['gain03_rel_sd'],
                          e['only_spectra']['gain03_rel_sd'], e['gain_g03']['rel_sd']))


if __name__ == '__main__':
    main(sys.argv[1:])
