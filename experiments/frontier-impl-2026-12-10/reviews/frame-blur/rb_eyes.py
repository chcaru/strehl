"""Review of lane frame-blur: the blind grades against the keys, the lane's flags and this review's measures.

  python rb_eyes.py <panels key.json> <panels2 key2.json> <members-review.json>

Eye positive: grade >= 1. Lane positive: rule 2 flag. M positive: Qg under n1's lowest (0.978). Ma positive: Qa under
0.970 (below the one-plane focus control's 1st percentile).
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
k1, k2 = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
M = {(m['tag'], m['ordinal'], m['group'], m['member']): m for m in json.load(open(sys.argv[3]))['members']}
for gname, key in (('grades-v1.json', k1), ('grades-v2.json', k2)):
    gr = json.load(open(HERE / 'results' / gname))
    rows = []
    for p, g in gr.items():
        if p == 'note':
            continue
        k = key[p]
        for L, grade in g.items():
            m = M[(k['stack'], k['ordinal'], k['group'], k['letters'][L])]
            rows.append(dict(p=p, stratum=k['stratum'], stack=k['stack'], member=k['letters'][L], eye=grade,
                             lane=m['flag'], s=m['s'], M=m['Qg'] < 0.978, Qg=m['Qg'], Ma=m['Qa'] < 0.970, Qa=m['Qa']))
    print('==', gname, len(rows), 'members in', len(gr) - 1, 'panels')
    for lab in ('lane', 'M', 'Ma'):
        tp = sum(r['eye'] >= 1 and r[lab] for r in rows)
        fp = sum(r['eye'] >= 1 and not r[lab] for r in rows)
        fn = sum(r['eye'] == 0 and r[lab] for r in rows)
        tn = sum(r['eye'] == 0 and not r[lab] for r in rows)
        print('  eye vs %-4s: both %3d, eye only %3d, %s only %3d, neither %3d; agreement %.2f' % (
            lab, tp, fp, lab, fn, tn, (tp + tn) / len(rows)))
    agree3 = sum((r['eye'] >= 1) == r['lane'] == r['M'] for r in rows)
    print('  eye, lane and M all agree: %d of %d (%.2f)' % (agree3, len(rows), agree3 / len(rows)))
    for st in ('still', 'none', 'mild', 'deep'):
        rs = [r for r in rows if r['stratum'] == st]
        if rs:
            print('  stratum %-5s members %3d: eye positive %2d, lane %2d, M %2d, Ma %2d' % (
                st, len(rs), sum(r['eye'] >= 1 for r in rs), sum(r['lane'] for r in rs), sum(r['M'] for r in rs),
                sum(r['Ma'] for r in rs)))
    deep = [r for r in rows if r['s'] < 0.85]
    print('  lane s < 0.85: %d members, seen by eye %d; eye grade 2: %s' % (
        len(deep), sum(r['eye'] >= 1 for r in deep),
        [(r['p'], r['stack'], round(r['s'], 3), round(r['Qg'], 3)) for r in rows if r['eye'] == 2]))
    fpos = [(r['p'], r['stack'], round(r['s'], 3), round(r['Qg'], 3)) for r in rows if r['eye'] >= 1 and not r['lane']]
    print('  eye positive, lane negative:', fpos)
