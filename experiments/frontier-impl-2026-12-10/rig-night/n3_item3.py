"""Lane rig-night3, item 3: a long stack with highlight groups while the PC is loaded by a CPU-fold render loop.

    python n3_item3.py ASK_AT_PLANE RETAKE_PLANE

Starts the plan already marked on the host (keep_power_on, from the API as the phone page does; the desktop that
runs the owner's hold must be open). Follows it to the end. If no retake has happened by plane ASK_AT_PLANE, asks
for RETAKE_PLANE again through the desktop (`queue_retakes`, what the product offers). The load is started and
stopped by the caller (load.ps1).
"""
import json
import re
import sys
import time

import desk
import n3
import nl
from nl import rigx

ask_at, retake_plane = int(sys.argv[1]), int(sys.argv[2])
nl.night.night_start()
thermo = nl.ThermoLog(30)
s = rigx.state()
print(time.strftime('%H:%M:%S'), 'plan', s['plan']['start'], s['plan']['end'], s['plan']['step'], 'ec', s['error_correction'], flush=True)
rigx.cmd('start', keep_power_on=True)
print(time.strftime('%H:%M:%S'), 'start sent', flush=True)
asked = False
last = None
seen_busy = False
while True:
    nl.beat('n3 item3')
    s = rigx.state()
    seen_busy = seen_busy or s['busy']
    m = re.search(r'Plane (\d+) of (\d+)', s.get('message') or '')
    holds = [(a.get('name'), a.get('state')) for a in ((s.get('holds') or {}).get('active') or [])]
    rt = s.get('retakes') or {}
    key = (s['phase'], tuple(holds), json.dumps(rt.get('off')), json.dumps(rt.get('queued')), m.group(1) if m else None)
    if key != last:
        print(n3.line(s).encode('ascii', 'replace').decode(), 'holds', holds, 'off', rt.get('off'), 'queued', rt.get('queued'), flush=True)
        last = key
    if m and not asked and int(m.group(1)) >= ask_at:
        asked = True
        run = rt.get('run')
        ev = open('D:/StrehlCaptures/%s/events.jsonl' % run, encoding='utf-8', errors='replace').read() if run else ''
        natural = ev.count('"retake_intent"')
        print(time.strftime('%H:%M:%S'), 'retake events so far (retake_intent)', natural, flush=True)
        if natural == 0:
            rc, r, err = desk.cmd({'op': 'queue_retakes', 'planes': [retake_plane]})
            print(time.strftime('%H:%M:%S'), 'ASKED queue_retakes', retake_plane, rc, json.dumps(r)[:300] if not isinstance(r, str) else r[-300:], err[-300:], flush=True)
    if seen_busy and not s['busy'] and s['phase'] != 'capturing':
        break
    time.sleep(3)
print(time.strftime('%H:%M:%S'), 'END', json.dumps({k: s.get(k) for k in ('phase', 'message', 'retakes')})[:1500], flush=True)
thermo.stop = True
r = nl.tread('item3 end'); print('thermostat', r['mode'], r['target_c'], r['state'], r['local'], flush=True)
