"""Lane relief (round 1's shot.py, used again in round 2): offscreen screenshots of Develop with Relief off and at 1.00, from a given build, on a scratch copy of
the harlequin's run (scratch LOCALAPPDATA, catalog, output and a dead-end capture settings file).

usage: python -I shot.py EXE WORK
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rdesk  # noqa: E402

exe, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
work.mkdir(parents=True)
run = rdesk.make_run('harl', work / 'run')
edits = run / 'result.strehl-edits.json'
relief = run / 'result.strehl-relief.json'
results = {}
for name, strength, extra in [('off', 0.0, []), ('on', 1.0, []),
                              ('on-zoom', 1.0, ['--photo-zoom', '4', '--photo-center', '0.20,0.75'])]:
    if strength > 0:
        relief.write_text(json.dumps({'format': 1, 'relief': strength}, indent=2), encoding='utf-8')
    elif relief.exists():
        relief.unlink()
    w = work / name
    (w / 'state').mkdir(parents=True)
    (w / 'out').mkdir()
    rdesk.make_catalog('harl', run, w / 'catalog.json')
    settings = rdesk.dead_end_settings(w)
    png = work / f'develop-relief-{name}.png'
    code, out, err = rdesk.ctl(exe, w, 'screenshot', '--open-run', str(run), '--catalog', str(w / 'catalog.json'),
                               '--route', 'develop', '--capture-settings', str(settings), '--output-dir',
                               str(w / 'out'), '--size', '1680x1050', '--png', str(png), *extra, timeout=300)
    results[name] = {'exit': code, 'out': out.strip()[-400:], 'err': err.strip()[-400:], 'png': str(png),
                     'edits_sha': rdesk.sha(edits), 'relief_sha': rdesk.sha(relief)}
    print(name, json.dumps(results[name])[:600], flush=True)
(work / 'shots.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
