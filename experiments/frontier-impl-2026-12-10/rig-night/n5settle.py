"""Lane rig-night5, section 2: a Start during the stand's settle, then Pause, Resume, Stop, all before the first shot.
Prints a timeline: the host's message, holds (state, standing, settle_until) and phase, every 3 s, and the thermostat
after Stop. Test plan: 62599..62626 at step 9 (4 planes), no ladder, f/8, ISO 100, 1 s. Nothing here is shot if all
goes as the brief expects (Stop comes inside the settle)."""
import json
import time

import nl
from nl import rigx


def line(tag):
    s = rigx.state()
    h = s['holds']
    hs = [(a['name'], a['state'], a.get('standing'), round(((a.get('settle_until_unix_ms') or 0) / 1000) - time.time())) for a in h['active']]
    print(time.strftime('%H:%M:%S'), tag, s['phase'], (s.get('message') or '')[:140].encode('ascii', 'replace').decode(),
          'holds', hs, 'alerts', len(h['alerts']), flush=True)
    return s


nl.night.night_start()
rigx.settled()
rigx.cmd('settings', step=9, settle_ms=500, approach=128, capture_timeout_s=120); rigx.idle()
rigx.cmd('highlight', highlight=None); rigx.idle()
for t, st in ((62599, True), (62626, False)):
    rigx.settled(); rigx.cmd('focus', target=t)
    rigx.wait(lambda q: not q['busy'] and q.get('position') == t, 300)
    rigx.cmd('mark', start=st); rigx.idle()
rigx.set_exposure(100, (10 << 16) | 10)
line('before Start')
rigx.cmd('start', keep_power_on=True)
for i in range(8):
    nl.beat('n5settle'); time.sleep(3); line('after Start')
rigx.cmd('pause')
for i in range(10):
    nl.beat('n5settle'); time.sleep(3); line('paused')
rigx.cmd('resume')
for i in range(4):
    nl.beat('n5settle'); time.sleep(3); line('resumed')
rigx.cmd('stop')
t0 = time.time()
for i in range(10):
    nl.beat('n5settle'); time.sleep(2)
    s = line('after Stop')
    if not s['busy'] and s['phase'] != 'capturing':
        break
print('stopped in %.1f s' % (time.time() - t0), flush=True)
time.sleep(8)
line('settled after Stop')
run = (rigx.state().get('retakes') or {}).get('run')
print('run', run, flush=True)
r = nl.tread('after Stop in settle'); print('thermostat', r['mode'], r['target_c'], r['state'], r['local'], flush=True)
