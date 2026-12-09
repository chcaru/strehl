"""The calibration before E1 (exposure lane's request): one Calibrate pass through a HEADLESS desktop
(the installed Strehl.exe, the owner's build), on a scratch copy of the Capture settings (never the
owner's files). Adapted from experiments/decisions-2026-12-07/aperture/calib-pass.py. Run only while
holding C:/strehl-scratch/sw/locks/rig.lock, after `night.py found`.

  python calib.py <Strehl.exe> <out.json>

Refuses to start if any Strehl desktop is running other than the installed capture receiver (the
owner's window). Copies capture.json (and its lens-memory and focus-offset siblings, if present) into
C:/strehl-scratch/day/aperture/rig/settings, passes it by path only and never prints it, and deletes
the copy afterwards. Sends `calibrate`, records each stage, the pass's aperture block and the proof,
then shuts the session down. Runs the pass made (survey and test kinds created after the start) are
listed in the record for `rig.py delete-pass`; the host's plan is put back by `rig.py restore`.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
SCRATCH = pathlib.Path('C:/strehl-scratch/sw/rig/calib')
CAPTURES = pathlib.Path('D:/StrehlCaptures')
OWNER = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl'
SIBLINGS = ('capture.json', 'capture-lens-memory.json', 'capture-focus-offsets.json')


def strehl_processes():
    ps = ('Get-CimInstance Win32_Process | Where-Object { $_.Name -match "strehl" } | '
          'Select-Object ProcessId, Name, CommandLine | ConvertTo-Json -Compress')
    r = subprocess.run(['pwsh', '-NoProfile', '-Command', ps], capture_output=True, text=True)
    out = json.loads(r.stdout) if r.stdout.strip() else []
    return out if isinstance(out, list) else [out]


def desktops_open():
    return [p for p in strehl_processes() if p['Name'].lower() in ('strehl.exe', 'strehl-ui.exe')
            and '--capture-receiver' not in (p.get('CommandLine') or '')
            and '--engine-worker' not in (p.get('CommandLine') or '')]


def main(exe, out):
    open_now = desktops_open()
    if open_now:
        rec = {'skipped': 'a Strehl desktop is open (the owner\'s window)',
               'processes': [{'pid': p['ProcessId'], 'name': p['Name']} for p in open_now]}
        out.write_text(json.dumps(rec, indent=1) + '\n')
        print(rec['skipped'])
        return
    work = SCRATCH / 'settings'
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    for name in SIBLINGS:
        if (OWNER / name).exists():
            shutil.copy2(OWNER / name, work / name)
    settings = work / 'capture.json'
    session = SCRATCH / ('ready-%d.json' % int(time.time()))
    ctl = [sys.executable, str(ROOT / 'scripts/strehl-control.py'), '--exe', exe, '--session-file', str(session),
           '--timeout', '60']

    def run(args, stdin=None):
        r = subprocess.run(ctl + args, input=stdin, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError('control %s failed (exit %d)' % (args[0], r.returncode))
        return json.loads(r.stdout) if r.stdout.strip() else None

    def snap():
        d = run(['snapshot'])['data']
        res = d['result']
        res['revision'] = d['revision']
        return res

    def call(command):
        req = json.dumps({'expected_revision': snap()['revision'], 'command': command})
        return run(['call', '--request', '-'], stdin=req)

    def until(pred, timeout, what):
        end_at = time.time() + timeout
        while time.time() < end_at:
            d = snap()
            if pred(d):
                return d
            time.sleep(1.0)
        raise RuntimeError('timed out waiting for ' + what)

    rec = {'started_unix': time.time()}
    before = {p.name for p in CAPTURES.iterdir()}
    run(['launch', '--capture', '--capture-settings', str(settings), '--output-dir', str(SCRATCH / 'results'),
         '--catalog', str(SCRATCH / ('catalog-%d.projects.json' % int(time.time())))])
    try:
        call({'operation': 'open_capture'})
        d = until(lambda d: (d['capture'].get('state') or {}).get('editable') is True, 180, 'the camera')
        st = d['capture']['state']
        rec['before'] = {'f_number': (st.get('exposure') or {}).get('f_number'), 'shots': st.get('shots_per_plane')}
        t0 = time.time()
        call({'operation': 'calibrate'})
        stages, d = [], None
        while time.time() - t0 < 1500:
            d = snap()
            pas = (d['capture']['tools']['calibration'] or {}).get('pass') or {}
            stage = pas.get('stage')
            if stage and (not stages or stages[-1][1] != stage):
                stages.append((round(time.time() - t0, 1), stage))
                print(stages[-1], flush=True)
            if stage in ('done', 'failed'):
                break
            time.sleep(1.0)
        rec['stages'] = stages
        rec['pass_seconds'] = round(time.time() - t0, 1)
        pas = d['capture']['tools']['calibration'].get('pass') or {}
        rec['pass'] = {k: pas.get(k) for k in ('stage', 'error', 'stopped_in', 'range', 'busiest', 'f_number',
                                                'aperture', 'shutters', 'survey_depth')}
        cal = d['capture']['tools']['calibration'] or {}
        rec['calibration_keys'] = sorted(cal.keys())
        rec['calibration'] = {k: v for k, v in cal.items() if len(json.dumps(v)) < 200000}
        d = until(lambda d: not ((d['capture']['tools']['calibration'].get('proof') or {}).get('running'))
                  and not d['capture']['state'].get('busy'), 300, 'the proof')
        rec['proof'] = d['capture']['tools']['calibration'].get('proof')
        st = d['capture']['state']
        rec['after'] = {'f_number': (st.get('exposure') or {}).get('f_number'), 'shots': st.get('shots_per_plane'),
                        'plan': {k: v for k, v in (st.get('plan') or {}).items() if k != 'subject'},
                        'exposure': {k: v for k, v in (st.get('exposure') or {}).items() if not k.endswith('_options')}}
    finally:
        try:
            run(['shutdown'])
        except Exception as e:  # noqa: BLE001
            rec['shutdown_error'] = str(e)
        rec['runs_made'] = sorted({p.name for p in CAPTURES.iterdir()} - before)
        out.write_text(json.dumps(rec, indent=1) + '\n')
        shutil.rmtree(work, ignore_errors=True)
    a = (rec.get('pass') or {}).get('aperture') or {}
    print('stage', (rec.get('pass') or {}).get('stage'), '| left at', a.get('left'), '|',
          (a.get('check') or {}).get('reason') or a.get('note'), '| runs left', rec['runs_made'])


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], pathlib.Path(sys.argv[2]))
