"""Candidate 20, step 1: the survey and Stop flows of a calibration pass, on a scratch test desktop.

    python -I cross20.py EXE HOST MODE NAME OUT.json

EXE: a scratch copy of a build's Strehl.exe (candidate 20's test build or candidate 19's package). Never the
installed one. HOST:
- `demo`: the real `strehl-capture-headless --demo` built from this head (c20\\bins), on a free loopback port, no
  holds, its transfer pointed at a scratch receiver (the same EXE's `--capture-receiver`, scratch LOCALAPPDATA and
  folder), the desktop reaching the host through a logging proxy (from candidate 19's cross19.py).
- `standin`: lane qf-survey's loopback stand-in (`qf-survey/qfhost.py`, as its review drove it): a lens, live view
  and receiver that take a pass to its survey, with night 11's test pair (read only) and survey RAWs that are
  counted but not written. Its own request log.
MODE: `pass` (calibrate; read the pass every 2 s until it is failed or done, or QF_MINUTES, default 12) or `stop`
(calibrate; at the first sign of the survey capturing on the host, `stop_calibration`; then how long until the host
is no longer capturing, and the pass's words). With HOST demo, `stop` stops at the sweep (the survey is not reached
there, see the record).

Every path is under C:\\strehl-scratch\\impl\\integration\\c20\\cross (checked). The desktop gets a Capture settings
file written here (never the owner's), a scratch library, output and LOCALAPPDATA (no seeding from the owner's
cache); no STREHL_* inherited. The desktop is stopped through the control interface's `shutdown`; the host,
receiver and stand-in by their own pids.
"""
import http.server
import importlib.util
import json
import os
import pathlib
import secrets
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(r'C:\strehl-scratch\impl\integration\c20\cross')
REPO = pathlib.Path(r'C:\strehl-scratch\impl\wt\integration')
X = REPO / 'experiments'
BINS = pathlib.Path(r'C:\strehl-scratch\impl\integration\c20\bins')
STANDIN = X / 'quality-fixes-2026-12-18' / 'qf-survey' / 'qfhost.py'
PAIR = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\night11\calibration\A5-survey-stack-1797590217326-115392')
exe, host_kind, mode, name, outp = sys.argv[1:6]


def inside(p, root=ROOT):
    p = pathlib.Path(os.path.realpath(p))
    r = pathlib.Path(os.path.realpath(root))
    if p != r and r not in p.parents:
        sys.exit('REFUSED: %s is not under %s' % (p, r))
    return p


exe_p = pathlib.Path(os.path.realpath(exe))
if not str(exe_p).lower().startswith(r'c:\strehl-scratch\impl\integration\c'.lower()) or exe_p.name.lower() != 'strehl.exe':
    sys.exit('REFUSED: the desktop must be a scratch Strehl.exe of a candidate: %s' % exe_p)
ROOT.mkdir(parents=True, exist_ok=True)
base = inside(ROOT / name)
if base.exists():
    shutil.rmtree(base)
for sub in ('settings', 'local', 'receiver', 'runs', 'desk', 'out', 'host'):
    (base / sub).mkdir(parents=True)


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Proxy:
    """Forwards to the host; logs each POST's command op and when; from candidate 19's cross19.py."""

    def __init__(self, target):
        self.target, self.posts, self.lock = target, [], threading.Lock()
        outer = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def fwd(self, method):
                n = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(n) if n else None
                op = None
                if method == 'POST':
                    try:
                        op = (json.loads(body or b'{}').get('command') or {}).get('op')
                    except ValueError:
                        pass
                req = urllib.request.Request(outer.target + self.path, data=body, method=method)
                for k in ('Authorization', 'Content-Type'):
                    if self.headers.get(k):
                        req.add_header(k, self.headers[k])
                try:
                    r = urllib.request.urlopen(req, timeout=60)
                    code, data, ctype = r.status, r.read(), r.headers.get('Content-Type')
                except urllib.error.HTTPError as e:
                    code, data, ctype = e.code, e.read(), e.headers.get('Content-Type')
                except Exception:  # noqa: BLE001
                    code, data, ctype = 502, b'', None
                if method == 'POST':
                    with outer.lock:
                        outer.posts.append((round(time.time(), 3), self.path, op, code))
                try:
                    self.send_response(code)
                    if ctype:
                        self.send_header('Content-Type', ctype)
                    self.send_header('Content-Length', str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except OSError:
                    pass

            def do_GET(self):
                self.fwd('GET')

            def do_POST(self):
                self.fwd('POST')

        class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True

        self.server = S(('127.0.0.1', 0), H)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['LOCALAPPDATA'] = str(inside(base / 'local'))
res = dict(name=name, exe=str(exe_p), host=host_kind, mode=mode, start=time.strftime('%Y-%m-%d %H:%M:%S'))
res['idle_before'] = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                     r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True,
                                    text=True).stdout.strip()
