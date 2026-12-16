"""Review of lane relief, rule 56: a photograph with Relief, through candidates 14, 10 and 7 and back.

Different from the lane's chain: the older builds change contrast (not exposure), save a version, and export a
JPEG; after each, this branch's desktop opens the photograph and reports what it finds, then sets Relief 0.70
(so each older build meets a changed Relief file), and the next older build follows.

  python -I rollback2.py <tag> <work>
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

tag, work = sys.argv[1], Path(sys.argv[2]).resolve()
work.mkdir(parents=True)
run = desk.make_run(tag, work / 'run')
EDITS = run / 'result.strehl-edits.json'
RELIEF = run / 'result.strehl-relief.json'
report = {'exe': {k: desk.sha(v) for k, v in desk.EXE.items()}, 'steps': []}


def files():
    return {'edits_sha': desk.sha(EDITS), 'relief': RELIEF.read_text() if RELIEF.exists() else None}


def new_step(name, relief):
    s = desk.Session(desk.EXE['new'], work / name, tag, run)
    snap = s.snapshot()
    e = {'step': name, 'opened_relief': snap.get('relief'), 'held': snap.get('relief_held'),
         'contrast': snap['development']['global']['contrast'],
         'warnings': snap.get('warnings') or snap.get('edit_warnings')}
    e['set'] = s.call({'operation': 'set_relief', 'strength': relief})[0]
    e['close'] = s.close()
    e['files'] = files()
    report['steps'].append(e)
    print(json.dumps(e)[:900], flush=True)


def old_step(name):
    before = files()
    s = desk.Session(desk.EXE[name], work / name, tag, run)
    snap = s.snapshot()
    e = {'step': name, 'warnings': snap.get('warnings') or snap.get('edit_warnings'),
         'development_equals_saved_edits': snap['development'] == json.loads(EDITS.read_text(encoding='utf-8'))}
    recipe = snap['development']
    recipe['global']['contrast'] = recipe['global']['contrast'] + 5
    code, reply = s.call({'operation': 'set_develop', 'recipe': recipe})
    e['edit'] = [code, json.dumps(reply)[:200]]
    code, reply = s.call({'operation': 'save_edit_version', 'name': f'{name} version'})
    e['version'] = [code, json.dumps(reply)[:200]]
    time.sleep(3)
    f = s.export(f'export-{name}', 'jpeg', {'color_space': 'srgb', 'hdr': False})
    shutil.move(str(f), work / f'export-{name}.jpg')
    e['close'] = s.close()
    e['files'] = files()
    e['relief_file_unchanged'] = e['files']['relief'] == before['relief']
    report['steps'].append(e)
    print(json.dumps(e)[:900], flush=True)


new_step('n1', 1.0)
for i, old in enumerate(('c14', 'c10', 'c7')):
    old_step(old)
    new_step(f'n{i + 2}', [0.7, 1.25, 1.0][i])
(work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
