"""Lane session-hold, process level: a hold kept between the stacks of a
session, on the real `strehl-capture-headless --demo`, the hold fixture and
the `hold-desktop-agent` example (c8a's harness, `../c8a/e2e-holds.py`).
Processes are killed with TerminateProcess; times come from the fixture's
own log and the runs' journals. Scratch folders only; never the owner's
settings.

usage: python -I e2e-session.py --bin <target/debug> --out <scratch> [--only NAME]
Prints one JSON line per scenario; exits 1 if any fails.
"""
import argparse, ctypes, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('e2e', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
e2e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e2e)
Host, fixture_entry, read, now_ms = e2e.Host, e2e.fixture_entry, e2e.read, e2e.now_ms
EXE = e2e.EXE


def runs_of(h):
    """The host's run folders, oldest first."""
    root = os.path.join(h.folder, 'journals')
    found = []
    for base, dirs, files in os.walk(root):
        if 'events.jsonl' in files:
            found.append(base)
    return sorted(found, key=lambda d: os.path.getmtime(os.path.join(d, 'events.jsonl')))


def events(run):
    with open(os.path.join(run, 'events.jsonl'), encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def named(ev, name):
    return [e for e in ev if e['event'] == name]


def stack(h, start=None, timeout=120):
    """Starts a stack (or `start()`), waits for its end; its journal's events."""
    before = h.state()['sequence_id']
    if start:
        start()
    else:
        h.command({'op': 'start'})
    s = h.until('the end', lambda s: s['sequence_id'] > before and s['phase'] in ('complete', 'stopped', 'fault')
                and not s['busy'], timeout)
    return s, events(runs_of(h)[-1])


def settle_ms(ev):
    """From the run's first hold to its first exposure (its `holds_settled`)."""
    a, s = named(ev, 'hold_applied'), named(ev, 'holds_settled')
    return (s[0]['unix_ms'] - a[0]['unix_ms']) if a and s else None


def row(h, name='Heating'):
    for a in h.state()['holds']['active']:
        if a['name'] == name:
            return a
    return None


def hold_runs(st):
    return read(st + '.log').count('hold was=')


def wait(pred, timeout, step=0.1):
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(step)
    return False


def released_at(st):
    for line in reversed(read(st + '.log').splitlines()):
        if ' release arg=' in line:
            return int(line.split()[0])
    return None


def scenario_session(bins, out):
    """Three stacks under one hold; a pause past its time; by hand; Stop."""
    st = os.path.join(out, 'session-fixture')
    h = Host(bins, os.path.join(out, 'session'), [fixture_entry(bins, 'Heating', st, settle_s=8)], 'helper')
    h.start()
    r = dict(scenario='three stacks, a pause, by hand, Stop')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=4))
        r['s1'] = dict(phase=s['phase'], settle_ms=settle_ms(e1), kept=bool(named(e1, 'hold_kept')),
                       fixture=read(st), kept_until=(row(h) or {}).get('kept_until_unix_ms'))
        s, e2 = stack(h)
        s, e3 = stack(h)
        end3 = named(e3, 'finished')[0]['unix_ms']
        r['s2'] = dict(settle_ms=settle_ms(e2), kept_from_stack=named(e2, 'hold_applied')[0]['data'].get('kept_from_stack'))
        r['s3'] = dict(settle_ms=settle_ms(e3), kept_from_stack=named(e3, 'hold_applied')[0]['data'].get('kept_from_stack'))
        r['hold_runs_after_3'] = hold_runs(st)
        # The pause: released at its time (8 s after the third stack's end).
        ok = wait(lambda: read(st) == 'released', 30)
        rel = released_at(st)
        # The fixture writes its state before it exits; the host's row follows.
        wait(lambda: (row(h) or {}).get('state') == 'released', 10)
        r['pause'] = dict(released=ok, after_end_ms=(rel - end3) if rel else None, ended=(row(h) or {}).get('ended'))
        s, e4 = stack(h)
        r['s4_after_pause'] = dict(settle_ms=settle_ms(e4), adopted=named(e4, 'hold_applied')[0]['data'].get('adopted'),
                                   hold_runs=hold_runs(st))
        # By hand: Release now on the kept hold.
        held_before = read(st) == 'held'
        t = now_ms()
        try:
            h.command({'op': 'hold_release_now', 'name': 'Heating'})
        except RuntimeError as ex:
            r['by_hand_refused'] = str(ex)
        ok = wait(lambda: read(st) == 'released', 30)
        rel = released_at(st)
        wait(lambda: (row(h) or {}).get('state') == 'released', 10)
        r['by_hand'] = dict(kept_before=held_before, released=ok, after_ms=(rel - t) if rel else None,
                            ended=(row(h) or {}).get('ended'))
        s, e5 = stack(h)
        r['s5_after_by_hand'] = dict(settle_ms=settle_ms(e5), hold_runs=hold_runs(st))
        # Stop: a long stack taken over from the kept hold, stopped.
        before = h.state()['sequence_id']
        h.command({'op': 'start'})
        h.until('two planes', lambda s: s['sequence_id'] > before and s['completed'] >= 2, 60)
        t = now_ms()
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 60)
        ok = wait(lambda: read(st) == 'released', 30)
        rel = released_at(st)
        e6 = events(runs_of(h)[-1])
        r['stop'] = dict(released=ok, after_ms=(rel - t) if rel else None,
                         ended=[x['data'].get('ended') for x in named(e6, 'hold_released')],
                         kept=bool(named(e6, 'hold_kept')), hold_runs=hold_runs(st))
        r['passed'] = (r['s1']['kept'] and r['s1']['fixture'] == 'held' and r['s1']['settle_ms'] >= 8000
                       and r['s2']['settle_ms'] < 1500 and r['s3']['settle_ms'] < 1500
                       and r['s2']['kept_from_stack'] and r['s3']['kept_from_stack'] and r['hold_runs_after_3'] == 1
                       and r['pause']['released'] and r['pause']['ended'] == 'between_stacks'
                       and 7000 <= (r['pause']['after_end_ms'] or 0) <= 14000
                       and r['s4_after_pause']['settle_ms'] >= 8000 and not r['s4_after_pause']['adopted']
                       and r['s4_after_pause']['hold_runs'] == 2
                       and r['by_hand']['kept_before'] and r['by_hand']['released'] and r['by_hand']['ended'] == 'by_hand'
                       and r['s5_after_by_hand']['settle_ms'] >= 8000 and r['s5_after_by_hand']['hold_runs'] == 3
                       and r['stop']['released'] and r['stop']['ended'] == ['capture_end'] and not r['stop']['kept']
                       and r['stop']['hold_runs'] == 3)
        r['journal_leaks'] = e2e.journal_clean(h.folder)
        r['passed'] = r['passed'] and not r['journal_leaks']
        return r
    finally:
        h.kill()


