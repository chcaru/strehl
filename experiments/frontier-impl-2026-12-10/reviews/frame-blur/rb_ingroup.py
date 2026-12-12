"""Review of lane frame-blur: this review's in-group measure (Qg, direction) on any measured stack, beside the lane's
rule 2 verdict, for the out-of-sample stacks whose flags have no known truth.

  python rb_ingroup.py <measure dir> <tag> [...]

Same definitions as rb_analyse.py (Qg: median over the four colour planes of the member's y-over-x strip power against
the other three members'; theta from the quadratic fit on the green planes). Threshold for Qg: 0.978, n1's lowest
(set on the beetle's still stack, not on these).
"""
import gzip
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_analyse as A  # noqa: E402

AX = ['x', '45', 'y', '135']
mdir = pathlib.Path(sys.argv[1])
for tag in sys.argv[2:]:
    rows = [json.loads(l) for l in gzip.open(mdir / ('rows-%s.jsonl.gz' % tag), 'rt')]
    groups = A.fb_detect.groups_of(rows)
    res = []
    for k, mem in groups.items():
        if len(mem) != 4:
            continue
        d = A.fb_detect.detector(mem, 'sec')
        sp = [A.load_npz(mdir, m['stack'], m['frame']) for m in mem]
        G = np.median(np.stack([sum(s[c]['norm'][:, A.SEL].sum(1) for c in ('G1', 'G2')) for s in sp]), 0)
        clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in A.COL]), 0) for s in sp]), 0)
        G = np.where(clip > 0, -np.inf, G)
        tiles = np.argsort(-G)[:16]
        S = np.array([[s[c]['norm'][tiles].sum(0) for c in A.COL] for s in sp])
        Y, X = S[:, :, A.YS].sum(-1), S[:, :, A.XS].sum(-1)
        for i, m in enumerate(mem):
            oth = [j for j in range(4) if j != i]
            qy = np.sqrt(np.maximum(Y[i] / Y[oth].mean(0), 1e-6))
            qx = np.sqrt(np.maximum(X[i] / X[oth].mean(0), 1e-6))
            th, e1, e0 = A.direction(S[i, 1] + S[i, 2], (S[oth, 1] + S[oth, 2]).mean(0))
            flag = d is not None and d['s'][i] < 0.94 and d['aniso'][i] < 0.96
            res.append(dict(ordinal=m['ordinal'], member=m['member'], tier=m.get('tier', 'base'), flag=flag,
                            s=None if d is None else d['s'][i], axis=None if d is None else AX[d['axis'][i]],
                            Qg=float(np.median(qy / qx)), qx=float(np.median(qx)), theta=th))
    q = np.array([r['Qg'] for r in res])
    fl = [r for r in res if r['flag']]
    print('%s (%s): members %d, lane flags %d, Qg < 0.978: %d, both %d; Qg quantiles 1/5/50: %s' % (
        tag, rows[0]['stack'], len(res), len(fl), int((q < 0.978).sum()), sum(r['Qg'] < 0.978 for r in fl),
        np.round(np.percentile(q, [1, 5, 50]), 3)))
    for r in sorted(fl, key=lambda r: r['s']):
        print('    lane flag plane %2d member %d %-9s s %.3f axis %-3s | review Qg %.3f Qx %.3f theta %.1f' % (
            r['ordinal'], r['member'], r['tier'], r['s'], r['axis'], r['Qg'], r['qx'], r['theta']))
    lo = [r for r in res if r['Qg'] < 0.95 and not r['flag']]
    for r in sorted(lo, key=lambda r: r['Qg'])[:5]:
        print('    review only plane %2d member %d %-9s Qg %.3f theta %.1f (lane s %s)' % (
            r['ordinal'], r['member'], r['tier'], r['Qg'], r['theta'], None if r['s'] is None else round(r['s'], 3)))
