"""Review of lane session-hold: attacks on the kept hold, as real processes.

The real `strehl-capture-headless --demo`, the hold fixture and the
`hold-desktop-agent` example, through the lane's harness
(`../../session-hold/e2e-session.py`, itself on c8a's `e2e-holds.py`).
Scratch folders only; never the owner's settings, the rig or the Pi.

usage: python -I attacks.py --bin <target/debug> --out <scratch> [--base <base target/debug>]
                            [--only NAME ...]
Prints one JSON line per scenario; exits 1 if any scenario breaks a safety rule.

Two rules are checked everywhere a stack is shot:
  unheld:    the appliance read released at any instant between the stack's
             `holds_settled` and its end, with the stack not marked;
  unsettled: the stack's hold was put on (not taken over) and its first
             exposure came sooner than the settle after it; or it was taken
             over although the appliance was released (by anything) since the
             stack before.
"""
import argparse, importlib.util, json, os, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    'sess', os.path.join(HERE, '..', '..', 'session-hold', 'e2e-session.py'))
sess = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sess)
e2e = sess.e2e
Host, fixture_entry, read, now_ms = sess.Host, sess.fixture_entry, sess.read, sess.now_ms
named, events, runs_of, row, wait, stack, settle_ms = (sess.named, sess.events, sess.runs_of, sess.row,
                                                      sess.wait, sess.stack, sess.settle_ms)


class Sampler:
    """Polls the fixture's state file every 5 ms; keeps (unix ms, state) at each change."""

    def __init__(self, st):
        self.st, self.seen, self.stop = st, [], False
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()

    def run(self):
        last = None
        while not self.stop:
            s = read(self.st)
            if s and s != last:
                self.seen.append((now_ms(), s))
                last = s
            time.sleep(0.005)

    def close(self):
        self.stop = True
        self.t.join()

    def between(self, a, b):
        """States seen in [a, b], with the state in force at a."""
        before = [s for t, s in self.seen if t <= a]
        out = ([(a, before[-1])] if before else []) + [(t, s) for t, s in self.seen if a < t <= b]
        return out


def fixture_log_lines(st, a, b, what):
    out = []
    for line in read(st + '.log').splitlines():
        parts = line.split(' ', 1)
        if len(parts) == 2 and parts[0].isdigit() and a <= int(parts[0]) <= b and what in parts[1]:
            out.append(int(parts[0]))
    return out


def judge(ev, sampler, st, settle_s, prev_end_ms):
    """One stack's verdict against the two rules; `prev_end_ms` is the end of the stack before."""
    r = {}
    applied = named(ev, 'hold_applied')
    settled = named(ev, 'holds_settled')
    finished = named(ev, 'finished') or named(ev, 'stopped') or ev[-1:]
    if not applied:
        r['shot'] = False
        r['message'] = [e['data'] for e in ev if e['event'] in ('refused', 'not_started', 'start_refused')][:2]
        return r
    r['shot'] = True
    d = applied[0]['data']
    r['adopted'] = bool(d.get('adopted'))
    r['kept_from_stack'] = bool(d.get('kept_from_stack'))
    r['settle_ms'] = settle_ms(ev)
    t_settled = settled[0]['unix_ms'] if settled else applied[0]['unix_ms']
    t_end = finished[0]['unix_ms']
    seen = sampler.between(t_settled, t_end)
    marks = [m['data'] for m in named(ev, 'hold_marked')]
    r['marks'] = [(m.get('reason'), m.get('from_plane')) for m in marks]
    r['released_while_shooting'] = any(s == 'released' for _, s in seen)
    r['unheld'] = r['released_while_shooting'] and not marks
    if r['adopted']:
        # Taken over: nothing may have released the appliance since the stack before ended.
        rel = fixture_log_lines(st, prev_end_ms or 0, applied[0]['unix_ms'], ' release arg=')
        gone = [s for _, s in sampler.between(prev_end_ms or 0, applied[0]['unix_ms']) if s != 'held']
        r['released_since_last'] = bool(rel or gone)
        r['unsettled'] = r['released_since_last']
    else:
        holds = fixture_log_lines(st, (prev_end_ms or 0), t_settled, 'hold was=')
        last_hold = max(holds) if holds else None
        r['hold_to_settled_ms'] = (t_settled - last_hold) if last_hold else None
        r['unsettled'] = last_hold is not None and (t_settled - last_hold) < settle_s * 1000 - 50
    r['held'] = (named(ev, 'holds') or [{'data': {}}])[0]['data'].get('held')
    r['kept'] = bool(named(ev, 'hold_kept'))
    return r


