"""Review of round 14: night 5's 0.55 and 0.93, re-measured with this review's spectra (rb_measure.py), and what a
focus or time difference between the still arm and a block does to the same ratio.

  python rb_n5.py <measure dir>

Blocks: S-on and S-after (16 planes each, A1's planes 1 to 16, 1 s). Still arms A1, A2, A3 (32 planes, 1 s).
References per plane, each the mean spectrum of its frames on 16 tiles chosen on them (rb_analyse's rule):
- `lane`: member 1 of A1 and of A3 (the lane's choice);
- `A1A3all`: all eight members of A1 and A3;
- `A1`: A1's four members only.
Qa = median over the four colour planes of sqrt((Y/Y_ref)/(X/X_ref)).
Controls: A2 (not in the references) against `lane`; A3 against `A1` (30 min apart: what time alone does); A2's frames
at plane p against the `lane` reference of plane p + k, k = -2..2 (9 focus units a plane: what a focus difference does).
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
    g = {}
    for l in gzip.open(mdir / ('rows-%s.jsonl.gz' % tag), 'rt'):
        r = json.loads(l)
        if r['tier'] == 'base':
            g.setdefault(r['ordinal'], {}).setdefault(r['group'], []).append(r)
    return {o: sorted([v for v in gs.values() if len(v) == 4][-1], key=lambda r: r['member'])
            for o, gs in g.items() if any(len(v) == 4 for v in gs.values())}


cache = {}


def spec(r):
    k = (r['stack'], r['frame'])
    if k not in cache:
        cache[k] = A.load_npz(mdir, r['stack'], r['frame'])
    return cache[k]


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


R = {t: rows(t) for t in ('A1', 'A2', 'A3', 'Son', 'Saft')}
print('planes: A1 %d, A2 %d, A3 %d, S-on %d, S-after %d' % tuple(len(R[t]) for t in ('A1', 'A2', 'A3', 'Son', 'Saft')))
foc = {t: {o: m[0]['focus'] for o, m in R[t].items()} for t in R}
same = all(foc['Son'][o] == foc['A1'][o] for o in foc['Son'] if o in foc['A1'])
print('S-on planes at A1 focus positions:', same, '; S-after:', all(foc['Saft'][o] == foc['A1'][o] for o in foc['Saft'] if o in foc['A1']))
refs = {}
for o in R['A1']:
    if o in R['A3']:
        refs.setdefault('lane', {})[o] = ref_of([spec(R['A1'][o][0]), spec(R['A3'][o][0])])
        refs.setdefault('A1A3all', {})[o] = ref_of([spec(m) for m in R['A1'][o] + R['A3'][o]])
        refs.setdefault('A1', {})[o] = ref_of([spec(m) for m in R['A1'][o]])


def summ(v):
    v = np.array(v)
    return 'median %.3f p10 %.3f min %.3f under 0.970 %d of %d' % (np.median(v), np.percentile(v, 10), v.min(),
                                                                   (v < 0.97).sum(), len(v))


out = {}
for blk in ('Son', 'Saft', 'A2'):
    for rn in ('lane', 'A1A3all', 'A1'):
        v = [qa(spec(m), refs[rn][o]) for o, ms in R[blk].items() if o in refs[rn] for m in ms]
        out['%s vs %s' % (blk, rn)] = v
        print('%-5s vs %-8s %s' % (blk, rn, summ(v)))
v = [qa(spec(m), refs['A1'][o]) for o, ms in R['A3'].items() if o in refs['A1'] for m in ms]
print('A3    vs A1 only (time alone, 30 min) %s' % summ(v))
for k in (-2, -1, 1, 2):
    v = [qa(spec(m), refs['lane'][o + k]) for o, ms in R['A2'].items() if o + k in refs['lane'] for m in ms]
    out['A2 offset %+d' % k] = v
    print('A2 against the lane reference %+d plane (%+d focus units): %s' % (k, 9 * k, summ(v)))
pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else 'n5.json').write_text(json.dumps(out))
