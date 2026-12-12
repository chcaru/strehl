"""Lane rig-day3: read the thermostat every 30 s into the scratch's thermostat.jsonl until STOP-THERMO exists.
Reads only (night.heater('read') through nl.tread); never feeds the dead-man's heartbeat."""
import time

import nl

stop = nl.SCR / 'STOP-THERMO'
while not stop.exists():
    t0 = time.time()
    try:
        nl.tread('every 30 s')
    except Exception as e:  # noqa: BLE001 - a failed read is logged by the next one's gap
        print(time.strftime('%H:%M:%S'), 'read failed', repr(e)[:200], flush=True)
    time.sleep(max(1.0, 30 - (time.time() - t0)))
