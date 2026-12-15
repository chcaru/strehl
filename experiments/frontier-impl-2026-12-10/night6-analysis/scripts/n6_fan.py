"""Night 6 analysis, question 2: is tonight (bathroom fan off) stiller than the fan-on nights?

  python n6_fan.py <replay dir> <rig records dir> <settle.json> <out dir>

Per block, five measures (each says in which direction it can be fooled, in the record):
1. The checker's smear measure (candidate 14's `strehl-cli follow`, switch on; night 5's A2, A3, B1 to B3 from the rig
   lane's candidate 10 replays, the same measure, n6_checker_same.py): share of members flagged, member score median
   and 10th percentile (in-group: a member against its group's sharpest).
2. The four-shot position residual: rms and 90th percentile of the checker's witness pair shifts (px).
3. The reviewer's in-group M: share of members with Qg < 0.978 (night 4's deleted blocks from their stored rows).
4. Qa spread inside a block: the block's median less its 10th percentile, against a still reference of the same
   night at the same focus (fixed-focus blocks) or, for the through-focus A arms, each member against the other three
   at its plane (leave one member out).
5. Drift (n6_drift.py output): fixed-focus blocks, shift sd over groups after the linear slope, and the slope;
   through-focus arms, the plane-to-plane step sd after a quadratic trend.

Then, per measure: the fan-on blocks (their range, and per night), tonight's blocks, the night-to-night spread of the
fan-on nights, and the smallest night-level difference one new night could show at 95 % (a t-interval for one new
night against the fan-on nights' mean: t(0.975, k-1) * s * sqrt(1 + 1/k), k fan-on nights).
"""
import json
import pathlib
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n6_common as C  # noqa: E402

rep, rec, settle, out = (pathlib.Path(a) for a in sys.argv[1:5])
EXP = pathlib.Path(__file__).resolve().parents[2]
lines = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def journal(p):
    rows = [json.loads(l) for l in open(p, encoding='utf-8-sig') if l.strip()]
    return [r for r in rows if r.get('members') == 4]


def checker(p):
    rows = journal(p)
    sh, sc, fl = [], [], []
    for r in rows:
        for s in r.get('witness_pair_shift_px') or []:
            sh.append(float(np.hypot(*s)))
        for m in (r.get('smear') or {}).get('members') or []:
            sc.append(m['score'])
            fl.append(bool(m['flagged']))
    sh = np.array(sh)
    return dict(groups=len(rows), flag_share=float(np.mean(fl)), score_med=float(np.median(sc)),
                score_p10=float(np.percentile(sc, 10)), shift_rms=float(np.sqrt(np.mean(sh ** 2))),
                shift_p90=float(np.percentile(sh, 90)))


# blocks: (night, fan, kind, tag, journal path, minutes since the stop (start), note)
J = {
    'P3': rep / 'P3', 'P4': rep / 'P4', 'P5': rep / 'P5', 'A6': rep / 'A6', 'B6': rep / 'B6', 'P1': rep / 'P1',
    'P2': rep / 'P2', 'C7': rep / 'C7', 'Fon2': rep / 'Fon2', 'A1': rep / 'A1', 'Son': rep / 'Son',
    'Start': rep / 'Start', 'n1': rep / 'n1',
    'A2': rec / 'night5' / 'replay-A2', 'A3': rec / 'night5' / 'replay-A3', 'B1': rec / 'night5' / 'replay-B1',
    'B2': rec / 'night5' / 'replay-B2', 'B3': rec / 'night5' / 'replay-B3',
}
META = {  # night, fan, kind; minutes after the last furnace stop at the block's start (records)
    'n1': (3, 'on', 'thru 1 s 32', 15.6), 'C7': (4, 'on', 'fixed 1 s 8', 24.9),
    'A1': (5, 'on', 'thru 1 s 32', 15.2), 'A2': (5, 'on', 'thru 1 s 32', 40.7), 'A3': (5, 'on', 'thru 1 s 32', 48.6),
    'B1': (5, 'on', 'thru 3.2 s 15', 19.4), 'B2': (5, 'on', 'thru 3.2 s 15', 36.6),
    'B3': (5, 'on', 'thru 3.2 s 15', 52.6),
    'P3': (6, 'off', 'fixed 1 s 8', 11.2), 'P4': (6, 'off', 'fixed 1 s 8', 13.2), 'P5': (6, 'off', 'fixed 1 s 8', 15.2),
    'A6': (6, 'off', 'thru 1 s 32', 16.1), 'B6': (6, 'off', 'thru 3.2 s 15', 20.1),
    'P1': (6, 'off', 'fixed 1 s 8 (soft: 7 min)', 7.4), 'P2': (6, 'off', 'fixed 1 s 8 (soft: 9 min)', 9.2),
    'Fon2': (4, 'on', 'fixed 1 s 24 (furnace running)', -1), 'Son': (5, 'on', 'thru 1 s 16 (furnace running)', -1),
    'Start': (5, 'on', 'thru 1 s 8 (product start)', 15.0),
}
T = {}
for t, d in J.items():
    T[t] = dict(tag=t, night=META[t][0], fan=META[t][1], kind=META[t][2], since=META[t][3],
                **checker(d / 'journal.jsonl'))

