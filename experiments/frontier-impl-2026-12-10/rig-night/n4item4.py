"""Lane rig-night4, item 4: a 40-plane stack under PC load with the heating hold and error correction.

    python n4item4.py ASK_AT_PLANE RETAKE_PLANE

Sets the plan (62559..62910 at step 9, settle 500, approach 128, no ladder, no outline; f/8, ISO 100, 1 s, four-shot),
starts it from the host API with keep_power_on (test desktop C open: it runs the owner's Heating hold and the
checker), and follows it. If no retake has been asked by plane ASK_AT_PLANE, asks for RETAKE_PLANE again through
desktop C (`queue_retakes`, what the product offers). The PC load (n4load.py) is started and stopped by the caller.
"""
import json
import re
import subprocess
import sys
import time

import nl
from nl import rigx

ask_at, retake_plane = int(sys.argv[1]), int(sys.argv[2])
nl.night.night_start()
rigx.settled()
rigx.cmd('settings', step=9, settle_ms=500, approach=128, capture_timeout_s=120); rigx.idle()
rigx.cmd('highlight', highlight=None); rigx.idle()
rigx.cmd('subject', subject=None); rigx.idle()
for t, st in ((62559, True), (62910, False)):
    rigx.settled(); rigx.cmd('focus', target=t)
    rigx.wait(lambda q: not q['busy'] and q.get('position') == t, 300)
    rigx.cmd('mark', start=st); rigx.idle()
rigx.set_light(True)
rigx.set_exposure(100, (10 << 16) | 10)
rigx.set_shots(4)
s = rigx.idle()
p = s['plan']
print(time.strftime('%H:%M:%S'), 'plan', p['start'], p['end'], p['step'], 'ladder', p.get('highlight'), 'ec', s['error_correction'],
      'exposure', s['exposure'].get('iso'), s['exposure'].get('shutter'), s['exposure'].get('f_number'), flush=True)
rigx.cmd('start', keep_power_on=True)
t0 = time.time()
print(time.strftime('%H:%M:%S'), 'start sent', flush=True)
asked = False
last = None
seen = False
while True:
    nl.beat('item4')
    s = rigx.state()
    seen = seen or s['busy']
    m = re.search(r'Plane (\d+) of (\d+)', s.get('message') or '')
    rt = s.get('retakes') or {}
    holds = [(a.get('name'), a.get('state')) for a in ((s.get('holds') or {}).get('active') or [])]
    key = (s['phase'], tuple(holds), json.dumps(rt.get('off')), json.dumps(rt.get('queued')), m.group(1) if m else None)
    if key != last:
        print(time.strftime('%H:%M:%S'), s['phase'], (s.get('message') or '')[:150].encode('ascii', 'replace').decode(),
              'holds', holds, 'off', rt.get('off'), 'queued', rt.get('queued'), flush=True)
        last = key
    if m and not asked and int(m.group(1)) >= ask_at:
        asked = True
        run = rt.get('run')
        ev = open('D:/StrehlCaptures/%s/events.jsonl' % run, encoding='utf-8', errors='replace').read() if run else ''
        natural = ev.count('"retake_intent"')
        print(time.strftime('%H:%M:%S'), 'retake_intent so far', natural, flush=True)
        if natural == 0:
            r = subprocess.run([sys.executable, 'desk.py', 'cmd', json.dumps({'op': 'queue_retakes', 'planes': [retake_plane]})],
                               capture_output=True, text=True)
            print(time.strftime('%H:%M:%S'), 'ASKED queue_retakes', retake_plane, r.stdout.strip()[-300:], r.stderr[-200:], flush=True)
    if seen and not s['busy'] and s['phase'] != 'capturing':
        break
    time.sleep(3)
print(time.strftime('%H:%M:%S'), 'END', round(time.time() - t0), 's', json.dumps({k: s.get(k) for k in ('phase', 'message', 'retakes')})[:1500], flush=True)
r = nl.tread('item4 end')
print('thermostat', r['mode'], r['target_c'], r['state'], r['local'], flush=True)
