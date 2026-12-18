"""Candidate 19, part 2 (rule 51, desktop): candidate 18's second cut (B, `c18\\package2`) against candidate 19 (N,
`c19\\package`). Not run until the root says go; then it runs under the root's quiet.flag.

  python -I smooth19.py <out> --flag-is-mine [cell ...]
      cells: capture develop ladder sweep start jog stopq calstart logthread capround  (default: all, in order)

`--flag-is-mine`: the root has set quiet.flag for this run and said go; the flag is then not a reason to stop. Without
it, a quiet.flag stops every cell before its first run. Every run still needs idle_s >= 300 and wow 0 before and after
it, and the clock outside 02:20 to 06:00; a run with the owner back after it is renamed `-discarded` and its cell
stops there, marked incomplete (rules 53 to 55). Every cell writes `<out>/<cell>/summary.json` as it goes (`complete`
false until its last run is done), and every run its own `summary.json` with its peak memory (rule 53).

Candidate 18's cells, as `c18/smooth18.py` runs them (imported; only the builds, the flag and the switches differ):
capture, develop (scripts/check-smoothness.py, seven pairs, a memory run per arm), ladder (registry8), sweep (the
stand-in's wide subject), start (N with candidate 19's three switches on and off: launch to the first DISK figure,
the client thread's state-read gaps, peak memory).

New cells, each on the real `strehl-capture-headless --demo` (c19\\bins, built from this head; the host is unchanged
since candidate 16), a logging proxy between the desktop and the host, a scratch receiver running (the test build's
`--capture-receiver`, scratch LOCALAPPDATA and library), a headless test desktop through rig-night/launch.py:
- jog: twenty lens moves (`capture_command` focus, +4 each) sent through the control interface back to back while
  the proxy holds each move 1 s at the host, so with the queue on they wait in line. Per run: moves the host
  received and in what order, moves refused by the desktop, time from the first call to the last move answered, the
  desktop's CPU seconds over the burst, the longest gaps between its state reads (proxy), peak memory. Order
  B N N B B N. The input script has no keys, so the paint under a burst is not measured (the capture cell is).
- stopq: a 600-plane capture; after 5 s the proxy holds moves 1.5 s, two moves are sent (one in flight, one
  waiting on N) and then Stop. B refuses a request while one is pending, so the Stop is pressed again every 0.25 s
  until taken (as an owner would). Per run: Stop call to the host leaving `capturing`, the Stop presses, the moves
  the host received after the Stop, peak memory. Order B N N B B N.
- calstart: a host hold (settle 0), the desktop launched and `calibrate` sent as soon as it is taken. Per run: time
  to the hold held, to the first lens move, moves in 30 s, the desktop's CPU over those 30 s, peak memory. Order
  B N N B B N.
- logthread: N only, the jog cell's burst with `STREHL_REQUEST_QUEUE` on and off (off: no log file), order on off
  off on on off: CPU, gaps, wall time, the log's size, peak memory.
- capround: the first receiver round after a hold's cap (cap-words' journal read; the third look's note): see
  run_capround. Order B N N B B N.
Drivers here never take a call's answer as the outcome: a request is judged by what the host received (the proxy)
and by the host's state; with the queue on, `capture_command` answers "applied" for a request that may later not
be sent (the third look's T2).
"""
import importlib.util
import http.server
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
X = os.path.abspath(os.path.join(HERE, '..', '..'))
REPO = os.path.abspath(os.path.join(X, '..', '..'))
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')
RIG = os.path.join(X, 'rig-night')
sys.path.insert(0, RIG)
import scratchguard as G  # noqa: E402

spec = importlib.util.spec_from_file_location('s18', os.path.join(X, 'integration', 'c18', 'smooth18.py'))
s18 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s18)
spec = importlib.util.spec_from_file_location('e2e', os.path.join(X, 'c8a', 'e2e-holds.py'))
e2e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e2e)

