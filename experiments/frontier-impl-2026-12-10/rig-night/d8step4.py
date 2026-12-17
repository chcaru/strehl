"""Lane rig, day 8: steps 4 and 11 of session-hold.md section 6. After the last stack, Start nothing; the camera is
powered (no capture) so it is warm for the next cycle. Reads the kept row's `kept_until_unix_ms`, then the host's rows
every 2 s from 60 s before it until the row is released (at most 120 s after), and the thermostat each time, then
120 s more of thermostat reads (step 15: the furnace's state after the release).

    python d8step4.py
"""
import time

import d8arm
import nl
from nl import rigx

nl.night.night_start()
hb = nl.Heart()
s = rigx.state()
kept = [x for x in d8arm.rows(s) if x['state'] == 'held' and x['kept_until_unix_ms']]
assert kept, 'no kept hold'
ku = kept[0]['kept_until_unix_ms'] / 1000.0
d8arm.out(step='kept', rows=kept, kept_until=d8arm.hms(ku))
d8arm.wake()
while time.time() < ku - 60:
    nl.beat('step4 wait')
    time.sleep(2)
released = None
while time.time() < ku + 120:
    nl.beat('step4 watch')
    s = rigx.state()
    rw = d8arm.rows(s)
    if any(x['state'] != 'held' for x in rw) and released is None:
        released = time.time()
        d8arm.out(step='row-changed', after_kept_until_s=round(released - ku, 1), rows=rw,
                  alerts=(s.get('holds') or {}).get('alerts'))
    if released and time.time() - released > 3:
        break
    time.sleep(2)
t0 = time.time()
first21 = None
while time.time() - t0 < 120:
    nl.beat('step4 after')
    r = nl.tread('step4 after')
    if r['target_c'] == 21 and first21 is None:
        first21 = r['local']
    s = rigx.state()
    d8arm.out(step='after', thermostat=[r['mode'], r['target_c'], r['state'], r['indoor_c']], rows=d8arm.rows(s),
              alerts=(s.get('holds') or {}).get('alerts'))
    time.sleep(10)
d8arm.out(step='summary', kept_until=d8arm.hms(ku), released=d8arm.hms(released) if released else None,
          first_heat21_read=first21)