def scenario_cap(bins, out):
    """The cap counts from the first hold-on across stacks: said before the
    second Start, and it releases the hold mid-stack, marked."""
    st = os.path.join(out, 'cap-fixture')
    h = Host(bins, os.path.join(out, 'cap'), [fixture_entry(bins, 'Heating', st, settle_s=3, max_minutes=1)], 'helper')
    h.start()
    r = dict(scenario='the cap across a session')
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=4))
        held_at = named(e1, 'hold_applied')[0]['data']['held_at_unix_ms']
        r['s1'] = dict(kept=bool(named(e1, 'hold_kept')))
        # A long plan for the second stack.
        here = h.state()['position']
        h.command({'op': 'focus', 'target': here + 1999})
        h.until('moved', lambda s: s['position'] == here + 1999 and s['phase'] in ('ready', 'complete') and not s['busy'])
        h.command({'op': 'mark', 'start': False})
        h.until('planned', lambda s: (s.get('planned') or 0) > 1000)
        plan = h.state()['holds']['plan']
        r['plan_before_start'] = dict(settle_s=plan.get('settle_s'), caps=plan.get('caps'))
        before = h.state()['sequence_id']
        h.command({'op': 'start'})
        ok = wait(lambda: read(st) == 'released', 90, 0.2)
        rel = released_at(st)
        r['cap_release_after_hold_on_ms'] = (rel - held_at) if rel else None
        h.until('a few more planes', lambda s: s['sequence_id'] > before, 30)
        time.sleep(3)
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 60)
        e2 = events(runs_of(h)[-1])
        marks = [x['data'] for x in named(e2, 'hold_marked')]
        r['s2'] = dict(adopted=named(e2, 'hold_applied')[0]['data'].get('kept_from_stack'), marks=marks,
                       released=[x['data'].get('ended') for x in named(e2, 'hold_released')],
                       held=named(e2, 'holds')[0]['data']['held'])
        caps = r['plan_before_start']['caps'] or []
        r['passed'] = (r['s1']['kept'] and r['plan_before_start']['settle_s'] == 0 and len(caps) == 1
                       and caps[0].get('kept') is True and 'it has been held' in caps[0]['message']
                       and ok and 59000 <= (r['cap_release_after_hold_on_ms'] or 0) <= 66000
                       and r['s2']['adopted'] and any(m['reason'] == 'cap' for m in marks)
                       and r['s2']['released'] == ['cap'] and r['s2']['held'] is False)
        return r
    finally:
        h.kill()


