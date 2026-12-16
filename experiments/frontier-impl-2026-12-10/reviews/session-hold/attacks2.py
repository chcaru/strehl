"""Review of session-hold, round 2: attacks on the sleep and session-end notices, the
receiver's sweep and the Start's claim, as real processes.

Built on the lane's harness (`../../session-hold/e2e-round2.py`). A notice is sent by
handle only to the hidden window of this script's own `hold-desktop-agent` process
(class and image checked by the harness). Nothing is broadcast; this PC is never put to
sleep, locked, logged off or shut down. Scratch folders and a scratch LOCALAPPDATA only.

usage: python -I attacks2.py --bin <bins> --out <scratch> --exe <Strehl.exe> [--only NAME ...]
"""
import argparse, ctypes, importlib.util, json, os, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    'r2', os.path.join(HERE, '..', '..', 'session-hold', 'e2e-round2.py'))
r2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r2)
sess, e2e = r2.sess, r2.e2e
read, now_ms, named, events, runs_of, row, wait, stack, settle_ms = (
    r2.read, r2.now_ms, r2.named, r2.events, r2.runs_of, r2.row, r2.wait, r2.stack, r2.settle_ms)
deliver, agent_window, log_times, desktop_host, stop_all = (
    r2.deliver, r2.agent_window, r2.log_times, r2.desktop_host, r2.stop_all)
WM_QUERYENDSESSION, WM_ENDSESSION, WM_POWERBROADCAST = r2.WM_QUERYENDSESSION, r2.WM_ENDSESSION, r2.WM_POWERBROADCAST
PBT_APMSUSPEND, PBT_APMRESUMEAUTOMATIC = r2.PBT_APMSUSPEND, r2.PBT_APMRESUMEAUTOMATIC

ntdll = ctypes.WinDLL('ntdll')
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p


def suspend_pid(pid, on):
    h = k32.OpenProcess(0x0800, False, pid)
    (ntdll.NtSuspendProcess if on else ntdll.NtResumeProcess)(ctypes.c_void_p(h))
    k32.CloseHandle(ctypes.c_void_p(h))


def fixture_pids(st):
    """Running hold-fixture processes working on the state file `st` (this test's)."""
    cmd = ("Get-CimInstance Win32_Process -Filter \"Name='hold-fixture.exe'\" | "
           "ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
    out = subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True).stdout
    return [int(l.split('\t')[0]) for l in out.splitlines() if '\t' in l and st in l]


def kept_row(h):
    return row(h, 'Fan') or {}


def scenario_notice_during_host_release(bins, out, **_):
    """The kept time ends and the host asks the release (it takes 3 s); 0.5 s into it a
    session end comes. Is the session end held until that release has run? If not, a
    real session end would end the desktop mid-release and leave the hold on."""
    h, folder, st, agent = desktop_host(bins, out, 'a-endrel', 5)
    r = dict(scenario='session end during a release the host asked for')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        with open(st + '.slow-release', 'w') as f:
            f.write('3')
        w = agent_window(bins, agent)
        started = wait(lambda: bool(log_times(st, 'release started')), 30, 0.02)
        time.sleep(0.5)
        t = now_ms()
        q = deliver(w, WM_QUERYENDSESSION, 0)
        e = deliver(w, WM_ENDSESSION, 1)
        block_end = t + q['held_ms'] + e['held_ms']
        ok = wait(lambda: read(st) == 'released', 20)
        rel = log_times(st, 'release arg=')
        r.update(release_started=started, query=q, end=e, block_ms=q['held_ms'] + e['held_ms'],
                 release_done_after_notice_ms=(rel[-1] - t) if rel else None, released=ok)
        r['release_outlasted_block_ms'] = (rel[-1] - block_end) if rel else None
        r['passed'] = bool(rel) and rel[-1] <= block_end + 200
        return r
    finally:
        stop_all(agent, folder, h)


