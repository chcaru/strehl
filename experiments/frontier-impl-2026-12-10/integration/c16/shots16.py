"""Candidate 16, check 6: the Capture step with a kept desktop hold, on the packaged Strehl.exe, and the
phone page rendered once.

The demo host (`strehl-capture-headless --demo`, c16 debug build) with one hold, Fan, `on: desktop`,
settle 300 s (so the kept time is 300 s). The holder is the packaged desktop, launched through
scripts/strehl-control.py with scratch Capture settings, catalog and LOCALAPPDATA (never the owner's);
its holds.json names the hold fixture. One stack of 3 planes; then the hold is kept. While it is kept:
- the holder's words from `plan-view`;
- offscreen screenshots by separate packaged instances (each its own scratch settings folder with no hold
  definition and its own LOCALAPPDATA, so none can apply or release Fan) at 1680, 1440 and 1060 wide;
- the phone page in headless Edge (its own scratch profile) at 430 px wide, from the host's own URL;
then Release now through the holder, the fixture read released and the host row `by_hand`.

  python -I shots16.py --bin <c16 bins> --exe <package Strehl.exe> --out <scratch> --pngs <folder>
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
X = os.path.abspath(os.path.join(HERE, '..', '..'))
REPO = os.path.abspath(os.path.join(X, '..', '..'))
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')
spec = importlib.util.spec_from_file_location('r2', os.path.join(X, 'session-hold', 'e2e-round2.py'))
r2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r2)
sess = r2.sess
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
SIZES = ['1680x1050', '1440x900', '1060x720', '1680x1600', '1440x1600', '1060x1600']


def ctl(exe, env, *args, session=None):
    cmd = [sys.executable, '-I', CTL, '--exe', exe]
    if session:
        cmd += ['--session-file', session]
    p = subprocess.run(cmd + list(args), capture_output=True, text=True, env=env)
    return p.returncode, (p.stdout + p.stderr).strip()


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--exe', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--pngs', required=True)
    args = a.parse_args()
    bins, exe, out, pngs = (os.path.abspath(x) for x in (args.bin, args.exe, args.out, args.pngs))
    os.makedirs(out, exist_ok=True)
    os.makedirs(pngs, exist_ok=True)
    desk = os.path.join(out, 'holder')
    local = os.path.join(desk, 'local')
    os.makedirs(local, exist_ok=True)
    env = dict(os.environ, LOCALAPPDATA=local)
    st = os.path.join(desk, 'fixture')
    e = r2.fixture_entry(bins, 'Fan', st)
    with open(os.path.join(desk, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name='Fan', hold=e['hold'], release=e['release'], check=e['check'],
                                  timeout_s=10)]}, f)
    h = r2.Host(bins, os.path.join(out, 'host'),
                [dict(name='Fan', route='command', on='desktop', on_fail='stop', settle_s=300)], 'helper')
    session = os.path.join(out, 'session.json')
    settings = os.path.join(desk, 'capture.json')
    r = dict(exe=exe)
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
        s, e1 = r2.stack(h, lambda: h.plan_and_start(planes=3), 600)
        r['stack'] = dict(phase=s['phase'], settle_ms=r2.settle_ms(e1), kept=bool(r2.named(e1, 'hold_kept')),
                          fixture=r2.read(st))
        kept = r2.row(h, 'Fan') or {}
        r['kept_row'] = {k: kept.get(k) for k in ('state', 'standing', 'kept_until_unix_ms', 'until_unix_ms',
                                                   'taken_by_start', 'ended')}
        time.sleep(3)
        rc, said = ctl(exe, env, 'plan-view', session=session)
        try:
            holds = ((json.loads(said.splitlines()[-1]).get('data') or {}).get('plan_view') or {}).get('holds') or {}
        except (ValueError, IndexError):
            holds = {}
        r['holder_words'] = dict(exit=rc, standing=holds.get('standing'), held=holds.get('held'))
        # The phone page, from the host's own URL with its key in the fragment.
        prof = os.path.join(out, 'edge-profile')
        png = os.path.join(pngs, 'phone-kept-430.png')
        p = subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
                            f'--user-data-dir={prof}', '--window-size=430,1800', '--virtual-time-budget=8000',
                            '--hide-scrollbars', f'--screenshot={png}', h.url() + '/#key=' + h.key],
                           capture_output=True, text=True, timeout=120)
        r['phone'] = dict(exit=p.returncode, png=png if os.path.exists(png) else None)
        # The desktop's Capture step, offscreen, from separate packaged instances.
        r['shots'] = {}
        for size in SIZES:
            w = os.path.join(out, 'shot-' + size)
            os.makedirs(os.path.join(w, 'local'), exist_ok=True)
            cs = os.path.join(w, 'capture.json')
            with open(cs, 'w') as f:
                json.dump({'controller': h.url(), 'pairing_key': h.key,
                           'receiver_config': os.path.join(w, 'receiver.json')}, f)
            png = os.path.join(pngs, f'capture-kept-{size}.png')
            rc, said = ctl(exe, dict(os.environ, LOCALAPPDATA=os.path.join(w, 'local')), '--timeout', '120',
                           'screenshot', '--route', 'capture', '--capture-settings', cs, '--catalog',
                           os.path.join(w, 'catalog.json'), '--png', png, '--size', size)
            r['shots'][size] = dict(exit=rc, png=png if os.path.exists(png) else None,
                                    left_ms=(r2.row(h, 'Fan') or {}).get('kept_until_unix_ms', 0) - r2.now_ms())
            print(size, json.dumps(r['shots'][size]), flush=True)
        during = r2.row(h, 'Fan') or {}
        r['row_after_shots'] = dict(state=during.get('state'), ended=during.get('ended'), fixture=r2.read(st))
        rc, said = ctl(exe, env, 'hold', 'release-now', '--name', 'Fan', session=session)
        r['release_now'] = dict(exit=rc, said=said[-200:])
        released = r2.wait(lambda: r2.read(st) == 'released', 30)
        r2.wait(lambda: (r2.row(h, 'Fan') or {}).get('state') == 'released', 15)
        fan = r2.row(h, 'Fan') or {}
        r['after'] = dict(fixture_released=released, state=fan.get('state'), ended=fan.get('ended'),
                          alerts=h.state()['holds']['alerts'])
        words = json.dumps(r['holder_words'])
        r['passed'] = (r['stack']['kept'] and r['stack']['fixture'] == 'held' and r['kept_row']['state'] == 'held'
                       and 'A shut-down waits (up to its time limit) until it is given back' in words
                       and r['row_after_shots']['state'] == 'held' and r['release_now']['exit'] == 0
                       and released and fan.get('ended') == 'by_hand' and not r['after']['alerts']
                       and all(v['exit'] == 0 for v in r['shots'].values()) and r['phone']['png'] is not None)
    except Exception as ex:
        r['passed'] = False
        r['error'] = repr(ex)
    finally:
        if launched is not None:
            ctl(exe, env, 'shutdown', session=session)
            try:
                launched.wait(timeout=30)
            except subprocess.TimeoutExpired:
                launched.kill()
        sess.kill_helpers(desk)
        h.kill()
        shutil.rmtree(os.path.join(out, 'edge-profile'), ignore_errors=True)
    print(json.dumps(r), flush=True)
    sys.exit(0 if r['passed'] else 1)


if __name__ == '__main__':
    main()
