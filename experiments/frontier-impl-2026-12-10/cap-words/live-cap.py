"""Copied by the lane after the review from ../cap-words-review/live-cap.py (88cde41f0); the only
change: the plane is seen in the new words ("planes from N on") as well as the old.

Review of lane cap-words: the cap's words on a real desktop against the real headless host at a
real cap, and what reading the run's journal costs the capture client's thread.

The real `strehl-capture-headless --demo` on a free scratch port with one host hold (`Heating`,
`route: command`, `on: host`, the hold fixture: a state file), `settle_s: 0`, `max_minutes: 1`; the
real desktop launched headless by `scripts/strehl-control.py launch --capture` on scratch Capture
settings, catalog and LOCALAPPDATA. The desktop reaches the host through a small logging proxy on
another scratch port, which records the time of each `GET /api/state` the desktop's capture client
makes: the gaps between them are the client thread's read gaps. The desktop's receiver settings are
scratch files: `receiver.runs.json` names the run folders the desktop reads (the host's own live run
folder, or a copy of a large journal that this script grows). No receiver runs.

Phases: (1) the plan view before Start (cap lines); (2) Start, the host's row `ended: cap`, when the
desktop's words say so and when they name the plane; (3) with the capped row standing and the stack in
flight, the in-progress run pointed at a grown 2.6 MB journal: the client's read gaps for 40 s with the
words on, then a second desktop with `STREHL_CAP_WORDS=off` for 40 s.

usage: python -I -B live-cap.py --bin <bins> --exe <desktop exe> --out <scratch> --journal <events.jsonl>
"""
import argparse, http.server, importlib.util, json, os, shutil, socketserver, subprocess, sys, threading, time
import urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ec', os.path.join(HERE, '..', 'hold-close', 'e2e-close.py'))
ec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ec)
sess = ec.sess
Host, fixture_entry, read, now_ms = sess.Host, sess.fixture_entry, sess.read, sess.now_ms
named, events, runs_of = sess.named, sess.events, sess.runs_of
CTL = ec.CTL


