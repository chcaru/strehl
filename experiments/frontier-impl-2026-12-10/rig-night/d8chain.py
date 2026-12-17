"""Lane rig, day 8: the next arm straight after the previous driver ends: wait for PID to exit, then the camera on
(d8arm wake), the arm's plan (d8arm plan) and its Start, followed to the end (d8arm start), in one process.

    python d8chain.py PID ARM
"""
import subprocess
import sys
import time

import d8arm
import nl

pid, arm = int(sys.argv[1]), sys.argv[2]
nl.night.night_start()
hb = nl.Heart()
while True:
    r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True)
    if str(pid) not in r.stdout:
        break
    nl.beat('d8chain waiting for %d' % pid)
    time.sleep(2)
d8arm.out(step='previous-ended', pid=pid)
d8arm.wake()
d8arm.plan(arm)
d8arm.start(arm)
