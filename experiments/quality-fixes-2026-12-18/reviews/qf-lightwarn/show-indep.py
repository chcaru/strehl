"""Review of qf-lightwarn: prints indep.py's tables, one line a group in time order.

    python -I show-indep.py <tsv> [...]

Per group: time (s from the first), plane, tier, the four members' whole-frame green mean relative to the table's first
group of that tier (percent), and the step from the group before (whole frame, left half, right half, top, bottom,
surround; red, green, blue), member 1 to member 1.
"""
import sys

import numpy as np


def main():
    for path in sys.argv[1:]:
        rows = [x.rstrip('\n').split('\t') for x in open(path)]
        head, rows = rows[0], rows[1:]
        c = {k: i for i, k in enumerate(head)}
        groups = {}
        for r in rows:
            groups.setdefault((r[c['tier']], r[c['shutter']], r[c['group']]), []).append(r)
        t0 = min(int(r[0]) for r in rows)
        prev, ref = {}, {}
        print('\n' + path.replace('\\', '/').split('/')[-1])
        print('  t s  plane tier       members 1..4, % of the first group   | step from the group before: whole  '
              'left right   top bottom surround |  red green  blue')
        for (tier, sh, g), rs in groups.items():
            rs.sort(key=lambda r: int(r[c['member']]))
            v = np.array([[float(x) for x in r[c['red']:]] for r in rs])
            ref.setdefault((tier, sh), v[0, 1])
            line = '%6.1f %5s %-9s %s' % ((int(rs[0][0]) - t0) / 1000, rs[0][c['plane']], tier,
                                         ' '.join('%6.2f' % (100 * x / ref[(tier, sh)]) for x in v[:, 1]))
            p = prev.get((tier, sh))
            if p is not None:
                d = 100 * (v[0] / p - 1)
                line += ' | %6.2f  %6.2f %6.2f %6.2f %6.2f %6.2f | %6.2f %6.2f %6.2f' % (
                    d[1], d[3], d[4], d[5], d[6], d[7], d[0], d[1], d[2])
            line += '  hot %.3f %%' % (100 * v[0, 8])
            prev[(tier, sh)] = v[0]
            print(line)


if __name__ == '__main__':
    main()