EXE = {'B': r'C:\strehl-scratch\impl\integration\c18\package2\Strehl.exe',
       'N': os.environ.get('C19_N_EXE') or r'C:\strehl-scratch\impl\integration\c19\package\Strehl.exe'}
BINS = r'C:\strehl-scratch\impl\integration\c19\bins'
QUIET = r'C:\strehl-scratch\impl\locks\quiet.flag'
SWITCHES = ('STREHL_CAP_WORDS', 'STREHL_REQUEST_QUEUE', 'STREHL_HOLD_LEAVING')
ORDER6 = ['B', 'N', 'N', 'B', 'B', 'N']
LOG_ORDER = ['on', 'off', 'off', 'on', 'on', 'off']
FLAG_IS_MINE = False


def quiet_now():
    """(reason or None): may a run start or count now?"""
    if os.path.exists(QUIET) and not FLAG_IS_MINE:
        return 'quiet.flag (not given to this run)'
    if '0220' <= time.strftime('%H%M') < '0600':
        return 'the rig session window (02:20 to 06:00)'
    line, ok = s18.idle()
    return None if ok else 'not quiet: ' + line


def env_for(base, switches_off=False, for_launcher=False):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    if not for_launcher:
        env['LOCALAPPDATA'] = os.path.join(base, 'local')
    env['STREHL_RIG_SCR'] = base
    if switches_off:
        env.update({k: 'off' for k in SWITCHES})
    return env


# Candidate 18's cells with candidate 19's builds, flag and switches.
s18.EXE = EXE
s18.quiet_now = quiet_now
s18.env_for = env_for


class Proxy:
    """Forwards to the host; logs each GET /api/state time and each POST's command op; holds lens moves back."""

    def __init__(self, target):
        self.target, self.reads, self.posts, self.delay, self.lock = target, [], [], 0.0, threading.Lock()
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
                    if op == 'focus' and outer.delay:
                        time.sleep(outer.delay)
                elif self.path.startswith('/api/state'):
                    with outer.lock:
                        outer.reads.append(time.time())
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
                        outer.posts.append((round(time.time(), 3), op, code))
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

    def url(self):
        return f'http://127.0.0.1:{self.port}'

    def gaps(self, since, until):
        with self.lock:
            t = [x for x in self.reads if since <= x <= until]
        g = sorted((round(b - a, 3) for a, b in zip(t, t[1:])), reverse=True)
        return dict(reads=len(t), longest_s=g[:3])


