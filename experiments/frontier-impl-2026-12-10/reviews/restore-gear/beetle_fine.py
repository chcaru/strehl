"""Review of lane restore-gear, beetle pass: fine detail of single frames, full-resolution green (frames.py
`fine`: rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 cycles/px over the tile's mean squared), at each tile's best plane.

  python beetle_fine.py <frames2.jsonl>

Best plane per tile and stack = the plane where ring 2 peaks (first members; a retake replaces its group). Tiles
kept: best plane inside 2..29 in all four stacks. Reported: stack against stack (amplitude, sqrt of the power
ratio) per ring at best focus; every member at the best plane against member 1; and per plane through the stack
the median over kept tiles of ring 2 at that plane over the same tile's best in n4 (to see whether n2's frames are
softer everywhere or only in some planes).
"""
import collections
import json
import sys

import numpy as np

NAMES = {'stack-1797077710177-12054': 'n1', 'stack-1797078314399-12054': 'n2',
         'stack-1797078967033-12054': 'n3', 'stack-1797079348439-12054': 'n4'}


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    first = collections.defaultdict(dict)
    mem = collections.defaultdict(dict)
    for r in rows:
        n = NAMES[r['stack']]
        mem[n][(r['ordinal'], r['member'])] = r
        if r['member'] == 1:
            first[n][r['ordinal']] = r
    F = {n: np.array([first[n][k]['fine'] for k in sorted(first[n])]) for n in first}  # planes x tiles x rings
    A = {n: F[n][:, :, 1].argmax(0) for n in F}
    ok = np.ones(F['n1'].shape[1], bool)
    for n in F:
        ok &= (A[n] >= 2) & (A[n] <= 29)
    print('tiles with an interior best plane (ring 2) in all four: %d of %d' % (ok.sum(), ok.size))
    best = {n: F[n].max(0) for n in F}  # tiles x rings
    print('stack over stack at best focus, rings 1 / 2 / 3, median [quartiles] of the amplitude ratio')
    for a, b in (('n2', 'n4'), ('n2', 'n1'), ('n4', 'n3'), ('n1', 'n3'), ('n4', 'n1')):
        r = np.sqrt(best[a][ok] / best[b][ok])
        print('  %s / %s: %s; best plane %+.1f' % (a, b, '  '.join(
            '%.3f [%.3f, %.3f]' % (np.median(r[:, k]), *np.percentile(r[:, k], [25, 75])) for k in range(3)),
            np.median(A[a][ok] - A[b][ok])))
    print('members at the best plane over member 1, ring 2 / ring 3 (median over kept tiles)')
    idx = np.arange(F['n1'].shape[1])[ok]
    for n in ('n1', 'n2', 'n3', 'n4'):
        out = []
        for m in (2, 3, 4):
            v2 = [mem[n][(b, m)]['fine'][i][1] / mem[n][(b, 1)]['fine'][i][1] for b, i in zip(A[n][ok], idx)]
            v3 = [mem[n][(b, m)]['fine'][i][2] / mem[n][(b, 1)]['fine'][i][2] for b, i in zip(A[n][ok], idx)]
            out.append('%.3f/%.3f' % (np.sqrt(np.median(v2)), np.sqrt(np.median(v3))))
        print('  %s: members 2, 3, 4: %s' % (n, '  '.join(out)))
    print('ring 2 per plane over the same tile\'s best in its own stack (median over kept tiles): the focus sweep')
    for n in ('n1', 'n2', 'n3', 'n4'):
        prof = np.median(F[n][:, ok, 1] / best[n][ok, 1], axis=1)
        print('  %s: %s' % (n, ' '.join('%.2f' % v for v in prof)))


if __name__ == '__main__':
    main()
