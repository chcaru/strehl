"""Review, round 2, point 6: rule 56 for both side files, with the round 2 desktop on a scratch copy of the
scarab's run (it has a ground key, so its dots act).

  python -I state2.py <work>
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

EXE = Path(r'C:\strehl-scratch\impl\review-relief\bin\Strehl-review2.exe')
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
    return {'edits_sha': desk.sha(EDITS), 'relief': text(RELIEF), 'dots': text(DOTS)}


def bump(s):
    recipe = s.snapshot()['development']
    recipe['global']['exposure'] = round(recipe['global']['exposure'] + 0.05, 3)
    return s.call({'operation': 'set_develop', 'recipe': recipe})


def case(name, relief, dots, steps):
    global n
    n += 1
    for p, content in ((RELIEF, relief), (DOTS, dots)):
        if content is None:
            if p.exists():
                p.unlink()
        else:
            p.write_bytes(content if isinstance(content, bytes) else json.dumps(content).encode())
    s = desk.Session(EXE, work / f'{n:02d}-{name}', 'scarab', run)
    snap = s.snapshot()
    e = {'case': name, 'before': files(),
         'opened': {'relief': snap.get('relief'), 'relief_held': snap.get('relief_held'),
                    'ground_spots': snap.get('ground_spots')}}
    for label, step in steps:
        r = step(s)
        time.sleep(3)
        snap = s.snapshot()
        e[label] = {'reply': json.dumps(r)[:300], 'files': files(), 'relief': snap.get('relief'),
                    'error': snap.get('error')}
    e['close'] = s.close()
    e['after_close'] = files()
    e['recovery'] = [p.name for p in (work / f'{n:02d}-{name}').glob('*recovered-edits/*')]
    report.append(e)
    print(json.dumps(e)[:2500], flush=True)


NESTED_R = {'format': 1, 'relief': 0.8, 'later': {'deep': {'x': [1, 2, None]}, 's': 'kept'}}
NESTED_D = {'format': 1, 'ground_spots': [SPOT], 'later': {'n': [1, {'m': None}]}}
case('nested-extra', NESTED_R, NESTED_D,
     [('exposure', bump), ('relief-0.6', lambda s: s.call({'operation': 'set_relief', 'strength': 0.6})),
      ('restore-dots', lambda s: s.call({'operation': 'restore_ground_spots'})),
      ('relief-0', lambda s: s.call({'operation': 'set_relief', 'strength': 0.0}))])
case('relief-as-string', {'format': 1, 'relief': '0.8'}, None, [('exposure', bump)])
case('duplicate-key', b'{"format": 1, "relief": 0.8, "relief": 0.9}', None, [('exposure', bump)])
case('format-as-string', {'format': '1', 'relief': 0.8}, None, [('exposure', bump)])
case('spot-with-later-field', {'format': 1, 'relief': 1.0},
     {'format': 1, 'ground_spots': [dict(SPOT, later=1)]}, [('exposure', bump)])


def other_program_changes_dots(s):
    DOTS.write_text(json.dumps({'format': 1, 'ground_spots': [SPOT, SPOT2]}), encoding='utf-8')
    return s.call({'operation': 'set_relief', 'strength': 0.7})


case('dots-changed-elsewhere-then-relief', {'format': 1, 'relief': 1.0}, {'format': 1, 'ground_spots': [SPOT]},
     [('change', other_program_changes_dots), ('exposure', bump)])
(work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
