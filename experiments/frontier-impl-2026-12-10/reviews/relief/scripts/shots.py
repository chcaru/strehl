"""Review of lane relief, point 12: offscreen screenshots of Develop through the helper, the Relief row in three
states (on at 1.00, at 0.50, held by a later-format file), and the Export station's history after a Relief change.

  python -I shots.py <tag> <work>
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

tag, work = sys.argv[1], Path(sys.argv[2]).resolve()
work.mkdir(parents=True)
run = desk.make_run(tag, work / 'run')
RELIEF = run / 'result.strehl-relief.json'
out = {}
for name, content, extra in (('on-1.00', {'format': 1, 'relief': 1.0}, []),
                             ('on-0.50', {'format': 1, 'relief': 0.5}, []),
                             ('held-format2', {'format': 2, 'relief': 1.0}, []),
                             ('on-1.00-native', {'format': 1, 'relief': 1.0},
                              ['--photo-scale', '1', '--photo-center', '0.62,0.12'])):
    RELIEF.write_text(json.dumps(content), encoding='utf-8')
    w = work / name
    (w / 'state').mkdir(parents=True)
    desk.make_catalog(tag, run, w / 'catalog.json')
    settings = desk.dead_end_settings(w)
    png = w / f'develop-{name}-1680x1050.png'
    cmd = [sys.executable, '-I', str(desk.HELPER), '--exe', str(desk.EXE['new']), '--timeout', '300', 'screenshot',
           '--open-run', str(run), '--catalog', str(w / 'catalog.json'), '--capture-settings', str(settings),
           '--route', 'develop', '--size', '1680x1050', '--png', str(png), *extra]
    done = subprocess.run(cmd, capture_output=True, text=True, env=desk.env_for(w), timeout=600)
    out[name] = {'exit': done.returncode, 'png': str(png) if png.exists() else None, 'stderr': done.stderr[-300:]}
    print(name, out[name], flush=True)
RELIEF.unlink()
(work / 'shots.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
