"""Lane rig-day12, part 4: one pass's lines for the run sheet, short (reads <scratch>/ap-TAG.json).

    python d12p4.py TAG
"""
import json
import sys

import d12

a = json.loads((d12.S / ('ap-%s.json' % sys.argv[1])).read_text())
ap = a['aperture']
cmp = {x['f_number']: x for x in ap['compared']}
out = {
    'plan': a['survey_plan'], 'curve': a['curve'], 'busiest': a['busiest'],
    'width': a['width'], 'step': a['suggested_step'], 'source': a['source'],
    'positions_counted': a['positions_counted'], 'span_widths': a['span_widths'], 'p10_p90': a['p10_p90'],
    'fallback': a['fallback'], 'held': a['held'], 'result_held': a['result_held'],
    'readout_sharp': a['readout'].get('Sharp depth'), 'readout_plan': a['readout'].get('Plan'),
    'readout_aperture': a['readout'].get('Aperture'), 'readout_in_focus': a['readout'].get('In focus'),
    'summary_head': (a['summary'] or '')[:170],
    'lens_memory': a['lens_memory'],
    'arms': ap['arms'], 'arms_plan': ap['plan'],
    'control': ap['control'], 'choice': ap['choice'], 'verdict': ap['verdict'], 'within_error': ap['within_error'],
    'kept_within_error': ap['kept_within_error'], 'left': ap['left'], 'check_seconds': ap['check_seconds'],
    'f56': {k: cmp.get(560, {}).get(k) for k in ('fine', 'fine_error_total', 'fine_error_frames', 'tiles', 'focus_shift')},
    'f11': {k: cmp.get(1100, {}).get(k) for k in ('fine', 'fine_error_total', 'fine_error_frames', 'tiles', 'focus_shift')},
    'host_after': a['host_after'],
    'runs_seen': [{k: r[k] for k in ('folder', 'kind', 'planned_raws', 'captured', 'f_numbers', 'ascending', 'gaps')}
                  for r in a['runs_seen']],
}
print(json.dumps(out, indent=1))