def scenario_notice_during_release_now(bins, out, **_):
    """Release now on a kept desktop hold (3 s release); a sleep notice 0.5 s into it."""
    h, folder, st, agent = desktop_host(bins, out, 'a-sleeprel', 60)
    r = dict(scenario='sleep notice during Release now')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        with open(st + '.slow-release', 'w') as f:
            f.write('3')
        w = agent_window(bins, agent)
        h.command({'op': 'hold_release_now', 'name': 'Fan'})
        wait(lambda: bool(log_times(st, 'release started')), 20, 0.02)
        time.sleep(0.5)
        t = now_ms()
        n = deliver(w, WM_POWERBROADCAST, PBT_APMSUSPEND)
        r.update(notice=n)
        ok = wait(lambda: read(st) == 'released', 20)
        rel = log_times(st, 'release arg=')
        r['release_done_after_notice_ms'] = (rel[-1] - t) if rel else None
        deliver(w, WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC)
        time.sleep(2)
        r['host_row'] = {k: kept_row(h).get(k) for k in ('state', 'ended')}
        r['released'] = ok
        r['releases'] = len(log_times(st, 'release arg='))
        r['passed'] = ok
        return r
    finally:
        stop_all(agent, folder, h)


def scenario_notice_while_hold_goes_on(bins, out, **_):
    """A Start's hold takes 3 s to go on; a sleep notice 0.5 s into it; then a wake and a
    new Start."""
    h, folder, st, agent = desktop_host(bins, out, 'a-holdon', 4)
    r = dict(scenario='sleep notice while a hold goes on')
    try:
        with open(st + '.slow-hold', 'w') as f:
            f.write('3')
        w = agent_window(bins, agent)
        before = h.state()['sequence_id']
        h.plan_and_start(planes=3)
        wait(lambda: bool(log_times(st, 'hold started')), 30, 0.02)
        time.sleep(0.5)
        r['notice'] = deliver(w, WM_POWERBROADCAST, PBT_APMSUSPEND)
        s = h.until('the Start ends', lambda s: s['sequence_id'] > before and not s['busy']
                    and s['phase'] in ('complete', 'stopped', 'fault'), 90)
        ev = events(runs_of(h)[-1])
        r['first'] = dict(phase=s['phase'], message=s.get('message'),
                          applied=[x['data'].get('outcome') for x in named(ev, 'hold_applied')],
                          marks=[x['data'].get('reason') for x in named(ev, 'hold_marked')],
                          shots=len(named(ev, 'plane_complete')) if named(ev, 'plane_complete') else None)
        time.sleep(3)
        r['appliance_after_first'] = read(st)
        r['wake'] = deliver(w, WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC)
        os.remove(st + '.slow-hold')
        s2, ev2 = stack(h, timeout=90)
        r['second'] = dict(phase=s2['phase'], settle_ms=settle_ms(ev2),
                           applied=[x['data'].get('outcome') for x in named(ev2, 'hold_applied')])
        ok = wait(lambda: read(st) == 'released', 30)
        r['released_at_the_end'] = ok
        r['passed'] = (r['appliance_after_first'] == 'released' and r['second']['phase'] == 'complete'
                       and (r['second']['settle_ms'] or 0) >= 4000)
        return r
    finally:
        stop_all(agent, folder, h)


def scenario_end_called_off_mid_capture(bins, out, **_):
    """A session end asked and then called off during a capture: the hold given back, the
    stack marked, and a new Start can hold again (with its settle)."""
    h, folder, st, agent = desktop_host(bins, out, 'a-calloff', 3)
    r = dict(scenario='session end called off during a capture')
    try:
        w = agent_window(bins, agent)
        before = h.state()['sequence_id']
        h.plan_and_start(planes=300)
        h.until('planes', lambda s: s['sequence_id'] > before and s['completed'] >= 3, 120)
        r['query'] = deliver(w, WM_QUERYENDSESSION, 0)
        r['cancel'] = deliver(w, WM_ENDSESSION, 0)
        r['released'] = wait(lambda: read(st) == 'released', 20)
        time.sleep(4)
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 60)
        ev = events(runs_of(h)[-1])
        r['marks'] = [(m['data'].get('reason'), m['data'].get('from_plane')) for m in named(ev, 'hold_marked')]
        r['held'] = (named(ev, 'holds') or [{'data': {}}])[0]['data'].get('held')
        r['alerts'] = [a.get('message') for a in h.state()['holds']['alerts']]
        time.sleep(2)
        s2, ev2 = stack(h, timeout=90)
        r['next'] = dict(phase=s2['phase'], settle_ms=settle_ms(ev2), message=s2.get('message'),
                         applied=[x['data'].get('outcome') for x in named(ev2, 'hold_applied')])
        wait(lambda: read(st) == 'released', 30)
        r['passed'] = (r['released'] and bool(r['marks']) and r['held'] is False
                       and r['next']['phase'] == 'complete' and (r['next']['settle_ms'] or 0) >= 3000)
        return r
    finally:
        stop_all(agent, folder, h)


