"""Slices 3 to 5 in a running desktop of this lane's own build, on a made photograph.

python exercise.py <strehl-ui.exe> <strehl-history.exe> <fresh folder>

Everything lies in the fresh folder: settings, library, catalog, state. Nothing of the owner's is read.
"""
import atexit, hashlib, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, tifffile

WT = Path(__file__).resolve().parents[3]
EXE, HISTORY, OUT = (Path(a).resolve() for a in sys.argv[1:4])
CTL = WT / 'scripts/strehl-control.py'
OUT.mkdir(parents=True)


def photograph(run):
    """A made picture: a dark ground, a round body with a grain, six legs."""
    h, w = 800, 1200
    y, x = np.mgrid[:h, :w].astype('f4')
    r = np.hypot((x - 600) / 330, (y - 400) / 210)
    light = np.clip(1 - r * r, 0, 1) ** .5 * (.75 + .25 * np.sin(x / 9) * np.sin(y / 7))
    legs = sum(np.exp(-((y - 400 - s * (x - c) * .9) / 6) ** 2) * (np.abs(y - 400) < 350) * (s * (y - 400) * np.sign(x - c) > 0)
               for c in (400, 600, 800) for s in (-1, 1)) * .25
    v = np.maximum(light, np.clip(legs, 0, .3) * (r > .95))
    rgb = np.stack([v * 26000, v * 38000, v * 21000], -1) + 350
    run.mkdir()
    tifffile.imwrite(run / 'result.tiff', rgb.clip(0, 65535).astype('u2'), photometric='rgb')
    (run / 'render.log').write_text('wrote           : result.partial.tiff (1200 x 800, 16-bit RGB, Malvar-He-Cutler demosaic)\n')


def env(on):
    e = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    e |= {'LOCALAPPDATA': str(OUT / 'local'), 'APPDATA': str(OUT / 'roaming'), 'STREHL_CACHE_DIR': str(OUT / 'cache'),
          'TEMP': str(OUT / 'tmp'), 'TMP': str(OUT / 'tmp')}
    if on:
        e['STREHL_EDIT_HISTORY'] = 'on'
    return e


for d in ('local', 'roaming', 'cache', 'tmp', 'source', 'library'):
    (OUT / d).mkdir()
photograph(OUT / 'run')
(OUT / 'source' / 'made-1.ARW').write_bytes(b'II*\0' + bytes(4096))   # a name only: nothing decodes it
RUN = OUT / 'run'
EDITS, LINES = RUN / 'result.strehl-edits.json', RUN / 'result.strehl-history.jsonl'
(OUT / 'capture.json').write_text('{}')
(OUT / 'projects.json').write_text(json.dumps({'layout': {}, 'nodes': [], 'selected': None, 'next_node_id': 1, 'runs': [{
    'directory': str(RUN), 'source': str(OUT / 'source'), 'output': str(RUN / 'result.tiff'), 'log': str(RUN / 'render.log'),
    'label': 'A made picture', 'created': 1, 'status': 'Saved', 'frames': 1, 'settings': {}, 'exposure': None,
    'gate': None, 'workers': 1}]}))


class Desk:
    """One headless desktop, driven through strehl-control.py only."""
    n = 0

    def __init__(self, on):
        Desk.n += 1
        self.pointer, self.env = OUT / f'session-{Desk.n}.json', env(on)
        atexit.register(lambda: self.pointer.exists() and self.stop())       # also after a failure
        self.ctl('launch', '--open-run', RUN, '--catalog', OUT / 'projects.json', '--capture-settings', OUT / 'capture.json',
                 '--output-dir', OUT / 'library')
        end = time.time() + 60
        while True:
            s = self.snap()
            if s['photo_ready'] or time.time() > end:
                break
            time.sleep(.3)
        time.sleep(1.5)

    def ctl(self, *a, ok=True):
        r = subprocess.run([sys.executable, '-I', str(CTL), '--exe', str(EXE), '--session-file', str(self.pointer), *map(str, a)],
                           capture_output=True, text=True, env=self.env, encoding='utf-8')
        try:
            got = json.loads(r.stdout)
        except ValueError:
            raise SystemExit(f'{a}: {r.returncode} {r.stdout} {r.stderr}')
        if ok and r.returncode:
            raise SystemExit(f'{a}: {got}')
        return got

    def snap(self):
        got = self.ctl('snapshot')['data']
        return got['result'] | {'revision': got['revision']}

    def do(self, operation, author=None, why=None, **fields):
        ask = {'expected_revision': self.snap()['revision'], 'command': {'operation': operation} | fields}
        ask |= {k: v for k, v in (('author', author), ('why', why)) if v}
        path = OUT / 'request.json'
        path.write_text(json.dumps(ask), encoding='utf-8')
        return self.ctl('call', '--request', path, ok=False)

    def stop(self):
        self.ctl('shutdown', ok=False)
        end = time.time() + 40
        while self.pointer.exists() and time.time() < end:
            time.sleep(.2)


