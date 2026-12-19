"""Lane rig-day12, part 3: one pass's readings for the aperture run sheet (reads only).

    python d12ap3.py read TAG      from <scratch>/cal-TAG.json, the arms' copied journals and the host
"""
import json
import sys

import d12
from d12 import S, rigx


def read(tag):
    j = json.loads((S / ('cal-%s.json' % tag)).read_text())
    c = j['tools.calibration']
    p = c['pass']
    r = c.get('result') or {}
    st = (r.get('survey') or {}).get('step') or {}
    ap = p.get('aperture') or {}
    ch = ap.get('check') or {}
    rows = {x[0]: x[1:] for x in ((j.get('plan_view') or {}).get('calibration') or {}).get('readout') or []}
    out = {'tag': tag, 'survey_plan': p.get('survey_plan'), 'curve': p.get('sweep_curve_width'),
           'busiest': p.get('busiest'), 'sweep_window': (p.get('sweep') or {}).get('window'),
           'width': r.get('width'), 'suggested_step': r.get('suggested_step'), 'source': st.get('source'),
           'fallback': st.get('fallback'), 'held': st.get('held'), 'positions_counted': st.get('positions'), 'span_widths': st.get('span_widths'), 'p10_p90': [st.get('width_p10'), st.get('width_p90')],
           'summary': r.get('summary'), 'readout': rows, 'result_held': r.get('held'),
           'lens_memory': json.loads((S / 'settings' / 'capture-lens-memory.json').read_text()).get('entries') if (S / 'settings' / 'capture-lens-memory.json').exists() else None,
           'aperture': {'before': ap.get('before'), 'left': ap.get('left'), 'note': ap.get('note'), 'plan': ap.get('plan'),
                        'choice': ch.get('choice'), 'reference': ch.get('reference'), 'reason': ch.get('reason'),
                        'within_error': ch.get('within_error'), 'kept_within_error': ch.get('kept_within_error'),
                        'verdict': ch.get('verdict'), 'check_seconds': ch.get('seconds'),
                        'control': ch.get('control'),
                        'arms': [{k: a.get(k) for k in ('f_number', 'frames', 'first', 'last', 'shutter_code')}
                                 for a in ch.get('arms') or []],
                        'compared': [{k: x.get(k) for k in ('f_number', 'fine', 'fine_error', 'fine_error_frames',
                                                            'fine_error_total', 'tiles', 'focus_shift', 'width_ratio',
                                                            'mid', 'measured')} for x in ch.get('compared') or []]}}
    # the arms' journals, copied while the pass ran (the product deletes the arm runs after their check)
    arms = []
    for d in sorted((S / 'runs' / tag).glob('stack-*')) if (S / 'runs' / tag).exists() else []:
        try:
            man = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
            ev = [json.loads(x) for x in (d / 'events.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
        except (OSError, ValueError):
            continue
        tg = [e['data']['response']['readback'] for e in ev if e['event'] == 'focus_complete']
        caps = [e for e in ev if e['event'] == 'capture_buffered']
        fn = sorted({((e['data'].get('camera_status') or {}).get('properties') or {}).get('FNumber', {}).get('value')
                     for e in ev if e['event'] == 'capture_intent'} - {None})
        fin = [e['data'] for e in ev if e['event'] == 'finished']
        arms.append({'folder': d.name, 'kind': man.get('capture_kind'), 'planned_raws': man.get('planned_raws'),
                     'captured': len(caps), 'f_numbers': fn, 'positions': tg,
                     'ascending': tg == sorted(tg), 'gaps': sorted({b - a for a, b in zip(tg, tg[1:])}),
                     'finished': fin[-1] if fin else None})
    out['runs_seen'] = arms
    s = rigx.state()
    out['host_after'] = {k: v for k, v in rigx.brief(s).items() if k in ('f', 'iso', 'shutter', 'shots', 'start', 'end', 'step', 'position')}
    out['host_after']['start_set'] = s.get('start_set')
    out['host_after']['end_set'] = s.get('end_set')
    (S / ('ap-%s.json' % tag)).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ('summary', 'runs_seen')}, indent=1)[:6000])
    print('SUMMARY', out['summary'])
    for a in arms:
        print('RUN', json.dumps({k: v for k, v in a.items() if k != 'positions'}),
              a['positions'][:2], '..', a['positions'][-2:])


if __name__ == '__main__':
    read(sys.argv[2])
