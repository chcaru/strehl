"""The reviewer's running desktops: the history file with two programs at it, and the setting off beside the
build that this one replaces.

python desk.py <this build's strehl-ui> <the replaced build's strehl-ui> <strehl-history> <fresh folder> [part ...]

Every program gets settings, library, catalog, cache and state of its own in the fresh folder, and is closed at the
end, also after a failure. Parts: off, two, lock, growth, older, words, pictures, masters.
"""
import ctypes
import hashlib
import json
import msvcrt
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import psutil
import tifffile

WT = Path(__file__).resolve().parents[4]
NEW, OLD, HISTORY, OUT = (Path(a).resolve() for a in sys.argv[1:5])
PARTS = sys.argv[5:] or ['off', 'two', 'lock', 'growth', 'older', 'words', 'pictures']
CTL = WT / 'scripts/strehl-control.py'
OUT.mkdir(parents=True)


class Room:
    """One made photograph, with everything that a desktop on it may read or write."""

    def __init__(self, name):
        self.dir = OUT / name
        for d in ('local', 'roaming', 'cache', 'tmp', 'source', 'library', 'run', 'state'):
            (self.dir / d).mkdir(parents=True)
        y, x = np.mgrid[:600, :900].astype('f4')
        light = np.clip(1 - np.hypot((x - 450) / 260, (y - 300) / 170) ** 2, 0, 1) ** .5
        light *= .8 + .2 * np.sin(x / 7) * np.sin(y / 5)
        rgb = np.stack([light * 30000, light * 26000, light * 20000], -1) + 400
        self.run = self.dir / 'run'
        tifffile.imwrite(self.run / 'result.tiff', rgb.clip(0, 65535).astype('u2'), photometric='rgb')
        (self.run / 'render.log').write_text(
            'wrote           : result.partial.tiff (900 x 600, 16-bit RGB, Malvar-He-Cutler demosaic)\n')
        self.edits = self.run / 'result.strehl-edits.json'
        self.lines = self.run / 'result.strehl-history.jsonl'
        self.n = 0

    def env(self, on, state):
        for d in ('local', 'roaming', 'cache', 'tmp'):
            (state / d).mkdir(parents=True, exist_ok=True)
        e = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
        e |= {'LOCALAPPDATA': str(state / 'local'), 'APPDATA': str(state / 'roaming'),
              'STREHL_CACHE_DIR': str(state / 'cache'), 'TEMP': str(state / 'tmp'), 'TMP': str(state / 'tmp')}
        return e | ({'STREHL_EDIT_HISTORY': 'on'} if on else {})

    def files(self):
        return {p.name: p.read_bytes() for p in sorted(self.run.glob('result.strehl*'))}

    def bench(self, call, person=False, **more):
        run = subprocess.run([str(HISTORY), *(['--person'] if person else [])], text=True, capture_output=True,
                             encoding='utf-8', input=json.dumps({'call': call, 'edits': str(self.edits)} | more))
        return json.loads(run.stdout)

    def step(self, person=False, by='bench agent', **sliders):
        now = self.bench('begin', person)
        now['settings']['global'] |= sliders
        end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
        who = {} if person else {'by': {'kind': 'agent', 'name': by}}
        got = self.bench('step', person, settings=now['settings'], **who, **end)
        assert 'refused' not in got, got
        return got


