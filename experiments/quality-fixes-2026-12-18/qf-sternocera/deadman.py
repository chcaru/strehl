"""The last line of defence of the jewel beetle's rig night. It imports nothing of this lane's driver.

    python deadman.py watch STALE_S YYYY-mm-ddTHH:MM      fires on an old heartbeat or at the deadline
    python deadman.py now                                 the end state at once

The end state, repeated until it reads true: both plugs switched off by their own local calls (checked by device id)
and read off at 0 W; the test desktop closed, by its pid; the heating given back by the installed hold program's own
`release`, until that exits 0 and `check` reads released (1). Then everything is read once more after 40 s.

While it watches it also keeps each lit plug's own off timer rolling: set to ROLL_S (45 min), set again every ROLL_EVERY_S
(10 min), each time read back. If this PC dies, the plugs go off by themselves within 45 minutes. It never sets a timer on
a plug that is off. The session puts `plugs-busy` in JAV_BASE while the host itself asks the plugs (a run's start and end;
honoured until half a timer has run at the most), and `no-roll` before it switches the plugs off for good.

Env: JAV_BASE (this session's scratch; heartbeat, desk/session.json, deadman.log are in it). JAV_WORLD: the rehearsal's
world.json; without it, the rig. The plugs' ids and addresses are read as text from the record of 2026-11-18 at run time
and never printed. No key, no credential and no closed file is opened.
"""
import ast
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

BASE = pathlib.Path(os.environ['JAV_BASE'])
WORLD = json.loads(pathlib.Path(os.environ['JAV_WORLD']).read_text()) if os.environ.get('JAV_WORLD') else None
OWNER = pathlib.Path(os.environ.get('JAV_OWNER') or os.environ['LOCALAPPDATA'])
HOLDPROG = OWNER / 'Strehl' / 'hold-programs' / 'heating-hold.py'
BENCH = pathlib.Path('C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18/bench.py')
HEART, LOG = BASE / 'heartbeat', BASE / 'deadman.log'
ROLL_S = float(os.environ.get('JAV_ROLL_S', 2700))
ROLL_EVERY_S = float(os.environ.get('JAV_ROLL_EVERY_S', 600))


def roles():
    if WORLD:
        return WORLD['plugs']
    line = re.search(r"^roles=(\{.*\})\s*$", BENCH.read_text(encoding='utf-8'), re.M).group(1)
    return {k: v for k, v in ast.literal_eval(line).items() if k in ('camera', 'light')}


def plug_raw(role, method, params='', timeout=6):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http': WORLD['proxy']} if WORLD else {}))
    with opener.open('http://%s/rpc/%s%s' % (roles()[role]['ip'], method, params), timeout=timeout) as r:
        return json.load(r)


def plug(role, op='read', toggle_after=None):
    """op: read, off, or timer (switch on a plug that is ON again, with its own off timer in seconds)."""
    if plug_raw(role, 'Shelly.GetDeviceInfo').get('id') != roles()[role]['id']:
        raise RuntimeError('the %s plug answered with another device id: not switched' % role)
    if op == 'off':
        plug_raw(role, 'Switch.Set', '?id=0&on=false')
        time.sleep(1.5)
    elif op == 'timer':
        if not plug_raw(role, 'Switch.GetStatus', '?id=0').get('output'):
            raise RuntimeError('the %s plug is off: no timer set, nothing switched on' % role)
        plug_raw(role, 'Switch.Set', '?id=0&on=true&toggle_after=%d' % int(toggle_after))
        time.sleep(1.5)
    st = plug_raw(role, 'Switch.GetStatus', '?id=0')
    return {'output': st.get('output'), 'watts': st.get('apower'), 'timer_started_at': st.get('timer_started_at'),
            'timer_duration': st.get('timer_duration')}


def plug_settings(role):
    """The plug's saved switch settings (its own auto-off among them), to show that a timer is not one of them."""
    return plug_raw(role, 'Switch.GetConfig', '?id=0')


