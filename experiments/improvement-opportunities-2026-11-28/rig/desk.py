"""Drive the controlled headless desktop (installed build, scratch settings) for the
calibration pass on the re-staged wing.

  python desk.py snap                  the calibration tools' state, shortened
  python desk.py call <operation> [json of extra fields]
  python desk.py watch                 follow the pass until it ends; log to desk/watch.jsonl
  python desk.py capture               the capture section of the snapshot, shortened
"""
import json
import os
import subprocess
import sys
import time

REPO = 'C:/dev/blog/death-of-software/projects/strehl'
EXE = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Strehl', 'Strehl.exe')
SESSION = 'C:/strehl-scratch/opps-2026-11-28/desk/ready.json'
LOG = 'C:/strehl-scratch/opps-2026-11-28/desk/watch.jsonl'


def control(args, stdin=None):
    p = subprocess.run(['python', f'{REPO}/scripts/strehl-control.py', '--exe', EXE, '--session-file', SESSION,
                        '--timeout', '60'] + args, input=stdin, capture_output=True, text=True, cwd=REPO)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {'error': (p.stdout + p.stderr)[-800:]}


def snapshot():
    return control(['snapshot'])


def call(command):
    rev = snapshot()['data']['revision']
    return control(['call', '--request', '-'], stdin=json.dumps({'expected_revision': rev, 'command': command}))


def capture(s):
    return ((s.get('data') or {}).get('result') or {}).get('capture') or {}


def main():
    what = sys.argv[1]
    if what == 'snap':
        print(json.dumps((capture(snapshot()).get('tools') or {}).get('calibration'), indent=1)[:6000])
    elif what == 'capture':
        c = capture(snapshot())
        print(json.dumps({k: c[k] for k in c if k not in ('tools',)}, indent=1)[:5000])
    elif what == 'call':
        cmd = {'operation': sys.argv[2]}
        if len(sys.argv) > 3:
            cmd.update(json.loads(sys.argv[3]))
        print(json.dumps(call(cmd))[:1500])
    elif what == 'watch':
        t0 = time.time()
        last = None
        with open(LOG, 'a') as log:
            while True:
                c = (capture(snapshot()).get('tools') or {}).get('calibration') or {}
                p = c.get('pass') or {}
                row = {'t': round(time.time() - t0, 1), 'stage': p.get('stage'), 'calib': c.get('stage'),
                       'light_on': c.get('light_on_seconds'), 'secs': p.get('seconds'), 'sweep': p.get('sweep'),
                       'busiest': p.get('busiest'), 'test_top': p.get('test_top'), 'shutters': p.get('shutters'),
                       'error': p.get('error')}
                log.write(json.dumps(row) + '\n')
                log.flush()
                key = (row['stage'], row['calib'])
                if key != last:
                    print(json.dumps(row)[:700], flush=True)
                    last = key
                if row['stage'] in ('done', 'failed') or (row['stage'] in (None, 'idle') and row['t'] > 20):
                    print(json.dumps(c, indent=1)[:9000])
                    break
                time.sleep(5)


main()
