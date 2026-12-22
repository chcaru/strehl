"""Two simulated studio plugs behind a loopback HTTP proxy, for the rehearsal. Nothing real is reachable through it.

    python -I plug-fixture.py FOLDER

After ../../frontier-impl-2026-12-10/camera-safe/plug_fixture.py, with what this lane's direct calls need: GET with a
query as well as POST with a body, the plug's own off timer (`toggle_after`, seconds, scaled by FOLDER/timer-scale if
present), and both plugs off at the start. Writes its port to FOLDER/port and every request to FOLDER/plugs.jsonl.
Switching the camera's plug off removes FOLDER/wedge (a silent camera comes back only by a power cut) and leaves
FOLDER/wedge.off while it is off. A plug named in FOLDER/dead (camera or light) answers nothing. Ends when FOLDER/stop
exists.
"""
import http.server
import json
import pathlib
import sys
import threading
import time
import urllib.parse

D = pathlib.Path(sys.argv[1])
IDS = {'10.42.17.22': ('camera', 'shellyplugusg4-00000000000b'), '10.42.17.23': ('light', 'shellyplugusg4-00000000000a')}
on = {'camera': False, 'light': False}
timer = {'camera': None, 'light': None}     # (started, seconds)
lock = threading.Lock()
log = open(D / 'plugs.jsonl', 'a', buffering=1)


def switch(role, value, seconds, why):
    was = on[role]
    on[role] = value
    timer[role] = (time.time(), float(seconds)) if value and seconds else None
    if role == 'camera':
        off = D / 'wedge.off'
        if value:
            off.unlink(missing_ok=True)
        else:
            off.touch()
            (D / 'wedge').unlink(missing_ok=True)
    log.write(json.dumps({'t': time.time(), 'switch': role, 'on': value, 'was': was, 'timer': seconds, 'why': why}) + '\n')
    return was


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self):
        url = urllib.parse.urlsplit(self.path)
        ip = url.hostname or self.headers.get('Host', '').split(':')[0]
        method = url.path.rsplit('/', 1)[-1]
        n = int(self.headers.get('Content-Length') or 0)
        args = json.loads(self.rfile.read(n) or b'{}') if n else {}
        args.update({k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()})
        dead = (D / 'dead').read_text().split() if (D / 'dead').exists() else []
        if ip not in IDS or IDS[ip][0] in dead:
            self.close_connection = True
            return
        role, ident = IDS[ip]
        with lock:
            log.write(json.dumps({'t': time.time(), 'ask': method, 'plug': role, 'args': args}) + '\n')
            if method == 'Shelly.GetDeviceInfo':
                r = {'id': ident, 'model': 'S4PL-00116US', 'gen': 4}
            elif method == 'Switch.GetConfig':
                r = {'id': 0, 'auto_on': False, 'auto_off': False, 'auto_off_delay': 60.0}
            elif method == 'Switch.Set':
                r = {'was_on': switch(role, str(args.get('on')).lower() == 'true', args.get('toggle_after'), 'request')}
            else:
                r = {'id': 0, 'output': on[role], 'voltage': 120.0, 'errors': [],
                     'apower': {'camera': 3.9, 'light': 150.0}[role] if on[role] else 0.0}
                if timer[role]:
                    r.update(timer_started_at=timer[role][0], timer_duration=timer[role][1])
        data = json.dumps(r).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = answer


(D / 'wedge.off').touch()
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
(D / 'port').write_text(str(server.server_address[1]))
threading.Thread(target=server.serve_forever, daemon=True).start()
while not (D / 'stop').exists():
    time.sleep(0.2)
    scale = float((D / 'timer-scale').read_text()) if (D / 'timer-scale').exists() else 1.0
    with lock:
        for role, t in list(timer.items()):
            if t and on[role] and time.time() - t[0] >= t[1] * scale:
                switch(role, False, None, 'its own timer')
server.shutdown()