class Demo:
    """A demo host, a proxy, a scratch receiver and a headless test desktop, all under `base`."""

    def __init__(self, base, exe, hold=None, switches_off=False, queue_off=False, registry=None, serve=False):
        # registry: a dict for receiver.runs.json; then no receiver runs (its port refuses connections), as cell b.
        if os.path.exists(base):
            shutil.rmtree(base)
        for sub in ('settings', 'local', 'reg', 'desk'):
            os.makedirs(os.path.join(base, sub))
        G.check('candidate 19 part 2 scratch', base)
        self.base, self.exe, self.pid, self.receiver_proc, self.memory = base, exe, None, None, None
        holds = [hold] if hold else []
        self.h = e2e.Host(BINS, os.path.join(base, 'host'), holds, 'helper')
        self.h.start()
        self.proxy = Proxy(self.h.url())
        receiver = os.path.join(base, 'reg', 'receiver.json')
        os.makedirs(os.path.join(base, 'reg', 'runs'))
        with open(receiver, 'w') as f:
            json.dump({"bind": f"127.0.0.1:{e2e.free_port()}", "lan": "10.0.0.0/24", "key": "x" * 64,
                       "folder": os.path.join(base, 'reg', 'runs'), "compress_raw": True}, f)
        self.settings = os.path.join(base, 'settings', 'capture.json')
        with open(self.settings, 'w') as f:
            json.dump({'controller': self.proxy.url(), 'pairing_key': self.h.key, 'lan': '10.0.0.0/24',
                       'receiver_config': receiver}, f)
        self.env = env_for(base, switches_off=switches_off, for_launcher=True)
        if queue_off:
            self.env['STREHL_REQUEST_QUEUE'] = 'off'
        if registry is not None:
            with open(os.path.join(base, 'reg', 'receiver.runs.json'), 'w') as f:
                json.dump(registry, f)
        renv = dict(self.env)
        renv['LOCALAPPDATA'] = str(G.check('receiver LOCALAPPDATA', os.path.join(base, 'local')))
        self.receiver_proc = None if registry is not None and not serve else subprocess.Popen([exe, '--capture-receiver', '--config', receiver, '--capture-settings',
                                               self.settings], env=renv, stdin=subprocess.DEVNULL,
                                              stdout=open(os.path.join(base, 'reg', 'receiver.log'), 'ab'),
                                              stderr=subprocess.STDOUT)
        self.session = os.path.join(base, 'desk', 'd.json')
        self.ctlcmd = [sys.executable, '-I', CTL, '--exe', exe, '--session-file', self.session, '--timeout', '60']

    def launch(self):
        t0 = time.time()
        r = subprocess.run([sys.executable, os.path.join(RIG, 'launch.py'), 'd', '--scratch-local',
                            os.path.join(self.base, 'local'), '--exe', self.exe], capture_output=True, text=True,
                           env=self.env)
        m = re.search(r'"pid":(\d+)', r.stdout)
        self.pid = int(m.group(1)) if m else None
        if r.returncode != 0 or self.pid is None:
            raise RuntimeError(f'launch refused or failed (exit {r.returncode}): {(r.stdout + r.stderr)[-300:]}')
        end = time.time() + 30
        while time.time() < end and not (self.capture().get('state') or {}).get('connected'):
            time.sleep(0.2)
        return round(time.time() - t0, 2)

    def ctl(self, *args, stdin=None):
        p = subprocess.run(self.ctlcmd + list(args), capture_output=True, text=True, input=stdin, env=self.env)
        try:
            return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return p.returncode, (p.stdout + p.stderr)[-300:]

    def capture(self):
        code, snap = self.ctl('snapshot')
        try:
            d = snap['data']
            return (d.get('result') or d).get('capture') or {}
        except (KeyError, TypeError, AttributeError):
            return {}

    def call(self, command):
        code, snap = self.ctl('snapshot')
        rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
        return self.ctl('call', '--request', '-', stdin=json.dumps({'expected_revision': rev, 'command': command}))

    def command(self, op, own=False):
        hs = (self.capture().get('state') or {}) if own else self.h.state()
        if not hs.get('camera_revision'):
            hs = self.h.state()
        req = {'id': 'p2-%d' % int(time.time() * 1e6), 'camera_revision': hs['camera_revision'],
               'plan_revision': hs['plan_revision'], 'sequence_id': hs['sequence_id'], 'command': op}
        code, out = self.call({'operation': 'capture_command', 'request': req})
        return code, str(out)[-200:]

    def cpu(self):
        try:
            return sum(psutil.Process(self.pid).cpu_times()[:2])
        except (psutil.NoSuchProcess, TypeError):
            return None

    def mark(self, planes):
        h = self.h
        here = h.state()['position']
        h.command({'op': 'mark', 'start': True})
        h.command({'op': 'focus', 'target': here + planes - 1})
        h.until('moved', lambda s: s['position'] == here + planes - 1 and s['phase'] in ('ready', 'complete')
                and not s['busy'], 180)
        h.command({'op': 'mark', 'start': False})

    def close(self):
        self.proxy.delay = 0
        if self.pid is not None:
            try:
                # Rule 53: the desktop process's own lifetime peaks, read just before it is shut down.
                m = psutil.Process(self.pid).memory_info()
                self.memory = dict(peak_wset_mb=round(m.peak_wset / 2**20, 1),
                                   peak_private_mb=round(m.peak_pagefile / 2**20, 1))
            except (psutil.NoSuchProcess, AttributeError):
                pass
            try:
                self.call({'operation': 'stop_calibration'})
            except Exception:  # noqa: BLE001
                pass
            self.ctl('shutdown')
            try:
                psutil.Process(self.pid).wait(timeout=60)
            except psutil.TimeoutExpired:
                psutil.Process(self.pid).kill()
            except psutil.NoSuchProcess:
                pass
        try:
            if self.h.state().get('phase') == 'capturing':
                self.h.command({'op': 'stop'})
        except Exception:  # noqa: BLE001
            pass
        for p in e2e.helper_parents(os.path.join(self.base, 'settings', 'holds')):
            subprocess.run(['taskkill', '/PID', str(p['pid']), '/F'], capture_output=True)
        self.h.kill()
        if self.receiver_proc is not None:
            self.receiver_proc.kill()
            self.receiver_proc.wait()

    def logs(self):
        return {os.path.relpath(os.path.join(dp, f), self.base): os.path.getsize(os.path.join(dp, f))
                for dp, _, fs in os.walk(os.path.join(self.base, 'local')) for f in fs if 'capture-requests' in f}


