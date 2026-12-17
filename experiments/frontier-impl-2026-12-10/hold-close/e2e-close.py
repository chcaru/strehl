"""Lane hold-close, process level: the real desktop closed (or killed) while its
desktop hold is kept for the next stack, and the next Start after it.

The real `strehl-capture-headless --demo` on a scratch port, the hold fixture
(a file, never an appliance), and the real desktop launched through
`scripts/strehl-control.py` with scratch Capture settings, catalog and
`LOCALAPPDATA`. Session-hold's harness (`../session-hold/e2e-round2.py`) is
reused. The test desktop's own window is found by its process id and image
path and sent WM_CLOSE, as the owner's close button does; nothing else is
touched. A killed desktop is ended with TerminateProcess by its own id.

usage: python -I -B e2e-close.py --bin <host bins> --exe <desktop exe> --out <scratch>
                                 [--only NAME ...]
Prints one JSON line per scenario; exits 1 if any fails.
"""
import argparse, ctypes, ctypes.wintypes as wt, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('r2', os.path.join(HERE, '..', 'session-hold', 'e2e-round2.py'))
r2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r2)
sess, e2e = r2.sess, r2.e2e
Host, fixture_entry, read, now_ms = sess.Host, sess.fixture_entry, sess.read, sess.now_ms
named, events, runs_of, row, wait, stack = sess.named, sess.events, sess.runs_of, sess.row, sess.wait, sess.stack
CTL = r2.CTL
SETTLE_S = 90

user32 = r2.user32
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
WM_CLOSE = 0x10


def main_window(pid, exe):
    """The visible top-level window titled Strehl of process `pid`, whose image must be `exe`."""
    if r2.image_of(pid) != os.path.normcase(os.path.abspath(exe)):
        return None
    found = []

    def each(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd):
            cls = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, cls, 64)
            title = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, title, 256)
            if cls.value not in ('StrehlHoldNotice', 'IME') and title.value == 'Strehl':
                found.append(hwnd)
        return True
    user32.EnumWindows(r2.WNDENUMPROC(each), 0)
    return found[0] if len(found) == 1 else None


class Desktop:
    """One test desktop on the scratch settings `desk/capture.json`."""

    def __init__(self, exe, out, desk, name, gui, env=None):
        self.exe, self.gui = exe, gui
        self.session = os.path.join(out, name + '-session.json')
        local = os.path.join(desk, name + '-local')
        os.makedirs(local, exist_ok=True)
        self.env = dict(os.environ, LOCALAPPDATA=local, **(env or {}))
        argv = [sys.executable, '-I', CTL, '--exe', exe, '--session-file', self.session, '--timeout', '120',
                'launch', '--capture', '--capture-settings', os.path.join(desk, 'capture.json'),
                '--catalog', os.path.join(desk, name + '-catalog.json'), '--wait'] + (['--gui'] if gui else [])
        self.proc = subprocess.Popen(argv, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        line = self.proc.stdout.readline()
        self.pid = json.loads(line)['data']['pid']
        self.log = self.session + '.log'

    def ctl(self, *args):
        p = subprocess.run([sys.executable, '-I', CTL, '--exe', self.exe, '--session-file', self.session] + list(args),
                           capture_output=True, text=True, env=self.env)
        try:
            return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return p.returncode, p.stdout + p.stderr

    def holds_view(self):
        code, view = self.ctl('plan-view')
        if isinstance(view, dict):
            return ((view.get('data') or {}).get('plan_view') or {}).get('holds')
        return view

    def close_window(self):
        w = None
        end = time.time() + 20
        while time.time() < end and w is None:
            w = main_window(self.pid, self.exe)
            if w is None:
                time.sleep(0.2)
        if w is None:
            return False
        return bool(user32.PostMessageW(w, WM_CLOSE, 0, 0))

    def kill(self):
        """TerminateProcess of this test desktop only (its image checked first)."""
        if r2.image_of(self.pid) != os.path.normcase(os.path.abspath(self.exe)):
            return False
        subprocess.run(['taskkill', '/PID', str(self.pid), '/F'], capture_output=True)
        return True

    def gone(self, timeout):
        try:
            self.proc.wait(timeout=timeout)
            return True
        except subprocess.TimeoutExpired:
            return False

    def stop(self):
        if self.proc.poll() is None:
            if not self.gui:
                self.ctl('shutdown')
            elif self.close_window():
                pass
            if not self.gone(60):
                self.kill()
                self.gone(10)

    def log_lines(self, what):
        return [l.strip() for l in read(self.log).splitlines() if what in l]


def setup(bins, out, name):
    desk = os.path.join(out, name + '-desktop')
    os.makedirs(desk, exist_ok=True)
    st = os.path.join(desk, 'fixture')
    e = fixture_entry(bins, 'Heating', st)
    with open(os.path.join(desk, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name='Heating', hold=e['hold'], release=e['release'], check=e['check'],
                                  timeout_s=10)]}, f)
    h = Host(bins, os.path.join(out, name + '-host'),
             [dict(name='Heating', route='command', on='desktop', on_fail='stop', settle_s=SETTLE_S)], 'helper')
    h.start()
    with open(os.path.join(desk, 'capture.json'), 'w') as f:
        json.dump({'controller': h.url(), 'pairing_key': h.key,
                   'receiver_config': os.path.join(desk, 'receiver.json')}, f)
    return h, desk, st


