"""Session-hold round 2, process level: the root's decisions 1 to 4 as real
processes. The real `strehl-capture-headless --demo`, the hold fixture, the
`hold-desktop-agent` example as the desktop (or the desktop itself), and the
receiver as the PC starts it at log-on. Scratch folders, a scratch
`LOCALAPPDATA` and scratch ports only; never the owner's settings, records or
receiver.

A sleep or session-end notice is delivered by window handle to the hidden
window of the test's own agent or desktop process only (its class
`StrehlHoldNotice`, its process id and image path checked first). Nothing is
broadcast; this PC is never put to sleep, locked, logged off or shut down.

usage: python -I e2e-round2.py --bin <host bins> --out <scratch> [--exe <desktop exe>]
                               [--receiver-exe <desktop exe for the receiver>] [--only NAME ...]
Prints one JSON line per scenario; exits 1 if any fails.
"""
import argparse, ctypes, ctypes.wintypes as wt, importlib.util, json, os, secrets, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('sess', os.path.join(HERE, 'e2e-session.py'))
sess = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sess)
e2e = sess.e2e
Host, fixture_entry, read, now_ms = sess.Host, sess.fixture_entry, sess.read, sess.now_ms
named, events, runs_of, row, wait, stack, settle_ms = (sess.named, sess.events, sess.runs_of, sess.row,
                                                      sess.wait, sess.stack, sess.settle_ms)
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')

# ----- delivering a notice to one window of our own -----

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT,
                                       ctypes.POINTER(ctypes.c_size_t)]
user32.SendMessageTimeoutW.restype = ctypes.c_ssize_t
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
WM_QUERYENDSESSION, WM_ENDSESSION, WM_POWERBROADCAST = 0x11, 0x16, 0x218
PBT_APMSUSPEND, PBT_APMRESUMEAUTOMATIC = 0x4, 0x12


def image_of(pid):
    h = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    buf = ctypes.create_unicode_buffer(1024)
    n = wt.DWORD(1024)
    ok = kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
    kernel32.CloseHandle(h)
    return os.path.normcase(buf.value) if ok else None


def notice_window(pid, exe):
    """The hidden notice window of process `pid` (whose image must be `exe`), or None."""
    if image_of(pid) != os.path.normcase(os.path.abspath(exe)):
        return None
    found = []

    def each(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid:
            name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, name, 64)
            if name.value == 'StrehlHoldNotice':
                found.append(hwnd)
        return True
    user32.EnumWindows(WNDENUMPROC(each), 0)
    return found[0] if found else None


def deliver(hwnd, msg, wparam, lparam=0, timeout_ms=60000):
    """Sends one message to that window only; how long it held the message (ms)."""
    t = time.perf_counter()
    res = ctypes.c_size_t()
    ok = user32.SendMessageTimeoutW(hwnd, msg, wparam, lparam, 0x0000, timeout_ms, ctypes.byref(res))
    return dict(sent=bool(ok), held_ms=round((time.perf_counter() - t) * 1000), result=res.value)


def agent_window(bins, agent, timeout=10):
    exe = os.path.join(bins, 'examples', 'hold-desktop-agent' + e2e.EXE)
    end = time.time() + timeout
    while time.time() < end:
        w = notice_window(agent.pid, exe)
        if w:
            return w
        time.sleep(0.2)
    return None


def log_times(st, what):
    out = []
    for line in read(st + '.log').splitlines():
        parts = line.split(' ', 1)
        if len(parts) == 2 and parts[0].isdigit() and what in parts[1]:
            out.append(int(parts[0]))
    return out


def desktop_host(bins, out, name, settle_s, timeout_s=10, holds=None):
    h = Host(bins, os.path.join(out, name + '-host'),
             [dict(name='Fan', route='command', on='desktop', on_fail='stop', settle_s=settle_s)], 'helper')
    folder = holds or os.path.join(out, name + '-desktop')
    os.makedirs(folder, exist_ok=True)
    st = os.path.join(folder, 'fixture')
    e = fixture_entry(bins, 'Fan', st)
    with open(os.path.join(folder, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name='Fan', hold=e['hold'], release=e['release'], check=e['check'],
                                  timeout_s=timeout_s)]}, f)
    h.start()
    agent = e2e.start_agent(bins, h, folder)
    h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
    return h, folder, st, agent


