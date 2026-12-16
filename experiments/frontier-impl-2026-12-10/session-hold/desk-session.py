"""Lane session-hold, with a real desktop: a host hold kept after a stack, as
a desktop shows it and releases it by hand. Run once with this lane's desktop
and once with an older one (candidate 14's package): both must read the
host's state, show the hold held, and release it with Release now.

The host is the demo `strehl-capture-headless` with the hold fixture; the
desktop runs headless with `--capture`, its Capture settings, catalog and
`LOCALAPPDATA` in scratch (never the owner's), driven only through
`scripts/strehl-control.py`.

    python -I desk-session.py --bin <host bins> --exe <Strehl or strehl-ui exe> --out <scratch> [--png PATH]

Prints one JSON line; exits 1 if it fails.
"""
import argparse, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
spec = importlib.util.spec_from_file_location('c8a', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')


def ctl(exe, session, env, *args):
    p = subprocess.run([sys.executable, '-I', CTL, '--exe', exe, '--session-file', session, *args],
                       capture_output=True, text=True, env=env)
    return p.returncode, (p.stdout + p.stderr).strip()


def heating(s):
    return next((a for a in s['holds']['active'] if a['name'] == 'Heating'), None)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--exe', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--png')
    args = a.parse_args()
    bins, exe, out = (os.path.abspath(x) for x in (args.bin, args.exe, args.out))
    os.makedirs(out, exist_ok=True)
    st = os.path.join(out, 'fixture')
    h = c8a.Host(bins, os.path.join(out, 'host'),
                 [c8a.fixture_entry(bins, 'Heating', st, settle_s=20)], 'helper')
    desk = os.path.join(out, 'desktop')
    os.makedirs(os.path.join(desk, 'local'), exist_ok=True)
    env = dict(os.environ, LOCALAPPDATA=os.path.join(desk, 'local'))
    session = os.path.join(out, 'session.json')
    settings = os.path.join(desk, 'capture.json')
    r = dict(exe=os.path.basename(exe))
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
        end = time.time() + 120
        while not os.path.exists(session) and time.time() < end:
            time.sleep(0.5)
        before = h.state()['sequence_id']
        h.plan_and_start(planes=3)
        h.until('the end', lambda s: s['sequence_id'] > before and s['phase'] == 'complete' and not s['busy'], 180)
        kept = heating(h.state()) or {}
        r['kept'] = dict(state=kept.get('state'), standing=kept.get('standing'),
                         kept_until=kept.get('kept_until_unix_ms'), fixture=c8a.read(st))
        time.sleep(3)  # the desktop's snapshot holds the host's state
        rc, said = ctl(exe, session, env, 'plan-view')
        try:
            view = json.loads(said.splitlines()[-1])
        except (ValueError, IndexError):
            view = {}
        holds = ((view.get('data') or {}).get('plan_view') or {}).get('holds') or {}
        r['desktop_words'] = dict(exit=rc, standing=holds.get('standing'), held=holds.get('held'),
                                  raw=None if holds else said[-400:])
        if args.png:
            shot = subprocess.run([sys.executable, '-I', CTL, '--exe', exe, '--timeout', '120', 'screenshot',
                                   '--route', 'capture', '--capture-settings', settings,
                                   '--catalog', os.path.join(desk, 'catalog-shot.json'), '--png', args.png,
                                   '--size', '1440x940'], capture_output=True, text=True, env=env)
            r['screenshot_exit'] = shot.returncode
        rc, said = ctl(exe, session, env, 'hold', 'release-now', '--name', 'Heating')
        r['release_now'] = dict(exit=rc, said=said[-200:])
        released = c8a.wait_released(st, 30)
        end = time.time() + 15
        while time.time() < end and (heating(h.state()) or {}).get('state') != 'released':
            time.sleep(0.3)
        row = heating(h.state()) or {}
        r['after'] = dict(fixture_released=released, state=row.get('state'), ended=row.get('ended'),
                          alerts=h.state()['holds']['alerts'])
        r['passed'] = (r['kept']['state'] == 'held' and r['kept']['standing'] is True and r['kept']['fixture'] == 'held'
                       and r['desktop_words']['exit'] == 0 and r['release_now']['exit'] == 0 and released
                       and row.get('ended') == 'by_hand' and not r['after']['alerts'])
    except Exception as e:
        r['passed'] = False
        r['error'] = repr(e)
    finally:
        if launched is not None:
            ctl(exe, session, env, 'shutdown')
            try:
                launched.wait(timeout=30)
            except subprocess.TimeoutExpired:
                launched.kill()
        h.kill()
    print(json.dumps(r), flush=True)
    sys.exit(0 if r['passed'] else 1)


if __name__ == '__main__':
    main()
