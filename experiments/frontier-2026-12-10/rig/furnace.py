"""Stillness through a furnace start: one continuous series at one exposure, the heater switched from off to
its found mode part-way, the thermostat's equipment state logged throughout.

    python furnace.py <tag> <groups> <seconds> <restore after s>

Starts `fr.py repeat <tag> 56500 800 100 <groups> <seconds>` (ISO 100, f/8), reads the thermostat every 6 s
into C:/strehl-scratch/frontier/rig/<tag>-thermostat.jsonl (time, equipment_state, indoor), and calls
`heater restore` once, <restore after s> seconds after the run starts. Thermostat calls are serialised.
"""
import json
import subprocess
import sys
import threading
import time

import night

tag, groups, secs, after = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
out = open('C:/strehl-scratch/frontier/rig/%s-thermostat.jsonl' % tag, 'a')
lock = threading.Lock()
stop = False


def read(note=''):
    with lock:
        rc, r = night.heater('read')
    rec = {'unix_ms': int(time.time() * 1000), 'local': time.strftime('%H:%M:%S'), 'note': note,
           'state': r and r.get('equipment_state'), 'mode': r and r.get('selected_mode'), 'indoor_c': r and r.get('indoor_c')}
    out.write(json.dumps(rec) + '\n')
    out.flush()
    return rec


def logger():
    while not stop:
        read()
        time.sleep(6)


print(time.strftime('%H:%M:%S'), 'before:', read('before'), flush=True)
t = threading.Thread(target=logger, daemon=True)
t.start()
t0 = time.time()
p = subprocess.Popen([sys.executable, 'fr.py', 'repeat', tag, '56500', '800', '100', str(groups), str(secs)])  # ISO 100, f/8, focus 56500
restored = False
while p.poll() is None:
    if not restored and time.time() - t0 >= after:
        with lock:
            rc, r = night.heater('restore')
        out.write(json.dumps({'unix_ms': int(time.time() * 1000), 'local': time.strftime('%H:%M:%S'), 'note': 'heater restore', 'exit': rc, 'read': r}) + '\n')
        out.flush()
        print(time.strftime('%H:%M:%S'), 'heater restore: exit', rc, r, flush=True)
        restored = True
    time.sleep(1)
stop = True
t.join(timeout=20)
print(time.strftime('%H:%M:%S'), 'run exit', p.returncode, 'after:', read('after'), flush=True)
sys.exit(p.returncode)
