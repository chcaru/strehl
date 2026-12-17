"""Lane rig, day 8: wait for PID to exit, then run SCRIPT with ARGS in this process (feeds the heartbeat meanwhile).

    python d8then.py PID SCRIPT [ARGS...]
"""
import runpy
import subprocess
import sys
import time

import nl

pid = int(sys.argv[1])
gone = 0
# 15:19 today a single tasklist read without the pid started the next cycle while the previous driver still ran:
# the process must read absent five times in a row, by tasklist with exit 0.
while gone < 5:
    r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True)
    if r.returncode == 0 and str(pid) not in r.stdout and 'INFO: No tasks' in r.stdout:
        gone += 1
    else:
        gone = 0
    nl.beat('d8then waiting for %d' % pid)
    time.sleep(2)
print('previous %d gone at %s; tasklist said: %s' % (pid, time.strftime('%H:%M:%S'), r.stdout.strip()[:120]), flush=True)
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name='__main__')