def connected(h, timeout=120):
    h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), timeout)


def alerts(h):
    return [a.get('message') for a in h.state()['holds'].get('alerts') or []]


def watch_row(h, seconds):
    """The Heating row's (state, ended) each time it changes, for `seconds`, with ms from now."""
    t0, seen, last = now_ms(), [], None
    while now_ms() - t0 < seconds * 1000:
        r = row(h) or {}
        cur = (r.get('state'), r.get('ended'), len(alerts(h)))
        if cur != last:
            seen.append(dict(ms=now_ms() - t0, state=cur[0], ended=cur[1], alerts=cur[2]))
            last = cur
        time.sleep(0.25)
    return seen


def next_stack(h, exe, out, desk, name):
    """A second desktop on the same settings; its words before Start; a Start; what the journal says."""
    d2 = Desktop(exe, out, desk, name + '-d2', gui=False)
    try:
        connected(h)
        time.sleep(2)
        words = d2.holds_view()
        alerts_before = alerts(h)
        # The Start, and the alerts seen while it runs (and the desktop's words once).
        before = h.state()['sequence_id']
        h.command({'op': 'start'})
        seen, words_during, t0 = [], None, time.time()
        while True:
            s = h.state()
            for m in alerts(h):
                if m not in seen:
                    seen.append(m)
            if words_during is None and time.time() - t0 > 8:
                words_during = d2.holds_view()
            if s['sequence_id'] > before and s['phase'] in ('complete', 'stopped', 'fault') and not s['busy']:
                break
            if time.time() - t0 > 400:
                raise RuntimeError('timeout: the next stack')
            time.sleep(0.25)
        ev = events(runs_of(h)[-1])
        applied = named(ev, 'hold_applied')
        res = dict(phase=s['phase'], words_before=words, alerts_before=alerts_before,
                   alerts_during=seen, words_during=words_during,
                   adopted=applied[0]['data'].get('adopted') if applied else None,
                   marks=[x['data'] for x in named(ev, 'hold_marked')],
                   kept=bool(named(ev, 'hold_kept')),
                   released=[x['data'].get('ended') for x in named(ev, 'hold_released')],
                   settle_ms=sess.settle_ms(ev), alerts_after=alerts(h))
        return res, d2
    except Exception:
        d2.stop()
        raise


def finish(h, desk, desktops):
    for d in desktops:
        if d is not None:
            d.stop()
    sess.kill_helpers(desk)
    h.kill()


