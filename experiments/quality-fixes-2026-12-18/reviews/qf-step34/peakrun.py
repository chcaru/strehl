"""Run a command, report its exit code and peak working set; stop it if it passes 4 GB or available memory
falls under 10 GB (the review's own scripts must stay outside the lock's 4 GB line).

    python -I peakrun.py <cmd> [args ...]
"""
import subprocess
import sys
import time

import psutil

p = subprocess.Popen(sys.argv[1:])
ps = psutil.Process(p.pid)
peak = 0
stopped = ''
while p.poll() is None:
    try:
        peak = max(peak, ps.memory_info().rss)
    except psutil.Error:
        pass
    if peak > 4.0 * 2 ** 30:
        stopped = 'over 4 GB'
    if psutil.virtual_memory().available < 10 * 2 ** 30:
        stopped = 'available under 10 GB'
    if stopped:
        p.kill()
        break
    time.sleep(0.5)
p.wait()
print('peakrun: exit %d peak %.2f GB %s' % (p.returncode, peak / 2 ** 30, stopped), flush=True)
sys.exit(p.returncode if not stopped else 99)
