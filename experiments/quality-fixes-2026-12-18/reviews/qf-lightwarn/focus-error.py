"""Review of qf-lightwarn: the estimator's own error when the focus changes, on real captures, nothing planted.

    python -I focus-error.py <all-members dump dir> [<capture key> ...]

Within a group the four shots share one focus: the lane's step between neighbouring shots (1-2, 2-3, 3-4) is the light
and the noise alone. Between the last shot of a plane and the first of the next taken after it, the focus has also
moved. The excess of the second spread over the first is what the focus change adds (and the longer gap in time).
Also: the lane's own step (member 1 to member 1) by capture: median, 90th and 99th percentile, largest; the same with
the light the shots themselves saw taken out where it can be (member 4 of a against member 1 of b); and the spread of
the block ratios (their interquartile range) that the median has to see through.
"""
import glob
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sums as S  # noqa: E402


def q(v, p):
    return 100 * np.quantile(np.abs(v), p)


def main():
    d = sys.argv[1]
    keys = sys.argv[2:] or [os.path.basename(p)[:-4] for p in sorted(glob.glob(d + '/*.f32'))]
    print('all figures percent; | step |: median / 90th / 99th / largest')
    pooled_in, pooled_out = [], []
    for key in keys:
        lines, a = S.load(d + '/' + key)
        groups = {}
        for i, v in enumerate(lines):
            if v['tier'] == 'base':
                groups.setdefault(v['group'], {})[v['member']] = i
        order = [g for g in groups if len(groups[g]) == 4]  # journal order is capture order
        inside, across, m1, iqr = [], [], [], []
        for g in order:
            m = groups[g]
            for k in (1, 2, 3):
                s = S.step(a[m[k]], a[m[k + 1]])
                if s:
                    inside.append(s[0])
        for g, h in zip(order, order[1:]):
            p, n = lines[groups[g][1]], lines[groups[h][1]]
            if abs(n['plane'] - p['plane']) != 1:
                continue
            s = S.step(a[groups[g][4]], a[groups[h][1]])
            t = S.step(a[groups[g][1]], a[groups[h][1]], detail=True)
            if s and t:
                across.append(s[0])
                m1.append(t[0])
                iqr.append(np.subtract(*np.quantile(t[3], [0.75, 0.25])))
        inside, across, m1 = map(np.array, (inside, across, m1))
        pooled_in.append(inside)
        pooled_out.append(across)
        print('%-28s groups %3d | shot to shot, one focus: %.2f / %.2f / %.2f / %.2f | last shot to next plane: '
              '%.2f / %.2f / %.2f / %.2f | shot 1 to shot 1: %.2f / %.2f / %.2f / %.2f | block IQR median %.1f' % (
                  key[6:-4] if key.endswith('-all') else key, len(order),
                  q(inside, .5), q(inside, .9), q(inside, .99), q(inside, 1),
                  q(across, .5), q(across, .9), q(across, .99), q(across, 1),
                  q(m1, .5), q(m1, .9), q(m1, .99), q(m1, 1), 100 * np.median(iqr)))


if __name__ == '__main__':
    main()
