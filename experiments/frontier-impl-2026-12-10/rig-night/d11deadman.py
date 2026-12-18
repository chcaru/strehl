"""Lane rig, night 11: the dead-man restore. deadman2.py's end state, with the camera's state as found put back too.

    python d11deadman.py watch [STALE_S] [DEADLINE HH:MM]   fire when heartbeat.txt is older than STALE_S (default 360)
                                                            or at DEADLINE (default 06:50), once
    python d11deadman.py now                                the same at once

The end state, each step on its own (a failure is logged and the rest still runs):
  1. Wait for the host to be idle (at most 10 min).
  2. Thermostat: mode Heat (deadman2.heater; the target is never written).
  3. Any standing or kept hold released (`hold_release_standing`), then read.
  4. The owner's plan (day2.settings, from the session's found.json; the camera powered for it only if needed).
  5. If the camera is connected: aperture, ISO, shutter and shots as found at the session's first connect
     (<scratch>/found-connected.json), and the lens to its position as found (LENS_FOUND, 59523 tonight).
  6. Lamp off through the host, else its plug.
  7. Camera off through the host if connected; then its plug read and cut directly if still on.
  8. Final reads: host settings, plugs, thermostat, holds.
Log: <scratch>/d11deadman.log. Never prints a key, an address or the hold's commands.
"""
import json
import os
import sys
import time
import traceback

import nl
from nl import rigx
import day2
import deadman2 as D

OUT = nl.SCR / 'd11deadman.log'
LENS_FOUND = 59523


def say(*a):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    with OUT.open('a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def step(name, fn):
    try:
        r = fn()
        say('OK', name, json.dumps(r, default=str)[:600] if r is not None else '')
        return r
    except Exception:  # noqa: BLE001
        say('FAILED', name, traceback.format_exc().replace('\n', ' | ')[-1500:])
        return None


def release():
    s = rigx.state()
    held = [a for a in (s.get('holds') or {}).get('active') or [] if a.get('state') == 'held']
    if held:
        rigx.cmd('hold_release_standing')
        time.sleep(15)
    s = rigx.state()
    return {'active': [(a.get('name'), a.get('state'), a.get('ended')) for a in (s.get('holds') or {}).get('active') or []],
            'alerts': (s.get('holds') or {}).get('alerts')}


def camera_as_found():
    s = rigx.state()
    if not s['connected']:
        return {'skipped': 'camera not connected'}
    c = json.loads((nl.SCR / 'found-connected.json').read_text())
    e = c.get('exposure') or {}
    rigx.set_aperture(e.get('f_number'))
    rigx.set_exposure(e.get('iso'), e.get('shutter'))
    rigx.set_shots(c.get('shots_per_plane') or 4)
    rigx.settled()
    rigx.cmd('focus', target=LENS_FOUND)
    s = rigx.wait(lambda q: not q['busy'] and q.get('position') == LENS_FOUND, 200)
    e2 = s.get('exposure') or {}
    return {'iso': e2.get('iso'), 'shutter': e2.get('shutter'), 'f_number': e2.get('f_number'),
            'shots': s.get('shots_per_plane'), 'position': s.get('position')}


def run():
    say('end state begins')
    step('host idle', D.wait_idle)
    step('thermostat Heat', D.heater)
    step('holds released', release)
    step('host settings', D.settings_with_camera)
    step('camera as found', camera_as_found)
    step('lamp off', D.lamp_off)
    step('camera off', D.camera_off)
    step('final read', day2.read)
    step('final plugs', lambda: [day2.plug('camera'), day2.plug('light')])
    step('final thermostat', lambda: nl.tread('d11deadman final'))
    step('final holds', lambda: (rigx.state().get('holds') or {}).get('alerts'))
    say('end state ends')


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'now':
        run()
    elif op == 'watch':
        stale = float(sys.argv[2]) if len(sys.argv) > 2 else 360.0
        hh, mm = map(int, (sys.argv[3] if len(sys.argv) > 3 else '06:50').split(':'))
        t = time.localtime()
        due = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hh, mm, 0, 0, 0, -1))
        if due <= time.time():
            due += 86400
        (nl.SCR / 'd11deadman.pid').write_text(str(os.getpid()))
        say('armed: pid', os.getpid(), 'stale after', stale, 's; deadline', time.strftime('%H:%M', time.localtime(due)))
        while True:
            a = D.age()
            if a > stale:
                say('FIRING: heartbeat age %.0f s' % a)
                break
            if time.time() >= due:
                say('FIRING: deadline')
                break
            time.sleep(5)
        run()
    else:
        raise SystemExit(__doc__)
