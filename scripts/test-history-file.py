"""The history's file, read and written by a second hand: python scripts/test-history-file.py, with BENCH_HISTORY naming a
built strehl-history. The desktop and the bench use one model, in Rust. Here is another, in plain Python and only for
this test, written from the form of a line in experiments/agent-toolbox-build/p2a/README.md. So a change of the form
that both sides of one model would share is found. Python and Rust add to one file in turn, and must agree on every
setting, byte for byte in JSON text with sorted names: the settings file and its four side files in one, as the export
reads them. With BENCH_HISTORY_BEFORE naming a strehl-history of format 1, as part a and part b first had it, the
last class shows that it refuses what it would read wrong. `python scripts/test-history-file.py add <edits> <slider> <n>` is one of the programs of the last check.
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


def said(lines):
    """The settings that the file beside the history held, by the last line that speaks of it."""
    for line in reversed(lines):
        pins, another = line.get('pins'), line['by'] == {'kind': 'program', 'name': 'a build without a history'}
        if line['do'] == 'saved' or (line['do'] == 'step' and another):
            inside = [one for one in lines if one['do'] == 'step' and any(a <= one['n'] <= b for a, b in pins or [])]
            return lay([lines[0], *inside, *([line] if another else [])])
        if line['do'] in ('step', 'undo') and pins:
            return lay(lines[:pins[0][1] + 1])
    return lay(lines[:1])


def spoken(edits, lines):
    """What a step or an undo has to say of the settings file, for whoever wrote it said nothing: format 2."""
    there = bytes_of(json.loads(edits.read_text('utf-8')))
    if there == bytes_of(said(lines)):
        return {}
    for n in reversed(range(len(lines))):
        if bytes_of(lay(lines[:n + 1])) == there:
            return {'needs': 2, 'pins': [[n, n]]}
    raise AssertionError('another Strehl was there')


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


def slide(path, slider, value, edits=None):
    def change(lines):
        return (spoken(edits, lines) if edits else {}) | {'changes': [{'at': f'/global/{slider}', 'was': lay(lines)['global'][slider], 'now': value}]}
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


class Room(unittest.TestCase):
    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.folder = pathlib.Path(room.name)
        self.edits, self.path = self.folder / 'made.strehl-edits.json', self.folder / 'made.strehl-history.jsonl'
        self.edits.write_text(json.dumps(PLAIN | {'regions': [SHELL]}), 'utf-8')

    def agree(self, noticed=()):
        """Both read the same lines and give the same settings, to the byte."""
        lines = read(self.path.read_text('utf-8'))
        got = rust(self.edits, 'settings')
        self.assertEqual((got['last'], got['check'], got['noticed'], got['read_only']),
                         (lines[-1]['n'], lines[-1]['check'], list(noticed), None))
        self.assertEqual(bytes_of(lay(lines)), bytes_of(got['settings']))
        return lines

    def turns(self, n=12):
        """Rust and Python in turns; after each the settings file is written and nobody says so, as a window does."""
        for i in range(n):
            if i % 5 == 4:
                rust(self.edits, 'undo', person=True)
            elif i % 2:
                slide(self.path, 'tint', i / 2, self.edits)
            else:
                rust_step(self.edits, person=True, contrast=1.0 + i)
            self.edits.write_text(json.dumps(rust(self.edits, 'settings')['settings']), 'utf-8')


class TwoWriters(Room):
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

    def test_a_move_speaks_of_the_settings_file(self):
        """Format 2: no line for a save. Each writer's next move says what the file held, and the other reads it."""
        self.turns()
        lines = self.agree()
        self.assertEqual(len(lines), 13, 'a line for each move and none for a save')
        self.assertEqual({line['do'] for line in lines[1:]}, {'step', 'undo'})
        for i, line in enumerate(lines[2:], 2):
            self.assertEqual((line['pins'], line['needs']), ([[i - 1, i - 1]], 2))
            self.assertEqual(bytes_of(said(lines[:i + 1])), bytes_of(lay(lines[:i])))

    def test_a_file_of_before(self):
        """Lines as format 1 wrote them in a running desktop, with 'saved' lines and their many ranges: read, and
        gone on with. The settings file is what the last such line says."""
        old = pathlib.Path(__file__).parents[1] / 'experiments/agent-toolbox-build/p2b/written-before.jsonl'
        self.path.write_bytes(old.read_bytes())
        lines = read(old.read_text('utf-8'))
        self.assertGreater(sum(len(line.get('pins', [])) for line in lines), 60)
        self.edits.write_text(json.dumps(said(lines)), 'utf-8')
        alone = ['result.tiff, the photograph it belongs to, is not beside it']
        self.assertEqual(self.agree(alone), lines)
        self.assertEqual(rust_step(self.edits, person=True, tint=3.25)['found'], None)
        last = self.agree(alone)[-1]
        self.assertEqual((last['do'], 'pins' in last, 'needs' in last), ('step', False, False))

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


@unittest.skipUnless(os.environ.get('BENCH_HISTORY_BEFORE'), 'BENCH_HISTORY_BEFORE names no program of format 1')
class ProgramOfBefore(Room):
    """A build of part a, or of part b as it was merged first, at a file of format 2."""

    def older(self, call, **ask):
        now = os.environ['BENCH_HISTORY']
        os.environ['BENCH_HISTORY'] = os.environ['BENCH_HISTORY_BEFORE']
        try:
            return rust(self.edits, call, **ask)
        finally:
            os.environ['BENCH_HISTORY'] = now

    def test_it_reads_right_or_refuses_by_name(self):
        """The history cut after each of its lines, and in the file each state that a stop could have left there."""
        self.turns()
        whole = self.path.read_text('utf-8').splitlines(keepends=True)
        lines, refused, right = read(''.join(whole)), 0, 0
        for n in range(1, len(whole)):
            for held in (n - 1, n):
                text = ''.join(whole[:n + 1])
                self.path.write_text(text, 'utf-8', newline='')
                self.edits.write_text(json.dumps(lay(lines[:held + 1])), 'utf-8')
                got = self.older('settings')
                with self.subTest(lines=n, held=held):
                    if any(line.get('needs', 1) > 1 for line in lines[1:n + 1]):
                        self.assertIn('a newer Strehl wrote line 2', str(got.get('refused') or got['read_only']))
                        self.assertIn('a newer Strehl wrote line 2', self.older('begin')['refused'])
                        self.assertEqual(self.path.read_text('utf-8'), text, 'nothing was added')
                        refused += 1
                    else:
                        self.assertEqual((got['found'], got['read_only']), (None, None))
                        self.assertEqual(bytes_of(got['settings']), bytes_of(lay(lines[:n + 1])))
                        right += 1
        self.assertEqual((right, refused), (2, 22))
        # What fails it: the same lines without the word. The old program takes the file for another hand's work.
        body, texts = None, []
        for line in lines:
            line = {k: v for k, v in line.items() if k not in ('check', 'prev', 'needs')} | (
                {'needs': 1} if line['n'] == 0 else {}) | ({'prev': body} if body else {})
            one = json.dumps(line, separators=(',', ':'), ensure_ascii=False)[:-1]
            body = check(one)
            texts.append(f'{one},"check":"{body}"}}\n')
        self.edits.write_text(json.dumps(lay(lines[:-1])), 'utf-8')
        self.path.write_text(''.join(texts), 'utf-8', newline='')
        self.assertIsNotNone(self.older('settings')['found'], 'a wrong state, in silence')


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
