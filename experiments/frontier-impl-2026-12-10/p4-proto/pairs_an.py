"""Lane p4-proto: reduce pairs.py output. Reproduces the prototype's class aggregates and splits them by
whether the score's registration was accepted.

  python pairs_an.py <pairs.json> [<pairs.json> ...]
"""
import json
import sys

import numpy as np

from common_p4 import ea

SEQ = ea.SEQ


def classes(worst):
    return {
        'all pairs': lambda i, j: True,
        'both under 0.25': lambda i, j: worst[i] < 0.25 and worst[j] < 0.25,
        'both 0.25 to 0.5': lambda i, j: 0.25 <= worst[i] < 0.5 and 0.25 <= worst[j] < 0.5,
        'one over 0.5': lambda i, j: worst[i] >= 0.5 or worst[j] >= 0.5,
        'groups 0-9': lambda i, j: j <= 9,
        'groups 10-19': lambda i, j: 10 <= i and j <= 19,
        'groups 20-29': lambda i, j: 20 <= i,
    }


def f(v):
    return ' / '.join('%.2f' % x for x in v)


def main():
    pos = ea.load_positions()
    worst = [float(np.abs(p - SEQ).max()) for p in pos]
    for path in sys.argv[1:]:
        res = json.load(open(path))
        print('#', path, 'limit', res['limit'])
        for key in sorted(res['arms']):
            recs = res['arms'][key]
            print('==', key)
            for name, sel in classes(worst).items():
                rs = [r for r in recs if sel(r['i'], r['j'])]
                if not rs:
                    continue
                pred = sum(np.array(r['pred']) for r in rs)
                acc = sum(np.array(r['num_acc']) for r in rs) / pred
                free = sum(np.array(r['num_free']) for r in rs) / pred
                nt = sum(len(r['tiles']) for r in rs)
                rej = sum(1 for r in rs for t in r['tiles'] if not t['accepted'])
                print('  %-16s n %3d  as scored %s   unbounded registration %s   tiles refused %d of %d' % (
                    name, len(rs), f(acc), f(free), rej, nt))


if __name__ == '__main__':
    main()
