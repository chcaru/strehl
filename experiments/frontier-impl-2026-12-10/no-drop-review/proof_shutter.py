"""Review of lane no-drop, second pass, item 3: after a one-position test run at another shutter (the proof plane's
highlight run, `capture_positions` kind `test` with its own `shutters`), at which shutter does the host leave the
camera? The real headless demo host on a scratch port; nothing else.

    python -I proof_shutter.py BINS ROOT OUT.json
"""
import importlib.util
import json
import os
import pathlib
import sys
import time

bins, root, outp = sys.argv[1:4]
HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('e2e', str(HERE.parent / 'c8a' / 'e2e-holds.py'))
e2e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e2e)
h = e2e.Host(bins, os.path.join(root, 'proof-host'), [], 'helper')
h.start()
r = {}
try:
    h.command({'op': 'connect'})
    s = h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
    opts = s['exposure']['shutter_options']
    base = s['exposure']['shutter']
    other = next(o for o in opts if o != base)
    r.update(base=base, other=other, options=opts)
    before = s['sequence_id']
    h.command({'op': 'capture_positions', 'positions': [s['position']], 'kind': 'test', 'shutters': [other]})
    s = h.until('the test run ends', lambda s: s['phase'] in ('complete', 'stopped', 'fault', 'ready')
                and not s['busy'] and s['sequence_id'] != before, 120)
    time.sleep(1)
    s = h.state()
    r.update(phase=s['phase'], message=s.get('message'), shutter_after=s['exposure']['shutter'])
    runs = []
    for root_, _, files in os.walk(os.path.join(root, 'proof-host', 'journals')):
        if 'events.jsonl' in files:
            runs.append(root_)
    ev = [json.loads(x) for x in open(os.path.join(runs[-1], 'events.jsonl'), encoding='utf-8')] if runs else []
    r['exposure_intents'] = [e['data'] for e in ev if e['event'] == 'exposure_intent']
finally:
    h.kill()
with open(outp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(r, indent=1) + '\n')
print(json.dumps(r))
