"""Review, round 3: the Relief row's words in each state, offscreen screenshots of the frozen round 3 desktop.

  python -I rowshots.py <work>
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

EXE = Path(r'C:\strehl-scratch\impl\relief\r3\bin\Strehl-relief-round3.exe')
work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True)
out = {}
for tag, relief in (('weevil', 1.0), ('scarab', 1.0), ('harl', 1.0), ('harl', 0.0)):
    name = f'{tag}-{relief}'
    run = desk.make_run(tag, work / f'run-{name}')
    if relief:
        (run / 'result.strehl-relief.json').write_text(json.dumps({'format': 1, 'relief': relief}), encoding='utf-8')
    w = work / name
    (w / 'state').mkdir(parents=True)
    desk.make_catalog(tag, run, w / 'catalog.json')
    png = w / f'develop-{name}.png'
    cmd = [sys.executable, '-I', str(desk.HELPER), '--exe', str(EXE), '--timeout', '300', 'screenshot',
           '--open-run', str(run), '--catalog', str(w / 'catalog.json'), '--capture-settings',
           str(desk.dead_end_settings(w)), '--route', 'develop', '--size', '1680x1050', '--png', str(png)]
    done = subprocess.run(cmd, capture_output=True, text=True, env=desk.env_for(w), timeout=600)
    out[name] = {'exit': done.returncode, 'png': str(png) if png.exists() else None,
                 'backdrop': json.loads((run / 'result.strehl-edits.json').read_text()).get('backdrop')}
    print(name, out[name], flush=True)
(work / 'shots.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
