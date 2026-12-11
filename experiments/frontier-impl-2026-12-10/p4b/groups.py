"""Lane p4b, bar 6: what happened to every group, from two renders' per-group records (default and exact).

  python groups.py <default record.json> <exact record.json> [<out.json>]

Per group: today's verdict and reason; under `exact`: assembled exactly, or the fallback and its reason; the error at a
place, sigma and scatter, the field, the noise factors. Then the counts.
"""
import collections
import json
import sys

import numpy as np


def main(off_p, ex_p, out_p=None):
    off = {g['frame']: g for g in json.load(open(off_p))['groups']}
    ex = {g['frame']: g for g in json.load(open(ex_p))['groups']}
    rows, counts, today = [], collections.Counter(), collections.Counter()
    nf, err, field, measured = [], [], 0, 0
    for f in sorted(ex):
        e = ex[f].get('exact') or {}
        o = off.get(f, {})
        t = o.get('verdict', '?') + ('' if o.get('members_used', 4) == 4 or o.get('verdict') != 'rebuilt'
                                     else ' (%d shots)' % o['members_used'])
        today[o.get('verdict', '?')] += 1
        if e.get('used'):
            k = 'exact'
            nf.append(e['noise_factor'])
            err.extend(v for v in e['position_error'] if v is not None)
            field += any(v > 0 for v in e['field_px'])
        else:
            why = e.get('fallback') or 'not taken (no exact record)'
            k = 'fallback: ' + why.split(':')[0].split('(')[0].strip().rstrip(',')
            k = k.replace('member 2 ', 'member ').replace('member 3 ', 'member ').replace('member 4 ', 'member ')
        measured += bool(e.get('windows_measured'))
        counts[k] += 1
        rows.append({'frame': f, 'plane': ex[f].get('plane'), 'today': t, 'today_reason': o.get('reason'),
                     'exact': e.get('used', False), 'fallback': e.get('fallback'),
                     'position_error': e.get('position_error'), 'noise_factor': e.get('noise_factor'),
                     'field_px': e.get('field_px'), 'verdict_exact_render': ex[f]['verdict']})
    print('groups %d; today: %s' % (len(ex), dict(today)))
    for k, v in counts.most_common():
        print('  %3d  %s' % (v, k))
    print('  measured from their windows for exact: %d' % measured)
    if nf:
        nf = np.array(nf)
        print('  exact: noise factor r/g/b median %s, largest %s; error at a place median %.4f, largest %.4f; fields %d'
              % (np.round(np.median(nf, 0), 3).tolist(), np.round(nf.max(0), 3).tolist(), np.median(err), max(err), field))
    if out_p:
        json.dump({'today': dict(today), 'counts': dict(counts), 'windows_measured': measured, 'groups': rows},
                  open(out_p, 'w'), indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:4])