def roll(role):
    """One plug's timer set again, if it is on. Returns the words for the log, or None when there is nothing to do."""
    if (BASE / 'no-roll').exists():
        return None
    p = plug(role)
    if not p['output']:
        return None
    left = p['timer_started_at'] + p['timer_duration'] - time.time() if p['timer_duration'] else None
    q = plug(role, 'timer', ROLL_S)
    return 'timer %s: left before %s s, now %s s, watts %s then %s' % (
        role, None if left is None else round(left), q['timer_duration'], p['watts'], q['watts'])


def hold_program(op):
    """release or check, as the product runs it with no token. The exit code only."""
    if op not in ('release', 'check'):
        raise ValueError(op)
    if WORLD:
        argv = [a if a is not None else op for a in WORLD['hold_argv']] + ['']
    else:
        argv = [sys.executable, '-I', '-B', str(HOLDPROG), op, '']
    return subprocess.run(argv, env=dict(os.environ, STREHL_HOLD_TOKEN=''), capture_output=True, text=True,
                          timeout=150).returncode


def say(*a):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(str(x) for x in a)
    with LOG.open('a', encoding='utf-8') as f:
        f.write(line + '\n')
    print(line, flush=True)


def tried(name, fn):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001 - every step is tried again by its loop
        say('  not done:', name, type(e).__name__, str(e)[:120])
        return None


def off(role):
    p = tried(role + ' plug read', lambda: plug(role))
    if p and not p['output'] and (p['watts'] or 0) < 0.5:
        return True
    p = tried(role + ' plug off', lambda: plug(role, 'off'))
    return bool(p and not p['output'] and (p['watts'] or 0) < 0.5)


def close_desktop():
    try:
        pid = json.loads((BASE / 'desk' / 'session.json').read_text())['pid']
    except (OSError, ValueError, KeyError):
        return True
    q = ['tasklist', '/FI', 'PID eq %d' % pid, '/FI', 'IMAGENAME eq Strehl.exe', '/NH']
    if str(pid) not in subprocess.run(q, capture_output=True, text=True).stdout:
        return True
    subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
    time.sleep(2)
    return str(pid) not in subprocess.run(q, capture_output=True, text=True).stdout


def released():
    return tried('check', lambda: hold_program('check')) == 1 or \
        (tried('release', lambda: hold_program('release')) == 0 and tried('check', lambda: hold_program('check')) == 1)


def end_state(rounds=90):
    say('end state begins')
    for i in range(rounds):
        r = {'camera off': off('camera'), 'lamp off': off('light'), 'desktop closed': close_desktop(),
             'heating released': released()}
        say(json.dumps(r))
        if all(r.values()):
            time.sleep(40)
            again = {'camera off': off('camera'), 'lamp off': off('light'), 'heating released': released()}
            say('read again:', json.dumps(again))
            if all(again.values()):
                say('END STATE TRUE')
                return True
        time.sleep(10)
    say('END STATE NOT REACHED')
    return False


def watch(stale, due):
    (BASE / 'deadman.pid').write_text(str(os.getpid()))
    say('armed: pid', os.getpid(), 'heartbeat limit', stale, 's, deadline', time.strftime('%Y-%m-%d %H:%M', time.localtime(due)))
    unread, last = 0, {'camera': 0.0, 'light': 0.0}
    while True:
        try:
            age, unread = time.time() - HEART.stat().st_mtime, 0
        except OSError:
            unread += 1
            age = float('inf') if unread > 3 else 0
        if (BASE / 'disarm').exists():
            say('disarmed by the session')
            return
        if age > stale or time.time() >= due:
            say('FIRING:', 'heartbeat %.0f s old' % age if age > stale else 'deadline')
            end_state()
            return
        for role in last:
            since = time.time() - last[role]
            if since > ROLL_S / 2 or (since > ROLL_EVERY_S and not (BASE / 'plugs-busy').exists()):
                words = tried('timer ' + role, lambda: roll(role))
                if words:
                    say(words)
                    last[role] = time.time()
                else:
                    last[role] = time.time() - ROLL_S / 2 + 20       # off, or not answering: looked at again in 20 s
        time.sleep(3)


if __name__ == '__main__':
    if sys.argv[1] == 'now':
        sys.exit(0 if end_state() else 1)
    watch(float(sys.argv[2]), time.mktime(time.strptime(sys.argv[3], '%Y-%m-%dT%H:%M')))