class Desk:
    """A headless desktop, driven through strehl-control.py only."""

    def __init__(self, room, exe, on):
        room.n += 1
        self.room, self.exe, self.state = room, exe, room.dir / f'state/{room.n}'
        self.env = room.env(on, self.state)
        (self.state / 'capture.json').write_text('{}')
        (self.state / 'projects.json').write_text(json.dumps({
            'layout': {}, 'nodes': [], 'selected': None, 'next_node_id': 1, 'runs': [{
                'directory': str(room.run), 'source': str(room.dir / 'source'), 'output': str(room.run / 'result.tiff'),
                'log': str(room.run / 'render.log'), 'label': 'A made picture', 'created': 1, 'status': 'Saved',
                'frames': 1, 'settings': {}, 'exposure': None, 'gate': None, 'workers': 1}]}))
        (self.state / 'library').mkdir()
        self.pointer = self.state / 'session.json'

    def __enter__(self):
        self.pid = self.ctl('launch', '--open-run', self.room.run, '--catalog', self.state / 'projects.json', '--capture-settings',
                 self.state / 'capture.json', '--output-dir', self.state / 'library')['data']['pid']
        end = time.time() + 60
        while not self.snap()['photo_ready'] and time.time() < end:
            time.sleep(.3)
        time.sleep(1)
        return self

    def __exit__(self, *_):
        for _ in range(20):
            got = self.ctl('shutdown', ok=False)
            if not got.get('error'):
                break
            time.sleep(1)
        # The session file stays behind, so only the process says that it has ended.
        end = time.time() + 40
        while psutil.pid_exists(self.pid) and time.time() < end:
            time.sleep(.2)
        if psutil.pid_exists(self.pid):
            print('  a desktop did not close:', self.pid, got, flush=True)

    def ctl(self, *a, ok=True):
        r = subprocess.run([sys.executable, '-I', str(CTL), '--exe', str(self.exe), '--session-file', str(self.pointer),
                            *map(str, a)], capture_output=True, text=True, env=self.env, encoding='utf-8')
        try:
            got = json.loads(r.stdout)
        except ValueError:
            raise RuntimeError(f'{a}: {r.returncode} {r.stdout} {r.stderr}')
        if ok and r.returncode:
            raise RuntimeError(f'{a}: {got}')
        return got

    def snap(self):
        got = self.ctl('snapshot')['data']
        return got['result'] | {'revision': got['revision']}

    def do(self, operation, extra=None, **fields):
        ask = {'expected_revision': self.snap()['revision'], 'command': {'operation': operation} | fields} | (extra or {})
        path = self.state / f'request-{threading.get_ident()}.json'
        path.write_text(json.dumps(ask), encoding='utf-8')
        return self.ctl('call', '--request', path, ok=False)

    def look(self):
        return self.snap()['development']['global']


def say(what, value=''):
    print(f'  {what}{": " if value != "" else ""}{value}', flush=True)


def held(path, seconds):
    """The history's lock, held by this program as Rust holds it, for so many seconds."""
    file = open(path, 'r+b')
    over = (ctypes.c_void_p * 4)()
    big = ctypes.c_uint32(0xffffffff)
    handle = ctypes.c_void_p(msvcrt.get_osfhandle(file.fileno()))
    assert ctypes.windll.kernel32.LockFileEx(handle, 2, 0, big, big, ctypes.byref(over))
    thread = threading.Timer(seconds, file.close)
    thread.start()
    return thread


SHELL = {'id': 'shell', 'label': 'the shell', 'kind': 'other',
         'region': {'kind': 'ellipse', 'center': [0.5, 0.5], 'radius': [0.2, 0.2]}}
ME = {'author': 'agent r', 'why': 'to see'}


