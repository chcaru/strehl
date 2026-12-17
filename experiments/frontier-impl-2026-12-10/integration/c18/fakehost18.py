"""Candidate 18, part 2 (rule 51): a copy of the review's fakehost.py with two scenarios added.
- `stripnow`: `strip` without the 8 s hold on the live view, so a traced screenshot is ready while the desktop's
  first read of the stored runs (eight stacks' records) is still under way (part 2, (iii)).
- `wide`: each of the 200 live tiles sharp at its own depth, 41,000 + 110 x tile (41,000 to 62,890; lens at
  56,000), so some tile is sharp at every lens position and the sweep runs off both ends of each window; it should
  grow by three windows (two below, one above to the lens's far end). A first form (ten bands 2,450 apart) left
  gaps at the window's ends and did not grow the sweep (dry run, 33 positions). Part 2, (ii).
Nothing else changed.

Review of lane closeup-cal: a loopback stand-in for the camera host and the receiver, so a scratch test
desktop can run its calibration sweep against a lens and live view that behave like the lane's simulation
(`capture-closeup-pass-tests.rs`), and draw a plan strip with a highlight ladder. No camera, no plugs, no holds,
no RAWs: capture requests are refused. Binds 127.0.0.1 only.

    python -I fakehost.py SCENARIO HOST_PORT HOST_KEY RECEIVER_PORT RECEIVER_KEY LOG

SCENARIO: night9 (band 56,225 to 60,149 and a patch sharp at 60,600, lens at 62,000), cut (in focus 59,500 to
64,900, past the lens's far end 63,487), pastend (the band, and a patch that only sharpens toward the far end),
strip (no sweep: the night 9 tile's plan, four-shot, 2.5 s, a two-rung ladder every second plane).
Lane closeup-cal (after the review) adds `stale`: the band alone, the lens at 59,000, and a far end recorded at
60,000 although the lens reaches 63,487; moves are kept at the recorded end from inside it, as the host's
`LensTravel::keep_inside` does, and an end the lens lands beyond is widened.
"""
import io
import json
import math
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
from PIL import Image

scenario, hport, hkey, rport, rkey, logpath = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), \
    sys.argv[5], sys.argv[6]
COLS, ROWS, TILE, CURVE = 20, 12, 32, 400.0
TRAVEL = (1509, 63487)
LOCK = threading.Lock()
LOG = open(logpath, 'a', encoding='utf-8')