def scenario_sleep_longer_than_kept(bins, out, **_):
    """A sleep notice with a kept hold whose release takes 3 s (it outlasts the 1.5 s the
    notice waits); the PC then sleeps 25 s (every process of the desktop, its release
    program included, frozen) while the host's kept time (6 s) ends; then a wake."""
    h, folder, st, agent = desktop_host(bins, out, 'a-longsleep', 6)
    r = dict(scenario='a sleep longer than the kept time, release frozen mid-run')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        with open(st + '.slow-release', 'w') as f:
            f.write('3')
        w = agent_window(bins, agent)
        r['notice'] = deliver(w, WM_POWERBROADCAST, PBT_APMSUSPEND)
        frozen = [agent.pid] + fixture_pids(st)
        for p in frozen:
            suspend_pid(p, True)
        r['frozen'] = len(frozen)
        time.sleep(25)
        r['host_row_while_asleep'] = {k: kept_row(h).get(k) for k in ('state', 'ended')}
        r['appliance_while_asleep'] = read(st)
        for p in reversed(frozen):
            suspend_pid(p, False)
        t = now_ms()
        r['wake'] = deliver(w, WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC)
        ok = wait(lambda: read(st) == 'released', 30)
        rel = log_times(st, 'release arg=')
        r['released_after_wake_ms'] = (rel[-1] - t) if ok and rel else None
        time.sleep(20)
        r['host_row_after'] = {k: kept_row(h).get(k) for k in ('state', 'ended')}
        r['alerts_after'] = [a.get('message') for a in h.state()['holds']['alerts']]
        r['holds_run'] = len(log_times(st, 'hold was='))
        r['passed'] = r['kept'] and ok and read(st) == 'released'
        return r
    finally:
        stop_all(agent, folder, h)


def scenario_refusal_clears(bins, out, **_):
    """A sleep notice with no wake after it (a missed resume): are holds refused for ever?"""
    h, folder, st, agent = desktop_host(bins, out, 'a-noresume', 2)
    r = dict(scenario='a sleep notice with no wake: the refusal clears')
    try:
        w = agent_window(bins, agent)
        r['notice'] = deliver(w, WM_POWERBROADCAST, PBT_APMSUSPEND)
        before = h.state()['sequence_id']
        h.plan_and_start(planes=3)
        s = h.until('first Start ends', lambda s: s['sequence_id'] > before and not s['busy']
                    and s['phase'] in ('complete', 'stopped', 'fault'), 60)
        r['at_once'] = dict(phase=s['phase'], message=s.get('message'))
        time.sleep(125)
        s2, ev2 = stack(h, timeout=90)
        r['after_125s'] = dict(phase=s2['phase'], settle_ms=settle_ms(ev2), message=s2.get('message'))
        wait(lambda: read(st) == 'released', 30)
        r['passed'] = r['after_125s']['phase'] == 'complete'
        return r
    finally:
        stop_all(agent, folder, h)


def plant_orphan(bins, out, name, local, extra=None):
    """A kept desktop hold whose desktop and helpers then die (a power cut): one record left
    in `local`/Strehl/holds, the fixture held."""
    holds = os.path.join(local, 'Strehl')
    h, folder, st, agent = desktop_host(bins, out, name, 60, holds=holds)
    s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
    kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
    stop_all(agent, folder, h)
    for k, v in (extra or {}).items():
        with open(st + k, 'w') as f:
            f.write(v)
    return st, kept