# M and rule 2 on kept frames
kept = ('P1', 'P2', 'P3', 'P4', 'P5', 'A6', 'B6', 'C7', 'A1', 'n1', 'Fon2', 'Son', 'Start')
for t in kept:
    rs = C.rows(t)
    gs = C.groups(rs)
    qg, l2 = [], []
    for mem in gs.values():
        qg += C.ingroup(mem)
        f, _ = C.lane_rule2(mem)
        if f:
            l2 += f
    T[t]['M_share'] = float(np.mean(np.array(qg) < 0.978))
    T[t]['rule2_share'] = float(np.mean(l2)) if l2 else None

# Qa spread: fixed blocks tonight against R_late (settle.json), C7 against its own other groups
S = json.load(open(settle))
for t in ('P3', 'P4', 'P5', 'P1', 'P2'):
    v = np.array([f['Qa_late'] for f in S['frames'] if f['block'] == t])
    T[t]['Qa_spread'] = float(np.median(v) - np.percentile(v, 10))
lg = S['summary']['logo_C7']
T['C7']['Qa_spread'] = lg['median'] - lg['p10']
# through-focus arms: leave one member out at each plane
for t in ('A6', 'A1', 'n1', 'B6'):
    rs = C.rows(t)
    by = {}
    for r in rs:
        by.setdefault((r['focus'], r['group']), []).append(r)
    q = []
    for k, m in by.items():
        if len(m) != 4:
            continue
        for i, r in enumerate(m):
            ref = C.ref_of([C.spec(x) for j, x in enumerate(m) if j != i])
            q.append(C.qa(C.spec(r), ref)[0])
    q = np.array(q)
    T[t]['Qa_lomo_spread'] = float(np.median(q) - np.percentile(q, 10))
    T[t]['Qa_lomo_share_under'] = float((q < 0.970).mean())

# night 4's deleted blocks: M share and Qa spread from the stored rows
ln = EXP / 'reviews' / 'frame-blur' / 'results' / 'night4' / 'lane-rows'
N4 = {'C2': 11.8, 'C3': 14.5, 'C4': 17.1, 'C5': 19.7, 'C6': 22.3, 'Foff4': 10.6, 'Foff5': 13.2, 'Foff6': 15.8,
      'Foff7': 18.5, 'E_1': 11.1, 'D_1': 22.7, 'A2_1': 30.1, 'B_1': 37.1, 'BL1': 44.9, 'A3_1': 53.4}