def scenario_kill_host(bins, out):
    """The host dies while a hold is kept: the detached watchdog releases it."""
    st = os.path.join(out, 'killhost-fixture')
    h = Host(bins, os.path.join(out, 'killhost'), [fixture_entry(bins, 'Heating', st, settle_s=30)], 'helper')
    h.start()
    s, e1 = stack(h, lambda: h.plan_and_start(planes=3), 180)
    kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
    t = now_ms()
    h.kill()
    ok = wait(lambda: read(st) == 'released', 60)
    rel = released_at(st)
    return dict(scenario='the host dies while a hold is kept', kept=kept, released=ok,
                after_kill_ms=(rel - t) if rel else None, passed=kept and ok and rel - t < 60000)


def scenario_restart(bins, out):
    """The host's power is cut while a hold is kept (no watchdog runs): held
    until it starts again; its start-up sweep releases it."""
    st = os.path.join(out, 'restart-fixture')
    h = Host(bins, os.path.join(out, 'restart'), [fixture_entry(bins, 'Heating', st, settle_s=30)], 'timer')
    h.start()
    s, e1 = stack(h, lambda: h.plan_and_start(planes=3), 180)
    kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
    h.kill()
    time.sleep(12)
    control_held = read(st) == 'held'
    t = now_ms()
    h.start()
    ok = wait(lambda: read(st) == 'released', 30)
    rel = released_at(st)
    sweep = h.state()['holds'].get('startup_sweep')
    h.kill()
    return dict(scenario='the host restarts while a hold is kept', kept=kept, control_held_12s=control_held,
                released=ok, after_start_ms=(rel - t) if rel else None, startup_sweep=sweep,
                passed=kept and control_held and ok)


def desktop_host(bins, out, name, settle_s):
    h = Host(bins, os.path.join(out, name + '-host'),
             [dict(name='Fan', route='command', on='desktop', on_fail='stop', settle_s=settle_s)], 'helper')
    folder, st = e2e.desktop_folder(bins, out, name + '-desktop')
    h.start()
    agent = e2e.start_agent(bins, h, folder)
    h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
    return h, folder, st, agent


