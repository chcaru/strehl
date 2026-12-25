"""What a Strehl that keeps no history does with a photograph that has one: check 12 of the record, with real builds.

    python -B round-trip.py <scratch folder> <a desktop without a history> <a strehl without one> <strehl-history>

The photograph is made. The desktop runs without a window, driven by scripts/strehl-control.py, and everything it
could read or write of its own (settings, library, caches) lies in the scratch folder."""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

import numpy as np
import tifffile

ROOT = pathlib.Path(__file__).resolve().parents[3]
ROOM, DESKTOP, STREHL, HISTORY = (pathlib.Path(a).resolve() for a in sys.argv[1:5])
HOME = ROOM / 'home'


def environment():
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    HOME.mkdir(parents=True, exist_ok=True)
    return e | {k: str(HOME) for k in ('LOCALAPPDATA', 'APPDATA', 'USERPROFILE', 'HOME', 'TEMP', 'TMP', 'STREHL_CACHE_DIR')}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def made(folder):
    folder.mkdir(parents=True)
    source = (ROOT / 'crates/strehl-edit/src/image.rs').read_text('utf-8')
    says = source.split('LINEAR_MASTER_DESCRIPTION: &str = "')[1].split('"')[0]
    y, x = np.mgrid[0:600, 0:900].astype(np.float32)
    body = np.clip(1 - np.hypot((x - 450) / 300, (y - 300) / 190), 0, 1) ** .5 * (.75 + .25 * np.sin(x / 5) * np.sin(y / 7))
    light = np.stack([.55 * body, .32 * body, .10 * body], 2) + .004
    placed = json.dumps({'black': 0.0, 'white': 1.0, 'contrast': 0.0, 'exposure_gain': 1.0})
    tifffile.imwrite(folder / 'master.tiff', light.astype('<f4'), photometric='rgb', metadata=None,
                     description=f'{says}\nDisplayBaseline: {placed}')
    return folder / 'master.tiff'


def history(edits, call, person=False, **ask):
    run = subprocess.run([HISTORY, *(['--person'] if person else [])], text=True, encoding='utf-8', capture_output=True,
                         input=json.dumps({'call': call, 'edits': str(edits)} | ask))
    return json.loads(run.stdout)


