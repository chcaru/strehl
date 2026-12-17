"""Summarise the scratch desktop runs (drive.py records): stage, error, the pass's sweep and lens_cut, the
readout's In focus row, and the host's requests by kind. Read only.

    python -I desk_summary.py RECORD.json ...
"""
import json
import sys


def rows(pv):
    """Every [what, value, source] triple anywhere in a plan-view record whose first item is In focus."""
    found = []

    def walk(v):
        if isinstance(v, list):
            if len(v) == 3 and v[0] == 'In focus' and all(isinstance(x, str) for x in v):
                found.append(v[1])
            for x in v:
                walk(x)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
    walk(pv)
    return found


for path in sys.argv[1:]:
    r = json.load(open(path, encoding='utf-8'))
    p = r.get('pass') or {}
    sweep = p.get('sweep') or {}
    ops = {}
    for x in r.get('host_requests', []):
        ops[x.get('op')] = ops.get(x.get('op'), 0) + 1
    print('%s: connected %s; stages %s' % (r['name'], r.get('connected'), ','.join(str(s) for s in r.get('stages', []))))
    print('  stage %s error %r' % (p.get('stage'), p.get('error')))
    print('  sweep range %s window %s positions %s bars %s' % (
        sweep.get('range'), sweep.get('window'), sweep.get('positions'), len(sweep.get('kept_by_position') or [])))
    print('  lens_cut %s' % json.dumps(p.get('lens_cut')))
    print('  In focus row %s' % rows(r.get('plan_view')))
    print('  host requests %s' % ops)