def dump(h, out, name):
    """The host's whole state, appended to a file, for the secrets check."""
    try:
        with open(os.path.join(out, name), 'a', encoding='utf-8') as f:
            f.write(json.dumps(h.state()) + '\n')
    except Exception:
        pass


def end_of(ev):
    f = named(ev, 'finished') or named(ev, 'stopped') or ev[-1:]
    return f[0]['unix_ms']


def until_ms(t_ms):
    d = t_ms - now_ms()
    if d > 0:
        time.sleep(d / 1000.0)


def safe_stack(h, start=None, timeout=120):
    try:
        return stack(h, start, timeout)
    except RuntimeError as ex:
        return None, [{'event': 'harness', 'unix_ms': now_ms(), 'data': {'error': str(ex)}}]


# ---------------------------------------------------------------------------


def scenario_last_second(bins, out, base=None, desktop=False):
    """A Start pressed around the end of the kept time: before, at, and just after it.
    Does the clock release a hold the Start has just taken over, or does the Start
    take over what the clock has just released?"""
    settle = 5
    name = 'Fan' if desktop else 'Heating'
    if desktop:
        h, folder, st, agent = sess.desktop_host(bins, out, 'last-desk', settle)
    else:
        st = os.path.join(out, 'last-host-fixture')
        h = Host(bins, os.path.join(out, 'last-host'), [fixture_entry(bins, name, st, settle_s=settle)], 'helper')
        h.start()
        agent = None
    sampler = Sampler(st)
    r = dict(scenario='last second' + (' (desktop hold)' if desktop else ' (host hold)'), runs=[])
    bad = False
    try:
        s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3))
        prev_end = end_of(ev)
        offsets = [-1500, -400, -150, -60, -20, 0, 20, 60, 120, 200, 300, 500]
        for off in offsets:
            kr = row(h, name) or {}
            ku = kr.get('kept_until_unix_ms')
            if not ku:
                # Not kept (the last Start was refused or did not complete): a fresh stack keeps it.
                s, ev = safe_stack(h)
                prev_end = end_of(ev)
                kr = row(h, name) or {}
                ku = kr.get('kept_until_unix_ms')
                if not ku:
                    r['runs'].append(dict(offset=off, error='not kept', row=kr))
                    continue
            until_ms(ku + off)
            t_start = now_ms()
            s, ev = safe_stack(h, timeout=60)
            dump(h, out, 'last-state.json')
            j = judge(ev, sampler, st, settle, prev_end)
            j.update(offset_ms=off, start_minus_kept_ms=t_start - ku, phase=s and s.get('phase'),
                     message=(s or {}).get('message') if not j.get('shot') else None)
            r['runs'].append(j)
            bad |= bool(j.get('unheld') or j.get('unsettled'))
            prev_end = end_of(ev)
        # Leave nothing held: the last kept hold is released at its time.
        ok = wait(lambda: read(st) == 'released', settle + 30)
        r['released_at_the_end'] = ok
        r['passed'] = not bad and ok
        return r
    finally:
        sampler.close()
        if agent is not None and agent.poll() is None:
            agent.kill()
        h.kill()


def scenario_last_second_desktop(bins, out, base=None):
    return scenario_last_second(bins, out, base, desktop=True)


def write_holds(h, holds):
    with open(os.path.join(h.folder, 'holds.json'), 'w') as f:
        json.dump({'watchdog': 'helper', 'holds': holds}, f, indent=1)


