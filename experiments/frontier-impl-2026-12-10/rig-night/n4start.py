"""Lane rig-night4, item 1: send Start (as the phone page does, keep_power_on), follow the stack to its end (at most
LIMIT s), then read its journal: Start sent -> each hold event -> the first exposure, in seconds.

    python n4start.py LIMIT_S [kill PID]     with `kill PID`: kill that process (the holder) first, then Start at once

Prints one JSON line.
"""
import json
import pathlib
import subprocess
import sys
import time

import nl
from nl import rigx

limit = float(sys.argv[1])
killed = None
if len(sys.argv) > 3 and sys.argv[2] == 'kill':
    pid = int(sys.argv[3])
    r = subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True, text=True)
    killed = dict(pid=pid, at_ms=int(time.time() * 1000), out=r.stdout.strip()[:120])
    time.sleep(1.0)
t_start = time.time()
err = None
try:
    rigx.cmd('start', keep_power_on=True)
except Exception as e:  # noqa: BLE001 - a refusal is the result
    err = repr(e)[:400]
t_sent = time.time()
run = None
seen = False
while err is None and time.time() - t_start < limit:
    nl.beat('n4start')
    s = rigx.state()
    seen = seen or s['busy']
    run = (s.get('retakes') or {}).get('run') or run
    if seen and not s['busy'] and s['phase'] != 'capturing':
        break
    time.sleep(1)
s = rigx.state()
out = dict(killed=killed, start_ms=int(t_start * 1000), reply_s=round(t_sent - t_start, 3), refused=err, run=run,
           phase=s['phase'], message=(s.get('message') or '')[:300])
if run and err is None:
    ev = [json.loads(l) for l in open(pathlib.Path('D:/StrehlCaptures') / run / 'events.jsonl', encoding='utf-8')]
    first = next((e for e in ev if e['event'] in ('exposure_intent', 'capture_intent')), None)
    out['events'] = [(e['event'], round(e['unix_ms'] / 1000 - t_start, 2), {k: e['data'].get(k) for k in ('name', 'outcome', 'reason', 'from_plane', 'ended') if isinstance(e.get('data'), dict) and k in e['data']})
                     for e in ev if e['event'].startswith('hold') or e['event'] in ('camera_warm_up', 'light_warm_up', 'holds')]
    out['first_shot_s'] = None if first is None else round(first['unix_ms'] / 1000 - t_start, 2)
print(json.dumps(out))