def foci():
    out = []
    for t in range(COLS * ROWS):
        c, r = t % COLS, t // COLS
        if r >= ROWS - 2:
            out.append(None)
        elif scenario == 'cut':
            out.append(59500.0 + 600.0 * (c // 2))
        elif scenario == 'wide':
            out.append(41000.0 + 110.0 * t)
        elif scenario in ('night9', 'pastend') and c >= COLS - 4 and r < 4:
            out.append(60600.0 if scenario == 'night9' else 63900.0)
        else:
            out.append(56225.0 + 436.0 * (c // 2))
    return out


FOCI = foci()
_y, _x = np.mgrid[0:ROWS * TILE, 0:COLS * TILE]
SIGN = np.where((_x // 2 + _y // 2) % 2 == 0, 1.0, -1.0)
code = lambda n, d: (n << 16) | d
S = dict(position={'strip': 58197, 'stripnow': 58197, 'stale': 59000, 'wide': 56000}.get(scenario, 62000),
         generation=1, t0=time.time(),
         far=60000 if scenario == 'stale' else TRAVEL[1])


def state():
    strip = scenario in ('strip', 'stripnow')
    plan = {"start": 58197 if strip else S['position'], "end": 60220 if strip else S['position'], "step": 17,
            "settle_ms": 500, "approach": 128, "capture_timeout_s": 120}
    if strip:
        plan["highlight"] = {"shutter": code(1, 8), "every": 2, "first_plane": 1, "last_plane": 4294967295,
                             "shots": 4, "shorter": code(1, 80), "react": True}
    return {"camera_revision": 4, "plan_revision": 3, "sequence_id": 2, "phase": "ready", "connected": True,
            "busy": False, "editable": True, "message": "Review stand-in host (no camera)",
            "position": S['position'], "plan": plan, "start_set": strip, "end_set": strip,
            "planned": 120 if strip else 0, "shots_per_plane": 4, "pixel_shift_options": [1, 4, 16],
            "camera_model": "ILCE-7CR", "raw_max_bytes": 167772160,
            "exposure": {"iso": 100, "shutter": code(25, 10), "iso_options": [100],
                         "shutter_options": [code(25, 10), code(1, 8), code(1, 80)], "writable": True,
                         "mode": "M", "problem": None},
            "lens_travel": {"near": TRAVEL[0], "far": S['far'], "lens": "Review stand-in lens"},
            "capabilities": {"test_shot": True, "exposure_check": True, "exposure_tiers": True,
                             "survey_kind": True},
            "preview": {"generation": int((time.time() - S['t0']) * 8) + 1, "available": True}}


def jpeg():
    with LOCK:
        p = float(S['position'])
    amp = np.array([0.03 + (0.30 * math.exp(-(p - f) ** 2 / (2 * CURVE * CURVE)) if f is not None else 0.0)
                    for f in FOCI]).reshape(ROWS, COLS)
    a = np.kron(amp, np.ones((TILE, TILE)))
    px = np.clip(np.round((0.45 + SIGN * a) * 255), 0, 255).astype(np.uint8)
    img = Image.fromarray(px, 'L').convert('RGB')
    b = io.BytesIO()
    img.save(b, 'JPEG', quality=98, subsampling=0)
    return b.getvalue()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def auth(self, key):
        return self.headers.get('Authorization') == 'Bearer ' + key

    def send(self, code_, body, ctype='application/json'):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code_)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        port = self.server.server_address[1]
        if port == rport:
            if not self.auth(rkey):
                return self.send(401, {"error": "key"})
            if self.path == '/api/status':
                return self.send(200, {"ok": True, "compress_raw": True, "archive_format": 2,
                                       "free_bytes": 56000000000, "folder": "review stand-in"})
            return self.send(404, {"error": "not simulated"})
        if not self.auth(hkey):
            return self.send(401, {"error": "key"})
        if self.path == '/api/state':
            with LOCK:
                return self.send(200, state())
        if self.path == '/api/preview':
            # Strip scenario: no live view for the first 8 s, so an offscreen screenshot (ready once a
            # preview is drawn) waits until the desktop has read the stored runs (its first history poll).
            if scenario == 'strip' and time.time() - S['t0'] < 8:
                return self.send(503, {"error": "live view starting"})
            return self.send(200, jpeg(), 'image/jpeg')
        return self.send(404, {"error": "not simulated"})

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        body = json.loads(self.rfile.read(n) or b'{}')
        if self.server.server_address[1] == rport or not self.auth(hkey):
            return self.send(404, {"error": "not simulated"})
        cmd = body.get('command') or {}
        op = cmd.get('op')
        LOG.write(json.dumps({"t": round(time.time(), 3), "op": op, "command": cmd}) + '\n')
        LOG.flush()
        if op == 'focus':
            with LOCK:
                target = int(cmd['target'])
                # keep_inside: from inside the recorded end, a move past it stops there.
                if S['position'] < S['far'] < target:
                    target = S['far']
                S['position'] = min(max(target, TRAVEL[0]), TRAVEL[1])
                S['far'] = max(S['far'], S['position'])
                return self.send(200, {"ok": True, "state": state()})
        if op in ('capture_positions', 'start', 'test_shot', 'capture', 'survey'):
            return self.send(409, {"error": "The review stand-in host takes no RAWs"})
        with LOCK:
            return self.send(200, {"ok": True, "state": state()})


for port in (hport, rport):
    srv = ThreadingHTTPServer(('127.0.0.1', port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
print('ready', scenario, hport, rport, flush=True)
while True:
    time.sleep(3600)
