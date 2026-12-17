"""Lane rig, day 8 (the root's ruling of 13:31): G3 under a fresh hold. After the previous driver (PID) ends: the camera
on, G3's plan, the plan's cap line read and logged (step 3's second sentence), then Release now on the kept row
(step 6) and G3's Start at once (step 5), followed to its end.

    python d8g3.py PID ARM
"""
import subprocess
import sys
import time

import d8arm
import desk
import nl
from nl import rigx

pid, arm = int(sys.argv[1]), sys.argv[2]
nl.night.night_start()
hb = nl.Heart()
while True:
    r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True)
    if str(pid) not in r.stdout:
        break
    nl.beat('d8g3 waiting for %d' % pid)
    time.sleep(2)
d8arm.out(step='previous-ended', pid=pid)
d8arm.wake()
for attempt in range(3):
    try:
        d8arm.plan(arm)
        break
    except RuntimeError as e:
        d8arm.out(step='plan-retry', error=str(e)[:200])
        time.sleep(2)
v = d8arm.view()
d8arm.out(step='cap-line', caps=v.get('caps'), standing=v.get('standing'), ends=v.get('ends'), summary=v.get('summary'))
t_rel = time.time()
rc, r, err = desk.op('capture_hold', button={'action': 'release_now', 'name': 'Heating'})
d8arm.out(step='release-now', sent=d8arm.hms(t_rel), exit=rc, reply=str(r)[:200], err=err[:200])
s = rigx.wait(lambda a: all(x.get('state') != 'held' for x in (a.get('holds') or {}).get('active') or []), 60)
th = nl.tread('after release-now before ' + arm)
d8arm.out(step='released', rows=d8arm.rows(s), alerts=(s.get('holds') or {}).get('alerts'),
          thermostat=[th['mode'], th['target_c'], th['state'], th['indoor_c']], release_to_read_s=round(time.time() - t_rel, 1))
d8arm.start(arm)
