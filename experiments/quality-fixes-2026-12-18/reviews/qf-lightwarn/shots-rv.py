"""Review of qf-lightwarn (the lane's shots.py with this review's build): the words as the desktop shows them, through scripts/strehl-control.py (never Computer Use).

    python -I shots-rv.py <run> <work dir> <png dir> [<Checks png name>]

Under the lock (run-rv.py's acquire), with this lane's desktop (bin/strehl-ui.exe), LOCALAPPDATA in
<work>/local, dead-end capture settings (controller 127.0.0.1:9; no host, camera, light or Pi is reached):
1. Offscreen screenshots of Capture from fixtures: `flight` (a checker journal with no light field: the light
   steady, nothing shown), `flight+light` (in flight: a 10 % step and a member 21 % off), `flight+light-done` (ended:
   the step, a drift and the member, the end sentence heading the feed).
2. The Checks row on a real render: this lane's checker follows <worst-case run> (a planted scratch copy) into the
   desktop's engine cache; a headless desktop imports and stacks it (its own engine reads that journal); the
   snapshot's `diagnostics.checks` is kept; then an offscreen screenshot of the Stack station of that render.
With a fourth argument only step 2 runs, on <run>, and its picture gets that name.
Writes <work>/shots.json.
"""
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location('R', HERE / 'run-rv.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

CTL = HERE.resolve().parents[3] / 'scripts' / 'strehl-control.py'
UI = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-lightwarn\bin\strehl-ui.exe')
CLI = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-lightwarn\bin\strehl.exe')
SIZE = '1680x1050'


def ctl(env, *args, session=None, timeout=120):
    cmd = [sys.executable, '-I', str(CTL), '--exe', str(UI)]
    if session:
        cmd += ['--session-file', str(session)]
    cmd += ['--timeout', str(min(timeout, 300)), *args]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout + 120)
    return r.returncode, r.stdout, r.stderr


def main():
    # Absolute: the desktop starts the engine in the run's folder, and a relative LOCALAPPDATA would move.
    run, work, png = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
    only = sys.argv[4] if len(sys.argv) > 4 else None
    R.refuse_owner_area(work, png)
    work.mkdir(parents=True)
    png.mkdir(parents=True, exist_ok=True)
    local = work / 'local'
    cache = local / 'strehl' / 'warpmaps'
    cache.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(local)
    settings = work / 'capture.json'
    settings.write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48,
                                    'lan': '127.0.0.0/8', 'receiver_config': str(work / 'receiver.json')}),
                        encoding='utf-8')
    (work / 'receiver.runs.json').write_text('{}', encoding='utf-8')
    out = {'ui_sha256': R.sha(UI), 'cli_sha256': R.sha(CLI), 'shots': {}}
    before = R.listing(run)
    ticket = R.acquire('shots')
    try:
        for fixture, name in () if only else (
                ('flight', 'capture-steady.png'), ('flight+light', 'capture-light-in-flight.png'),
                ('flight+light-done', 'capture-light-ended.png')):
            t = png / name
            rc, o, e = ctl(env, 'screenshot', '--route', 'capture', '--capture-settings', str(settings),
                           '--capture-fixture', fixture, '--size', SIZE, '--png', str(t),
                           '--catalog', str(work / ('cat-%s.projects.json' % fixture.replace('+', '-'))))
            out['shots'][name] = {'fixture': fixture, 'exit': rc, 'out': o.strip()[-300:], 'err': e.strip()[-300:]}
            print(name, rc, flush=True)
        # The checker on the worst-case run, into the desktop's engine cache.
        fenv = dict(env, STREHL_CACHE_DIR=str(cache))
        with open(work / 'follow.log', 'w', encoding='utf-8', errors='replace') as f:
            p = subprocess.run([str(CLI), 'follow', str(run), '--interval-ms', '200', '--idle-timeout-s', '120'],
                               env=fenv, stdout=f, stderr=subprocess.STDOUT, timeout=600)
        out['follow_exit'] = p.returncode
        out['follow_light'] = [x for x in (work / 'follow.log').read_text(encoding='utf-8').splitlines()
                               if x.startswith('light ')]
        # A headless desktop imports and stacks the run.
        session = work / 'session' / 'ready.json'
        session.parent.mkdir()
        cat = work / 'stack.projects.json'
        rc, o, e = ctl(env, 'launch', '--source', str(run), '--output-dir', str(work / 'results'), '--catalog',
                       str(cat), '--capture-settings', str(settings), session=session, timeout=120)
        out['launch'] = [rc, o.strip()[-300:], e.strip()[-300:]]
        t0, checks, snap, started = time.time(), None, None, None
        out['start_calls'] = []
        while rc == 0 and time.time() - t0 < 480:
            time.sleep(10)
            r2, o2, _ = ctl(env, 'snapshot', session=session)
            if r2 != 0:
                continue
            data = json.loads(o2).get('data', {})
            snap = data.get('result', {})
            checks = (snap.get('diagnostics') or {}).get('checks')
            act = (snap.get('activities') or {}).get('current') or []
            if started is None:
                req = work / ('start-%d.json' % int(time.time()))
                req.write_text(json.dumps({'expected_revision': data.get('revision'),
                                           'command': {'operation': 'start_stack'}}), encoding='utf-8')
                r4, o4, e4 = ctl(env, 'call', '--request', str(req), session=session)
                out['start_calls'].append([r4, o4.strip()[-300:], e4.strip()[-200:]])
                if r4 == 0 and '"error"' not in o4:
                    started = time.time()
                continue
            if not act and time.time() - started > 30 and (snap.get('activities') or {}).get('history_total'):
                break
        out['checks'] = checks
        out['activities'] = (snap or {}).get('activities')
        runs = sorted(p.parent for p in (work / 'results').glob('*/render.log')) \
            if (work / 'results').is_dir() else []
        out['results_listing'] = [str(p.relative_to(work)) for p in (work / 'results').rglob('*')][:60] \
            if (work / 'results').is_dir() else []
        out['result_runs'] = [str(x) for x in runs]
        r3, o3, e3 = ctl(env, 'shutdown', session=session, timeout=60)
        out['shutdown'] = [r3, o3.strip()[-200:], e3.strip()[-200:]]
        time.sleep(5)
        if runs:
            shutil.copyfile(cat, work / 'stack-copy.projects.json')
            t = png / (only or 'stack-checks-light.png')
            rc, o, e = ctl(env, 'screenshot', '--open-run', str(runs[-1]), '--catalog',
                           str(work / 'stack-copy.projects.json'), '--route', 'stack', '--size', '1680x1400',
                           '--png', str(t), '--capture-settings', str(settings), timeout=180)
            out['shots'][t.name] = {'exit': rc, 'out': o.strip()[-300:], 'err': e.strip()[-300:]}
    finally:
        R.release(ticket)
    out['run_unchanged'] = before == R.listing(run)
    (work / 'shots.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps(out)[:2000])


if __name__ == '__main__':
    main()
