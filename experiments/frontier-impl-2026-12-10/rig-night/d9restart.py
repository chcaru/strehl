"""Lane rig, night 9: step 13's second half. With a kept row present (and no capture running): the capture host
restarted on the Pi (`systemctl restart strehl-capture`, the one restart allowed tonight), then the host's rows,
alerts, the thermostat and the test desktop's hold words read until the heating is back (at most 120 s), then 60 s
more. Prints no key or address.

    python d9restart.py
"""
import json
import time

import d8arm
import desk
import nl
import pi
from nl import rigx


def t(x=None):
    x = time.time() if x is None else x
    return time.strftime('%H:%M:%S', time.localtime(x)) + '.%03d' % int((x % 1) * 1000)


def out(**kw):
    kw['at'] = t()
    print(json.dumps(kw), flush=True)


def words():
    try:
        c = desk.capture(desk.snapshot())
        h = (c.get('plan_view') or {}).get('holds') or {}
        return {k: h.get(k) for k in ('standing', 'held', 'alerts', 'notices', 'desktop_error', 'error')}
    except Exception as e:  # noqa: BLE001
        return {'error': repr(e)[:160]}


nl.night.night_start()
hb = nl.Heart()
s = rigx.state()
kept = [x for x in d8arm.rows(s) if x['state'] == 'held' and x['kept_until_unix_ms']]
out(step='before', kept=kept, phase=s['phase'], busy=s['busy'], words=words())
assert kept and not s['busy'] and s['phase'] not in ('capturing', 'paused'), 'no kept hold, or a capture runs'
t0 = time.time()
rc, so, se = pi.run('import subprocess\nr = subprocess.run(["systemctl", "restart", "strehl-capture"], capture_output=True, '
                    'text=True)\nprint(r.returncode)', root=True, timeout=90)
out(step='restart-sent', exit=rc, systemctl=so.strip()[-20:], took_s=round(time.time() - t0, 2))
first21 = None
last = None
back = None
while time.time() - t0 < 120:
    nl.beat('d9restart')
    try:
        s = rigx.state(tries=1)
        if back is None:
            back = time.time()
            out(step='host-answers', s_after=round(back - t0, 2), phase=s['phase'])
        rw = [(x['state'], x['ended']) for x in d8arm.rows(s)]
        al = [a.get('message', '')[:100] for a in (s.get('holds') or {}).get('alerts') or []]
        key = json.dumps([rw, al])
        if key != last:
            out(step='row', s_after=round(time.time() - t0, 2), rows=rw, alerts=al)
            last = key
    except Exception as e:  # noqa: BLE001
        pass
    r = nl.tread('d9restart')
    if r['target_c'] == 21 and first21 is None:
        first21 = r['local']
        out(step='heat21', s_after=round(time.time() - t0, 2), thermostat=[r['mode'], r['target_c'], r['state'], r['indoor_c']])
    if first21 and back:
        break
    time.sleep(2)
out(step='desktop-words', words=words())
for _ in range(6):
    nl.beat('d9restart after')
    r = nl.tread('d9restart after')
    s = rigx.state()
    out(step='after', thermostat=[r['mode'], r['target_c'], r['state'], r['indoor_c']],
        rows=[(x['state'], x['ended']) for x in d8arm.rows(s)],
        alerts=[a.get('message', '')[:100] for a in (s.get('holds') or {}).get('alerts') or []],
        connected=s['connected'], phase=s['phase'])
    time.sleep(10)
out(step='desktop-words-end', words=words())
out(step='summary', first_heat21_read=first21, host_back_s=round(back - t0, 2) if back else None)
