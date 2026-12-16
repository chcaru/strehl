"""Lane rig, night 7: between the stands. Release stand 1 through test desktop S (the hold program puts Heat 21
back); let the furnace run on its own call until it reads idle at Heat 21 (the house back at the owner's set-point),
at most MAX_MIN minutes; then stand Heating again through test desktop S (Heat 15) and read the stop. One JSON line
a step; every read goes to thermostat.jsonl.

    python n7restand.py MAX_MIN
"""
import json
import subprocess
import sys
import time

import nl
from nl import rigx

max_min = float(sys.argv[1])


def p(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def holds():
    h = rigx.state()['holds']
    return [(a.get('name'), a.get('state'), a.get('standing'), a.get('held_at_unix_ms'), a.get('settle_until_unix_ms'),
             a.get('until_unix_ms')) for a in h.get('active') or []], h.get('alerts') or []


nl.beat('restand')
r = subprocess.run([sys.executable, 'desk.py', 'helper', 'hold', 'release-standing'], capture_output=True, text=True)
p(step='release', reply=r.stdout.strip()[-160:], exit=r.returncode)
t_rel = time.time()
time.sleep(5)
hs, al = holds()
p(step='released', holds=hs, alerts=al)
ran = False
while time.time() - t_rel < max_min * 60:
    nl.beat('restand wait')
    th = nl.tread('between stands')
    if th['state'] == 1:
        ran = True
    if th['target_c'] == 21 and th['state'] == 0 and (ran or time.time() - t_rel > 60):
        break
    time.sleep(10)
p(step='before-stand', thermostat=[th['mode'], th['target_c'], th['state'], th['indoor_c']], furnace_ran=ran,
  minutes_since_release=round((time.time() - t_rel) / 60, 1))
r = subprocess.run([sys.executable, 'desk.py', 'cmd', json.dumps({'op': 'hold_stand', 'names': ['Heating']})],
                   capture_output=True, text=True)
p(step='stand', reply=r.stdout.strip()[-160:], exit=r.returncode)
t_stop = None
for _ in range(60):
    nl.beat('restand stop')
    th = nl.tread('stand 2')
    if th['target_c'] == 15 and th['state'] == 0:
        t_stop = time.time()
        break
    time.sleep(3)
hs, al = holds()
p(step='stand-2', furnace_idle_read=None if t_stop is None else time.strftime('%H:%M:%S', time.localtime(t_stop)),
  thermostat=[th['mode'], th['target_c'], th['state'], th['indoor_c']], holds=hs, alerts=al)
