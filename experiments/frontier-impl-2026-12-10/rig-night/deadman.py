"""Dead-man restore for the rig lane's night session (2026-12-10/11).

    python deadman.py watch [STALE_S] [DEADLINE HH:MM]   fire when heartbeat.txt is older than STALE_S
                                                          (default 360) or at DEADLINE (default 05:30), once
    python deadman.py now                                 restore at once (the live trial, everything as found)
    python deadman.py dry [HEARTBEAT_FILE] [STALE_S]      detection and the plan only: reads, sends nothing

The restore, each step on its own (a failure is logged and the next step still runs):
  1. thermostat back to the mode found (heater-found.json; the target is never written: the owner's
     thermostat script has no target command), read back and compared with the mode and target found;
  2. wait up to 15 min for the host to be idle (a run in progress is never interrupted);
  3. the host's settings as found, if the camera is connected (night.restore);
  4. lamp off and camera off through the host (night.safe), a second try after 30 s;
  5. managed power as found;
  6. final reads of the host and the thermostat.
Everything goes to C:/strehl-scratch/impl/rig-night/deadman.log. Never prints a key or the pairing file.
"""
import json
import os
import pathlib
import sys
import time
import traceback

import nl

OUT = nl.SCR / 'deadman.log'


def say(*a):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    with OUT.open('a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def step(name, fn):
    try:
        r = fn()
        say('OK', name, r if r is not None else '')
        return True
    except Exception:  # noqa: BLE001 - every step is independent
        say('FAILED', name, traceback.format_exc().replace('\n', ' | '))
        return False


def heater_back():
    f = json.loads(nl.night.HEATER_FOUND.read_text())['found']
    rc, r = nl.night.heater('restore')
    ok = rc == 0 and r and r.get('selected_mode') == f['selected_mode']
    tgt = r and r.get('target_c') == f['target_c']
    return {'exit': rc, 'mode': r and r.get('selected_mode'), 'want_mode': f['selected_mode'],
            'target_c': r and r.get('target_c'), 'want_target_c': f['target_c'], 'mode_ok': bool(ok),
            'target_ok': bool(tgt)}


def host_idle():
    s = nl.rigx.wait(lambda a: not a['busy'], 900)
    return {'phase': s['phase'], 'busy': s['busy'], 'message': s['message']}


def manage_as_found():
    f = json.loads(nl.night.FOUND.read_text())
    want = bool(f['power']['manage_stack'])
    s = nl.rigx.state()
    if bool(s['power']['manage_stack']) != want:
        nl.rigx.cmd('power_plan', enabled=want)
        s = nl.rigx.wait(lambda a: not a['busy'] and bool(a['power']['manage_stack']) == want, 60)
    return {'manage_stack': s['power']['manage_stack'], 'want': want}


def restore_host():
    s = nl.rigx.state()
    if not s['connected']:
        return 'camera not connected: host camera settings not touched'
    nl.night.restore()
    return 'night.restore done'


def run():
    say('restore begins; state', json.dumps(nl.rigx.brief(nl.rigx.state())))
    step('thermostat mode as found', heater_back)
    step('host idle (up to 15 min)', host_idle)
    step('host settings as found', restore_host)
    if not step('safe (lamp off, camera off)', nl.night.safe):
        time.sleep(30)
        step('safe, second try', nl.night.safe)
    step('managed power as found', manage_as_found)
    step('final thermostat read', lambda: nl.night.heater('read'))
    say('restore ends; state', json.dumps(nl.rigx.brief(nl.rigx.state())))


def age(hb):
    try:
        return time.time() - int(pathlib.Path(hb).read_text().split()[0]) / 1000.0
    except (OSError, ValueError, IndexError):
        return float('inf')


def deadline_unix(hhmm):
    hh, mm = map(int, hhmm.split(':'))
    t = time.localtime()
    due = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hh, mm, 0, 0, 0, -1))
    if due < time.time() - 12 * 3600:
        due += 86400
    elif due < time.time() and hh < 12 and t.tm_hour >= 12:
        due += 86400
    return due


def dry(hb, stale):
    say('DRY RUN: heartbeat', hb, 'age %.1f s' % age(hb), 'stale after', stale, 's')
    while age(hb) <= stale:
        time.sleep(1)
    say('DRY RUN: heartbeat stale (age %.1f s): would restore now' % age(hb))
    s = nl.rigx.state()
    f = json.loads(nl.night.HEATER_FOUND.read_text())['found']
    r = nl.tread('deadman dry')
    say('DRY RUN: thermostat now mode', r['mode'], 'target', r['target_c'], '-> would set mode', f['selected_mode'],
        '(found target', f['target_c'], ')')
    b = nl.rigx.brief(s)
    say('DRY RUN: host now busy', b['busy'], 'connected', b['connected'], 'camera on', b['camera_on'], 'lamp on',
        b['light_on'], 'manage', b['manage'])
    say('DRY RUN: would wait for idle, then', 'night.restore' if b['connected'] else 'skip host settings (not connected)',
        '; night.safe (lamp off', b['light_on'], '-> False, camera', b['camera_on'], '-> False); managed power ->',
        json.loads(nl.night.FOUND.read_text())['power']['manage_stack'])
    say('DRY RUN: done; nothing sent')


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'now':
        run()
    elif op == 'dry':
        dry(sys.argv[2] if len(sys.argv) > 2 else str(nl.HEARTBEAT), float(sys.argv[3]) if len(sys.argv) > 3 else 360)
    elif op == 'watch':
        stale = float(sys.argv[2]) if len(sys.argv) > 2 else 360.0
        due = deadline_unix(sys.argv[3] if len(sys.argv) > 3 else '05:30')
        (nl.SCR / 'deadman.pid').write_text(str(os.getpid()))
        say('armed: pid', os.getpid(), 'stale after', stale, 's; deadline', time.strftime('%Y-%m-%d %H:%M', time.localtime(due)))
        while True:
            a = age(nl.HEARTBEAT)
            if a > stale:
                say('FIRING: heartbeat age %.0f s' % a)
                break
            if time.time() >= due:
                say('FIRING: deadline reached')
                break
            time.sleep(5)
        run()
        say('dead-man finished; exiting')
    else:
        raise SystemExit(__doc__)
