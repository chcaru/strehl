"""Lane rig, day 10, block B: the next stack inside the kept time, or a watch over the cap.

    python d10next.py start ARM LEAD_S       wait until LEAD_S seconds before the kept row's kept_until, check the row
                                             is `held` with a kept_until, read the plan view (strip, cap line), plan ARM
                                             (d8arm.plan) and Start it (d8arm.start), followed to its end
    python d10next.py plan ARM               plan ARM now and print the plan view (strip, ends, cap lines), no Start
    python d10next.py capwatch               from 40 s before the held row's until_unix_ms to 90 s after: the host's
                                             rows, alerts, phase and message every 1 s on change, the thermostat every 5 s
"""
import json
import sys
import time

import d8arm
import nl
from nl import rigx


def out(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def held_row():
    s = rigx.state()
    return [x for x in d8arm.rows(s) if x['state'] == 'held'], s


if __name__ == '__main__':
    nl.night.night_start()
    hb = nl.Heart()
    op = sys.argv[1]
    if op == 'plan':
        d8arm.plan(sys.argv[2])
        out(step='view', view=d8arm.view())
    elif op == 'start':
        arm, lead = sys.argv[2], float(sys.argv[3])
        rows, s = held_row()
        kept = [x for x in rows if x['kept_until_unix_ms']]
        assert kept, 'no kept hold: not started'
        due = kept[0]['kept_until_unix_ms'] / 1000.0 - lead
        out(step='wait', start_at=d8arm.hms(due), kept_until=d8arm.hms(kept[0]['kept_until_unix_ms'] / 1000.0),
            until=d8arm.hms(kept[0]['until_unix_ms'] / 1000.0))
        d8arm.plan(arm)
        out(step='view-after-plan', view=d8arm.view())
        while time.time() < due:
            nl.beat('d10next wait')
            time.sleep(2)
        rows, s = held_row()
        kept = [x for x in rows if x['kept_until_unix_ms']]
        assert kept, 'the kept hold lapsed before the Start: not started'
        out(step='view-before-start', view=d8arm.view(), row=kept[0])
        d8arm.start(arm)
    elif op == 'capwatch':
        rows, s = held_row()
        assert rows, 'nothing held'
        until = rows[0]['until_unix_ms'] / 1000.0
        out(step='capwatch', until=d8arm.hms(until))
        while time.time() < until - 40:
            nl.beat('capwatch wait')
            time.sleep(2)
        last = None
        tt = 0
        while time.time() < until + 90:
            nl.beat('capwatch')
            s = rigx.state()
            key = json.dumps([[(x['state'], x['ended']) for x in d8arm.rows(s)],
                              [a.get('message', '')[:120] for a in (s.get('holds') or {}).get('alerts') or []],
                              (s.get('message') or '')[:60]])
            if key != last:
                out(step='host', s_from_until=round(time.time() - until, 1), rows=d8arm.rows(s),
                    alerts=[a.get('message', '')[:200] for a in (s.get('holds') or {}).get('alerts') or []],
                    phase=s['phase'], msg=(s.get('message') or '')[:160].encode('ascii', 'replace').decode(),
                    completed=s.get('completed'), total=s.get('total'))
                last = key
            if time.time() - tt >= 5:
                r = nl.tread('capwatch')
                out(step='thermostat', s_from_until=round(time.time() - until, 1),
                    thermostat=[r['mode'], r['target_c'], r['state'], r['indoor_c']])
                tt = time.time()
            time.sleep(1)
        out(step='capwatch-end', view=d8arm.view())
