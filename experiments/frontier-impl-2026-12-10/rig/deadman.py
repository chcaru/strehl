"""Dead-man restore for the rig lane's day session (2026-12-10).

    python deadman.py HH:MM        wait until HH:MM local today, then restore
    python deadman.py now          restore at once (the trial run)

The restore: heater back to as found (heater-found.json), the host's settings as found if the camera is
connected (night.restore), then lamp off and camera off (night.safe), then managed power as found.
Each step is tried on its own; a failure is logged and the next step still runs. Uses the frontier
round's drivers (experiments/frontier-2026-12-10/rig) and their scratch C:/strehl-scratch/frontier/rig.
"""
import json
import pathlib
import sys
import time
import traceback

HERE = pathlib.Path(__file__).resolve().parent
DRV = HERE.parent.parent / 'frontier-2026-12-10' / 'rig'
sys.path.insert(0, str(DRV))
import night  # noqa: E402
import rigx  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/frontier/rig/deadman.log')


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
    except Exception:  # noqa: BLE001 - keep going: every step is independent
        say('FAILED', name, traceback.format_exc().replace('\n', ' | '))
        return False


def manage_as_found():
    f = json.loads(night.FOUND.read_text())
    want = bool(f['power']['manage_stack'])
    s = rigx.state()
    if bool(s['power']['manage_stack']) != want:
        rigx.cmd('power_plan', enabled=want)
        s = rigx.wait(lambda a: not a['busy'] and bool(a['power']['manage_stack']) == want, 60)
    return {'manage_stack': s['power']['manage_stack'], 'want': want}


def restore_host():
    s = rigx.state()
    if not s['connected']:
        return 'camera not connected: host camera settings not touched'
    night.restore()
    return 'night.restore done'


def run():
    say('restore begins; state', json.dumps(rigx.brief(rigx.state())))
    step('heater restore', lambda: night.heater('restore'))
    step('host settings', restore_host)
    ok = step('safe (lamp off, camera off)', night.safe)
    if not ok:
        time.sleep(30)
        step('safe, second try', night.safe)
    step('managed power as found', manage_as_found)
    step('final heater read', lambda: night.heater('read'))
    say('restore ends; state', json.dumps(rigx.brief(rigx.state())))


if __name__ == '__main__':
    arg = sys.argv[1]
    if arg != 'now':
        hh, mm = map(int, arg.split(':'))
        t = time.localtime()
        due = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hh, mm, 0, 0, 0, -1))
        say('armed for', arg, 'pid', __import__('os').getpid())
        while time.time() < due:
            time.sleep(min(30, max(1, due - time.time())))
    run()