def off():
    """The same work in the build that is replaced and in this one with the setting off."""
    seen = {}
    for name, exe in (('replaced', OLD), ('this', NEW)):
        room = Room(f'off-{name}')
        # A history beside the photograph, which neither may read or touch.
        if name == 'this':
            room.lines.write_bytes(b'{"n":0,"do":"begin","this is":"not a history at all"}\n')
            foreign = room.lines.read_bytes()
        said, exports = [], {}
        with Desk(room, exe, False) as d:
            for op, fields in (
                    ('set_adjustments', {'adjustments': {'exposure': 0.3, 'contrast': 11.0}}),
                    ('set_adjustments', {'adjustments': {'exposure': -0.2, 'shadows': 20.0}}),
                    ('set_relief', {'strength': 0.4}),
                    ('undo', {}), ('undo', {}), ('redo', {}),
                    ('set_adjustments', {'adjustments': {'tint': 5.0}}), ('undo', {}), ('undo', {}),
                    ('undo', {}), ('undo', {}), ('redo', {}), ('redo', {}),
                    # Since the second read: a region, a slider in it, away and back, and a version by name.
                    ('annotate', {'annotation': SHELL}),
                    ('set_adjustments', {'adjustments': {'exposure': 0.8}, 'region_id': 'shell'}),
                    ('set_key_area', {'region_id': 'shell', 'choice': 'keep'}), ('undo', {}),
                    ('save_edit_version', {'name': 'one'}), ('remove_annotation', {'id': 'shell'}), ('undo', {})):
                got = d.do(op, **fields)
                s = d.snap()
                said.append((op, bool(got.get('error')), json.dumps(s['development'], sort_keys=True)))
            time.sleep(2)
            for fmt in ('png', 'tiff'):
                got = d.do('export', file_name=f'made.{fmt}', format=fmt)
                if got.get('error'):
                    say(f'{name}: export {fmt}', got['error'])
                end = time.time() + 60
                while time.time() < end and not (room.run / f'made.{fmt}').exists():
                    time.sleep(.2)
                time.sleep(4)
            keys = sorted(d.snap())
        for p in sorted((d.state / 'library').rglob('made.*')) + sorted(room.run.rglob('made.*')):
            if p.is_file() and p.suffix in ('.png', '.tiff'):
                exports[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        files = room.files()
        if name == 'this':
            say('a foreign history file beside it is byte for byte as it was', files.pop(room.lines.name) == foreign)
        seen[name] = (said, files, exports, keys)
        say(f'{name}: files', {k: hashlib.sha256(v).hexdigest()[:16] for k, v in files.items()})
        say(f'{name}: exports', exports)
        say(f'{name}: refused', [op for op, bad, _ in said if bad])
    a, b = seen['replaced'], seen['this']
    say('the same settings after each of the', f'{len(a[0])} commands: {a[0] == b[0]}')
    say('the same files, byte for byte', a[1] == b[1])
    say('the same exports, byte for byte', a[2] == b[2] and len(a[2]) == 2)
    say('the same names in the snapshot', a[3] == b[3])


def masters():
    """A folder as a render leaves it: result.tiff to look at, and the scene-linear master.tiff. Merged again, and
    taken back. Is the picture that comes back the one that was there?"""
    room = Room('masters')
    y, x = np.mgrid[:600, :900].astype('f4')
    light = np.clip(1 - np.hypot((x - 450) / 260, (y - 300) / 170) ** 2, 0, 1) * (.8 + .2 * np.sin(x / 7))

    def render(strength):
        linear = np.stack([light * .30, light * .22, light * .12], -1).astype('f4') * strength + 1e-3
        tifffile.imwrite(room.run / 'master.tiff', linear, photometric='rgb', metadata=None,
                         description="Strehl scene-linear master v1; RGB32Float; BT.709 primaries; D65; linear transfer; unclipped pre-tone values; 1.0 is sensor-normalized reference white.")
        shown = np.clip(linear, 0, 1) ** (1 / 2.2) * 65535
        tifffile.imwrite(room.run / 'result.tiff', shown.astype('u2'), photometric='rgb', compression='deflate')
    render(1.0)
    seen = {}

    def export(d, name):
        end = time.time() + 40
        while (got := d.do('export', ME, file_name=f'{name}.tiff', format='tiff')).get('error') and time.time() < end:
            time.sleep(1)
        say(f'an agent exports, {name}', got.get('error') or 'done')
        if got.get('error'):
            say('the desktop', {k: v for k, v in d.snap().items() if 'error' in k or 'notice' in k})
        while time.time() < end and not (found := sorted(room.dir.rglob(f'{name}.tiff'))):
            time.sleep(.3)
        time.sleep(3)
        seen[name] = tifffile.imread(found[0]).astype('f4')
        say(f'  {name}: middle {seen[name][300, 450].tolist()}, mean {seen[name].mean():.0f}')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.5, 'contrast': 10.0})
        export(d, 'before')
    for name in ('result', 'master'):
        (room.run / f'{name}-before.tiff').write_bytes((room.run / f'{name}.tiff').read_bytes())
    render(0.5)
    now = room.bench('settings', True)
    end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
    got = room.bench('merged again', True, **end)
    say('the person says that it is the same one', got.get('refused') or got['done']['lines'])
    with Desk(room, NEW, True) as d:
        export(d, 'merged-again')
        now = room.bench('settings', True)
        back = room.bench('undo', True, number=got['done']['lines'][0], seen=now['last'], seen_check=now['check'])
        say('the person takes it back', back.get('refused') or 'done')
        time.sleep(3)
        say('the window says', d.snap()['history'].get('of_the_picture'))
        export(d, 'taken-back')
    a, b = seen['before'], seen['taken-back']
    say('the picture taken back against the one before the merge', f'the same: {np.array_equal(a, b)}; '
        f'largest difference {np.abs(a - b).max():.0f} of 65535, mean {np.abs(a - b).mean():.0f}')


def words():
    """What is asked of an agent, and what it is told."""
    room = Room('words')
    with Desk(room, NEW, False) as d:
        say('off, switch_step', d.do('switch_step', ME, step=1, on=False).get('error'))
        say('off, signed', d.do('set_adjustments', ME, adjustments={'exposure': 0.1}).get('error') or 'done')
    room = Room('words-on')
    with Desk(room, NEW, True) as d:
        for who in ('the person', 'Strehl', '  ', 'agent r\nthe person', 'x' * 121):
            got = d.do('set_adjustments', {'author': who}, adjustments={'exposure': 0.5})
            say(f'signed {who[:24]!r}', got.get('error') or 'done')
            say('  exposure', d.look()['exposure'])
        got = d.do('create_project', {}, name='P')
        say('a command that touches no photograph, unsigned', got.get('error', '')[:60])
        say('and signed', d.do('create_project', ME, name='P').get('error') or 'done')


