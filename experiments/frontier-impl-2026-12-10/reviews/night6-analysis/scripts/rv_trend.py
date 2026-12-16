"""Review of the night 6 analysis: is there a slow change after 11 minutes, and what is it?

  python rv_trend.py > results/trend.txt

(1) This review's Q against the lane's Qa, frame by frame (P1 to P5, the lane's settle.json): the log-log slope maps
one onto the other. (2) For the still blocks P3 to P5 per group: Q, the isotropic level and the direction of the
change against P3 alone (sigma 1.0), so a smear (direction near 90 to 105, like the furnace's) can be told from a
change of the scene's content (focus drift: level moves, direction elsewhere). (3) The same on night 4's C7 and on
night 6's arm A planes near 62 739 (time 18 min).
"""
import collections
import json
import pathlib

import numpy as np

import rv_common as R

LANE = pathlib.Path(__file__).resolve().parents[3] / 'night6-analysis' / 'results' / 'settle.json'


def groups(frs):
    g = collections.OrderedDict()
    for f in frs:
        g.setdefault(f['group'], []).append(f)
    return list(g.values())


def main():
    k = 1
    F = {t: [f for f in R.frames(t) if f['tier'] == 'base'] for t in ('P1', 'P2', 'P3', 'P4', 'P5', 'A6', 'C7')}
    stop6 = 1797331282790
    lane = {(r['block'], r['frame']): r['Qa_late'] for r in json.load(open(LANE))['frames']}
    xs, ys, bl = [], [], []
    for b in ('P1', 'P2', 'P3', 'P4', 'P5'):
        late = [f for c in ('P3', 'P4', 'P5') if c != b for f in F[c]]
        ref = R.mean_maps(late)
        tl = R.choose(ref, k)
        for f in F[b]:
            xs.append(np.log(lane[(b, f['frame'])]))
            ys.append(np.log(R.q(R.maps(f), ref, tl, k)))
            bl.append(b)
    xs, ys = np.array(xs), np.array(ys)
    sl, ic = np.polyfit(xs, ys, 1)
    print('1. log Q (this review) against log Qa (lane), 160 frames: slope %.3f, intercept %.4f, r %.3f' % (
        sl, ic, np.corrcoef(xs, ys)[0, 1]))
    print('   so Qa 0.970 maps to Q %.4f; Qa 0.940 to %.4f' % (np.exp(ic + sl * np.log(0.97)),
                                                             np.exp(ic + sl * np.log(0.94))))
    for b in ('P1', 'P2'):
        m = np.array(bl) == b
        print('   %s: frames soft by the lane (Qa<0.97) %d; by this review at the mapped line %d; both %d' % (
            b, (xs[m] < np.log(0.97)).sum(), (ys[m] < ic + sl * np.log(0.97)).sum(),
            ((xs[m] < np.log(0.97)) & (ys[m] < ic + sl * np.log(0.97))).sum()))
    print()
    print('2. Still blocks per group against P3 (all of it): Q, level, direction / amplitude (sigma 1.0)')
    ref = R.mean_maps(F['P3'])
    tl = R.choose(ref, k)
    tl0 = R.choose(ref, 0)
    for b in ('P3', 'P4', 'P5'):
        for g in groups(F[b]):
            qs = [R.q(R.maps(f), ref, tl, k) for f in g]
            lv = [R.level(R.maps(f), ref, tl, k) for f in g]
            mm = R.mean_maps(g)
            th, amp = R.direction(mm, ref, tl0, 0)
            print('  %s %5.2f min  Q %.4f  level %.4f  dir %3.0f amp %.4f' % (
                b, (g[0]['t'] - stop6) / 6e4, np.median(qs), np.median(lv), th, amp))
    a6 = [f for f in F['A6'] if f['focus'] in (62734, 62743)]
    for foc in (62734, 62743):
        g = [f for f in a6 if f['focus'] == foc]
        mm = R.mean_maps(g)
        th, amp = R.direction(mm, ref, tl0, 0)
        print('  arm A %d %5.2f min  Q %.4f  level %.4f  dir %3.0f amp %.4f' % (
            foc, (g[0]['t'] - stop6) / 6e4, R.q(mm, ref, tl, k), R.level(mm, ref, tl, k), th, amp))
    print()
    print('3. Night 4 C7 per group against its first group (a still block with the lamp on 30 min)')
    gs = groups(F['C7'])
    ref = R.mean_maps(gs[0])
    tl = R.choose(ref, k)
    tl0 = R.choose(ref, 0)
    for g in gs:
        mm = R.mean_maps(g)
        th, amp = R.direction(mm, ref, tl0, 0)
        print('  C7 %s Q %.4f level %.4f dir %3.0f amp %.4f' % (
            g[0]['group'][-3:], R.q(mm, ref, tl, k), R.level(mm, ref, tl, k), th, amp))
    print()
    print('4. Soft blocks per group against P3 (all): Q, level, direction / amplitude')
    ref = R.mean_maps(F['P3'])
    tl = R.choose(ref, k)
    tl0 = R.choose(ref, 0)
    for b in ('P1', 'P2'):
        for g in groups(F[b]):
            mm = R.mean_maps(g)
            th, amp = R.direction(mm, ref, tl0, 0)
            print('  %s %5.2f min  Q %.4f  level %.4f  dir %3.0f amp %.4f' % (
                b, (g[0]['t'] - stop6) / 6e4, R.q(mm, ref, tl, k), R.level(mm, ref, tl, k), th, amp))


if __name__ == '__main__':
    main()
