"""Lane rig-night3, item 5: one ordinary stack from my desktop with the owner's hold (6 planes)."""
import json
import time

import desk
import n3
import nl
from nl import rigx

nl.night.night_start()
thermo = nl.ThermoLog(30)
t0 = time.time()
rigx.cmd('connect'); nl.event('connect', note='night3 item 5')
while time.time() - t0 < 150:
    time.sleep(3); s = rigx.state()
    if (s['connected'] and not s['busy']) or s['phase'] == 'fault':
        break
print('connected', s['connected'], s['phase'], time.strftime('%H:%M:%S'), flush=True)
for t, st in ((55760, True), (55800, False)):
    rigx.settled(); rigx.cmd('focus', target=t); rigx.wait(lambda q: not q['busy'] and q.get('position') == t, 300); rigx.cmd('mark', start=st); rigx.idle()
time.sleep(3)
rc, r, err = desk.op('start_capture', subject='night3 rig test')
print(time.strftime('%H:%M:%S'), 'start_capture', rc, json.dumps(r)[:300] if not isinstance(r, str) else r[-300:], flush=True)
last = None
seen_busy = False
while True:
    nl.beat('n3 item5')
    s = rigx.state()
    seen_busy = seen_busy or s['busy']
    holds = [(a.get('name'), a.get('state')) for a in ((s.get('holds') or {}).get('active') or [])]
    key = (s['phase'], tuple(holds), (s.get('retakes') or {}).get('off') is None)
    if key != last:
        print(n3.line(s).encode('ascii', 'replace').decode(), 'holds', holds, flush=True)
        last = key
    if seen_busy and not s['busy'] and s['phase'] != 'capturing':
        break
    time.sleep(4)
print(time.strftime('%H:%M:%S'), 'END', json.dumps({k: s.get(k) for k in ('phase', 'message')}), 'retakes.off', (s.get('retakes') or {}).get('off'), flush=True)
thermo.stop = True
r = nl.tread('item5 end'); print('thermostat', r['mode'], r['target_c'], r['state'], r['local'], flush=True)
