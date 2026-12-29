"""The trial of the history on a COPY of a real photograph: seventy steps, a restart, every export.

  python trial.py --exe strehl-ui.exe --history strehl-history.exe --out FRESH --photo A/RUN/result.tiff [--dry] [--measure]
  python trial.py --exe strehl-ui.exe --history strehl-history.exe --out FRESH --made [900x600]
  add --layer to the first: a layer is laid on the copy before anything else, and goes through all of it

--photo is only read: it and the files that belong to it are copied into FRESH first, and at the end the script
shows that nothing of it changed. --dry says what would be done and what stands in the way; it writes nothing,
makes no folder and starts nothing. --made draws a small picture in the place of a real one, to try the script itself;
it always carries a layer. A photograph that has layers already carries those.
Everything lies in FRESH: settings, library, catalog, state. Nothing of the PC's owner is read, and no camera host,
no lamp and no heating is known to the desktop that is started here. It renders on the card: take a turn first.

What it does, each line with "ok" or "WRONG":
  0  where a layer is carried: it is laid by the bench
  1  a person's step first, then seventy of two agents, by the model and through the open window in turns:
     sliders, covers, regions, dust, Relief with a place that the person holds; what stands is worked out here
     beside it, and compared
  2  the person's undo takes the person's own step from under the seventy, and it comes back
  3  the desktop is closed and opened: the same steps, the same settings
  4  every export: AVIF in SDR, in HDR and both in one, TIFF, PNG, JPEG, and the ticked presets; then the same with
     the setting off, from a second copy that has the settings and no history: the pictures are the same. A layer
     that is carried is in every export, and nowhere but where it lies. With the setting off those exports are refused
     and nothing is written over; the comparison is made with the layer switched off, and it comes back afterwards
  5  Relief is on, and one covered crumb moves only what lies round it
  6  a layer, in the export and off again
  7  a line of the history is spoilt: the second copy puts it back; spoilt in both and shut out by the person, the
     picture is as before
  8  the end of the history's file is lost: it is said, nothing is gone, and the next step puts it back
Exit 0: all ok. 1: something is wrong. 2: it could not run.
--measure prints seconds and the desktop's largest memory as well. They mean something on a quiet PC only.
"""
import argparse
import atexit
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import tifffile

WT = Path(__file__).resolve().parents[3]
CTL = WT / 'scripts/strehl-control.py'
EXPORTS = {                                          # name: what the window is asked for, and its ending
    'avif-sdr': ({'format': 'avif', 'hdr': False}, '.avif'), 'avif-hdr': ({'format': 'avif', 'hdr': True}, '.avif'),
    'avif-both': ({'format': 'avif', 'hdr': True, 'gain_map': True}, '.avif'), 'tiff': ({'format': 'tiff'}, '.tiff'),
    'png': ({'format': 'png'}, '.png'), 'jpeg': ({'format': 'jpeg'}, '.jpg')}
WRONG = []


def say(what, value=''):
    print(f'{what}{": " if value != "" else ""}{value}', flush=True)


def check(what, right, told=''):
    say(f'{"ok   " if right else "WRONG"} {what}', '' if right else told)
    if not right:
        WRONG.append(what)


def belongs(photo):
    """The photograph and what lies with it under its name; the linear master that a window develops."""
    stem = photo.name.removesuffix(photo.suffix)
    found = [photo, *sorted(p for p in photo.parent.glob(glob_safe(stem) + '.*') if p != photo and p.is_file())]
    found += [p for p in (photo.parent / 'master.tiff',) if p.is_file() and p != photo]
    kept = photo.with_name(stem + '.strehl-history')
    return found + (sorted(p for p in kept.iterdir() if p.is_file()) if kept.is_dir() else [])


def glob_safe(text):
    return ''.join(f'[{c}]' if c in '[]*?' else c for c in text)


def prints(files):
    """The content of each, in pieces: a master is large."""
    found = {}
    for file in files:
        one = hashlib.sha256()
        with file.open('rb') as f:
            while piece := f.read(1 << 24):
                one.update(piece)
        found[file] = (one.hexdigest(), file.stat().st_mtime_ns)
    return found


def text_of(file):
    """The text of a file that another program may hold for a moment."""
    for _ in range(100):
        try:
            return file.read_text('utf-8')
        except PermissionError:
            time.sleep(.1)
    return file.read_text('utf-8')


def size_of(photo):
    with tifffile.TiffFile(photo) as t:
        shape = t.pages[0].shape
    return shape[1], shape[0]