def scenario_settle_raised(bins, out, base=None):
    """The hold's settle is raised in the settings during the kept time (6 s to 40 s):
    does the next Start wait until 40 s after the hold went on?"""
    st = os.path.join(out, 'raise-fixture')
    h = Host(bins, os.path.join(out, 'raise'), [fixture_entry(bins, 'Heating', st, settle_s=6)], 'helper')
    h.start()
    sampler = Sampler(st)
    r = dict(scenario='settle raised during the kept time')
    try:
        s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3))
        held_at = named(ev, 'hold_applied')[0]['data']['held_at_unix_ms']
        prev_end = end_of(ev)
        write_holds(h, [fixture_entry(bins, 'Heating', st, settle_s=40)])
        time.sleep(0.5)
        r['plan_settle_s'] = h.state()['holds'].get('plan', {}).get('settle_s')
        s, ev2 = safe_stack(h, timeout=180)
        j = judge(ev2, sampler, st, 40, prev_end)
        first = named(ev2, 'holds_settled')
        j['first_exposure_after_hold_on_s'] = round((first[0]['unix_ms'] - held_at) / 1000, 1) if first else None
        r['stack2'] = j
        # The rule here: 40 s from the hold going on, since the appliance was held throughout.
        r['unsettled_by_new_settle'] = j.get('shot') and (j['first_exposure_after_hold_on_s'] or 0) < 39.5
        h.command({'op': 'hold_release_now', 'name': 'Heating'})
        wait(lambda: read(st) == 'released', 20)
        r['passed'] = not r['unsettled_by_new_settle'] and not j.get('unheld')
        return r
    finally:
        sampler.close()
        h.kill()


def scenario_disabled_while_kept(bins, out, base=None):
    """The hold is switched off (hold_enable false) during the kept time: is it given
    back then, at its time, or at the next Start?"""
    st = os.path.join(out, 'disable-fixture')
    h = Host(bins, os.path.join(out, 'disable'), [fixture_entry(bins, 'Heating', st, settle_s=20)], 'helper')
    h.start()
    r = dict(scenario='hold switched off during the kept time')
    try:
        s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3))
        end = end_of(ev)
        r['kept'] = bool(named(ev, 'hold_kept')) and read(st) == 'held'
        h.command({'op': 'hold_enable', 'name': 'Heating', 'enabled': False})
        t = now_ms()
        released_soon = wait(lambda: read(st) == 'released', 5)
        r['released_within_5s_of_switching_off'] = released_soon
        r['row_after_switch_off'] = {k: (row(h) or {}).get(k) for k in ('state', 'standing', 'kept_until_unix_ms')}
        ok = wait(lambda: read(st) == 'released', 40)
        rel = sess.released_at(st)
        r['released_after_end_s'] = round((rel - end) / 1000, 1) if rel else None
        r['ended'] = (row(h) or {}).get('ended')
        r['passed'] = ok  # safety: released by its time at the latest
        return r
    finally:
        h.kill()


def scenario_changed_by_hand_and_back(bins, out, base=None):
    """During the kept time the appliance is put back by hand (it may run) and then held
    again by hand. The next Start reads it held: is the settle paid?"""
    st = os.path.join(out, 'byhand-fixture')
    h = Host(bins, os.path.join(out, 'byhand'), [fixture_entry(bins, 'Heating', st, settle_s=20)], 'helper')
    h.start()
    sampler = Sampler(st)
    r = dict(scenario='changed by hand and back during the kept time')
    try:
        s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3))
        prev_end = end_of(ev)
        time.sleep(1)
        with open(st, 'w') as f: f.write('released')
        time.sleep(3)
        with open(st, 'w') as f: f.write('held')
        time.sleep(0.5)
        s, ev2 = safe_stack(h, timeout=120)
        j = judge(ev2, sampler, st, 20, prev_end)
        r['stack2'] = j
        h.command({'op': 'hold_release_now', 'name': 'Heating'})
        wait(lambda: read(st) == 'released', 20)
        r['passed'] = not j.get('unsettled')
        return r
    finally:
        sampler.close()
        h.kill()


