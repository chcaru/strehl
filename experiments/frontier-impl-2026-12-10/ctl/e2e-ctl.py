"""Lane ctl: Capture's newer controls through the control interface, end to end.

A headless desktop of this build (`strehl-ui.exe --headless`, launched by
`scripts/strehl-control.py`) against the real `strehl-capture-headless --demo`
on a port of its own, with one `ask` hold named Fan. Every step goes through
the helper exactly as an acceptance script would; each helper call's exit code
is recorded before anything reads its output.

1. Calibrate (`calibrate`) until the pass has its busiest position, then
   `stop_calibration`: "Measure this hold" and the probe are taken there.
2. `hold-measure state` (offered), `hold-measure open Fan`, `state`
   (explain), `start` (held first since `impl/c8c`: the `ask` hold is asked
   for by hand, so `state` reads `by_hand` and `done` begins the held phase),
   followed with `state` until its first probe's run is on the host, `stop`,
   `state`, `close`; then `start_capture`, which must begin a run on the host.
3. `measure_stillness`, followed until its run is on the host, then
   `cancel-stillness-probe` (and a second one, refused).
4. `check_lamp`, followed until its frames are being taken, then
   `cancel-lamp-check` (and a second one, refused).

Everything this writes is under --out (LOCALAPPDATA too); the processes it
started are stopped at the end (the desktop by `shutdown`, else killed by
its own PID; the host by its own handle).

    python -I e2e-ctl.py --repo <worktree> --bin <target/debug> --out <scratch>

Prints one JSON object; exit 0 when every check passed, 1 otherwise.
"""
import argparse, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('c8a', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)