def burst(dm, res):
    dm.h.command({'op': 'connect'})
    dm.h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
    res['launch_s'] = dm.launch()
    time.sleep(3)
    dm.proxy.delay = 1.0
    t0, c0 = time.time(), dm.cpu()
    answers = []
    base = dm.h.state()['position']
    for i in range(20):
        # As a jog key: the next target from where the last key left it, at the desktop's own view of the host
        # (its snapshot's revisions), never the host's own state read by this driver.
        answers.append(dm.command({'op': 'focus', 'target': base + 4 * (i + 1)}, own=True))
    end = time.time() + 30
    while time.time() < end and (dm.capture().get('pending') or dm.capture().get('queued_requests')):
        time.sleep(0.1)
    t1, c1 = time.time(), dm.cpu()
    posts = [p for p in dm.proxy.posts if p[0] >= t0 and p[1] == 'focus']
    res.update(calls_ok=sum(1 for a in answers if a[0] == 0), host_moves=len(posts),
               host_moves_ok=sum(1 for p in posts if p[2] == 200), wall_s=round(t1 - t0, 2),
               cpu_s=round(c1 - c0, 3) if c0 is not None and c1 is not None else None,
               state_reads=dm.proxy.gaps(t0, t1), refused=[a[1] for a in answers if 'Wait' in a[1]][:3],
               command_error=dm.capture().get('command_error'))


def run_jog(arm, d, queue_off=False):
    dm = Demo(d, EXE[arm], queue_off=queue_off)
    res = {'arm': arm, 'queue': 'off' if queue_off else 'on'}
    try:
        burst(dm, res)
    finally:
        dm.close()
    res['request_logs'] = dm.logs()
    res['desktop_memory'] = dm.memory
    return res


def run_stopq(arm, d):
    hold = e2e.fixture_entry(BINS, 'Heating', os.path.join(d + '-fx', 'fixture'))
    os.makedirs(d + '-fx', exist_ok=True)
    hold.update(settle_s=0, max_minutes=30, on_fail='continue')
    dm = Demo(d, EXE[arm], hold=hold)
    res = {'arm': arm}
    try:
        dm.h.command({'op': 'connect'})
        dm.h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
        dm.mark(600)
        res['launch_s'] = dm.launch()
        time.sleep(2)
        before = dm.h.state()['sequence_id']
        res['start'] = dm.call({'operation': 'start_capture', 'guide_frames': False, 'subject': 'part 2'})[0]
        dm.h.until('capturing', lambda s: s['sequence_id'] > before and s['phase'] == 'capturing', 60)
        time.sleep(5)
        dm.proxy.delay = 1.5
        tq = time.time()
        res['moves'] = [dm.command({'op': 'focus', 'target': dm.h.state()['position'] + d_})[0] for d_ in (5, 10)]
        ts, presses = time.time(), 0
        c0 = dm.cpu()
        while time.time() - ts < 30 and dm.h.state().get('phase') == 'capturing':
            presses += 1
            code, out = dm.command({'op': 'stop'})
            if code == 0 and 'Wait' not in out:
                break
            time.sleep(0.25)
        end = time.time() + 30
        while time.time() < end and dm.h.state().get('phase') == 'capturing':
            time.sleep(0.1)
        res.update(stop_to_left_capturing_s=round(time.time() - ts, 2), stop_presses=presses,
                   phase_after=dm.h.state().get('phase'),
                   moves_after_stop=sum(1 for p in dm.proxy.posts if p[0] >= ts and p[1] == 'focus'),
                   posts=[p for p in dm.proxy.posts if p[0] >= tq][:10],
                   cpu_s=round(dm.cpu() - c0, 3) if c0 is not None else None)
    finally:
        dm.close()
    res['request_logs'] = dm.logs()
    res['desktop_memory'] = dm.memory
    return res


