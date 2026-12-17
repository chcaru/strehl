"""Review of lane hold-close: attacks on a clean close of the real desktop, as processes.

Copied by the lane after the review from `../reviews/hold-close/attacks.py` (1c4de68de), with its
harness path made local and two scenarios added, `session_end_then_close` (H1, the other order)
and `close_at_kept_end_sweep` (H2).

Built on the lane's harness (`../../hold-close/e2e-close.py`, itself on session-hold's). The real
`strehl-capture-headless --demo` on a scratch port, the hold fixture (a state file, never an
appliance), and the real desktop launched through `scripts/strehl-control.py` with scratch Capture
settings, catalog and LOCALAPPDATA. Messages go only to this script's own test desktop's windows,
found by process id and image path: WM_CLOSE to its main window, a minimise of that window, and
WM_QUERYENDSESSION / WM_ENDSESSION / WM_POWERBROADCAST to its hidden `StrehlHoldNotice` window.
Nothing is broadcast; the PC is never put to sleep, locked, logged off or shut down.

usage: python -I -B attacks.py --bin <host bins> --exe <desktop exe> --out <scratch> [--only NAME ...]
Prints one JSON line per scenario; exits 1 if any fails.
"""
import argparse, ctypes, ctypes.wintypes as wt, importlib.util, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ec', os.path.join(HERE, 'e2e-close.py'))
ec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ec)
r2, sess = ec.r2, ec.sess
Host, fixture_entry, read, now_ms = sess.Host, sess.fixture_entry, sess.read, sess.now_ms
named, row, wait, stack, events, runs_of = sess.named, sess.row, sess.wait, sess.stack, sess.events, sess.runs_of
Desktop, watch_row, alerts, connected, finish = ec.Desktop, ec.watch_row, ec.alerts, ec.connected, ec.finish
deliver, log_times = r2.deliver, r2.log_times
WM_QUERYENDSESSION, WM_ENDSESSION, WM_POWERBROADCAST = r2.WM_QUERYENDSESSION, r2.WM_ENDSESSION, r2.WM_POWERBROADCAST
PBT_APMSUSPEND, PBT_APMRESUMEAUTOMATIC = r2.PBT_APMSUSPEND, r2.PBT_APMRESUMEAUTOMATIC
user32 = ec.user32
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.IsIconic.argtypes = [wt.HWND]
SW_MINIMIZE = 6


def setup(bins, out, name, settle_s, timeout_s=10):
    desk = os.path.join(out, name + '-desktop')
    os.makedirs(desk, exist_ok=True)
    st = os.path.join(desk, 'fixture')
    e = fixture_entry(bins, 'Heating', st)
    with open(os.path.join(desk, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name='Heating', hold=e['hold'], release=e['release'], check=e['check'],
                                  timeout_s=timeout_s)]}, f)
    h = Host(bins, os.path.join(out, name + '-host'),
             [dict(name='Heating', route='command', on='desktop', on_fail='stop', settle_s=settle_s)], 'helper')
    h.start()
    with open(os.path.join(desk, 'capture.json'), 'w') as f:
        json.dump({'controller': h.url(), 'pairing_key': h.key,
                   'receiver_config': os.path.join(desk, 'receiver.json')}, f)
    return h, desk, st