rport, rkey = free_port(), secrets.token_hex(32)
receiver_json = base / 'receiver' / 'receiver.json'
registry = base / 'receiver' / 'receiver.runs.json'
receiver_json.write_text(json.dumps({"bind": f"127.0.0.1:{rport}", "lan": "10.0.0.0/24", "key": rkey,
                                     "folder": str(base / 'runs'), "compress_raw": True}))
procs, h, proxy, standin_log = [], None, None, base / 'host-requests.jsonl'
if host_kind == 'demo':
    spec = importlib.util.spec_from_file_location('e2e', str(X / 'frontier-impl-2026-12-10' / 'c8a' / 'e2e-holds.py'))
    e2e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e2e)
    h = e2e.Host(str(BINS), str(base / 'host'), [], 'helper')
    cfg = json.loads((base / 'host' / 'headless.json').read_text())
    cfg['transfer']['receiver'] = f'http://127.0.0.1:{rport}'
    cfg['transfer']['key'] = rkey
    (base / 'host' / 'headless.json').write_text(json.dumps(cfg))
    h.start()
    procs.append(h.proc)
    proxy = Proxy(h.url())
    controller, hkey = f'http://127.0.0.1:{proxy.port}', h.key
    renv = dict(env)
    rp = subprocess.Popen([str(exe_p), '--capture-receiver', '--config', str(receiver_json)], env=renv,
                          stdout=open(base / 'receiver' / 'receiver.log', 'ab'), stderr=subprocess.STDOUT,
                          stdin=subprocess.DEVNULL)
    procs.append(rp)
    res['receiver_pid'] = rp.pid
elif host_kind == 'standin':
    registry.write_text('{}')
    hport, hkey = free_port(), secrets.token_hex(24)
    sp = subprocess.Popen([sys.executable, '-I', str(STANDIN), str(hport), hkey, str(rport), rkey, str(standin_log),
                           str(base / 'runs'), str(registry), str(PAIR)],
                          stdout=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL, env=env)
    assert sp.stdout.readline().startswith('ready')
    procs.append(sp)
    controller = f'http://127.0.0.1:{hport}'
else:
    sys.exit('HOST is demo or standin')
settings = base / 'settings' / 'capture.json'
settings.write_text(json.dumps({"controller": controller, "pairing_key": hkey, "lan": "10.0.0.0/24",
                                "receiver_config": str(receiver_json)}))
session = base / 'desk' / (name + '.json')
CTL = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', str(exe_p), '--session-file',
       str(session), '--timeout', '120']


def ctl(args, stdin=None):
    p = subprocess.run(CTL + args, capture_output=True, text=True, input=stdin, env=env)
    try:
        return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return p.returncode, {'raw': (p.stdout + p.stderr)[-800:]}


def cap(j):
    d = j.get('data') or {}
    return (d.get('result') or d).get('capture') or {}


def call(command):
    rc, j = ctl(['snapshot'])
    rev = (j.get('data') or {}).get('revision')
    return ctl(['call', '--request', '-'], json.dumps({"expected_revision": rev, "command": command}))


def host_state():
    if h is not None:
        try:
            s = h.state()
            return {k: s.get(k) for k in ('phase', 'busy', 'sequence_id', 'completed', 'total', 'message')}
        except Exception as e:  # noqa: BLE001
            return {'error': str(e)[:120]}
    return None


def look():
    rc, j = ctl(['snapshot'])
    c = cap(j)
    cal = (c.get('tools') or {}).get('calibration') or {}
    p = cal.get('pass') or {}
    return {"t": round(time.time(), 1), "stage": p.get('stage'), "error": p.get('error'),
            "line": p.get('line'), "tool_stage": cal.get('stage'), "tool_error": cal.get('error'),
            "survey_plan": p.get('survey_plan'), "survey_progress": p.get('survey_progress'),
            "sweep_curve_width": p.get('sweep_curve_width'), "notice": c.get('notice'),
            "desk_state": {k: (c.get('state') or {}).get(k) for k in ('phase', 'completed', 'total', 'sequence_id')},
            "host": host_state()}