class Desktop:
    """The desktop without a window, open on one photograph."""

    def __init__(self, master, tag):
        self.session, self.revision = ROOM / f'{tag}.json', 0
        catalog = ROOM / f'{tag}-catalog'
        catalog.mkdir()
        out = ROOM / f'{tag}-out'
        out.mkdir()
        self.log = open(ROOM / f'{tag}.log', 'wb')
        self.run = subprocess.Popen(
            [DESKTOP, '--headless', '--agent-session-out', self.session, '--catalog', catalog / 'projects.json', '--preview',
             master, '--edit', '--output-dir', out], env=environment(), stdin=subprocess.DEVNULL, stdout=self.log,
            stderr=self.log, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        for _ in range(300):
            if self.session.exists() or self.run.poll() is not None:
                break
            time.sleep(.1)
        self.state = self.settled()

    def ask(self, *what, text=None):
        run = subprocess.run([sys.executable, '-B', ROOT / 'scripts/strehl-control.py', '--exe', DESKTOP, '--session-file',
                              self.session, *what], env=environment(), capture_output=True, text=True, encoding='utf-8', input=text)
        try:
            return json.loads(run.stdout.splitlines()[-1])
        except (ValueError, IndexError):
            return {'error': (run.stdout + run.stderr)[-400:]}

    def settled(self):
        for _ in range(240):
            got = self.ask('snapshot')
            now = (got.get('data') or {}).get('result') or {}
            if now.get('photo_ready') and not any(now['busy'].values()):
                self.revision = got['data']['revision']
                return now
            time.sleep(.5)
        raise RuntimeError(f'the photograph did not open: {json.dumps(got)[:600]}')

    def do(self, **command):
        for _ in range(40):
            self.settled()
            got = self.ask('call', '--request', '-', text=json.dumps({'expected_revision': self.revision, 'command': command}))
            if not got.get('error') or 'Wait' not in got['error']:
                break
            time.sleep(.5)
        self.state = self.settled()
        return got.get('error') or 'done'

    def close(self):
        for _ in range(60):                              # refused while it still saves
            refused = self.ask('shutdown').get('error')
            if not refused:
                break
            time.sleep(1)
        print('   closes:', refused or 'done', '| exit', self.run.wait(60))
        self.log.close()


def words(state):
    return {k: state.get(k) for k in ('error', 'status', 'warning', 'warnings') if state.get(k)}


def sliders(**some):
    return {'exposure': 0.0, 'contrast': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0, 'blacks': 0.0,
            'vibrance': 0.0, 'saturation': 0.0, 'temperature': 0.0, 'tint': 0.0} | some


def beside(master):
    return [p.name for p in sorted(master.parent.iterdir())]


print('desktop', sha(DESKTOP), '| strehl', sha(STREHL), '| strehl-history', sha(HISTORY))
print('\nA. A photograph with a history, opened and changed by the desktop')
master = made(ROOM / 'a')
edits = master.with_name('master.strehl-edits.json')
one = Desktop(master, 'a1')
print('   the person sets exposure 0.5:', one.do(operation='set_adjustments', adjustments=sliders(exposure=0.5)))
one.close()
look = history(edits, 'begin')
now = look['settings']
now['global']['shadows'] = 20.0
done = history(edits, 'step', by={'kind': 'agent', 'name': 'agent one'}, settings=now, name='pits', seen=look['last'],
               seen_check=look['check'])
print('   an agent makes step', done['done']['lines'], '| beside it now:', beside(master))
file = master.with_name('master.strehl-history.jsonl')
before = sha(file)
two = Desktop(master, 'a2')
print('   the desktop opens it. It says:', words(two.state))
print('   contrast 10:', two.do(operation='set_adjustments', adjustments=sliders(exposure=0.5, contrast=10.0)))
two.close()
print('   the history is', 'BYTE FOR BYTE THE SAME' if sha(file) == before else 'CHANGED', '| beside it:', beside(master))
found = history(edits, 'begin')
got = found['settings']['global']
print('   the history finds step', found['found'], '| exposure', got['exposure'], 'contrast', got['contrast'], 'shadows', got['shadows'])
report = history(edits, 'report')
print('  ', *(f'{r["n"]} {r["by"]["kind"]}: {r["says"]};' for r in report['lines']))

print('\nB. The same photograph through the command line, with the history beside it and without')
settings = json.loads(edits.read_text('utf-8'))
for n, there in enumerate((True, False)):
    if not there:
        file.rename(file.with_suffix('.away'))
    out = ROOM / f'b{n}.tiff'
    run = subprocess.run([STREHL, 'develop', master, '--recipe', edits, '--out', out], env=environment(), capture_output=True,
                         text=True, encoding='utf-8')
    print(f'   history {"beside it" if there else "away     "}: exit {run.returncode}, picture',
          sha(out) if out.exists() else 'none', '|', run.stderr.strip()[-200:])
file.with_suffix('.away').rename(file)

print('\nC. Settings of a later number, as part c of the plan will write them')
master = made(ROOM / 'c')
edits = master.with_name('master.strehl-edits.json')
edits.write_text(json.dumps(settings | {'version': 2}), 'utf-8')
before = sha(edits)
run = subprocess.run([STREHL, 'develop', master, '--recipe', edits, '--out', ROOM / 'c.tiff'], env=environment(),
                     capture_output=True, text=True, encoding='utf-8')
print(f'   the command line: exit {run.returncode}, picture', (ROOM / 'c.tiff').exists(), '|', run.stderr.strip()[-200:])
three = Desktop(master, 'c1')
print('   the desktop opens it. It says:', words(three.state))
print('   export:', three.do(operation='export', file_name='one', format='png', color_space='srgb', hdr=False))
for _ in range(60):
    files = [p.name for d in (ROOM / 'c', ROOM / 'c1-out') for p in d.glob('*.png')]
    if files:
        break
    time.sleep(.5)
print('   a picture was exported:', files or 'no')
print('   contrast 10:', three.do(operation='set_adjustments', adjustments=sliders(contrast=10.0)))
three.close()
print('   the settings of number 2 are', 'still there' if sha(edits) == before else
      f'WRITTEN OVER, now number {json.loads(edits.read_text("utf-8"))["version"]}')
asked = history(edits, 'begin')
print('   strehl-history, had they still been there:', end=' ')
edits.write_text(json.dumps(settings | {'version': 2}), 'utf-8')
print(history(edits, 'begin').get('refused'), '| settings untouched:', sha(edits) == before)