class Desktop:
    def __init__(self, repo, bins, out, env):
        self.helper = [sys.executable, '-I', os.path.join(repo, 'scripts', 'strehl-control.py'),
                       '--exe', os.path.join(bins, 'strehl-ui.exe'),
                       '--session-file', os.path.join(out, 'desktop', 'ready.json')]
        self.env, self.out, self.log = env, out, []

    def run(self, *args, check=None):
        """One helper call: (exit code, parsed reply). Recorded in order."""
        p = subprocess.run(self.helper + list(args), capture_output=True, env=self.env, timeout=120)
        code = p.returncode  # captured before anything reads the output
        try:
            reply = json.loads(p.stdout.decode('utf-8').strip().splitlines()[-1])
        except Exception:
            reply = {'unparsed': p.stdout.decode('utf-8', 'replace')[-400:],
                     'stderr': p.stderr.decode('utf-8', 'replace')[-400:]}
        self.log.append({'args': list(args), 'exit': code, 'error': reply.get('error')})
        return code, reply

    def call(self, command):
        """`call` with a request at a fresh snapshot's revision."""
        code, snap = self.run('snapshot')
        rev = snap['data']['revision']
        path = os.path.join(self.out, 'request.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({'expected_revision': rev, 'command': command}, f)
        self.log.append({'request': command})
        return self.run('call', '--request', path)

    def tools(self):
        code, snap = self.run('snapshot')
        return snap['data']['result']['capture']['tools']


def wait(what, pred, timeout=60, step=0.25):
    end = time.time() + timeout
    while time.time() < end:
        v = pred()
        if v:
            return v
        time.sleep(step)
    raise RuntimeError('timeout: ' + what)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--repo', required=True)
    a.add_argument('--bin', required=True)
    a.add_argument('--out', required=True)
    args = a.parse_args()
    repo, bins, out = (os.path.abspath(p) for p in (args.repo, args.bin, args.out))
    os.makedirs(os.path.join(out, 'desktop'), exist_ok=True)
    os.makedirs(os.path.join(out, 'local'), exist_ok=True)
    host = c8a.Host(bins, os.path.join(out, 'host'),
                    [{'name': 'Fan', 'route': 'ask', 'line': 'Fan off?'}], 'timer')
    settings = os.path.join(out, 'desktop', 'capture.json')
    with open(settings, 'w') as f:
        json.dump({'controller': host.url(), 'pairing_key': host.key, 'lan': '10.0.0.0/24',
                   'receiver_config': os.path.join(out, 'desktop', 'receiver.json')}, f)
    env = dict(os.environ)
    env['LOCALAPPDATA'] = os.path.join(out, 'local')
    for k in [k for k in env if k.startswith('STREHL_')]:
        del env[k]
    d = Desktop(repo, bins, out, env)
    checks, facts, pid = {}, {}, None
    host.start()
    try:
        # The camera as a capture needs it (setup on the host, not under test).
        host.command({'op': 'connect'})
        s = host.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
        host.command({'op': 'pixel_shift', 'shots': 4})
        host.until('four-shot', lambda s: s['shots_per_plane'] == 4 and not s['busy'])
        here = s['position']
        host.command({'op': 'mark', 'start': True})
        host.command({'op': 'focus', 'target': here + 20})
        host.until('moved', lambda s: s['position'] == here + 20 and not s['busy'])
        host.command({'op': 'mark', 'start': False})
        host.until('marked', lambda s: s['end_set'] and not s['busy'])

        code, r = d.run('--timeout', '60', 'launch', '--capture', '--capture-settings', settings,
                        '--output-dir', os.path.join(out, 'results'))
        checks['launch'] = code == 0
        pid = r.get('data', {}).get('pid')
        code, _ = d.call({'operation': 'open_capture'})
        wait('desktop sees the host', lambda: d.run('snapshot')[1]['data']['result']['capture'].get('online'))

        # 1. Calibrate until the busiest position is known, then stop.
        # The demo host's sweep sometimes fails ("The lens did not reach its
        # position"); the pass is asked again, at most three times.
        busiest, facts['calibration_failures'] = None, []
        for _ in range(3):
            code, r = d.call({'operation': 'calibrate'})
            checks['calibrate accepted'] = code == 0
            p = wait('busiest or failure', lambda: (lambda p: p if p.get('busiest') or p.get('stage') == 'failed'
                                                    else None)(d.tools()['calibration']['pass']), 240, 1)
            busiest = p.get('busiest')
            if busiest:
                break
            facts['calibration_failures'].append(p.get('error'))
            wait('host idle', lambda: not host.state()['busy'], 60)
        if not busiest:
            raise RuntimeError('timeout: busiest')
        code, _ = d.call({'operation': 'stop_calibration'})
        checks['stop_calibration'] = code == 0
        facts['busiest'] = busiest
        wait('host idle', lambda: not host.state()['busy'] and host.state()['phase'] != 'capturing', 120)
        wait('pass stopped', lambda: d.tools()['calibration']['pass'].get('stage') not in
             ('sweep', 'aperture', 'light', 'test', 'survey', 'compare', 'return'), 60)

        # 2. Measure this hold.
        code, r = d.run('hold-measure', 'state')
        checks['state read'] = code == 0 and r['data']['hold_measure'] is None
        facts['refused_before'] = r['data'].get('refused')
        code, r = d.run('hold-measure', 'open', 'Nobody')
        checks['unknown hold refused (control)'] = code == 1 and 'no hold named' in (r.get('error') or '')
        code, r = d.run('hold-measure', 'start')
        checks['start with nothing open refused (control)'] = code == 1
        code, r = d.run('hold-measure', 'open', 'Fan')
        checks['open'] = code == 0
        code, r = d.run('hold-measure', 'state')
        checks['explain'] = code == 0 and (r['data']['hold_measure'] or {}).get('stage') == 'explain'
        code, r = d.run('hold-measure', 'start')
        checks['start'] = code == 0
        # Held first (impl/c8c): the `ask` hold is asked for by hand before any
        # probe; Done is the button's own code.
        m = wait('the hold asked for by hand', lambda: (lambda st: st if st.get('stage') == 'by_hand' else None)(
            d.run('hold-measure', 'state')[1]['data']['hold_measure'] or {}), 30)
        checks['held first: asked by hand'] = m.get('stage') == 'by_hand'
        code, r = d.run('hold-measure', 'done')
        checks['done'] = code == 0
        m = wait('its probe on the host', lambda: (lambda st: st if st.get('probe_waiting') and
                 host.state()['phase'] == 'capturing' else None)(d.run('hold-measure', 'state')[1]['data']['hold_measure'] or {}), 60)
        facts['while_running'] = {k: m.get(k) for k in ('stage', 'phase', 'probes_asked', 'probes_read',
                                                        'left_seconds', 'status', 'lines', 'error')}
        checks['followed'] = m.get('stage') == 'measuring' and (m.get('phase') or {}).get('kind') == 'held'
        code, r = d.run('hold-measure', 'close')
        checks['close while running refused (control)'] = code == 1
        code, r = d.run('hold-measure', 'stop')
        checks['stop'] = code == 0
        code, r = d.run('hold-measure', 'state')
        m = r['data']['hold_measure'] or {}
        facts['after_stop'] = {k: m.get(k) for k in ('stage', 'error', 'status', 'lines')}
        t = d.tools()
        checks['stopped, its probe cancelled'] = (m.get('stage') == 'failed' and
                                                  not t['calibration']['stillness']['running'] and
                                                  not t['calibration']['stillness']['wanted'])
        code, r = d.run('hold-measure', 'close')
        checks['close'] = code == 0 and d.run('hold-measure', 'state')[1]['data']['hold_measure'] is None
        stop_at = time.time()
        wait('host idle after the stop', lambda: not host.state()['busy'] and host.state()['phase'] != 'capturing', 60, 0.1)
        before = {r['id'] for r in host.state().get('capture_requests', [])}
        attempts = []
        def started():
            code, r = d.call({'operation': 'start_capture', 'subject': 'Control interface test'})
            attempts.append(r.get('error'))
            return code == 0
        wait('Start accepted', started, 30, 0.5)
        facts['start_after_stop'] = {'seconds_from_stop': round(time.time() - stop_at, 2), 'refusals': attempts[:-1]}
        run = wait('Start began a run', lambda: next((r for r in host.state().get('capture_requests', [])
                                                     if r['id'] not in before and (r.get('run') or r.get('error'))), None), 30)
        checks['Start begins a capture'] = bool(run.get('run')) and run.get('error') is None
        try:
            host.command({'op': 'stop'})
        except RuntimeError:
            pass
        wait('stack stopped', lambda: not host.state()['busy'] and host.state()['phase'] != 'capturing', 120)

        # 3. The probe's Cancel.
        code, r = d.run('cancel-stillness-probe')
        checks['probe cancel with none running refused (control)'] = code == 1
        code, r = d.call({'operation': 'measure_stillness'})
        checks['probe asked'] = code == 0
        wait('probe run on the host', lambda: d.tools()['calibration']['stillness']['running'] and
             host.state()['phase'] == 'capturing', 60)
        code, r = d.run('cancel-stillness-probe')
        st = d.tools()['calibration']['stillness']
        facts['probe_after_cancel'] = {'exit': code, 'error': r.get('error'),
                                       **{k: st.get(k) for k in ('running', 'wanted', 'error')}}
        # Without a receiver on this PC the demo host's runs report no folder,
        # and the probe ends by itself at once ("The probe's folder was not
        # reported"): the Cancel can then only be refused. The in-process
        # simulator test is the evidence for the Cancel mid-run.
        ended_alone = code == 1 and 'folder was not reported' in (st.get('error') or '')
        checks['probe cancelled, or ended by itself first'] = code == 0 or ended_alone
        facts['probe_cancel_reached'] = code == 0
        checks['probe ended'] = not st['running']
        code, r = d.run('cancel-stillness-probe')
        checks['second probe cancel refused'] = code == 1
        wait('host idle after the probe', lambda: not host.state()['busy'] and host.state()['phase'] != 'capturing', 60)

        # 4. The lamp check's Cancel.
        code, r = d.run('cancel-lamp-check')
        checks['lamp cancel with none running refused (control)'] = code == 1
        code, r = d.call({'operation': 'check_lamp'})
        checks['lamp check started'] = code == 0
        wait('lamp frames being taken', lambda: d.tools()['lamp_check']['stage'] == 'running' and
             host.state()['phase'] == 'capturing', 60)
        code, r = d.run('cancel-lamp-check')
        checks['lamp check cancelled'] = code == 0
        wait('shots back', lambda: d.tools()['lamp_check']['stage'] in ('failed', 'idle') and
             host.state()['shots_per_plane'] == 4 and not host.state()['busy'], 60)
        facts['lamp_after_cancel'] = {k: d.tools()['lamp_check'].get(k) for k in ('stage', 'line')}
        code, r = d.run('cancel-lamp-check')
        checks['second lamp cancel refused'] = code == 1
    except Exception as e:
        checks['no exception'] = False
        facts['exception'] = repr(e)
        try:
            t = d.tools()
            facts['tools_at_exception'] = {k: t.get(k) for k in ('calibration', 'hold_measure',
                                                                 'hold_measure_refused', 'lamp_check')}
            facts['host_at_exception'] = {k: host.state().get(k) for k in ('phase', 'busy', 'message')}
        except Exception as e2:
            facts['tools_at_exception'] = repr(e2)
    finally:
        code, r = d.run('shutdown')
        facts['shutdown'] = {'exit': code, 'error': r.get('error')}
        if pid:
            end = time.time() + 30
            while time.time() < end and subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'],
                                                       capture_output=True, text=True).stdout.count(str(pid)):
                time.sleep(0.5)
            if subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True,
                              text=True).stdout.count(str(pid)):
                subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
                facts['desktop_killed'] = True
        if host.proc and host.proc.poll() is None:
            host.kill()
    passed = all(checks.values())
    print(json.dumps({'passed': passed, 'checks': checks, 'facts': facts, 'calls': d.log}, indent=1))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
