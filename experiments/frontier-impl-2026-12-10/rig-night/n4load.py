"""Lane rig-night4: the PC load for block B and item 4: the product's GPU render of the product stack, one at a time,
below-normal priority, a fresh scratch cache each time (smoke_c5.py), until STOP-LOAD exists in the scratch. Before
each render, free physical memory must be over 35 GB, else it waits. No CPU-fold render. One line per render in
<scratch>/load.txt."""
import os
import pathlib
import subprocess
import sys
import time

import psutil

SCR = pathlib.Path(os.environ.get('STREHL_RIG_SCR', 'C:/strehl-scratch/impl/rig-night4/s'))
STOP = SCR / 'STOP-LOAD'
LOG = SCR / 'load.txt'
env = dict(os.environ, SMOKE_OUT=str(SCR / 'load-out'), SMOKE_IGNORE_QUIET='1')   # the root's quiet flag is for other lanes
i = 0
while not STOP.exists():
    free = psutil.virtual_memory().available / 2**30
    if free < 35:
        with LOG.open('a') as f:
            f.write('%s waiting: %.1f GB free\n' % (time.strftime('%H:%M:%S'), free))
        time.sleep(10)
        continue
    i += 1
    t0 = time.strftime('%H:%M:%S')
    r = subprocess.run([sys.executable, 'smoke_c5.py', 'load%d' % i, 'C:/strehl-scratch/frontier/caps/stack-1796903300319-8919'],
                       capture_output=True, text=True, env=env)
    with LOG.open('a') as f:
        f.write('%s render %d start, free %.1f GB: %s %s\n' % (t0, i, free, (r.stdout.strip().splitlines() or [''])[-1][:300], r.stderr[-200:] if r.returncode else ''))
    if r.returncode:
        time.sleep(30)   # a failing render never spins