def stop_all(agent, folder, h):
    # As a power cut: the watchdog helpers first, so none sweeps after the desktop dies.
    if folder:
        sess.kill_helpers(folder)
    if agent is not None and agent.poll() is None:
        agent.kill()
        agent.wait()
    if folder:
        sess.kill_helpers(folder)
    if h is not None and h.proc.poll() is None:
        h.kill()


# ----- decision 1a: sleep and session end -----


def scenario_sleep_kept(bins, out, **_):
    """A sleep notice with a kept desktop hold: given back at the notice, the host told."""
    h, folder, st, agent = desktop_host(bins, out, 'n-sleep', 30)
    r = dict(scenario='sleep notice with a kept hold')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        w = agent_window(bins, agent)
        r['window'] = bool(w)
        if w:
            t = now_ms()
            r['notice'] = deliver(w, WM_POWERBROADCAST, PBT_APMSUSPEND)
            ok = wait(lambda: read(st) == 'released', 10)
            rel = log_times(st, 'release arg=')
            r['released_after_notice_ms'] = (rel[-1] - t) if ok and rel else None
            wait(lambda: (row(h, 'Fan') or {}).get('state') == 'released', 10)
            fan = row(h, 'Fan') or {}
            r['host_row'] = dict(state=fan.get('state'), ended=fan.get('ended'))
            r['wake'] = deliver(w, WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC)
        else:
            r['held_10s_later'] = not wait(lambda: read(st) == 'released', 10)
        r['passed'] = (r['kept'] and r['window'] and r.get('released_after_notice_ms') is not None
                       and r['released_after_notice_ms'] < 3000 and r['notice']['held_ms'] <= 2000
                       and r['host_row'] == dict(state='released', ended='by_hand'))
        return r
    finally:
        stop_all(agent, folder, h)


def scenario_sleep_capture(bins, out, **_):
    """A sleep notice during a capture: given back, and the stack marked from there."""
    h, folder, st, agent = desktop_host(bins, out, 'n-sleepcap', 0)
    r = dict(scenario='sleep notice during a capture')
    try:
        before = h.state()['sequence_id']
        h.plan_and_start(planes=300)
        h.until('planes', lambda s: s['sequence_id'] > before and s['completed'] >= 3, 120)
        w = agent_window(bins, agent)
        r['window'] = bool(w)
        if w:
            r['notice'] = deliver(w, WM_POWERBROADCAST, PBT_APMSUSPEND)
        released = wait(lambda: read(st) == 'released', 20)
        time.sleep(4)
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 60)
        ev = events(runs_of(h)[-1])
        marks = [m['data'] for m in named(ev, 'hold_marked')]
        r.update(released=released, marks=[(m.get('reason'), m.get('from_plane')) for m in marks],
                 held=(named(ev, 'holds') or [{'data': {}}])[0]['data'].get('held'))
        if w:
            deliver(w, WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC)
        r['passed'] = (r['window'] and released and any(m[0] in ('by_hand', 'desktop_lost') for m in r['marks'])
                       and r['held'] is False)
        r['journal_leaks'] = e2e.journal_clean(h.folder)
        r['passed'] = r['passed'] and not r['journal_leaks']
        return r
    finally:
        stop_all(agent, folder, h)


