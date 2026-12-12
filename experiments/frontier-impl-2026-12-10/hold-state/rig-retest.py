"""Lane hold-state, the rig re-test's sequence on the demo host: a standing desktop-side hold, its desktop
killed, a relaunched desktop clears it. The first desktop is the `hold-desktop-agent` example (killed); the
relaunched one is the real desktop (`strehl-ui`, headless, `--capture`, its Capture settings and holds file in
scratch), driven through `scripts/strehl-control.py hold ...`.

    python -I rig-retest.py --bin <target/debug> --exe <strehl-ui.exe> --out <scratch> [--only dismiss|release]

Per case: stand Heating; kill the first desktop (its watchdog restores the appliance); the host reads
"unknown"; launch the desktop; press the button; then the host's state. `release`: the desktop runs its
release program (the fixture logs it), and the hold reads released when its `check` reads the appliance
released, else `release_run` (fourth reading). `dismiss`: nothing run, it reads
dismissed. Both: no notice left. Prints one JSON line per case; exit 1 if any fails.
"""
import argparse, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
spec = importlib.util.spec_from_file_location('c8a', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)


def heating(s):
    return next((a for a in s['holds']['active'] if a['name'] == 'Heating'), None)


def ctl(exe, session, *args):
    p = subprocess.run([sys.executable, '-I', os.path.join(REPO, 'scripts', 'strehl-control.py'), '--exe', exe,
                        '--session-file', session, *args], capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


def run(bins, exe, out, case):
    h = c8a.Host(bins, os.path.join(out, case + '-host'),
                 [dict(name='Heating', route='command', on='desktop', max_minutes=30)], 'helper')
    folder, st = c8a.desktop_folder(bins, out, case + '-agent', hold='Heating')
    h.start()
    agent = c8a.start_agent(bins, h, folder)
    session = os.path.join(out, case + '-session.json')
    desk = os.path.join(out, case + '-desktop')
    os.makedirs(desk, exist_ok=True)
    launched = None
    try:
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'hold_stand', 'names': []})
        h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
        agent.kill(); agent.wait()
        restored = c8a.wait_released(st, 60)
        h.until('unknown', lambda s: (heating(s) or {}).get('state') == 'unknown', 60)
        runs_before = c8a.read(st + '.log').count('release arg=')
        # The relaunched desktop: the real one, its holds file defining Heating with the same programs.
        with open(os.path.join(folder, 'holds.json')) as f:
            holds = json.load(f)
        with open(os.path.join(desk, 'holds.json'), 'w') as f:
            json.dump(holds, f)
        settings = os.path.join(desk, 'capture.json')
        with open(settings, 'w') as f:
            json.dump({'controller': h.url(), 'pairing_key': h.key,
                       'receiver_config': os.path.join(desk, 'receiver.json')}, f)
        env = dict(os.environ, LOCALAPPDATA=os.path.join(desk, 'local'))
        os.makedirs(env['LOCALAPPDATA'], exist_ok=True)
        launched = subprocess.Popen([sys.executable, '-I', os.path.join(REPO, 'scripts', 'strehl-control.py'),
                                     '--exe', exe, '--session-file', session, '--timeout', '120', 'launch',
                                     '--capture', '--capture-settings', settings,
                                     '--catalog', os.path.join(desk, 'catalog.json'), '--wait'],
                                    env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        h.until('the desktop back', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 120)
        time.sleep(3)  # its snapshot holds the host's state
        button = 'dismiss' if case == 'dismiss' else 'release-lost'
        rc, said = ctl(exe, session, 'hold', button, '--name', 'Heating')
        end = time.time() + 40
        checked = any(x.get('name') == 'Heating' and x.get('check') for x in holds.get('holds', []))
        want = 'dismissed' if case == 'dismiss' else 'released' if checked else 'release_run'
        while time.time() < end and (heating(h.state()) or {}).get('state') != want:
            time.sleep(0.5)
        s = h.state()
        runs_after = c8a.read(st + '.log').count('release arg=')
        a = heating(s) or {}
        ok = (rc == 0 and a.get('state') == want and not s['holds']['alerts']
              and (runs_after == runs_before + 1 if case == 'release' else runs_after == runs_before))
        return dict(case=case, passed=ok, restored_by_watchdog=restored, control_exit=rc, control_said=said[-300:],
                    state=a.get('state'), ended=a.get('ended'), alerts=s['holds']['alerts'],
                    release_runs_by_the_desktop=runs_after - runs_before)
    finally:
        if launched is not None:
            ctl(exe, session, 'shutdown')
            try:
                launched.wait(timeout=30)
            except subprocess.TimeoutExpired:
                launched.kill()
        if agent.poll() is None:
            agent.kill()
        h.kill()


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True); a.add_argument('--exe', required=True); a.add_argument('--out', required=True)
    a.add_argument('--only'); args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for case in ('dismiss', 'release'):
        if args.only and args.only != case:
            continue
        try:
            r = run(os.path.abspath(args.bin), os.path.abspath(args.exe), os.path.abspath(args.out), case)
        except Exception as e:
            r = dict(case=case, passed=False, error=str(e))
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
