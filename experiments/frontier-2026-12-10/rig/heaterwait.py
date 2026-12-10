"""Wait until the thermostat reports the furnace running (equipment_state not 0), then SETTLE seconds more.
Exit 0 when running, 3 when it did not start within the limit. Prints the readings (no secrets)."""
import sys
import time

import night

LIMIT, SETTLE = 480, 120
t0 = time.time()
while time.time() - t0 < LIMIT:
    rc, r = night.heater('read')
    st = r and r.get('equipment_state')
    if rc == 0 and st not in (0, None):
        print(time.strftime('%H:%M:%S'), 'furnace running: state', st, 'indoor', r.get('indoor_c'), flush=True)
        time.sleep(SETTLE)
        rc, r = night.heater('read')
        print(time.strftime('%H:%M:%S'), 'after settle: state', r and r.get('equipment_state'), 'indoor', r and r.get('indoor_c'), flush=True)
        sys.exit(0 if r and r.get('equipment_state') not in (0, None) else 3)
    time.sleep(20)
print('furnace did not start within', LIMIT, 's')
sys.exit(3)