def scenario_session_end_kept(bins, out, **_):
    """A session end with a kept hold whose release takes 2 s: the session end is
    held while it runs (no longer than its time limit, 10 s), then let go."""
    h, folder, st, agent = desktop_host(bins, out, 'n-end', 30)
    r = dict(scenario='session end with a kept hold')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        with open(st + '.slow-release', 'w') as f:
            f.write('2')
        w = agent_window(bins, agent)
        r['window'] = bool(w)
        if w:
            t = now_ms()
            r['query'] = deliver(w, WM_QUERYENDSESSION, 0)
            r['end'] = deliver(w, WM_ENDSESSION, 1)
            started, rel = log_times(st, 'release started'), log_times(st, 'release arg=')
            r['release_took_ms'] = (rel[-1] - started[-1]) if rel and started else None
            r['release_done_after_notice_ms'] = (rel[-1] - t) if rel else None
            r['block_ms'] = r['query']['held_ms'] + r['end']['held_ms']
        r['fixture'] = read(st)
        r['passed'] = (r['kept'] and r['window'] and r['fixture'] == 'released'
                       and r['query']['result'] == 1 and r['release_done_after_notice_ms'] is not None
                       and r['release_done_after_notice_ms'] <= r['block_ms'] + 300
                       and r['block_ms'] <= 10_500)
        return r
    finally:
        stop_all(agent, folder, h)


def receiver_config(out, name):
    folder = os.path.join(out, name)
    os.makedirs(folder, exist_ok=True)
    cfg = dict(bind=f'127.0.0.1:{e2e.free_port()}', lan='192.168.250.0/24', key=secrets.token_hex(32),
               folder=os.path.join(folder, 'runs'))
    path = os.path.join(folder, 'receiver.json')
    with open(path, 'w') as f:
        json.dump(cfg, f)
    return path


def start_receiver(exe, out, name, local):
    """The receiver as the PC starts it at log-on (`--capture-receiver --config`), with
    `LOCALAPPDATA` in scratch, so the desktop's records it sweeps are the test's."""
    cfg = receiver_config(out, name)
    # Review of round 2: the default records are swept only by the default receiver, so its
    # config goes where the PC keeps it, under this scratch LOCALAPPDATA.
    default = os.path.join(local, 'StrehlCaptureReceiver', 'receiver.json')
    os.makedirs(os.path.dirname(default), exist_ok=True)
    with open(cfg) as f_in, open(default, 'w') as f_out:
        f_out.write(f_in.read())
    cfg = default
    log = open(os.path.join(out, name, 'receiver.log'), 'ab')
    env = dict(os.environ, LOCALAPPDATA=local)
    p = subprocess.Popen([exe, '--capture-receiver', '--config', cfg], env=env, stdout=log, stderr=log,
                         stdin=subprocess.DEVNULL)
    return p, os.path.join(out, name, 'receiver.log')


def plant_record(bins, holds_dir, st):
    """A hold record a dead desktop left (its lock free), released by the fixture, which
    puts the fixture's state at `st` to `released`. The appliance starts `held`."""
    os.makedirs(holds_dir, exist_ok=True)
    fx = os.path.join(bins, 'examples', 'hold-fixture' + e2e.EXE)
    rid = f'hold-{now_ms()}-1-0'
    rec = dict(schema='strehl-hold-record-v1', id=rid, name='Fan',
               undo=dict(kind='command', release=[fx, 'release', st], check=[fx, 'check', st], timeout_s=10),
               token='TOKEN-SECRET-456 was=held', created_unix_ms=now_ms(), deadline_unix_ms=0, owner_pid=1,
               created_boot_ms=0, deadline_boot_ms=0)
    with open(os.path.join(holds_dir, rid + '.json'), 'w') as f:
        json.dump(rec, f)
    with open(st, 'w') as f:
        f.write('held')