def scenario_receiver_default_folder(bins, out, exe=None, **_):
    """Which hold records a receiver started as `--capture-receiver --config <scratch>` (no
    --capture-settings) sweeps: those under LOCALAPPDATA, whatever folder --config is in.
    Here LOCALAPPDATA is a scratch folder holding a left-over record; with the real one it
    would be the owner's records and the owner's own programs."""
    local_a = os.path.join(out, 'c-local-a')
    st, kept = plant_orphan(bins, out, 'c-orphan', local_a)
    r = dict(scenario='a receiver with a scratch --config and no --capture-settings', kept=kept,
             held_before=read(st) == 'held')
    p = None
    try:
        cfg = r2.receiver_config(out, 'c-rec')  # its --config is in a scratch folder of its own
        log = open(os.path.join(out, 'c-rec', 'receiver.log'), 'ab')
        env = dict(os.environ, LOCALAPPDATA=local_a)
        p = subprocess.Popen([exe, '--capture-receiver', '--config', cfg], env=env, stdout=log, stderr=log,
                             stdin=subprocess.DEVNULL)
        ok = wait(lambda: read(st) == 'released', 30)
        time.sleep(1.5)
        r['swept_the_localappdata_records'] = ok
        r['log'] = read(os.path.join(out, 'c-rec', 'receiver.log'))[-300:]
        # The rule: a receiver whose --config is not the default one should not sweep
        # the default records. Passed only if it did not.
        r['passed'] = not ok
        return r
    finally:
        if p is not None and p.poll() is None:
            p.kill()
            p.wait()


def scenario_receiver_and_desktop_start_together(bins, out, exe=None, **_):
    """A left-over record; the receiver and a desktop on the same folder start together."""
    local = os.path.join(out, 'c-race-local')
    st, kept = plant_orphan(bins, out, 'c-race', local)
    r = dict(scenario='the receiver and a desktop start together over a left-over record', kept=kept)
    procs = []
    try:
        n0 = len(log_times(st, 'release arg='))
        p, log = r2.start_receiver(exe, out, 'c-race-rec', local)
        procs.append(p)
        h = sess.Host(bins, os.path.join(out, 'c-race-host2'),
                      [dict(name='Fan', route='command', on='desktop', on_fail='stop', settle_s=60)], 'helper')
        h.start()
        a = e2e.start_agent(bins, h, os.path.join(local, 'Strehl'))
        procs.append(a)
        ok = wait(lambda: read(st) == 'released', 30)
        time.sleep(5)
        r.update(released=ok, releases=len(log_times(st, 'release arg=')) - n0,
                 log=read(log)[-300:])
        stop_all(a, os.path.join(local, 'Strehl'), h)
        r['passed'] = ok and r['releases'] == 1
        return r
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.wait()


def scenario_receiver_failing_programs(bins, out, exe=None, **_):
    """A left-over record whose release fails (the network not up at log-on): the receiver
    retries every 30 s; what it logs over three passes."""
    local = os.path.join(out, 'c-fail-local')
    st, kept = plant_orphan(bins, out, 'c-fail', local, {'.fail-release': 'always'})
    r = dict(scenario='the receiver sweep with a failing release', kept=kept)
    p = None
    try:
        p, log = r2.start_receiver(exe, out, 'c-fail-rec', local)
        time.sleep(70)
        text = read(log)
        r['passes'] = text.count('hold sweep')
        r['log_tail'] = text[-400:]
        r['secret_in_log'] = 'SECRET' in text or 'TOKEN' in text
        os.remove(st + '.fail-release')
        ok = wait(lambda: read(st) == 'released', 40)
        r['released_after_fault_cleared'] = ok
        r['passed'] = kept and not r['secret_in_log'] and ok
        return r
    finally:
        if p is not None and p.poll() is None:
            p.kill()
            p.wait()


