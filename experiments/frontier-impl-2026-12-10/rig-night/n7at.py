"""Lane rig, night 7: wait (feeding the heartbeat) until the standing hold's settle has ended plus 5 s, then run a
script in this process's place, its output to this process's output.

    python n7at.py script.py ARGS...
"""
import runpy
import sys
import time

import nl
from nl import rigx

h = rigx.state()['holds']
st = [a for a in h['active'] if a.get('standing') and a['state'] == 'held']
assert st, 'no standing hold'
due = st[0]['settle_until_unix_ms'] / 1000 + 5
print(time.strftime('%H:%M:%S'), 'waiting for the settle to end at', time.strftime('%H:%M:%S', time.localtime(due)), flush=True)
while time.time() < due:
    nl.beat('n7at settle')
    time.sleep(min(5, max(0.1, due - time.time())))
th = nl.tread('settle end')
print(time.strftime('%H:%M:%S'), 'settle ended; thermostat', th['mode'], th['target_c'], th['state'], th['indoor_c'], flush=True)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
