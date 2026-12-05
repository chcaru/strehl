"""Run twin passes at given minutes after a start time: python twin-schedule.py T0_UNIX label:minutes ..."""
import sys
import time

import twins

t0 = float(sys.argv[1])
for item in sys.argv[2:]:
    label, minutes = item.split(':')
    wait = t0 + float(minutes) * 60 - time.time()
    if wait > 0:
        time.sleep(wait)
    twins.run(label, twins.POSITIONS)