def scenario_two_receivers(bins, out, exe=None, **_):
    """Two receivers on one config and one records folder: the second must not sweep."""
    local = os.path.join(out, 'c-two-local')
    st, kept = plant_orphan(bins, out, 'c-two', local, {'.slow-release': '3'})
    r = dict(scenario='two receivers', kept=kept)
    procs = []
    try:
        cfg = r2.receiver_config(out, 'c-two-rec')
        env = dict(os.environ, LOCALAPPDATA=local)
        for i in range(2):
            log = open(os.path.join(out, 'c-two-rec', f'receiver{i}.log'), 'ab')
            procs.append(subprocess.Popen([exe, '--capture-receiver', '--config', cfg], env=env,
                                          stdout=log, stderr=log, stdin=subprocess.DEVNULL))
        ok = wait(lambda: read(st) == 'released', 30)
        time.sleep(3)
        r.update(released=ok, releases=len(log_times(st, 'release arg=')),
                 alive=[p.poll() is None for p in procs],
                 logs=[read(os.path.join(out, 'c-two-rec', f'receiver{i}.log'))[-200:] for i in range(2)])
        r['passed'] = ok and r['releases'] == 1
        return r
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.wait()


def scenario_claim_then_refused(bins, out, **_):
    """A kept hold claimed by a Start that is then refused (another hold under test):
    is the claimed hold given back, or left held with only the cap to end it?"""
    st = os.path.join(out, 'd-claim-fixture')
    st2 = os.path.join(out, 'd-claim-fixture2')
    holds = [sess.fixture_entry(bins, 'Heating', st, settle_s=20),
             dict(sess.fixture_entry(bins, 'Fan', st2, settle_s=0), enabled=False)]
    with open(st2 + '.slow-hold', 'w') as f:
        f.write('8')
    h = sess.Host(bins, os.path.join(out, 'd-claim'), holds, 'helper')
    h.start()
    r = dict(scenario='a Start that claims a kept hold and is then refused')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        try:
            h.command({'op': 'hold_test', 'name': 'Fan'})
            r['test_started'] = True
        except RuntimeError as ex:
            r['test_started'] = str(ex)[-200:]
        time.sleep(0.5)
        before = h.state()['sequence_id']
        try:
            h.command({'op': 'start'})
            s2 = h.until('the Start ends', lambda s: s['sequence_id'] > before and not s['busy']
                         and s['phase'] in ('complete', 'stopped', 'fault', 'ready'), 60)
            r['start'] = dict(phase=s2['phase'], message=s2.get('message'))
        except RuntimeError as ex:
            r['start'] = dict(refused=str(ex)[-200:])
        time.sleep(2)
        rw = row(h, 'Heating') or {}
        r['row'] = {k: rw.get(k) for k in ('state', 'ended', 'standing', 'kept_until_unix_ms', 'taken_by_start')}
        r['appliance'] = read(st)
        ok = wait(lambda: read(st) == 'released', 40)
        r['released_within_40s'] = ok
        r['passed'] = ok
        return r
    finally:
        h.kill()


