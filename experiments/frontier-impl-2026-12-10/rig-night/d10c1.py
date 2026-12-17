"""Lane rig, day 10, block C (C1, C2): a fresh test desktop and a plain `calibrate` as soon as the control interface
takes it. Starts the test desktop (`launch.py`, the binary in DESK_EXE), waits for the host to show it connected,
sends `calibrate` (the lens already at the start position), then reads the host's rows and alerts every 0.5 s and
the pass's stage every 2 s; stops the pass when it leaves the sweep; releases any standing hold; reads the
thermostat. Saves the pass to <scratch>/cal-TAG.json.

    python d10c1.py TAG [WAIT_S]     WAIT_S: seconds to wait after the desktop shows connected (default 0)
"""
import json
import os
import subprocess
import sys
import time

import d8arm
import desk
import nl
from nl import rigx

SWEEPING = ('aperture', 'search', 'sweep')


def t(x=None):
    x = time.time() if x is None else x
    return time.strftime('%H:%M:%S', time.localtime(x)) + '.%03d' % int((x % 1) * 1000)


def out(**kw):
    kw['at'] = t()
    print(json.dumps(kw), flush=True)


nl.night.night_start()
hb = nl.Heart()
tag = sys.argv[1]
wait_s = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
s = rigx.state()
out(step='before', position=s.get('position'), rows=d8arm.rows(s), alerts=(s.get('holds') or {}).get('alerts'))
t_launch = time.time()
r = subprocess.run([sys.executable, 'launch.py', 'S', '--scratch-local', os.environ['DESK_LOCAL'], '--exe', os.environ['DESK_EXE']],
                   capture_output=True, text=True)
out(step='launched', exit=r.returncode, took_s=round(time.time() - t_launch, 2), tail=r.stdout.strip()[-80:])
t0 = time.time()
while time.time() - t0 < 60:
    s = rigx.state()
    if any(e.get('desktop_connected') for e in (s.get('holds') or {}).get('entries') or []):
        break
    time.sleep(0.2)
t_conn = time.time()
out(step='connected', s_after_launch=round(t_conn - t_launch, 2))
while time.time() - t_conn < wait_s:
    nl.beat('d10c1 wait')
    time.sleep(1)
sent = None
for _ in range(60):
    rc, rr, err = desk.op('calibrate')
    if rc == 0:
        sent = time.time()
        break
    out(step='calibrate-refused', reply=str(rr)[:160])
    time.sleep(0.5)
out(step='calibrate-sent', s_after_launch=round(sent - t_launch, 2), s_after_connected=round(sent - t_conn, 2))
last = None
stage = None
t_stage = 0
first_row = None
stopped = False
while time.time() - sent < 300:
    nl.beat('d10c1 ' + tag)
    s = rigx.state()
    rw = [(x['state'], x.get('ended')) for x in d8arm.rows(s)]
    full = (s.get('holds') or {}).get('active') or []
    al = [a.get('message', '')[:100] for a in (s.get('holds') or {}).get('alerts') or []]
    key = json.dumps([rw, al, [a.get('failure') for a in full]])
    if key != last:
        if rw and first_row is None:
            first_row = time.time()
        out(step='row', s_after_start=round(time.time() - sent, 2), rows=rw, failure=[a.get('failure') for a in full],
            held_at=[d8arm.hms(a['held_at_unix_ms'] / 1000) if a.get('held_at_unix_ms') else None for a in full], alerts=al)
        last = key
    if time.time() - t_stage >= 2:
        c = desk.capture(desk.snapshot())
        st = (((c.get('tools') or {}).get('calibration') or {}).get('pass') or {}).get('stage')
        t_stage = time.time()
        if st != stage:
            out(step='stage', stage=st, s_after_start=round(time.time() - sent, 2))
            stage = st
        if st == 'failed' or (st not in SWEEPING and st is not None and time.time() - sent > 5):
            if st != 'failed':
                rc, rr, err = desk.op('stop_calibration')
                out(step='stopped', at_stage=st, exit=rc)
                stopped = True
            time.sleep(3)
            break
    time.sleep(0.5)
c = desk.capture(desk.snapshot())
p = (((c.get('tools') or {}).get('calibration') or {}).get('pass') or {})
sw = p.get('sweep') or {}
(nl.SCR / ('cal-%s.json' % tag)).write_text(json.dumps({'tools.calibration': (c.get('tools') or {}).get('calibration'),
                                                       'plan_view': c.get('plan_view')}, indent=1))
out(step='pass', stage=p.get('stage'), error=p.get('error'), window=sw.get('window'), range=sw.get('range'),
    positions=sw.get('positions'), first_row_s=round(first_row - sent, 2) if first_row else None)
s = rigx.state()
if any(x['state'] == 'held' for x in d8arm.rows(s)):
    rc, rr, err = desk.op('capture_hold', button={'action': 'release_standing'})
    out(step='release-standing', exit=rc)
    time.sleep(8)
s = rigx.state()
th = nl.tread('d10c1 ' + tag)
out(step='after', rows=d8arm.rows(s), alerts=(s.get('holds') or {}).get('alerts'),
    thermostat=[th['mode'], th['target_c'], th['state'], th['indoor_c']])