def made(run, size):
    """A dark ground, a round body with a grain and a bright band, a crumb on it: scene light and the toned picture."""
    w, h = size
    y, x = np.mgrid[:h, :w].astype('f4')
    r = np.hypot((x - w / 2) / (w * .33), (y - h / 2) / (h * .36))
    body = np.clip(1 - r * r, 0, 1) ** .5 * (.45 + .2 * np.sin(x / 5) * np.sin(y / 4)) * np.where(x > w * .55, 1, .12)
    crumb = np.hypot(x - w * .4, y - h * .45) < min(w, h) * .012
    v = np.where(crumb, .9, body)
    rgb = np.stack([v * 26000, v * 38000, v * 21000], -1) + 1000       # a ground that is black only where the key makes it so
    run.mkdir(parents=True)
    tifffile.imwrite(run / 'result.tiff', rgb.clip(0, 65535).astype('u2'), photometric='rgb')
    tifffile.imwrite(run / 'master.tiff', ((rgb / 65535) ** 2.2).astype('f4'), photometric='rgb', metadata=None,
                     software='Strehl scene-linear master v1',
                     description='Strehl scene-linear master v1; RGB32Float; BT.709 primaries; D65; linear transfer; '
                                 'unclipped pre-tone values; 1.0 is sensor-normalized reference white.')
    return run / 'result.tiff'


def real_folder():
    """Where this user's programs keep their settings. Only its name is asked."""
    if os.name != 'nt':
        return Path.home() / '.local'
    name = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 0x1C, None, 0, name)
    return Path(name.value or Path.home() / 'AppData' / 'Local')