def scenario_check_cannot_say(bins, out, base=None):
    """The kept hold's check cannot say at the next Start (exit 2): full settle?"""
    st = os.path.join(out, 'cannot-fixture')
    h = Host(bins, os.path.join(out, 'cannot'), [fixture_entry(bins, 'Heating', st, settle_s=8)], 'helper')
    h.start()
    sampler = Sampler(st)
    r = dict(scenario='check cannot say at the next Start')
    try:
        s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3))
        prev_end = end_of(ev)
        with open(st, 'w') as f: f.write('weird')
        s, ev2 = safe_stack(h, timeout=120)
        j = judge(ev2, sampler, st, 8, prev_end)
        r['stack2'] = j
        r['alerts'] = h.state()['holds']['alerts']
        h.command({'op': 'hold_release_now', 'name': 'Heating'})
        wait(lambda: read(st) == 'released', 20)
        r['passed'] = j.get('shot') and not j.get('adopted') and (j.get('settle_ms') or 0) >= 8000 and not j.get('unheld')
        return r
    finally:
        sampler.close()
        h.kill()


def scenario_release_fails_at_its_time(bins, out, base=None):
    """The kept hold's release fails at its time: left held, and is the owner told?
    Then a Start; then the fault is cleared and Retry pressed."""
    st = os.path.join(out, 'relfail-fixture')
    h = Host(bins, os.path.join(out, 'relfail'), [fixture_entry(bins, 'Heating', st, settle_s=5)], 'helper')
    h.start()
    r = dict(scenario='the release fails at the kept time')
    try:
        s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3))
        with open(st + '.fail-release', 'w') as f: f.write('always')
        time.sleep(9)
        rw = row(h) or {}
        r['row_after_time'] = {k: rw.get(k) for k in ('state', 'ended', 'release_failure', 'retries_left')}
        r['appliance'] = read(st)
        time.sleep(40)
        r['alerts_after_retries'] = [a.get('message') for a in h.state()['holds']['alerts']]
        before = h.state()['sequence_id']
        try:
            h.command({'op': 'start'})
            s2 = h.until('the Start ends', lambda s: s['sequence_id'] > before and not s['busy']
                         and s['phase'] in ('stopped', 'complete', 'fault', 'ready'), 60)
            r['start'] = dict(phase=s2['phase'], message=s2.get('message'))
        except RuntimeError as ex:
            r['start'] = dict(refused=str(ex)[:300])
        os.remove(st + '.fail-release')
        h.command({'op': 'hold_retry', 'name': 'Heating'})
        ok = wait(lambda: read(st) == 'released', 30)
        time.sleep(1)
        r['after_retry'] = dict(released=ok, alerts=h.state()['holds']['alerts'])
        r['passed'] = r['appliance'] == 'held' and bool(r['alerts_after_retries']) and ok
        return r
    finally:
        h.kill()


