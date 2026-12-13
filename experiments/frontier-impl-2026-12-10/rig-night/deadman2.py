"""Dead-man for lane rig-day2 (2026-12-11): the brief's end state, without an agent.

    python deadman2.py watch [STALE_S] [DEADLINE HH:MM]   fire when heartbeat.txt is older than STALE_S (default 360)
                                                          or at DEADLINE (default 18:00), once
    python deadman2.py now                                the same at once (the trial)

The end state, each step on its own (a failure is logged and the rest still runs):
  1. If the host is capturing or downloading, wait for it to be idle, at most 10 min (a plug is never cut
     while a RAW may be downloading, unless the wait runs out).
  2. Thermostat: mode Heat (the target is never written; it is read back and logged).
  3. Host settings (day2.settings): step 8, highlight ladder, subject 22642, error correction on (2), and the
     marks 55760 / 56780 if the camera is connected and ready; managed power on.
  4. Lamp off through the host; if the host refuses or fails, the lamp's plug directly.
  5. Camera off through the host (standby, then its plug) if it is connected and ready; then the camera's plug
     is read directly and cut directly if it is still on (the owner's approval, 2026-12-11).
  6. Holds: holds.json and the test hold program removed from the Pi (no hold left).
  7. Final reads: host settings, plugs, thermostat.
Log: <scratch>/deadman2.log.
"""
import json
import os
import sys
import time
import traceback

import nl
from nl import night, rigx
import day2
import pi

OUT = nl.SCR / 'deadman2.log'


def say(*a):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    with OUT.open('a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def step(name, fn):
    try:
        r = fn()
        say('OK', name, json.dumps(r)[:600] if r is not None else '')
        return r
    except Exception:  # noqa: BLE001
        say('FAILED', name, traceback.format_exc().replace('\n', ' | ')[-1500:])
        return None


def wait_idle():
    t0 = time.time()
    while time.time() - t0 < 600:
        s = rigx.state()
        st = s.get('storage') or {}
        if not s['busy'] and not st.get('pending_frames') and s['phase'] not in ('capturing', 'paused', 'scanning'):
            return {'phase': s['phase'], 'waited_s': round(time.time() - t0)}
        time.sleep(5)
    return {'phase': rigx.state()['phase'], 'waited_s': 600, 'note': 'still busy after 10 min'}


def heater():
    rc, _ = night.t6('heat')
    rc2, r = night.t6('read')
    return {'set_exit': rc, 'mode': r and r.get('selected_mode'), 'target_c': r and r.get('target_c')}


def lamp_off():
    try:
        s = rigx.state()
        if (s['power']['light'] or {}).get('on'):
            rigx.cmd('power', device='light', on=False)
            rigx.wait(lambda a: not a['busy'] and not (a['power']['light'] or {}).get('on'), 60)
        return {'host': 'off', 'plug': day2.plug('light')}
    except Exception as e:  # noqa: BLE001
        return {'host_failed': repr(e)[:200], 'plug': day2.plug('light', 'off')}


def camera_off():
    out = {}
    try:
        s = rigx.state()
        if s['connected'] and s['phase'] not in ('fault',) and (s['power']['camera'] or {}).get('on'):
            rigx.cmd('power', device='camera', on=False)
            rigx.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 180)
            out['host'] = 'off'
    except Exception as e:  # noqa: BLE001
        out['host_failed'] = repr(e)[:200]
    p = day2.plug('camera')
    if p['output']:
        p = day2.plug('camera', 'off')
        out['cut_directly'] = True
    out['plug'] = p
    return out


def settings_with_camera():
    """The host takes settings only from a connected, ready camera: power it on and connect if needed (the
    camera_off step after this cuts it again)."""
    r = day2.read()
    t = day2.TARGET
    if (r['start'], r['end'], r['step'], r['highlight_ok'], r['subject'], r['error_correction'], r['max_retakes'],
            r['manage_stack']) == (t['start'], t['end'], t['step'], True, t['reference_focus'], True, t['max_retakes'], True):
        return {'skipped': 'the host already holds the settings; the camera is not powered for them', 'read': r}
    s = rigx.state()
    if s['phase'] == 'fault':
        return {'skipped': 'camera faulted: settings not set; the camera step cuts its plug'}
    if not s['connected']:
        nl.day.up()
    return day2.settings()


def holds_off():
    # 16:20: the owner's Heating hold is now configured on purpose (/etc/strehl-capture/holds.json, the root's go):
    # the files stay. "No hold left" means none applied: standing holds are released, and what is held is read.
    s = rigx.state()
    h = s.get('holds') or {}
    if h.get('standing') or any(a.get('standing') and a.get('state') == 'held' for a in h.get('active') or []):
        try:
            rigx.cmd('hold_release_standing')
        except Exception as e:  # noqa: BLE001
            return {'release_standing_failed': repr(e)[:200]}
        time.sleep(10)
    s = rigx.state()
    return {'active': [(a.get('name'), a.get('state')) for a in (s.get('holds') or {}).get('active') or []]}


def run():
    say('end state begins')
    step('host idle', wait_idle)
    step('thermostat Heat', heater)
    step('host settings', settings_with_camera)
    step('lamp off', lamp_off)
    step('camera off', camera_off)
    step('holds removed from the Pi', holds_off)
    step('final read', day2.read)
    step('final plugs', lambda: [day2.plug('camera'), day2.plug('light')])
    step('final thermostat', lambda: nl.tread('deadman2 final'))
    say('end state ends')


def age():
    # a missing file is no heartbeat; an unreadable or half-written one is read again (three tries)
    for _ in range(3):
        if not nl.HEARTBEAT.exists():
            return float('inf')
        try:
            return time.time() - int(nl.HEARTBEAT.read_text().split()[0]) / 1000.0
        except (OSError, ValueError, IndexError):
            time.sleep(1)
    return 0.0 if nl.HEARTBEAT.exists() else float('inf')


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'now':
        run()
    elif op == 'watch':
        stale = float(sys.argv[2]) if len(sys.argv) > 2 else 360.0
        hh, mm = map(int, (sys.argv[3] if len(sys.argv) > 3 else '18:00').split(':'))
        t = time.localtime()
        due = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hh, mm, 0, 0, 0, -1))
        if due <= time.time():
            due += 86400   # 2026-12-11 23:22: a deadline already past today is tomorrow's (it fired at once)
        (nl.SCR / 'deadman2.pid').write_text(str(os.getpid()))
        say('armed: pid', os.getpid(), 'stale after', stale, 's; deadline', time.strftime('%H:%M', time.localtime(due)))
        while True:
            a = age()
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