def scenario_receiver_cases(bins, out, receiver_exe=None, **_):
    """Session-hold round 3 (the review's R2): every way a receiver is started, each with a
    scratch LOCALAPPDATA holding a left-over desktop record, and what it sweeps. Only the
    default receiver (its config the default file) sweeps the default records unasked."""
    if not receiver_exe:
        return dict(scenario='receiver cases', passed=False, error='no --receiver-exe')
    r = dict(scenario='receiver cases')
    procs = []

    def case(name, args, settings_holds=None, local=None, wait_s=6):
        local = local or os.path.join(out, 'rc-' + name)
        holds = settings_holds or os.path.join(local, 'Strehl', 'holds')
        st = os.path.join(out, 'rc-' + name + '-fixture')
        plant_record(bins, holds, st)
        log = os.path.join(out, 'rc-' + name + '.log')
        env = dict(os.environ, LOCALAPPDATA=local)
        with open(log, 'ab') as lf:
            p = subprocess.Popen([receiver_exe, '--capture-receiver'] + args(local), env=env, stdout=lf, stderr=lf,
                                 stdin=subprocess.DEVNULL)
        procs.append(p)
        released = wait(lambda: read(st) == 'released', wait_s)
        time.sleep(1)
        code = p.poll()
        r[name] = dict(released=released, exited=code, log=read(log)[-200:])
        return released

    def default_cfg(local):
        path = os.path.join(local, 'StrehlCaptureReceiver', 'receiver.json')
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(receiver_config(out, 'rc-cfg-' + os.path.basename(local))) as f_in, open(path, 'w') as f_out:
                f_out.write(f_in.read())
        return path
    try:
        # A test's scratch config, no settings: nothing.
        ok_a = not case('scratch-config', lambda l: ['--config', receiver_config(out, 'rc-a')])
        # The default config under this (scratch) LOCALAPPDATA: that LOCALAPPDATA's records.
        ok_b = case('default-config', lambda l: ['--config', default_cfg(l)])
        # A copy of the default config at another path: nothing.
        def copied(l):
            src = default_cfg(l)
            dst = os.path.join(out, 'rc-copy-elsewhere', 'StrehlCaptureReceiver', 'receiver.json')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(src) as f_in, open(dst, 'w') as f_out:
                f_out.write(f_in.read())
            os.remove(src)
            return ['--config', dst]
        ok_c = not case('copied-config', copied)
        # No arguments beyond --capture-receiver: usage, nothing.
        ok_d = not case('no-arguments', lambda l: []) and r['no-arguments']['exited'] == 2
        # Settings named: their records, whatever the config.
        named_dir = os.path.join(out, 'rc-named-desk')
        os.makedirs(named_dir, exist_ok=True)
        ok_f = case('named-settings', lambda l: ['--config', receiver_config(out, 'rc-f'), '--capture-settings',
                                                 os.path.join(named_dir, 'capture.json')],
                    settings_holds=os.path.join(named_dir, 'holds'))
        # A second receiver while one runs on the same config: it cannot have the port and
        # sweeps nothing (a record planted after the first one's sweep stays).
        local_e = os.path.join(out, 'rc-second')
        cfg_e = default_cfg(local_e)
        env_e = dict(os.environ, LOCALAPPDATA=local_e)
        with open(os.path.join(out, 'rc-second-first.log'), 'ab') as lf:
            first = subprocess.Popen([receiver_exe, '--capture-receiver', '--config', cfg_e], env=env_e, stdout=lf,
                                     stderr=lf, stdin=subprocess.DEVNULL)
        procs.append(first)
        time.sleep(4)
        ok_e = not case('second-receiver', lambda l: ['--config', cfg_e], local=local_e) and r['second-receiver']['exited'] not in (None, 0)
        r['passed'] = all((ok_a, ok_b, ok_c, ok_d, ok_e, ok_f))
        logs = ' '.join(v['log'] for v in r.values() if isinstance(v, dict))
        r['passed'] = r['passed'] and 'TOKEN' not in logs and 'SECRET' not in logs
        return r
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.wait()


