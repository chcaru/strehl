"""Lane rig-night5, the root's condition 4: the last run under the stand, an ordinary product Start of D1 (5 s base,
a 4 x 1.6 s rung on every plane, 62669..62809 at step 20, 8 planes, f/8, ISO 100, the owner's error correction). It
takes the stand over and its end releases it. Started from the host API with keep_power_on (test desktop S open: it
runs the Heating hold and the checker). Follows the run to its end; prints the journal's hold lines and retakes.
"""
import json
import time

import nl
from nl import fr, rigx

nl.night.night_start()
rigx.settled()
rigx.cmd('settings', step=20, settle_ms=500, approach=128, capture_timeout_s=120); rigx.idle()
rung = fr.code_for(1.6)
rigx.cmd('highlight', highlight={'shutter': rung, 'every': 1, 'first_plane': 1, 'last_plane': 4294967295, 'shots': 4}); rigx.idle()
rigx.cmd('subject', subject=None); rigx.idle()
for t, st in ((62669, True), (62809, False)):
    rigx.settled(); rigx.cmd('focus', target=t)
    rigx.wait(lambda q: not q['busy'] and q.get('position') == t, 300)
    rigx.cmd('mark', start=st); rigx.idle()
rigx.set_light(True)
rigx.set_exposure(100, fr.code_for(5.0))
rigx.set_shots(4)
s = rigx.idle()
p = s['plan']
print(time.strftime('%H:%M:%S'), 'plan', p['start'], p['end'], p['step'], 'ladder', json.dumps(p.get('highlight')), 'ec', s['error_correction'],
      'exposure', s['exposure'].get('iso'), s['exposure'].get('shutter'), s['exposure'].get('f_number'), flush=True)
th0 = nl.tread('before product D1')
rigx.cmd('start', keep_power_on=True)
t0 = time.time()
last = None
seen = False
while True:
    nl.beat('d1')
    s = rigx.state()
    seen = seen or s['busy']
    hs = [(a['name'], a['state'], a.get('standing')) for a in s['holds']['active']]
    key = (s['phase'], tuple(hs), (s.get('message') or '')[:12])
    if key != last:
        print(time.strftime('%H:%M:%S'), s['phase'], (s.get('message') or '')[:140].encode('ascii', 'replace').decode(), 'holds', hs, flush=True)
        last = key
    if seen and not s['busy'] and s['phase'] != 'capturing':
        break
    time.sleep(3)
rt = s.get('retakes') or {}
print(time.strftime('%H:%M:%S'), 'END', round(time.time() - t0), 's', (s.get('message') or '')[:300].encode('ascii', 'replace').decode(), 'run', rt.get('run'), 'off', rt.get('off'), flush=True)
th1 = nl.tread('after product D1')
print('thermostat before', th0['mode'], th0['target_c'], th0['state'], 'after', th1['mode'], th1['target_c'], th1['state'], th1['local'], flush=True)
