"""C8 holds, process-level acceptance on a hold that needs no hardware.

Runs the real `strehl-capture-headless --demo` (simulated camera) with a
holds file whose `command` is `hold-fixture` (writes a state file; `check`
reads it), and the `hold-desktop-agent` example as "the desktop". Kills
processes with TerminateProcess / SIGKILL (no clean shutdown) and times the
release from the fixture's own log.

usage: python e2e-holds.py --bin <target/debug> --out <scratch folder>
Prints one JSON line per scenario; exits 1 if any fails.
"""
import argparse, json, os, secrets, socket, subprocess, sys, time, urllib.request

EXE = '.exe' if os.name == 'nt' else ''


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


class Host:
    def __init__(self, bins, folder, holds, watchdog):
        self.bins, self.folder = bins, folder
        os.makedirs(folder, exist_ok=True)
        self.port = free_port()
        self.key = secrets.token_hex(24)
        self.records = os.path.join(folder, 'state', 'holds')
        cfg = dict(bind=f'127.0.0.1:{self.port}', pairing_key=self.key, bridge='',
                   journal_directory=os.path.join(folder, 'journals'),
                   transfer=dict(receiver='http://127.0.0.1:9', key='unused', lan='10.0.0.0/24',
                                 ram_directory=os.path.join(folder, 'ram'),
                                 state_directory=os.path.join(folder, 'state')),
                   holds=os.path.join(folder, 'holds.json'))
        with open(os.path.join(folder, 'headless.json'), 'w') as f: json.dump(cfg, f)
        with open(os.path.join(folder, 'holds.json'), 'w') as f:
            json.dump({'watchdog': watchdog, 'holds': holds}, f, indent=1)
        self.proc = None

    def start(self, job=None):
        log = open(os.path.join(self.folder, 'host.log'), 'ab')
        argv = [os.path.join(self.bins, 'strehl-capture-headless' + EXE), '--config',
                os.path.join(self.folder, 'headless.json'), '--demo']
        if job is None:
            self.proc = subprocess.Popen(argv, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
        else:
            self.proc = job.start(argv, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
        end = time.time() + 20
        while time.time() < end:
            try:
                self.state(); return
            except Exception:
                time.sleep(0.1)
        raise RuntimeError('host did not start')

    def url(self): return f'http://127.0.0.1:{self.port}'

    def state(self):
        r = urllib.request.Request(self.url() + '/api/state', headers={'Authorization': 'Bearer ' + self.key})
        return json.load(urllib.request.urlopen(r, timeout=3))

    def command(self, op):
        s = self.state()
        body = dict(id=secrets.token_hex(8), camera_revision=s['camera_revision'], plan_revision=s['plan_revision'],
                    sequence_id=s['sequence_id'], command=op)
        r = urllib.request.Request(self.url() + '/api/command', data=json.dumps(body).encode(), method='POST',
                                   headers={'Authorization': 'Bearer ' + self.key, 'Content-Type': 'application/json'})
        try:
            return json.load(urllib.request.urlopen(r, timeout=30))
        except urllib.error.HTTPError as e:
            raise RuntimeError(f'{op}: {e.read().decode()}')

    def until(self, what, pred, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            s = self.state()
            if pred(s): return s
            time.sleep(0.05)
        raise RuntimeError(f'timeout: {what}: {s.get("phase")} {s.get("message")}')

    def plan_and_start(self, planes=300):
        self.command({'op': 'connect'})
        s = self.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
        here = s['position']
        self.command({'op': 'mark', 'start': True})
        self.command({'op': 'focus', 'target': here + planes - 1})
        self.until('moved', lambda s: s['position'] == here + planes - 1 and s['phase'] == 'ready' and not s['busy'])
        self.command({'op': 'mark', 'start': False})
        self.command({'op': 'start'})

    def kill(self):
        self.proc.kill(); self.proc.wait()


def fixture_entry(bins, name, state, **extra):
    fx = os.path.join(bins, 'examples', 'hold-fixture' + EXE)
    e = dict(name=name, route='command', on='host', hold=[fx, 'hold', state, '--key=SECRET-ARG-123'],
             release=[fx, 'release', state, '--key=SECRET-ARG-123'], check=[fx, 'check', state], timeout_s=10)
    e.update(extra); return e


def read(path):
    try:
        return open(path).read().strip()
    except FileNotFoundError:
        return ''


def release_ms(state):
    """The fixture's log time of its last successful release."""
    for line in reversed(read(state + '.log').splitlines()):
        if ' release arg=' in line: return int(line.split()[0])
    return None


def wait_released(state, timeout):
    end = time.time() + timeout
    while time.time() < end:
        if read(state) == 'released': return True
        time.sleep(0.1)
    return False


def now_ms(): return int(time.time() * 1000)


def journal_clean(folder):
    """No run file carries an argument or the token."""
    bad = []
    for root, _, files in os.walk(os.path.join(folder, 'journals')):
        for f in files:
            t = open(os.path.join(root, f), encoding='utf-8', errors='replace').read()
            if 'SECRET-ARG' in t or 'TOKEN-SECRET' in t: bad.append(os.path.join(root, f))
    return bad


def scenario_cancel(bins, out):
    st = os.path.join(out, 'cancel-fixture')
    h = Host(bins, os.path.join(out, 'cancel'), [fixture_entry(bins, 'Heating', st)], 'helper'); h.start()
    try:
        h.plan_and_start()
        h.until('planes', lambda s: s['completed'] >= 5 and read(st) == 'held')
        t = now_ms(); h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'])
        ok = wait_released(st, 60); dt = (release_ms(st) or 0) - t
        log = read(st + '.log')
        token_ok = 'release arg=[TOKEN-SECRET-456 was=running] env=[TOKEN-SECRET-456 was=running]' in log
        bad = journal_clean(h.folder)
        return dict(scenario='cancel half-way', passed=ok and 0 <= dt < 60000 and token_ok and not bad,
                    release_after_ms=dt, token_received=token_ok, journal_leaks=bad)
    finally:
        h.kill()


def scenario_kill_host(bins, out):
    st = os.path.join(out, 'killhost-fixture')
    h = Host(bins, os.path.join(out, 'killhost'), [fixture_entry(bins, 'Heating', st)], 'helper'); h.start()
    h.plan_and_start()
    h.until('planes', lambda s: s['completed'] >= 5 and read(st) == 'held')
    t = now_ms(); h.kill()
    ok = wait_released(st, 60); dt = (release_ms(st) or 0) - t
    return dict(scenario='kill the host (detached watchdog)', passed=ok and 0 <= dt < 60000, release_after_ms=dt,
                records_left=os.listdir(h.records) if os.path.isdir(h.records) else [])


def scenario_timer_and_power_cut(bins, out):
    st = os.path.join(out, 'power-fixture')
    h = Host(bins, os.path.join(out, 'power'), [fixture_entry(bins, 'Heating', st)], 'timer'); h.start()
    h.plan_and_start()
    h.until('planes', lambda s: s['completed'] >= 5 and read(st) == 'held')
    h.kill()
    # Control: with no watchdog running, nothing releases it.
    time.sleep(12)
    control_still_held = read(st) == 'held'
    # The power comes back: the host's start-up sweep releases it.
    t = now_ms(); h.start()
    ok = wait_released(st, 60); dt = (release_ms(st) or 0) - t
    sweep = h.state().get('holds', {}).get('startup_sweep')
    h.kill()
    # The systemd timer's command (`--hold-watchdog <dir> --once`) on a
    # second dead host's record.
    st2 = os.path.join(out, 'timer-fixture')
    h2 = Host(bins, os.path.join(out, 'timer'), [fixture_entry(bins, 'Heating', st2)], 'timer'); h2.start()
    h2.plan_and_start()
    h2.until('planes', lambda s: s['completed'] >= 5 and read(st2) == 'held')
    h2.kill()
    t2 = now_ms()
    once = subprocess.run([os.path.join(bins, 'strehl-capture-headless' + EXE), '--hold-watchdog', h2.records, '--once'],
                          capture_output=True, text=True)
    ok2 = wait_released(st2, 10); dt2 = (release_ms(st2) or 0) - t2
    return dict(scenario='power cut (start-up sweep) and timer pass', passed=control_still_held and ok and dt < 60000 and ok2 and once.returncode == 0,
                control_held_12s_without_watchdog=control_still_held, startup_release_after_ms=dt, startup_sweep=sweep,
                timer_once_exit=once.returncode, timer_release_after_ms=dt2, timer_stderr=once.stderr.strip())


def scenario_kill_desktop(bins, out):
    st = os.path.join(out, 'desktop-fixture')
    folder = os.path.join(out, 'desktop')
    h = Host(bins, os.path.join(out, 'deskhost'), [dict(name='Fan', route='command', on='desktop', on_fail='stop')], 'helper')
    os.makedirs(folder, exist_ok=True)
    e = fixture_entry(bins, 'Fan', st)
    with open(os.path.join(folder, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name='Fan', hold=e['hold'], release=e['release'], check=e['check'], timeout_s=10)]}, f)
    h.start()
    warnings = h.state()['holds']['schedule_warnings']
    agent_log = open(os.path.join(folder, 'agent.log'), 'ab')
    agent = subprocess.Popen([os.path.join(bins, 'examples', 'hold-desktop-agent' + EXE), h.url(), h.key, folder],
                             stdout=agent_log, stderr=agent_log, stdin=subprocess.DEVNULL)
    try:
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.plan_and_start()
        h.until('planes', lambda s: s['completed'] >= 5 and read(st) == 'held')
        t = now_ms(); agent.kill(); agent.wait()
        ok = wait_released(st, 60); dt = (release_ms(st) or 0) - t
        token_ok = 'release arg=[TOKEN-SECRET-456 was=running]' in read(st + '.log')
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        return dict(scenario='kill the desktop (on = desktop)', passed=ok and 0 <= dt < 60000 and token_ok and bool(warnings),
                    release_after_ms=dt, token_received=token_ok, schedule_warnings=warnings)
    finally:
        if agent.poll() is None: agent.kill()
        h.kill()


class Job:
    """A Windows job object that kills its processes when it is closed and
    forbids breakaway, as some launchers and terminals make (review of c8a).
    Processes are started suspended, assigned, then resumed, so nothing they
    start escapes it."""

    def __init__(self):
        import ctypes, ctypes.wintypes as w
        self.ctypes, self.w = ctypes, w
        self.k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        self.ntdll = ctypes.WinDLL('ntdll')

        class Basic(ctypes.Structure):
            _fields_ = [('a', ctypes.c_int64), ('b', ctypes.c_int64), ('LimitFlags', w.DWORD),
                        ('c', ctypes.c_size_t), ('d', ctypes.c_size_t), ('e', w.DWORD), ('f', ctypes.c_size_t),
                        ('g', w.DWORD), ('h', w.DWORD)]

        class Ext(ctypes.Structure):
            _fields_ = [('Basic', Basic), ('Io', ctypes.c_uint64 * 6), ('i', ctypes.c_size_t),
                        ('j', ctypes.c_size_t), ('k', ctypes.c_size_t), ('l', ctypes.c_size_t)]

        self.k32.CreateJobObjectW.restype = w.HANDLE
        self.k32.OpenProcess.restype = w.HANDLE
        self.handle = self.k32.CreateJobObjectW(None, None)
        info = Ext(); info.Basic.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE, no BREAKAWAY_OK
        assert self.k32.SetInformationJobObject(w.HANDLE(self.handle), 9, ctypes.byref(info), ctypes.sizeof(info))

    def start(self, argv, **kw):
        p = subprocess.Popen(argv, creationflags=0x4, **kw)  # CREATE_SUSPENDED
        h = self.k32.OpenProcess(0x1F0FFF, False, p.pid)
        assert self.k32.AssignProcessToJobObject(self.w.HANDLE(self.handle), self.w.HANDLE(h)), self.ctypes.get_last_error()
        self.ntdll.NtResumeProcess(self.w.HANDLE(h))
        self.k32.CloseHandle(self.w.HANDLE(h))
        return p

    def close(self):
        """Closing the last handle kills every process in the job."""
        self.k32.CloseHandle(self.w.HANDLE(self.handle))


def helper_parents(records):
    """The watchdog helpers sweeping `records` and the names of the
    processes that started them (Windows)."""
    ps = ("$all = Get-CimInstance Win32_Process; "
          "$all | Where-Object { $_.CommandLine -like '*--hold-watchdog*' -and $_.Name -ne 'powershell.exe' } | "
          "ForEach-Object { $p = $_.ParentProcessId; $n = ($all | Where-Object { $_.ProcessId -eq $p }).Name; "
          "[pscustomobject]@{pid=$_.ProcessId; parent=$n; line=$_.CommandLine} } | ConvertTo-Json -Compress")
    r = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', ps], capture_output=True, text=True)
    try:
        found = json.loads(r.stdout or '[]')
    except ValueError:
        return []
    found = found if isinstance(found, list) else [found]
    return [dict(pid=f['pid'], parent=f['parent']) for f in found if records.lower() in (f['line'] or '').lower()]


def hold_lines_after(state, t_ms, what):
    return [l for l in read(state + '.log').splitlines() if what in l and int(l.split()[0]) > t_ms]


def scenario_kill_during_hold(bins, out):
    """R1: the host is killed while its `hold` program is still running. The
    hold must not be left applied once that program would have finished."""
    st = os.path.join(out, 'duringhold-fixture')
    with open(st + '.slow-hold', 'w') as f: f.write('6')
    h = Host(bins, os.path.join(out, 'duringhold'), [fixture_entry(bins, 'Heating', st)], 'helper'); h.start()
    try:
        h.plan_and_start()
        end = time.time() + 30
        while 'hold started' not in read(st + '.log') and time.time() < end: time.sleep(0.05)
        time.sleep(0.5)
        t = now_ms(); h.kill()
        # Long enough for the orphaned `hold` (6 s) and the watchdog's wait
        # (the hold's timeout, 10 s, plus its margin) to have happened.
        time.sleep(30)
        final = read(st)
        held_after = hold_lines_after(st, t, 'hold was=')
        rel = release_ms(st)
        return dict(scenario='kill the host while `hold` runs (R1)', passed=final == 'released' and not held_after,
                    final_state=final, hold_finished_after_kill=bool(held_after),
                    release_after_ms=(rel - t) if rel else None,
                    records_left=os.listdir(h.records) if os.path.isdir(h.records) else [])
    finally:
        if h.proc.poll() is None: h.kill()


def desktop_folder(bins, out, name, hold='Fan'):
    folder = os.path.join(out, name)
    os.makedirs(folder, exist_ok=True)
    st = os.path.join(folder, 'fixture')
    e = fixture_entry(bins, hold, st)
    with open(os.path.join(folder, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name=hold, hold=e['hold'], release=e['release'], check=e['check'], timeout_s=10)]}, f)
    return folder, st


