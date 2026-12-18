#!/usr/bin/env python3
"""Stand-in for the camera host (review qf-review-key). Runs in WSL on 127.0.0.1 only.

Reads the pairing key from its settings file once, at start, like headless.rs. Answers
/api/state with 401 for a wrong key (the product's words) and 200 with an idle state for the
right one. Knob files in KNOBS plant failures; see the review record.
"""
import http.server
import json
import os
import signal
import sys

BASE = '/tmp/qf-review-key'
KNOBS = '/mnt/c/strehl-scratch/impl/qf-review-key/standin/knobs'


def knob(name):
    path = os.path.join(KNOBS, name)
    try:
        with open(path) as f:
            return f.read().strip() or '1'
    except OSError:
        return None


def take_count(name):
    """A counted knob: True (and one fewer left) while its count is above zero."""
    v = knob(name)
    if v is None:
        return False
    n = int(v)
    path = os.path.join(KNOBS, name)
    if n <= 1:
        os.unlink(path)
    else:
        with open(path, 'w') as f:
            f.write(str(n - 1))
    return True


cfg = json.load(open(sys.argv[1]))
KEY = knob('keep-key') or cfg['pairing_key']
if take_count('start-crash'):
    sys.exit(1)
PORT = int(str(cfg['bind']).rsplit(':', 1)[1])
COUNT = [0]
BUSY = [False]


def state():
    s = {'camera_revision': 7, 'plan_revision': 2, 'sequence_id': 0, 'phase': 'disconnected',
         'connected': False, 'busy': False, 'message': 'stand-in',
         'power': {'light': {'on': False}, 'camera': {'on': False}, 'warmup_seconds': 5},
         'holds': {'active': [], 'applying': False}, 'schedule': {'job': None},
         'storage': {'pending_frames': 0}}
    extra = knob('state.json')
    if extra and extra != '1':
        s.update(json.loads(extra))
    if knob('power-unknown'):
        s['power'] = {'light': {'error': 'Waiting for outlet status'},
                      'camera': {'error': 'Waiting for outlet status'}}
    after = knob('busy-after')
    if after is not None and COUNT[0] >= int(after):
        os.unlink(os.path.join(KNOBS, 'busy-after'))
        BUSY[0] = True
    if BUSY[0]:
        s.update(busy=True, phase='capturing')
    return s


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header('content-type', 'application/json')
        self.send_header('content-length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.path.startswith('/api/'):
            return self.reply(404, {})
        if self.headers.get('Authorization') != 'Bearer ' + KEY:
            return self.reply(401, {'error': 'Pair using the link shown in Strehl Capture'})
        if self.path == '/api/state':
            unless = knob('fail-localhost-unless')
            if (self.headers.get('Host') or '').startswith('localhost') and unless \
                    and unless != KEY:
                return self.reply(500, {'error': 'planted'})
            s = state()
            COUNT[0] += 1
            return self.reply(200, s)
        return self.reply(404, {})


signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))
server = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
with open(BASE + '/run/host.pid', 'w') as f:
    f.write(str(os.getpid()))
server.serve_forever()