def two():
    """A desktop and a bench on one file, both at work."""
    room = Room('two')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.5})

        def agent(slider, by):
            for i in range(30):
                room.step(by=by, **{slider: float(i + 1)})
        hands = [threading.Thread(target=agent, args=a) for a in (('tint', 'one'), ('shadows', 'two'))]
        [h.start() for h in hands]
        told = []
        while any(h.is_alive() for h in hands):
            # It names only what it changes, laid over what the window shows.
            now = d.look() | {'contrast': float(len(told) + 1)}
            got = d.do('set_adjustments', ME, adjustments=now)
            told.append(got.get('error'))
        [h.join() for h in hands]
        time.sleep(4)
        shown = d.look()
        snap = d.snap()['history']
        say('commands of the desktop', f'{len(told)}, errors {sorted({t for t in told if t})}')
        say('the window shows', {k: shown[k] for k in ('exposure', 'contrast', 'tint', 'shadows')})
        say('note, noticed', (snap['note'], snap['noticed']))
    now = room.bench('settings')
    say('the lines give', {k: now['settings']['global'][k] for k in ('exposure', 'contrast', 'tint', 'shadows')})
    say('the file gives', {k: json.loads(room.edits.read_text())['global'][k] for k in ('exposure', 'contrast', 'tint', 'shadows')})
    lines = [json.loads(l) for l in room.lines.read_text('utf-8').splitlines()]
    program = [l for l in lines if l['do'] == 'step' and l['by']['kind'] == 'program']
    say('lines', f'{len(lines)}, numbers whole {[l["n"] for l in lines] == list(range(len(lines)))}, '
        f'steps of the bench {sum(l["by"].get("name") in ("one", "two") for l in lines)}, false steps of nobody {len(program)}, '
        f'saved {sum(l["do"] == "saved" for l in lines)}')
    switched = [l for l in lines if l['do'] == 'undo']
    say('steps set aside', [l['why'] for l in switched][:3])


def lock():
    """Another program holds the lock: does the window's own thread stand still?"""
    room = Room('lock')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.5})
        time.sleep(2)
        for seconds in (0, 6):
            looks, stop = [], threading.Event()

            def look():
                while not stop.is_set():
                    begun = time.time()
                    d.ctl('status')
                    d.snap()
                    looks.append(time.time() - begun)
            thread = threading.Thread(target=look)
            timer = held(room.lines, seconds) if seconds else None
            thread.start()
            time.sleep(.7)
            begun = time.time()
            got = d.do('set_adjustments', ME, adjustments={'contrast': 3.0 + seconds})
            took = time.time() - begun
            time.sleep(1)
            stop.set()
            thread.join()
            if timer:
                timer.join()
            looks.sort()
            say(f'lock held {seconds} s: the command took {took:.1f} s', got.get('error') or 'done')
            say(f'   a snapshot meanwhile took', f'{looks[0]:.2f} s at best, {looks[-1]:.2f} s at worst')
            time.sleep(3)
            say('   it came after all', d.look()['contrast'] == 3.0 + seconds)


def growth():
    """A desktop left open while an agent works at the pace of a person who looks at each step."""
    room = Room('growth')
    with Desk(room, NEW, True) as d:
        for i in range(70):
            room.step(tint=(i % 9) + 1.0)
            time.sleep(1.2 if i % 2 else .1)
        time.sleep(4)
    lines = [json.loads(l) for l in room.lines.read_text('utf-8').splitlines()]
    saved = [l for l in room.lines.read_text('utf-8').splitlines() if '"do":"saved"' in l]
    say('lines', f'{len(lines)}, saved {len(saved)}, their bytes {sum(map(len, saved))} of {room.lines.stat().st_size}')
    say('the longest saved line', max(saved, key=len))
    # Another desktop beside it: do two of them answer each other for ever?
    before = room.lines.stat().st_size
    with Desk(room, NEW, True) as a, Desk(room, NEW, True) as b:
        room.step(tint=0.5)
        time.sleep(8)
        middle = room.lines.stat().st_size
        time.sleep(8)
        say('two desktops, one step: the file grew by', f'{middle - before} bytes, then by {room.lines.stat().st_size - middle}')
        say('both show it', (a.look()['tint'], b.look()['tint']))


