"""Lane capture-fixes, defect 2, on the real demo host process.

Runs `strehl-capture-headless --demo` (simulated camera, scratch configuration and holds file,
loopback only) with the owner's kind of hold: `Heating`, a command run by a desktop, `stop` if it
fails. No desktop is connected. The camera's warm-up is on and asked to be waited out. Start is
sent as the phone page sends it.

Expected: HTTP 409 at once with the reason, no run folder, the host still ready (no warm-up).
Control: the same host and plan with the hold switched off: Start is taken and the warm-up
begins; it is then stopped.

usage: python e2e-start.py --bin <target/debug> --out <scratch folder>
Prints one JSON line per step; exits 1 if any expectation fails.
"""
import argparse, json, os, secrets, socket, subprocess, sys, time, urllib.error, urllib.request

EXE = '.exe' if os.name == 'nt' else ''


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


class Host:
    def __init__(self, bins, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self.port, self.key = free_port(), secrets.token_hex(24)
        self.journals = os.path.join(folder, 'journals')
        cfg = dict(bind=f'127.0.0.1:{self.port}', pairing_key=self.key, bridge='',
                   journal_directory=self.journals,
                   transfer=dict(receiver='http://127.0.0.1:9', key='unused', lan='10.0.0.0/24',
                                 ram_directory=os.path.join(folder, 'ram'),
                                 state_directory=os.path.join(folder, 'state')),
                   holds=os.path.join(folder, 'holds.json'))
        with open(os.path.join(folder, 'headless.json'), 'w') as f: json.dump(cfg, f)
        with open(os.path.join(folder, 'holds.json'), 'w') as f:
            json.dump({'watchdog': 'timer', 'holds': [
                {'name': 'Heating', 'route': 'command', 'on': 'desktop', 'settle_s': 120,
                 'max_minutes': 90}]}, f, indent=1)
        self.argv = [os.path.join(bins, 'strehl-capture-headless' + EXE), '--config',
                     os.path.join(folder, 'headless.json'), '--demo']

    def start(self):
        log = open(os.path.join(self.folder, 'host.log'), 'ab')
        self.proc = subprocess.Popen(self.argv, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
        end = time.time() + 20
        while time.time() < end and self.proc.poll() is None:
            try:
                self.state(); return
            except Exception:
                time.sleep(0.1)
        self.stop()
        raise RuntimeError(f'host did not start (exit {self.proc.returncode})')

    def state(self):
        r = urllib.request.Request(f'http://127.0.0.1:{self.port}/api/state',
                                   headers={'Authorization': 'Bearer ' + self.key})
        return json.load(urllib.request.urlopen(r, timeout=3))

    def command(self, op):
        """(HTTP status, body) of one command."""
        s = self.state()
        body = dict(id=secrets.token_hex(8), camera_revision=s['camera_revision'],
                    plan_revision=s['plan_revision'], sequence_id=s['sequence_id'], command=op)
        r = urllib.request.Request(f'http://127.0.0.1:{self.port}/api/command',
                                   data=json.dumps(body).encode(), method='POST',
                                   headers={'Authorization': 'Bearer ' + self.key,
                                            'Content-Type': 'application/json'})
        try:
            resp = urllib.request.urlopen(r, timeout=30)
            return resp.status, json.load(resp)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or '{}')

    def until(self, what, pred, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            s = self.state()
            if pred(s): return s
            time.sleep(0.05)
        raise RuntimeError(f'timeout: {what}: {s.get("phase")} {s.get("message")}')

    def stop(self):
        self.proc.kill(); self.proc.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bin', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    host = Host(a.bin, a.out)
    host.start()
    print(json.dumps({'step': 'host', 'pid': host.proc.pid, 'port': host.port, 'demo': host.state()['demo']}))
    ok = True
    try:
        host.command({'op': 'connect'})
        s = host.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
        here = s['position']
        host.command({'op': 'mark', 'start': True})
        host.command({'op': 'focus', 'target': here + 4})
        host.until('moved', lambda s: s['position'] == here + 4 and s['phase'] == 'ready' and not s['busy'])
        host.command({'op': 'mark', 'start': False})
        host.command({'op': 'camera_warm_up', 'rule': {'mode': 'rate', 'max_rate_px_min': 0.2, 'minutes': 15.0,
                                                       'max_wait_min': 20.0}})
        host.command({'op': 'warm_up_wait', 'wait': True})
        entry = host.state()['holds']['entries'][0]
        print(json.dumps({'step': 'hold', 'name': entry['name'], 'desktop_connected': entry.get('desktop_connected'),
                          'warnings': host.state()['holds'].get('schedule_warnings')}))
        t0 = time.time()
        code, body = host.command({'op': 'start'})
        took = time.time() - t0
        s = host.state()
        runs = os.listdir(host.journals) if os.path.isdir(host.journals) else []
        refused = dict(step='start, no desktop', status=code, error=body.get('error'), seconds=round(took, 3),
                       phase=s['phase'], starting=s.get('starting'), run_folders=len(runs), message=s['message'])
        print(json.dumps(refused))
        ok &= code == 409 and 'Heating: no desktop that runs this hold is connected' in (body.get('error') or '')
        ok &= s['phase'] == 'ready' and not runs
        # The control: the hold switched off, the same Start is taken and the warm-up begins.
        host.command({'op': 'hold_enable', 'name': 'Heating', 'enabled': False})
        code, body = host.command({'op': 'start'})
        s = host.until('warming', lambda s: (s.get('starting') or {}).get('stage') == 'camera', timeout=20)
        print(json.dumps({'step': 'start, hold off', 'status': code, 'phase': s['phase'],
                          'starting': s['starting']['stage'], 'message': s['message']}))
        ok &= code == 200
        host.command({'op': 'stop'})
        s = host.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'])
        print(json.dumps({'step': 'stopped', 'phase': s['phase'], 'message': s['message']}))
    finally:
        host.stop()
        print(json.dumps({'step': 'host stopped', 'pid': host.proc.pid, 'returncode': host.proc.returncode}))
    print(json.dumps({'ok': bool(ok)}))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
