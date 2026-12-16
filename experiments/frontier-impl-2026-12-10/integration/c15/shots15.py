"""Candidate 15, check 4: the Develop station with the Relief row at 0 and at 1.00, offscreen screenshots of the
packaged desktop through scripts/strehl-control.py, at 1680x1050, 1440x900 and the window's minimum 1060x720.
A scratch copy of the scarab's run (measured ground key); a fresh catalog per screenshot; a dead-end capture
settings file; scratch LOCALAPPDATA.

  python -I shots15.py <work> [size ...]

At 1060x720 the row lies below the panel's fold (the panel scrolls), so 1060x1050 shows it at the minimum width.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d15  # noqa: E402

EXE = d15.EXE['c15']
work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True)
run = d15.make_run('scarab', work / 'run')
relief = run / 'result.strehl-relief.json'
out = {}
for strength in (0.0, 1.0):
    if strength:
        relief.write_text(json.dumps({'format': 1, 'relief': strength}), encoding='utf-8')
    elif relief.exists():
        relief.unlink()
    for size in (sys.argv[2:] or ['1680x1050', '1440x900', '1060x720']):
        name = f'develop-relief{strength:.2f}-{size}'
        w = work / name
        (w / 'state').mkdir(parents=True)
        d15.make_catalog('scarab', run, w / 'catalog.json')
        png = work / f'{name}.png'
        cmd = [sys.executable, '-I', str(d15.HELPER), '--exe', str(EXE), '--timeout', '300', 'screenshot',
               '--open-run', str(run), '--catalog', str(w / 'catalog.json'), '--capture-settings',
               str(d15.dead_end_settings(w)), '--route', 'develop', '--size', size, '--png', str(png)]
        done = subprocess.run(cmd, capture_output=True, text=True, env=d15.env_for(w), timeout=600)
        out[name] = {'exit': done.returncode, 'png': str(png) if png.exists() else None,
                     'tail': (done.stdout + done.stderr)[-300:]}
        print(name, json.dumps(out[name]), flush=True)
out['relief_file_after'] = relief.read_text() if relief.exists() else None
(work / 'shots.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