def scenario_session_end_hang_then_next_start(bins, out, receiver_exe=None, **_):
    """The release hangs at a session end (time limit 3 s): the session end is held 3 s,
    no more; the PC then goes (the desktop and its helpers die); at the next start the
    receiver sweeps the record it left and gives the hold back."""
    if not receiver_exe:
        return dict(scenario='session end, the release hanging; the next start', passed=False, error='no --receiver-exe')
    local = os.path.join(out, 'n-hang-local')
    holds = os.path.join(local, 'Strehl')
    h, folder, st, agent = desktop_host(bins, out, 'n-hang', 30, timeout_s=3, holds=holds)
    r = dict(scenario='session end, the release hanging; the next start')
    rec = None
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        with open(st + '.slow-release', 'w') as f:
            f.write('60')
        w = agent_window(bins, agent)
        r['window'] = bool(w)
        if w:
            r['query'] = deliver(w, WM_QUERYENDSESSION, 0)
            r['end'] = deliver(w, WM_ENDSESSION, 1)
            r['block_ms'] = r['query']['held_ms'] + r['end']['held_ms']
        r['held_after_session_end'] = read(st) == 'held'
        # Windows ends the session: every process goes, the watchdog helper too.
        stop_all(agent, folder, h)
        agent = h = None
        records = [f for f in os.listdir(os.path.join(holds, 'holds')) if f.endswith('.json')]
        r['records_left'] = len(records)
        os.remove(st + '.slow-release')  # the appliance answers at the next start
        time.sleep(1)
        r['held_before_next_start'] = read(st) == 'held'
        t = now_ms()
        rec, log = start_receiver(receiver_exe, out, 'n-hang-receiver', local)
        ok = wait(lambda: read(st) == 'released', 30)
        rel = log_times(st, 'release arg=')
        r['released_after_receiver_start_ms'] = (rel[-1] - t) if ok and rel else None
        r['token_used'] = any('arg=[TOKEN-SECRET-456' in l for l in read(st + '.log').splitlines()[-2:])
        time.sleep(1)
        r['receiver_log'] = read(log)[-400:]
        r['passed'] = (r['kept'] and r['window'] and 2_500 <= r['block_ms'] <= 4_000 and r['held_after_session_end']
                       and r['records_left'] == 1 and r['held_before_next_start'] and ok and r['token_used']
                       and 'TOKEN' not in r['receiver_log'] and 'SECRET' not in r['receiver_log'])
        return r
    finally:
        if rec is not None and rec.poll() is None:
            rec.kill()
            rec.wait()
        stop_all(agent, holds, h)


def scenario_wake_finishes(bins, out, **_):
    """The release fails at the sleep notice (the appliance not answering); on waking it
    is finished at once (not at its next retry, 24 s on)."""
    h, folder, st, agent = desktop_host(bins, out, 'n-wake', 30)
    r = dict(scenario='wake after an unfinished release')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        w = agent_window(bins, agent)
        r['window'] = bool(w)
        if w:
            with open(st + '.fail-release', 'w') as f:
                f.write('always')
            r['notice'] = deliver(w, WM_POWERBROADCAST, PBT_APMSUSPEND)
            time.sleep(1)
            r['held_after_sleep_notice'] = read(st) == 'held'
            os.remove(st + '.fail-release')
            t = now_ms()
            r['wake'] = deliver(w, WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC)
            ok = wait(lambda: read(st) == 'released', 20)
            rel = log_times(st, 'release arg=')
            r['released_after_wake_ms'] = (rel[-1] - t) if ok and rel else None
        r['passed'] = (r['kept'] and r['window'] and r['held_after_sleep_notice']
                       and r.get('released_after_wake_ms') is not None and r['released_after_wake_ms'] < 5000)
        return r
    finally:
        stop_all(agent, folder, h)


# ----- decision 1b: the receiver's sweep at log-on -----