class Trial:
    def __init__(self, args):
        self.args, self.out = args, args.out
        self.exe, self.history = str(args.exe), str(args.history)
        self.n, self.peak = 0, 0
        for d in ('local', 'roaming', 'cache', 'tmp', 'source', 'library'):
            (self.out / d).mkdir(parents=True)
        (self.out / 'source' / 'made-1.ARW').write_bytes(b'II*\0' + bytes(4096))      # a name only: nothing decodes it
        (self.out / 'capture.json').write_text('{}')

    # ---- the two copies and their desktops ----

    def env(self, on):
        e = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
        e |= {'LOCALAPPDATA': str(self.out / 'local'), 'APPDATA': str(self.out / 'roaming'), 'TEMP': str(self.out / 'tmp'),
              'TMP': str(self.out / 'tmp'), 'STREHL_CACHE_DIR': str(self.out / 'cache')}
        return e | ({'STREHL_EDIT_HISTORY': 'on'} if on else {})

    def take(self, photo):
        self.run = run = photo.parent
        stem = photo.name.removesuffix(photo.suffix)
        self.photo, self.stem = photo, stem
        self.edits, self.lines = run / f'{stem}.strehl-edits.json', run / f'{stem}.strehl-history.jsonl'
        self.spare = run / f'{stem}.strehl-history.spare.jsonl'
        w, h = size_of(photo)
        self.size = w, h
        (run / 'render.log').write_text(f'wrote           : {stem}.partial.tiff ({w} x {h}, 16-bit RGB, Malvar-He-Cutler demosaic)\n')
        self.catalog = self.out / f'{run.name}-projects.json'
        self.catalog.write_text(json.dumps({'layout': {}, 'nodes': [], 'selected': None, 'next_node_id': 1, 'runs': [{
            'directory': str(run), 'source': str(self.out / 'source'), 'output': str(photo), 'log': str(run / 'render.log'),
            'label': 'The copy', 'created': 1, 'status': 'Saved', 'frames': 1, 'settings': {}, 'exposure': None, 'gate': None,
            'workers': 1}]}))

    def start(self, on=True):
        self.n += 1
        self.on, self.pointer, begun = on, self.out / f'session-{self.n}.json', time.time()
        self.ctl('launch', '--open-run', self.run, '--catalog', self.catalog, '--capture-settings', self.out / 'capture.json',
                 '--output-dir', self.out / 'library')
        self.pid = json.loads(self.pointer.read_text('utf-8'))['pid']
        while not (now := self.snap())['photo_ready']:
            if time.time() - begun > (300 if not now.get('error') or 'Source bracket' in now['error'] else 30):
                raise SystemExit(f'the photograph did not open: {now.get("error") or "not in five minutes"}')
            time.sleep(.3)
        self.took('opened', begun)
        self.rest()

    def stop(self):
        self.memory()
        self.ctl('shutdown', ok=False)
        end = time.time() + 120
        while self.runs() and time.time() < end:
            time.sleep(.5)
        self.pointer.unlink(missing_ok=True)

    def runs(self):
        """Is the desktop that this script started still there?"""
        if os.name == 'nt':
            said = subprocess.run(['tasklist', '/FI', f'PID eq {self.pid}', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout
            return Path(self.exe).name.lower() in said.lower()
        return Path(f'/proc/{self.pid}').exists()

    def ctl(self, *a, ok=True):
        r = subprocess.run([sys.executable, '-I', str(CTL), '--exe', self.exe, '--session-file', str(self.pointer), '--timeout', '120',
                            *map(str, a)], capture_output=True, text=True, env=self.env(self.on), encoding='utf-8')
        try:
            got = json.loads(r.stdout)
        except ValueError:
            raise SystemExit(f'{a[0]}: {r.returncode} {r.stdout} {r.stderr}') from None
        if ok and r.returncode:
            raise SystemExit(f'{a[0]}: {got}')
        return got

    def snap(self):
        got = self.ctl('snapshot')['data']
        return got['result'] | {'revision': got['revision']}

    def do(self, operation, **fields):
        """A field may be a function of the look that the command is written for: values of an older look, sent with
        the number of a newer one, would take back what another program did in between."""
        for _ in range(12):                         # the window may take in a step in between: look afresh, ask again
            now = self.snap()
            command = {'operation': operation} | {k: v(now) if callable(v) else v for k, v in fields.items()}
            ask = {'expected_revision': now['revision'], 'command': command}
            ask |= {'author': 'window agent', 'why': 'the trial'} if self.on else {}
            (self.out / 'request.json').write_text(json.dumps(ask), 'utf-8')
            got = self.ctl('call', '--request', self.out / 'request.json', ok=False)
            if 'Workspace changed' not in (got.get('error') or '') and 'still to be done' not in (got.get('error') or ''):
                return got
            time.sleep(.5)
        return got

    def rest(self):
        """Until the window shows what the lines say, and the settings file has it."""
        end = time.time() + 120
        while time.time() < end:
            time.sleep(1.2)
            if not self.on or not self.lines.exists():
                return
            steps = self.snap()['history'].get('steps') or []
            lines = [json.loads(line) for line in text_of(self.lines).splitlines()]
            last = lines[-1:]
            made_ = [line['n'] for line in lines if line['do'] == 'step']
            if last and (not made_ or (steps and steps[-1]['n'] == made_[-1])) and last[0]['do'] in ('saved', 'step', 'undo', 'begin', 'hold'):
                time.sleep(1.2)                     # a save is due half a second after the last change
                return
        check('the window follows the lines', False, 'not in two minutes')

    # ---- the model, as another program asks it ----

    def model(self, call, person=False, **more):
        run = subprocess.run([self.history, *(['--person'] if person else [])], text=True, capture_output=True, encoding='utf-8',
                             env=self.env(True), input=json.dumps({'call': call, 'edits': str(self.edits)} | more))
        got = json.loads(run.stdout)
        return got

    def step(self, change, person=False, name=''):
        now = self.model('begin', person)
        change(now['settings'])
        end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
        by = {} if person else {'by': {'kind': 'agent', 'name': 'bench agent'}}
        got = self.model('step', person, settings=now['settings'], name=name, **by, **end)
        if 'refused' in got:
            check(f'a step: {name or "without a name"}', False, got['refused'])
        return got

    # ---- pictures ----

    def export(self, name, kind):
        ask, end_ = EXPORTS[kind]
        begun = time.time()
        got = self.do('export', file_name=name, **ask)
        if got.get('error'):
            return got['error']
        while time.time() - begun < 1800:
            station = self.snap()
            file = next((p for p in self.run.rglob(name + end_)), None)
            if file and not station['export_capabilities'].get('running') and self.still(file):
                self.took(f'export {kind}', begun)
                return file
            time.sleep(.5)
        return 'no file came in half an hour'

    @staticmethod
    def still(file):
        before = file.stat().st_size
        time.sleep(1)
        return before > 0 and file.stat().st_size == before

    def presets(self):
        """What the Export station has ticked, in one batch. The station keeps the folder that it wrote to last, so the
        second time that may be the first copy's: there a file gets (2) behind its name."""
        def files():
            return {p for name in ('run', 'without') for p in (self.out / name).rglob('*')}
        begun, there = time.time(), files()
        ticked = self.snap()['export_capabilities']['station']['ticked']
        got = self.do('export_ticked_presets')
        if got.get('error'):
            return got['error'], {}
        while time.time() - begun < 3600:
            time.sleep(1)
            station = self.snap()['export_capabilities']['station']
            if not station['running'] and (station['result'] or station['error']):
                break
        self.took('the ticked presets', begun)
        new = {re.sub(r' \(\d+\)(?=\.)', '', p.name): p for p in files() - there if p.is_file() and 'strehl-history' not in p.name}
        return station['error'] or f'{len(ticked)} ticked', new

    # ---- what the root measures ----

    def took(self, what, begun):
        if self.args.measure:
            say(f'      {what}, setting {"on" if self.on else "off"}', f'{time.time() - begun:.1f} s')

    def memory(self):
        if not self.args.measure or os.name != 'nt':
            return
        class Counters(ctypes.Structure):
            _fields_ = [('cb', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [(f'n{i}', ctypes.c_size_t) for i in range(8)]
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle, got = ctypes.c_void_p(kernel.OpenProcess(0x1000, False, self.pid)), Counters()
        got.cb = ctypes.sizeof(got)
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(got), got.cb):
            say(f'      largest memory of this desktop, setting {"on" if self.on else "off"}',
                f'{got.n0 / 2 ** 30:.2f} GB in use, {got.n7 / 2 ** 30:.2f} GB committed')
        kernel.CloseHandle(handle)


def pixels(file):
    if file.suffix == '.tiff':
        return tifffile.imread(file)
    import PIL.Image
    PIL.Image.MAX_IMAGE_PIXELS = None
    return np.asarray(PIL.Image.open(file))


def same_picture(a, b):
    if a.read_bytes() == b.read_bytes():
        return 'to the byte'
    try:
        return 'in every pixel' if np.array_equal(pixels(a), pixels(b)) else ''
    except Exception as why:                        # an AVIF that this Python cannot read: the bytes have the last word
        return '' if a.suffix != '.avif' else ('in length only' if len(a.read_bytes()) == len(b.read_bytes()) and why else '')


def heal(x, y, r=.006):
    return {'center': [round(x, 4), round(y, 4)], 'radius': [r, r], 'source_offset': [.03, .01], 'enabled': True}


def region(i, x, y):
    return {'id': f'trial-{i}', 'name': f'trial {i}', 'shape': {'kind': 'ellipse', 'center': [x, y], 'radius': [.05, .04]},
            'feather': .4, 'enabled': True, 'adjustments': {}}


def tint(t, value):
    """The command has every slider in it, so all of them are those of the look that it answers."""
    return t.do('set_adjustments', adjustments=lambda now: now['development']['global'] | {'tint': value})


def seventy(t):
    """Two agents, seventy steps; beside it, by hand, what they should give."""
    want = {'global': {}, 'heals': [], 'regions': {}}
    sliders = ('contrast', 'shadows', 'whites', 'vibrance', 'temperature')
    for i in range(70):
        kind = i % 7
        if kind == 6:                               # through the open window
            value = round(1 + i / 10, 2)
            got = tint(t, value)
            if got.get('error'):
                check(f'step {i + 1} through the window', False, got['error'])
            want['global']['tint'] = value
            continue
        if kind == 3:
            one = heal(.3 + i / 250, .4 + (i % 4) / 50)
            want['heals'].append(one['center'])

            def change(s, one=one):
                s['heals'] = [*s.get('heals', []), one]
        elif kind == 4:
            one = region(i, .35 + i / 300, .5)
            want['regions'][one['id']] = 0.0

            def change(s, one=one):
                s['regions'] = [*s.get('regions', []), one]
        elif kind == 5:
            name, light = f'trial-{i - 1}', round(.1 + i / 200, 3)
            want['regions'][name] = light

            def change(s, name=name, light=light):
                next(r for r in s['regions'] if r['id'] == name)['adjustments']['exposure'] = light
        else:
            slider, value = sliders[i % 5], round((i % 9) * 1.5 - 5, 2)
            want['global'][slider] = value

            def change(s, slider=slider, value=value):
                s['global'][slider] = value
        t.step(change, name=f'step {i + 1}')
    return want


KEEPS = '{"format": 2, "settings_number": 3, "said_by": "a person"}'      # what Develop, Versions, Allow layers leaves


def bench(t):
    """The toolbox on the copy, by the programs of this trial."""
    sys.path.insert(0, str(WT / 'scripts'))
    os.environ.update(t.env(True), BENCH_HISTORY=t.history, BENCH_STORE=str(t.out / 'tmp'))      # no folder of the owner's
    from bench import history as bh

    class Photograph(bh.Kept):
        settings_file, folder, author, size, turn, name = t.edits, t.run, 'bench agent', t.size, 0, 'the copy'

    return bh, Photograph()


def layers_of(settings):
    return [layer['id'] for layer in settings.get('layers') or []]


def carry(t):
    """A layer of light before the curve, so that a file in HDR has it too, away from what the seventy do. On the made
    picture it lies over the edge of the body: the black key must not let the ground beside it through."""
    say('0  a layer that is there from the start')
    w, h = t.size
    side = min(w, h) // 10
    x, y = (int(w * .74), int(h * .72)) if t.args.made else (int(w * .62), int(h * .68))
    bh, S = bench(t)
    done = bh.layer(S, np.zeros((side, side, 3), 'f4') + (.05, .3, .6), at=(x, y), before='curve', marks=['drawn'], name='a blue square')
    check('it is a step', layers_of(t.model('settings')['settings']) == [str(done.lines[0])])
    return x, y, side


def is_lit(name, with_it, without, box):
    """Is the layer in this export, and nowhere but where it lies? `box` is None where the photograph had layers of its own."""
    if isinstance(with_it, str) or isinstance(without, str):
        check(f'{name}, with the layer', False, f'{with_it} / {without}')
        return
    a, b = pixels(with_it).astype('f4'), pixels(without).astype('f4')
    top = 65535 if a.max() > 255 else 255
    off = np.abs(a - b).reshape(*a.shape[:2], -1).max(-1) / top
    if box is None:
        check(f'{name}: the layers are in it', (off > 4 / 255).any())
        return
    x, y, side = box
    lossy = with_it.suffix.lower() in ('.avif', '.jpg', '.jpeg')
    near = np.zeros(off.shape, bool)
    reach = 64 if lossy else 0                      # what is packed with loss moves a little in the blocks beside it
    near[max(y - reach, 0):y + side + reach, max(x - reach, 0):x + side + reach] = True
    inside = off[y:y + side, x:x + side]
    far = 0                                         # how far from it the farthest of them lies, in pixels
    if (off * ~near).any():
        yy, xx = np.nonzero((off > 0) & ~near)
        far = int(np.maximum(np.maximum(x - xx, xx - (x + side - 1)), np.maximum(y - yy, yy - (y + side - 1))).max())
    right = (inside > 4 / 255).mean() > .95 and (off[~near].mean() < 1 / 255 if lossy else not off[~near].any())
    check(f'{name}: the layer is in it, and nowhere else', right, f'{(inside > 4 / 255).mean():.3f} of it; '
          f'{np.count_nonzero(off[~near])} pixels elsewhere, {off[~near].mean() * 255:.3f} of 255 at the mean, '
          f'{off[~near].max() * top:.0f} of {top} at the most, the farthest {far} pixels from it')


def refused_without_the_setting(t, photo, kinds):
    """The copy that names the layer and has no history: a desktop with the setting off takes nothing out of it."""
    t.take(photo)
    was = t.edits.read_bytes()
    t.start(on=False)
    for k in kinds:
        got = t.export(f'refused-{k}', k)
        check(f'with the setting off, export {k} is refused', isinstance(got, str) and 'STREHL_EDIT_HISTORY=on' in got, str(got))
    word, files = t.presets()
    check('and so are the ticked presets', not files and 'STREHL_EDIT_HISTORY=on' in word, f'{word}; {sorted(files)}')
    t.stop()
    check('and the settings file with the layer is as it was', t.edits.read_bytes() == was and not t.lines.exists())


def stands(t, want, own):
    """Do the lines, the settings file and the window have what was asked for?"""
    model, file, window = t.model('settings')['settings'], json.loads(text_of(t.edits)), t.snap()['development']
    for name, got in (('the lines', model), ('the settings file', file), ('the window', window)):
        right = all(abs(got['global'].get(k, 0) - v) < 1e-4 for k, v in (want['global'] | {'exposure': own}).items())
        centers = [[round(c, 4) for c in h['center']] for h in got.get('heals', [])]
        right &= all(c in centers for c in want['heals'])
        lights = {r['id']: r['adjustments'].get('exposure', 0) for r in got.get('regions', [])}
        right &= all(abs(lights.get(k, 9) - v) < 1e-4 for k, v in want['regions'].items())
        right &= layers_of(got) == want['layers']
        check(f'{name}: all seventy, and the person\'s own at {own:g}{", and the layer" if want["layers"] else ""}', right,
              json.dumps([layers_of(got), got['global']]))


def plan(args):
    """--dry: only looking."""
    bad = []
    for what, file in (('the desktop', args.exe), ('strehl-history', args.history)):
        say(what, 'there' if file.is_file() else 'NOT there')
        bad += [] if file.is_file() else [what]
    if args.out.exists():
        bad.append('--out is there already: give a fresh folder')
    if args.photo:
        if not args.photo.is_file():
            bad.append('--photo is no file')
        else:
            files, (w, h) = belongs(args.photo), size_of(args.photo)
            named = args.photo.with_name(args.photo.name.removesuffix(args.photo.suffix) + '.strehl-edits.json')
            carries = args.layer or (named.is_file() and bool(json.loads(text_of(named)).get('layers')))
            times = 3 if carries else 2
            need = times * sum(f.stat().st_size for f in files)
            say('the photograph', f'{w} x {h}, {w * h / 1e6:.1f} million pixels')
            say('it carries a layer', 'yes: every export is made twice, and once more refused' if carries else 'no')
            say(f'to be copied, {times} times', f'{len(files)} files, {need / 1e9:.1f} GB in all; a linear master '
                                       f'{"lies" if any(f.name == "master.tiff" for f in files) else "does not lie"} beside it')
            history = any(f.name.endswith('.strehl-history.jsonl') for f in files)
            say('a history lies there already', 'yes: the trial goes on in its copy' if history else 'no')
            near = next(p for p in (args.out, *args.out.parents) if p.exists())
            room = shutil.disk_usage(near).free
            say('room where --out is', f'{room / 1e9:.0f} GB')
            exports = 12 if carries else 6
            if room < need + exports * 1e9:
                bad.append(f'too little room: {times} times the files and {exports} GB for exports are wanted')
            bad += [] if w * h > 55e6 else ['this is smaller than the 60 million pixels that the plan asks for']
    say('then', 'seventy-one steps, a restart, six exports and the ticked presets, on and off; Relief, a layer, a spoilt line, a lost end')
    say('in the way', '; '.join(bad) or 'nothing')
    return 2 if bad else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--exe', required=True, type=Path)
    parser.add_argument('--history', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument('--photo', type=Path)
    which.add_argument('--made', nargs='?', const='900x600')
    parser.add_argument('--layer', action='store_true')
    parser.add_argument('--dry', action='store_true')
    parser.add_argument('--measure', action='store_true')
    args = parser.parse_args()
    args.exe, args.history, args.out = (Path(os.path.abspath(p)) for p in (args.exe, args.history, args.out))
    if args.dry:
        return plan(args)
    if args.out.exists() or not args.exe.is_file() or not args.history.is_file():
        raise SystemExit('--exe and --history have to be there, and --out must not')
    if os.path.normcase(str(args.out)).startswith(os.path.normcase(str(real_folder() / 'strehl'))):
        raise SystemExit('--out lies among the owner\'s own files. Nothing was done')
    t = Trial(args)
    atexit.register(lambda: getattr(t, 'pointer', None) and t.pointer.exists() and t.stop())       # also after a failure
    before = {}
    if args.photo:
        photo = Path(os.path.abspath(args.photo))
        files = belongs(photo)
        before = prints(files)
        for file in files:
            there = args.out / 'run' / file.relative_to(photo.parent)
            there.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, there)
        photo = args.out / 'run' / photo.name
    else:
        photo = made(args.out / 'run', [int(n) for n in args.made.split('x')])
    try:
        trial(t, photo)
    finally:
        if before:
            check('the photograph that was named is as it was', prints(before) == before)
    say('all ok' if not WRONG else f'{len(WRONG)} WRONG: {"; ".join(WRONG)}')
    return 1 if WRONG else 0


def trial(t, photo):
    t.take(photo)
    (t.run / 'strehl-keeps.json').write_text(KEEPS, 'utf-8')          # this script is the person of a copy
    t.start()
    if t.args.made:                                 # a photograph has its key from Develop
        key = {'key': 'ground', 'pedestal': 1e-4, 'threshold': 1.8e-4, 'softness': 1.0}
        t.step(lambda s: s.update(backdrop=key), person=True, name='the ground is black')
        t.rest()
    begun = t.model('begin')['settings']
    carried, box = layers_of(begun), None
    if (t.args.layer or t.args.made) and not carried:
        box = carry(t)
        begun = t.model('begin')['settings']
        carried = layers_of(begun)
        t.rest()
    was = begun['global'].get('exposure', 0)
    own = round(was - .37, 3)
    say('1  seventy-one steps')
    t.step(lambda s: s['global'].update(exposure=own), person=True, name='a person\'s own')
    want = seventy(t) | {'layers': carried}
    t.rest()
    stands(t, want, own)
    lines = [json.loads(line) for line in text_of(t.lines).splitlines()]
    check('one line for each step', sum(line['do'] == 'step' for line in lines) >= 71)

    say('2  the person\'s undo')
    got = t.model('undo', person=True)
    took = next(line for line in lines if line['do'] == 'step' and line.get('name') == 'a person\'s own')['n']
    check('it takes the person\'s own step from under seventy', got.get('done', {}).get('took') == [took], json.dumps(got.get('done', got))[:300])
    t.rest()
    stands(t, want, was)
    t.model('redo', person=True)
    t.rest()
    stands(t, want, own)

    say('3  a restart')
    steps = t.snap()['history']['steps']
    text = t.lines.read_bytes()
    t.stop()
    t.start()
    stands(t, want, own)
    check('the same steps', t.snap()['history']['steps'] == steps)
    check('no line was lost or changed', t.lines.read_bytes().startswith(text))
    check('nothing is noticed', not t.model('report').get('noticed'), str(t.model('report').get('noticed')))

    say('4  every export')
    kinds = [k for k in EXPORTS if k not in ('avif-hdr', 'avif-both') or (t.run / 'master.tiff').is_file()]
    if len(kinds) < len(EXPORTS):
        say('      no HDR: no linear master lies beside this photograph')
    refused = t.out / 'refused' / photo.name
    if carried:
        lit = {k: t.export(f'layer-{k}', k) for k in kinds}
        word, lit_ticked = t.presets()
        check('the ticked presets with the layer', bool(lit_ticked), word)
        refused.parent.mkdir()
        for file in belongs(photo):
            if 'strehl-history' not in str(file.relative_to(t.run)):
                shutil.copy2(file, refused.parent / file.name)
        took = [t.model('undo', person=True, number=int(n))['done']['lines'][0] for n in carried]
        t.rest()
        stands(t, want | {'layers': []}, own)
    on = {k: t.export(f'trial-{k}', k) for k in kinds}
    word, ticked = t.presets()
    check('the ticked presets', bool(ticked), word)
    t.stop()
    here = t.run
    other = t.out / 'without'
    other.mkdir()
    for file in belongs(photo):
        if 'strehl-history' not in str(file.relative_to(here)):
            shutil.copy2(file, other / file.name)
    t.take(other / photo.name)
    t.start(on=False)
    off = {k: t.export(f'trial-{k}', k) for k in kinds}
    word, off_ticked = t.presets()
    t.stop()
    check('with the setting off no history is begun', not t.lines.exists())
    for k in kinds:
        if isinstance(on[k], str) or isinstance(off[k], str):
            check(f'export {k}', False, f'{on[k]} / {off[k]}')
        else:
            how = same_picture(on[k], off[k])
            check(f'export {k}: the same as with the setting off{", " + how if how else ""}', bool(how) and how != 'in length only', 'another picture')
    pictures = [n for n, p in ticked.items() if p.suffix.lower() in ('.avif', '.tiff', '.tif', '.png', '.jpg', '.jpeg')]
    check(f'the ticked presets gave the same {len(pictures)} pictures', sorted(ticked) == sorted(off_ticked)
          and all(same_picture(ticked[n], off_ticked[n]) for n in pictures), f'{sorted(ticked)} / {sorted(off_ticked)}')
    if carried:
        for k in kinds:
            is_lit(f'export {k}', lit[k], on[k], box)
        also = {f'{n}.made.toml' for n in pictures}             # it says what the layer was made of
        check('the ticked presets with the layer are the same files', set(lit_ticked) - also == set(ticked) - also,
              f'{sorted(lit_ticked)} / {sorted(ticked)}')
        for n in pictures:
            is_lit(f'the preset {n}', lit_ticked[n], ticked[n], None)       # it has a size of its own
    reference = on['tiff']
    for file in (*off.values(), *off_ticked.values()):      # the copy stays: the root's look at smoothness goes from the one to the other
        if not isinstance(file, str):
            file.unlink()
    runs = [json.loads((t.out / f'{name}-projects.json').read_text('utf-8'))['runs'][0] for name in (here.name, 'without')]
    (t.out / 'both-projects.json').write_text(json.dumps({'layout': {}, 'nodes': [], 'selected': None, 'next_node_id': 1, 'runs': runs}))
    if carried:
        refused_without_the_setting(t, refused, kinds)
    t.take(photo)
    t.start()
    if carried:
        for n in reversed(took):
            t.model('undo', person=True, number=n)
        t.rest()
        stands(t, want, own)
        again = t.export('layer-back', 'tiff')
        check('the layer is back: the same picture', not isinstance(again, str) and not isinstance(lit['tiff'], str)
              and bool(same_picture(again, lit['tiff'])), str(again))

    say('5  Relief, and one covered crumb')
    t.step(lambda s: s.update(relief=1.0), person=True, name='relief')
    t.model('hold', person=True, name='the place that is held', place={'shape': {'kind': 'ellipse', 'center': [.7, .5], 'radius': [.03, .03]}})
    t.rest()
    plain = t.export('relief-plain', 'tiff')            # 16 bits: what 8 round away is seen too
    center, radius = (.4, .45), .012
    got = t.step(lambda s: s.update(heals=[*s['heals'], heal(*center, radius)]), name='cover the crumb')
    check('an agent may cover it, though the person holds another place', 'refused' not in got, got.get('refused'))
    t.rest()
    covered = t.export('relief-covered', 'tiff')
    if isinstance(plain, str) or isinstance(covered, str):
        check('exports with Relief', False, f'{plain} / {covered}')
    else:
        a, b = pixels(plain), pixels(covered)
        moved = (a != b).any(-1)
        h, w = moved.shape
        y, x = np.nonzero(moved)
        far = np.hypot((x + .5) / w - center[0], (y + .5) / h - center[1]) > 1.3 * radius + 8 / min(w, h)
        check(f'the cover moved {moved.sum()} pixels, none of them far from it', moved.any() and not far.any(), f'{far.sum()} far ones')
        check('Relief changes the picture', not np.array_equal(a, pixels(reference)))
        del a, b, moved, x, y, far

    say(f'6  {"one more" if carried else "a"} layer')
    before = covered
    bh, S = bench(t)
    w, h = t.size
    side = min(w, h) // 8
    x0, y0 = int(w * .2), int(h * .2)
    done = bh.layer(S, np.zeros((side, side, 3), 'f4') + (.9, .6, .1), at=(x0, y0), after='curve', marks=['drawn'], name='a gold square')
    t.rest()
    with_it = t.export('layer-on', 'tiff')
    if isinstance(with_it, str) or isinstance(before, str):
        check('an export with a layer', False, f'{with_it}')
    else:
        a, b = pixels(before), pixels(with_it)
        moved = (a != b).any(-1)
        inside = moved[y0:y0 + side, x0:x0 + side]
        check('the layer is in the export, and nowhere else', inside.mean() > .95 and moved.sum() == inside.sum(), f'{moved.sum()} of {side * side}')
        check('the file says that it is drawn', b'Marked by Strehl: drawn' in with_it.read_bytes())
        del a, b, moved
        t.do('switch_step', step=done.lines[0], on=False)
        if str(done.lines[0]) in layers_of(t.model('settings')['settings']):     # another agent's step: its own hand takes it off
            bh.undo(S, step=done.lines[0])
        t.rest()
        gone = t.export('layer-off', 'tiff')
        check('off, the picture is as before', not isinstance(gone, str) and bool(same_picture(gone, before)), str(gone))
    stood = t.model('settings')['settings']
    t.stop()

    say('7  a spoilt line')
    text = text_of(t.lines).splitlines()
    middle = len(text) // 2
    while json.loads(text[middle])['do'] != 'step':
        middle += 1
    whole = t.lines.read_bytes()
    text[middle] = text[middle][:50]
    spoilt = ('\n'.join(text) + '\n').encode()
    t.lines.write_bytes(spoilt)
    got = t.model('shut out', person=True)
    check('the second copy has it whole, and it is put back', got.get('shut_out', {}).get('put_back') == [middle], json.dumps(got)[:300])
    check('every line is as it was', t.lines.read_bytes().startswith(whole))
    for file in (t.lines, t.spare):                 # spoilt in both, nothing can put it back
        file.write_bytes(spoilt)
    got = t.model('step', settings=stood)
    check('nothing is added while it is spoilt', 'refused' in got, json.dumps(got)[:200])
    got = t.model('shut out')
    check('an agent may not shut it out', 'only a person' in got.get('refused', ''), json.dumps(got)[:200])
    got = t.model('shut out', person=True)
    check('the person shuts it out', got.get('shut_out', {}).get('lines') == [middle], json.dumps(got)[:300])
    check('what stands is what stood', _plain(t.model('settings')['settings']) == _plain(stood) and layers_of(stood) == carried)
    t.start()
    check('the window has its history again', len(t.snap()['history']['steps'] or []) >= 70)
    last = t.export('after-the-spoilt-line', 'tiff')
    check('the picture is as before', not isinstance(last, str) and bool(same_picture(last, before)), str(last))
    t.stop()

    say('8  the end of the file is lost')
    whole = t.lines.read_bytes()
    t.lines.write_bytes(b''.join(whole.splitlines(True)[:middle]))
    said = ' '.join(t.model('report').get('noticed') or [])
    check('it is said', 'second copy' in said, said)
    check('what stands is what stood', _plain(t.model('settings')['settings']) == _plain(stood))
    t.step(lambda s: s['global'].update(tint=1.5), person=True, name='the next step')
    check('the next step puts every line back', t.lines.read_bytes().startswith(whole))


def _plain(settings):
    """Heals and dots have names of the history's own, which are no settings."""
    return json.loads(json.dumps(settings, sort_keys=True))


if __name__ == '__main__':
    sys.exit(main())
