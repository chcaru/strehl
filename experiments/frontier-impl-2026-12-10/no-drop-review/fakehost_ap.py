"""Review of lane no-drop: the closeup-cal review stand-in host with an aperture the desktop sets first (no lens name, so the owner's preferred f/8 applies; f/5.6 at start), as on the owner's rig. From closeup-cal-review/fakehost.py: a loopback stand-in for the camera host and the receiver, so a scratch test
desktop can run its calibration sweep against a lens and live view that behave like the lane's simulation
(`capture-closeup-pass-tests.rs`), and draw a plan strip with a highlight ladder. No camera, no plugs, no holds,
no RAWs: capture requests are refused. Binds 127.0.0.1 only.

    python -I fakehost.py SCENARIO HOST_PORT HOST_KEY RECEIVER_PORT RECEIVER_KEY LOG

SCENARIO: night9 (band 56,225 to 60,149 and a patch sharp at 60,600, lens at 62,000), cut (in focus 59,500 to
64,900, past the lens's far end 63,487), pastend (the band, and a patch that only sharpens toward the far end),
strip (no sweep: the night 9 tile's plan, four-shot, 2.5 s, a two-rung ladder every second plane).
Lane closeup-cal (after the review) adds `stale`: the band alone, the lens at 59,000, and a far end recorded at
60,000 although the lens reaches 63,487; moves are kept at the recorded end from inside it, as the host's
`LensTravel::keep_inside` does, and an end the lens lands beyond is widened. After rig day 10 it adds the marked
plans `accept`, `owner` and `blockb` (see PLANS), the host's admission figures when FAKE_FRAME_BYTES is set,
`FAKE_RECEIVER_DOWN=1` (the receiver's status refused), and a log line for every state read.
"""
import io
import json
import math
import os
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
        elif scenario in ('night9', 'pastend') and c >= COLS - 4 and r < 4:
            out.append(60600.0 if scenario == 'night9' else 63900.0)
        else:
            out.append(56225.0 + 436.0 * (c // 2))
    return out


FOCI = foci()
_y, _x = np.mgrid[0:ROWS * TILE, 0:COLS * TILE]
SIGN = np.where((_x // 2 + _y // 2) % 2 == 0, 1.0, -1.0)
code = lambda n, d: (n << 16) | d
S = dict(position={'strip': 58197, 'stale': 59000}.get(scenario, 62000), generation=1, t0=time.time(),
         far=60000 if scenario == 'stale' else TRAVEL[1], f=560)


# Lane closeup-cal (after rig day 10): marked plans for the size figure (start, end, step, base shutter, the
# ladder's two rungs, every second plane). `strip`: night 9's tile; `accept`: rig day 10's Accept; `owner`: the
# owner's 1x plan; `blockb`: rig day 10's block B short stack.
PLANS = {
    'strip': (58197, 60220, 17, code(25, 10), code(1, 8), code(1, 80)),
    'accept': (56169, 62109, 17, 5242890, 851978, code(1, 8)),
    'owner': (23850, 25206, 8, code(1, 1), code(1, 20), code(1, 200)),
    'blockb': (59404, 59523, 17, code(25, 10), code(1, 8), code(1, 80)),
}
LIMIT = 167772160
# The host's admission figures as `capacity::frame_bound_for` and `required_in_flight` make them: the bound a
# RAW, from the owner's receiver history at ISO 100 (1.15 x its largest), given by the driver.
FRAME = int(os.environ.get('FAKE_FRAME_BYTES') or 0) or None


def planned():
    start, end, step = PLANS[scenario][:3]
    planes = (end - start) // step + 1 + (1 if (end - start) % step else 0)
    frames = planes * 4 + ((planes + 1) // 2) * 2 * 4
    return planes, frames


def state():
    marked = scenario in PLANS
    plan = {"start": S['position'], "end": S['position'], "step": 17,
            "settle_ms": 500, "approach": 128, "capture_timeout_s": 120}
    base = code(25, 10)
    if marked:
        start, end, step, base, r1, r2 = PLANS[scenario]
        plan.update(start=start, end=end, step=step)
        plan["highlight"] = {"shutter": r1, "every": 2, "first_plane": 1, "last_plane": 4294967295,
                             "shots": 4, "shorter": r2, "react": True}
    extra = {}
    if marked and FRAME:
        planes, frames = planned()
        required = 4 * (LIMIT + 65536) + (frames - 4) * (FRAME + 65536) + 512 * 1024 * 1024
        extra = {"storage_frame_bytes": FRAME, "storage_frame_basis": "iso_history",
                 "storage_required_bytes": required}
    return {"camera_revision": 4, "plan_revision": 3, "sequence_id": 2, "phase": "ready", "connected": True,
            "busy": False, "editable": True, "message": "Review stand-in host (no camera)",
            "position": S['position'], "plan": plan, "start_set": marked, "end_set": marked,
            "planned": planned()[0] if marked else 0, "shots_per_plane": 4, "pixel_shift_options": [1, 4, 16],
            "camera_model": "ILCE-7CR", "raw_max_bytes": LIMIT, **extra,
            "exposure": {"iso": 100, "shutter": base, "iso_options": [100],
                         "shutter_options": [base, code(1, 8), code(1, 80)], "writable": True,
                         "mode": "M", "problem": None, "f_number": S['f'], "f_number_options": [560, 800, 1100]},
            "lens_travel": {"near": TRAVEL[0], "far": S['far']},
            "capabilities": {"aperture": True, "test_shot": True, "exposure_check": True, "exposure_tiers": True,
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
                # Lane closeup-cal: the real receiver answers 503 when its folder is missing or its free
                # space cannot be read (`receiver.rs` `status`).
                if os.environ.get('FAKE_RECEIVER_DOWN') == '1':
                    return self.send(503, {"error": "Capture folder is missing"})
                return self.send(200, {"ok": True, "compress_raw": True, "archive_format": 2,
                                       "free_bytes": 56000000000, "folder": "review stand-in"})
            return self.send(404, {"error": "not simulated"})
        if not self.auth(hkey):
            return self.send(401, {"error": "key"})
        if self.path == '/api/state':
            # Lane closeup-cal (question 1): each state read's time, for the gaps in the desktop's polling.
            LOG.write(json.dumps({"t": round(time.time(), 3), "op": "state"}) + '\n')
            LOG.flush()
            with LOCK:
                return self.send(200, state())
        if self.path == '/api/preview':
            # Marked plans: no live view for the first 8 s, so an offscreen screenshot (ready once a
            # preview is drawn) waits until the desktop has read the stored runs (its first history poll).
            if scenario in PLANS and time.time() - S['t0'] < 8:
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
        if op == 'aperture':
            with LOCK:
                S['f'] = int(cmd['f_number'])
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
