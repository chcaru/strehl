"""Lane restore-bright, round 2: the thinning control's curve and the threshold it sets.

  python thin_curve.py <thin.json> [<thin.json> ...]

Written before any thinning result was read. Per stack (the STREHL_RESTORE_THIN record of a rich stack):
- the full estimate e_full from all usable tiles, and its bootstrap SD over tiles;
- per confident-mass level, 40 random subsets reaching that mass; per subset its estimate e and its own bootstrap SD s
  (40 resamples of its tiles); departure d = e - e_full; z = |d| / s;
- a level PASSES when every subset gives an estimate (a fit that stands), every subset's bootstrap gives one in at
  least 90 % of resamples, and the median z is at most 1 (the thinned estimate departs from the full one by no more
  than its own uncertainty, in the median).
The threshold is the lowest level that passes with every level above it passing. Primary quantity: the designed
green gain at 0.3 cycles/px (field gain_0.3), what the picture receives; also reported: the restored MTF at 0.3 and
the green cutoff.
"""
import json
import sys

import numpy as np

FIELDS = ['green_cutoff', 'joint_rms', 'blend_0.3', 'sigma', 'gain_0.3', 'restored_0.3']


def curve(path, field):
    r = json.load(open(path))
    k = FIELDS.index(field)
    full = r['full'][k] if r['full'] else float('nan')
    fb = [b[k] for b in r['full_boot'] if b]
    rows = []
    for lv in r['levels']:
        dev, own, z, fail, bootfail, ntiles, mass = [], [], [], 0, 0, [], []
        for d in lv['draws']:
            ntiles.append(d['tiles'])
            mass.append(d['mass'])
            if d['estimate'] is None:
                fail += 1
                continue
            bs = [b[k] for b in d['boot'] if b]
            if len(bs) < 0.9 * len(d['boot']):
                bootfail += 1
            s = float(np.std(bs, ddof=1)) if len(bs) > 2 else float('nan')
            e = d['estimate'][k]
            dev.append(e - full)
            own.append(s)
            z.append(abs(e - full) / s if s > 0 else float('inf'))
        medz = float(np.median(z)) if z else float('inf')
        ok = fail == 0 and bootfail == 0 and medz <= 1.0
        rows.append(dict(level=lv['level'], tiles=float(np.median(ntiles)), mass=float(np.median(mass)),
                         fail=fail, bootfail=bootfail, rms_dev=float(np.sqrt(np.mean(np.square(dev)))) if dev else None,
                         median_own_sd=float(np.median(own)) if own else None, median_z=medz, passes=ok))
    thr = None
    for i in range(len(rows)):
        if all(x['passes'] for x in rows[i:]):
            thr = rows[i]['level']
            break
    return dict(stack=path, field=field, tiles=r['tiles'], mass=r['mass'], full=full,
                full_boot_sd=float(np.std(fb, ddof=1)) if len(fb) > 2 else None, rows=rows, threshold=thr)


def main(paths):
    out = []
    for p in paths:
        for f in ('gain_0.3', 'restored_0.3', 'green_cutoff'):
            c = curve(p, f)
            out.append(c)
            print('== %s  %s: %d tiles, mass %.2f, full %.4f (bootstrap SD %s); threshold %s' % (
                p, f, c['tiles'], c['mass'], c['full'], 'n/a' if c['full_boot_sd'] is None else '%.4f' % c['full_boot_sd'],
                c['threshold']))
            print('   level  tiles  mass   fail bootfail  rms_dev  own_sd  median_z  passes')
            for x in c['rows']:
                print('   %5.1f  %5.1f  %5.2f  %4d  %4d     %s  %s  %7.2f   %s' % (
                    x['level'], x['tiles'], x['mass'], x['fail'], x['bootfail'],
                    '%.4f' % x['rms_dev'] if x['rms_dev'] is not None else '   -  ',
                    '%.4f' % x['median_own_sd'] if x['median_own_sd'] is not None else '   -  ',
                    x['median_z'], x['passes']))
    json.dump(out, open(paths[0].replace('.json', '-curve.json'), 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1:])
