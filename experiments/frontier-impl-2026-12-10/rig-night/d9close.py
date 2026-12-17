"""Lane rig, night 9: the test desktop's close in a kept time (candidate 17's clean close, H2/H3/H5 of the brief).

    python d9close.py now [DELAY_S]       close (`shutdown`, the headless close) DELAY_S after the kept time began
                                          (default 30 s after the stack's end, i.e. after hold_kept)
    python d9close.py after-kept [MS]     close MS ms after the kept row's kept_until (default 400)

Before: the kept row and the test desktop's pid (from its session file, image checked). The close is sent on its own
thread; the host's rows are read every 0.5 s for 30 s, the process's exit time taken, and the thermostat read at once
and every 5 s. Then 60 s of 10 s reads. One JSON line per change, times local with ms.
"""
import json
import sys
import threading
import time

import d8arm
import d8notice as N
import desk
import nl
from nl import rigx


def t(x=None):
    x = time.time() if x is None else x
    return time.strftime('%H:%M:%S', time.localtime(x)) + '.%03d' % int((x % 1) * 1000)


def out(**kw):
    kw['at'] = t()
    print(json.dumps(kw), flush=True)


def alive(pid):
    return N.image_of(pid) is not None


nl.night.night_start()
hb = nl.Heart()
mode = sys.argv[1]
arg = float(sys.argv[2]) if len(sys.argv) > 2 else None
s = rigx.state()
kept = [x for x in d8arm.rows(s) if x['state'] == 'held' and x['kept_until_unix_ms']]
pid = N.test_pid()
out(step='before', mode=mode, kept=kept, pid=pid, image_ok=N.image_of(pid) == N.EXE, alerts=(s.get('holds') or {}).get('alerts'))
assert kept, 'no kept hold: nothing to test'
assert N.image_of(pid) == N.EXE and pid != N.RECEIVER_PID
ku = kept[0]['kept_until_unix_ms'] / 1000.0
if mode == 'now':
    due = time.time() + (arg if arg is not None else 0.0)
else:
    due = ku + (arg if arg is not None else 400) / 1000.0
while time.time() < due:
    nl.beat('d9close wait')
    time.sleep(0.05 if due - time.time() < 2 else 1)
res = {}


def close():
    res['sent'] = time.time()
    res['rc'] = desk.run(['shutdown'])[0]
    res['returned'] = time.time()


th = threading.Thread(target=close, daemon=True)
th.start()
out(step='close-sent', at_s_after_kept_until=round(time.time() - ku, 3))
t0 = time.time()
last = None
gone = None
first21 = None
next_t = t0
while time.time() - t0 < 30:
    nl.beat('d9close watch')
    s = rigx.state()
    rw = [(x['state'], x['ended']) for x in d8arm.rows(s)]
    al = [a.get('message', '')[:60] for a in (s.get('holds') or {}).get('alerts') or []]
    key = (json.dumps(rw), json.dumps(al))
    if key != last:
        out(step='row', s_after=round(time.time() - t0, 2), rows=rw, alerts=al)
        last = key
    if gone is None and not alive(pid):
        gone = time.time()
        out(step='process-gone', s_after=round(gone - t0, 2))
    if time.time() >= next_t and first21 is None:
        r = nl.tread('d9close %s' % mode)
        out(step='thermostat', s_after=round(time.time() - t0, 2), mode=r['mode'], target_c=r['target_c'],
            state=r['state'], indoor_c=r['indoor_c'])
        if r['target_c'] == 21:
            first21 = r['local']
        next_t = time.time() + 5
    time.sleep(0.5)
th.join(timeout=30)
out(step='close-returned', rc=res.get('rc'), held_s=round(res.get('returned', 0) - res.get('sent', 0), 2))
for _ in range(6):
    nl.beat('d9close after')
    r = nl.tread('d9close after')
    s = rigx.state()
    out(step='after', thermostat=[r['mode'], r['target_c'], r['state'], r['indoor_c']],
        rows=[(x['state'], x['ended']) for x in d8arm.rows(s)],
        alerts=[a.get('message', '')[:80] for a in (s.get('holds') or {}).get('alerts') or []])
    time.sleep(10)
out(step='summary', first_heat21_read=first21, process_gone_s=round(gone - t0, 2) if gone else None)
