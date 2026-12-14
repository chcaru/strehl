"""Review of lane frame-blur, eighth pass: is night 2's N-stack window (planes 8 to 15, furnace running, 7 flagged
members) a true line? This review's absolute measure against N-stack-2 at the same planes (the same plan; N-stack-2
was held still to about plane 25, rig-night.md).

  python rb_nstack.py <measure dir>

Per plane of N-stack (ordinals 0 to 25, where N-stack-2 is held): each member's Qa against the mean of N-stack-2's
group at that plane (16 tiles chosen on that group; rb_analyse's strips and noise floor), and the null: each
N-stack-2 member against the mean of the other three members of its own group (same tiles).
"""
import gzip
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_analyse as A  # noqa: E402

mdir = pathlib.Path(sys.argv[1])


def rows(tag):
    out = {}
    for l in gzip.open(mdir / ('rows-%s.jsonl.gz' % tag), 'rt'):
        r = json.loads(l)
        if r['tier'] == 'base':
            out.setdefault(r['ordinal'], {}).setdefault(r['group'], []).append(r)
    return {o: sorted([v for v in g.values() if len(v) == 4][-1], key=lambda r: r['member'])
            for o, g in out.items() if any(len(v) == 4 for v in g.values())}


def spec(r):
    return A.load_npz(mdir, r['stack'], r['frame'])


def ref_of(specs):
    G = np.median(np.stack([sum(s[c]['norm'][:, A.SEL].sum(1) for c in ('G1', 'G2')) for s in specs]), 0)
    clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in A.COL]), 0) for s in specs]), 0)
    tiles = np.argsort(-np.where(clip > 0, -np.inf, G))[:16]
    return np.array([[s[c]['norm'][tiles].sum(0) for c in A.COL] for s in specs]).mean(0), tiles


def qa(s, ref):
    S_ref, tiles = ref
    Sr = np.array([s[c]['norm'][tiles].sum(0) for c in A.COL])
    return float(np.median(np.sqrt(np.maximum((Sr[:, A.YS].sum(-1) / S_ref[:, A.YS].sum(-1)) /
                                              (Sr[:, A.XS].sum(-1) / S_ref[:, A.XS].sum(-1)), 1e-6))))


n1, n2 = rows('nstack1'), rows('nstack2')
res, null = [], []
for o in sorted(set(n1) & set(n2)):
    if o > 25:
        continue
    s2 = [spec(r) for r in n2[o]]
    ref = ref_of(s2)
    for r in n1[o]:
        res.append((o, r['member'], qa(spec(r), ref)))
    for i in range(4):
        null.append(qa(s2[i], ref_of([s2[j] for j in range(4) if j != i])))
null = np.array(null)
print('null (N-stack-2 member against its other three, planes 0 to 25): median %.3f, 1st-99th %.3f-%.3f, min %.3f' % (
    np.median(null), np.percentile(null, 1), np.percentile(null, 99), null.min()))
for lo, hi in ((0, 7), (8, 15), (16, 25)):
    v = np.array([q for o, m, q in res if lo <= o <= hi])
    print('N-stack planes %2d-%2d against N-stack-2: median %.3f, p10 %.3f, min %.3f, share under the null minimum %.2f' % (
        lo, hi, np.median(v), np.percentile(v, 10), v.min(), (v < null.min()).mean()))
for o in range(8, 16):
    print('  plane %2d: %s' % (o, ' '.join('%.3f' % q for oo, m, q in res if oo == o)))
