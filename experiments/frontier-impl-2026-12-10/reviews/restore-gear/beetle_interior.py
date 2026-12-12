"""Review of lane restore-gear, beetle pass: single-frame sharpness at best focus on tiles whose best plane is
inside every stack's range (plane 2 to 29 in all four), from frames.py's rows.

  python beetle_interior.py <frames.jsonl>

Per tile, the best plane's s_mid and s_hi (first members, retakes replacing their group); the stacks against each
other tile by tile (amplitude, sqrt of the power ratio); and the same for the best plane's four members against
member 1 (a member blurred alone would show), and for the planes either side of the best (the focus curve's width:
a focus slip or a softer system widens it).
"""
import collections
import json
import sys

import numpy as np

NAMES = {'stack-1797077710177-12054': 'n1', 'stack-1797078314399-12054': 'n2',
         'stack-1797078967033-12054': 'n3', 'stack-1797079348439-12054': 'n4'}


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    by = collections.defaultdict(dict)
    mem = collections.defaultdict(dict)
    for r in rows:
        n = NAMES[r['stack']]
        mem[n][(r['ordinal'], r['member'])] = r  # later (retake) replaces
        if r['member'] == 1:
            by[n][r['ordinal']] = r
    M, H, A = {}, {}, {}
    for n in by:
        planes = [by[n][k] for k in sorted(by[n])]
        M[n] = np.array([p['s_mid'] for p in planes])
        H[n] = np.array([p['s_hi'] for p in planes])
        A[n] = M[n].argmax(0)
    ok = np.ones(M['n1'].shape[1], bool)
    for n in M:
        ok &= (A[n] >= 2) & (A[n] <= 29)
    print('tiles with an interior best plane in all four stacks: %d of %d' % (ok.sum(), ok.size))
    for a, b in (('n2', 'n4'), ('n2', 'n1'), ('n4', 'n3'), ('n1', 'n3')):
        pa = np.sqrt(M[a].max(0)[ok] / M[b].max(0)[ok])
        ha = np.sqrt(H[a].max(0)[ok] / H[b].max(0)[ok])
        print('%s / %s at best focus: mid %.3f [%.3f, %.3f]; hi %.3f [%.3f, %.3f]; best plane %+.1f' % (
            a, b, np.median(pa), *np.percentile(pa, [25, 75]), np.median(ha), *np.percentile(ha, [25, 75]),
            np.median(A[a][ok] - A[b][ok])))
    print('focus-curve width: s_mid at best +-3 planes over best (median over the interior tiles)')
    for n in ('n1', 'n2', 'n3', 'n4'):
        idx = np.arange(M[n].shape[1])[ok]
        best = A[n][ok]
        lo = np.array([M[n][max(b - 3, 0), i] for b, i in zip(best, idx)])
        hi = np.array([M[n][min(b + 3, 31), i] for b, i in zip(best, idx)])
        pk = M[n].max(0)[ok]
        print('  %s: -3 %.3f, +3 %.3f; best plane median %.0f' % (n, np.median(lo / pk), np.median(hi / pk),
                                                                    np.median(best)))
    print('members at the best plane, against member 1 (s_mid, median over the interior tiles)')
    for n in ('n1', 'n2', 'n3', 'n4'):
        idx = np.arange(M[n].shape[1])[ok]
        best = A[n][ok]
        r = []
        for m in (2, 3, 4):
            v = np.array([mem[n][(b, m)]['s_mid'][i] / mem[n][(b, 1)]['s_mid'][i] for b, i in zip(best, idx)])
            r.append(np.median(np.sqrt(v)))
        print('  %s: members 2/3/4 over 1: %s' % (n, ' '.join('%.3f' % v for v in r)))


if __name__ == '__main__':
    main()
