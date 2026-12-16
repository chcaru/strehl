"""Lane relief, rule 56: a photograph with Relief set, opened, exported, edited and saved by older candidates, then
opened again by this build. Chain: new, c7, new, c10, new, c14, new, on one scratch copy of the run.

usage: python -I rollback.py NEW_EXE WORK TAG OLD_NAME=OLD_EXE ...
Writes WORK/report.json and keeps the exports and the edits/Relief files of every step in WORK.
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rdesk  # noqa: E402

new = Path(sys.argv[1]).resolve()
work = Path(sys.argv[2]).resolve()
tag = sys.argv[3]
olds = [a.split('=', 1) for a in sys.argv[4:]]
work.mkdir(parents=True)
run = rdesk.make_run(tag, work / 'run')
EDITS = run / 'result.strehl-edits.json'
RELIEF = run / 'result.strehl-relief.json'
report = {'new_exe_sha256': rdesk.sha(new), 'steps': []}


def keep(step):
    shutil.copyfile(EDITS, work / f'edits-{step}.json')
    if RELIEF.exists():
        shutil.copyfile(RELIEF, work / f'relief-{step}.json')
    return {'edits_sha': rdesk.sha(EDITS), 'relief_sha': rdesk.sha(RELIEF),
            'relief_file': RELIEF.read_text(encoding='utf-8') if RELIEF.exists() else None}


def new_step(name, first=False):
    s = rdesk.Session(new, work / name, tag, run)
    snap = s.snapshot()
    entry = {'step': name, 'build': 'new', 'relief_found': snap.get('relief'), 'relief_held': snap.get('relief_held'),
             'exposure_found': snap['development']['global']['exposure'], 'warnings': snap.get('warnings')}
    if first:
        code, reply = s.call({'operation': 'set_relief', 'strength': 1.0})
        entry['set_relief'] = [code, json.dumps(reply)[:200]]
        recipe = s.snapshot()['development']
        recipe['global']['exposure'] = round(recipe['global']['exposure'] + 0.1, 2)
        code, reply = s.call({'operation': 'set_develop', 'recipe': recipe})
        entry['edit'] = [code, json.dumps(reply)[:200]]
        entry['relief_after'] = s.snapshot().get('relief')
    exported = s.export(f'export-{name}')
    shutil.move(str(exported), work / f'export-{name}.tiff')
    entry['close'] = s.close()
    entry.update(keep(name))
    report['steps'].append(entry)
    print(json.dumps(entry)[:700], flush=True)


def old_step(name, exe):
    before = rdesk.sha(RELIEF)
    s = rdesk.Session(exe, work / name, tag, run)
    snap = s.snapshot()
    saved = json.loads(EDITS.read_text(encoding='utf-8'))
    entry = {'step': name, 'build': name, 'exe_sha256': rdesk.sha(exe),
             'development_equals_saved_edits': snap['development'] == saved,
             'warnings': snap.get('warnings') or snap.get('edit_warnings')}
    exported = s.export(f'export-{name}')
    shutil.move(str(exported), work / f'export-{name}.tiff')
    recipe = snap['development']
    recipe['global']['exposure'] = round(recipe['global']['exposure'] + 0.25, 2)
    code, reply = s.call({'operation': 'set_develop', 'recipe': recipe})
    entry['edit'] = [code, json.dumps(reply)[:200]]
    entry['close'] = s.close()
    entry.update(keep(name))
    entry['relief_file_unchanged'] = entry['relief_sha'] == before
    report['steps'].append(entry)
    print(json.dumps(entry)[:700], flush=True)


new_step('n1', first=True)
for i, (name, exe) in enumerate(olds):
    old_step(name, Path(exe).resolve())
    new_step(f'n{i + 2}')
(work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