class Proxy:
    """Forwards every request to the host; logs the time of each GET /api/state."""

    def __init__(self, target):
        self.target, self.reads, self.lock = target, [], threading.Lock()
        outer = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def fwd(self, method):
                if method == 'GET' and self.path.startswith('/api/state'):
                    with outer.lock:
                        outer.reads.append(time.perf_counter())
                n = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(n) if n else None
                req = urllib.request.Request(outer.target + self.path, data=body, method=method)
                for k in ('Authorization', 'Content-Type'):
                    if self.headers.get(k):
                        req.add_header(k, self.headers[k])
                try:
                    r = urllib.request.urlopen(req, timeout=30)
                    code, data, ctype = r.status, r.read(), r.headers.get('Content-Type')
                except urllib.error.HTTPError as e:
                    code, data, ctype = e.code, e.read(), e.headers.get('Content-Type')
                self.send_response(code)
                if ctype:
                    self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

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
        g = [b - a for a, b in zip(t, t[1:])]
        g.sort()
        return dict(reads=len(t), max_ms=round(max(g) * 1000) if g else None,
                    p99_ms=round(g[int(len(g) * 0.99)] * 1000) if g else None,
                    median_ms=round(g[len(g) // 2] * 1000) if g else None)


def desktop(exe, out, desk, name, env=None):
    return ec.Desktop(exe, out, desk, name, gui=False, env=env)


def plan_view(d):
    code, v = d.ctl('plan-view')
    return ((v.get('data') or {}).get('plan_view') or {}) if isinstance(v, dict) else {}


def register(desk, folder):
    with open(os.path.join(desk, 'receiver.runs.json'), 'w') as f:
        json.dump({'run': folder}, f)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--exe', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--journal', required=True)
    args = a.parse_args()
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    bins, exe = os.path.abspath(args.bin), os.path.abspath(args.exe)
    desk = os.path.join(out, 'desktop')
    os.makedirs(desk, exist_ok=True)
    st = os.path.join(desk, 'fixture')
    e = fixture_entry(bins, 'Heating', st)
    e.update(settle_s=0, max_minutes=1, on_fail='continue')
    h = Host(bins, os.path.join(out, 'host'), [e], 'helper')
    h.start()
    proxy = Proxy(h.url())
    with open(os.path.join(desk, 'receiver.json'), 'w') as f:
        json.dump({}, f)
    register(desk, os.path.join(desk, 'none'))
    with open(os.path.join(desk, 'capture.json'), 'w') as f:
        json.dump({'controller': proxy.url(), 'pairing_key': h.key,
                   'receiver_config': os.path.join(desk, 'receiver.json')}, f)
    r = {}
    d1 = d2 = None
    grow_stop = threading.Event()
    try:
        d1 = desktop(exe, out, desk, 'on')
        time.sleep(4)
        # (1) The plan before Start: 1500 planes.
        h.command({'op': 'connect'})
        s = h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'], 60)
        here = s['position']
        h.command({'op': 'mark', 'start': True})
        h.command({'op': 'focus', 'target': here + 1499})
        h.until('moved', lambda s: s['position'] == here + 1499 and s['phase'] == 'ready' and not s['busy'], 120)
        h.command({'op': 'mark', 'start': False})
        time.sleep(3)
        pv = plan_view(d1)
        r['before_start'] = dict(caps=(pv.get('holds') or {}).get('caps'), host_caps=h.state()['holds']['plan'].get('caps'))
        # (2) Start; register the host's live run folder; watch the words.
        before = h.state()['sequence_id']
        t_start = now_ms()
        h.command({'op': 'start'})
        h.until('running', lambda s: s['sequence_id'] > before, 60)
        run = None
        end = time.time() + 30
        while run is None and time.time() < end:
            rs = runs_of(h)
            run = rs[-1] if rs else None
            time.sleep(0.2)
        register(desk, run)
        r['run'] = os.path.basename(run or '')
        seen_cap = seen_words = seen_plane = None
        host_row = None
        end = time.time() + 240
        while time.time() < end and seen_plane is None:
            row = sess.row(h) or {}
            if seen_cap is None and row.get('ended') == 'cap':
                seen_cap, host_row = now_ms(), row
            held = (plan_view(d1).get('holds') or {}).get('held') or []
            line = next((x for x in held if 'Heating' in x), None)
            if seen_cap and seen_words is None and line and 'cap' in line:
                seen_words = (now_ms(), line)
            if seen_cap and line and ('from plane' in line or 'planes from' in line):
                seen_plane = (now_ms(), line)
            time.sleep(0.25)
        ev = events(run)
        marks = [x['data'] for x in named(ev, 'hold_marked')]
        r['at_cap'] = dict(
            start_to_cap_seen_ms=(seen_cap - t_start) if seen_cap else None,
            host_row={k: host_row.get(k) for k in ('state', 'ended', 'until_unix_ms', 'released_at_unix_ms')} if host_row else None,
            words_after_row_ms=(seen_words[0] - seen_cap) if seen_words else None, words=seen_words[1] if seen_words else None,
            plane_after_row_ms=(seen_plane[0] - seen_cap) if seen_plane else None, plane_words=seen_plane[1] if seen_plane else None,
            journal_marks=marks, phase=h.state()['phase'], message=h.state().get('message'))
        # (3) The client's read gaps, a grown 2.6 MB journal in flight, words on then off.
        big = os.path.join(out, 'big')
        os.makedirs(big, exist_ok=True)
        shutil.copyfile(args.journal, os.path.join(big, 'events.jsonl'))

        def grow():
            i = 0
            while not grow_stop.is_set():
                with open(os.path.join(big, 'events.jsonl'), 'a') as f:
                    f.write(json.dumps({'event': 'review_grow', 'sequence': i, 'unix_ms': now_ms()}) + '\n')
                i += 1
                time.sleep(0.5)
        threading.Thread(target=grow, daemon=True).start()
        r['capped_row_during_gaps'] = (sess.row(h) or {}).get('ended')
        r['phase_during_gaps'] = h.state()['phase']
        for label, dk in (('on_own_run', None),):
            pass
        # On: the in-progress run is the grown journal.
        register(desk, big)
        time.sleep(4)
        t0 = time.perf_counter()
        time.sleep(40)
        r['gaps_on'] = proxy.gaps(t0, time.perf_counter())
        r['phase_after_on'] = h.state()['phase']
        r['row_after_on'] = (sess.row(h) or {}).get('ended')
        d1.ctl('shutdown')
        d1.gone(60)
        # Off: a second desktop on the same settings with the switch off.
        d2 = desktop(exe, out, desk, 'off', env={'STREHL_CAP_WORDS': 'off'})
        time.sleep(8)
        t0 = time.perf_counter()
        time.sleep(40)
        r['gaps_off'] = proxy.gaps(t0, time.perf_counter())
        r['phase_after_off'] = h.state()['phase']
        r['row_after_off'] = (sess.row(h) or {}).get('ended')
        held_off = (plan_view(d2).get('holds') or {}).get('held')
        r['held_words_off'] = held_off
        r['big_bytes'] = os.path.getsize(os.path.join(big, 'events.jsonl'))
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        return r
    finally:
        grow_stop.set()
        try:
            h.command({'op': 'stop'})
        except Exception:
            pass
        for d in (d1, d2):
            if d is not None and d.proc.poll() is None:
                d.ctl('shutdown')
                if not d.gone(60):
                    d.kill()
        h.kill()
        proxy.server.shutdown()
        print(json.dumps(r), flush=True)


if __name__ == '__main__':
    main()
