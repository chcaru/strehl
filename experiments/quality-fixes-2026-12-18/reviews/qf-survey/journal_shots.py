"""Reviewer qf-review-survey: a survey run's shots as `strehl survey` reads them (focus target, shutter
from the capture's exposure or its intent), in order, plus the manifest's plan. Read only.

    python -I journal_shots.py RUN [OUT_JSON]
"""
import json
import sys
from collections import Counter
from pathlib import Path

run = Path(sys.argv[1])
man = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
ev = [json.loads(l) for l in (run / 'events.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
target, intent_sh, readback = {}, {}, {}
shots = []
for e in ev:
    d = e.get('data') or {}
    k = e['event']
    if k == 'focus_intent':
        target[d['ordinal']] = d['target']
    elif k == 'focus_complete':
        rb = (d.get('response') or {})
        readback[d['ordinal']] = rb.get('readback') or rb.get('after') or rb.get('position')
    elif k == 'capture_intent':
        intent_sh[d['ordinal']] = (d.get('exposure') or {}).get('shutter') or \
            (((d.get('camera_status') or {}).get('properties') or {}).get('ShutterSpeed') or {}).get('value')
    elif k in ('capture_buffered', 'capture_complete'):
        o = d.get('ordinal')
        sh = (d.get('exposure') or {}).get('shutter') or intent_sh.get(o)
        shots.append({'ordinal': o, 'focus': target.get(o), 'shutter': sh, 'readback': readback.get(o)})
pos = man.get('focus_positions')
print(run.name, 'kind', man.get('capture_kind'), 'planned', len(pos or []), 'shots', len(shots))
print('shutters', Counter(s['shutter'] for s in shots).most_common())
print('targets equal plan:', [s['focus'] for s in shots] == pos)
bad = [(s['ordinal'], s['focus'], s['readback']) for s in shots if s['readback'] not in (None, s['focus'])]
print('readback differs', len(bad), bad[:5])
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(json.dumps({'positions': [s['focus'] for s in shots],
                                             'codes': [s['shutter'] for s in shots]}), encoding='utf-8')
