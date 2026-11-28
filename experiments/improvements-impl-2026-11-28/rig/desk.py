"""Drive a test build of the desktop, headless, against the rig (improvements implementation,
2026-11-28). It runs with LOCALAPPDATA pointed at a scratch folder holding a copy of the owner's
capture settings, so the owner's catalog, settings, lens memory and engine cache are not touched.

  python desk.py launch EXE            start the test build headless (scratch state)
  python desk.py snap                  the calibration tools' state, shortened
  python desk.py capture               the capture section of the snapshot, shortened
  python desk.py call OP [JSON]        one control operation
  python desk.py watch LABEL           follow a calibration until it ends; log to desk-LABEL.jsonl
  python desk.py shutdown
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
SCRATCH = pathlib.Path('C:/strehl-scratch/impl-2026-11-28/desk')
APPDATA = SCRATCH / 'appdata'
SESSION = SCRATCH / 'ready.json'
EXE_FILE = SCRATCH / 'exe.txt'


def env():
    e = dict(os.environ)
    e['LOCALAPPDATA'] = str(APPDATA)
    return e


def control(args, stdin=None, timeout=60):
    exe = EXE_FILE.read_text().strip()
    p = subprocess.run(['python', str(REPO / 'scripts/strehl-control.py'), '--exe', exe, '--session-file',
                        str(SESSION), '--timeout', str(timeout)] + args, input=stdin, capture_output=True,
                       text=True, cwd=str(REPO), env=env())
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {'error': (p.stdout + p.stderr)[-1200:]}


def snapshot():
    return control(['snapshot'])


def call(command):
    rev = snapshot()['data']['revision']
    return control(['call', '--request', '-'], stdin=json.dumps({'expected_revision': rev, 'command': command}))


def capture(s):
    return ((s.get('data') or {}).get('result') or {}).get('capture') or {}


def launch(exe):
    (APPDATA / 'Strehl').mkdir(parents=True, exist_ok=True)
    owner = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl' / 'capture.json'
    shutil.copy2(owner, APPDATA / 'Strehl' / 'capture.json')
    EXE_FILE.write_text(exe)
    if SESSION.exists():
        SESSION.unlink()
    out = SCRATCH / 'results'
    out.mkdir(parents=True, exist_ok=True)
    print(json.dumps(control(['launch', '--output-dir', str(out)], timeout=120))[:600])


def main():
    what = sys.argv[1]
    if what == 'launch':
        launch(sys.argv[2])
    elif what == 'snap':
        print(json.dumps((capture(snapshot()).get('tools') or {}).get('calibration'), indent=1)[:8000])
    elif what == 'capture':
        c = capture(snapshot())
        print(json.dumps({k: c[k] for k in c if k not in ('tools',)}, indent=1)[:6000])
    elif what == 'call':
        cmd = {'operation': sys.argv[2]}
        if len(sys.argv) > 3:
            cmd.update(json.loads(sys.argv[3]))
        print(json.dumps(call(cmd))[:2000])
    elif what == 'watch':
        log_path = HERE / f'desk-{sys.argv[2]}.jsonl'
        t0 = time.time()
        last = None
        with log_path.open('a') as log:
            while True:
                c = (capture(snapshot()).get('tools') or {}).get('calibration') or {}
                p = c.get('pass') or {}
                row = {'t': round(time.time() - t0, 1), 'stage': p.get('stage'), 'calib': c.get('stage'),
                       'light_on': c.get('light_on_seconds'), 'secs': p.get('seconds'), 'sweep': p.get('sweep'),
                       'busiest': p.get('busiest'), 'looked': p.get('looked'), 'error': p.get('error')}
                log.write(json.dumps(row) + '\n')
                log.flush()
                key = (row['stage'], row['calib'])
                if key != last:
                    print(json.dumps(row)[:900], flush=True)
                    last = key
                if row['stage'] in ('done', 'failed') or (row['stage'] in (None, 'idle') and row['t'] > 20):
                    print(json.dumps(c, indent=1)[:9000])
                    break
                time.sleep(4)
    elif what == 'shutdown':
        print(json.dumps(control(['shutdown'], timeout=60))[:600])


main()