def start_agent(bins, h, folder):
    log = open(os.path.join(folder, 'agent.log'), 'ab')
    return subprocess.Popen([os.path.join(bins, 'examples', 'hold-desktop-agent' + EXE), h.url(), h.key, folder],
                            stdout=log, stderr=log, stdin=subprocess.DEVNULL)


def scenario_kill_host_desktop(bins, out):
    """R2: the host is killed with an `on: desktop` hold applied; the desktop
    must release it within a minute (and not wait for its own deadline)."""
    h = Host(bins, os.path.join(out, 'deskkill-host'), [dict(name='Fan', route='command', on='desktop')], 'helper')
    folder, st = desktop_folder(bins, out, 'deskkill-desktop')
    h.start()
    agent = start_agent(bins, h, folder)
    try:
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.plan_and_start()
        h.until('planes', lambda s: s['completed'] >= 3 and read(st) == 'held')
        t = now_ms(); h.kill()
        ok = wait_released(st, 75); dt = (release_ms(st) or 0) - t
        return dict(scenario='kill the host with a desktop hold (R2)', passed=ok and 0 <= dt < 60000,
                    release_after_ms=dt if ok else None, agent_alive=agent.poll() is None)
    finally:
        if agent.poll() is None: agent.kill()
        if h.proc.poll() is None: h.kill()