for t, since in N4.items():
    rows = json.load(open(ln / ('%s.json' % t)))['rows']
    qg = np.array([r['Qg'] for r in rows if r.get('Qg') is not None])
    qa = np.array([r['Qa_stack-1797160264562-33580'] * 1.0102 if 'Qa_stack-1797160264562-33580' in r
                   else r['Qa_stack-1797077710177-12054'] / 0.917 for r in rows])
    T['n4-' + t] = dict(tag='n4-' + t, night=4, fan='on', kind='fixed 1 s %d (stored rows)' % (len(rows) // 4),
                        since=since, M_share=float(np.mean(qg < 0.978)),
                        Qa_spread=float(np.median(qa) - np.percentile(qa, 10)))

# drift
dr = {}
for p in out.glob('drift-*.json'):
    dr.update(json.load(open(p)))
for t, d in dr.items():
    if t in T:
        if d['kind'] == 'fixed':
            T[t]['drift_resid_y'] = d['resid_sd_y']
            T[t]['drift_resid_x'] = d['resid_sd_x']
            T[t]['drift_slope'] = float(np.hypot(d['slope_y_px_min'], d['slope_x_px_min']))
        else:
            T[t]['step_sd_y'] = d['step_resid_sd_y']
            T[t]['step_sd_x'] = d['step_resid_sd_x']

cols = ['night', 'fan', 'since', 'groups', 'flag_share', 'score_med', 'score_p10', 'shift_rms', 'shift_p90', 'M_share',
        'rule2_share', 'Qa_spread', 'Qa_lomo_spread', 'Qa_lomo_share_under', 'drift_resid_y', 'drift_resid_x',
        'drift_slope', 'step_sd_y', 'step_sd_x']
say('%-9s %-28s ' % ('block', 'kind') + ' '.join('%8s' % c[:8] for c in cols))
order = sorted(T, key=lambda t: (T[t]['kind'].split()[0], T[t]['kind'], T[t]['night'], t))
for t in order:
    r = T[t]
    say('%-9s %-28s ' % (t, r['kind'][:28]) + ' '.join(
        ('%8.3f' % r[c] if isinstance(r.get(c), float) else '%8s' % (r.get(c) if r.get(c) is not None else '-'))
        for c in cols))

# comparisons: still blocks only (not furnace-running, not soft P1/P2, not the product start)
still = [t for t in T if T[t]['since'] is not None and T[t]['since'] >= 10.5 and t not in ('Start',)]


def compare(measure, kinds, label, higher_is_stiller):
    on = [t for t in still if T[t]['fan'] == 'on' and T[t].get(measure) is not None and
          any(k in T[t]['kind'] for k in kinds)]
    off = [t for t in still if T[t]['fan'] == 'off' and T[t].get(measure) is not None and
           any(k in T[t]['kind'] for k in kinds)]
    if not on or not off:
        return None
    von = np.array([T[t][measure] for t in on])
    voff = np.array([T[t][measure] for t in off])
    nights = sorted({T[t]['night'] for t in on})
    nm = np.array([np.mean([T[t][measure] for t in on if T[t]['night'] == n]) for n in nights])
    k = len(nights)
    res = dict(measure=measure, label=label, blocks_on=on, blocks_off=off, on_min=float(von.min()),
               on_max=float(von.max()), on_median=float(np.median(von)), off_values=voff.tolist(),
               off_mean=float(voff.mean()), night_means=dict(zip(map(str, nights), nm.tolist())))
    # where tonight's blocks fall in the fan-on blocks (share of fan-on blocks stiller than tonight's mean)
    stiller = (von > voff.mean()) if higher_is_stiller else (von < voff.mean())
    res['share_on_stiller_than_tonight'] = float(stiller.mean())
    if k >= 2:
        s = float(np.std(nm, ddof=1))
        mde = float(stats.t.ppf(0.975, k - 1) * s * np.sqrt(1 + 1 / k))
        res.update(night_sd=s, night_mean=float(nm.mean()), mde=mde,
                   diff=float(voff.mean() - nm.mean()), detectable=bool(abs(voff.mean() - nm.mean()) > mde))
    # block-level test, ignoring nights (optimistic): Mann-Whitney
    if len(on) >= 3 and len(off) >= 2:
        u = stats.mannwhitneyu(voff, von, alternative='two-sided')
        res['mw_p_blocks'] = float(u.pvalue)
    return res


comps = []
for m, kinds, lab, hi in (
        ('flag_share', ('thru 1 s 32',), 'checker, A arms: share of members flagged', False),
        ('score_p10', ('thru 1 s 32',), 'checker, A arms: member score p10', True),
        ('score_med', ('thru 1 s 32',), 'checker, A arms: member score median', True),
        ('flag_share', ('fixed 1 s 8',), 'checker, fixed blocks: share flagged', False),
        ('score_p10', ('fixed 1 s 8',), 'checker, fixed blocks: score p10', True),
        ('flag_share', ('thru 3.2 s 15',), 'checker, B arms: share flagged', False),
        ('score_p10', ('thru 3.2 s 15',), 'checker, B arms: score p10', True),
        ('shift_rms', ('thru 1 s 32',), 'four-shot witness shift rms, A arms', False),
        ('shift_rms', ('fixed 1 s 8',), 'four-shot witness shift rms, fixed blocks', False),
        ('shift_rms', ('thru 3.2 s 15',), 'four-shot witness shift rms, B arms', False),
        ('M_share', ('fixed 1 s',), 'M share, fixed-focus 1 s blocks', False),
        ('M_share', ('thru 1 s 32',), 'M share, A arms (and n1)', False),
        ('Qa_spread', ('fixed 1 s',), 'Qa median - p10, fixed-focus blocks', False),
        ('Qa_lomo_spread', ('thru 1 s 32',), 'Qa median - p10, leave one member out, A arms', False),
        ('drift_resid_y', ('fixed 1 s 8',), 'jitter y after slope, fixed blocks', False),
        ('drift_slope', ('fixed 1 s 8',), 'slow drift, px/min, fixed blocks', False),
        ('step_sd_y', ('thru 1 s 32',), 'plane-to-plane step sd y, A arms', False)):
    c = compare(m, kinds, lab, hi)
    if c:
        comps.append(c)
say('')
for c in comps:
    say('%-46s on: %.3f..%.3f (median %.3f; %d blocks, nights %s) | off: %s (mean %.3f) | fan-on blocks stiller than '
        'tonight: %.2f' % (c['label'], c['on_min'], c['on_max'], c['on_median'], len(c['blocks_on']),
                           {k: round(v, 3) for k, v in c['night_means'].items()}, [round(v, 3) for v in c['off_values']],
                           c['off_mean'], c['share_on_stiller_than_tonight']))
    if 'mde' in c:
        say('%-46s   night sd %.3f; tonight - fan-on nights %+.3f; smallest night-level difference one night can '
            'show (95 %%) %.3f -> %s%s' % ('', c['night_sd'], c['diff'], c['mde'],
                                         'beyond it' if c['detectable'] else 'within it',
                                         '; blocks Mann-Whitney p %.3f (nights ignored)' % c['mw_p_blocks']
                                         if 'mw_p_blocks' in c else ''))
    elif 'mw_p_blocks' in c:
        say('%-46s   one fan-on night only: no night-to-night spread; blocks Mann-Whitney p %.3f (nights ignored)' % (
            '', c['mw_p_blocks']))
out.mkdir(parents=True, exist_ok=True)
(out / 'fan.json').write_text(json.dumps(dict(blocks=T, comparisons=comps)))
(out / 'fan.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