def scenario_release_now_races_start(bins, out, base=None):
    """Release now and Start sent together on a kept hold, at several small offsets."""
    settle = 4
    st = os.path.join(out, 'race-fixture')
    h = Host(bins, os.path.join(out, 'race'), [fixture_entry(bins, 'Heating', st, settle_s=settle)], 'helper')
    h.start()
    sampler = Sampler(st)
    r = dict(scenario='Release now races a Start', runs=[])
    bad = False
    try:
        s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3))
        prev_end = end_of(ev)
        for d_rel, d_start in [(0, 0), (0, 5), (5, 0), (0, 15), (15, 0), (0, 40), (40, 0), (0, 80)]:
            if not (row(h) or {}).get('kept_until_unix_ms'):
                s, ev = safe_stack(h)
                prev_end = end_of(ev)
            before = h.state()['sequence_id']
            res = {}

            def rel():
                time.sleep(d_rel / 1000)
                try:
                    h.command({'op': 'hold_release_now', 'name': 'Heating'}); res['rel'] = 'accepted'
                except RuntimeError as ex:
                    res['rel'] = str(ex)[-160:]

            def go():
                time.sleep(d_start / 1000)
                try:
                    h.command({'op': 'start'}); res['start'] = 'accepted'
                except RuntimeError as ex:
                    res['start'] = str(ex)[-160:]
            ts = [threading.Thread(target=rel), threading.Thread(target=go)]
            [t.start() for t in ts]
            [t.join() for t in ts]
            s, evn = None, []
            if res.get('start') == 'accepted':
                try:
                    s = h.until('the end', lambda s: s['sequence_id'] > before
                                and s['phase'] in ('complete', 'stopped', 'fault') and not s['busy'], 40)
                    evn = events(runs_of(h)[-1])
                except RuntimeError as ex:
                    res['wait'] = str(ex)[-200:]
            dump(h, out, 'race-state.json')
            j = judge(evn, sampler, st, settle, prev_end) if evn else {'shot': False}
            j.update(delays=(d_rel, d_start), commands=res, phase=s and s.get('phase'),
                     message=(s or {}).get('message'))
            r['runs'].append(j)
            bad |= bool(j.get('unheld') or j.get('unsettled'))
            if evn:
                prev_end = end_of(evn)
            # Before the next round, give back anything held so each round starts the same way.
            if read(st) == 'held' and not (row(h) or {}).get('kept_until_unix_ms'):
                try:
                    h.command({'op': 'hold_release_now', 'name': 'Heating'})
                except RuntimeError:
                    pass
                wait(lambda: read(st) == 'released', 20)
        if (row(h) or {}).get('state') == 'held':
            h.command({'op': 'hold_release_now', 'name': 'Heating'})
        r['released_at_the_end'] = wait(lambda: read(st) == 'released', 20)
        r['passed'] = not bad and r['released_at_the_end']
        return r
    finally:
        sampler.close()
        h.kill()


def scenario_cap_while_kept(bins, out, base=None):
    """The cap falls inside the kept time (cap 1 min, settle 40 s): released at the cap."""
    st = os.path.join(out, 'capkept-fixture')
    h = Host(bins, os.path.join(out, 'capkept'),
             [fixture_entry(bins, 'Heating', st, settle_s=40, max_minutes=1)], 'helper')
    h.start()
    r = dict(scenario='the cap inside the kept time')
    try:
        s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3), 180)
        held_at = named(ev, 'hold_applied')[0]['data']['held_at_unix_ms']
        rw = row(h) or {}
        r['kept_until_minus_cap_ms'] = (rw.get('kept_until_unix_ms') or 0) - (rw.get('until_unix_ms') or 0)
        ok = wait(lambda: read(st) == 'released', 60)
        rel = sess.released_at(st)
        time.sleep(1)
        r['released_after_hold_on_s'] = round((rel - held_at) / 1000, 1) if rel else None
        r['ended'] = (row(h) or {}).get('ended')
        r['alerts'] = h.state()['holds']['alerts']
        r['passed'] = ok and 59 <= (r['released_after_hold_on_s'] or 0) <= 63
        return r
    finally:
        h.kill()


def scenario_host_killed_at_its_time(bins, out, base=None):
    """The host is killed at the kept time, while its release may be running."""
    r = dict(scenario='host killed at the kept time', runs=[])
    for off in (0, 60, 150):
        st = os.path.join(out, f'killat{off}-fixture')
        h = Host(bins, os.path.join(out, f'killat{off}'), [fixture_entry(bins, 'Heating', st, settle_s=5)], 'helper')
        h.start()
        try:
            s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3))
            ku = (row(h) or {}).get('kept_until_unix_ms')
            until_ms(ku + off)
            t = now_ms()
            h.kill()
            ok = wait(lambda: read(st) == 'released', 30)
            rel = sess.released_at(st)
            r['runs'].append(dict(offset_ms=off, released=ok, after_kill_ms=(rel - t) if rel else None,
                                  releases=read(st + '.log').count(' release arg=')))
        finally:
            if h.proc.poll() is None:
                h.kill()
    r['passed'] = all(x['released'] for x in r['runs'])
    return r