def run_calstart(arm, d):
    os.makedirs(d + '-fx', exist_ok=True)
    hold = e2e.fixture_entry(BINS, 'Heating', os.path.join(d + '-fx', 'fixture'))
    hold.update(settle_s=0, max_minutes=30, on_fail='continue')
    dm = Demo(d, EXE[arm], hold=hold)
    res = {'arm': arm}
    try:
        dm.h.command({'op': 'connect'})
        dm.h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
        res['launch_s'] = dm.launch()
        t0, c0 = time.time(), dm.cpu()
        tries = 0
        while True:
            tries += 1
            code, out = dm.call({'operation': 'calibrate'})
            if code == 0 or time.time() - t0 > 30:
                break
            time.sleep(0.2)
        res['calibrate'] = [code, tries, round(time.time() - t0, 2)]
        pos0, first, held, moves = dm.h.state().get('position'), None, None, 0
        while time.time() - t0 < 30:
            s = dm.h.state()
            row = next((x for x in (s.get('holds') or {}).get('active') or [] if x.get('name') == 'Heating'), {})
            if held is None and row.get('state') == 'held':
                held = round(time.time() - t0, 2)
            if s.get('position') != pos0:
                moves += 1
                pos0 = s.get('position')
                if first is None:
                    first = round(time.time() - t0, 2)
            time.sleep(0.1)
        c1 = dm.cpu()
        res.update(held_s=held, first_move_s=first, moves_30s=moves,
                   cpu_s=round(c1 - c0, 3) if c0 is not None and c1 is not None else None,
                   pass_error=(((dm.capture().get('tools') or {}).get('calibration') or {}).get('pass') or {}).get('error'))
    finally:
        dm.close()
    res['request_logs'] = dm.logs()
    res['desktop_memory'] = dm.memory
    return res


REGISTRY8 = r'C:\strehl-scratch\impl\integration\c18\registry8\receiver.runs.json'


