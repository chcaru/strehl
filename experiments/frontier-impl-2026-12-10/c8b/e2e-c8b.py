"""Lane c8b, process-level checks on a hold that needs no hardware.

Reuses lane c8a's harness (`../c8a/e2e-holds.py`: the real
`strehl-capture-headless --demo`, the `hold-fixture` example, a Windows job
object) for what lane c8b added:

- dead_program: the host is killed while its `hold` runs; the program dies
  with it (its job) and the watchdog releases at once instead of waiting the
  program's time limit plus 10 s (c8a measured 19.5 s, its second review
  29.4 s with a 20 s limit).
- notice: the host in a kill-on-close job that forbids breakaway, with
  Windows' process service refused (STREHL_HOLD_TEST_REFUSE_WMI=1, the
  test hook standing in for a refusal): `holds.watchdog_warning` is set.
  Control first: the same without the hook (the helper is started outside
  the job through the process service) has no notice.
- ui_holds: `hold_define` / `hold_remove` over HTTP: an ask hold is made and
  listed as made here; a program in any form is refused; a command route is
  refused; the commands file is never written; no argument in the state.
- standing: `hold_stand` applies and keeps the hold; a capture takes it over
  (no second `hold`); Stop releases it; `hold_release_standing` releases a
  standing hold; killing the host with a standing hold releases it through
  the watchdog.

usage: python -I e2e-c8b.py --bin <target/debug> --out <scratch> [--only NAME]
Prints one JSON line per scenario; exit 1 if any fails.
"""
import argparse, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('c8a', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)
Host, Job, fixture_entry, read, release_ms, now_ms = (
    c8a.Host, c8a.Job, c8a.fixture_entry, c8a.read, c8a.release_ms, c8a.now_ms)


class EnvHost(Host):
    """A host started with extra environment variables."""

    def __init__(self, *a, env=None, **k):
        super().__init__(*a, **k)
        self.env = env

    def start(self, job=None):
        if not self.env:
            return super().start(job)
        old = dict(os.environ)
        os.environ.update(self.env)
        try:
            return super().start(job)
        finally:
            os.environ.clear()
            os.environ.update(old)


def hold_runs(st):
    return len([l for l in read(st + '.log').splitlines() if 'hold was=' in l])


def scenario_dead_program(bins, out):
    st = os.path.join(out, 'dead-fixture')
    with open(st + '.slow-hold', 'w') as f: f.write('6')
    h = Host(bins, os.path.join(out, 'dead'), [fixture_entry(bins, 'Heating', st)], 'helper'); h.start()
    try:
        h.plan_and_start()
        end = time.time() + 30
        while 'hold started' not in read(st + '.log') and time.time() < end: time.sleep(0.05)
        time.sleep(0.5)
        t = now_ms(); h.kill()
        ok = c8a.wait_released(st, 40)
        rel = release_ms(st)
        time.sleep(8)  # the orphan's 6 s would have ended by now
        late = [l for l in read(st + '.log').splitlines() if 'hold was=' in l and int(l.split()[0]) > t]
        dt = (rel - t) if rel else None
        return dict(scenario='kill the host while `hold` runs: no wait for a program gone with it',
                    passed=ok and not late and dt is not None and dt < 10000 and read(st) == 'released',
                    release_after_ms=dt, hold_finished_after_kill=bool(late), final_state=read(st),
                    records_left=os.listdir(h.records) if os.path.isdir(h.records) else [])
    finally:
        if h.proc.poll() is None: h.kill()


def scenario_notice(bins, out):
    if os.name != 'nt':
        return dict(scenario='watchdog notice', passed=True, skipped='not Windows')
    results = {}
    for name, env in (('control', None), ('refused', {'STREHL_HOLD_TEST_REFUSE_WMI': '1'})):
        st = os.path.join(out, f'notice-{name}-fixture')
        h = EnvHost(bins, os.path.join(out, f'notice-{name}'), [fixture_entry(bins, 'Heating', st)], 'helper', env=env)
        job = Job()
        h.start(job=job)
        try:
            h.plan_and_start(planes=40)
            s = h.until('held', lambda s: read(st) == 'held' and s['completed'] >= 1, 60)
            time.sleep(1)
            s = h.state()
            results[name] = s['holds'].get('watchdog_warning')
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
            c8a.wait_released(st, 30)
        finally:
            job.close()
            try:
                h.proc.wait(timeout=10)
            except Exception:
                pass
            if h.proc.poll() is None: h.kill()
    # The helper the control started outside the job lives on until its
    # records are gone (it exits by itself once released).
    return dict(scenario='a watchdog left in the job is a standing notice',
                passed=results['control'] is None and bool(results['refused']),
                control=results['control'], refused=results['refused'])


