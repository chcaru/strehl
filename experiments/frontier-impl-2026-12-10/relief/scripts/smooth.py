"""Lane relief, rule 51 Develop cells: check-smoothness.py runs (offscreen, 1680 x 1050, the Develop route on a
scratch copy of the harlequin's run) in a given order of arms, each under the GPU lock, with the root's idle line
before each; stops cleanly if idle_s < 300 or wow=1.

Arms: B = candidate 14's packaged desktop (no Relief file is read); N0 = this branch, no Relief file; N1 = this
branch, the run copy holding `result.strehl-relief.json` at 1.00.

usage: python -I smooth.py OUT_DIR ARM... [--script S.json]
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WT = Path(r'C:\strehl-scratch\impl\wt\relief')
SM = Path(r'C:\strehl-scratch\impl\relief\smooth')
EXE = {'B': Path(r'C:\strehl-scratch\impl\integration\c14\package\Strehl.exe'),
       'N0': Path(r'C:\strehl-scratch\impl\relief\bin\Strehl-relief-r2.exe'),
       'N1': Path(r'C:\strehl-scratch\impl\relief\bin\Strehl-relief-r2.exe')}
RUN = {'B': 'run-plain', 'N0': 'run-plain', 'N1': 'run-relief'}
LOCK = Path(r'C:\strehl-scratch\impl\locks\gpu.lock')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
args = sys.argv[1:]
script = None
if '--script' in args:
    i = args.index('--script')
    script = args[i + 1]
    del args[i:i + 2]
out, arms = Path(args[0]), args[1:]
out.mkdir(parents=True, exist_ok=True)
log = []
for n, arm in enumerate(arms):
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                       capture_output=True, text=True)
    line = r.stdout.strip()
    f = dict(p.split('=', 1) for p in line.split() if '=' in p)
    entry = {'n': n, 'arm': arm, 'idle': line}
    if float(f.get('idle_s', '0').replace(',', '')) < 300 or f.get('wow') != '0':
        entry['state'] = 'not run: machine not idle'
        log.append(entry)
        print(json.dumps(entry), flush=True)
        break
    while True:
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            time.sleep(30)
    (LOCK / 'owner.txt').write_text('relief', encoding='utf-8')
    try:
        d = out / f'{n:02d}-{arm}'
        cmd = [sys.executable, '-I', str(WT / 'scripts' / 'check-smoothness.py'), 'run', '--exe', str(EXE[arm]),
               '--run', str(SM / RUN[arm]), '--catalog', str(SM / (RUN[arm] + '-catalog.json')),
               '--route', 'develop', '--out', str(d)]
        if script:
            cmd += ['--script', script]
        t = time.time()
        p = subprocess.run(cmd, capture_output=True, text=True)
        entry.update({'exit': p.returncode, 'seconds': round(time.time() - t, 1), 'stdout': p.stdout[-3000:],
                      'stderr': p.stderr[-800:]})
    finally:
        shutil.rmtree(LOCK)
    log.append(entry)
    print(json.dumps({k: entry[k] for k in ('n', 'arm', 'idle', 'exit', 'seconds')}), flush=True)
    fixture = out / f'{n:02d}-{arm}' / 'fixture'
    if fixture.exists():
        shutil.rmtree(fixture)
(out / f'log-{int(time.time())}.json').write_text(json.dumps(log, indent=1), encoding='utf-8')
