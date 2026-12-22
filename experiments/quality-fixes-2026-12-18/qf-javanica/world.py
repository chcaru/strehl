"""The rehearsal's world: the repository's stand-in host (`strehl-capture-headless --demo`), simulated plugs and a hold
that needs no hardware. Loopback only; no camera, no thermostat, nothing of the owner's.

    python world.py up DIR [SETTLE_S]      start it; writes DIR/world.json, which jav.py and deadman.py read
    python world.py wedge DIR              the camera stops answering
    python world.py killhost DIR           the host dies
    python world.py down DIR               stop what `up` started, by pid
"""
import json
import os
import pathlib
import secrets
import socket
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
BIN = REPO / 'target' / 'debug'
FLAGS = 0x00000008 | 0x00000200     # detached, own process group


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait(p):
    for _ in range(200):
        if p.exists() and p.read_text():
            return p.read_text()
        time.sleep(0.05)
    raise SystemExit('no ' + str(p))


def up(d, settle):
    d.mkdir(parents=True)
    set_ = d / 'settings'
    for x in (set_, d / 'state', d / 'recv'):
        x.mkdir()
    fix = subprocess.Popen([sys.executable, '-I', str(HERE / 'plug-fixture.py'), str(d)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=open(d / 'fixture.err', 'w'), creationflags=FLAGS)
    proxy = 'http://127.0.0.1:' + wait(d / 'port')
    port, key = free_port(), secrets.token_hex(24)
    plugs = {'light': {'id': 'shellyplugusg4-00000000000a', 'ip': '10.42.17.23'},
             'camera': {'id': 'shellyplugusg4-00000000000b', 'ip': '10.42.17.22'}}
    (d / 'headless.json').write_text(json.dumps({
        'bind': '127.0.0.1:%d' % port, 'pairing_key': key, 'bridge': str(d / 'none.exe'),
        'journal_directory': str(d / 'journal'), 'holds': str(d / 'host-holds.json'),
        'power': {**plugs, 'warmup_seconds': 2},
        'transfer': {'receiver': '127.0.0.1:9', 'key': 'x', 'lan': '10.42.17.0/24', 'ram_directory': str(d / 'ram'),
                     'state_directory': str(d / 'state')}}))
    (d / 'host-holds.json').write_text(json.dumps({'watchdog': 'helper', 'holds': [
        {'name': 'Heating', 'route': 'command', 'on': 'desktop', 'on_fail': 'stop', 'settle_s': settle,
         'max_minutes': 90}]}))
    fx, st = str(BIN / 'examples' / 'hold-fixture.exe'), str(d / 'thermostat')
    argv = [fx, None, st]
    (set_ / 'holds.json').write_text(json.dumps({'holds': [
        {'name': 'Heating', 'hold': [fx, 'hold', st], 'release': [fx, 'release', st], 'check': [fx, 'check', st],
         'timeout_s': 10}]}))
    rkey = secrets.token_hex(24)
    (d / 'recv' / 'receiver.json').write_text(json.dumps({
        'bind': '127.0.0.1:%d' % free_port(), 'lan': '10.42.17.0/24', 'key': rkey, 'folder': str(d / 'frames')}))
    (set_ / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:%d' % port, 'pairing_key': key, 'lan': '10.42.17.0/24',
        'receiver_config': str(d / 'recv' / 'receiver.json')}))
    env = dict(os.environ, STREHL_TEST_PLUG_PROXY=proxy, STREHL_TEST_CAMERA_WEDGE=str(d / 'wedge'),
               STREHL_TEST_CAPTURE_MS='800')
    host = subprocess.Popen([str(BIN / 'strehl-capture-headless.exe'), '--config', str(d / 'headless.json'), '--demo'],
                            stdin=subprocess.DEVNULL, stdout=open(d / 'host.log', 'w'), stderr=subprocess.STDOUT, env=env,
                            creationflags=FLAGS)
    (d / 'world.json').write_text(json.dumps({
        'proxy': proxy, 'plugs': plugs, 'hold_argv': argv, 'thermostat': st, 'settings': str(set_ / 'capture.json'),
        'fixture_pid': fix.pid, 'host_pid': host.pid}, indent=1))
    time.sleep(1)
    print('fixture', fix.pid, 'host', host.pid, 'alive', fix.poll() is None and host.poll() is None)


def kill(pid):
    print(subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True, text=True).stdout.strip())


if __name__ == '__main__':
    op, d = sys.argv[1], pathlib.Path(sys.argv[2])
    if op == 'up':
        up(d, int(sys.argv[3]) if len(sys.argv) > 3 else 20)
    elif op == 'wedge':
        (d / 'wedge').write_text('planted')
    elif op in ('killhost', 'down'):
        kill(json.loads((d / 'world.json').read_text())['host_pid'])
        if op == 'down':
            time.sleep(15)      # the host's own watchdog cuts its plugs first
            (d / 'stop').touch()