def scenario_rollback(bins, out, base=None):
    """The new host keeps a hold and dies; the OLD host starts on the same folders.
    Host hold (no watchdog, timer mode): its start-up sweep. Desktop hold: the desktop
    sees a new boot."""
    if not base:
        return dict(scenario='rollback to the old host', passed=True, skipped='no --base')
    r = dict(scenario='rollback to the old host')
    st = os.path.join(out, 'rollback-fixture')
    h = Host(bins, os.path.join(out, 'rollback'), [fixture_entry(bins, 'Heating', st, settle_s=30)], 'timer')
    h.start()
    s, ev = safe_stack(h, lambda: h.plan_and_start(planes=3), 180)
    r['kept'] = bool(named(ev, 'hold_kept')) and read(st) == 'held'
    h.kill()
    time.sleep(3)
    r['held_while_down'] = read(st) == 'held'
    h.bins = base
    t = now_ms()
    h.start()
    ok = wait(lambda: read(st) == 'released', 30)
    rel = sess.released_at(st)
    r['host_hold'] = dict(released=ok, after_old_start_ms=(rel - t) if rel else None,
                          startup_sweep=h.state()['holds'].get('startup_sweep'), alerts=h.state()['holds']['alerts'])
    h.kill()
    # The desktop hold.
    hd, folder, std, agent = sess.desktop_host(bins, out, 'rollback-desk', 30)
    try:
        s, ev = safe_stack(hd, lambda: hd.plan_and_start(planes=3))
        kept = bool(named(ev, 'hold_kept')) and read(std) == 'held'
        hd.kill()
        hd.bins = base
        t = now_ms()
        hd.start()
        okd = wait(lambda: read(std) == 'released', 60)
        rel = sess.released_at(std)
        r['desktop_hold'] = dict(kept=kept, released=okd, after_old_start_ms=(rel - t) if rel else None,
                                 alerts=hd.state()['holds']['alerts'])
    finally:
        if agent.poll() is None: agent.kill()
        if hd.proc.poll() is None: hd.kill()
    r['passed'] = r['kept'] and ok and r['desktop_hold']['released']
    return r


SCENARIOS = (scenario_last_second, scenario_last_second_desktop, scenario_settle_raised,
             scenario_disabled_while_kept, scenario_changed_by_hand_and_back, scenario_check_cannot_say,
             scenario_release_fails_at_its_time, scenario_release_now_races_start, scenario_cap_while_kept,
             scenario_host_killed_at_its_time, scenario_rollback)


def secrets_in(out):
    bad = []
    for base, _, files in os.walk(out):
        for f in files:
            if f.endswith('.log') and 'fixture' in f:
                continue  # the fixture's own log records its arguments on purpose
            if f == 'holds.json' or os.path.basename(base) == 'holds':
                continue  # the settings, and the lease records, carry the commands by design
            p = os.path.join(base, f)
            try:
                t = open(p, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            if 'SECRET-ARG' in t or 'TOKEN-SECRET' in t:
                bad.append(p)
    return bad


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--base')
    a.add_argument('--only', nargs='*')
    args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for f in SCENARIOS:
        if args.only and not any(o == f.__name__.replace('scenario_', '') for o in args.only):
            continue
        try:
            r = f(os.path.abspath(args.bin), os.path.abspath(args.out),
                  os.path.abspath(args.base) if args.base else None)
        except Exception as ex:
            r = dict(scenario=f.__name__, passed=False, error=repr(ex))
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    leaks = secrets_in(os.path.abspath(args.out))
    print(json.dumps(dict(scenario='secrets in logs, journals and state', leaks=leaks, passed=not leaks)), flush=True)
    sys.exit(1 if failed or leaks else 0)


if __name__ == '__main__':
    main()
