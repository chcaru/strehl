"""qf-lampsteps: this lane's member gains against the engine's own (candidate 20's render record
`result.four-shot-groups.json`, members 2-4 against member 1, luma over the registration area, clipped sites
included), group by group.

    python engine-gains.py ANALYSIS.json FOUR_SHOT_GROUPS.json
"""
import json
import sys

import numpy as np


def main():
    mine = {g['group']: g for g in json.load(open(sys.argv[1]))['groups'] if g['tier'] == 'base' and g['inside']}
    eng = json.load(open(sys.argv[2]))['groups']
    d, n = [], 0
    for e in eng:
        g = mine.get(e['group_id'])
        if not g or len(g['members']) != 4:
            continue
        gm = np.array(g['inside']['gain'])
        rel = gm / gm[0]
        em = {m['member']: m['gain'] for m in e['members']}
        for k in (2, 3, 4):
            if k in em and em[k] is not None:
                d.append(rel[k - 1] - em[k])
        n += 1
    d = np.abs(np.array(d))
    print(json.dumps({'groups': n, 'members': int(len(d)), 'abs_diff_median': float(np.median(d)),
                      'abs_diff_p90': float(np.percentile(d, 90)), 'abs_diff_max': float(d.max())}))


if __name__ == '__main__':
    main()
