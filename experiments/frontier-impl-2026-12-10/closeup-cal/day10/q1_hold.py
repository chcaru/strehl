"""Lane closeup-cal, after rig day 10, question 1: is the calibration's hold request answered?

The real `strehl-capture-headless --demo` on a scratch port with a Heating hold run by the desktop (the hold
fixture: a file, never an appliance), and a test desktop on scratch Capture settings, catalog and LOCALAPPDATA
(lane hold-close's harness, `../../hold-close/e2e-close.py`). The desktop is asked to `calibrate` through the
control interface; the host's hold row, its desktop requests and the fixture are read every 0.25 s.

usage: python -I q1_hold.py --bin <host bins> --exe <desktop exe> --out <scratch> --name NAME
                            [--env K=V ...] [--stop-after S] [--watch S]
Prints one JSON line.
"""
import argparse, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('close', os.path.join(HERE, '..', '..', 'hold-close', 'e2e-close.py'))
close = importlib.util.module_from_spec(spec)
spec.loader.exec_module(close)
CTL, now_ms, read = close.CTL, close.now_ms, close.read


def call(d, command):
    """One control call bound to a fresh snapshot's revision."""
    code, snap = d.ctl('snapshot')
    rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
    p = subprocess.run([sys.executable, '-I', CTL, '--exe', d.exe, '--session-file', d.session, 'call', '--request',
                        '-'], input=json.dumps({'expected_revision': rev, 'command': command}), capture_output=True,
                       text=True, env=d.env)
    return p.returncode, (p.stdout + p.stderr).strip()[-400:]


def pass_stage(d):
    code, snap = d.ctl('snapshot')
    try:
        p = snap['data']['capture']['tools']['calibration']['pass']
        return p.get('stage'), p.get('error')
    except (KeyError, TypeError):
        return None, None


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--exe', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--name', required=True)
    a.add_argument('--env', nargs='*', default=[])
    a.add_argument('--stop-after', type=float, default=None)
    a.add_argument('--watch', type=float, default=90)
    args = a.parse_args()
    env = dict(kv.split('=', 1) for kv in args.env)
    h, desk, st = close.setup(os.path.abspath(args.bin), os.path.abspath(args.out), args.name)
    r = dict(name=args.name, env=env, stop_after=args.stop_after)
    d = None
    try:
        d = close.Desktop(os.path.abspath(args.exe), os.path.abspath(args.out), desk, args.name, gui=False, env=env)
        close.connected(h)
        h.command({'op': 'connect'})
        h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
        time.sleep(3)
        t0 = now_ms()
        r['calibrate'] = call(d, {'operation': 'calibrate'})
        seen, last, stages, stopped = [], None, [], False
        next_stage = time.time()
        while now_ms() - t0 < args.watch * 1000:
            s = h.state()
            holds = s.get('holds') or {}
            row = next((x for x in holds.get('active') or [] if x.get('name') == 'Heating'), None)
            reqs = [(q.get('action'), q.get('desktop') is not None) for q in holds.get('desktop_requests') or []]
            cur = (row and row.get('state'), row and row.get('failure'), tuple(reqs), len(holds.get('alerts') or []),
                   read(st), s.get('phase'))
            if cur != last:
                seen.append(dict(ms=now_ms() - t0, row=cur[0], failure=cur[1], requests=cur[2], alerts=cur[3],
                                 fixture=cur[4], phase=cur[5]))
                last = cur
            if time.time() >= next_stage:
                stages.append((now_ms() - t0, *pass_stage(d)))
                next_stage = time.time() + 3
            if args.stop_after is not None and not stopped and now_ms() - t0 >= args.stop_after * 1000:
                r['stop'] = (now_ms() - t0, call(d, {'operation': 'stop_calibration'}))
                stopped = True
            time.sleep(0.25)
        r['rows'] = seen
        r['stages'] = stages
        r['alerts'] = [x.get('message') for x in (h.state()['holds'].get('alerts') or [])]
        r['fixture_log'] = read(st + '.log').splitlines()[-6:]
        try:
            h.command({'op': 'hold_release_standing'})
        except Exception as ex:
            r['release_standing'] = repr(ex)
        time.sleep(3)
        r['fixture_end'] = read(st)
    except Exception as ex:
        r['error'] = repr(ex)
    finally:
        close.finish(h, desk, [d])
    print(json.dumps(r), flush=True)


if __name__ == '__main__':
    main()