def scenario_ui_holds(bins, out):
    st = os.path.join(out, 'ui-fixture')
    h = Host(bins, os.path.join(out, 'ui'), [fixture_entry(bins, 'Heating', st)], 'timer'); h.start()
    before = open(os.path.join(h.folder, 'holds.json'), 'rb').read()
    try:
        h.command({'op': 'connect'})
        h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
        refused = []
        for entry in (
            {'name': 'X', 'route': 'command', 'hold': ['calc.exe'], 'release': ['x']},
            {'name': 'X', 'route': 'ask', 'line': 'X?', 'check': ['x']},
            {'name': 'X', 'route': 'command'},
        ):
            try:
                h.command({'op': 'hold_define', 'entry': entry})
                refused.append(False)
            except RuntimeError:
                refused.append(True)
        h.command({'op': 'hold_define', 'entry': {'name': 'Fan', 'route': 'ask', 'line': 'Fan off?', 'settle_s': 30}})
        s = h.state()
        entries = {e['name']: e for e in s['holds']['entries']}
        made = entries.get('Fan', {}).get('defined') == 'ui' and entries['Heating']['defined'] == 'file'
        h.command({'op': 'hold_remove', 'name': 'Fan'})
        try:
            h.command({'op': 'hold_remove', 'name': 'Heating'})
            file_removed = True
        except RuntimeError:
            file_removed = False
        s = h.state()
        gone = all(e['name'] != 'Fan' for e in s['holds']['entries'])
        text = json.dumps(s)
        leak = 'SECRET-ARG' in text or 'hold-fixture' in text
        unchanged = open(os.path.join(h.folder, 'holds.json'), 'rb').read() == before
        return dict(scenario='ask and outlet holds made over the network; never a program',
                    passed=all(refused) and made and gone and not file_removed and not leak and unchanged,
                    refused=refused, made_here=made, removed=gone, file_hold_removable=file_removed,
                    argument_in_state=leak, commands_file_unchanged=unchanged)
    finally:
        if h.proc.poll() is None: h.kill()


def scenario_standing(bins, out):
    st = os.path.join(out, 'stand-fixture')
    h = Host(bins, os.path.join(out, 'stand'), [fixture_entry(bins, 'Heating', st, settle_s=2)], 'helper'); h.start()
    try:
        h.command({'op': 'hold_stand', 'names': []})
        s = h.until('standing', lambda s: any(a.get('standing') and a['state'] == 'held' for a in s['holds']['active']))
        held = read(st) == 'held'
        runs_before = hold_runs(st)
        time.sleep(2.2)  # its settle passes in the review
        h.plan_and_start(planes=40)
        h.until('planes', lambda s: s['completed'] >= 3, 60)
        taken_over = hold_runs(st) == runs_before == 1
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        released_at_end = c8a.wait_released(st, 30)
        # Standing again, then released on request.
        h.command({'op': 'hold_stand', 'names': ['Heating']})
        h.until('standing again', lambda s: any(a.get('standing') and a['state'] == 'held' for a in s['holds']['active']))
        h.command({'op': 'hold_release_standing'})
        released_on_request = c8a.wait_released(st, 30)
        h.until('released in the state', lambda s: not any(a['state'] in ('held', 'releasing') for a in s['holds']['active']))
        # Standing, then the host killed: the watchdog releases it.
        h.command({'op': 'hold_stand', 'names': []})
        h.until('standing a third time', lambda s: any(a.get('standing') and a['state'] == 'held' for a in s['holds']['active']))
        t = now_ms(); h.kill()
        killed_ok = c8a.wait_released(st, 60)
        dt = (release_ms(st) or 0) - t
        return dict(scenario='standing holds: kept, taken over, released',
                    passed=held and taken_over and released_at_end and released_on_request and killed_ok,
                    held=held, taken_over_without_second_hold=taken_over, released_at_capture_end=released_at_end,
                    released_on_request=released_on_request, released_after_kill_ms=dt if killed_ok else None)
    finally:
        if h.proc.poll() is None: h.kill()


def main():
    a = argparse.ArgumentParser(); a.add_argument('--bin', required=True); a.add_argument('--out', required=True)
    a.add_argument('--only'); args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for f in (scenario_dead_program, scenario_notice, scenario_ui_holds, scenario_standing):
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
