"""Lane gate-windows: what each estimator did with a stack's groups, and which groups change fate.

  python counts.py <tag> <witness record.json> <windows-first record.json> <out.json> [k when the stack has none]

The records are the renders' `<out>.four-shot-groups.json`. Fates: assembled, rebuilt (N11), one shot. A group's
reason class is the gate's reason up to its first number.

The residual a group leaves (item 2 of the brief): under `windows-first` the record keeps, per group the windows
placed, the green witness run again at the windows' integer offsets (`witness_pair_shift_at_windows_offsets`). Its
pair shift reads k times the pair's true fractional displacement (k about 1.3 on real groups, by content, lane p4a);
the windows' residual difference is what the assembly compensates. k is fitted per stack on the groups both
estimators assemble (least squares through zero on every pair axis whose windows difference exceeds 0.05); a stack
where no group is assembled by both (the rig's case g) takes k from the command line, stated. A group's
residual = the larger pair's |witness / k - windows difference|, in photosites: what compensation by the windows leaves
as the witness sees it. How it can be fooled: k depends on content, so a group unlike the stack's accepted ones reads
off in proportion to its pair difference (reported beside it); a fault both estimators share is invisible.
"""
import json
import re
import sys

import numpy as np


def load(p):
    with open(p, encoding='utf-8') as f:
        d = json.load(f)
    return {g['frame']: g for g in d['groups']}, d


def cls(reason):
    if not reason:
        return 'pass'
    m = re.split(r'[\d(\[]', reason, maxsplit=1)[0].strip()
    return m


def pair_data(g):
    """(witness pair shift at the windows' offsets, windows residual differences) per pair, or None."""
    w = g.get('windows') or {}
    ps = w.get('witness_pair_shift_at_windows_offsets')
    wit = g.get('witness') or {}
    pm = wit.get('pair_members')
    if not w.get('used') or ps is None or pm is None:
        return None
    res = [[0.0, 0.0]] + [m['residual'] for m in g['members']]
    out = []
    for (a, b), s in zip(pm, ps):
        if s is None or any(v is None for v in s) or any(v is None for v in res[a] + res[b]):
            return None
        out.append((np.array(s, float), np.array([res[b][0] - res[a][0], res[b][1] - res[a][1]])))
    return out


