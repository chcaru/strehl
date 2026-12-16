"""Candidate 15, check 6: a refused save writes nothing, and the stated remedy saves.

The packaged candidate 15 on scratch copies of the scarab's run (measured ground key: its dots act) and the
weevil's, in one scratch catalog. The scarab opens with Relief 1.00 and one dot, both files written here.
Two cases, each in its own desktop session on a fresh copy of the scarab's three files:
- dots: another program changes the dots' file while the photograph is open; then an exposure edit;
- relief: another program changes Relief's file (1.00 -> 0.50); then an exposure edit.
After the refused edit: the words shown, the three files byte for byte as before, the recovery records. Then the
remedy the Relief words state ("Open another photograph and then this one again"): the weevil is opened, then the
scarab again; the files and what the editor reads are recorded, then one more exposure edit.

  python -I refuse15.py <work>
"""
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d15  # noqa: E402

EXE = d15.EXE['c15']
work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True)
runs = {t: d15.make_run(t, work / f'run-{t}') for t in ('scarab', 'weevil')}
run = runs['scarab']
EDITS, RELIEF, DOTS = (run / 'result.strehl-edits.json', run / 'result.strehl-relief.json',
                       run / 'result.strehl-ground-spots.json')
pristine = work / 'pristine-edits.json'
shutil.copyfile(EDITS, pristine)
SPOT = {'frame': [9504, 6336], 'origin': [120, 120], 'lit': [[0, 0, 2], [1, 0, 2]]}
SPOT2 = {'frame': [9504, 6336], 'origin': [300, 300], 'lit': [[0, 0, 3]]}
report = []


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None


def files():
    return {'edits': sha(EDITS), 'relief': RELIEF.read_text() if RELIEF.exists() else None,
            'dots': sha(DOTS), 'dots_count': len(json.loads(DOTS.read_text())['ground_spots']) if DOTS.exists() else None,
            'exposure_saved': json.loads(EDITS.read_text(encoding='utf-8'))['global']['exposure']}


class Desk:
    def __init__(self, dw):
        self.dw = dw
        (dw / 'state').mkdir(parents=True)
        (dw / 'out').mkdir()
        self.stack_of = d15.make_catalog_many(runs, dw / 'catalog.json')
        code, out, err = d15.ctl(EXE, dw, 'launch', '--open-run', str(run), '--catalog', str(dw / 'catalog.json'),
                                 '--output-dir', str(dw / 'out'), '--capture-settings',
                                 str(d15.dead_end_settings(dw)), timeout=120)
        assert code == 0, (code, out, err)
        self.pid = json.loads(out)['data']['pid']
        self.ready()

    def snapshot(self):
        code, out, err = d15.ctl(EXE, self.dw, 'snapshot')
        assert code == 0, (code, err)
        data = json.loads(out)['data']
        self.revision = data['revision']
        return data['result']

    def ready(self, limit=300):
        deadline = time.monotonic() + limit
        while not self.snapshot().get('photo_ready'):
            assert time.monotonic() < deadline, 'photograph never ready'
            time.sleep(1.0)
        time.sleep(2.0)

    def call(self, command):
        self.snapshot()
        p = self.dw / 'request.json'
        p.write_text(json.dumps({'expected_revision': self.revision, 'command': command}), encoding='utf-8')
        code, out, err = d15.ctl(EXE, self.dw, 'call', '--request', str(p), timeout=120)
        time.sleep(4)
        return [code, (out or err)[-300:]]

    def bump(self):
        recipe = self.snapshot()['development']
        recipe['global']['exposure'] = round(recipe['global']['exposure'] + 0.05, 3)
        return self.call({'operation': 'set_develop', 'recipe': recipe})

    def words(self):
        s = self.snapshot()
        return {'error': s.get('error'), 'status': s.get('status'), 'relief': s.get('relief'),
                'relief_held': s.get('relief_held'), 'ground_spots': s.get('ground_spots'),
                'exposure': s['development']['global']['exposure'],
                'notices': [n.get('text') or n.get('message') or n for n in (s.get('notices') or [])][:4]}

    def close(self):
        time.sleep(2.0)
        code, out, err = d15.ctl(EXE, self.dw, 'shutdown', timeout=60)
        for _ in range(120):
            alive = subprocess.run(['tasklist', '/FI', f'PID eq {self.pid}', '/NH'], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                return f'shutdown exit {code}; process {self.pid} gone'
            time.sleep(1.0)
        return f'shutdown exit {code}; process {self.pid} STILL RUNNING'


def case(name, change):
    shutil.copyfile(pristine, EDITS)
    RELIEF.write_text(json.dumps({'format': 1, 'relief': 1.0}), encoding='utf-8')
    DOTS.write_text(json.dumps({'format': 1, 'ground_spots': [SPOT]}), encoding='utf-8')
    d = Desk(work / f'desk-{name}')
    e = {'case': name, 'opened': d.words(), 'files_opened': files()}
    e['first_edit'] = d.bump()
    e['files_after_first_edit'] = files()
    e['change_elsewhere'] = change()
    before = files()
    e['files_before_refused_edit'] = before
    e['refused_edit'] = d.bump()
    e['words_after_refused_edit'] = d.words()
    after = files()
    e['files_after_refused_edit'] = after
    e['byte_for_byte'] = {k: before[k] == after[k] for k in ('edits', 'relief', 'dots')}
    e['recovery'] = sorted(str(p.relative_to(d.dw)) for p in d.dw.rglob('*') if 'recover' in str(p).lower())
    e['remedy_open_weevil'] = d.call({'operation': 'select_run', 'stack_id': d.stack_of['weevil'], 'run_index': 0})
    d.ready()
    e['remedy_open_scarab'] = d.call({'operation': 'select_run', 'stack_id': d.stack_of['scarab'], 'run_index': 0})
    d.ready()
    e['words_after_remedy'] = d.words()
    e['files_after_remedy'] = files()
    e['edit_after_remedy'] = d.bump()
    e['words_after_edit'] = d.words()
    e['files_after_edit'] = files()
    e['close'] = d.close()
    e['files_after_close'] = files()
    report.append(e)
    print(json.dumps(e, indent=1), flush=True)


def ext_dots():
    DOTS.write_text(json.dumps({'format': 1, 'ground_spots': [SPOT, SPOT2]}), encoding='utf-8')
    return 'dots file changed elsewhere (two dots)'


def ext_relief():
    RELIEF.write_text(json.dumps({'format': 1, 'relief': 0.5}), encoding='utf-8')
    return 'relief file changed elsewhere (0.50)'


try:
    case('dots', ext_dots)
    case('relief', ext_relief)
finally:
    (work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
