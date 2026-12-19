"""Lane qf-apcompare: a loopback stand-in for the camera host and the receiver that takes a calibration pass through
its aperture comparison on real RAWs, so a scratch test desktop shows the comparison's lines. Built from lane
qf-survey's `qfhost.py`. No camera, no plugs, no holds. Binds 127.0.0.1 only. Every source is read only and copied.

    python -I aphost.py HOST_PORT HOST_KEY RECEIVER_PORT RECEIVER_KEY LOG RUNS REGISTRY PAIR_SOURCE SURVEY_SOURCE DENSE

- The lens is the owner's lens by name, the camera offers f/5.6 to f/45 and starts at f/8 (`aperture` sets it).
- The live view: every tile of the band peaks within 90 units of 60,142 (rig day 12 pass 1's busiest position),
  so the sweep's busiest position lands near it.
- `capture_positions` of two positions (the test pair): night 11's pair at 60,967 (as `qfhost.py`).
- Any other at f/8 (the survey): SURVEY_SOURCE (rig day 12 pass 1's survey) whole, its journal, receipts and RAWs,
  under a manifest of the positions asked; the reader reads the frames' own positions from the journal.
- At another aperture (an arm): for each position asked, the frame of DENSE's round-1 run at that aperture
  nearest to it (rig day 12's aperture series, 15 units apart), each frame once, with its journal lines.
"""
import io
import json
import math
import os
import pathlib
import shutil
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
from PIL import Image

hport, hkey, rport, rkey, logpath, runs, registry, pair_src = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), \
    sys.argv[4], sys.argv[5], pathlib.Path(sys.argv[6]), pathlib.Path(sys.argv[7]), pathlib.Path(sys.argv[8])
survey_src, dense = pathlib.Path(sys.argv[9]), pathlib.Path(sys.argv[10])
DENSE_ALL = {(r['round'], r['f_set']): dense / r['folder'] for r in json.loads((dense / 'manifest.json').read_text())['runs']}
DENSE_RUNS = {f: v for (rd, f), v in DENSE_ALL.items() if rd == 1}
# Review qf-review-apcompare: AP_ARM_MAP "560=2:800" serves the f/5.6 arm from round 2's f/8 run (a null).
for item in filter(None, (os.environ.get('AP_ARM_MAP') or '').split(',')):
    k, v = item.split('=')
    rd, f = v.split(':')
    DENSE_RUNS[int(k)] = DENSE_ALL[(int(rd), int(f))]
LENS = 'FE 100mm F2.8 Macro GM OSS + 2X Teleconverter'
F_OPTIONS = [560, 630, 710, 800, 900, 1000, 1100, 1300, 1400, 1600, 1800, 2000, 2200, 2500, 2900, 3200, 3600, 4000,
             4500]
COLS, ROWS, TILE = 20, 12, 32
CURVE = float(os.environ.get('FAKE_CURVE') or 530.0)
RAW_S = float(os.environ.get('FAKE_RAW_S') or 1.0)
STALL_AT = int(os.environ.get('FAKE_STALL_AT') or 0) or None
SILENT_AT = int(os.environ.get('FAKE_SILENT_AT') or 0) or None
TRAVEL = (1509, 63487)
LOCK = threading.Lock()
LOG = open(logpath, 'a', encoding='utf-8')
PAIR_FOCUS = 60967


def foci():
    out = []
    for t in range(COLS * ROWS):
        c, r = t % COLS, t // COLS
        if r >= ROWS - 2:
            out.append(None)
        elif c >= COLS - 4 and r < 4:
            out.append(60600.0)
        else:
            out.append(60142.0 + 20.0 * (c % 10) - 90.0)
    return out