def older():
    """The replaced build, which knows of no history, beside this one, both open on the photograph."""
    room = Room('older')
    with Desk(room, NEW, True) as new, Desk(room, OLD, False) as old:
        new.do('set_adjustments', ME, adjustments=new.look() | {'contrast': 5.0})
        time.sleep(3)
        say('this build set contrast 5; the older one shows', old.look()['contrast'])
        got = old.do('set_adjustments', None, adjustments=old.look() | {'exposure': 0.7})
        time.sleep(3)
        s = old.snap()
        say('the older one sets exposure 0.7', got.get('error') or 'done')
        say('   its error', s['development_error'] if 'development_error' in s else s.get('error'))
        file = json.loads(room.edits.read_text())['global']
        say('the file has', (file['exposure'], file['contrast']))
        g = new.look()
        say('this build shows', (g['exposure'], g['contrast']))
        got = new.do('set_adjustments', ME, adjustments=new.look() | {'shadows': 9.0})
        time.sleep(3)
        s = new.snap()
        say('this build sets shadows 9', got.get('error') or 'done')
        say('   its error', s.get('error'))
        file = json.loads(room.edits.read_text())['global']
        say('the file has', (file['exposure'], file['contrast'], file['shadows']))
    with Desk(room, NEW, True) as new:
        g, h = new.look(), new.snap()['history']
        say('opened again, this build shows', (g['exposure'], g['contrast'], g['shadows']))
        for row in h['steps']:
            say(f'   {row["n"]} {row["by"]}', f'{row["says"]}{"" if row["on"] else " OFF"}')
    # One after the other, as the owner would: this build, then the installed one, then this one.
    room = Room('older-in-turn')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments=d.look() | {'contrast': 5.0})
        time.sleep(2)
    kept = room.lines.read_bytes()
    with Desk(room, OLD, False) as d:
        d.do('set_adjustments', None, adjustments=d.look() | {'exposure': 0.7})
        time.sleep(2)
    say('in turn: the older build left the history alone', room.lines.read_bytes() == kept)
    with Desk(room, NEW, True) as d:
        g = d.look()
        say('   this build shows', (g['exposure'], g['contrast']))
        for row in d.snap()['history']['steps']:
            say(f'   {row["n"]} {row["by"]}', f'{row["says"]}{"" if row["on"] else " OFF"}')


def pictures():
    """The list as a person meets it: many steps, long words, a light window, a photograph rendered again."""
    room = Room('pictures')
    room.step(True, exposure=0.25)
    room.step(contrast=8.0, by='a very long name of an agent that works on the legs')
    for i in range(24):
        room.step(bool(i % 3 == 0), tint=float(i % 7) - 3)
    now = room.bench('report')
    end = {'seen': now['last'], 'seen_check': now['check']}
    room.bench('undo', True, number=2, why='the wing cases went flat and the pits lost their light', **end)
    now = room.bench('report')
    end = {'seen': now['last'], 'seen_check': now['check']}
    room.bench('undo', True, **end)

    def shot(name, *more, size='1440x940'):
        state = room.dir / f'state/{name}'
        env = room.env(True, state)
        Desk(room, NEW, True)                       # writes the catalog and settings of its own; starts nothing
        catalog = room.dir / f'state/{room.n}'
        r = subprocess.run([sys.executable, '-I', str(CTL), '--exe', str(NEW), 'screenshot', '--open-run', str(room.run),
                            '--catalog', str(catalog / 'projects.json'), '--capture-settings', str(catalog / 'capture.json'),
                            '--output-dir', str(catalog / 'library'), '--route', 'develop', '--size', size, '--png',
                            str(OUT / f'{name}.png'), *more], capture_output=True, text=True, env=env)
        say(name, r.returncode or 'done')
        if r.returncode:
            print(r.stdout[-600:], r.stderr[-600:])
    shot('list', '--overlay', 'develop-steps')
    shot('list-light', '--overlay', 'develop-steps', '--theme', 'lightbox')
    shot('list-small', '--overlay', 'develop-steps', size='1100x700')
    picture = tifffile.imread(room.run / 'result.tiff')
    tifffile.imwrite(room.run / 'result.tiff', picture // 2, photometric='rgb')
    shot('rendered-again', '--overlay', 'develop-steps')
    shot('rendered-again-adjust')


for part in PARTS:
    print(f'\n--- {part}: {globals()[part].__doc__.splitlines()[0]}', flush=True)
    globals()[part]()