def scenario_job_without_breakaway(bins, out):
    """Review answer 3: the host runs in a kill-on-close job that forbids
    breakaway. Closing the job kills the host; its watchdog must survive and
    release the hold within a minute."""
    if os.name != 'nt':
        return dict(scenario='job without breakaway', passed=True, skipped='not Windows')
    st = os.path.join(out, 'job-fixture')
    h = Host(bins, os.path.join(out, 'job'), [fixture_entry(bins, 'Heating', st)], 'helper')
    job = Job()
    h.start(job=job)
    try:
        h.plan_and_start()
        h.until('planes', lambda s: s['completed'] >= 3 and read(st) == 'held')
        helpers = helper_parents(h.records)
        t = now_ms(); job.close(); h.proc.wait(timeout=10)
        ok = wait_released(st, 75); dt = (release_ms(st) or 0) - t
        return dict(scenario='host in a kill-on-close job without breakaway', passed=ok and 0 <= dt < 60000,
                    release_after_ms=dt if ok else None, host_exit=h.proc.returncode,
                    helpers_and_their_parents=helpers,
                    records_left=os.listdir(h.records) if os.path.isdir(h.records) else [])
    finally:
        if h.proc.poll() is None: h.kill()


def scenario_two_desktops(bins, out):
    """Review answer 3: two desktops whose files both define the hold; only
    one runs it, and the same one releases it."""
    h = Host(bins, os.path.join(out, 'two-host'), [dict(name='Fan', route='command', on='desktop')], 'helper')
    f1, st1 = desktop_folder(bins, out, 'two-desktop-1')
    f2, st2 = desktop_folder(bins, out, 'two-desktop-2')
    h.start()
    a1 = start_agent(bins, h, f1); a2 = start_agent(bins, h, f2)
    try:
        h.until('desktops', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        time.sleep(2)  # both heartbeats in
        h.plan_and_start(planes=40)
        h.until('planes', lambda s: s['completed'] >= 3)
        holds = [len(hold_lines_after(st, 0, 'hold was=')) for st in (st1, st2)]
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        time.sleep(1)
        states = [read(st1), read(st2)]
        ran = [i for i, n in enumerate(holds) if n]
        passed = sum(holds) == 1 and states[ran[0]] == 'released' if ran else False
        return dict(scenario='two desktops run one hold once', passed=passed, holds_run=holds, states=states)
    finally:
        for a in (a1, a2):
            if a.poll() is None: a.kill()
        if h.proc.poll() is None: h.kill()


def main():
    a = argparse.ArgumentParser(); a.add_argument('--bin', required=True); a.add_argument('--out', required=True)
    a.add_argument('--only'); args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for f in (scenario_cancel, scenario_kill_host, scenario_timer_and_power_cut, scenario_kill_desktop,
              scenario_kill_during_hold, scenario_kill_host_desktop, scenario_job_without_breakaway,
              scenario_two_desktops):
        if args.only and args.only not in f.__name__: continue
        try:
            r = f(os.path.abspath(args.bin), os.path.abspath(args.out))
        except Exception as e:
            r = dict(scenario=f.__name__, passed=False, error=str(e))
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
