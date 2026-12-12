"""Lane frame-blur, round 4: the stillness recorder tested without a camera.

  python r4_recorder_test.py <codec exe> <one RAW archive> <scratch folder>

1. Synthetic live view from a real RAW: the frame's full-resolution green (red and blue sites filled), a 1024 x 683
   window shown as at the A7CR's 9.3x magnifier (one live pixel about one RAW pixel), moved by a known path with
   sub-pixel Fourier shifts, plus noise, a brightness flicker of +-5 % and JPEG compression (quality 85), 15 frames a
   second for 20 s. Paths: still; a vibration along 93 degrees (9 Hz, amplitude wandering, rms 1.0 RAW px); the same
   at rms 0.3 px; a drift of 1 px a minute with a 0.05 px jitter. Each is written as `still-<t>.jpg` + `still.json`
   and read back by the recorder's `frames` mode; planted and read are printed side by side.
2. The live path end to end against a loopback mock of the host's API (`/api/state`, `/api/command` with `magnify`,
   `/api/preview` with its generation header), serving the 1.0 px vibration: the recorder must set the magnifier,
   record, and put it back.
"""
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'reviews' / 'restore-gear'))
import frames  # noqa: E402
import stillness_recorder as sr  # noqa: E402

codec, arw_path, scratch = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
scratch.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=str(scratch)) as td:
    subprocess.run([codec, 'restore', arw_path, '--output-dir', td], check=True, capture_output=True)
    arw = next(pathlib.Path(td).glob('*.ARW'))
    g = frames.green_plane(arw, full=True)
    arw.unlink()
H, W = 683, 1024
cy, cx = g.shape[0] // 2, g.shape[1] // 2
base = g[cy - 400:cy + 400, cx - 600:cx + 600]
base = base / np.percentile(base, 99.5)
FY = np.fft.fftfreq(base.shape[0])[:, None]
FX = np.fft.fftfreq(base.shape[1])[None, :]
B = np.fft.fft2(base)
FPS, SECONDS = 15.0, 20.0
t = np.arange(0, SECONDS, 1 / FPS)
rng = np.random.default_rng(5)


def path(kind):
    if kind == 'still':
        return np.zeros((len(t), 2))
    if kind.startswith('vib'):
        rms = 1.0 if kind == 'vib1' else 0.3
        env = 1 + 0.5 * np.sin(2 * np.pi * t / 7.0)
        s = env * np.sin(2 * np.pi * 9.0 * t + rng.uniform(0, 6.28))
        s *= rms / np.sqrt(np.mean(s ** 2))
        a = np.radians(93.0)
        return np.stack([s * np.cos(a), s * np.sin(a)], 1)
    if kind == 'drift':
        return np.stack([t / 60.0, 0 * t], 1) + rng.normal(0, 0.05, (len(t), 2))


def render(p):
    out = []
    for (dx, dy) in p:
        sh = np.fft.ifft2(B * np.exp(-2j * np.pi * (FX * dx + FY * dy))).real
        f = sh[400 - H // 2:400 - H // 2 + H, 600 - W // 2:600 - W // 2 + W]
        f = f * (1 + rng.uniform(-0.05, 0.05)) + rng.normal(0, 0.01, f.shape)
        img = Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).convert('RGB')
        b = io.BytesIO()
        img.save(b, 'JPEG', quality=85)
        out.append(b.getvalue())
    return out


results = {}
for kind in ('still', 'vib1', 'vib03', 'drift'):
    p = path(kind)
    jp = render(p)
    folder = scratch / kind
    folder.mkdir(exist_ok=True)
    (folder / 'still.json').write_text(json.dumps({'ratio': 93}))
    for tt, j in zip(t, jp):
        (folder / ('still-%.3f.jpg' % tt)).write_bytes(j)
    times, fr, ratio = sr.from_folder(folder)
    k = 9504 / fr[0].shape[1] / (ratio / 10)
    res = sr.analyse(times, fr, k)
    r = p - p.mean(0)
    pc = np.linalg.eigh(np.cov(r.T)) if kind != 'still' else None
    planted = 'rms %.2f along %s' % (float(np.sqrt(np.mean(np.sum(r ** 2, 1)))),
                                    '-' if pc is None else '%.0f deg' % (np.degrees(np.arctan2(pc[1][1, 1], pc[1][0, 1])) % 180))
    print('%-6s planted %-22s | read: %s' % (kind, planted, sr.sentence(res)), flush=True)
    results[kind] = {k2: v for k2, v in res.items() if k2 != 'spectrum'} | {'peak_hz': res['spectrum']['peak_hz']}

# 2. the live path against a mock of the host's API
jp = render(path('vib1'))
state = {'camera_revision': 1, 'plan_revision': 1, 'sequence_id': 1, 'busy': False, 'editable': True,
         'magnifier_ratios': [10, 59, 93], 'magnifier_current': 10, 'preview': {'generation': 0, 'fresh': True}}
log = []
t_start = time.time()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _ok(self, body, ctype='application/json', extra=None):
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        for k2, v in (extra or {}).items():
            self.send_header(k2, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Authorization') != 'Bearer test-key':
            self.send_response(401)
            self.end_headers()
            return
        gen = int((time.time() - t_start) * FPS)
        state['preview']['generation'] = gen
        if self.path == '/api/state':
            self._ok(json.dumps(state).encode())
        elif self.path == '/api/preview':
            self._ok(jp[gen % len(jp)], 'image/jpeg', {'x-preview-generation': str(gen)})

    def do_POST(self):
        n = int(self.headers['Content-Length'])
        body = json.loads(self.rfile.read(n))
        c = body['command']
        log.append(c)
        if c['op'] == 'magnify':
            state['magnifier_current'] = c['ratio']
        self._ok(b'{"accepted": true}')


srv = ThreadingHTTPServer(('127.0.0.1', 18787), Handler)
th = threading.Thread(target=srv.serve_forever, daemon=True)
th.start()
keyf = scratch / 'key.txt'
keyf.write_text('test-key')
out = subprocess.run([sys.executable, str(HERE.parent / 'stillness_recorder.py'), 'live', '--url',
                      'http://127.0.0.1:18787', '--key-file', str(keyf), '--seconds', '10', '--save',
                      str(scratch / 'live-saved'), '--out', str(scratch / 'live.json')],
                     capture_output=True, text=True)
srv.shutdown()
print('live path: exit %d; %s %s' % (out.returncode, out.stdout.strip(), out.stderr.strip()[-300:]))
print('commands the recorder sent:', log)
print('magnifier at the end:', state['magnifier_current'], '(was 10)')
results['live_commands'] = log
(scratch / 'test-results.json').write_text(json.dumps(results, indent=1))
