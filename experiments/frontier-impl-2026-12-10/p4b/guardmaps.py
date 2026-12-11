"""Lane p4b, the guard: real groups' guard maps (from `p4b-exact-probe groups`) under trial thresholds.

  python guardmaps.py <g-stack.json> ...

Per group: tiles with samples, tiles with detail (>= DETAIL), disagreeing tiles (chi over CHI) among them, the largest
cluster of disagreeing measurable tiles (eight neighbours). Then, for trial thresholds, how many groups each rule
would send back. On still groups every one sent back is a false alarm; a group with real motion would be a true one,
so the groups sent back are listed for inspection.
"""
import itertools
import json
import sys

import numpy as np


def clusters(flag, tx, ty):
    seen = np.zeros_like(flag)
    best = 0
    for s in np.flatnonzero(flag):
        if seen[s]:
            continue
        seen[s] = True
        stack, size = [s], 0
        while stack:
            c = stack.pop()
            size += 1
            x, y = c % tx, c // tx
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < tx and 0 <= ny < ty:
                        n = ny * tx + nx
                        if flag[n] and not seen[n]:
                            seen[n] = True
                            stack.append(n)
        best = max(best, size)
    return best


def load(paths):
    out = []
    for p in paths:
        d = json.load(open(p))
        for g in d['groups']:
            m = (g.get('exact') or {}).get('guard_map')
            if not m:
                continue
            chi = np.array([np.nan if v is None else v for v in m['chi_max']], float)
            det = np.array([np.nan if v is None else v for v in m['detail']], float)
            n = np.array(m['n_min'])
            out.append((p.split('/')[-1].split('\\')[-1], g['index'], m['tx'], m['ty'], chi, det, n))
    return out


def judge(chi, det, n, tx, ty, CHI, DETAIL, CLUSTER, SHARE=0.02):
    ok = n >= 64
    meas = ok & (det >= DETAIL)
    dis = meas & (chi > CHI)
    cl = clusters(dis, tx, ty)
    nm, nd = int(meas.sum()), int(dis.sum())
    back = cl >= CLUSTER or (nm > 0 and nd > SHARE * nm and nd >= CLUSTER)
    return back, nm, nd, cl


def main(paths):
    groups = load(paths)
    print('groups with a guard map:', len(groups))
    for name, i, tx, ty, chi, det, n in groups:
        back, nm, nd, cl = judge(chi, det, n, tx, ty, 3.0, 1.0, 3)
        allchi = int(((n >= 64) & (chi > 3.0)).sum())
        if allchi or back:
            print('  %s g%03d: disagreeing (any detail) %d; measurable %d, disagreeing %d, cluster %d -> %s; '
                  'chi max %.2f' % (name, i, allchi, nm, nd, cl, 'BACK' if back else 'assembled', np.nanmax(chi)))
    meas = [int(((n >= 64) & (det >= 1.0)).sum()) for _, _, _, _, chi, det, n in groups]
    print('measurable tiles per group (detail >= 1): median %d, 10th pct %d, largest %d' % (
        np.median(meas), np.percentile(meas, 10), max(meas)))
    print('trial thresholds: groups sent back (of %d)' % len(groups))
    for CHI, DETAIL, CLUSTER in itertools.product((1.6, 1.8, 2.0, 2.5, 3.0), (0.25, 0.5, 1.0), (2, 3, 4)):
        k = sum(judge(chi, det, n, tx, ty, CHI, DETAIL, CLUSTER)[0] for _, _, tx, ty, chi, det, n in groups)
        print('  chi %.1f detail %.1f cluster %d: %d' % (CHI, DETAIL, CLUSTER, k))


if __name__ == '__main__':
    main(sys.argv[1:])
