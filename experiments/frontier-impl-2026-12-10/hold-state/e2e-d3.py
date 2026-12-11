"""Lane hold-state: the rig's case d3 on the demo host, process level.

    python -I e2e-d3.py --bin <target/debug> --out <scratch> [--only standing|capture]

Reuses lane c8a's harness (`../c8a/e2e-holds.py`): the real `strehl-capture-headless --demo`, the
`hold-desktop-agent` example as the desktop (with its own watchdog helper), the hold fixture as the
appliance. The desktop is killed with TerminateProcess while its hold is applied.

- standing: the hold kept standing (as for a calibration's review), the desktop killed. Its watchdog puts
  the appliance back. Then: the host must not show the hold held once the desktop is lost; leaving Capture
  (`hold_release_standing`) must not become "could not be released"; the notice stays when a relaunched
  desktop (a new id) calls (review of hold-state) and clears on Dismiss.
- capture: the same during a capture: the stack is marked, the journal ends the hold `desktop_lost`, the run
  is not called shot held, and no failed-release alert is raised.

Prints one JSON line per scenario; exit 1 if any fails.
"""
import argparse, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('c8a', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)


def heating(s):
    return next((a for a in s['holds']['active'] if a['name'] == 'Heating'), None)


def run(bins, out, name, capture):
    h = c8a.Host(bins, os.path.join(out, name + '-host'),
                 [dict(name='Heating', route='command', on='desktop', on_fail='continue', max_minutes=30)], 'helper')
    folder, st = c8a.desktop_folder(bins, out, name + '-desktop', hold='Heating')
    h.start()
    agent = c8a.start_agent(bins, h, folder)
    again = None
    try:
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        if capture:
            h.plan_and_start(planes=400)
            h.until('planes', lambda s: s['completed'] >= 3 and c8a.read(st) == 'held', 60)
        else:
            h.command({'op': 'hold_stand', 'names': []})
            h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
        t = c8a.now_ms(); agent.kill(); agent.wait()
        released = c8a.wait_released(st, 60)
        dt = (c8a.release_ms(st) or 0) - t
        time.sleep(20)  # past the host's 15 s for a desktop that stopped calling
        shown = (heating(h.state()) or {}).get('state')
        if capture:
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        else:
            h.command({'op': 'hold_release_standing'})
        time.sleep(3)
        s = h.state()
        alerts = s['holds']['alerts']
        after = (heating(s) or {}).get('state')
        failed_alert = any('could not be released' in a['message'] for a in alerts)
        unknown_alert = any(a.get('unknown') for a in alerts)
        journal = {}
        if capture:
            for root, _, files in os.walk(os.path.join(h.folder, 'journals')):
                if 'events.jsonl' in files:
                    for line in open(os.path.join(root, 'events.jsonl'), encoding='utf-8'):
                        e = json.loads(line)
                        if e['event'] in ('hold_released', 'hold_release_failed', 'holds', 'hold_marked'):
                            journal.setdefault(e['event'], []).append(e['data'])
        # The desktop comes back (a new agent, a new id). Review of
        # hold-state: a desktop that did not apply the hold cannot confirm it
        # released (another PC, or a second instance beside a hung one, says
        # "released" for a hold still applied), so the notice stays; the
        # owner checks by hand and dismisses it.
        again = c8a.start_agent(bins, h, folder)
        time.sleep(15)
        kept = any(a.get('unknown') for a in h.state()['holds']['alerts'])
        h.command({'op': 'hold_dismiss', 'name': 'Heating'})
        time.sleep(1)
        cleared = kept and not any(a.get('unknown') for a in h.state()['holds']['alerts'])
        final = h.state()['holds']
        ok = (released and shown == 'unknown' and not failed_alert and unknown_alert and cleared
              and not final['alerts'] and c8a.read(st) == 'released')
        if capture:
            rel = journal.get('hold_released', [{}])[-1]
            summary = journal.get('holds', [{}])[-1]
            ok = ok and rel.get('ended') == 'desktop_lost' and summary.get('held') is False \
                and 'hold_release_failed' not in journal and any(
                    m.get('reason') == 'desktop_lost' for m in journal.get('hold_marked', []))
        return dict(scenario=name, passed=ok, appliance_released_after_kill_ms=dt if released else None,
                    host_showed=shown, after_release_request=after, failed_release_alert=failed_alert,
                    unknown_notice=unknown_alert, notice_kept_then_dismissed=cleared,
                    alerts_at_end=final['alerts'], journal=journal if capture else None)
    finally:
        for p in (agent, again):
            if p is not None and p.poll() is None:
                p.kill()
        h.kill()


def main():
    a = argparse.ArgumentParser(); a.add_argument('--bin', required=True); a.add_argument('--out', required=True)
    a.add_argument('--only'); args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for name, capture in (('standing', False), ('capture', True)):
        if args.only and args.only != name:
            continue
        try:
            r = run(os.path.abspath(args.bin), os.path.abspath(args.out), name, capture)
        except Exception as e:
            r = dict(scenario=name, passed=False, error=str(e))
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
