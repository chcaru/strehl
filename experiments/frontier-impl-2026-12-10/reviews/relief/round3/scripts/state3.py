"""Review, round 3: the half save, both directions, both at once, and a retry after the remedy, with the
frozen round 3 desktop on a scratch copy of the scarab's run (ground key: its dots act).

  python -I state3.py <work>
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

EXE = Path(r'C:\strehl-scratch\impl\relief\r3\bin\Strehl-relief-round3.exe')
work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True)
run = desk.make_run('scarab', work / 'run')
EDITS, RELIEF, DOTS = (run / 'result.strehl-edits.json', run / 'result.strehl-relief.json',
                       run / 'result.strehl-ground-spots.json')
SPOT = {'frame': [9504, 6336], 'origin': [120, 120], 'lit': [[0, 0, 2], [1, 0, 2]]}
SPOT2 = {'frame': [9504, 6336], 'origin': [300, 300], 'lit': [[0, 0, 3]]}
report = []
n = 0


def files():
    def text(p):
        return p.read_bytes().decode('latin1') if p.exists() else None
    return {'edits_sha': desk.sha(EDITS)[:12], 'relief': text(RELIEF), 'dots': text(DOTS)}


def bump(s):
    recipe = s.snapshot()['development']
    recipe['global']['exposure'] = round(recipe['global']['exposure'] + 0.05, 3)
    return s.call({'operation': 'set_develop', 'recipe': recipe})


def case(name, steps):
    global n
    n += 1
    RELIEF.write_text(json.dumps({'format': 1, 'relief': 1.0}), encoding='utf-8')
    DOTS.write_text(json.dumps({'format': 1, 'ground_spots': [SPOT]}), encoding='utf-8')
    s = desk.Session(EXE, work / f'{n:02d}-{name}', 'scarab', run)
    e = {'case': name, 'before': files()}
    for label, step in steps:
        r = step(s)
        time.sleep(3)
        snap = s.snapshot()
        e[label] = {'reply': json.dumps(r)[:200], 'files': files(), 'relief': snap.get('relief'),
                    'error': (snap.get('error') or '')[:200]}
    e['close'] = s.close()
    e['after_close'] = files()
    e['recovery'] = sorted(p.name for p in (work / f'{n:02d}-{name}').glob('*recovered-edits/*'))
    report.append(e)
    print(json.dumps(e)[:3000], flush=True)


def ext_dots(s):
    DOTS.write_text(json.dumps({'format': 1, 'ground_spots': [SPOT, SPOT2]}), encoding='utf-8')
    return 'dots changed elsewhere'


def ext_relief(s):
    RELIEF.write_text(json.dumps({'format': 1, 'relief': 0.5}), encoding='utf-8')
    return 'relief changed elsewhere'


def remedy(s):
    RELIEF.write_text(json.dumps({'format': 1, 'relief': 1.0}), encoding='utf-8')
    DOTS.write_text(json.dumps({'format': 1, 'ground_spots': [SPOT]}), encoding='utf-8')
    return 'both put back as opened'


set07 = lambda s: s.call({'operation': 'set_relief', 'strength': 0.7})  # noqa: E731
restore = lambda s: s.call({'operation': 'restore_ground_spots'})  # noqa: E731
case('dots-elsewhere-then-relief', [('ext', ext_dots), ('relief0.7', set07)])
case('relief-elsewhere-then-dots', [('ext', ext_relief), ('restore-dots', restore)])
case('both-elsewhere-then-exposure', [('ext1', ext_dots), ('ext2', ext_relief), ('exposure', bump)])
case('refused-then-remedy-then-retry', [('ext', ext_dots), ('relief0.7', set07), ('remedy', remedy),
                                        ('exposure', bump)])
(work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
