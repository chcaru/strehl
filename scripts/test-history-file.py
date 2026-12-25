"""The history's file, read and written by a second hand: python scripts/test-history-file.py, with BENCH_HISTORY naming a
built strehl-history. The desktop and the bench use one model, in Rust. Here is another, in plain Python and only for
this test, written from the form of a line in experiments/agent-toolbox-build/p2a/README.md. So a change of the form
that both sides of one model would share is found. Python and Rust add to one file in turn, and must agree on every
setting, byte for byte in JSON text with sorted names: the settings file and its four side files in one, as the export
reads them. `python scripts/test-history-file.py add <edits> <slider> <n>` is one of the programs of the last check.
"""
import copy
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

LISTS = ('regions', 'spatial', 'heals', 'ground_spots', 'key_areas')
OWN = {'regions': 'id', 'spatial': 'target_region', 'key_areas': 'region'}
SLIDERS = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'vibrance', 'saturation', 'temperature',
           'tint')
PLAIN = {'version': 1, 'global': {k: 0.0 for k in SLIDERS}, 'regions': [],
         'hdr': {'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}}
SHELL = {'id': 'shell', 'name': 'shell', 'note': '', 'feather': 0.25, 'enabled': True, 'adjustments': PLAIN['global'],
         'shape': {'kind': 'ellipse', 'center': [0.5, 0.5], 'radius': [0.25, 0.25]}}
# As Rust writes it: a cover that is on does not say so.
COVER = {'center': [0.25, 0.5], 'radius': [0.125, 0.125], 'source_offset': [0.25, 0.0]}


class Spoilt(Exception):
    """A line that is not as it was written, by its number."""


# ---- a history in plain Python ----

def check(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def read(text):
    """The lines of a file, each checked against its own text and against the line before it."""
    lines, before = [], None
    for i, one in enumerate(text.splitlines()):
        body, mark, end = one.rpartition(',"check":"')
        if not mark or end != check(body) + '"}':
            raise Spoilt(f'line {i}')
        line = json.loads(one)
        if line['n'] != i or line.get('prev') != before:
            raise Spoilt(f'line {i}')
        lines.append(line)
        before = line['check']
    return lines


def on(lines):
    """The steps that count: those that no undo names which counts itself."""
    off, steps = set(), []
    for line in reversed(lines):
        if line['n'] in off:
            continue
        if line['do'] == 'undo':
            off.update(line['of'])
        elif line['do'] == 'step':
            steps.insert(0, line)
    return steps


def named(what, items, n=0):
    keys = [f'{n}' if i == 0 else f'{n}.{i + 1}' for i in range(len(items))]
    return [[item[OWN[what]] if what in OWN else key, item] for key, item in zip(keys, items)]


def lay(lines):
    """The settings: the first ones, and every step that counts, in order."""
    whole = copy.deepcopy(lines[0]['settings'])
    lists = {what: named(what, whole.pop(what, [])) for what in LISTS}
    for change in (c for line in on(lines) for c in line.get('changes', [])):
        path = [name.replace('~1', '/').replace('~0', '~') for name in change['at'].split('/')[1:]]
        at = whole
        if path[0] in LISTS:
            items = lists[path[0]]
            if len(path) == 1:
                items.sort(key=lambda item: change['now'].index(item[0]))
                continue
            here = next((item for item in items if item[0] == path[1]), None)
            if len(path) == 2:
                if 'now' not in change:
                    items[:] = [item for item in items if item[0] != path[1]]
                elif here:
                    here[1] = copy.deepcopy(change['now'])
                else:
                    items.append([path[1], copy.deepcopy(change['now'])])
                continue
            if here is None:
                continue                            # the step waits
            at, path = here[1], path[2:]
        for name in path[:-1]:
            at = at[name]
        if 'now' in change:
            at[path[-1]] = copy.deepcopy(change['now'])
        else:
            at.pop(path[-1], None)
    return whole | {what: [item for _, item in items] for what, items in lists.items() if items or what == 'regions'}


def bytes_of(settings):
    return json.dumps(settings, sort_keys=True, separators=(',', ':')).encode('utf-8')


class Held:
    """The file, held as Rust holds it: LockFileEx over all of it on Windows, flock elsewhere."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.file = open(self.path, 'r+b')
        if os.name == 'nt':
            import ctypes
            import msvcrt
            self.all = (ctypes.c_void_p * 4)()
            self.handle = ctypes.c_void_p(msvcrt.get_osfhandle(self.file.fileno()))
            big = ctypes.c_uint32(0xffffffff)
            assert ctypes.windll.kernel32.LockFileEx(self.handle, 2, 0, big, big, ctypes.byref(self.all))
        else:
            import fcntl
            fcntl.flock(self.file, fcntl.LOCK_EX)
        return self.file

    def __exit__(self, *_):
        self.file.close()                           # which lets go of it


def add(path, do, by=None, made=None, **rest):
    """One line more, after reading what others added. `made(lines)` gives what of it depends on them."""
    with Held(path) as file:
        text = file.read().decode('utf-8')
        lines = read(text)
        rest |= made(lines) if made else {}
        line = {'n': len(lines), 'at': int(time.time()), 'by': by or {'kind': 'agent', 'name': 'plain python'},
                'do': do} | rest | {'prev': lines[-1]['check']}
        body = json.dumps(line, separators=(',', ':'), ensure_ascii=False)[:-1]
        file.write(f'{body},"check":"{check(body)}"}}\n'.encode('utf-8'))
        file.flush()
        os.fsync(file.fileno())
    return line['n']


def slide(path, slider, value):
    def change(lines):
        return {'changes': [{'at': f'/global/{slider}', 'was': lay(lines)['global'][slider], 'now': value}]}
    return add(path, 'step', kind='settings', marks=['toned'], made=change)


# ---- the model in Rust ----

def rust(edits, call, person=False, **ask):
    program = os.environ.get('BENCH_HISTORY')
    if not program:
        raise SystemExit('name a built strehl-history in BENCH_HISTORY')
    run = subprocess.run([program, *(['--person'] if person else [])], text=True, encoding='utf-8', capture_output=True,
                         input=json.dumps({'call': call, 'edits': str(edits)} | ask))
    return json.loads(run.stdout)


def rust_step(edits, person=False, **sliders):
    now = rust(edits, 'begin', person)
    whole = copy.deepcopy(now['settings'])
    whole['global'] |= sliders
    seen = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
    return rust(edits, 'step', person, settings=whole, **seen)


class TwoWriters(unittest.TestCase):
    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.folder = pathlib.Path(room.name)
        self.edits, self.path = self.folder / 'made.strehl-edits.json', self.folder / 'made.strehl-history.jsonl'
        self.edits.write_text(json.dumps(PLAIN | {'regions': [SHELL]}), 'utf-8')

    def agree(self):
        """Both read the same lines and give the same settings, to the byte."""
        lines = read(self.path.read_text('utf-8'))
        got = rust(self.edits, 'settings')
        self.assertEqual((got['last'], got['check'], got['noticed'], got['read_only']),
                         (lines[-1]['n'], lines[-1]['check'], [], None))
        self.assertEqual(bytes_of(lay(lines)), bytes_of(got['settings']))
        return lines

    def test_in_turns(self):
        """Rust begins, then each adds what the other must read: sliders, a region's slider, a cover, an undo, an undo
        of an undo, a region taken away, an order."""
        rust_step(self.edits, person=True, exposure=-0.25)
        self.agree()
        self.assertEqual(slide(self.path, 'contrast', 12.5), 2)
        self.agree()
        rust_step(self.edits, shadows=30.0)
        add(self.path, 'step', kind='settings', name='the shell', marks=['toned'],
            changes=[{'at': '/regions/shell/adjustments/blacks', 'was': 0.0, 'now': -8.0}])
        cover = add(self.path, 'step', kind='settings', name='crumb \u201cone\u201d', marks=['drawn'],
                    changes=[{'at': '/heals/5', 'now': COVER}])
        self.assertEqual(cover, 5)
        lines = self.agree()
        self.assertEqual(lay(lines)['heals'], [COVER])
        undone = rust(self.edits, 'undo', person=True, number=2)
        self.assertEqual(undone['done']['took'], [2])
        self.assertEqual(lay(self.agree())['global']['contrast'], 0.0)
        add(self.path, 'undo', by={'kind': 'person', 'name': 'the person'}, of=[6])
        self.assertEqual(lay(self.agree())['global']['contrast'], 12.5)
        add(self.path, 'step', kind='settings', marks=['toned'],
            changes=[{'at': '/regions/legs', 'now': SHELL | {'id': 'legs', 'name': 'legs'}}])
        add(self.path, 'step', kind='settings', marks=['toned'],
            changes=[{'at': '/regions', 'was': ['shell', 'legs'], 'now': ['legs', 'shell']}])
        self.assertEqual([r['id'] for r in lay(self.agree())['regions']], ['legs', 'shell'])
        add(self.path, 'step', kind='settings', marks=['toned'], changes=[{'at': '/regions/shell', 'was': SHELL}])
        rust_step(self.edits, person=True, tint=4.0)
        lines = self.agree()
        self.assertEqual({(line['by']['kind']) for line in lines[1:]}, {'person', 'agent'})
        # The check can fail: a writer that forgets that an undo is itself taken back.
        wrong = lay([line for line in lines if line['do'] != 'undo' or line['n'] == 6])
        self.assertNotEqual(bytes_of(wrong), bytes_of(rust(self.edits, 'settings')['settings']))

    def test_python_begins(self):
        """A file that Python alone wrote, from its first line."""
        body = json.dumps({'n': 0, 'at': int(time.time()), 'by': {'kind': 'agent', 'name': 'plain python'}, 'do': 'begin',
                           'needs': 1, 'settings': PLAIN | {'regions': [SHELL]}}, separators=(',', ':'))[:-1]
        self.path.write_bytes(f'{body},"check":"{check(body)}"}}\n'.encode())
        slide(self.path, 'whites', 3.5)
        got = rust(self.edits, 'settings')
        self.assertEqual(bytes_of(lay(read(self.path.read_text('utf-8')))), bytes_of(got['settings']))
        self.assertEqual(got['noticed'], ['it does not say which photograph it belongs to'])

    def spoil(self, n, change):
        """The file with line `n` changed; the text of the others stays."""
        lines = self.path.read_text('utf-8').splitlines()
        lines[n] = change(lines[n])
        self.path.write_bytes(('\n'.join(lines) + '\n').encode('utf-8'))

    def test_a_spoilt_line(self):
        """Whoever spoils a line, the other names it. One that no longer reads shuts the history: nothing is added.
        One that reads and is changed is refused by Python, and named by Rust, which goes on: the file is its
        person's (part a, section 5)."""
        for n, whose in ((1, 'Rust'), (2, 'Python')):
            with self.subTest(whose):
                self.path.unlink(missing_ok=True)
                rust_step(self.edits, exposure=-0.25)
                slide(self.path, 'contrast', 12.5)
                rust_step(self.edits, shadows=30.0)
                whole = self.path.read_bytes()
                self.agree()
                self.spoil(n, lambda line: line[:len(line) // 2])
                with self.assertRaisesRegex(Spoilt, f'line {n}'):
                    slide(self.path, 'tint', 1.0)
                torn = self.path.read_bytes()
                self.assertIn(f'line {n} is damaged', rust(self.edits, 'begin')['refused'])
                self.assertEqual(self.path.read_bytes(), torn)
                self.path.write_bytes(whole)
                self.spoil(n, lambda line: line.replace('-0.25', '-0.5').replace('12.5', '13.5'))
                with self.assertRaisesRegex(Spoilt, f'line {n}'):
                    slide(self.path, 'tint', 1.0)
                self.assertEqual(rust(self.edits, 'settings')['noticed'],
                                 [f'line {n}: changed by hand after it was written'])
                self.path.write_bytes(whole)
                self.agree()                        # the same file, whole: nothing is said

    def test_a_line_of_a_later_strehl(self):
        """A place that this Strehl does not know is refused by the line's number."""
        rust_step(self.edits, exposure=-0.25)
        add(self.path, 'step', kind='settings', changes=[{'at': '/global/clarity', 'was': 0.0, 'now': 5.0}])
        self.assertIn('line 2 sets something that this Strehl does not know', rust(self.edits, 'begin')['refused'])

    def test_both_at_once(self):
        """Two programs of each kind add at the same time, and no line is lost or doubled."""
        rust_step(self.edits, exposure=-0.25)
        n, me = 25, [sys.executable, str(pathlib.Path(__file__).resolve()), 'add', str(self.edits)]
        hands = [subprocess.Popen([*me, slider, str(n)]) for slider in ('rust:contrast', 'shadows', 'rust:tint', 'whites')]
        self.assertEqual([hand.wait() for hand in hands], [0] * 4)
        lines = self.agree()
        self.assertEqual(len(lines), 2 + 4 * n)
        self.assertEqual(lay(lines)['global'] | {}, PLAIN['global'] | {
            'exposure': -0.25, 'contrast': n / 2, 'shadows': n / 2, 'tint': n / 2, 'whites': n / 2})


if __name__ == '__main__':
    if sys.argv[1:2] == ['add']:
        _, _, edits, slider, n = sys.argv
        for i in range(1, int(n) + 1):
            if slider.startswith('rust:'):
                assert 'done' in rust_step(edits, **{slider[5:]: i / 2})
            else:
                slide(pathlib.Path(edits).with_name('made.strehl-history.jsonl'), slider, i / 2)
    else:
        unittest.main(verbosity=2)