def run_capround(arm, d):
    """The first receiver round after a cap (the third look's note): a 1,500-plane capture with Heating capped at
    1 minute, the receiver registry naming the host's live run and registry8's eight finished stacks (journals of
    the owner's stacks, up to 1.7 MB; read only). On N the round after the cap reads the new bytes of the live run's
    and the newest finished runs' journals. Per run: the client thread's state-read gaps over the 30 s before the
    cap (median, longest) and over the 10 s after it (longest): the first round's extra time shows there. No
    receiver runs (the registry is this file), so every round also waits the 1 s connect limit, on both arms."""
    os.makedirs(d + '-fx', exist_ok=True)
    hold = e2e.fixture_entry(BINS, 'Heating', os.path.join(d + '-fx', 'fixture'))
    hold.update(settle_s=0, max_minutes=1, on_fail='continue')
    reg = json.load(open(REGISTRY8, encoding='utf-8'))
    dm = Demo(d, EXE[arm], hold=hold, registry=reg)
    res = {'arm': arm}
    try:
        dm.h.command({'op': 'connect'})
        dm.h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
        dm.mark(1500)
        res['launch_s'] = dm.launch()
        time.sleep(2)
        before = dm.h.state()['sequence_id']
        res['start'] = dm.call({'operation': 'start_capture', 'guide_frames': False, 'subject': 'part 2'})[0]
        dm.h.until('running', lambda s: s['sequence_id'] > before, 60)
        run = None
        end = time.time() + 30
        while run is None and time.time() < end:
            rs = [dp for dp, _, fs in os.walk(os.path.join(d, 'host', 'journals')) if 'events.jsonl' in fs]
            run = sorted(rs)[-1] if rs else None
            time.sleep(0.2)
        reg['live'] = {'folder': run, 'compress_raw': True}
        with open(os.path.join(d, 'reg', 'receiver.runs.json'), 'w') as f:
            json.dump(reg, f)
        capped = None
        end = time.time() + 120
        while time.time() < end:
            s = dm.h.state()
            row = next((x for x in (s.get('holds') or {}).get('active') or [] if x.get('name') == 'Heating'), {})
            if capped is None and row.get('ended') == 'cap':
                capped = time.time()
            if capped and time.time() - capped > 10:
                break
            time.sleep(0.2)
        res['capped'] = capped is not None
        if capped:
            with dm.proxy.lock:
                t = list(dm.proxy.reads)
            pre = sorted(b - a for a, b in zip(t, t[1:]) if capped - 30 <= a and b <= capped)
            post = [b - a for a, b in zip(t, t[1:]) if capped <= b <= capped + 10]
            res.update(before_median_s=round(pre[len(pre) // 2], 3) if pre else None,
                       before_longest_s=round(max(pre), 3) if pre else None,
                       after_longest_s=round(max(post), 3) if post else None,
                       journal_bytes={k: os.path.getsize(os.path.join(v['folder'], 'events.jsonl'))
                                      for k, v in reg.items()
                                      if v.get('folder') and os.path.exists(os.path.join(v['folder'], 'events.jsonl'))})
    finally:
        dm.close()
    res['desktop_memory'] = dm.memory
    return res


# capround2 (the root's go message): the owner's six largest journals in D:\StrehlCaptures (2.6, 2.2, 1.9, 1.8, 1.6
# and 1.6 MB), their records copied read only into scratch with their times, so the cap read is the real one.
OWNER_STACKS = [r'D:\StrehlCaptures\stack-1795860804269-14989', r'D:\StrehlCaptures\stack-1795947971615-23060',
                r'D:\StrehlCaptures\stack-1796268703331-23913', r'D:\StrehlCaptures\stack-1796555766941-2293',
                r'D:\StrehlCaptures\stack-1795713444768-14989', r'D:\StrehlCaptures\stack-1795300522964-6430']
RECORDS = ('manifest.json', 'transfer-receipts.jsonl', 'events.jsonl', 'result.json')


def owner_registry(dst):
    """Scratch copies of OWNER_STACKS' records (no RAW), file and folder times kept; the registry naming them."""
    os.makedirs(dst, exist_ok=True)
    G.check('owner journal copies', dst)
    reg = {}
    for src in OWNER_STACKS:
        to = os.path.join(dst, os.path.basename(src))
        if not os.path.isdir(to):
            os.makedirs(to)
            for f in RECORDS:
                if os.path.exists(os.path.join(src, f)):
                    shutil.copy2(os.path.join(src, f), os.path.join(to, f))
            st = os.stat(src)
            os.utime(to, (st.st_atime, st.st_mtime))
        reg[os.path.basename(src)] = {'folder': to, 'compress_raw': True}
    return reg


def run_capround2(arm, d, reg):
    """As run_capround, with a scratch receiver running (so the receiver round is the real one, about 29 ms, not the
    1 s connect limit) and the registry naming the live run and the owner's six largest journals (copies). The
    registry file is written before the receiver starts and again with the live run; its keys are read back at the
    cap, to show the receiver kept it."""
    os.makedirs(d + '-fx', exist_ok=True)
    hold = e2e.fixture_entry(BINS, 'Heating', os.path.join(d + '-fx', 'fixture'))
    hold.update(settle_s=0, max_minutes=1, on_fail='continue')
    reg = dict(reg)
    dm = Demo(d, EXE[arm], hold=hold, registry=reg, serve=True)
    res = {'arm': arm}
    regfile = os.path.join(d, 'reg', 'receiver.runs.json')
    try:
        dm.h.command({'op': 'connect'})
        dm.h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
        dm.mark(1500)
        res['launch_s'] = dm.launch()
        time.sleep(2)
        before = dm.h.state()['sequence_id']
        res['start'] = dm.call({'operation': 'start_capture', 'guide_frames': False, 'subject': 'part 2'})[0]
        dm.h.until('running', lambda s: s['sequence_id'] > before, 60)
        run = None
        end = time.time() + 30
        while run is None and time.time() < end:
            rs = [dp for dp, _, fs in os.walk(os.path.join(d, 'host', 'journals')) if 'events.jsonl' in fs]
            run = sorted(rs)[-1] if rs else None
            time.sleep(0.2)
        reg['live'] = {'folder': run, 'compress_raw': True}
        with open(regfile, 'w') as f:
            json.dump(reg, f)
        capped = None
        end = time.time() + 120
        while time.time() < end:
            s = dm.h.state()
            row = next((x for x in (s.get('holds') or {}).get('active') or [] if x.get('name') == 'Heating'), {})
            if capped is None and row.get('ended') == 'cap':
                capped = time.time()
                try:
                    res['registry_keys_at_cap'] = sorted(json.load(open(regfile, encoding='utf-8')))
                except (OSError, ValueError) as e:
                    res['registry_keys_at_cap'] = repr(e)
            if capped and time.time() - capped > 10:
                break
            time.sleep(0.2)
        res['capped'] = capped is not None
        if capped:
            with dm.proxy.lock:
                t = list(dm.proxy.reads)
            pre = sorted(b - a for a, b in zip(t, t[1:]) if capped - 30 <= a and b <= capped)
            post = sorted(b - a for a, b in zip(t, t[1:]) if capped <= b <= capped + 10)
            res.update(before_median_s=round(pre[len(pre) // 2], 3) if pre else None,
                       before_p95_s=round(pre[int(len(pre) * 0.95)], 3) if pre else None,
                       before_longest_s=round(max(pre), 3) if pre else None,
                       after_median_s=round(post[len(post) // 2], 3) if post else None,
                       after_longest_s=round(max(post), 3) if post else None,
                       reads_before=len(pre), reads_after=len(post),
                       journal_bytes={k: os.path.getsize(os.path.join(v['folder'], 'events.jsonl'))
                                      for k, v in reg.items()
                                      if v.get('folder') and os.path.exists(os.path.join(v['folder'], 'events.jsonl'))})
            words = (dm.capture().get('plan_view') or {}).get('holds') or {}
            res['held_words'] = words.get('held')
    finally:
        dm.close()
    res['desktop_memory'] = dm.memory
    return res


def write(path, obj):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, indent=1)
        f.write('\n')


def run_new_cell(cell, out):
    order = LOG_ORDER if cell == 'logthread' else ORDER6
    if os.environ.get('C19_DRY'):
        order = order[:2]  # a dry run of the scripts: two runs a cell, no figure kept
    summary = {'cell': cell, 'order': order, 'runs': {}, 'complete': False}
    os.makedirs(os.path.join(out, cell), exist_ok=True)
    owner_reg = owner_registry(os.path.join(out, 'owner-journals')) if cell == 'capround2' else None
    for n, arm in enumerate(order):
        why = quiet_now()
        if why:
            summary['stopped'] = f'run {n} not started: {why}'
            print(cell, n, arm, 'not run:', why, flush=True)
            break
        d = os.path.join(out, cell, f'{n:02d}-{arm}')
        exe_arm = 'N' if cell == 'logthread' else arm
        before = s18.idle()[0]
        peak = s18.Peak(EXE[exe_arm])
        try:
            if cell == 'jog':
                res = run_jog(arm, d)
            elif cell == 'logthread':
                res = run_jog('N', d, queue_off=(arm == 'off'))
            elif cell == 'stopq':
                res = run_stopq(arm, d)
            elif cell == 'capround':
                res = run_capround(arm, d)
            elif cell == 'capround2':
                res = run_capround2(arm, d, owner_reg)
            else:
                res = run_calstart(arm, d)
        except Exception as e:  # noqa: BLE001
            res = {'error': repr(e)[:400]}
        res['memory'] = peak.result()
        res['host_load'] = {'before': before, 'after': s18.idle()[0]}
        why = quiet_now()
        print(cell, n, arm, json.dumps(res)[:600], flush=True)
        if why:
            if os.path.exists(d):
                os.rename(d, d + '-discarded')
            summary['stopped'] = f'run {n} discarded: {why}'
            print(cell, n, arm, 'discarded:', why, flush=True)
            break
        write(os.path.join(d, 'summary.json'), res)
        summary['runs'][f'{n:02d}-{arm}'] = res
        write(os.path.join(out, cell, 'summary.json'), summary)
    summary['complete'] = len(summary['runs']) == len(order)
    write(os.path.join(out, cell, 'summary.json'), summary)
    return summary


def main():
    global FLAG_IS_MINE
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    out = os.path.abspath(args.pop(0))
    if '--flag-is-mine' in args:
        FLAG_IS_MINE = True
        args.remove('--flag-is-mine')
    for exe in EXE.values():
        if not os.path.exists(exe):
            print('missing build:', exe)
            return 2
    cells = args or ['capture', 'develop', 'ladder', 'sweep', 'start', 'jog', 'stopq', 'calstart', 'logthread',
                     'capround']
    os.makedirs(out, exist_ok=True)
    print('start', time.strftime('%Y-%m-%d %H:%M:%S'), s18.idle()[0], 'cells', cells, flush=True)
    old = [c for c in cells if c in ('capture', 'develop', 'ladder', 'sweep', 'start')]
    new = [c for c in cells if c not in old]
    probes = {}
    for cell in old + new:
        # The root's rule for part 2: the idle probe before and after every cell, written with the cell; a cell
        # that ends with idle_s under 60 or wow 1 is incomplete, and no further cell is started.
        before = s18.idle()[0]
        os.makedirs(os.path.join(out, cell), exist_ok=True)
        if cell in old:
            # smooth18's main runs one cell and writes <out>/summary.json (with `complete`); kept per cell.
            sys.argv = ['smooth18.py', out, cell]
            s18.main()
            os.replace(os.path.join(out, 'summary.json'), os.path.join(out, cell, 'summary.json'))
        else:
            run_new_cell(cell, out)
        after = s18.idle()[0]
        m = re.search(r'idle_s=([\d,]+) wow=(\d+)', after)
        owner_back = not m or int(m.group(1).replace(',', '')) < 60 or m.group(2) != '0'
        probes[cell] = dict(before=before, after=after, owner_back=owner_back)
        path = os.path.join(out, cell, 'summary.json')
        try:
            summary = json.load(open(path, encoding='utf-8'))
        except (OSError, ValueError):
            summary = {}
        summary['idle_probe'] = probes[cell]
        if owner_back:
            summary['incomplete'] = f'the owner came to the PC during the cell: {after}'
            for v in summary.values():
                if isinstance(v, dict) and 'complete' in v:
                    v['complete'] = False
            summary['complete'] = False
        write(path, summary)
        write(os.path.join(out, 'probes.json'), probes)
        print(cell, 'probe', json.dumps(probes[cell]), flush=True)
        if owner_back:
            owed = (old + new)[(old + new).index(cell):]
            write(os.path.join(out, 'stopped.json'), dict(reason=after, owed=owed))
            print('STOPPED, owed:', owed, flush=True)
            return 1
    print('DONE', time.strftime('%Y-%m-%d %H:%M:%S'), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