def bench(call, person=False, **more):
    got = json.loads(subprocess.run([str(HISTORY), *(['--person'] if person else [])], text=True, capture_output=True,
                                    encoding='utf-8', input=json.dumps({'call': call, 'edits': str(EDITS)} | more)).stdout)
    assert 'refused' not in got, got
    return got


def bench_step(person=False, name='', why='', by='bench agent', **sliders):
    now = bench('begin', person)
    now['settings']['global'] |= sliders
    end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
    return bench('step', person, settings=now['settings'], name=name, why=why, **({} if person else {'by': {'kind': 'agent', 'name': by}}), **end)


def say(what, value):
    print(f'{what}: {value}', flush=True)


def shot(name, on, route='develop', script=None):
    command = [sys.executable, '-I', str(CTL), '--exe', str(EXE), 'screenshot', '--open-run', str(RUN), '--catalog',
               str(OUT / 'projects.json'), '--capture-settings', str(OUT / 'capture.json'), '--output-dir', str(OUT / 'library'), '--route', route, '--size', '1440x940',
               '--png', str(OUT / f'{name}.png')]
    if script:
        (OUT / f'{name}.script.json').write_text(json.dumps(script))
        command += ['--input-script', str(OUT / f'{name}.script.json'), '--frame-trace', str(OUT / f'{name}.trace.json')]
    r = subprocess.run(command, capture_output=True, text=True, env=env(on))
    say(f'screenshot {name}', r.returncode)
    if r.returncode:
        print(r.stdout, r.stderr)


def files():
    return sorted(p.name for p in RUN.iterdir() if p.name.startswith('result.strehl'))


# 1. The setting off: today's desktop.
d = Desk(False)
r = d.do('set_adjustments', adjustments={'exposure': 0.3})
say('off, a command without an author', r.get('error') or 'done')
say('off, undo', d.do('undo').get('error') or d.snap()['development']['global']['exposure'])
d.do('set_adjustments', adjustments={'exposure': 0.3})
say('off, the snapshot has a history', 'history' in d.snap())
d.stop()
say('off, files', files())
off = EDITS.read_bytes() if EDITS.exists() else b''

# 2. The setting on: a command is signed.
for p in RUN.glob('result.strehl*'):
    p.unlink()
d = Desk(True)
say('on, a command without an author', d.do('set_adjustments', adjustments={'exposure': 0.3})['error'])
say('nothing was done', d.snap()['development']['global']['exposure'])
say('on, signed', d.do('set_adjustments', author='night agent', why='the legs were lost', adjustments={'exposure': 0.3}).get('error') or 'done')
time.sleep(2)
say('on, files', files())
say('the settings file is the same as with the setting off, to the byte', EDITS.read_bytes() == off)

# 3. The person's steps come from the bench with --person here; the desktop shows them within two seconds.
bench_step(True, contrast=12.0)
for i in range(70):
    bench_step(tint=(i % 9) + 1.0, name='try the tint' if i == 69 else '', why='the green was cold' if i == 69 else '')
time.sleep(3)
g = d.snap()['development']['global']
say('70 agent steps shown in the running desktop', (g['contrast'], g['tint']))
say('an agent undoes its own', d.do('undo', author='night agent').get('error') or d.snap()['development']['global'])
say('and then has none', d.do('undo', author='night agent').get('error'))
steps = d.snap()['history']['steps']
say('steps', len(steps))
seventh = steps[6]['n']
say('switch the seventh off', d.do('switch_step', author='night agent', step=seventh, on=False).get('error') or 'done')
say('it is', [s for s in d.snap()['history']['steps'] if s['n'] == seventh])
d.stop()
say('the bench reads what the desktop wrote', (bench('settings')['last'], bench('settings')['noticed']))
say('settings file equals what the lines give', json.loads(EDITS.read_text())['global'] == bench('settings')['settings']['global'])

# 4. A key pressed in a running desktop: the person's Ctrl+Z takes the contrast, not one of seventy.
keys = {'schema': 1, 'settle_ms': 1500, 'phases': [{'name': 'undo', 'kind': 'undo', 'steps': 2, 'interval_ms': 900}]}
before = bench('settings')['settings']['global']
shot('undo-by-key', True, script=keys)
after = bench('settings')['settings']['global']
say('Ctrl+Z: contrast, tint before and after', ((before['contrast'], before['tint']), (after['contrast'], after['tint'])))

# 5. Merged again in its place (part g). No merge is run: a brighter picture is put there, first without a record.
master = RUN / 'result.tiff'
picture = tifffile.imread(master)
master.rename(RUN / 'the-first.tiff')
tifffile.imwrite(master, (picture * .4).astype('u2'), photometric='rgb')
shot('merged-again-notice', True)
d = Desk(True)


def export(name):
    for _ in range(5):          # the window may open the photograph again in between: look afresh, ask again
        got = d.do('export', author='night agent', file_name=name, format='png')
        if 'Workspace changed' not in (got.get('error') or ''):
            break
    if got.get('error'):
        return got['error']
    end = time.time() + 60
    while not list(RUN.glob(f'{name}*')) and time.time() < end:
        time.sleep(.3)
    time.sleep(1)
    import PIL.Image
    file = next(RUN.glob(f'{name}*'))
    light = float(np.asarray(PIL.Image.open(file).convert('RGB')).max())
    file.unlink()
    return light


