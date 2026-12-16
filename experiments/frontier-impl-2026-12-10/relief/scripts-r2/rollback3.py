"""Lane relief, round 2, rule 56: Relief's file and the dust dots' file, each carrying a field a later build
wrote, through this build and candidates 14, 10 and 7 and back (the review's rollback2.py chain, both files).

A scratch copy of the scarab's run (it has the measured ground key, so its dots act). Before the first step its
two files are seeded: Relief 1.00 and two dots, each file with `"later_field": "kept"`. Then:
- this build opens it, edits contrast (set_develop), and the two files must be byte for byte as they were; it then
  sets a new strength, and Relief's file must carry the later field;
- an older build opens it, edits contrast, saves a version, exports a JPEG; what it did to each file is recorded;
- this build opens it again and reports what it finds, then the next older build follows.
Every process is shut down through the helper and seen gone.

  python -I rollback3.py <work>
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

tag, work = 'scarab', Path(sys.argv[1]).resolve()
work.mkdir(parents=True)
run = desk.make_run(tag, work / 'run')
EDITS = run / 'result.strehl-edits.json'
RELIEF = run / 'result.strehl-relief.json'
DOTS = run / 'result.strehl-ground-spots.json'
RELIEF.write_text(json.dumps({'format': 1, 'relief': 1.0, 'later_field': 'kept'}, indent=2), encoding='utf-8')
spot = {'frame': [9504, 6336], 'origin': [120, 140], 'lit': [[0, 0, 3], [1, 0, 3], [2, 1, 2]]}
spot2 = {'frame': [9504, 6336], 'origin': [300, 180], 'lit': [[0, 0, 2], [1, 0, 2]]}
DOTS.write_text(json.dumps({'format': 1, 'ground_spots': [spot, spot2], 'later_field': 'kept'}, indent=2),
                encoding='utf-8')
report = {'exe': {k: desk.sha(v) for k, v in desk.EXE.items()}, 'seeded': {'relief': RELIEF.read_text(),
                                                                          'dots_sha': desk.sha(DOTS)},
          'steps': []}


def files():
    dots = json.loads(DOTS.read_text(encoding='utf-8')) if DOTS.exists() else None
    return {'edits_sha': desk.sha(EDITS), 'relief': RELIEF.read_text() if RELIEF.exists() else None,
            'relief_sha': desk.sha(RELIEF), 'dots_sha': desk.sha(DOTS),
            'dots_count': len(dots['ground_spots']) if dots else None,
            'dots_later_field': dots.get('later_field') if dots else None}


def contrast_edit(s):
    snap = s.snapshot()
    recipe = snap['development']
    recipe['global']['contrast'] = recipe['global']['contrast'] + 5
    code, reply = s.call({'operation': 'set_develop', 'recipe': recipe})
    return [code, json.dumps(reply)[:160]]


def new_step(name, relief):
    before = files()
    s = desk.Session(desk.EXE['new'], work / name, tag, run)
    snap = s.snapshot()
    e = {'step': name, 'opened_relief': snap.get('relief'), 'held': snap.get('relief_held'),
         'ground_spots': snap.get('ground_spots'), 'contrast': snap['development']['global']['contrast'],
         'warnings': snap.get('warnings') or snap.get('edit_warnings'), 'files_before': before}
    e['edit'] = contrast_edit(s)
    time.sleep(3)
    s.snapshot()
    after_edit = files()
    e['after_look_edit_relief_unchanged'] = after_edit['relief_sha'] == before['relief_sha']
    e['after_look_edit_dots_unchanged'] = after_edit['dots_sha'] == before['dots_sha']
    e['set'] = s.call({'operation': 'set_relief', 'strength': relief})[0]
    e['close'] = s.close()
    e['files'] = files()
    report['steps'].append(e)
    print(json.dumps(e)[:1400], flush=True)


def old_step(name):
    before = files()
    s = desk.Session(desk.EXE[name], work / name, tag, run)
    snap = s.snapshot()
    e = {'step': name, 'warnings': snap.get('warnings') or snap.get('edit_warnings'),
         'ground_spots': snap.get('ground_spots')}
    e['edit'] = contrast_edit(s)
    code, reply = s.call({'operation': 'save_edit_version', 'name': f'{name} version'})
    e['version'] = [code, json.dumps(reply)[:160]]
    time.sleep(3)
    f = s.export(f'export-{name}', 'jpeg', {'color_space': 'srgb', 'hdr': False})
    shutil.move(str(f), work / f'export-{name}.jpg')
    e['close'] = s.close()
    e['files'] = files()
    e['relief_file_unchanged'] = e['files']['relief_sha'] == before['relief_sha']
    e['dots_file_unchanged'] = e['files']['dots_sha'] == before['dots_sha']
    report['steps'].append(e)
    print(json.dumps(e)[:1400], flush=True)


new_step('n1', 0.7)
for i, old in enumerate(('c14', 'c10', 'c7')):
    old_step(old)
    new_step(f'n{i + 2}', [1.25, 1.0, 0.85][i])
(work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
