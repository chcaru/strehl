"""Review of rig night 4: the kept blocks re-measured from the RAWs with this review's spectra (rb_measure.py), and the
reference choices compared.

  python rb_n4score.py <measure dir> <lane score dir> <out.json>

Spectra: `<measure dir>/spec/<stack>/<frame>.npz` for C7, F-on 2, n1 and n3 (rb_measure.py, unchanged).
References, each the mean spectrum of its frames on 16 tiles chosen on them (rb_analyse's rule):
- `C7g0`: C7's first group only (the lane's reference, as `n4score.py ref` builds it);
- `C7all`: all 32 frames of C7;
- `C7logo`: for a C7 frame, the other seven groups of C7 (the null: how C7 reads against itself);
- `n1`: night 3's n1 group nearest 62 739 (62 743), the lane's first reference.
Per frame: Qa (median over the four colour planes of sqrt((Y/Y_ref)/(X/X_ref))) and theta (rb_analyse.direction on
the green planes). Also n3's frames against n1 at the same plane (theta of night 3's smear measured the same way as
tonight's, absolute, not in-group).
The lane's per-frame rows (`<lane score dir>/C7.json`, `Fon2_1.json`) are compared frame by frame.
"""
import gzip
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_analyse as A  # noqa: E402

mdir, ldir, outp = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
C7, FON2 = 'stack-1797160264562-33580', 'stack-1797164725806-33580'
N1, N3 = 'stack-1797077710177-12054', 'stack-1797078967033-12054'


def rows(tag):
    return [json.loads(l) for l in gzip.open(mdir / ('rows-%s.jsonl.gz' % tag), 'rt')]


def spec(r):
    return A.load_npz(mdir, r['stack'], r['frame'])


def ref_of(specs):
    G = np.median(np.stack([sum(s[c]['norm'][:, A.SEL].sum(1) for c in ('G1', 'G2')) for s in specs]), 0)
    clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in A.COL]), 0) for s in specs]), 0)
    tiles = np.argsort(-np.where(clip > 0, -np.inf, G))[:16]
    S = np.array([[s[c]['norm'][tiles].sum(0) for c in A.COL] for s in specs]).mean(0)
    return S, tiles


def qa(s, ref):
    S_ref, tiles = ref
    Sr = np.array([s[c]['norm'][tiles].sum(0) for c in A.COL])
    q = np.sqrt(np.maximum((Sr[:, A.YS].sum(-1) / S_ref[:, A.YS].sum(-1)) / (Sr[:, A.XS].sum(-1) / S_ref[:, A.XS].sum(-1)), 1e-6))
    th, _, _ = A.direction(Sr[1] + Sr[2], S_ref[1] + S_ref[2])
    return float(np.median(q)), float(th)


rc7 = sorted([r for r in rows('C7') if r['tier'] == 'base'], key=lambda r: (r['ordinal'], r['member']))
rf2 = sorted([r for r in rows('Fon2') if r['tier'] == 'base'], key=lambda r: (r['ordinal'], r['member']))
s7 = {r['frame']: spec(r) for r in rc7}
groups7 = {}
for r in rc7:
    groups7.setdefault(r['group'], []).append(r['frame'])
g0 = list(groups7)[0]
refs = {'C7g0': ref_of([s7[f] for f in groups7[g0]]), 'C7all': ref_of(list(s7.values()))}
rn1 = [r for r in rows('n1') if r['tier'] == 'base']
near = min({r['focus'] for r in rn1}, key=lambda f: abs(f - 62739))
refs['n1'] = ref_of([spec(r) for r in rn1 if r['focus'] == near][:4])
out = dict(n1_focus=near, C7_group0=g0, frames=[])
for blk, rs in (('C7', rc7), ('Fon2', rf2)):
    for r in rs:
        s = s7[r['frame']] if blk == 'C7' else spec(r)
        row = dict(block=blk, frame=r['frame'], group=r['group'], member=r['member'], t_ms=r['t_ms'])
        for n, ref in refs.items():
            row['Qa_' + n], row['th_' + n] = qa(s, ref)
        if blk == 'C7':
            others = [s7[f] for g, fs in groups7.items() if g != r['group'] for f in fs]
            row['Qa_C7logo'], row['th_C7logo'] = qa(s, ref_of(others))
        out['frames'].append(row)
# lane rows, frame by frame
lane = {}
for tag, blk in (('C7', 'C7'), ('Fon2_1', 'Fon2')):
    for r in json.load(open(ldir / ('%s.json' % tag)))['rows']:
        lane[(blk, r['frame'])] = r
diffs = {'C7g0': [], 'n1': []}
for f in out['frames']:
    lr = lane.get((f['block'], f['frame']))
    if lr:
        if 'Qa_' + C7 in lr:  # the lane scored C7 against n1 and A only (C7 became the reference afterwards)
            diffs['C7g0'].append(abs(f['Qa_C7g0'] - lr['Qa_' + C7]))
            f['lane_Qa_C7'] = lr['Qa_' + C7]
        diffs['n1'].append(abs(f['Qa_n1'] - lr['Qa_' + N1]))
        f['lane_Qa_n1'] = lr['Qa_' + N1]
out['repro'] = {k: dict(n=len(v), max_abs=float(max(v)) if v else None) for k, v in diffs.items()}
# n3 against n1 at the same plane: theta of night 3's smear, absolute
rn3 = [r for r in rows('n3') if r['tier'] == 'base']
n1planes = {}
for r in rn1:
    n1planes.setdefault(r['ordinal'], []).append(r)
th3 = []
for o in sorted({r['ordinal'] for r in rn3}):
    if o not in n1planes:
        continue
    ref = ref_of([spec(r) for r in n1planes[o][:4]])
    for r in [x for x in rn3 if x['ordinal'] == o]:
        q, th = qa(spec(r), ref)
        th3.append(dict(ordinal=o, member=r['member'], Qa=q, theta=th))
out['n3_vs_n1'] = th3
outp.write_text(json.dumps(out))


def summ(v):
    v = np.array(v)
    return 'median %.3f p10 %.3f min %.3f share<0.970 %.2f' % (np.median(v), np.percentile(v, 10), v.min(), (v < 0.970).mean())


print('reproduction of the lane, frame by frame:', out['repro'])
for blk in ('C7', 'Fon2'):
    fs = [f for f in out['frames'] if f['block'] == blk]
    for n in ('C7g0', 'C7all', 'n1') + (('C7logo',) if blk == 'C7' else ()):
        th = [f['th_' + n] for f in fs if f['Qa_' + n] < 0.97]
        print('%-5s vs %-6s %s | theta of the smeared: %s' % (blk, n, summ([f['Qa_' + n] for f in fs]),
                                                             '%.1f' % np.median(th) if th else '-'))
t3 = np.array([(x['Qa'], x['theta']) for x in th3])
for lo, hi in ((0, 0.85), (0.85, 0.92), (0.92, 0.97)):
    sel = (t3[:, 0] >= lo) & (t3[:, 0] < hi)
    if sel.any():
        print('n3 vs n1 same plane, Qa in [%.2f, %.2f): n %d, theta median %.1f, quartiles %s' % (
            lo, hi, sel.sum(), np.median(t3[sel, 1]), np.round(np.percentile(t3[sel, 1], [25, 75]), 1)))
