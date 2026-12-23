"""Run one program, print its output, its wall time and its peak memory.
Stops it (its own child only) when it holds more than the limit in GB.
  python peak.py <limit GB> <program> <args...>"""
import subprocess
import sys
import time

import psutil

limit = float(sys.argv[1])
t = time.time()
child = subprocess.Popen(sys.argv[2:])
proc = psutil.Process(child.pid)
peak = 0
while child.poll() is None:
    try:
        m = proc.memory_info()
        peak = max(peak, getattr(m, "private", m.rss), m.rss)
    except psutil.NoSuchProcess:
        break
    if peak > limit * 1e9:
        print("over the limit: stopped")
        child.kill()
        break
    time.sleep(0.05)
print(f"exit {child.wait()}  {time.time() - t:.1f} s  peak {peak / 1e9:.2f} GB")
