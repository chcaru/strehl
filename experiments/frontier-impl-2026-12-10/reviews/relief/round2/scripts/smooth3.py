"""Review, round 2, point 4: Develop smoothness cells of my own (check-smoothness.py run, offscreen, 1680 x
1050, Develop route), on scratch copies of the harlequin's run. Arms: B = candidate 14's packaged desktop on a
copy without a Relief file; N1 = this review's build of the round 2 head on a copy with Relief 1.00. The root's
idle line before each run; stops if idle_s < 1800, wow != 0, or a cargo/rustc not started here is running.

  python -I smooth3.py <out> [--script S.json] ARM...
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

WT = Path(r'C:\strehl-scratch\impl\wt\review-relief')
EXE = {'B': desk.EXE['c14'], 'N1': Path(r'C:\strehl-scratch\impl\review-relief\bin\Strehl-review2.exe')}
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
base = Path(r'C:\strehl-scratch\impl\review-relief\work\smooth')
for name, relief in (('run-plain', False), ('run-relief', True)):
    if not (base / name).exists():
        desk.make_run('harl', base / name)
        desk.make_catalog('harl', base / name, base / f'{name}-catalog.json')
        if relief:
            (base / name / 'result.strehl-relief.json').write_text('{"format": 1, "relief": 1.0}', encoding='utf-8')
log = []
for n, arm in enumerate(arms):
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                          capture_output=True, text=True).stdout.strip()
    f = dict(p.split('=', 1) for p in line.split() if '=' in p)
    builds = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq rustc.exe', '/NH'], capture_output=True, text=True).stdout
    entry = {'n': n, 'arm': arm, 'idle': line, 'rustc_running': 'rustc.exe' in builds}
    if float(f.get('idle_s', '0').replace(',', '')) < 1800 or f.get('wow') != '0' or entry['rustc_running']:
        entry['state'] = 'not run: machine not quiet'
        log.append(entry)
        print(json.dumps(entry), flush=True)
        break
    while True:
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            time.sleep(30)
    (LOCK / 'owner.txt').write_text('review-relief', encoding='utf-8')
    try:
        d = out / f'{n:02d}-{arm}'
        run = base / ('run-relief' if arm == 'N1' else 'run-plain')
        cmd = [sys.executable, '-I', str(WT / 'scripts' / 'check-smoothness.py'), 'run', '--exe', str(EXE[arm]),
               '--run', str(run), '--catalog', str(base / f'{run.name}-catalog.json'), '--route', 'develop',
               '--out', str(d)]
        if script:
            cmd += ['--script', script]
        t = time.time()
        p = subprocess.run(cmd, capture_output=True, text=True)
        entry.update({'exit': p.returncode, 'seconds': round(time.time() - t, 1), 'stdout': p.stdout[-2500:],
                      'stderr': p.stderr[-600:]})
    finally:
        shutil.rmtree(LOCK)
    log.append(entry)
    print(json.dumps({k: entry[k] for k in ('n', 'arm', 'idle', 'exit', 'seconds')}), flush=True)
    fixture = out / f'{n:02d}-{arm}' / 'fixture'
    if fixture.exists():
        shutil.rmtree(fixture)
(out / f'log-{int(time.time())}.json').write_text(json.dumps(log, indent=1), encoding='utf-8')
