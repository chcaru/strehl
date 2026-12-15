"""Review of the night 6 analysis: the scarab's two settle series of day 2 (2026-12-11), re-read with this review's
estimator. One 1 s single RAW at 59 824 every 20 s; the furnace ran about 4 and 5 minutes; read clocks.

  python rv_scarab.py > results/scarab.txt

Reference: the frames before the release (series 1: before 12:03:15; series 2: before 13:08:13). Per frame: Q (y
against x), level (isotropic detail) and the direction of the change. Then medians over minute bins since the
first idle read (12:08:42 and 13:13:18). The rig lane's own measure (B2 kept, `stillness powers`) is in rig-day2.md.
"""
import time

import numpy as np

import rv_common as R


def t(s):
    return time.mktime(time.strptime('2026-12-11 ' + s, '%Y-%m-%d %H:%M:%S')) * 1000


SERIES = {'sa1': (t('12:03:15'), t('12:08:42')), 'sa2': (t('13:08:13'), t('13:13:18'))}


def main():
    for k in (1, 0):
        print('scale sigma %s' % ('0.6' if k == 1 else '1.0'))
        for tag, (rel, stop) in SERIES.items():
            frs = R.frames(tag)
            pre = [f for f in frs if f['t'] < rel]
            ref = R.mean_maps(pre)
            tl = R.choose(ref, k)
            tl0 = R.choose(ref, 0)
            rows = []
            for f in frs:
                m = R.maps(f)
                th, amp = R.direction(m, ref, tl0, 0)
                rows.append(((f['t'] - stop) / 6e4, R.q(m, ref, tl, k), R.level(m, ref, tl, k), th, amp))
            rows = np.array(rows)
            pq = rows[rows[:, 0] < (rel - stop) / 6e4]
            # leave-one-out null on the pre-release frames
            loo = []
            for i in range(len(pre)):
                r2 = R.mean_maps([f for j, f in enumerate(pre) if j != i])
                loo.append(R.q(R.maps(pre[i]), r2, R.choose(r2, k), k))
            print(' %s: %d frames, %d before the release; null (leave one out) Q min %.4f max %.4f; level %.4f..%.4f' % (
                tag, len(frs), len(pre), min(loo), max(loo), pq[:, 2].min(), pq[:, 2].max()))
            edges = [-99, (rel - stop) / 6e4, 0, 1, 2, 4, 6, 8, 9, 10, 10.5, 11, 12, 13, 14, 16, 18, 20, 22, 25, 28, 99]
            for a, b in zip(edges[:-1], edges[1:]):
                sel = rows[(rows[:, 0] >= a) & (rows[:, 0] < b)]
                if len(sel) == 0:
                    continue
                print('   %6.1f to %5.1f min: n %2d  Q median %.4f (min %.4f)  level median %.4f (min %.4f)  dir %s' % (
                    max(a, rows[:, 0].min()), min(b, rows[:, 0].max()), len(sel), np.median(sel[:, 1]),
                    sel[:, 1].min(), np.median(sel[:, 2]), sel[:, 2].min(),
                    ' '.join('%.0f' % x for x in sel[:, 3][:6])))
            if k == 1:
                print('   frame by frame from 6 min (min since stop: Q / level):')
                sel = rows[(rows[:, 0] >= 6) & (rows[:, 0] < 16)]
                print('   ' + ' '.join('%.1f:%.3f/%.3f' % (a, b, c) for a, b, c, _, _ in sel))


if __name__ == '__main__':
    main()
