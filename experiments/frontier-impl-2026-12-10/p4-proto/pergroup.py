"""Lane p4-proto: which groups carry the excess. Pair readings decomposed as
    reading(i, j) - 1 = e_i + e_j        (per ring, least squares over the 135 pairs, per arm and colour)
since the excess power of two independent planes adds. Uses the pair numerators with unbounded registration.

  python pergroup.py <pairs.json> [--arms a,c] [--out out.json]
"""
import json
import sys

import numpy as np


def main():
    a = sys.argv[1:]
    res = json.load(open(a[0]))
    opt = dict(zip(a[1::2], a[2::2]))
    arms = opt.get('--arms', 'a,c').split(',')
    out = {}
    for colour in ('green', 'red'):
        E = {}
        for arm in arms:
            key = arm + '-' + colour
            if key not in res['arms']:
                continue
            recs = res['arms'][key]
            ng = max(r['j'] for r in recs) + 1
            A = np.zeros((len(recs), ng))
            Y = np.zeros((len(recs), 5))
            for n, r in enumerate(recs):
                A[n, r['i']] = A[n, r['j']] = 1
                Y[n] = np.array(r['num_free']) / np.array(r['pred']) - 1
            e, *_ = np.linalg.lstsq(A, Y, rcond=None)
            E[arm] = e
            out[key] = e.tolist()
        print('==', colour, 'per-group excess e_g over the rings, arms', arms)
        for g in range(E[arms[0]].shape[0]):
            print('  g%02d  %s' % (g, '   '.join(' / '.join('%+.2f' % v for v in E[arm][g]) for arm in arms if arm in E)))
    if '--out' in opt:
        json.dump(out, open(opt['--out'], 'w'), indent=1)


if __name__ == '__main__':
    main()
