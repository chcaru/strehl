"""Lane relief, round 2: after rollback3.py, what do candidates 10 and 7 do with a later field in the dots' file?
(In that chain candidate 14 had already dropped it.) The same run copy; before each older build the dots' file is
seeded again with the later field; the older build edits contrast and closes; then this build opens the
photograph, edits contrast, and the files are recorded.

  python -I rollback3b.py <work of rollback3.py>
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

work = Path(sys.argv[1]).resolve()
run = work / 'run'
DOTS = run / 'result.strehl-ground-spots.json'
RELIEF = run / 'result.strehl-relief.json'
report = []


def files():
    dots = json.loads(DOTS.read_text(encoding='utf-8')) if DOTS.exists() else None
    return {'dots_sha': desk.sha(DOTS), 'dots_count': len(dots['ground_spots']) if dots else None,
            'dots_later_field': dots.get('later_field') if dots else None, 'relief_sha': desk.sha(RELIEF)}


def edit(s):
    snap = s.snapshot()
    recipe = snap['development']
    recipe['global']['contrast'] = recipe['global']['contrast'] + 5
    return s.call({'operation': 'set_develop', 'recipe': recipe})[0], snap.get('ground_spots')


for old in ('c10', 'c7'):
    dots = json.loads(DOTS.read_text(encoding='utf-8'))
    dots['later_field'] = 'kept'
    DOTS.write_text(json.dumps(dots, indent=2), encoding='utf-8')
    seeded = files()
    s = desk.Session(desk.EXE[old], work / f'{old}-b', 'scarab', run)
    code, spots = edit(s)
    time.sleep(3)
    e = {'step': old, 'seeded': seeded, 'edit': code, 'ground_spots_seen': spots}
    e['close'] = s.close()
    e['after'] = files()
    s = desk.Session(desk.EXE['new'], work / f'n-after-{old}', 'scarab', run)
    code, spots = edit(s)
    time.sleep(3)
    e['new_edit'] = code
    e['new_ground_spots_seen'] = spots
    e['new_close'] = s.close()
    e['after_new'] = files()
    report.append(e)
    print(json.dumps(e), flush=True)
(work / 'report-b.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
