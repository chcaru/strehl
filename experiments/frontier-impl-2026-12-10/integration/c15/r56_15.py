"""Candidate 15, check 5 (rule 56): rollback and roll forward through candidates 14, 13, 10 and 7.

One scratch copy of the scarab's run (measured ground key, so its dots act) and ONE shared scratch library for
every session: LOCALAPPDATA, catalog (its export history), export presets with a gain-map mark beside it, a
dead-end capture settings file. Relief's file and the dots' file are seeded with a field a later build wrote
("later_field": "kept"): Relief 1.00, two dots.

- n1, candidate 15 (STREHL_GAIN_MAP=on): a contrast edit (both side files must stay byte for byte), a third dot
  cleared (the dots' file rewritten, the later field kept), Relief 0.70 (rewritten, kept), a one-file gain-map
  export and a TIFF export (history).
- each older build: opens, a contrast edit, a version saved, a JPEG export; what it did to every file is recorded.
- after each, candidate 15 opens again: what it reads (Relief, contrast, dots, warnings), a contrast edit (side
  files byte for byte), then a new strength (Relief's later field kept).
Before an older build, a dots' file that lost its later field is given it again (between sessions), so each
build is tried with it. Every process is shut down through the helper and seen gone.

  python -I r56_15.py <work>
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d15  # noqa: E402

work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True)
run = d15.make_run('scarab', work / 'run')
EDITS, RELIEF, DOTS = (run / 'result.strehl-edits.json', run / 'result.strehl-relief.json',
                       run / 'result.strehl-ground-spots.json')
RELIEF.write_text(json.dumps({'format': 1, 'relief': 1.0, 'later_field': 'kept'}, indent=2), encoding='utf-8')
SPOT = {'frame': [9504, 6336], 'origin': [120, 140], 'lit': [[0, 0, 3], [1, 0, 3], [2, 1, 2]]}
SPOT2 = {'frame': [9504, 6336], 'origin': [300, 180], 'lit': [[0, 0, 2], [1, 0, 2]]}
DOTS.write_text(json.dumps({'format': 1, 'ground_spots': [SPOT, SPOT2], 'later_field': 'kept'}, indent=2),
                encoding='utf-8')
DOT_AT = [0.11153198653198652, 0.29908459595959597]   # the lane's round 3 dust dot on the scarab's ground
(work / 'state').mkdir()
(work / 'out').mkdir()
d15.make_catalog('scarab', run, work / 'catalog.json')
WEB = '%032x' % 1
presets = {'version': 1, 'template': '{subject}-{view}-{preset}', 'presets': [
    {'id': WEB, 'name': 'Web', 'enabled': True, 'output': {'kind': 'image', 'settings': {
        'format': 'avif', 'color_space': 'rec2020', 'hdr': True, 'quality': 90, 'speed': 10,
        'resize': {'long_edge': 2546, 'filter': 'mitchell'}}, 'copyright': False, 'description': False}}]}
(work / 'export-presets.json').write_text(json.dumps(presets, indent=1), encoding='utf-8')
(work / 'export-presets.gain-map.json').write_text(json.dumps({'format': 1, 'ids': [WEB]}), encoding='utf-8')
settings = d15.dead_end_settings(work)
report = {'exe': {k: d15.sha(v)[:16] for k, v in d15.EXE.items()}, 'steps': []}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None


def files():
    dots = json.loads(DOTS.read_text(encoding='utf-8')) if DOTS.exists() else None
    rel = json.loads(RELIEF.read_text(encoding='utf-8')) if RELIEF.exists() else None
    out = {'edits': sha(EDITS), 'relief': sha(RELIEF), 'relief_value': rel and rel.get('relief'),
           'relief_later_field': rel and rel.get('later_field'), 'dots': sha(DOTS),
           'dots_count': dots and len(dots['ground_spots']), 'dots_later_field': dots and dots.get('later_field')}
    for n in ('catalog.json', 'catalog.gain-map.json', 'export-presets.json', 'export-presets.gain-map.json'):
        out[n] = sha(work / n)
    for f in sorted(run.iterdir()):
        if f.suffix in ('.avif', '.jpg', '.tiff') and f.name not in ('master.tiff', 'result.tiff'):
            out[f.name] = sha(f)
    return out


def history():
    cat = json.loads((work / 'catalog.json').read_text(encoding='utf-8'))
    return [{'path': Path(e['path']).name, 'exists': Path(e['path']).exists(),
             'gain_map_field': 'gain_map' in e.get('settings', {})} for e in cat.get('photo_exports', [])]


class S:
    def __init__(self, label, exe, extra=None):
        self.label, self.exe, self.extra = label, exe, extra or {}
        self.dir = work / f'session-{label}'
        self.dir.mkdir()
        code, out, err = self.ctl('launch', '--open-run', str(run), '--catalog', str(work / 'catalog.json'),
                                  '--output-dir', str(work / 'out'), '--capture-settings', str(settings),
                                  timeout=180)
        assert code == 0, (code, out[-400:], err[-400:])
        self.pid = json.loads(out)['data']['pid']
        deadline = time.monotonic() + 300
        while not self.snapshot().get('photo_ready'):
            assert time.monotonic() < deadline, 'photograph never ready'
            time.sleep(1.0)

    def ctl(self, *args, timeout=60):
        env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
        env['LOCALAPPDATA'] = str(work / 'state')
        env['XDG_STATE_HOME'] = str(work / 'state')
        env.update(self.extra)
        command = [sys.executable, '-I', str(d15.HELPER), '--exe', str(self.exe), '--session-file',
                   str(self.dir / 'ready.json'), '--timeout', str(min(timeout, 300)), *args]
        done = subprocess.run(command, capture_output=True, text=True, env=env, timeout=timeout + 120)
        return done.returncode, done.stdout, done.stderr

    def snapshot(self):
        code, out, err = self.ctl('snapshot')
        assert code == 0, (code, err[-300:])
        data = json.loads(out)['data']
        self.revision = data['revision']
        return data['result']

    def call(self, command, timeout=120):
        self.snapshot()
        p = self.dir / 'request.json'
        p.write_text(json.dumps({'expected_revision': self.revision, 'command': command}), encoding='utf-8')
        code, out, err = self.ctl('call', '--request', str(p), timeout=timeout)
        try:
            reply = json.loads(out) if out.strip() else {'error': err[-300:]}
        except json.JSONDecodeError:
            reply = {'raw': out[-300:], 'stderr': err[-300:]}
        time.sleep(3)
        return [code, json.dumps(reply)[:240]]

    def export(self, name, **options):
        r = self.call({'operation': 'export', 'file_name': name, **options})
        suffix = {'avif': '.avif', 'tiff': '.tiff', 'jpeg': '.jpg'}[options['format']]
        deadline = time.monotonic() + 900
        while r[0] == 0:
            if (run / (name + suffix)).exists() and \
                    self.snapshot().get('export_capabilities', {}).get('busy') is not True:
                time.sleep(3.0)
                break
            assert time.monotonic() < deadline, 'export never appeared'
            time.sleep(2.0)
        return r

    def contrast(self):
        recipe = self.snapshot()['development']
        recipe['global']['contrast'] = recipe['global']['contrast'] + 5
        return self.call({'operation': 'set_develop', 'recipe': recipe})

    def close(self):
        time.sleep(2.0)
        code, out, err = self.ctl('shutdown', timeout=60)
        for _ in range(120):
            alive = subprocess.run(['tasklist', '/FI', f'PID eq {self.pid}', '/NH'], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                return f'shutdown exit {code}; process {self.pid} gone'
            time.sleep(1.0)
        return f'shutdown exit {code}; process {self.pid} STILL RUNNING'


def seen(snap):
    return {'relief': snap.get('relief'), 'relief_held': snap.get('relief_held'),
            'ground_spots': snap.get('ground_spots'), 'contrast': snap['development']['global']['contrast'],
            'warnings': snap.get('warnings') or snap.get('edit_warnings'), 'error': snap.get('error'),
            'load_error': snap.get('load_error')}


def new_step(name, strength, first=False):
    e = {'step': name, 'build': 'c15', 'files_before': files()}
    s = S(name, d15.EXE['c15'], {'STREHL_GAIN_MAP': 'on'})
    e['opened'] = seen(s.snapshot())
    e['contrast_edit'] = s.contrast()
    f = files()
    e['after_look_edit_side_files_byte_for_byte'] = {
        'relief': f['relief'] == e['files_before']['relief'], 'dots': f['dots'] == e['files_before']['dots']}
    if first:
        e['dot'] = s.call({'operation': 'clear_ground_spot', 'at': DOT_AT, 'reach_px': 12})
        e['after_dot'] = {k: files()[k] for k in ('dots_count', 'dots_later_field', 'relief')}
    e['set_relief'] = s.call({'operation': 'set_relief', 'strength': strength})
    e['after_set'] = {k: files()[k] for k in ('relief_value', 'relief_later_field', 'dots_later_field')}
    if first:
        e['export_gain_map'] = s.export('n1-both', format='avif', hdr=True, gain_map=True, quality=90, speed=10)
        e['export_tiff'] = s.export('n1-tiff', format='tiff', color_space='srgb', hdr=False)
    e['close'] = s.close()
    e['files'] = files()
    e['history'] = history()
    report['steps'].append(e)
    print(json.dumps(e)[:2500], flush=True)


def old_step(name):
    if DOTS.exists():
        dots = json.loads(DOTS.read_text(encoding='utf-8'))
        if 'later_field' not in dots:
            dots['later_field'] = 'kept'
            DOTS.write_text(json.dumps(dots, indent=2), encoding='utf-8')
            report['steps'].append({'step': f'dots later field given again before {name}'})
    before = files()
    e = {'step': name, 'build': name, 'files_before': before}
    s = S(name, d15.EXE[name])
    e['opened'] = seen(s.snapshot())
    e['contrast_edit'] = s.contrast()
    e['version'] = s.call({'operation': 'save_edit_version', 'name': f'{name} version'})
    e['export'] = s.export(f'export-{name}', format='jpeg', color_space='srgb', hdr=False)
    e['close'] = s.close()
    after = files()
    e['files'] = after
    e['unchanged'] = {k: before[k] == after.get(k) for k in before
                      if k not in ('edits', 'catalog.json', 'dots_count', 'dots_later_field', 'relief_value',
                                   'relief_later_field')}
    e['history'] = history()
    report['steps'].append(e)
    print(json.dumps(e)[:2500], flush=True)


try:
    new_step('n1', 0.7, first=True)
    for i, old in enumerate(('c14', 'c13', 'c10', 'c7')):
        old_step(old)
        new_step(f'n{i + 2}', [1.25, 1.0, 0.85, 1.1][i])
finally:
    (work / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print('done')