say('another picture lies there, an export', export('refused'))
recipe = 'made = true\n'
(RUN / 'result.tiff.recipe.toml').write_bytes(recipe.encode())
sha = [hashlib.sha256(b).hexdigest() for b in (master.read_bytes(), recipe.encode())]
(RUN / 'result.tiff.made.toml').write_text(f'picture_sha256 = "{sha[0]}"\nrecipe_sha256 = "{sha[1]}"\n', encoding='utf-8')
merge = bench('merged again', by={'kind': 'agent', 'name': 'bench agent'})['done']['lines'][0]
time.sleep(4)
h = d.snap()['history']
say('the bench says it is the same one; the open window has', (len(h['steps']), h['steps'][-1]['says'], h['of_the_picture']))
say('an export, its brightest', export('new'))
say('taken back by an agent', d.do('switch_step', author='bench agent', step=merge, on=False).get('error') or 'done')
say('an export at once, its brightest', export('old'))
say('of the picture', d.snap()['history']['of_the_picture'])
d.stop()
shot('merged-again-taken-back', True)
(RUN / 'the-first.tiff').unlink()
d = Desk(True)
say('the old master gone', d.snap()['history']['of_the_picture'])
say('an export', export('gone'))
d.stop()

# 6. A layer (part c), laid by an agent through the bench's own call, on a photograph of its own.
os.environ.update(BENCH_HISTORY=str(HISTORY), STREHL_EDIT_HISTORY='on')
sys.path.insert(0, str(WT / 'scripts'))
from bench import history as bh                                                             # noqa: E402

for p in RUN.glob('result*'):
    p.unlink() if p.is_file() else __import__('shutil').rmtree(p)
(RUN / 'master.tiff').unlink(missing_ok=True)
tifffile.imwrite(master, picture, photometric='rgb')


class Photograph(bh.Kept):
    settings_file, folder, author, size, turn = EDITS, RUN, 'agent c', (1200, 800), 0


d = Desk(True)
S = Photograph()
y, x = np.mgrid[:300, :300].astype('f4')
disc = np.clip(140 - np.hypot(x - 150, y - 150), 0, 1)
gold = np.zeros((300, 300, 3), 'f4') + (.95, .7, .1)
plain = export('plain')


def middle():
    """The colour in the middle of the picture as an export of the open window has it, and what the file says."""
    got = d.do('export', author='night agent', file_name='c', format='png')
    if got.get('error'):
        return got['error']
    end = time.time() + 60
    while not list(RUN.glob('c*.png')) and time.time() < end:
        time.sleep(.3)
    time.sleep(1)
    import PIL.Image
    file = next(RUN.glob('c*.png'), None)
    if file is None:
        return 'no file came'
    beside = file.with_name(file.name + '.made.toml')
    said = b'Marked by Strehl: drawn' in file.read_bytes(), 'layers = ["drawn"]' in (beside.read_text() if beside.exists() else '')
    colour = PIL.Image.open(file).convert('RGB').getpixel((600, 400))
    file.unlink(), beside.unlink(missing_ok=True)
    return colour, said


def look(name):
    d.stop()
    shot(name, True)
    return Desk(True)


say('before the layer, the middle and the marks', middle())
say('may a layer be laid here', (d.snap()['history'].get('layers_allowed'), list(RUN.glob('strehl-keeps*'))))
try:
    bh.layer(S, gold, at=(450, 250), after='curve', inside=disc, marks=['drawn'])
except bh.Refused as why:
    say('without the word of a person', str(why)[:90])
# What the person's click leaves (Develop, Versions, Allow layers); here this script is the person of a made photograph.
(RUN / 'strehl-keeps.json').write_text('{"format": 2, "settings_number": 3, "said_by": "a person"}', 'utf-8')
done = bh.layer(S, gold, at=(450, 250), after='curve', inside=disc, marks=['drawn'], name='a gold spot', why='to be seen')
time.sleep(3)
h = d.snap()['history']
say('the open window has it by itself', (h['steps'][-1]['says'], h['steps'][-1]['by'], h['of_the_layers']))
say('the settings number', d.snap()['development']['version'])
say('with it, the middle and the marks', middle())
d = look('layer-on')
n = done.lines[0]
say('off', d.do('switch_step', author='agent c', step=n, on=False).get('error') or 'done')
time.sleep(1)
say('off, the middle and the marks', middle())
say('on', d.do('switch_step', author='agent c', step=n, on=True).get('error') or 'done')
time.sleep(1)
say('on, the middle and the marks', middle())
kept = next((RUN / 'result.strehl-history').iterdir())
kept.rename(RUN / 'aside')
d = look('layer-gone')
say('its pixels gone', d.snap()['history']['of_the_layers'])
say('an export', middle())
(RUN / 'aside').rename(kept)
d.stop()
d = Desk(True)
say('taken back from outside', bh.undo(S, step=n))
time.sleep(3)
say('the open window', (d.snap()['development'].get('layers'), middle()))
d.stop()
