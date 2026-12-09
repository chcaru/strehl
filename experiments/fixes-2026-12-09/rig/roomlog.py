"""Read the thermostat (read only) every PERIOD seconds into series.jsonl, for the room temperature.

  python roomlog.py [PERIOD_S=600]      stops when C:/strehl-scratch/sw/rig/poll.stop exists
"""
import sys
import time

import night
import rigx

period = float(sys.argv[1]) if len(sys.argv) > 1 else 600.0
stop = rigx.SCRATCH / 'poll.stop'
while not stop.exists():
    t = time.time()
    try:
        night.t6('read')
    except Exception as e:  # noqa: BLE001
        rigx.note({'event': 'heater', 'op': 'read', 'error': repr(e)[:200]})
    while time.time() - t < period and not stop.exists():
        time.sleep(5)
