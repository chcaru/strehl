"""Root, P4: read memberstack.py's results. Where the four shots of a group sit against the nominal sequence,
by series, and (for the product stack) against the engine's verdict on the same groups.

  python memberstack_an.py <out.json> <tag>[:first:count[:label]] ... [--engine <tag>=<engine log extract>]

Per series: rms of each member's residual from its nominal place (y and x, photosites), the share of groups
whose worst member is more than 0.25 and more than 0.5 photosite off (past 0.5 the nearest whole offset is
the wrong CFA parity), the spread over the ten windows (how well the position is measured) and the windows'
level. With --engine: a 2 x 2 table of the engine's "do not cover the four CFA parities" verdict against
"a member's residual rounds to a different whole offset" from the RAWs.
"""
import json
import pathlib
import re
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent


def load(tag):
    d = json.load(open(HERE / ('results-memberstack-%s.json' % tag)))
    seq = np.array(d['nominal_sequence'], float)
    rows = []
    for g in d['groups']:
        if any(m['median'] is None for m in g['members']):
            rows.append(None)
            continue
        m = np.array([mm['median'] for mm in g['members']])
        sp = np.array([mm['spread'] for mm in g['members']])
        rows.append({'index': g['index'], 'target': g['target'], 'res': m - seq[1:], 'spread': sp,
                     'level': float(np.median(g['window_mean_dn'])) if g['window_mean_dn'] else float('nan')})
    return rows


def summary(rows):
    rows = [r for r in rows if r is not None]
    r = np.array([x['res'] for x in rows])
    sp = np.array([x['spread'] for x in rows])
    worst = np.abs(r).max(axis=(1, 2))
    wrong = (np.abs(np.round(r)) > 0).any(axis=(1, 2))
    return {
        'groups': len(rows),
        'rms_y_m2_m3_m4': [round(float(v), 3) for v in np.sqrt((r[:, :, 0] ** 2).mean(0))],
        'rms_x_m2_m3_m4': [round(float(v), 3) for v in np.sqrt((r[:, :, 1] ** 2).mean(0))],
        'mean_y_m2_m3_m4': [round(float(v), 3) for v in r[:, :, 0].mean(0)],
        'worst_member_median': round(float(np.median(worst)), 3),
        'share_worst_over_0.25': round(float((worst > 0.25).mean()), 3),
        'share_worst_over_0.5': round(float((worst > 0.5).mean()), 3),
        'share_a_member_rounds_to_another_offset': round(float(wrong.mean()), 3),
        'spread_over_windows_median_y_x': [round(float(np.median(sp[:, :, 0])), 3), round(float(np.median(sp[:, :, 1])), 3)],
        'spread_over_windows_p90_y_x': [round(float(np.percentile(sp[:, :, 0], 90)), 3), round(float(np.percentile(sp[:, :, 1], 90)), 3)],
        'window_level_dn_median': round(float(np.median([x['level'] for x in rows])), 1),
    }


def engine_verdicts(path):
    v = {}
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.search(r'frame (\d+) demoted to member 1: (.*)', line)
        if m:
            t = m.group(2)
            kind = ('parity' if 'do not cover' in t else 'unmeasurable' if 'unmeasurable' in t
                    else 'misregistered' if 'misregistered' in t else 'local' if 'disagree locally' in t else 'other')
            v[int(m.group(1))] = kind
    return v


def main():
    a = sys.argv[1:]
    out = pathlib.Path(a[0])
    eng = {}
    specs = []
    i = 1
    while i < len(a):
        if a[i] == '--engine':
            tag, path = a[i + 1].split('=', 1)
            eng[tag] = path
            i += 2
        else:
            specs.append(a[i])
            i += 1
    res = {}
    for sp in specs:
        parts = sp.split(':')
        tag = parts[0]
        rows = load(tag)
        if len(parts) >= 3:
            rows = rows[int(parts[1]):int(parts[1]) + int(parts[2])]
        label = parts[3] if len(parts) > 3 else sp
        s = summary(rows)
        res[label] = s
        print('%-26s n %3d  rms y %s x %s  worst median %.2f  >0.25: %.2f  >0.5: %.2f  other offset: %.2f  spread %s  level %.0f DN' % (
            label, s['groups'], s['rms_y_m2_m3_m4'], s['rms_x_m2_m3_m4'], s['worst_member_median'], s['share_worst_over_0.25'],
            s['share_worst_over_0.5'], s['share_a_member_rounds_to_another_offset'], s['spread_over_windows_median_y_x'], s['window_level_dn_median']))
    for tag, path in eng.items():
        v = engine_verdicts(path)
        rows = load(tag)
        tab = {'parity & raw other offset': 0, 'parity & raw nominal': 0, 'not parity & raw other offset': 0, 'not parity & raw nominal': 0}
        detail = []
        for k, r in enumerate(rows):
            if r is None:
                continue
            wrong = bool((np.abs(np.round(r['res'])) > 0).any())
            par = v.get(k) == 'parity'
            tab[('parity' if par else 'not parity') + ' & raw ' + ('other offset' if wrong else 'nominal')] += 1
            if par or wrong or k in v:
                detail.append({'frame': k, 'engine': v.get(k, 'assembled'), 'raw_worst': round(float(np.abs(r['res']).max()), 2),
                               'raw_res_y': [round(float(x), 2) for x in r['res'][:, 0]], 'raw_res_x': [round(float(x), 2) for x in r['res'][:, 1]]})
        res['engine-against-raw-' + tag] = {'table': tab, 'engine_refused': len(v), 'by_kind': {k: list(v.values()).count(k) for k in set(v.values())}, 'detail': detail}
        print('engine against RAW,', tag, tab, 'engine refused', len(v), res['engine-against-raw-' + tag]['by_kind'])
        for dd in detail:
            print('   frame %2d engine %-13s raw worst %.2f  y %s x %s' % (dd['frame'], dd['engine'], dd['raw_worst'], dd['raw_res_y'], dd['raw_res_x']))
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
