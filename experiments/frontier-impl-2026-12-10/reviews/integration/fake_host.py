"""A stand-in camera host for the settings-path check: serves a fixed ready state (the desktop's own plan
fixture, the light on) on 127.0.0.1:<port>, answers commands with 200 and nothing else.

    python -I fake_host.py <port> <key>
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port, key = int(sys.argv[1]), sys.argv[2]
STATE = {
    "camera_revision": 4, "plan_revision": 3, "sequence_id": 2, "phase": "ready", "connected": True,
    "busy": False, "editable": True, "message": "Connected", "demo": False, "camera_model": "ILCE-7CR",
    "usb_speed_mbps": 5000, "position": 37556,
    "plan": {"start": 37100, "end": 37764, "step": 7, "settle_ms": 500, "approach": 128, "capture_timeout_s": 120},
    "start_set": True, "end_set": True, "planned": 96, "initial_seconds": 540.0, "shots_per_plane": 4,
    "pixel_shift_options": [1, 4], "raw_max_bytes": 130000000,
    "storage": {"mode": "host-pc", "free_bytes": 371000000000},
    "power": {"light": {"on": True, "watts": 41.0, "on_for_s": 300},
              "camera": {"on": True, "watts": 2.1, "on_for_s": 240, "on_for_known": True}, "available": True,
              "can_start_camera": False, "can_stop_camera": True, "can_manage": True, "manage_stack": True,
              "warmup_seconds": 5},
    "exposure": {"iso": 100, "shutter": 65544, "f_number": 560, "f_number_options": [560, 800, 1100, 2200],
                 "iso_options": [100, 200, 400, 800], "shutter_options": [65544, 65596], "writable": True,
                 "mode": "M", "problem": None},
    "capabilities": {"test_shot": True, "exposure_check": True, "max_retakes": True, "queue_retakes": True,
                     "new_plan": True, "aperture": True, "run_request": True},
    "capture_requests": [],
    "retakes": {"max": 2, "limit": 5, "accepted": False, "queued": [], "run": None, "followup": None},
    "error_correction": False, "schedule": {"job": None, "error": None}, "pending_control": 0,
    "completed": 0, "total": 0,
}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, value):
        body = json.dumps(value).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorised(self):
        return self.headers.get('Authorization') == 'Bearer ' + key

    def do_GET(self):
        if not self.authorised():
            return self.reply(401, {"error": "unauthorised"})
        if self.path.startswith('/api/state'):
            return self.reply(200, STATE)
        return self.reply(404, {"error": "not here"})

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        self.rfile.read(n)
        if not self.authorised():
            return self.reply(401, {"error": "unauthorised"})
        return self.reply(200, {"ok": True})


ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
