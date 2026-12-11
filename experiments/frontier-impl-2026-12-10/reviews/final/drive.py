"""Drive the demo capture host (strehl-capture-headless --demo) for the final review's hold check.

    python -I drive.py <case> <host exe> <fixture exe> <workdir>

case: end | cancel | stop | measure. Each run: a fresh workdir, a `command` hold "Heating" whose hold and
release run the fixture against <workdir>/heating (it writes "held" / "released"); a capture (or, for
measure, a standing hold as "Measure this hold" applies it) applies it; then the hold is taken off the list
while it is applied, by the raw command `hold_enable false` and by rewriting holds.json without it; then the
capture ends / is cancelled / the host process is stopped (killed by its id) / the standing hold is released.
Prints what the mark file says after each step. The host process is always stopped by its id at the end.
"""
import json
import os
import pathlib
import secrets
import socket
import subprocess
import sys
import time
import urllib.request

case, host_exe, fixture, work = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
work.mkdir(parents=True, exist_ok=True)
state_dir = work / 'state'
state_dir.mkdir(exist_ok=True)
mark = work / 'heating'
s = socket.socket()
s.bind(('127.0.0.1', 0))
port = s.getsockname()[1]
s.close()
key = secrets.token_hex(24)
config = {
    'bind': '127.0.0.1:%d' % port, 'pairing_key': key, 'bridge': str(work / 'no-bridge.exe'),
    'journal_directory': str(work / 'journal'),
    'transfer': {'receiver': '127.0.0.1:9', 'key': 'x', 'lan': '192.168.0.0/24',
                 'ram_directory': str(work / 'ram'), 'state_directory': str(state_dir)},
}
(work / 'headless.json').write_text(json.dumps(config))
holds_file = work / 'holds.json'
entry = {'name': 'Heating', 'route': 'command', 'on': 'host',
         'hold': [fixture, 'hold', str(mark)], 'release': [fixture, 'release', str(mark)],
         'check': [fixture, 'check', str(mark)], 'timeout_s': 10, 'settle_s': 1}
holds_file.write_text(json.dumps({'holds': [entry]}))
log = open(work / 'host.log', 'w')
proc = subprocess.Popen([host_exe, '--config', str(work / 'headless.json'), '--demo'], stdout=log,
                        stderr=subprocess.STDOUT)
print('host pid', proc.pid, flush=True)


def call(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path),
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {'error': e.code, 'body': e.read().decode(errors='replace')}


def state():
    return call('/api/state')


def command(op, **fields):
    st = state()
    body = {'id': secrets.token_hex(4), 'camera_revision': st['camera_revision'],
            'plan_revision': st['plan_revision'], 'sequence_id': st['sequence_id'],
            'command': dict(op=op, **fields)}
    r = call('/api/command', body)
    if 'error' in r:
        print('  %s -> %s %s' % (op, r['error'], r['body'][:200]), flush=True)
    return r


def until(what, pred, limit=60):
    end = time.time() + limit
    while time.time() < end:
        try:
            st = state()
            if pred(st):
                return st
        except Exception:
            pass
        time.sleep(0.2)
    print('  TIMEOUT waiting for', what, flush=True)
    return None


def mark_text():
    try:
        return mark.read_text().strip()
    except FileNotFoundError:
        return '(none)'


try:
    until('host up', lambda st: 'camera_revision' in st)
    command('connect')
    until('ready', lambda st: st['phase'] == 'ready' and not st['busy'])
    if case == 'measure':
        command('hold_stand', names=['Heating'])
    else:
        for op, kw in [('focus', {'target': 60500}), ('mark', {'start': True}),
                       ('focus', {'target': 60500 + (400 if case != 'end' else 12)}), ('mark', {'start': False})]:
            command(op, **kw)
            until(op, lambda st: not st['busy'])
        command('start')
    until('held', lambda st: mark_text() == 'held', 60)
    time.sleep(1.5)
    print('applied:', mark_text(), flush=True)
    command('hold_enable', name='Heating', enabled=False)
    holds_file.write_text(json.dumps({'holds': []}))
    time.sleep(2)
    print('after disable + rewrite, mid-run:', mark_text(), flush=True)
    if case == 'end':
        until('end', lambda st: st['phase'] in ('complete', 'stopped', 'fault') and not st['busy'], 300)
    elif case == 'cancel':
        command('stop')
        until('stopped', lambda st: st['phase'] in ('complete', 'stopped', 'fault') and not st['busy'], 120)
    elif case == 'measure':
        command('hold_release_standing')
    elif case == 'stop':
        proc.kill()
        proc.wait()
        print('host killed (pid %d)' % proc.pid, flush=True)
    end = time.time() + 90
    while time.time() < end and mark_text() != 'released':
        time.sleep(0.5)
    print('%s: %s (%.0f s after)' % (case, mark_text(), 90 - (end - time.time())), flush=True)
    records = list((state_dir / 'holds').glob('*')) if (state_dir / 'holds').exists() else []
    print('records left:', [p.name for p in records], flush=True)
finally:
    if proc.poll() is None:
        proc.kill()
        proc.wait()
        print('host stopped by its id', proc.pid, flush=True)
    log.close()
