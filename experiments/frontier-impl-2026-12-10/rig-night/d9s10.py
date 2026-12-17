"""Lane rig, night 9: step 10 then step 14 on one kept hold. With a kept row present: wait until 40 s before its
kept_until, Start S10b (the plan as it stands) and follow it to its end (d8arm.start); then step 14: the phone
page's Release now, which sends the host command `hold_release_now` with the hold's name (crates/strehl-capture/
web/app.js), and 120 s of rows and thermostat reads (d8acc.after).

    python d9s10.py
"""
import time

import d8acc
import d8arm
import nl
from nl import rigx

nl.night.night_start()
hb = nl.Heart()
s = rigx.state()
kept = [x for x in d8arm.rows(s) if x['state'] == 'held' and x['kept_until_unix_ms']]
assert kept, 'no kept hold'
ku = kept[0]['kept_until_unix_ms'] / 1000.0
due = ku - 40
d8arm.out(step='step10-wait', start_at=d8arm.hms(due), kept_until=d8arm.hms(ku))
while time.time() < due:
    nl.beat('step10 wait')
    time.sleep(1)
d8arm.out(step='step10-start', s_before_kept_until=round(ku - time.time(), 1))
d8arm.start('S10b')
s = rigx.state()
d8arm.out(step='before-14', rows=d8arm.rows(s), alerts=(s.get('holds') or {}).get('alerts'))
d8acc.action('14')
d8arm.out(step='done')
