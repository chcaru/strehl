"""Lane rig-night6, part 1 (the settle probe) and the fan-off addition.

    python n6probe.py FORCE_MIN

1. Heat 23 through the owner's thermostat script (t6-heat-target.py) and wait for the furnace to run (state 1);
   keep it on for FORCE_MIN minutes (at most 6) counted from that read.
2. Stand the owner's Heating hold through test desktop S (as the owner uses it: Heat 15). Read the thermostat every
   few seconds until the furnace reads off: that read's time is the stop (to within the read interval).
3. Blocks of 8 four-shot groups at 62 739 (f/8, ISO 100, 1 s, lamp on), survey kind (no hold of their own: the
   stand stays), starting 7, 9, 11, 13 and 15 minutes after the stop.
4. Fan-off addition: night 5's arm A (32 planes 62 599..62 878 at step 9, 1 s) and arm B (15 planes at step 20, 3.2 s),
   survey kind, under the same stand, A starting at least 15 minutes after the stop (night 5's A1 was 15 min after).
Every run is moved to caps\\night6 and named in captures.json. Thermostat before/after every run. One JSON line per
step on stdout; the stand is NOT released here (the caller does that, then restores).
"""
import json
import subprocess
import sys
import time

import nl
from nl import fr

T6PY = r'C:\Users\chris\Documents\Codex\2026-11-25\ar\work\homekit-venv\Scripts\python.exe'
TARGET = r'C:\Users\chris\AppData\Local\Strehl\hold-programs\t6-heat-target.py'
force_min = min(float(sys.argv[1]), 6.0)
nl.night.night_start()


def out(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def heat_target(t):
    r = subprocess.run([T6PY, '-I', '-B', TARGET, str(t)], capture_output=True, text=True, timeout=90)
    return (r.stdout.strip().splitlines() or [''])[-1][:200]


def run(tag, positions, codes, what):
    th0 = nl.tread('before ' + tag)
    t1 = time.time()
    fr.run_positions(tag, positions, 800, 100, codes, 4, what)
    t2 = time.time()
    fr.move(tag)
    nl.complete_rows(tag)
    row = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
    th1 = nl.tread('after ' + tag)
    return dict(tag=tag, folder=row['folder'], frames=row.get('frames_on_disk'), gb=row.get('stored_gb'),
                start=time.strftime('%H:%M:%S', time.localtime(t1)), end=time.strftime('%H:%M:%S', time.localtime(t2)),
                start_after_stop_s=None, thermostat_before=[th0['mode'], th0['target_c'], th0['state']],
                thermostat_after=[th1['mode'], th1['target_c'], th1['state']])


# 1. force
out(step='force', reply=heat_target(23))
t_on = None
for _ in range(40):
    nl.beat('force wait')
    r = nl.tread('forcing')
    if r['state'] == 1:
        t_on = time.time()
        break
    time.sleep(5)
if t_on is None:
    out(step='force-failed', note='the furnace did not start within about 4 min at Heat 23; putting Heat 21 back')
    out(step='heat21', reply=heat_target(21))
    sys.exit(2)
out(step='furnace-on', at_on=time.strftime('%H:%M:%S', time.localtime(t_on)))
while time.time() - t_on < force_min * 60:
    nl.beat('forcing')
    time.sleep(10)
# 2. stand (Heat 15) and catch the stop
r = subprocess.run([sys.executable, 'desk.py', 'cmd', json.dumps({'op': 'hold_stand', 'names': ['Heating']})], capture_output=True, text=True)
out(step='stand', reply=r.stdout.strip()[-160:])
t_stop = None
last_on = None
for _ in range(60):
    nl.beat('stop wait')
    rr = nl.tread('waiting for the stop')
    if rr['state'] == 1:
        last_on = time.time()
    elif rr['state'] == 0:
        t_stop = time.time()
        break
    time.sleep(3)
if t_stop is None:
    out(step='stop-failed', note='the furnace still read running 3 min after the stand')
    sys.exit(3)
out(step='furnace-off', stop_read=time.strftime('%H:%M:%S', time.localtime(t_stop)),
    last_on_read=None if last_on is None else time.strftime('%H:%M:%S', time.localtime(last_on)),
    forced_s=round(t_stop - t_on))
# 3. the probe blocks
code1 = fr.code_for(1.0)
for k, m in enumerate((7, 9, 11, 13, 15), 1):
    while time.time() < t_stop + m * 60:
        nl.beat('block wait')
        time.sleep(2)
    res = run('N6-P%d-%dmin' % (k, m), [62739] * 8, [code1] * 8, 'night6 probe block %d: 8 groups at 62739, 1 s, from %d min after the furnace stop' % (k, m))
    res['start_after_stop_s'] = round(time.mktime(time.strptime(time.strftime('%Y-%m-%d ') + res['start'], '%Y-%m-%d %H:%M:%S')) - t_stop)
    out(step='block', **res)
# 4. fan-off arms
while time.time() < t_stop + 15 * 60:
    time.sleep(2)
A = [62599 + 9 * k for k in range(32)]
res = run('N6-fanoff-A', A, [code1] * 32, 'night6 fan-off arm A as night 5 A1: 32 planes 62599..62878 step 9, 1 s, under the stand')
res['start_after_stop_s'] = round(time.mktime(time.strptime(time.strftime('%Y-%m-%d ') + res['start'], '%Y-%m-%d %H:%M:%S')) - t_stop)
out(step='fanoff', **res)
B = [62599 + 20 * k for k in range(15)]
res = run('N6-fanoff-B', B, [fr.code_for(3.2)] * 15, 'night6 fan-off arm B as night 5 B1: 15 planes 62599..62879 step 20, 3.2 s, under the stand')
res['start_after_stop_s'] = round(time.mktime(time.strptime(time.strftime('%Y-%m-%d ') + res['start'], '%Y-%m-%d %H:%M:%S')) - t_stop)
out(step='fanoff', **res)
out(step='done')
