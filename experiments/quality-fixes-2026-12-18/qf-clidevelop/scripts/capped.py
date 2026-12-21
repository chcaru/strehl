"""qf-clidevelop: run a command, record its peak private memory, stop it (its own process, by pid) above a cap.

    python -I capped.py <cap GB> <command ...>

Keeps an analysis outside the render lock under the root's rule (a program over about 4 GB counts as a render).
"""
import subprocess
import sys
import time

import psutil

cap = float(sys.argv[1]) * 2 ** 30
p = subprocess.Popen(sys.argv[2:])
proc = psutil.Process(p.pid)
peak = 0
while p.poll() is None:
    try:
        peak = max(peak, proc.memory_info().private)
    except psutil.Error:
        pass
    if peak > cap:
        p.kill()
        print('STOPPED: over the cap', flush=True)
        break
    time.sleep(0.2)
p.wait()
print('exit %s, peak private %.2f GB' % (p.returncode, peak / 2 ** 30), flush=True)
sys.exit(p.returncode or 0)
