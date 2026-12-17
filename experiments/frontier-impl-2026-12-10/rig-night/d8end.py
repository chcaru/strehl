"""Lane rig, day 8: the session's end (rig-handover.md section 2, item 7), each step on its own and read back.

    python d8end.py

1. Any standing or kept hold released through the test desktop (`hold release-standing`), the rows read.
2. The owner's plan sent again with day2.settings() (the camera connected; managed power on) and read back.
3. The camera's exposure as found on night 7's restore: ISO 100, 1 s (655370), f/8, four-shot, read back.
4. The test desktop closed (`shutdown`).
5. Disconnect; lamp and camera off through the host; both plugs cut directly and read (output false, 0 W).
6. Thermostat read from the appliance; holds and alerts read.
One JSON line a step.
"""
import json
import subprocess
import sys
import time

import d8arm
import day2
import desk
import nl
from nl import rigx


def out(**kw):
    d8arm.out(**kw)


def step(name, fn):
    try:
        r = fn()
        out(step=name, ok=True, result=r)
        return r
    except Exception as e:  # noqa: BLE001
        out(step=name, ok=False, error=repr(e)[:400])
        return None


def release():
    s = rigx.state()
    held = [x for x in d8arm.rows(s) if x['state'] == 'held']
    if held:
        r = desk.run(['hold', 'release-standing'])
        time.sleep(8)
    s = rigx.state()
    alerts = (s.get('holds') or {}).get('alerts') or []
    dismissed = None
    if any(a.get('unknown') for a in alerts):
        # 16:33: step 12's close left an "unknown" alert though the release ran (Heat 21 read); Dismiss is the
        # row's own button for it, after the thermostat was read by hand
        th = nl.tread('before dismiss')
        if th['target_c'] == 21:
            dismissed = desk.run(['hold', 'dismiss', '--name', 'Heating'])[0]
            time.sleep(4)
        s = rigx.state()
    return {'before': held, 'after': d8arm.rows(s), 'alerts_before': alerts, 'dismiss_exit': dismissed,
            'alerts': (s.get('holds') or {}).get('alerts')}


def wake_and_settings():
    s = rigx.state()
    if not s['connected']:
        d8arm.wake()
    return day2.settings()


def exposure():
    rigx.set_aperture(800)
    rigx.set_exposure(100, 655370)
    rigx.set_shots(4)
    s = rigx.idle()
    e = s['exposure']
    return {'iso': e.get('iso'), 'shutter': e.get('shutter'), 'f_number': e.get('f_number'), 'shots': s.get('shots_per_plane')}


def close_desktop():
    rc = desk.run(['shutdown'])[0]
    return {'shutdown_exit': rc}


def power_off():
    out_ = {}
    try:
        rigx.cmd('disconnect')
        rigx.wait(lambda a: not a['busy'], 60)
        out_['disconnect'] = True
    except Exception as e:  # noqa: BLE001
        out_['disconnect_error'] = repr(e)[:200]
    for dev in ('light', 'camera'):
        try:
            s = rigx.state()
            if (s['power'][dev] or {}).get('on'):
                rigx.cmd('power', device=dev, on=False)
                rigx.wait(lambda a: not a['busy'] and not (a['power'][dev] or {}).get('on'), 120)
            out_[dev + '_host'] = 'off'
        except Exception as e:  # noqa: BLE001
            out_[dev + '_host_error'] = repr(e)[:200]
    out_['camera_plug'] = day2.plug('camera', 'off')
    out_['light_plug'] = day2.plug('light', 'off')
    time.sleep(3)
    out_['camera_plug_read'] = day2.plug('camera')
    out_['light_plug_read'] = day2.plug('light')
    return out_


def reads():
    r = nl.tread('d8end final')
    s = rigx.state()
    return {'thermostat': [r['mode'], r['target_c'], r['state'], r['indoor_c']], 'read_at': r['local'],
            'rows': d8arm.rows(s), 'alerts': (s.get('holds') or {}).get('alerts'), 'host': day2.read()}


if __name__ == '__main__':
    nl.night.night_start()
    nl.beat('d8end')
    step('release', release)
    nl.beat('d8end')
    step('owner-settings', wake_and_settings)
    nl.beat('d8end')
    step('exposure', exposure)
    nl.beat('d8end')
    step('close-desktop', close_desktop)
    nl.beat('d8end')
    step('power-off', power_off)
    nl.beat('d8end')
    step('reads', reads)