try:
    r = subprocess.run(CTL + ['launch', '--capture', '--capture-settings', str(settings), '--output-dir',
                              str(base / 'out'), '--catalog', str(base / 'desk' / ('projects-%s.json' % name))],
                       capture_output=True, text=True, env=env)
    res['launch'] = [r.returncode, (r.stdout + r.stderr).strip()[-300:]]
    if h is not None:
        h.command({'op': 'connect'})
    end = time.time() + 60
    while time.time() < end:
        rc, j = ctl(['snapshot'])
        if (cap(j).get('state') or {}).get('connected'):
            break
        time.sleep(1)
    # The stand-in serves no live view for its first 8 s; the sweep reads it.
    time.sleep(12 if host_kind == 'standin' else 6)
    t0 = time.time()
    res['calibrate'] = call({"operation": "calibrate"})
    log, last, stop_at = [], None, None
    end = t0 + 60 * float(os.environ.get('QF_MINUTES') or 12)
    while time.time() < end:
        time.sleep(2)
        cur = look()
        key = json.dumps({k: v for k, v in cur.items() if k != 't'}, sort_keys=True)
        if key != last:
            cur['s'] = round(cur['t'] - t0, 1)
            log.append(cur)
            last = key
        if cur['stage'] in ('failed', 'done'):
            break
        if mode == 'stop' and stop_at is None:
            go = False
            if host_kind == 'standin':
                prog = cur.get('survey_progress') or {}
                go = cur['stage'] == 'survey' and ((prog.get('done') or 0) >= 3 or (
                    cur['desk_state'] or {}).get('completed', 0) >= 3)
            else:
                go = cur['stage'] == 'sweep' and time.time() - t0 > 8
            if go:
                stop_at = time.time()
                res['before_stop'] = cur
                res['stop_calibration'] = call({"operation": "stop_calibration"})
                res['stop_call_s'] = round(time.time() - stop_at, 2)
    res['log'] = log
    res['after'] = look()
    if stop_at is not None:
        # When did the host take the stop, and leave capturing?
        if host_kind == 'standin' and standin_log.exists():
            reqs = [json.loads(x) for x in standin_log.read_text(encoding='utf-8').splitlines() if x.strip()]
            stops = [q for q in reqs if q.get('op') == 'stop']
            res['host_stop_after_s'] = [round(q.get('t', 0) - stop_at, 2) for q in stops if 't' in q]
        if proxy is not None:
            res['proxy_after_stop'] = [p for p in proxy.posts if p[0] >= stop_at - 0.5][:20]
        end = time.time() + 30
        while time.time() < end and h is not None and (host_state() or {}).get('phase') == 'capturing':
            time.sleep(0.2)
        if h is not None:
            res['host_after_stop'] = host_state()
        time.sleep(5)
        res['after_stop'] = look()
    res['runs_files'] = sorted(str(p.relative_to(base / 'runs')) for p in (base / 'runs').rglob('*') if p.is_file())[:60]
    rc, j = ctl(['shutdown'])
    res['shutdown'] = rc
finally:
    for p in procs[::-1]:
        try:
            p.kill()
            p.wait(timeout=20)
        except Exception:  # noqa: BLE001
            pass
if standin_log.exists():
    reqs = [json.loads(x) for x in standin_log.read_text(encoding='utf-8').splitlines() if x.strip()]
    res['host_ops'] = [q for q in reqs if q.get('op') not in ('state', 'focus')][:80]
if proxy is not None:
    ops = {}
    for p in proxy.posts:
        ops[p[2]] = ops.get(p[2], 0) + 1
    res['proxy_ops'] = ops
    res['proxy_non_focus'] = [p for p in proxy.posts if p[2] not in ('focus',)][:60]
desk_log = base / 'desk' / (name + '.json.log')
res['desk_log_tail'] = desk_log.read_text(errors='replace').splitlines()[-40:] if desk_log.exists() else []
pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
print(json.dumps({k: res.get(k) for k in ('name', 'launch', 'calibrate', 'stop_call_s', 'host_stop_after_s',
                                           'host_after_stop', 'shutdown')})[:1500])
print(json.dumps(res.get('after'))[:1500])
