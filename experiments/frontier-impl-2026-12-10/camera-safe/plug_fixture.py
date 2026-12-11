"""Two simulated studio plugs (the kind the host drives) behind a loopback HTTP proxy, for the demo host.

    python -I plug_fixture.py <port file> <log file> [<wedge file>]

The demo host and its watchdog are started with STREHL_TEST_PLUG_PROXY=http://127.0.0.1:<port> (read by debug
builds only), so every plug request for the made-up addresses 10.42.17.22 (camera) and 10.42.17.23 (light)
arrives here as a proxy request. Each request is logged as one JSON line: time, method, plug, body. Both plugs
start on. When the camera's plug is switched off, the wedge file (if given) is removed: a camera that has
stopped answering is reset only by cutting its power. Stops when the parent closes its standard input.
"""
import http.server
import json
import os
import sys
import threading
import time
import urllib.parse

port_file, log_file = sys.argv[1], sys.argv[2]
wedge = sys.argv[3] if len(sys.argv) > 3 else None
PLUGS = {'10.42.17.22': 'shellyplugusg4-00000000000b', '10.42.17.23': 'shellyplugusg4-00000000000a'}
NAMES = {'10.42.17.22': 'camera', '10.42.17.23': 'light'}
state = {ip: True for ip in PLUGS}
lock = threading.Lock()
log = open(log_file, 'a', buffering=1)


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        url = urllib.parse.urlsplit(self.path)
        host = url.hostname or self.headers.get('Host', '').split(':')[0]
        method = url.path.rsplit('/', 1)[-1]
        length = int(self.headers.get('Content-Length') or 0)
        body = json.loads(self.rfile.read(length) or b'{}')
        if host not in PLUGS:
            self.send_response(404)
            self.end_headers()
            return
        with lock:
            log.write(json.dumps({'t': time.time(), 'method': method, 'plug': NAMES[host], 'body': body}) + '\n')
            if method == 'Shelly.GetDeviceInfo':
                reply = {'id': PLUGS[host], 'model': 'S4PL-00116US', 'gen': 4}
            elif method == 'Switch.Set':
                was = state[host]
                state[host] = bool(body.get('on'))
                if NAMES[host] == 'camera' and not state[host] and wedge and os.path.exists(wedge):
                    os.remove(wedge)
                    log.write(json.dumps({'t': time.time(), 'note': 'camera power cut: wedge cleared'}) + '\n')
                reply = {'was_on': was}
            else:
                on = state[host]
                reply = {'id': 0, 'output': on, 'apower': (150.0 if NAMES[host] == 'light' else 3.9) if on else 0.0,
                         'voltage': 120.0, 'errors': []}
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
with open(port_file, 'w') as f:
    f.write(str(server.server_address[1]))
threading.Thread(target=server.serve_forever, daemon=True).start()
sys.stdin.read()
server.shutdown()
