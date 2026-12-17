"""Lane rig, day 8: one acceptance cycle of the kept heating hold (session-hold.md section 6) on a short product stack
at the owner's values (10 planes, step 8, 1 s, f/8, ISO 100, the owner's ladder every 2 at 1/20 s with a reactive
1/200 s; managed power off so the camera stays warm between cycles, the root's ruling of 13:31).

    python d8acc.py STEP [--chain]   STEP: 17, 16e, 16s, 12, 13a, 14
        the stack (plan, Start through the test desktop, followed to its end: hold_kept), then the step's action:
        17   Release now on the kept row, 0.5 s after the desktop's reply WM_QUERYENDSESSION then WM_ENDSESSION(1) to
             the test desktop's own notice window; thermostat read until Heat 21; the test desktop then closed by
             hand (shutdown) and started again
        16e  the session-end notice alone; Heat 21 read; closed by hand and started again
        16s  the sleep notice; Heat 21 read; the wake notice
        12   the test desktop closed (shutdown) during the kept time; Heat 21 read; started again
        13a  the test desktop killed (its process id, started by this lane) during the kept time; Heat 21 read;
             started again
        14   Release now as the phone page sends it (host command hold_release_now); Heat 21 read
        --chain  no stack: the previous cycle's kept hold is used (step 10 put a stack in front)
    python d8acc.py 10 STEP          wait until the last minute of the kept time, then Start (step 10), followed to its
                                     end; then STEP's action as above

Afterwards the row (ended), alerts and 120 s of thermostat reads (step 15: the furnace's state after the release).
"""
import json
import os
import subprocess
import sys
import time

import d8arm
import d8notice as N
import desk
import nl
from nl import rigx

LAUNCH = [sys.executable, 'launch.py', 'S', '--scratch-local', os.environ.get('DESK_LOCAL', 'C:/strehl-scratch/impl/rig-night9/local'),
          '--exe', os.environ.get('DESK_EXE', '')]   # night 9


def out(**kw):
    d8arm.out(**kw)


def relaunch():
    r = subprocess.run(LAUNCH, capture_output=True, text=True)
    out(step='relaunch', exit=r.returncode, tail=r.stdout.strip()[-160:].replace('\\\\', '/'))
    t0 = time.time()
    while time.time() - t0 < 120:
        nl.beat('relaunch')
        s = rigx.state()
        if any(e.get('desktop_connected') for e in (s.get('holds') or {}).get('entries') or []):
            out(step='desktop-connected', after_s=round(time.time() - t0, 1), pid=N.test_pid())
            return
        time.sleep(2)
    out(step='desktop-not-connected')


def after(label, t_action):
    """Rows and thermostat for 120 s after the action (Heat 21 and the furnace's state)."""
    first21 = None
    t0 = time.time()
    while time.time() - t0 < 120:
        nl.beat('after ' + label)
        r = nl.tread('after ' + label)
        if r['target_c'] == 21 and first21 is None:
            first21 = r['local']
        s = rigx.state()
        out(step='after', label=label, s_after=round(time.time() - t_action, 1), thermostat=[r['mode'], r['target_c'],
            r['state'], r['indoor_c']], rows=d8arm.rows(s), alerts=(s.get('holds') or {}).get('alerts'))
        time.sleep(10 if first21 else 2)
    out(step='summary', label=label, first_heat21_read=first21)


def stack(arm):
    d8arm.plan(arm)
    d8arm.start(arm)