def notice_window(d, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        w = r2.notice_window(d.pid, d.exe)
        if w:
            return w
        time.sleep(0.2)
    return None


def main_window(d, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        w = ec.main_window(d.pid, d.exe)
        if w:
            return w
        time.sleep(0.2)
    return None


def post_close(w):
    return bool(user32.PostMessageW(w, ec.WM_CLOSE, 0, 0))


def kept_stack(h, st, r):
    s, e1 = stack(h, lambda: h.plan_and_start(planes=3), 400)
    r['stack1'] = dict(phase=s['phase'], kept=bool(named(e1, 'hold_kept')), fixture=read(st))
    return r['stack1']['kept'] and read(st) == 'held'


def releases(st):
    return len(log_times(st, 'release arg='))


def close_then_notice(bins, exe, out, name, notice):
    """A close gives back the kept hold (its release 3 s); 0.5 s into that release a session end
    (or a sleep) reaches this desktop. A session end must be held until that release is done (the
    kept row's own words: "A shut-down waits until it is given back"); a sleep waits its moment
    (1.5 s), as session-hold round 3 made both do for a release the host asked for."""
    h, desk, st = setup(bins, out, name, 8)
    r = dict(scenario=name)
    d1 = None
    try:
        d1 = Desktop(exe, out, desk, name + '-d1', gui=True)
        connected(h)
        if not kept_stack(h, st, r):
            r['error'] = 'not kept'
            return r
        time.sleep(2)
        nw, mw = notice_window(d1), main_window(d1)
        r['windows'] = bool(nw) and bool(mw)
        with open(st + '.slow-release', 'w') as f:
            f.write('3')
        t0 = now_ms()
        r['posted'] = post_close(mw)
        r['release_started'] = wait(lambda: bool(log_times(st, 'release started')), 20, 0.02)
        time.sleep(0.5)
        t = now_ms()
        if notice == 'session_end':
            q = deliver(nw, WM_QUERYENDSESSION, 0)
            e = deliver(nw, WM_ENDSESSION, 1)
            r.update(query=q, end=e)
            block = q['held_ms'] + e['held_ms']
        else:
            q = deliver(nw, WM_POWERBROADCAST, PBT_APMSUSPEND)
            r['suspend'] = q
            block = q['held_ms']
        r['block_ms'] = block
        ok = wait(lambda: read(st) == 'released', 20)
        rel = log_times(st, 'release arg=')
        r['release_done_after_notice_ms'] = (rel[-1] - t) if rel else None
        r['release_outlasted_block_ms'] = (rel[-1] - (t + block)) if rel else None
        if notice == 'sleep':
            r['resume'] = deliver(nw, WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC)
        r['exited'] = d1.gone(40)
        r['exit_after_close_ms'] = now_ms() - t0
        r['released'] = ok
        r['releases'] = releases(st)
        if notice == 'session_end':
            # As session-hold round 3's check: the release done by the end of the block.
            r['passed'] = bool(rel) and rel[-1] <= t + block + 200
        else:
            # A sleep waits at most 1.5 s; for a release with 2.5 s left it should wait about that.
            r['passed'] = block >= 1200
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        r['passed'] = False
        return r
    finally:
        finish(h, desk, [d1])
        for p in (st + '.slow-release',):
            if os.path.exists(p):
                os.remove(p)


def scenario_close_then_session_end(bins, exe, out):
    return close_then_notice(bins, exe, out, 'close-then-session-end', 'session_end')


def scenario_close_then_sleep(bins, exe, out):
    return close_then_notice(bins, exe, out, 'close-then-sleep', 'sleep')


def scenario_close_twice(bins, exe, out):
    """A slow release (6 s) at the close; closed again 0.5 s into it. The process must go at once,
    and the heating still come back (by the helper), never left held."""
    h, desk, st = setup(bins, out, 'close-twice', 8)
    r = dict(scenario='close-twice')
    d1 = None
    try:
        d1 = Desktop(exe, out, desk, 'close-twice-d1', gui=True)
        connected(h)
        if not kept_stack(h, st, r):
            r['error'] = 'not kept'
            return r
        time.sleep(2)
        mw = main_window(d1)
        with open(st + '.slow-release', 'w') as f:
            f.write('6')
        r['posted1'] = post_close(mw)
        r['release_started'] = wait(lambda: bool(log_times(st, 'release started')), 20, 0.02)
        time.sleep(0.5)
        t = now_ms()
        r['posted2'] = post_close(mw)
        r['exited'] = d1.gone(30)
        r['exit_after_second_ms'] = now_ms() - t
        r['rows'] = watch_row(h, 22)
        r['released'] = wait(lambda: read(st) == 'released', 30)
        r['fixture'] = read(st)
        r['releases'] = releases(st)
        r['desktop_log'] = d1.log_lines('hold close')
        r['passed'] = bool(r['exited'] and r['exit_after_second_ms'] < 3000 and r['released'])
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        r['passed'] = False
        return r
    finally:
        finish(h, desk, [d1])
        if os.path.exists(st + '.slow-release'):
            os.remove(st + '.slow-release')


def scenario_minimised(bins, exe, out):
    """The window minimised, then closed (from the taskbar). Does the close finish by itself?"""
    h, desk, st = setup(bins, out, 'minimised', 8)
    r = dict(scenario='minimised')
    d1 = None
    try:
        d1 = Desktop(exe, out, desk, 'minimised-d1', gui=True)
        connected(h)
        if not kept_stack(h, st, r):
            r['error'] = 'not kept'
            return r
        time.sleep(2)
        mw = main_window(d1)
        user32.ShowWindow(mw, SW_MINIMIZE)
        time.sleep(1)
        r['iconic'] = bool(user32.IsIconic(mw))
        t = now_ms()
        r['posted'] = post_close(mw)
        r['exited'] = d1.gone(45)
        r['exit_ms'] = now_ms() - t
        r['fixture_at_exit'] = read(st)
        rel = sess.released_at(st)
        r['released_after_close_ms'] = (rel - t) if rel and rel >= t else None
        r['rows'] = watch_row(h, 16)
        r['alerts'] = alerts(h)
        r['desktop_log'] = d1.log_lines('hold close')
        last = (r['rows'] or [{}])[-1]
        r['passed'] = bool(r['exited'] and r['exit_ms'] < 15000 and last.get('state') == 'released'
                           and last.get('ended') == 'by_hand' and not r['alerts'])
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        r['passed'] = False
        return r
    finally:
        finish(h, desk, [d1])


def scenario_host_down(bins, exe, out):
    """The host is gone when the desktop closes: the heating must still come back, and the close
    must not hang."""
    h, desk, st = setup(bins, out, 'host-down', 8)
    r = dict(scenario='host-down')
    d1 = None
    try:
        d1 = Desktop(exe, out, desk, 'host-down-d1', gui=True)
        connected(h)
        if not kept_stack(h, st, r):
            r['error'] = 'not kept'
            return r
        time.sleep(2)
        mw = main_window(d1)
        h.kill()
        time.sleep(1)
        t = now_ms()
        r['posted'] = post_close(mw)
        r['exited'] = d1.gone(60)
        r['exit_ms'] = now_ms() - t
        r['released'] = wait(lambda: read(st) == 'released', 30)
        rel = sess.released_at(st)
        r['released_after_close_ms'] = (rel - t) if rel and rel >= t else None
        r['releases'] = releases(st)
        r['desktop_log'] = d1.log_lines('hold close')
        r['passed'] = bool(r['exited'] and r['exit_ms'] < 20000 and r['released'])
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        r['passed'] = False
        return r
    finally:
        finish(h, desk, [d1])


def scenario_release_now_then_close(bins, exe, out):
    """Release now pressed (the phone page) on the kept hold, its release 3 s; the window closed 0.3
    s into it. Nothing may be left releasing or failing; the next Start must not be blocked."""
    h, desk, st = setup(bins, out, 'relnow-close', 8)
    r = dict(scenario='release-now-then-close')
    d1 = d2 = None
    try:
        d1 = Desktop(exe, out, desk, 'relnow-close-d1', gui=True)
        connected(h)
        if not kept_stack(h, st, r):
            r['error'] = 'not kept'
            return r
        time.sleep(2)
        mw = main_window(d1)
        with open(st + '.slow-release', 'w') as f:
            f.write('3')
        h.command({'op': 'hold_release_now', 'name': 'Heating'})
        r['release_started'] = wait(lambda: bool(log_times(st, 'release started')), 20, 0.02)
        time.sleep(0.3)
        t = now_ms()
        r['posted'] = post_close(mw)
        r['exited'] = d1.gone(40)
        r['exit_ms'] = now_ms() - t
        r['rows'] = watch_row(h, 40)
        r['fixture'] = read(st)
        r['releases'] = releases(st)
        r['alerts_after_close'] = alerts(h)
        r['desktop_log'] = d1.log_lines('hold close')
        os.remove(st + '.slow-release')
        r['next'], d2 = ec.next_stack(h, exe, out, desk, 'relnow-close')
        last = (r['rows'] or [{}])[-1]
        n = r['next']
        r['passed'] = bool(r['exited'] and r['fixture'] == 'released' and r['releases'] == 1
                           and last.get('state') == 'released'
                           and not any(x['state'] in ('failing', 'unknown') for x in r['rows'])
                           and not r['alerts_after_close'] and n.get('phase') == 'complete'
                           and not n.get('marks'))
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        r['passed'] = False
        return r
    finally:
        finish(h, desk, [d1, d2])
        if os.path.exists(st + '.slow-release'):
            os.remove(st + '.slow-release')


def scenario_close_at_kept_end(bins, exe, out, lead_ms=300):
    """The window closed `lead_ms` before the kept time ends (the host's own release, 2 s, starts
    then). Nothing may be left releasing or failing; the next Start must not be blocked."""
    name = f'kept-end-{lead_ms}'
    h, desk, st = setup(bins, out, name, 8)
    r = dict(scenario=name)
    d1 = d2 = None
    try:
        d1 = Desktop(exe, out, desk, name + '-d1', gui=True)
        connected(h)
        if not kept_stack(h, st, r):
            r['error'] = 'not kept'
            return r
        mw = main_window(d1)
        with open(st + '.slow-release', 'w') as f:
            f.write('2')
        until = (row(h) or {}).get('kept_until_unix_ms')
        r['kept_until_in_ms'] = (until - now_ms()) if until else None
        if not until:
            r['error'] = 'no kept_until'
            return r
        while now_ms() < until - lead_ms:
            time.sleep(0.005)
        t = now_ms()
        r['posted'] = post_close(mw)
        r['exited'] = d1.gone(40)
        r['exit_ms'] = now_ms() - t
        r['rows'] = watch_row(h, 40)
        r['fixture'] = read(st)
        r['releases'] = releases(st)
        r['alerts_after_close'] = alerts(h)
        r['desktop_log'] = d1.log_lines('hold close')
        os.remove(st + '.slow-release')
        r['next'], d2 = ec.next_stack(h, exe, out, desk, name)
        last = (r['rows'] or [{}])[-1]
        n = r['next']
        r['passed'] = bool(r['exited'] and r['fixture'] == 'released' and last.get('state') == 'released'
                           and not any(x['state'] in ('failing', 'unknown') for x in r['rows'])
                           and not r['alerts_after_close'] and n.get('phase') == 'complete'
                           and not n.get('marks'))
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        r['passed'] = False
        return r
    finally:
        finish(h, desk, [d1, d2])
        if os.path.exists(st + '.slow-release'):
            os.remove(st + '.slow-release')


def scenario_close_at_kept_end_late(bins, exe, out):
    return scenario_close_at_kept_end(bins, exe, out, lead_ms=-400)


def scenario_close_during_capture(bins, exe, out):
    """Closed while a capture runs (its own hold, after its settle): left as on main. Reports what
    happens; passes when the process goes at once and the heating comes back (by the helper)."""
    h, desk, st = setup(bins, out, 'during-capture', 3)
    r = dict(scenario='close-during-capture')
    d1 = None
    try:
        d1 = Desktop(exe, out, desk, 'during-capture-d1', gui=True)
        connected(h)
        mw = main_window(d1)
        before = h.state()['sequence_id']
        h.plan_and_start(planes=200)
        h.until('capturing', lambda s: s['sequence_id'] > before and (row(h) or {}).get('state') == 'held'
                and s['phase'] not in ('ready',), 120)
        time.sleep(5)
        r['phase_at_close'] = h.state()['phase']
        r['row_at_close'] = {k: (row(h) or {}).get(k) for k in ('state', 'standing')}
        t = now_ms()
        r['posted'] = post_close(mw)
        r['exited'] = d1.gone(40)
        r['exit_ms'] = now_ms() - t
        r['rows'] = watch_row(h, 20)
        r['released'] = wait(lambda: read(st) == 'released', 30)
        rel = sess.released_at(st)
        r['released_after_close_ms'] = (rel - t) if rel and rel >= t else None
        r['desktop_log'] = d1.log_lines('hold close')
        try:
            h.command({'op': 'stop'})
        except Exception as ex:
            r['stop'] = repr(ex)
        s = h.until('end', lambda s: s['phase'] in ('complete', 'stopped', 'fault') and not s['busy'], 120)
        ev = events(runs_of(h)[-1])
        r['marks'] = [x['data'] for x in named(ev, 'hold_marked')]
        r['end_phase'] = s['phase']
        r['passed'] = bool(r['exited'] and r['exit_ms'] < 3000 and r['released'])
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        r['passed'] = False
        return r
    finally:
        finish(h, desk, [d1])


def scenario_close_at_kept_end_sweep(bins, exe, out):
    """H2 (added by the lane): the window closed 60, 120, 200 and 300 ms after the kept time ends,
    where the host's row may read releasing before this desktop has picked up its request. Each
    must leave nothing releasing and the next Start unblocked."""
    runs = [scenario_close_at_kept_end(bins, exe, out, lead_ms=-ms) for ms in (60, 120, 200, 300)]
    return dict(scenario='kept-end-sweep', runs=runs, passed=all(r.get('passed') for r in runs))


def scenario_session_end_then_close(bins, exe, out):
    """H1, the other order (added by the lane): a session end begins giving the kept hold back (its
    release 6 s, time limit 20 s; `WM_QUERYENDSESSION` holds 4 s at most); the window is closed
    between the query and the end; `WM_ENDSESSION` must still be held until the release is done."""
    h, desk, st = setup(bins, out, 'end-then-close', 8, timeout_s=20)
    r = dict(scenario='session-end-then-close')
    d1 = None
    try:
        d1 = Desktop(exe, out, desk, 'end-then-close-d1', gui=True)
        connected(h)
        if not kept_stack(h, st, r):
            r['error'] = 'not kept'
            return r
        time.sleep(2)
        nw, mw = notice_window(d1), main_window(d1)
        r['windows'] = bool(nw) and bool(mw)
        with open(st + '.slow-release', 'w') as f:
            f.write('6')
        t = now_ms()
        r['query'] = deliver(nw, WM_QUERYENDSESSION, 0)
        r['posted'] = post_close(mw)
        time.sleep(0.5)
        r['end'] = deliver(nw, WM_ENDSESSION, 1)
        end_at = now_ms()
        ok = wait(lambda: read(st) == 'released', 20)
        rel = log_times(st, 'release arg=')
        r['release_done_after_query_ms'] = (rel[-1] - t) if rel else None
        r['release_outlasted_end_ms'] = (rel[-1] - end_at) if rel else None
        r['exited'] = d1.gone(40)
        r['released'] = ok
        r['releases'] = releases(st)
        r['desktop_log'] = d1.log_lines('hold close')
        # The end returns only once the release is done (within 200 ms of it).
        r['passed'] = bool(rel) and rel[-1] <= end_at + 200 and r['end']['held_ms'] >= 500
        return r
    except Exception as ex:
        r['error'] = repr(ex)
        r['passed'] = False
        return r
    finally:
        finish(h, desk, [d1])


SCENARIOS = (scenario_close_then_session_end, scenario_close_then_sleep, scenario_session_end_then_close,
             scenario_close_at_kept_end_sweep,
             scenario_close_twice,
             scenario_minimised, scenario_host_down, scenario_release_now_then_close,
             scenario_close_at_kept_end, scenario_close_at_kept_end_late, scenario_close_during_capture)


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
        failed |= not r.get('passed')
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