FOCI = foci()
_y, _x = np.mgrid[0:ROWS * TILE, 0:COLS * TILE]
SIGN = np.where((_x // 2 + _y // 2) % 2 == 0, 1.0, -1.0)
code = lambda n, d: (n << 16) | d
LONG, SHORT = code(13, 10), code(1, 25)
S = dict(position=62000, t0=time.time(), seq=2, phase='ready', busy=False, completed=0, total=0, requests=[],
         run=None, positions=[], started=None, receipt=None, stopped=False, f=800, copying=False)


def log(**kv):
    LOG.write(json.dumps(dict(t=round(time.time(), 3), **kv)) + '\n')
    LOG.flush()


def tick():
    """Advances a running survey: one RAW every RAW_S seconds, held at STALL_AT."""
    if S['phase'] != 'capturing' or S['started'] is None or S['copying']:
        return
    n = min(max(int((time.time() - S['started']) / RAW_S), 0), S['total'])
    if STALL_AT:
        n = min(n, STALL_AT)
    if n != S['completed']:
        S['completed'] = n
        if n < len(S['positions']):
            S['position'] = S['positions'][n]
    if S['completed'] >= S['total']:
        S['phase'], S['busy'] = 'complete', False
        S['requests'][-1]['ended'] = 'complete'
        (S['run'] / 'result.json').write_text(json.dumps({"outcome": "complete"}))


def silent():
    return SILENT_AT is not None and S['phase'] == 'capturing' and S['completed'] >= SILENT_AT


def state():
    tick()
    plan = {"start": 56169, "end": 62109, "step": 17, "settle_ms": 500, "approach": 128, "capture_timeout_s": 120}
    capturing = S['phase'] == 'capturing'
    return {"camera_revision": 4, "plan_revision": 3, "sequence_id": S['seq'], "phase": S['phase'],
            "connected": True, "busy": S['busy'], "editable": not capturing,
            "message": "Lane qf-apcompare stand-in host (no camera)", "position": S['position'], "plan": plan,
            "start_set": True, "end_set": True, "planned": 351, "shots_per_plane": S.get('shots', 4),
            "pixel_shift_options": [1, 4, 16], "camera_model": "ILCE-7CR", "raw_max_bytes": 167772160,
            "completed": S['completed'], "total": S['total'],
            "storage": {"receipt": {"path": S['receipt']}} if S['receipt'] else {},
            "exposure": {"iso": 100, "shutter": LONG, "iso_options": [100], "f_number": S['f'],
                         "f_number_options": F_OPTIONS,
                         "shutter_options": [code(1, 250), code(1, 125), code(1, 60), code(1, 25), code(1, 8),
                                             code(4, 10), code(1, 1), LONG, code(25, 10), code(5, 1),
                                             code(8, 1)],
                         "writable": True, "mode": "M", "problem": None},
            "lens_travel": {"near": TRAVEL[0], "far": TRAVEL[1], "lens": LENS},
            "capabilities": {"test_shot": True, "exposure_check": True, "exposure_tiers": True,
                             "survey_kind": True, "run_request": True, "aperture": True},
            "capture_requests": S['requests'][-16:],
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


def new_run(positions, kind):
    name = 'stack-%d-115392' % int(time.time() * 1000)
    run = runs / name
    run.mkdir()
    man = json.loads((pair_src / 'manifest.json').read_text(encoding='utf-8'))
    man.update(capture_kind=kind, focus_positions=positions, planned_planes=len(positions),
               planned_raws=len(positions), pixel_shift_shots=1, started_unix_ms=int(time.time() * 1000))
    (run / 'manifest.json').write_text(json.dumps(man), encoding='utf-8')
    reg = json.loads(registry.read_text(encoding='utf-8')) if registry.exists() else {}
    reg[name] = {"folder": str(run), "compress_raw": True}
    registry.write_text(json.dumps(reg), encoding='utf-8')
    return name, run


def test_pair(positions, rid):
    """Night 11's pair at 60,967: its journal lines, receipts and RAWs, under a manifest of the positions asked."""
    name, run = new_run(positions, 'survey')
    events = [json.loads(x) for x in (pair_src / 'events.jsonl').read_text(encoding='utf-8').splitlines()]
    ords = sorted({e['data']['ordinal'] for e in events if e['event'] == 'focus_intent'
                   and e['data'].get('target') == PAIR_FOCUS})
    keep = [e for e in events if e['event'] in ('created',) or (e['event'] in ('capture_intent', 'capture_buffered',
            'exposure_intent', 'focus_intent') and e['data'].get('ordinal') in ords)]
    names = set()
    for e in keep:
        for f in ((e.get('data') or {}).get('response') or {}).get('files') or []:
            names.add(f['name'])
    with open(run / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for e in keep:
            fh.write(json.dumps(e) + '\n')
    rec = [x for x in (pair_src / 'transfer-receipts.jsonl').read_text(encoding='utf-8').splitlines()
           if json.loads(x).get('logical_name') in names]
    (run / 'transfer-receipts.jsonl').write_text('\n'.join(rec) + '\n', encoding='utf-8')
    for n in names:
        shutil.copyfile(pair_src / (n + '.straw'), run / (n + '.straw'))
    (run / 'result.json').write_text(json.dumps({"outcome": "complete"}))
    S['seq'] += 1
    S['requests'].append({"id": rid, "sequence_id": S['seq'], "run": name, "error": None, "ended": "complete"})
    S['receipt'] = str(run / 'transfer-receipts.jsonl')
    S['phase'], S['busy'], S['completed'], S['total'] = 'complete', False, len(positions), len(positions)
    log(op='test_pair_run', run=name, ordinals=ords, files=sorted(names))


def copy_run(positions, rid, src, ordinals, label):
    """`src`'s frames at `ordinals` (all when None) with their journal lines and receipts, under a manifest of the
    positions asked, copied in a thread while the host says it is capturing."""
    name, run = new_run(positions, 'survey')
    S['seq'] += 1
    S['requests'].append({"id": rid, "sequence_id": S['seq'], "run": name, "error": None, "ended": None})
    S.update(run=run, positions=positions, started=time.time(), completed=0, total=len(positions),
             phase='capturing', busy=True, receipt=str(run / 'transfer-receipts.jsonl'), copying=True)

    def work():
        events = [json.loads(x) for x in (src / 'events.jsonl').read_text(encoding='utf-8').splitlines()]
        keep = [e for e in events if ordinals is None or e['event'] == 'created' or
                (e.get('data') or {}).get('ordinal') in ordinals]
        names = set()
        for e in keep:
            for f in ((e.get('data') or {}).get('response') or {}).get('files') or []:
                names.add(f['name'])
        with open(run / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
            for e in keep:
                fh.write(json.dumps(e) + '\n')
        rec = [x for x in (src / 'transfer-receipts.jsonl').read_text(encoding='utf-8').splitlines()
               if json.loads(x).get('logical_name') in names]
        (run / 'transfer-receipts.jsonl').write_text('\n'.join(rec) + '\n', encoding='utf-8')
        for n in sorted(names):
            shutil.copyfile(src / (n + '.straw'), run / (n + '.straw'))
        (run / 'result.json').write_text(json.dumps({"outcome": "complete"}))
        with LOCK:
            S['copying'] = False
            S['completed'], S['phase'], S['busy'] = S['total'], 'complete', False
            S['requests'][-1]['ended'] = 'complete'
        log(op=label, run=name, frames=len(names), asked=len(positions))

    threading.Thread(target=work, daemon=True).start()


def arm(positions, rid):
    src = DENSE_RUNS[S['f']]
    events = [json.loads(x) for x in (src / 'events.jsonl').read_text(encoding='utf-8').splitlines()]
    at = {e['data']['ordinal']: e['data']['target'] for e in events if e['event'] == 'focus_intent'}
    ords = {min(at, key=lambda o: abs(at[o] - p)) for p in positions}
    copy_run(positions, rid, src, ords, 'arm_run f%d' % S['f'])


def survey(positions, rid):
    name, run = new_run(positions, 'survey')
    (run / 'events.jsonl').write_text(json.dumps({"event": "created", "data": {}}) + '\n', encoding='utf-8')
    S['seq'] += 1
    S['requests'].append({"id": rid, "sequence_id": S['seq'], "run": name, "error": None, "ended": None})
    S.update(run=run, positions=positions, started=time.time() + 2.0, completed=0, total=len(positions),
             phase='capturing', busy=True, receipt=str(run / 'events.jsonl'))
    log(op='survey_run', run=name, raws=len(positions))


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
                                       "free_bytes": 56000000000, "folder": "qf-survey stand-in"})
            return self.send(404, {"error": "not simulated"})
        if not self.auth(hkey):
            return self.send(401, {"error": "key"})
        with LOCK:
            if silent():
                log(op='silent')
                time.sleep(30)
                return
        if self.path == '/api/state':
            with LOCK:
                st = state()
            log(op='state', phase=st['phase'], completed=st['completed'], total=st['total'])
            return self.send(200, st)
        if self.path == '/api/preview':
            # No live view for the first 8 s, so an offscreen screenshot (ready once a preview is drawn) waits
            # until the desktop has polled the host (as the closeup-cal review's stand-in).
            if time.time() - S['t0'] < 8:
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
        log(op=op, command=cmd if op != 'capture_positions' else {k: v for k, v in cmd.items() if k != 'shutters'},
            raws=len(cmd.get('positions') or []))
        with LOCK:
            if silent():
                time.sleep(30)
                return
            if op == 'focus':
                S['position'] = min(max(int(cmd['target']), TRAVEL[0]), TRAVEL[1])
            elif op == 'pixel_shift':
                S['shots'] = int(cmd.get('shots') or 1)
            elif op == 'aperture':
                S['f'] = int(cmd['f_number'])
            elif op == 'capture_positions':
                if len(cmd['positions']) == 2:
                    test_pair(cmd['positions'], body.get('id'))
                elif S['f'] == 800:
                    copy_run(cmd['positions'], body.get('id'), survey_src, None, 'survey_run (pass 1 copied)')
                else:
                    arm(cmd['positions'], body.get('id'))
            elif op == 'stop':
                if S['phase'] == 'capturing':
                    S['phase'], S['busy'] = 'stopped', False
                    S['requests'][-1]['ended'] = 'stopped'
                    (S['run'] / 'result.json').write_text(json.dumps({"outcome": "stopped"}))
            return self.send(200, {"ok": True, "state": state()})


for port in (hport, rport):
    srv = ThreadingHTTPServer(('127.0.0.1', port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
print('ready', hport, rport, flush=True)
while True:
    time.sleep(3600)