def close_case(bins, exe, out, name, how, fail_release=False, env=None):
    """`how`: window (WM_CLOSE to the desktop's own window), shutdown (the control
    interface, headless) or kill (TerminateProcess). `env`: added to the first desktop's."""
    h, desk, st = setup(bins, out, name)
    r = dict(scenario=name, how=how, fail_release=fail_release, env=env)
    d1 = d2 = None
    try:
        d1 = Desktop(exe, out, desk, name + '-d1', gui=(how == 'window'), env=env)
        connected(h)
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3), 400)
        r['stack1'] = dict(phase=s['phase'], kept=bool(named(e1, 'hold_kept')), fixture=read(st))
        if fail_release:
            with open(st + '.fail-release', 'w') as f:
                f.write('always')
        time.sleep(2)
        t = now_ms()
        if how == 'window':
            r['posted'] = d1.close_window()
        elif how == 'shutdown':
            r['shutdown'] = d1.ctl('shutdown')[0]
        else:
            r['killed'] = d1.kill()
        r['exited'] = d1.gone(60)
        r['exit_ms'] = now_ms() - t
        r['exit_code'] = d1.proc.returncode
        r['rows'] = watch_row(h, 22)
        rel = sess.released_at(st)
        r['fixture'] = read(st)
        r['released_after_close_ms'] = (rel - t) if rel and rel >= t else None
        r['desktop_log'] = d1.log_lines('hold close')
        r['alerts_after_close'] = alerts(h)
        if fail_release:
            # The appliance is held; the old desktop's helper keeps trying. The next
            # stack is still shot, as the owner would.
            pass
        r['next'], d2 = next_stack(h, exe, out, desk, name)
        r['journal_leaks'] = e2e.journal_clean(h.folder)
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        return r
    finally:
        finish(h, desk, [d1, d2])
        for p in (st + '.fail-release',):
            if os.path.exists(p):
                os.remove(p)


def clean_ok(r):
    """The behaviour this lane builds: confirmed released, no alert, the next stack plain."""
    last = (r.get('rows') or [{}])[-1]
    n = r.get('next') or {}
    return (r.get('stack1', {}).get('kept') and r.get('exited') and r.get('fixture') == 'released'
            and r.get('released_after_close_ms') is not None
            and last.get('state') == 'released' and last.get('ended') == 'by_hand'
            and not any(x['state'] == 'unknown' for x in r.get('rows') or [])
            and not r.get('alerts_after_close') and not n.get('alerts_before') and not n.get('alerts_during')
            and n.get('phase') == 'complete' and not n.get('marks') and n.get('kept')
            and not n.get('adopted') and (n.get('settle_ms') or 0) >= SETTLE_S * 1000
            and not r.get('journal_leaks'))


def lost_ok(r):
    """As designed for a desktop lost: released by its watchdog, the row unknown,
    an alert at the next Start, that stack marked over_unsettled and not kept."""
    n = r.get('next') or {}
    return (r.get('stack1', {}).get('kept') and r.get('exited')
            and any(x['state'] == 'unknown' for x in r.get('rows') or []) and n.get('alerts_during')
            and n.get('phase') == 'complete' and any(m.get('reason') == 'over_unsettled' for m in n.get('marks') or [])
            and not n.get('kept') and not r.get('journal_leaks'))


def scenario_window(bins, exe, out):
    r = close_case(bins, exe, out, 'window', 'window')
    r['passed'] = bool(clean_ok(r))
    return r


def scenario_shutdown(bins, exe, out):
    r = close_case(bins, exe, out, 'shutdown', 'shutdown')
    r['passed'] = bool(clean_ok(r))
    return r


def scenario_window_release_fails(bins, exe, out):
    """The release fails at the close: nothing may read released; as a lost desktop."""
    r = close_case(bins, exe, out, 'window-fails', 'window', fail_release=True)
    rows = r.get('rows') or []
    r['passed'] = bool(r.get('fixture') == 'held' and not any(x['state'] == 'released' and x['ended'] == 'by_hand'
                                                               for x in rows)
                       and lost_ok(r))
    return r


def scenario_killed(bins, exe, out):
    r = close_case(bins, exe, out, 'killed', 'kill')
    r['passed'] = bool(lost_ok(r) and r.get('fixture') == 'released')
    return r


def scenario_window_off(bins, exe, out):
    """The off value, `STREHL_HOLD_CLOSE=off`: a window close as before (a lost desktop)."""
    r = close_case(bins, exe, out, 'window-off', 'window', env={'STREHL_HOLD_CLOSE': 'off'})
    r['passed'] = bool(lost_ok(r) and r.get('fixture') == 'released')
    return r


SCENARIOS = (scenario_window, scenario_shutdown, scenario_window_release_fails, scenario_killed,
             scenario_window_off)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--exe', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--only', nargs='*')
    args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for f in SCENARIOS:
        if args.only and f.__name__.replace('scenario_', '') not in args.only:
            continue
        try:
            r = f(os.path.abspath(args.bin), os.path.abspath(args.exe), os.path.abspath(args.out))
        except Exception as ex:
            r = dict(scenario=f.__name__, passed=False, error=repr(ex))
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