def scenario_receiver_sweep(bins, out, receiver_exe=None, **_):
    """The receiver at log-on: a left-over record is given back; a hold whose holder is
    alive is not; with no record, nothing."""
    if not receiver_exe:
        return dict(scenario='receiver sweep at start', passed=False, error='no --receiver-exe')
    r = dict(scenario='receiver sweep at start')
    procs = []
    try:
        # No record.
        empty = os.path.join(out, 'r-empty-local')
        os.makedirs(os.path.join(empty, 'Strehl'), exist_ok=True)
        p, log = start_receiver(receiver_exe, out, 'r-empty', empty)
        procs.append(p)
        time.sleep(4)
        r['no_record'] = dict(running=p.poll() is None, log=read(log)[-200:])
        # A living holder: its kept hold stays.
        local = os.path.join(out, 'r-live-local')
        h, folder, st, agent = desktop_host(bins, out, 'r-live', 60, holds=os.path.join(local, 'Strehl'))
        try:
            s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
            kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
            p, log = start_receiver(receiver_exe, out, 'r-live', local)
            procs.append(p)
            time.sleep(8)
            r['live_holder'] = dict(kept=kept, still_held=read(st) == 'held', log=read(log)[-200:])
            # Its holder dies with its helpers (a power cut): the next start gives it back.
            stop_all(agent, folder, h)
            agent = h = None
            p.kill()
            p.wait()
            held = read(st) == 'held'
            t = now_ms()
            p, log = start_receiver(receiver_exe, out, 'r-left', local)
            procs.append(p)
            ok = wait(lambda: read(st) == 'released', 30)
            rel = log_times(st, 'release arg=')
            time.sleep(1.5)  # the receiver logs after its pass
            r['left_over'] = dict(held_before=held, released=ok,
                                  after_start_ms=(rel[-1] - t) if ok and rel else None, log=read(log)[-300:])
        finally:
            stop_all(agent, folder, h)
        lo = r['left_over']
        r['passed'] = (r['no_record']['running'] and 'hold sweep' not in r['no_record']['log']
                       and r['live_holder']['kept'] and r['live_holder']['still_held']
                       and 'hold sweep' not in r['live_holder']['log']
                       and lo['held_before'] and lo['released'] and 'released' in lo['log']
                       and 'TOKEN' not in lo['log'] and 'SECRET' not in lo['log'])
        return r
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.wait()


# ----- decision 2: a Start takes the kept hold when pressed -----


def scenario_start_through_warm_up(bins, out, **_):
    """The kept time (8 s) ends while the next Start's camera warm-up (about 15 s) runs."""
    st = os.path.join(out, 'warm-fixture')
    h = Host(bins, os.path.join(out, 'warm'), [fixture_entry(bins, 'Heating', st, settle_s=8)], 'helper')
    h.start()
    r = dict(scenario='a Start whose warm-up outlasts the kept time')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        end1 = named(e1, 'finished')[0]['unix_ms']
        h.command({'op': 'disconnect'})
        h.until('off', lambda s: not s.get('connected') and not s['busy'], 30)
        h.command({'op': 'connect'})
        s = h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'], 30)
        here = s['position']
        h.command({'op': 'mark', 'start': True})
        h.command({'op': 'focus', 'target': here + 2})
        h.until('moved', lambda s: s['position'] == here + 2 and s['phase'] == 'ready' and not s['busy'])
        h.command({'op': 'mark', 'start': False})
        h.command({'op': 'camera_warm_up', 'rule': {'mode': 'minutes', 'max_rate_px_min': 0.2,
                                                   'minutes': 0.25, 'max_wait_min': 1.0}})
        h.command({'op': 'warm_up_wait', 'wait': True})
        s, e2 = stack(h, timeout=120)
        warm = named(e2, 'camera_warm_up')
        a = named(e2, 'hold_applied')
        r['warm_up'] = warm[0]['data'].get('outcome') if warm else None
        r['warm_up_s'] = warm[0]['data'].get('waited_s') if warm else None
        r['hold_applied_after_stack1_s'] = round((a[0]['unix_ms'] - end1) / 1000, 1) if a else None
        r['stack2'] = dict(kept_from_stack=a and a[0]['data'].get('kept_from_stack'), settle_ms=settle_ms(e2),
                           hold_runs=sess.hold_runs(st), releases=len(log_times(st, 'release arg=')))
        h.command({'op': 'hold_release_now', 'name': 'Heating'})
        wait(lambda: read(st) == 'released', 20)
        r['passed'] = (r['kept'] and r['warm_up'] == 'waited' and (r['hold_applied_after_stack1_s'] or 0) > 8
                       and r['stack2']['kept_from_stack'] is True and (r['stack2']['settle_ms'] or 0) < 1500
                       and r['stack2']['hold_runs'] == 1 and r['stack2']['releases'] == 0)
        return r
    finally:
        h.kill()


