"""Lane rig-day3: log every change of the host's phase, message kind, holds (active and alerts), retakes.off and
the plugs, plus every new line of the owner's hold-program log, with times, until STOP-D3LOG exists in the scratch.
Optionally closes the session's desktop once a stack reaches plane N: a file CLOSE-AT holding N (deleted when done).
Reads only, except that close. Never feeds the dead-man's heartbeat."""
import json
import os
import pathlib
import re
import time

import day2
import desk
import nl
from nl import rigx

STOP = nl.SCR / 'STOP-D3LOG'
CLOSE = nl.SCR / 'CLOSE-AT'
OUT = nl.SCR / 'd3log.txt'
HOLDLOG = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl' / 'hold-programs' / 'heating-hold.log'


def say(*a):
    line = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    with OUT.open('a', encoding='utf-8') as f:
        f.write(line + '\n')


last = None
n_hold = len(HOLDLOG.read_text(errors='replace').splitlines()) if HOLDLOG.exists() else 0
last_plugs = None
k = 0
while not STOP.exists():
    try:
        s = rigx.state()
        h = s.get('holds') or {}
        active = [(a.get('name'), a.get('state'), a.get('outcome'), a.get('standing'), a.get('desktop_lost'),
                   a.get('dismissed'), a.get('failure')) for a in h.get('active') or []]
        alerts = [(a.get('name'), a.get('message', '')[:140], {x: a.get(x) for x in ('unknown', 'stacked') if a.get(x)})
                  for a in h.get('alerts') or []]
        msg = (s.get('message') or '')
        kind = re.sub(r'\d+', '#', msg)[:60]
        off = (s.get('retakes') or {}).get('off')
        key = json.dumps([s['phase'], s['connected'], kind, active, alerts, off])
        if key != last:
            say('HOST phase=%s conn=%s cam=%s light=%s msg=%s active=%s alerts=%s off=%s' % (
                s['phase'], s['connected'], (s['power'].get('camera') or {}).get('on'),
                (s['power'].get('light') or {}).get('on'), msg[:160].encode('ascii', 'replace').decode(),
                json.dumps(active), json.dumps(alerts), json.dumps(off)))
            last = key
        if CLOSE.exists():
            n = int(CLOSE.read_text().strip() or '0')
            m = re.search(r'Plane (\d+) of', msg)
            if m and int(m.group(1)) >= n:
                rc, j, out, err = desk.run(['shutdown'])
                say('DESKTOP CLOSED at plane', m.group(1), 'exit', rc, out[-150:])
                CLOSE.unlink()
        if HOLDLOG.exists():
            lines = HOLDLOG.read_text(errors='replace').splitlines()
            for ln in lines[n_hold:]:
                say('HOLDPROG', ln[:260])
            n_hold = len(lines)
        k += 1
        if k % 10 == 0:
            plugs = [day2.plug(r)['output'] for r in ('camera', 'light')]
            if plugs != last_plugs:
                say('PLUGS camera/light', plugs)
                last_plugs = plugs
    except Exception as e:  # noqa: BLE001 - logged, the loop goes on
        say('ERR', repr(e)[:200])
    time.sleep(3)
say('stopped')