def action(step):
    t = time.time()
    w = N.notice_window(N.test_pid()) if step in ('17', '16e', '16s') else None
    if step in ('17', '16e', '16s') and not w:
        out(step='no-window')
        return
    if step == '17':
        out(step='release-press')
        rc, r, err = desk.op('capture_hold', button={'action': 'release_now', 'name': 'Heating'})
        out(step='release-reply', exit=rc, reply=str(r)[:200], err=err[:200])
        time.sleep(0.5)
        N.session_end(w)
        r = nl.tread('17 notice returned')
        out(step='thermostat-at-return', thermostat=[r['mode'], r['target_c'], r['state'], r['indoor_c']], read_at=r['local'])
        after('17', t)
        rc, r, err = desk.run(['shutdown'])[0], None, ''
        out(step='closed-by-hand', exit=rc)
        time.sleep(5)
        relaunch()
    elif step == '16e':
        N.session_end(w)
        r = nl.tread('16e notice returned')
        out(step='thermostat-at-return', thermostat=[r['mode'], r['target_c'], r['state'], r['indoor_c']], read_at=r['local'])
        after('16e', t)
        out(step='closed-by-hand', exit=desk.run(['shutdown'])[0])
        time.sleep(5)
        relaunch()
    elif step == '16s':
        out(step='sleep-send')
        out(step='sleep-returned', **N.deliver(w, N.WM_POWERBROADCAST, N.PBT_APMSUSPEND))
        after('16s', t)
        out(step='wake-send')
        out(step='wake-returned', **N.deliver(w, N.WM_POWERBROADCAST, N.PBT_APMRESUMEAUTOMATIC))
        time.sleep(10)
        s = rigx.state()
        out(step='after-wake', rows=d8arm.rows(s), alerts=(s.get('holds') or {}).get('alerts'))
    elif step == '12':
        out(step='shutdown-send')
        out(step='shutdown-reply', exit=desk.run(['shutdown'])[0])
        after('12', t)
        relaunch()
    elif step == '13a':
        pid = N.test_pid()
        assert pid != N.RECEIVER_PID and N.image_of(pid) == N.EXE
        out(step='kill', pid=pid)
        r = subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True, text=True)
        out(step='killed', exit=r.returncode)
        after('13a', t)
        # 16:54: the killed desktop leaves its catalog lease (`.headless-lock`, holding its pid); a desktop started
        # after it refuses that catalog. Remove the lease only when it names the killed process.
        lock = nl.SCR / 'desk' / 'projects-S.json.headless-lock'
        if lock.exists() and lock.read_text().strip() == str(pid):
            lock.unlink()
            out(step='stale-lease-removed', pid=pid)
        relaunch()
    elif step == '14':
        out(step='phone-release-send')
        rigx.cmd('hold_release_now', name='Heating')
        out(step='phone-release-sent')
        after('14', t)


if __name__ == '__main__':
    nl.night.night_start()
    hb = nl.Heart()
    a = sys.argv[1:]
    if a[0] == '11':
        # 16:54: steps 4 and 11 on their own stack S11 under a fresh hold, then nothing until its kept time ends
        stack(a[1] if len(a) > 1 else 'S11')
        import runpy
        runpy.run_path('d8step4.py', run_name='__main__')
        out(step='cycle-done', label=a)
        sys.exit(0)
    if a[0] == '13b':
        # 16:54: step 13's first half again (S13a's hold was marked over_unsettled and released at its end)
        stack('S13b')
        action('13a')
        out(step='cycle-done', label=a)
        sys.exit(0)
    if a[0] == '4':
        # 15:36: steps 4 and 11 again (the 15:19 Start took G3's kept time): stack S4 under a fresh hold, then step
        # 10 (a Start S10 in the last minute of S4's kept time), then nothing until S10's kept time ends (d8step4.py)
        stack('S4')
        s = rigx.state()
        kept = [x for x in d8arm.rows(s) if x['state'] == 'held' and x['kept_until_unix_ms']]
        assert kept, 'no kept hold'
        due = kept[0]['kept_until_unix_ms'] / 1000.0 - 40
        out(step='step10-wait', start_at=d8arm.hms(due), kept_until=d8arm.hms(kept[0]['kept_until_unix_ms'] / 1000.0))
        while time.time() < due:
            nl.beat('step10 wait')
            time.sleep(2)
        d8arm.start('S10')
        import runpy
        runpy.run_path('d8step4.py', run_name='__main__')
        out(step='cycle-done', label=a)
        sys.exit(0)
    if a[0] == '10':
        step = a[1]
        s = rigx.state()
        kept = [x for x in d8arm.rows(s) if x['state'] == 'held' and x['kept_until_unix_ms']]
        assert kept, 'no kept hold'
        due = kept[0]['kept_until_unix_ms'] / 1000.0 - 40
        out(step='step10-wait', start_at=d8arm.hms(due), kept_until=d8arm.hms(kept[0]['kept_until_unix_ms'] / 1000.0))
        while time.time() < due:
            nl.beat('step10 wait')
            time.sleep(2)
        d8arm.start('S10')
        action(step)
    else:
        step = a[0]
        if '--chain' not in a:
            stack('S' + step)
        action(step)
    out(step='cycle-done', label=a)