# ----- decision 3: switched off while kept -----


def scenario_switched_off_while_kept(bins, out, **_):
    st = os.path.join(out, 'off-fixture')
    h = Host(bins, os.path.join(out, 'off'), [fixture_entry(bins, 'Heating', st, settle_s=20)], 'helper')
    h.start()
    r = dict(scenario='a kept hold switched off is released at once')
    try:
        s, ev = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(ev, 'hold_kept')) and read(st) == 'held'
        t = now_ms()
        h.command({'op': 'hold_enable', 'name': 'Heating', 'enabled': False})
        ok = wait(lambda: read(st) == 'released', 30)
        rel = log_times(st, 'release arg=')
        r['released_after_switch_off_ms'] = (rel[-1] - t) if ok and rel else None
        wait(lambda: (row(h) or {}).get('state') == 'released', 5)
        r['ended'] = (row(h) or {}).get('ended')
        r['passed'] = r['kept'] and r['released_after_switch_off_ms'] is not None and r['released_after_switch_off_ms'] < 3000
        return r
    finally:
        h.kill()


# ----- decision 4: a Start while the kept release runs -----


def scenario_start_during_release(bins, out, **_):
    """A Start pressed while the kept hold's release is running (it takes 3 s): it waits
    for it, then holds afresh with the full settle; never refused, never unsettled."""
    st = os.path.join(out, 'during-fixture')
    h = Host(bins, os.path.join(out, 'during'), [fixture_entry(bins, 'Heating', st, settle_s=5)], 'helper')
    h.start()
    r = dict(scenario='a Start while the kept release runs')
    try:
        s, ev = stack(h, lambda: h.plan_and_start(planes=3))
        r['kept'] = bool(named(ev, 'hold_kept')) and read(st) == 'held'
        with open(st + '.slow-release', 'w') as f:
            f.write('3')
        wait(lambda: 'release started' in read(st + '.log'), 30, 0.02)
        t = now_ms()
        s, e2 = stack(h, timeout=120)
        a = named(e2, 'hold_applied')
        refused = s.get('message') if not a else None
        rel = log_times(st, 'release arg=')
        holds_after = [x for x in log_times(st, 'hold was=') if x > t]
        rel = [x for x in rel if x > t - 5000]
        r['stack2'] = dict(refused=refused, settle_ms=settle_ms(e2), adopted=a and a[0]['data'].get('adopted'),
                           held_again_after_release=bool(rel and holds_after and holds_after[0] > rel[0]),
                           phase=s.get('phase'))
        os.remove(st + '.slow-release')
        wait(lambda: read(st) == 'released', 30)
        r['passed'] = (r['kept'] and not refused and not r['stack2']['adopted'] and (r['stack2']['settle_ms'] or 0) >= 5000
                       and r['stack2']['held_again_after_release'])
        return r
    finally:
        h.kill()


# ----- the desktop itself -----


