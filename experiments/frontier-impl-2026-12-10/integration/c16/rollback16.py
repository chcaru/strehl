"""Candidate 16, check 4, the roll-back case for the desktop's records: a desktop hold kept by candidate
16's packaged desktop, the desktop and its watchdog helpers killed (as a power cut: the record stays and
the appliance stays held), then candidate 15's packaged desktop started on the same scratch Capture
settings and LOCALAPPDATA. Its start-up sweep (since C8) must release the record left by candidate 16
(owner gone), once, with the record's own token, and remove the record.

The host is candidate 16's demo host (c16 bins) with Fan `on: desktop`, settle 30 s. Scratch folders,
scratch LOCALAPPDATA, scratch ports only; every process found by its own image path or pid.

  python -I rollback16.py --bin <c16 bins> --new <c16 Strehl.exe> --old <c15 Strehl.exe> --out <scratch>
"""
import argparse
import importlib.util
import json
import os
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


def pids_of(exe):
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          f"(Get-Process | Where-Object {{ $_.Path -eq '{exe}' }}).Id"],
                         capture_output=True, text=True).stdout.split()
    return [int(x) for x in out]


def launch(exe, session, settings, catalog, env):
    # Each desktop its own catalog: a killed desktop leaves its catalog's .headless-lock behind.
    return subprocess.Popen([sys.executable, '-I', CTL, '--exe', exe, '--session-file', session, '--timeout', '120',
                             'launch', '--capture', '--capture-settings', settings, '--catalog', catalog, '--wait'],
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--new', required=True)
    a.add_argument('--old', required=True)
    a.add_argument('--out', required=True)
    args = a.parse_args()
    bins, new, old, out = (os.path.abspath(x) for x in (args.bin, args.new, args.old, args.out))
    desk = os.path.join(out, 'desktop')
    local = os.path.join(desk, 'local')
    os.makedirs(local, exist_ok=True)
    env = dict(os.environ, LOCALAPPDATA=local)
    st = os.path.join(desk, 'fixture')
    e = r2.fixture_entry(bins, 'Fan', st)
    with open(os.path.join(desk, 'holds.json'), 'w') as f:
        json.dump({'holds': [dict(name='Fan', hold=e['hold'], release=e['release'], check=e['check'],
                                  timeout_s=10)]}, f)
    h = r2.Host(bins, os.path.join(out, 'host'),
                [dict(name='Fan', route='command', on='desktop', on_fail='stop', settle_s=30)], 'helper')
    settings = os.path.join(desk, 'capture.json')
    s1, s2 = os.path.join(out, 'session-new.json'), os.path.join(out, 'session-old.json')
    r = dict(scenario='a desktop hold record left by candidate 16, read by candidate 15')
    first = second = None
    h.start()
    try:
        with open(settings, 'w') as f:
            json.dump({'controller': h.url(), 'pairing_key': h.key,
                       'receiver_config': os.path.join(desk, 'receiver.json')}, f)
        first = launch(new, s1, settings, os.path.join(desk, 'catalog-new.json'), env)
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 120)
        s, e1 = r2.stack(h, lambda: h.plan_and_start(planes=3), 180)
        r['kept'] = bool(r2.named(e1, 'hold_kept')) and r2.read(st) == 'held'
        records = os.path.join(desk, 'holds')
        r['records_before'] = sorted(os.listdir(records)) if os.path.isdir(records) else []
        # As a power cut: the helpers, the desktop, the helpers again.
        sess.kill_helpers(desk)
        killed = pids_of(new)
        for pid in killed:
            subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
        sess.kill_helpers(desk)
        first.wait(timeout=60)
        r['killed'] = killed
        time.sleep(3)
        r['held_after_kill'] = r2.read(st) == 'held'
        r['records_after_kill'] = sorted(os.listdir(records)) if os.path.isdir(records) else []
        t = r2.now_ms()
        second = launch(old, s2, settings, os.path.join(desk, 'catalog-old.json'), env)
        ok = r2.wait(lambda: r2.read(st) == 'released', 60)
        rel = sess.released_at(st)
        r['old_desktop'] = dict(released=ok, after_launch_ms=(rel - t) if rel else None,
                                releases=r2.read(st + '.log').count(' release arg='),
                                records_after=sorted(os.listdir(records)) if os.path.isdir(records) else [])
        r['passed'] = (r['kept'] and r['held_after_kill'] and bool(r['records_after_kill']) and ok
                       and r['old_desktop']['releases'] == 1)
    except Exception as ex:
        r['passed'] = False
        r['error'] = repr(ex)
    finally:
        if second is not None:
            subprocess.run([sys.executable, '-I', CTL, '--exe', old, '--session-file', s2, 'shutdown'],
                           capture_output=True, text=True, env=env)
            try:
                second.wait(timeout=30)
            except subprocess.TimeoutExpired:
                second.kill()
        if first is not None and first.poll() is None:
            first.kill()
        sess.kill_helpers(desk)
        h.kill()
    print(json.dumps(r), flush=True)
    sys.exit(0 if r['passed'] else 1)


if __name__ == '__main__':
    main()
