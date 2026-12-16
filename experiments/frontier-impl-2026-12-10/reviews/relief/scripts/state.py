"""Review of lane relief, point 7: Relief's own file under damage, change and history, with this branch's desktop.

One scratch copy of a run. For each case the Relief file is set up while no desktop runs, a desktop opens the
photograph, the snapshot is read (relief, relief_held, warnings), one look edit is made (exposure +0.05 through
set_develop), the desktop is shut down, and the files are read back.

  python -I state.py <tag> <work>
"""
import json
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
report = {'exe': desk.sha(desk.EXE['new']), 'cases': []}
n = 0


def files():
    return {'edits_sha': desk.sha(EDITS),
            'relief': RELIEF.read_bytes().decode('latin1') if RELIEF.exists() else None}


def bump(s, by=0.05):
    recipe = s.snapshot()['development']
    recipe['global']['exposure'] = round(recipe['global']['exposure'] + by, 3)
    return s.call({'operation': 'set_develop', 'recipe': recipe})


def case(name, setup, during=None):
    global n
    n += 1
    if setup is None:
        pass
    elif setup == b'<delete>':
        if RELIEF.exists():
            RELIEF.unlink()
    else:
        RELIEF.write_bytes(setup)
    before = files()
    s = desk.Session(desk.EXE['new'], work / f'{n:02d}-{name}', tag, run)
    snap = s.snapshot()
    e = {'case': name, 'before': before, 'opened': {'relief': snap.get('relief'), 'relief_held': snap.get('relief_held'),
                                                     'warnings': snap.get('warnings') or snap.get('edit_warnings')}}
    if during:
        e['during'] = during(s)
    code, reply = bump(s)
    e['edit'] = [code, json.dumps(reply)[:300]]
    time.sleep(3)
    snap = s.snapshot()
    e['after_edit'] = {'relief': snap.get('relief'), 'relief_held': snap.get('relief_held'),
                       'error': snap.get('error') or snap.get('last_error'), 'files_now': files()}
    e['close'] = s.close()
    e['after_close'] = files()
    rec = list((work / f'{n:02d}-{name}' / 'state').rglob('*recover*'))
    e['recovery_files'] = [str(p) for p in rec]
    report['cases'].append(e)
    print(json.dumps(e)[:1500], flush=True)


def set_relief(v):
    return lambda s: [s.call({'operation': 'set_relief', 'strength': v})[0], s.snapshot().get('relief'), files()]


# 1. Set 1.00 in the desktop: the file is written; the edit keeps it.
case('set-1.00', b'<delete>', set_relief(1.0))
# 2. Damaged: empty, truncated, a later format, out of range: held, kept byte for byte, edits still saved.
case('empty', b'')
case('truncated', b'{"format": 1, "rel')
case('format-2', json.dumps({'format': 2, 'relief': 1.0}).encode())
case('out-of-range', json.dumps({'format': 1, 'relief': 2.0}).encode())
# 3. A later build's extra field in format 1: read; is the field kept by this build's save?
case('extra-field', json.dumps({'format': 1, 'relief': 0.8, 'radius_px': 12}).encode())
# 4. Relief 0 in a file.
case('zero', json.dumps({'format': 1, 'relief': 0.0}).encode())


# 5. Changed by another program while the photograph is open, then an edit.
def external(s):
    RELIEF.write_bytes(json.dumps({'format': 1, 'relief': 0.5}).encode())
    return files()


case('changed-while-open', json.dumps({'format': 1, 'relief': 1.0}).encode(), external)


# 6. Removed by another program while open, then an edit.
def removed(s):
    RELIEF.unlink()
    return files()


case('removed-while-open', json.dumps({'format': 1, 'relief': 1.0}).encode(), removed)


# 7. Versions: save one at 1.00, set 0.30, restore it.
def versions(s):
    out = {}
    out['set'] = s.call({'operation': 'set_relief', 'strength': 1.0})[0]
    code, reply = s.call({'operation': 'save_edit_version', 'name': 'relief one'})
    out['save'] = [code, json.dumps(reply)[:300]]
    time.sleep(4)
    hist = s.snapshot().get('photo_history', {})
    vid = (hist.get('versions') or [{}])[0].get('id')
    out['version_id'] = vid
    out['set_0.30'] = s.call({'operation': 'set_relief', 'strength': 0.3})[0]
    code, reply = s.call({'operation': 'restore_edit_version', 'id': vid})
    out['restore'] = [code, json.dumps(reply)[:300]]
    time.sleep(4)
    out['relief_after_restore'] = s.snapshot().get('relief')
    out['state_relief_files'] = [str(p) for p in (s.work / 'state').rglob('*.relief')]
    return out


case('versions', b'<delete>', versions)
(work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