def scenario_desktop_sleep(bins, out, exe=None, **_):
    """The real desktop (scratch Capture settings and LOCALAPPDATA) runs a kept desktop
    hold; its words for it; a sleep notice to its notice window gives it back."""
    if not exe:
        return dict(scenario='the desktop itself: sleep notice', passed=False, error='no --exe')
    desk = os.path.join(out, 'd-desktop')
    local = os.path.join(desk, 'local')
    os.makedirs(local, exist_ok=True)
    env = dict(os.environ, LOCALAPPDATA=local)
    st = os.path.join(desk, 'fixture')
    e = fixture_entry(bins, 'Fan', st)
    with open(os.path.join(desk, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name='Fan', hold=e['hold'], release=e['release'], check=e['check'],
                                  timeout_s=10)]}, f)
    h = Host(bins, os.path.join(out, 'd-host'),
             [dict(name='Fan', route='command', on='desktop', on_fail='stop', settle_s=30)], 'helper')
    session = os.path.join(out, 'd-session.json')
    settings = os.path.join(desk, 'capture.json')
    r = dict(scenario='the desktop itself: sleep notice')
    launched = None
    h.start()
    try:
        with open(settings, 'w') as f:
            json.dump({'controller': h.url(), 'pairing_key': h.key,
                       'receiver_config': os.path.join(desk, 'receiver.json')}, f)
        launched = subprocess.Popen([sys.executable, '-I', CTL, '--exe', exe, '--session-file', session,
                                     '--timeout', '120', 'launch', '--capture', '--capture-settings', settings,
                                     '--catalog', os.path.join(desk, 'catalog.json'), '--wait'],
                                    env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 120)
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3), 180)
        r['kept'] = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        time.sleep(3)
        p = subprocess.run([sys.executable, '-I', CTL, '--exe', exe, '--session-file', session, 'plan-view'],
                           capture_output=True, text=True, env=env)
        try:
            view = json.loads(p.stdout.strip().splitlines()[-1])
            holds = ((view.get('data') or {}).get('plan_view') or {}).get('holds') or {}
        except (ValueError, IndexError):
            holds = {}
        r['words'] = holds.get('standing')
        # The desktop's own process, found by its image path; its notice window.
        pids = [int(x) for x in subprocess.run(['powershell', '-NoProfile', '-Command',
                f"(Get-Process | Where-Object {{ $_.Path -eq '{exe}' }}).Id"],
                capture_output=True, text=True).stdout.split()]
        wins = [(pid, notice_window(pid, exe)) for pid in pids]
        wins = [(pid, w) for pid, w in wins if w]
        r['notice_windows'] = len(wins)
        if len(wins) == 1:
            t = now_ms()
            r['notice'] = deliver(wins[0][1], WM_POWERBROADCAST, PBT_APMSUSPEND)
            ok = wait(lambda: read(st) == 'released', 10)
            rel = log_times(st, 'release arg=')
            r['released_after_notice_ms'] = (rel[-1] - t) if ok and rel else None
            deliver(wins[0][1], WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC)
        wait(lambda: (row(h, 'Fan') or {}).get('state') == 'released', 10)
        r['host_row'] = (row(h, 'Fan') or {}).get('state')
        words = json.dumps(r['words'])
        r['passed'] = (r['kept'] and len(wins) == 1 and r.get('released_after_notice_ms') is not None
                       and r['released_after_notice_ms'] < 3000 and r['host_row'] == 'released'
                       and 'press Release now and wait until it reads released before you switch off' in words)
        return r
    except Exception as ex:
        r['passed'] = False
        r['error'] = repr(ex)
        return r
    finally:
        if launched is not None:
            subprocess.run([sys.executable, '-I', CTL, '--exe', exe, '--session-file', session, 'shutdown'],
                           capture_output=True, text=True, env=env)
            try:
                launched.wait(timeout=30)
            except subprocess.TimeoutExpired:
                launched.kill()
        sess.kill_helpers(desk)
        h.kill()


SCENARIOS = (scenario_sleep_kept, scenario_sleep_capture, scenario_session_end_kept,
             scenario_session_end_hang_then_next_start, scenario_wake_finishes, scenario_receiver_sweep,
             scenario_start_through_warm_up, scenario_switched_off_while_kept, scenario_start_during_release,
             scenario_desktop_sleep, scenario_receiver_cases)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--exe')
    a.add_argument('--receiver-exe')
    a.add_argument('--only', nargs='*')
    args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    kw = dict(exe=args.exe and os.path.abspath(args.exe),
              receiver_exe=args.receiver_exe and os.path.abspath(args.receiver_exe))
    for f in SCENARIOS:
        if args.only and not any(o == f.__name__.replace('scenario_', '') for o in args.only):
            continue
        try:
            r = f(os.path.abspath(args.bin), os.path.abspath(args.out), **kw)
        except Exception as ex:
            r = dict(scenario=f.__name__, passed=False, error=repr(ex))
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
