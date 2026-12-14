"""Lane rig-night5, section 4: one smear block, a survey-kind run of 16 groups at 1 s on the planes 62599..62734
(step 9), f/8, ISO 100, four shots, lamp on, no hold. Moved to caps\\night5 under its tag; thermostat before and after.

    python n5smear.py TAG

16 planes, not the brief's 8: the report's minimum is 16 judged planes ("fewer than 16 judged four-shot planes"),
so an 8-plane block is silent by design (night 4's C7 and F-on 1).
"""
import json
import sys
import time

import nl
from nl import fr

tag = sys.argv[1]
nl.night.night_start()
planes = [62599 + 9 * k for k in range(16)]
th0 = nl.tread('before ' + tag)
t1 = time.time()
fr.run_positions(tag, planes, 800, 100, [fr.code_for(1.0)] * len(planes), 4,
                 'night5 smear block %s: 16 planes 62599..62734 step 9, 1 s, no hold' % tag)
t2 = time.time()
fr.move(tag)
nl.complete_rows(tag)
row = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
th1 = nl.tread('after ' + tag)
print(json.dumps(dict(tag=tag, folder=row['folder'], frames=row.get('frames_on_disk'), gb=row.get('stored_gb'),
                      start=time.strftime('%H:%M:%S', time.localtime(t1)), end=time.strftime('%H:%M:%S', time.localtime(t2)),
                      thermostat_before=[th0['mode'], th0['target_c'], th0['state']],
                      thermostat_after=[th1['mode'], th1['target_c'], th1['state']])), flush=True)