def windows_of(pid):
    """Every top-level window of process `pid`: (handle, class)."""
    user32, wt = r2.user32, r2.wt
    found = []

    def each(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid:
            name = ctypes.create_unicode_buffer(128)
            user32.GetClassNameW(hwnd, name, 128)
            found.append((hwnd, name.value))
        return True
    user32.EnumWindows(r2.WNDENUMPROC(each), 0)
    return found


def scenario_desktop_session_end_all_windows(bins, out, exe=None, **_):
    """The real desktop (scratch settings and LOCALAPPDATA) with a kept desktop hold whose
    release takes 3 s; a session end delivered as Windows delivers it, to every top-level
    window of THIS test desktop's process (its main window first), query then end. Does the
    process stay until the release is done, and is the hold given back?"""
    desk = os.path.join(out, 'e-desktop')
    local = os.path.join(desk, 'local')
    os.makedirs(local, exist_ok=True)
    env = dict(os.environ, LOCALAPPDATA=local)
    st = os.path.join(desk, 'fixture')
    e = sess.fixture_entry(bins, 'Fan', st)
    with open(os.path.join(desk, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name='Fan', hold=e['hold'], release=e['release'], check=e['check'],
                                  timeout_s=10)]}, f)
    h = sess.Host(bins, os.path.join(out, 'e-host'),
                  [dict(name='Fan', route='command', on='desktop', on_fail='stop', settle_s=60)], 'helper')
    session = os.path.join(out, 'e-session.json')
    settings = os.path.join(desk, 'capture.json')
    r = dict(scenario='the desktop itself: a session end to all its windows, release 3 s')
    launched = None
    h.start()
    try:
        with open(settings, 'w') as f:
            json.dump({'controller': h.url(), 'pairing_key': h.key,
                       'receiver_config': os.path.join(desk, 'receiver.json')}, f)
        launched = subprocess.Popen([sys.executable, '-I', r2.CTL, '--exe', exe, '--session-file', session,
                                     '--timeout', '120', 'launch', '--capture', '--capture-settings', settings,
                                     '--catalog', os.path.join(desk, 'catalog.json'), '--wait'],
                                    env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 120)
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3), 180)
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        with open(st + '.slow-release', 'w') as f:
            f.write('3')
        pids = [int(x) for x in subprocess.run(['powershell', '-NoProfile', '-Command',
                f"(Get-Process | Where-Object {{ $_.Path -eq '{exe}' }}).Id"],
                capture_output=True, text=True).stdout.split()]
        mine = [p for p in pids if r2.notice_window(p, exe)]
        r['desktop_processes'] = len(mine)
        if len(mine) != 1:
            r['passed'] = False
            return r
        pid = mine[0]
        wins = windows_of(pid)
        r['windows'] = [c for _, c in wins]
        order = [w for w in wins if w[1] != 'StrehlHoldNotice'] + [w for w in wins if w[1] == 'StrehlHoldNotice']
        t = now_ms()
        r['query'] = [(c, deliver(w, WM_QUERYENDSESSION, 0, 0, 15000)) for w, c in order]
        r['end'] = [(c, deliver(w, WM_ENDSESSION, 1, 0, 15000)) for w, c in order]
        t_end = now_ms()
        r['process_alive_after_end'] = r2.image_of(pid) is not None
        ok = wait(lambda: read(st) == 'released', 20)
        rel = log_times(st, 'release arg=')
        r['release_done_after_notice_ms'] = (rel[-1] - t) if rel else None
        r['release_after_last_end_ms'] = (rel[-1] - t_end) if rel else None
        r['released'] = ok
        # Windows would end the process after the last WM_ENDSESSION returns: the release
        # must be done by then.
        r['passed'] = bool(rel) and rel[-1] <= t_end + 200
        return r
    except Exception as ex:
        r['passed'] = False
        r['error'] = repr(ex)[:300]
        return r
    finally:
        if launched is not None:
            subprocess.run([sys.executable, '-I', r2.CTL, '--exe', exe, '--session-file', session, 'shutdown'],
                           capture_output=True, text=True, env=env)
            try:
                launched.wait(timeout=30)
            except subprocess.TimeoutExpired:
                launched.kill()
        sess.kill_helpers(desk)
        h.kill()


SCENARIOS = (scenario_desktop_session_end_all_windows, scenario_notice_during_host_release, scenario_notice_during_release_now,
             scenario_notice_while_hold_goes_on, scenario_end_called_off_mid_capture,
             scenario_sleep_longer_than_kept, scenario_receiver_default_folder,
             scenario_receiver_and_desktop_start_together, scenario_two_receivers,
             scenario_receiver_failing_programs, scenario_claim_then_refused, scenario_refusal_clears)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--exe')
    a.add_argument('--only', nargs='*')
    args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for f in SCENARIOS:
        if args.only and f.__name__.replace('scenario_', '') not in args.only:
            continue
        try:
            r = f(os.path.abspath(args.bin), os.path.abspath(args.out),
                  exe=os.path.abspath(args.exe) if args.exe else None)
        except Exception as ex:
            r = dict(scenario=f.__name__, passed=False, error=repr(ex)[:400])
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