def main(tag, wit_p, win_p, out_p, k_fallback=None):
    A, da = load(wit_p)
    B, db = load(win_p)
    assert da['offsets_mode'] == 'witness' and db['offsets_mode'] == 'windows-first', (da['offsets_mode'], db['offsets_mode'])
    frames = sorted(set(A) | set(B))
    fates = ['assembled', 'rebuilt', 'one shot']
    count = {k: {f: sum(1 for g in X.values() if g['verdict'] == f) for f in fates} for k, X in (('witness', A), ('windows', B))}
    trans = {}
    for fr in frames:
        a, b = A.get(fr), B.get(fr)
        key = '%s -> %s' % (a['verdict'] if a else '-', b['verdict'] if b else '-')
        trans[key] = trans.get(key, 0) + 1
    reasons = {}
    for k, X in (('witness', A), ('windows', B)):
        r = {}
        for g in X.values():
            if g['verdict'] != 'assembled':
                c = cls(g.get('reason'))
                r[c] = r.get(c, 0) + 1
        reasons[k] = r
    placed = sum(1 for g in B.values() if (g.get('windows') or {}).get('used'))
    # k from groups both assemble.
    xs, ys = [], []
    for fr in frames:
        a, b = A.get(fr), B.get(fr)
        if not (a and b and a['verdict'] == 'assembled' and b['verdict'] == 'assembled'):
            continue
        pdat = pair_data(b)
        if not pdat:
            continue
        for s, d in pdat:
            for ax in range(2):
                if abs(d[ax]) > 0.05:
                    xs.append(d[ax])
                    ys.append(s[ax])
    xs, ys = np.array(xs), np.array(ys)
    k = float((xs * ys).sum() / (xs * xs).sum()) if len(xs) else float('nan')
    k_used = k if np.isfinite(k) else (float(k_fallback) if k_fallback else float('nan'))
    kse = float(np.sqrt(((ys - k * xs) ** 2).sum() / max(len(xs) - 1, 1) / (xs * xs).sum())) if len(xs) > 1 else float('nan')

    def residual(g):
        pdat = pair_data(g)
        if not pdat or not np.isfinite(k_used):
            return None, None
        worst, dmax = 0.0, 0.0
        for s, d in pdat:
            worst = max(worst, float(np.hypot(*(s / k_used - d))))
            dmax = max(dmax, float(np.hypot(*d)))
        return worst, dmax

    rows = []
    both, changed_res = [], []
    for fr in frames:
        a, b = A.get(fr), B.get(fr)
        if not (a and b):
            continue
        r, dmax = residual(b)
        if a['verdict'] == 'assembled' and b['verdict'] == 'assembled' and r is not None:
            both.append(r)
        if a['verdict'] != b['verdict']:
            wm = (b.get('windows') or {}).get('members') or []
            sig = max((max(m['sigma']) for m in wm if m.get('sigma') and None not in m['sigma']), default=None)
            spr = max((max(m['spread']) for m in wm if m.get('spread') and None not in m['spread']), default=None)
            rows.append({
                'frame': fr, 'plane': b['plane'],
                'witness': {'verdict': a['verdict'], 'reason': a.get('reason'),
                            'offsets': [m['offset'] for m in a['members']],
                            'residual': [m['residual'] for m in a['members']]},
                'windows': {'verdict': b['verdict'], 'reason': b.get('reason'), 'placed': (b.get('windows') or {}).get('used'),
                            'positions': [m.get('position') for m in wm], 'max_sigma': sig, 'max_spread': spr,
                            'local_px': (b.get('witness') or {}).get('local_px')},
                'residual_after_assembly': r, 'largest_pair_difference': dmax,
            })
            if r is not None and b['verdict'] == 'assembled':
                changed_res.append(r)

    def summ(v):
        v = np.array(v, float)
        if not len(v):
            return None
        return {'n': int(len(v)), 'median': float(np.median(v)), 'p90': float(np.percentile(v, 90)), 'max': float(v.max())}

    out = {'tag': tag, 'groups': len(frames), 'fates': count, 'transitions': trans, 'refusal_classes': reasons,
           'windows_placed': placed, 'k': k, 'k_se': kse, 'k_used': k_used, 'k_values': int(len(xs)),
           'residual_both_assemble': summ(both), 'residual_changed_now_assembled': summ(changed_res),
           'changed': rows}
    with open(out_p, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    print(tag, 'groups', len(frames), 'witness', count['witness'], 'windows', count['windows'], 'placed', placed)
    print('  transitions', trans)
    print('  refusals witness', reasons['witness'])
    print('  refusals windows', reasons['windows'])
    print('  k %.3f +- %.3f (%d values; used %.3f); residual both %s; changed->assembled %s' % (
        k, kse, len(xs), k_used, out['residual_both_assemble'], out['residual_changed_now_assembled']))
    for r in rows:
        print('  plane %s frame %s: %s (%s) -> %s (%s) residual %s pairdiff %s sigma %s spread %s local %s' % (
            r['plane'], r['frame'], r['witness']['verdict'], (r['witness']['reason'] or '')[:60], r['windows']['verdict'],
            (r['windows']['reason'] or '')[:60],
            None if r['residual_after_assembly'] is None else round(r['residual_after_assembly'], 3),
            None if r['largest_pair_difference'] is None else round(r['largest_pair_difference'], 3),
            None if r['windows']['max_sigma'] is None else round(r['windows']['max_sigma'], 4),
            None if r['windows']['max_spread'] is None else round(r['windows']['max_spread'], 3),
            None if r['windows']['local_px'] is None else round(r['windows']['local_px'], 3)))


if __name__ == '__main__':
    main(*sys.argv[1:6])