def scenario_desktop_time(bins, out):
    """An `on: desktop` hold kept, no Start: the host has its desktop release
    it at its time; the desktop runs the release with the first token."""
    h, folder, st, agent = desktop_host(bins, out, 'desk-time', 6)
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        end = named(e1, 'finished')[0]['unix_ms']
        kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        ok = wait(lambda: read(st) == 'released', 40)
        rel = released_at(st)
        wait(lambda: (row(h, 'Fan') or {}).get('state') == 'released', 10)
        token = 'release arg=[TOKEN-SECRET-456 was=running]' in read(st + '.log')
        return dict(scenario='a desktop hold kept, released at its time', kept=kept, released=ok,
                    after_end_ms=(rel - end) if rel else None, ended=(row(h, 'Fan') or {}).get('ended'),
                    token=token, alerts=h.state()['holds']['alerts'],
                    passed=kept and ok and token and (row(h, 'Fan') or {}).get('ended') == 'between_stacks'
                    and 5000 <= (rel - end) <= 15000)
    finally:
        if agent.poll() is None: agent.kill()
        h.kill()


def kill_helpers(folder):
    """Kills the desktop's watchdog helpers sweeping `folder` (a control)."""
    for p in e2e.helper_parents(os.path.join(folder, 'holds')):
        subprocess.run(['taskkill', '/PID', str(p['pid']), '/F'], capture_output=True)


def scenario_desktop_dies(bins, out):
    """The desktop dies (or closes) while its hold is kept: its watchdog puts
    it back. Control: with its watchdog killed too, it stays held."""
    r = dict(scenario='the desktop dies while its hold is kept')
    for control in (False, True):
        h, folder, st, agent = desktop_host(bins, out, 'desk-dies' + ('-control' if control else ''), 30)
        try:
            s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
            kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
            if control:
                kill_helpers(folder)
            t = now_ms()
            agent.kill(); agent.wait()
            if control:
                time.sleep(1)
                kill_helpers(folder)
                still = not wait(lambda: read(st) == 'released', 20)
                # Put it back: a desktop started on that folder sweeps it.
                agent = e2e.start_agent(bins, h, folder)
                back = wait(lambda: read(st) == 'released', 30)
                r['control'] = dict(kept=kept, held_20s_without_watchdog=still, put_back_by_a_new_desktop=back)
            else:
                ok = wait(lambda: read(st) == 'released', 60)
                rel = released_at(st)
                unknown = wait(lambda: (row(h, 'Fan') or {}).get('state') == 'unknown', 30)
                r['kill'] = dict(kept=kept, released=ok, after_kill_ms=(rel - t) if rel else None,
                                 host_says_unknown=unknown)
        finally:
            if agent.poll() is None: agent.kill()
            h.kill()
    k, c = r['kill'], r['control']
    r['passed'] = (k['kept'] and k['released'] and k['after_kill_ms'] < 60000 and k['host_says_unknown']
                   and c['kept'] and c['held_20s_without_watchdog'] and c['put_back_by_a_new_desktop'])
    return r


def scenario_desktop_host_dies(bins, out):
    """The host dies while a desktop's hold is kept: the desktop puts it back
    (it loses the host for 30 s)."""
    h, folder, st, agent = desktop_host(bins, out, 'desk-hostdies', 30)
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        t = now_ms()
        h.kill()
        ok = wait(lambda: read(st) == 'released', 75)
        rel = released_at(st)
        return dict(scenario='the host dies while a desktop hold is kept', kept=kept, released=ok,
                    after_kill_ms=(rel - t) if rel else None,
                    passed=kept and ok and rel - t < 60000)
    finally:
        if agent.poll() is None: agent.kill()
        if h.proc.poll() is None: h.kill()


def suspend(pid, on):
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    ntdll = ctypes.WinDLL('ntdll')
    k32.OpenProcess.restype = ctypes.c_void_p
    hp = k32.OpenProcess(0x1F0FFF, False, pid)
    (ntdll.NtSuspendProcess if on else ntdll.NtResumeProcess)(ctypes.c_void_p(hp))
    k32.CloseHandle(ctypes.c_void_p(hp))


def scenario_desktop_asleep(bins, out):
    """The link drops or the PC sleeps (the desktop suspended) past the kept
    hold's time: the host cannot have it released then; once the desktop runs
    again it puts the hold back by itself (the host no longer wants it)."""
    h, folder, st, agent = desktop_host(bins, out, 'desk-asleep', 6)
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        suspend(agent.pid, True)
        time.sleep(30)
        held_while_asleep = read(st) == 'held'
        host_row = row(h, 'Fan')
        t = now_ms()
        suspend(agent.pid, False)
        ok = wait(lambda: read(st) == 'released', 90)
        rel = released_at(st)
        time.sleep(2)
        return dict(scenario='the desktop asleep past the kept time', kept=kept,
                    held_while_asleep=held_while_asleep, host_row_while_asleep=host_row and dict(
                        state=host_row.get('state'), ended=host_row.get('ended')),
                    released=ok, after_wake_ms=(rel - t) if rel else None,
                    host_row_after=(row(h, 'Fan') or {}).get('state'), alerts=h.state()['holds']['alerts'],
                    passed=kept and ok and rel - t < 60000)
    finally:
        if agent.poll() is None:
            suspend(agent.pid, False)
            agent.kill()
        h.kill()


def scenario_desktop_lost_at_its_time(bins, out):
    """The desktop silent for longer than the host waits for it (15 s) when
    the kept hold's time comes: the host says its state is unknown, with the
    "check it by hand" notice; once the desktop runs again the host asks it,
    it puts the hold back, and the notice clears by itself."""
    h, folder, st, agent = desktop_host(bins, out, 'desk-lost', 20)
    try:
        s, e1 = stack(h, lambda: h.plan_and_start(planes=3))
        kept = bool(named(e1, 'hold_kept')) and read(st) == 'held'
        suspend(agent.pid, True)
        unknown = wait(lambda: (row(h, 'Fan') or {}).get('state') == 'unknown', 60)
        # The kept time (20 s) passes with the desktop still silent.
        told = wait(lambda: any(a.get('unknown') and 'check it by hand' in a.get('message', '')
                                for a in h.state()['holds']['alerts']), 60)
        row_told = row(h, 'Fan') or {}
        unknown = unknown and row_told.get('state') == 'unknown' and row_told.get('ended') == 'desktop_lost'
        held_while_asleep = read(st) == 'held'
        t = now_ms()
        suspend(agent.pid, False)
        ok = wait(lambda: read(st) == 'released', 90)
        rel = released_at(st)
        cleared = wait(lambda: not h.state()['holds']['alerts'], 60)
        return dict(scenario='the desktop lost when the kept time came', kept=kept, host_unknown=unknown,
                    told_check_by_hand=told, held_while_asleep=held_while_asleep, released=ok,
                    after_wake_ms=(rel - t) if rel else None, notice_cleared=cleared,
                    row_after=(row(h, 'Fan') or {}).get('state'),
                    passed=kept and unknown and told and ok and rel - t < 60000 and cleared)
    finally:
        if agent.poll() is None:
            suspend(agent.pid, False)
            agent.kill()
        h.kill()


SCENARIOS = (scenario_session, scenario_cap, scenario_kill_host, scenario_restart, scenario_desktop_time,
             scenario_desktop_dies, scenario_desktop_host_dies, scenario_desktop_asleep,
             scenario_desktop_lost_at_its_time)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--only')
    args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for f in SCENARIOS:
        if args.only and args.only not in f.__name__:
            continue
        try:
            r = f(os.path.abspath(args.bin), os.path.abspath(args.out))
        except Exception as ex:
            r = dict(scenario=f.__name__, passed=False, error=repr(ex))
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
