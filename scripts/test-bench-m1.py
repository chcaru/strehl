"""The calls of step M1: peek, ask, asks, and offer as a page whose answer comes back through a chat.

Run: python scripts/test-bench-m1.py. The checks of experiments/agent-toolbox-build/m1/checks.md, on made things; each has an
input that makes it fail. What needs a strehl (BENCH_PROGRAM), the program of the history (BENCH_HISTORY), Node or a browser
says NOT RUN without it. With a strehl the set takes 3 GB of memory: where this PC has not that much, or this program may not have it, what
needs it says so and is skipped, for a failure must mean a fault. The browser is Edge, headless, with a profile folder made here, offline; no camera is touched.
"""
import ast
import base64
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2
import numpy as np
import psutil
from scipy import ndimage as nd
import tifffile

sys.path.insert(0, str(Path(__file__).resolve().parent))
STORE = tempfile.TemporaryDirectory(prefix='bench-m1-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
os.environ['BENCH_STORE'] = STORE.name
import bench                                                            # noqa: E402
from bench import page, painted                                         # noqa: E402
from bench import shots as few                                          # noqa: E402
PEEK = sys.modules['bench.peek']
PROGRAM, NODE = os.environ.get('BENCH_PROGRAM'), shutil.which('node')
HISTORY = os.environ.get('BENCH_HISTORY')
EDGE = Path(os.environ.get('ProgramFiles(x86)', 'none')) / 'Microsoft/Edge/Application/msedge.exe'
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
NEEDS = 3                               # GB, with a strehl: MEASURED, all that the set starts counted with it


def lacks(gb=NEEDS):
    """Why there is no room for so much, or ''. It is asked for once and given back: so a limit on this very program counts as well as what
    other programs took. As much again must be free besides."""
    free, got = psutil.virtual_memory().available / 2 ** 30, True
    if os.name == 'nt':
        import ctypes
        kernel = ctypes.WinDLL('kernel32')
        kernel.VirtualAlloc.restype, kernel.VirtualAlloc.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
        kernel.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32]
        at = kernel.VirtualAlloc(None, gb << 30, 0x3000, 4)     # promised, and never written to
        got = bool(at) and bool(kernel.VirtualFree(at, 0, 0x8000))
    if got and free >= 2 * gb:
        return ''
    return f'NOT RUN: no room. It takes {gb} GB of memory, and ' + (f'{free:.1f} are free, where {2 * gb} must be' if got else 'this program is not given that much')


LACKS = PROGRAM and lacks()
# It was looked at once, here. No test below is about the memory of this PC, and the 10 GB under which the bench ends a program are not theirs.
sys.modules['bench.pace'].available = sys.modules['bench.render'].available = lambda: 64.
needs_engine = unittest.skipIf(not PROGRAM or LACKS, LACKS or 'NOT RUN: BENCH_PROGRAM names no strehl')
needs_node = unittest.skipUnless(NODE, 'NOT RUN: no Node here')
needs_browser = unittest.skipIf(LACKS or not (PROGRAM and sync_playwright and EDGE.is_file()), LACKS or 'NOT RUN: no strehl, playwright or Edge')
SIZE = 6444, 8412                                       # the frame of a real picture of 54 million pixels
MARK = 'a1b2c3d4'
# What a page of the first form writes, word for word: out of the one that a person already has.
OLD = {'number': 1, 'mark': '7d9afcfb', 'size': [6444, 8412], 'letter': 'Offer 1: C', 'none': 'Offer 1: none\na little darker',
       'painted': 'Offer 1: C\na little darker\nPAINTED\n05YSN Z7V8E P35Q2 108X0 790GM G770R\nN604M 3M0ET 2QR1A TG76N 9G\nEND OF PAINTING',
       'strokes': [(False, 29, [(2478.4615, 2173.6615), (2610.6462, 2289.3231), (2808.9231, 2338.8923)]), (False, 29, [(3304.6154, 3330.2769)])]}


def quiet(f, *given, **named):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = f(*given, **named)
    return got, out.getvalue()


# ---- drawings of a hand, as a page gets them: a point every few pixels, a little unsteady ----

def hand(line, step=9.0, shake=1.5, seed=1):
    rng, line = np.random.default_rng(seed), np.asarray(line, float)
    long = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.arange(0, long[-1] + step, step)
    p = np.stack([np.interp(at, long, line[:, k]) for k in (0, 1)], 1)
    return (p + nd.gaussian_filter1d(rng.normal(0, shake * 3, p.shape), 3, axis=0)).tolist()


def drawings():
    t = np.linspace(0, 6, 200)
    leg = np.stack([1500 + 300 * t, 2000 + 260 * np.sin(t)], 1)
    rows = [(x, y) for k, y in enumerate(range(3300, 6700, 210)) for x in ((3500, 5400) if k % 2 else (5400, 3500))]
    return {'thin strokes': [(False, 12, hand(leg)), (False, 9, hand(leg + 340, seed=2)), (False, 14, hand([(900, 900), (1300, 2600)], seed=3))],
            'a dot on one eye': [(False, 21, [(2140.3, 1720.8)])],
            'a whole wing': [(False, 30, hand(rows, step=22, shake=4))],
            'off the edge': [(False, 26, hand([(300, 5000), (-260, 5400), (-90, 6100), (420, 6300)])),
                             (False, 26, hand([(6300, 8000), (6600, 8600)], seed=5))],
            'rubbed out in part': [(False, 29, hand([(2000, 4000), (3600, 4200), (2100, 4460)], step=15)),
                                   (True, 25, hand([(2700, 3700), (2900, 4900)], seed=6))]}


def chat(text, kind, seed=0):
    """What a chat does to a text."""
    rng = random.Random(seed)
    lines = text.split('\n')
    if kind == 'broken elsewhere':
        flat, out = ' '.join(lines), ''
        for i, c in enumerate(flat):
            out += c + ('\n' if rng.random() < .04 else '')
        return out
    if kind == 'spaces lost':
        return '\n'.join(re.sub(' ', '', q) if k and k < len(lines) - 1 else q for k, q in enumerate(lines))
    if kind == 'spaces doubled':
        return text.replace(' ', '\u00a0 ').replace('\n', '\r\n\r\n')
    if kind == 'quoted':
        return '\n'.join('> ' + q for q in lines)
    if kind == 'curled':
        return '\u201c' + text + '\u201d \u2014 \u2018here\u2019'
    if kind == 'small letters':
        return text.lower()
    if kind == 'words round it':
        return 'Here it is, I painted the bad place:\n' + text + '\nIs that enough? Tell me.'
    if kind == 'joined lines':
        return text.replace('\n', ' ')
    raise KeyError(kind)


CHATS = 'broken elsewhere', 'spaces lost', 'spaces doubled', 'quoted', 'curled', 'small letters', 'words round it', 'joined lines'


class APaintedAnswer(unittest.TestCase):
    """D1 to D4. The 0.02 is a share of what was painted."""

    @classmethod
    def setUpClass(cls):
        cls.all = {}
        for name, strokes in drawings().items():
            cls.all[name] = strokes, painted.drawn(strokes, SIZE), painted.pack(strokes, MARK, 'B', SIZE)

    def test_it_comes_back(self):                                                       # D1
        for name, (strokes, was, text) in self.all.items():
            letter, got = painted.unpack(text, MARK, SIZE)
            off = painted.apart(was, painted.drawn(got, SIZE))
            print(f'\n  {name}: off by {off:.4f} of what was painted, {was.mean():.5f} of the picture; {len(text)} signs, '
                  f'{len(text.splitlines())} lines', end='')
            self.assertEqual(letter, 'B')
            self.assertLessEqual(off, .02, name)
            self.assertLessEqual(max(map(len, text.splitlines())), 36)
            moved = [(rub, k, [(x + painted.radius(k) / 5, y) for x, y in p]) for rub, k, p in strokes]     # it can fail
            self.assertGreater(painted.apart(was, painted.drawn(moved, SIZE)), .02, name)
        self.assertGreater(painted.apart(self.all['thin strokes'][1], self.all['a whole wing'][1]), 1)

    def test_a_share_of_the_picture_would_let_a_lost_dot_pass(self):
        dot = self.all['a dot on one eye'][1]
        nothing = np.zeros_like(dot)
        self.assertLess(np.abs(dot - nothing).mean(), .02)                              # so that is no reading
        self.assertAlmostEqual(painted.apart(dot, nothing), 1)

    def test_through_a_chat(self):                                                      # D2
        for name, (_, _, text) in self.all.items():
            want = painted.unpack(text, MARK, SIZE)
            for kind in CHATS:
                self.assertEqual(painted.unpack(chat('Offer 3: B\n' + text, kind), MARK, SIZE), want, f'{name}, {kind}')
        text = self.all['thin strokes'][2]                                              # it can fail: read line by line
        plain = lambda t: [q for q in t.split('\n')[1:-1]]
        self.assertNotEqual(plain(text), plain(chat(text, 'broken elsewhere')))

    def test_a_spoiled_text_is_damaged_and_never_a_wrong_mask(self):                    # D3
        rng, wrong_without_a_sum, called = random.Random(4), 0, [0, 0]
        for name in ('thin strokes', 'rubbed out in part', 'a dot on one eye'):
            text = self.all[name][2]
            body = [i for i, c in enumerate(text) if c in painted.SIGNS and len(painted.BEGIN) < i < len(text) - len(painted.END)]
            lines = text.split('\n')
            for n in range(200):
                i, j = sorted(rng.sample(body, 2))
                other = rng.choice([c for c in painted.SIGNS if c != text[i]])
                spoiled = [text[:i] + other + text[i + 1:], text[:i] + text[i + 1:], text[:i]]
                if text[i] != text[j]:
                    spoiled.append(text[:i] + text[j] + text[i + 1:j] + text[i] + text[j + 1:])
                if len(lines) > 3:
                    k = rng.randrange(1, len(lines) - 1)
                    spoiled.append('\n'.join(lines[:k] + lines[k + 1:]))
                for t in spoiled:
                    try:
                        got = painted.unpack(t, MARK, SIZE)
                    except painted.Damaged:
                        called[0] += 1
                        continue
                    called[1] += 1
                    self.assertIsNone(got, 'a mask that nobody painted')
                    self.assertLess(len(re.sub(r'\W', '', t)), 40)                      # nothing of it is left to see
                bits = lambda t: re.sub(r'[\W_]', '', t[len(painted.BEGIN):-len(painted.END)])
                wrong_without_a_sum += bits(spoiled[0]) != bits(text)
        print(f'\n  spoiled: {called[0]} called damaged, {called[1]} read as words without a painting', end='')
        self.assertGreater(wrong_without_a_sum, 500)

    def test_the_first_or_the_last_line_lost(self):
        text = self.all['thin strokes'][2]
        for t in (text.split('\n', 1)[1], text.rsplit('\n', 1)[0], '\n'.join(text.split('\n')[1:-1])):
            with self.assertRaises(painted.Damaged):
                painted.unpack(t, MARK, SIZE)

    def test_a_page_of_the_first_form_is_still_read(self):
        letter, got = painted.unpack(OLD['painted'], OLD['mark'], OLD['size'])
        self.assertEqual((letter, [s.on for s in got]), ('C', ['C', 'C']))
        self.assertLessEqual(painted.apart(painted.drawn(OLD['strokes'], OLD['size']), painted.drawn(got, OLD['size'])), .02)
        with self.assertRaises(painted.Damaged):
            painted.unpack(OLD['painted'].replace('2QR1A', '2QR1B'), OLD['mark'], OLD['size'])

    def test_each_stroke_knows_its_version(self):
        strokes = [painted.Stroke(*s, on) for s, on in zip(self.all['thin strokes'][0], 'BCB')]
        _, got = painted.unpack(painted.pack(strokes, MARK, 'C', SIZE), MARK, SIZE)
        self.assertEqual([s.on for s in got], ['B', 'C', 'B'])

    def test_a_painting_of_another_offer(self):                                         # D4
        text = self.all['a dot on one eye'][2]
        with self.assertRaisesRegex(LookupError, 'another offer'):
            painted.unpack(text, '00000000', SIZE)
        with self.assertRaisesRegex(LookupError, 'the frame of the offer'):
            painted.unpack(text, MARK, (6444, 8411))
        self.assertEqual(painted.unpack(text)[0], 'B')                                  # nobody asked: it would pass

    def test_words_are_no_painting(self):
        for t in ('B', 'the one with the wing painted, over there', 'PAINTED it. END OF PAINTING', 'I painted 12345 dots', 'B, 10000 times',
                  'Painted, more or less, where the left wing meets the shield and a little beyond it'):
            self.assertIsNone(painted.unpack(t), t)

    @needs_node
    def test_the_page_packs_as_the_bench_reads(self):
        code = re.search(r"'use strict';(.*?)\nfunction start", page.HERE.read_text(encoding='utf-8'), re.S)[1]
        cases = [[{'rub': r, 'k': k, 'points': p} for r, k, p in s] for s, _, _ in self.all.values()]
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'cases.json').write_text(json.dumps(cases))
            (Path(d) / 'run.js').write_text(code + f'''
                const cases = JSON.parse(require('fs').readFileSync(process.argv[2]));
                console.log(JSON.stringify(cases.map(c => pack(c, '{MARK}', 'B', {list(SIZE)}))));''', encoding='utf-8')
            run = subprocess.run([NODE, str(Path(d) / 'run.js'), str(Path(d) / 'cases.json')], capture_output=True, text=True, check=True)
        for (name, (_, _, text)), other in zip(self.all.items(), json.loads(run.stdout)):
            self.assertEqual(other, text, name)


# ---- what leaves the house ----

def capture(path, dng=False):
    """A file as a camera writes it: a small picture first, the sensor's mosaic in a folder below it."""
    with tifffile.TiffWriter(path) as t:
        t.write(np.zeros((90, 60, 3), np.uint8), photometric='rgb', subifds=0 if dng else 1, subfiletype=0 if dng else 1,
                extratags=[(50706, 1, 4, (1, 4, 0, 0), True)] if dng else [(271, 2, 0, 'SONY', True)])
        if not dng:
            t.write(np.zeros((90, 60), np.uint16), photometric=32803, extratags=[(33421, 3, 2, (2, 2), True), (33422, 1, 4, (0, 1, 1, 2), True)])


def tagged(path, a):
    """A JPEG whose own tags tell the camera's number, a position and a path."""
    exif = b'Exif\0\0SerialNumber 04471234 N 48.85837 E 2.29448 C:\\Users\\somebody\\shots'
    data = cv2.imencode('.jpg', a[..., ::-1])[1].tobytes()
    path.write_bytes(data[:2] + b'\xff\xe1' + (len(exif) + 2).to_bytes(2, 'big') + exif + data[2:] + b'C:\\Users\\somebody behind the end')


@needs_engine
class WhatLeaves(unittest.TestCase):
    """C1 to C3, E1, E2, E4."""

    @classmethod
    def setUpClass(cls):
        cls.S, _ = quiet(bench.stack, 'made', author='the asker')
        cls.dir = Path(STORE.name) / 'handed over'       # not `files`: the bench keeps notes under that name, and nothing among shots
        cls.dir.mkdir(exist_ok=True)
        cls.pages = Path(STORE.name) / 'pages'                                            # no page goes where shots lie
        cls.pages.mkdir(exist_ok=True)

    def disk(self):
        return sorted(str(p) for p in Path(STORE.name).rglob('*') if 'offers' in p.parts or p.suffix == '.html')

    def test_a_capture_a_master_and_a_program_are_refused(self):                        # C1
        good = np.full((900, 600, 3), 90, np.uint8)
        files = {}
        for name in ('shot.arw', 'shot.tiff', 'shot.jpg'):
            capture(self.dir / name)
            files[name] = 'capture'
        for name in ('linear.dng', 'linear.png'):
            capture(self.dir / name, dng=True)
            files[name] = 'capture'
        for name, head in (('kept.straw', b'STRAW1\0\0' + bytes(99)), ('kept.tiff', b'STRAW1\0\0' + bytes(99)), ('strehl.exe', b'MZ' + bytes(99)),
                           ('strehl.png', b'MZ' + bytes(99)), ('strehl.jpg', b'\x7fELF' + bytes(99)), ('all.jpg', b'PK\x03\x04' + bytes(99))):
            (self.dir / name).write_bytes(head)
            files[name] = 'not a finished picture|program'
        tifffile.imwrite(self.dir / 'master.tiff', np.zeros((900, 600, 3), np.float32), photometric='rgb')
        shutil.copyfile(self.dir / 'master.tiff', self.dir / 'master.png')
        files |= {'master.tiff': 'a master', 'master.png': 'a master'}
        shot = next(p for p in sorted(Path(bench.made_stack().stack).iterdir()) if p.is_file() and p.stat().st_size > 1e6)
        for name, real in (('real-shot.tiff', shot), ('real-shot.jpg', shot), ('real-program.jpg', PROGRAM)):    # and the things themselves
            shutil.copyfile(real, self.dir / name)
            files[name] = 'capture|not a|program|a master'
        before = self.disk()
        for name, words in files.items():
            for given in (self.dir / name, str(self.dir / name)):
                with self.assertRaisesRegex(ValueError, words, msg=name):
                    quiet(bench.offer, self.S, ['plain', given], ask='Which?', out=self.pages / 'no.html')
                with self.assertRaisesRegex(ValueError, words, msg=name):
                    quiet(bench.ask, self.S, 'What is this?', shows=given, out=self.pages / 'no.html')
        self.assertEqual(self.disk(), before)
        cv2.imwrite(str(self.dir / 'finished.png'), good)                               # and a finished one goes on
        quiet(bench.offer, self.S, ['plain', self.dir / 'finished.png'], ask='Which?', out=self.pages / 'yes.html')
        self.assertTrue((self.pages / 'yes.html').is_file())

    def test_no_path_no_folder_no_number_no_position(self):                             # C2
        S = copy.copy(self.S)
        S.entry = S.entry | {'path': 'Q:/shots/2031-04-05_1207-animal'}
        plants = {'C:\\Users\\somebody\\a.tiff': 'path', 'see /home/somebody/x': 'path', '\\\\nas\\shots\\x': 'path', 'DSC01234 is best': 'shot',
                  '2031-04-05_1207-animal': 'folder', 'camera 04471234': 'serial', '48.85837 N, 2.29448 E': 'position', '48° north': 'position',
                  'https://example.org/x': 'address|path', 'me@example.org': 'address',
                  '2031-04-05': 'day', '5 April 2031': 'day', 'A7X-55-012-34': 'serial', 'lens 55-012-34': 'serial',
                  '51 deg 28 min north': 'position', 'example.com/x': 'address'}
        before = self.disk()
        for words, what in plants.items():
            for given in (dict(ask=f'Which? {words}'), dict(ask='Which?', paint=f'paint {words}')):
                with self.assertRaisesRegex(ValueError, what, msg=words):
                    quiet(bench.offer, S, ['plain', bench.develop(self.S, {'exposure': .3})], out=self.pages / 'no.html', **given)
            with self.assertRaisesRegex(ValueError, what, msg=words):
                quiet(bench.ask, S, f'Is it dirt? {words}', out=self.pages / 'no.html')
            p = bench.develop(self.S, {'exposure': .3})
            p.name = words
            with self.assertRaisesRegex(ValueError, what, msg=words):
                quiet(bench.offer, S, ['plain', p], ask='Which?', out=self.pages / 'no.html')
        self.assertEqual(self.disk(), before)
        for words in ('Turned by 8 degrees, or not?', 'At 2400 px, f/8 and 1/125 s: mix-2, or the 54 million pixel one?', 'B. or C, no. 3?'):
            page.check_words(S, question=words)                                         # and a question is not strangled
        tagged(self.dir / 'tagged.jpg', np.random.default_rng(1).integers(0, 200, (900, 600, 3), np.uint8))
        p = bench.develop(self.S, {'exposure': .3}, name='brighter')
        file = sys.modules['bench.develop'].Finished(self.dir / 'tagged.jpg', S)
        file.said += ' C:\\Users\\somebody'                                             # the note stays at home
        quiet(bench.offer, S, ['plain', p, file], ask='Which one?', out=self.pages / 'clean.html')
        text = (self.pages / 'clean.html').read_text(encoding='utf-8')
        blobs = b''.join(base64.b64decode(m) for m in re.findall(r'base64,([A-Za-z0-9+/=]+)', text))
        for secret in ('somebody', '04471234', '48.85837', 'SerialNumber', 'Exif', str(self.S.folder), 'made_by', STORE.name):
            self.assertNotIn(secret, text)
            self.assertNotIn(secret.encode(), blobs)
        self.assertEqual(re.findall(r'<figcaption>(.*?)</figcaption>', text), ['A, plain', 'B, brighter', 'C'])       # a file's name stays at home
        self.assertNotIn('tagged', text)
        row, said = quiet(bench.offer, S, ['plain', ('the warm one', self.dir / 'tagged.jpg')], ask='Which one?', out=self.pages / 'named.html')
        self.assertIn('>B, the warm one<', (self.pages / 'named.html').read_text(encoding='utf-8'))        # unless a word is given
        quiet(row.read, 'the warm one')
        self.assertEqual(row.chosen, 'the warm one')
        self.assertIn(b'04471234', (self.dir / 'tagged.jpg').read_bytes())              # it was there to be found

    def test_the_last_look_finds_what_got_past(self):                                   # C2, C3
        quiet(bench.offer, self.S, ['plain', bench.develop(self.S, {'exposure': .4})], ask='Which one?', out=self.pages / 'good.html')
        good = (self.pages / 'good.html').read_text(encoding='utf-8')
        page.proof(good, self.S)
        for plant in ('<!-- C:\\Users\\somebody -->', '<img src="https://example.org/a.png">', '<script>fetch("x")</script>', '<link rel=x>',
                      '<p>04471234</p>', '<a href="data:application/octet-stream;base64,TVqQ">x</a>'):
            with self.assertRaises(ValueError, msg=plant):
                page.proof(good.replace('</body>', plant + '</body>'), self.S)
        jpeg = re.search(r'base64,([A-Za-z0-9+/=]+)', good)[1]
        tagged(self.dir / 't.jpg', np.zeros((30, 30, 3), np.uint8))
        with self.assertRaisesRegex(ValueError, 'more than its pixels'):
            page.proof(good.replace(jpeg, base64.b64encode((self.dir / 't.jpg').read_bytes()).decode()), self.S)

    def test_without_its_script_it_still_asks(self):                                    # E4
        quiet(bench.offer, self.S, ['plain', bench.develop(self.S, {'exposure': .5}, name='bright')], ask='Which <one>?', out=self.pages / 'still.html')
        text = re.sub(r'<script>.*</script>', '', (self.pages / 'still.html').read_text(encoding='utf-8'), flags=re.S)
        self.assertIn('<h1>Which &lt;one&gt;?</h1>', text)
        self.assertEqual(re.findall(r'<figcaption>(.*?)</figcaption>', text), ['A, plain', 'B, bright'])
        self.assertIn('with one word: A or B', text)

    def test_a_page_is_never_written_over(self):
        (self.pages / 'there.html').write_text('mine')
        before = self.disk()
        for out in ('there.html', 'page.txt', 'nowhere/page.html'):
            with self.assertRaises((FileExistsError, ValueError, FileNotFoundError)):
                quiet(bench.offer, self.S, ['plain', bench.develop(self.S, {'exposure': .5})], ask='Which?', out=self.pages / out)
        with self.assertRaisesRegex(ValueError, 'no room|more than'):                    # E1: the room is looked at
            quiet(bench.offer, self.S, ['plain', bench.develop(self.S, {'exposure': .5})], ask='Which?', out=self.pages / 'tiny.html', mb=.03)
        self.assertEqual(self.disk(), before)


class ADayInWords(unittest.TestCase):
    """What page.check_words knows of a day with its year, and what it leaves alone. It needs no program."""

    def test_a_day_is_known_however_it_is_written(self):
        for day in ('24 December 2026', '24th December 2026', '24 december 2026', '24TH DEC 2026', 'the 24th of December 2026', '24. december 2026',
                    '24 of December, 2026', '24th  December\n2026', 'December 24th, 2026', 'december 24 2026', 'Dec. 24th 2026', '1st may 2026',
                    'December the 24th, 2026', 'Sept. 3rd, 2026', '2nd of June 2026', '24-Dec-2026', '24/dec/2026', '24.Dec.2026', '24_dec_2026',
                    '24Dec2026', '2026 December 24', '2026-Dec-24', '24.12.2026', '24. 12. 2026', '24/12/2026', '24 Dec., 2026', '24th Sept., 2026', '2026-12-24', '2026-12-4',
                    '2026/1/2', '2026. 12. 24'):
            for words in (day, f'Taken on {day}; is it better?', f'({day})'):
                with self.assertRaisesRegex(ValueError, 'holds a day', msg=words):
                    page.check_words(None, question=words)

    def test_a_question_with_numbers_in_it_is_none(self):
        for words in ('Are 3 marks 2000 px apart better?', 'Is the 2nd of 3 better, at 2000 px?', 'may 3 of 2000 stay?', '24 decks, 2026 px wide',
                      '1/2 or 3/4 of 2000 px?', '2000 x 1250 px', 'x 2000, y 1250', 'At 2000, may 3 stay?', 'a march of 12 to 2000 px',
                      'the 31st one at 1900 px', '8 or 12 decimals, 2000 px', 'version 2026',
                      '24 December', 'December 2026', '24/12/26'):                # and what the page says that it does not know
            page.check_words(None, question=words)


def grain(size, seed=0, lift=0):
    """Something with detail everywhere, as large as a real picture."""
    rng = np.random.default_rng(seed)
    tile = np.clip(nd.gaussian_filter(rng.normal(0, 60, (1024, 1024, 3)), (1, 1, 0)) * 3 + 80 + lift, 0, 255).astype(np.uint8)
    return np.tile(tile, (size[1] // 1024 + 1, size[0] // 1024 + 1, 1))[:size[1], :size[0]]


class TheWeight(unittest.TestCase):
    def test_a_large_picture_fits_and_its_places_are_true(self):                        # E1, E2, E3
        size = 3222, 4206
        base = grain(size)
        for many in (2, 3, 5):
            sides = [np.clip(base.astype(int) + 12 * k, 0, 255).astype(np.uint8) for k in range(many)]
            got, parts, shrink, loss = page.packed(sides, 1.5e6, [(1500, 2000), (400, 300)])
            self.assertLessEqual(sum(len(j) for s in got for j in s) * 4 / 3, 1.5e6)
            read = lambda j: cv2.imdecode(np.frombuffer(j, np.uint8), cv2.IMREAD_COLOR)[..., ::-1].astype(int)
            shapes = {tuple(read(j).shape for j in s) for s in got}
            self.assertEqual(len(shapes), 1)                                            # all alike: size, places
            tables = {tuple(j[j.index(b'\xff\xdb'):][:69] for j in s) for s in got}
            self.assertEqual(len(tables), 1)                                            # and quality
            for a, s in zip(sides, got):
                for (x, y, w, h), j in zip(parts, s[1:]):
                    off = np.abs(read(j) - a[y:y + h, x:x + w])
                    self.assertLessEqual(np.percentile(off, 99), loss)
                    aside = np.abs(read(j) - a[y:y + h, x + 1:x + w + 1])
                    self.assertGreater(np.percentile(aside, 99), loss)                  # one pixel aside is found out


# ---- the road of an answer ----

@needs_engine
class OneWord(unittest.TestCase):
    """B1 to B3, and a painted answer on disk."""

    def setUp(self):
        self.S, _ = quiet(bench.stack, 'made', author='the asker')
        self.dir = Path(tempfile.mkdtemp(dir=STORE.name))

    def offer(self, **more):
        return quiet(bench.offer, self.S, ['plain', bench.develop(self.S, {'exposure': .5}, name='bright')], ask='Which one?',
                     out=self.dir / 'page.html', **more)[0]

    def elsewhere(self):
        code = textwrap.dedent('''
            import sys, json; sys.path.insert(0, sys.argv[1])
            from bench import *
            row = asks(stack('made'))[-1]
            print(); print(json.dumps([row.answers[-1], row.chosen, row.open]))''')
        run = subprocess.run([sys.executable, '-c', code, str(Path(__file__).parent)], capture_output=True, check=True)
        return json.loads(run.stdout.decode('utf-8', 'replace').strip().splitlines()[-1])

    def test_a_word_is_on_disk_as_typed(self):                                          # B1
        for text, name in (('B', 'bright'), (' b.', 'bright'), ('Bright', 'bright'), ('Offer {n}: B', 'bright'), ('> Offer {n}: A\n> aber wärmer', 'plain')):
            row = self.offer()
            text = text.format(n=row.number)
            helper, _ = quiet(bench.stack, 'made', author='who handed it in')
            quiet(quiet(bench.asks, helper)[0][-1].read, text, by='Ada')
            got, chosen, waits = self.elsewhere()
            self.assertEqual((got['words'], got['by'], got['taken_by'], chosen, waits), (text, 'Ada', 'who handed it in', name, False))
            self.assertRegex(got['when'], r'^\d{4}-\d\d-\d\d \d\d:\d\d$')
            (self.dir / 'page.html').unlink()

    def test_a_word_that_names_no_version(self):                                        # B2
        row = self.offer()
        for text in ('Neither', 'the darker one', 'B or C', 'D', f'Offer {row.number}: B or A', f'Offer {row.number}: B but not so dark'):
            _, said = quiet(row.read, text)
            self.assertIsNone(row.chosen, text)
            self.assertTrue(row.open)
            self.assertIn('stays open', said)
            self.assertEqual(self.elsewhere()[0]['words'], text)
        quiet(row.read, f'Offer {row.number}: none\ntoo pale, both')
        self.assertEqual((row.chosen, row.open, row.answers[-1].get('none')), (None, False, True))
        for text in ('None of them', 'none of them.', f'Offer {row.number}: None of them', 'None'):             # the button's own words, typed
            (self.dir / 'page.html').unlink()
            other = self.offer()
            quiet(other.read, text.replace(str(row.number), str(other.number)))
            self.assertEqual((other.chosen, other.open), (None, False), text)
        with self.assertRaisesRegex(ValueError, 'Nothing was kept'):
            quiet(row.read, f'Offer {row.number + 7}: B')
        self.assertEqual(len(row.answers), 7)

    def test_a_painted_answer_is_kept_with_the_answer(self):
        row = self.offer(paint='Paint where it still looks wrong.')
        note = json.loads((row.folder / 'choice.json').read_text())
        strokes = [(False, 20, hand([(200, 300), (420, 500)], step=4, shake=.5))]
        text = f'Offer {row.number}: B\nhere\n' + painted.pack(strokes, note['mark'], 'B', note['size'])
        quiet(row.read, chat(text, 'broken elsewhere'), by='Ada')
        was = painted.drawn(strokes, self.S.size)
        self.assertEqual((row.chosen, row.open), ('bright', False))
        self.assertLessEqual(painted.apart(was, np.asarray(row.mask)), .02)
        self.assertEqual(row.mask.shape, self.S.size[::-1])
        self.assertGreater(quiet(bench.field, self.S, 'where', np.asarray(row.mask))[0].sum(), 0)      # a mask of the bench
        _, said = quiet(row.read, text.replace('END OF PAINTING', '').replace('PAINTED\n', 'PAINTED\n7'), by='Ada')
        self.assertIn('DAMAGED', said)
        self.assertIsNone(row.mask)
        self.assertEqual(row.chosen, 'bright')                                          # his first line was whole
        other = self.offer.__func__(self) if not (self.dir / 'page.html').unlink() else None
        with self.assertRaisesRegex(LookupError, 'another offer'):
            quiet(other.read, painted.pack(strokes, note['mark'], 'B', note['size']))
        self.assertEqual(other.answers, [])

    def test_a_painting_that_did_not_come_is_missed(self):
        row = self.offer(paint='Where?')
        note = json.loads((row.folder / 'choice.json').read_text())
        for text in (f'Offer {row.number}: B, painted', f'Offer {row.number}: B, painted on A and B\nwarmer', 'B, painted'):
            _, said = quiet(row.read, text, by='Ada')
            self.assertIn('THE PAINTING IS MISSING', said)
            self.assertIn('NO MASK', repr(row))
            self.assertEqual((row.chosen, row.mask, row.answers[-1]['words']), ('bright', None, text))
        _, said = quiet(row.read, f'Offer {row.number}: B', by='Ada')                    # nothing painted: nothing missed
        self.assertNotIn('MISSING', said)
        strokes = [painted.Stroke(False, 20, [(200, 300)], 'A'), painted.Stroke(False, 20, [(400, 600)], 'B')]
        _, said = quiet(row.read, f'Offer {row.number}: B, painted on A and B\n' + painted.pack(strokes, note['mark'], 'B', note['size']))
        self.assertIn('Painted on A and B', said)
        self.assertEqual(row.chosen, 'bright')
        a, b, both = (np.asarray(m) for m in (row.mask_on('A'), row.mask_on('B'), row.mask))
        self.assertGreater(min(a[300, 200], b[600, 400]), .9)
        self.assertEqual((a[600, 400], b[300, 200]), (0, 0))
        self.assertTrue(np.allclose(np.maximum(a, b), both))
        self.assertIsNone(row.mask_on('C'))

    def test_the_answer_of_a_page_of_the_first_form(self):
        folder = self.dir / '0001'
        folder.mkdir()
        note = {'format': 1, 'kind': 'offer', 'number': 1, 'mark': OLD['mark'], 'photograph': 'made', 'question': 'Which one?', 'asked_by': 'the asker',
                'asked': '', 'answers': [], 'blind': False, 'size': OLD['size'], 'paint': 'Where?', 'page': 'old.html',
                'pictures': [{'letter': q, 'name': n, 'file': 'x', 'key': q, 'made_by': ''} for q, n in zip('ABC', ('plain', 'mix', 'mended'))]}
        for text, chosen, strokes, open_ in ((OLD['painted'], 'mended', 2, False), (OLD['letter'], 'mended', None, False), (OLD['none'], None, None, False)):
            (folder / 'choice.json').write_text(json.dumps(note))
            row = sys.modules['bench.offer'].Row(folder, self.S)
            _, said = quiet(row.read, text, by='Ada')
            self.assertEqual((row.chosen, row.open, row.answers[-1]['words']), (chosen, open_, text))
            self.assertEqual((row.answers[-1].get('painted') or {}).get('strokes'), strokes)
            self.assertEqual('does not say whether he painted' in said, text == OLD['letter'])
            if strokes:
                self.assertGreater(row.painted.sum(), 10000)

    def test_nobody_signs_as_the_person(self):
        for name in ('its person', 'Its  Person', 'the person', 'person', 'Strehl'):
            with self.assertRaisesRegex(ValueError, 'a name of your own'):
                quiet(bench.stack, 'made', author=name)

    def test_the_mask_lies_where_it_was_painted_in_a_turned_frame(self):
        try:
            self.S.frame = dict(turn=8, crop=(60, 90, 440, 640), margin=20)
            row = self.offer(paint='Where?')
            note = json.loads((row.folder / 'choice.json').read_text())
            quiet(row.read, painted.pack([(False, 12, [(100, 200)])], note['mark'], 'A', note['size']))
            i, j = nd.center_of_mass(np.asarray(row.mask))
            x, y = self.S.frame.master(100, 200)
            self.assertLess(np.hypot(j + .5 - x, i + .5 - y), .5)
            self.assertGreater(np.hypot(j - 100, i - 200), 20)                          # it is not the frame's own place
        finally:
            self.S.frame = None

    def test_a_request_is_answered_like_an_offer(self):
        row, _ = quiet(bench.ask, self.S, 'The white flocks: its own wax, or dirt?', at=(300, 450), shows='plain', buys='I know what to clean',
                       out=self.dir / 'ask.html')
        rows, said = quiet(bench.asks, self.S)
        self.assertIn(f'request {row.number}', said)
        self.assertIn('Before the pin moves', said)
        self.assertEqual([r.number for r in rows.shots][-1], row.number)
        for text in (f'Request {row.number}: ...', f'> Request {row.number}: ...\n>', '...', f'Request {row.number}: \u2026', ' '):
            with self.assertRaisesRegex(ValueError, 'empty box'):                       # the page's text for an empty box
                quiet(row.read, text)
            self.assertEqual((row.open, row.answers), (True, []))
        quiet(row.read, f'Request {row.number}: its own wax')
        self.assertEqual((row.open, self.elsewhere()[0]['words']), (False, f'Request {row.number}: its own wax'))
        with self.assertRaises(TypeError) as why:
            bench.ask(self.S, 'Again, please', to='rig')
        self.assertIn('not built', str(why.exception))

    def test_the_history_has_it(self):                                                  # B3
        row = self.offer()
        kept = {k: os.environ.pop(k, None) for k in ('BENCH_HISTORY', 'BENCH_PROGRAM')}
        try:
            _, said = quiet(row.read, 'B', by='Ada')
            self.assertIn('The history has not got it', said)
            self.assertNotIn('line', row.answers[-1])
        finally:
            os.environ.update({k: v for k, v in kept.items() if v})
        if not HISTORY:
            self.skipTest('NOT RUN: BENCH_HISTORY names no program, so only the first half ran')
        quiet(bench.asks, self.S)                                                       # with the program there, the line comes
        self.assertIn('line', row.answers[-1])
        from bench import history
        text = str(history.Kept.history(self.S, everything=True))
        self.assertIn('Ada said: B', text)
        self.assertIn('the asker', text)
        lines = text.count('Ada said: B')
        quiet(bench.asks, self.S)
        self.assertEqual(str(history.Kept.history(self.S, everything=True)).count('Ada said: B'), lines)        # once


# ---- the page under a thumb ----

@needs_browser
class UnderAThumb(unittest.TestCase):
    """E5, E6, in Edge without a window, by touches, offline, as wide as a telephone. No real telephone was asked."""

    @classmethod
    def setUpClass(cls):
        cls.S, _ = quiet(bench.stack, 'made', author='the asker')
        cls.dir = Path(tempfile.mkdtemp(dir=STORE.name))
        cls.play = sync_playwright().start()
        cls.edge = cls.play.chromium.launch_persistent_context(
            str(cls.dir / 'profile'), executable_path=str(EDGE), headless=True, offline=True, viewport={'width': 390, 'height': 760},
            device_scale_factor=3, is_mobile=True, has_touch=True, args=['--disable-extensions', '--disable-sync', '--no-first-run'])

    @classmethod
    def tearDownClass(cls):
        cls.edge.close()
        cls.play.stop()

    def open(self, row):
        self.tab, self.asked = self.edge.new_page(), []
        self.tab.on('request', lambda r: self.asked.append(r.url) if not r.url.startswith(('file:', 'data:')) else None)
        self.tab.on('pageerror', lambda e: self.asked.append(str(e)))
        self.tab.goto(Path(row.page).as_uri())
        self.tab.wait_for_function('window.bench !== undefined')
        self.touch = self.edge.new_cdp_session(self.tab)
        return self.tab

    def finger(self, *paths):
        """Fingers that go down together, along paths of the canvas [(x, y), ...] of equal length, and up."""
        box = self.tab.locator('#c').bounding_box()
        put = lambda k: [{'x': box['x'] + p[k][0], 'y': box['y'] + p[k][1], 'id': n} for n, p in enumerate(paths)]
        self.touch.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': put(0)})
        for k in range(1, len(paths[0])):
            self.touch.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': put(k)})
        self.touch.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        self.tab.wait_for_timeout(60)

    def press(self, name):
        self.tab.get_by_role('button', name=name, exact=True).locator('visible=true').tap()
        self.tab.wait_for_timeout(40)

    def seen(self, what):
        return self.tab.evaluate(f'bench.{what}')

    def test_he_flips_enlarges_paints_and_answers(self):                                # E6
        row, _ = quiet(bench.offer, self.S, ['plain', bench.develop(self.S, {'exposure': .8}, name='bright')], ask='Which one?',
                       out=self.dir / 'a.html', paint='Paint where it still looks wrong.')
        tab = self.open(row)
        first = tab.locator('#c').screenshot()
        self.finger([(180, 200)])
        self.assertEqual(self.seen('view.now'), 1)
        self.assertNotEqual(tab.locator('#c').screenshot(), first)
        before = self.seen('view')
        self.finger([(150 - 4 * k, 250) for k in range(12)], [(220 + 6 * k, 250) for k in range(12)])
        after = self.seen('view')
        self.assertGreater(after['s'], 1.5 * before['s'])
        self.assertEqual(self.seen('view.now'), 1)                                      # a pinch does not flip
        self.press('B')
        self.press('Take B')
        text = lambda: tab.locator('#text').input_value()
        self.assertEqual(text(), f'Offer {row.number}: B')
        self.press('Paint')
        path = [(120 + 5 * k, 200 + 30 * np.sin(k / 4)) for k in range(30)]
        self.finger(path)
        self.finger([(300, 330)])
        self.press('Rub out')
        self.finger([(190, 150 + 6 * k) for k in range(20)])
        self.press('Paint')
        self.finger([(80, 380), (120, 380)])
        self.press('Undo')
        strokes = [(t['rub'], t['k'], t['points']) for t in self.seen('strokes')]
        self.assertEqual([r for r, _, _ in strokes], [False, False, True])
        self.press('Done')
        tab.locator('#words').fill('warmer, please')
        given = text()
        self.assertEqual(given.split('\n')[:3], [f'Offer {row.number}: B, painted', 'warmer, please', 'PAINTED'])
        self.press('Back')                                                              # he goes back and takes the other one
        self.press('A')
        self.press('Take A')
        self.assertEqual(text().split('\n')[0], f'Offer {row.number}: A, painted on B')
        self.assertIn('You painted on B', tab.locator('#taken').inner_text())
        _, letters = text(), {s.on for s in painted.unpack(text())[1]}
        self.assertEqual(letters, {'B'})
        self.press('Back')
        self.press('B')
        self.press('Take B')
        self.assertEqual(text(), given)
        quiet(row.read, chat(given, 'quoted'), by='Ada')
        was = painted.drawn(strokes, self.S.size)
        off = painted.apart(was, row.painted)
        print(f'\n  painted by touches, packed by the page, read by the bench: off by {off:.4f}', end='')
        self.assertGreater(was.sum(), 1000)
        self.assertLessEqual(off, .02)
        view = self.seen('view')                                                        # the finger lay where the paint is
        x, y = strokes[0][2][0]
        self.assertLess(abs(x * view['s'] + view['ox'] - 120) + abs(y * view['s'] + view['oy'] - 200), 2)
        self.press('Paint more')
        self.press('Start again')
        self.press('Done')
        self.assertNotIn('PAINTED', text())                                             # it can fail: nothing painted, no mask
        self.press('Copy')
        self.assertEqual(self.asked, [])                                                # nothing was fetched, nothing broke

    def test_a_wide_finger_finds_every_button(self):                                    # E5
        row, _ = quiet(bench.offer, self.S, ['plain', *[bench.develop(self.S, {'exposure': .2 * k}, name=f'v{k}') for k in range(1, 5)]],
                       ask='Which one do you like best of all of these five versions?', out=self.dir / 'five.html', paint='Where?', at=(300, 450))
        tab = self.open(row)
        small = '''() => [...document.querySelectorAll('button')].filter(b => b.offsetParent).map(b => b.getBoundingClientRect())
            .filter(r => r.width < 44 || r.height < 44 || r.left < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1).length'''
        for press in (None, 'Take A', 'Paint', 'Done'):
            if press:
                self.press(press)
            self.assertEqual(tab.evaluate(small), 0, press)
            self.assertLessEqual(tab.evaluate('document.documentElement.scrollWidth'), 390)
        tab.evaluate("document.querySelectorAll('button').forEach(b => { b.style.minHeight = b.style.height = '30px'; })")
        self.assertGreater(tab.evaluate(small), 0)                                      # it can fail

    def test_on_its_side(self):
        row, _ = quiet(bench.offer, self.S, ['plain', *[bench.develop(self.S, {'exposure': .2 * k}, name=f'w{k}') for k in range(1, 5)]],
                       ask='Which one do you like best of all of these five versions?', out=self.dir / 'side.html', paint='Where?')
        tab = self.open(row)
        try:
            tab.set_viewport_size({'width': 760, 'height': 340})
            tab.wait_for_timeout(200)
            outside = '''() => [...document.querySelectorAll('button')].filter(b => b.offsetParent).map(b => b.getBoundingClientRect())
                .filter(r => r.width < 44 || r.height < 44 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1).length'''
            for press in (None, 'Take A', 'Paint', 'Done'):
                if press:
                    self.press(press)
                self.assertEqual(tab.evaluate(outside), 0, press)
                if press in (None, 'Paint'):
                    box = tab.locator('#c').bounding_box()
                    self.assertGreater(box['height'], 330)
                    self.assertGreater(box['width'], 440)
        finally:
            tab.set_viewport_size({'width': 390, 'height': 760})

    def test_one_laid_over_the_other(self):
        row, _ = quiet(bench.offer, self.S, ['plain', bench.develop(self.S, {'exposure': 1.5}, name='bright')], ask='Where do you want the light?',
                       out=self.dir / 'over.html', paint=True)
        tab = self.open(row)
        before = cv2.imdecode(np.frombuffer(tab.locator('#c').screenshot(), np.uint8), 1).astype(int)
        self.press('Paint')
        self.finger([(150, 250), (200, 260), (240, 250)])
        self.press('Done')
        text = tab.locator('#text').input_value()
        self.assertTrue(text.startswith(f'Offer {row.number}: painted\nPAINTED'))
        self.press('Back')
        after = cv2.imdecode(np.frombuffer(tab.locator('#c').screenshot(), np.uint8), 1).astype(int)
        self.assertEqual(before.shape, after.shape)
        lift = (after - before).mean(-1)
        self.assertGreater(lift.max(), 20)                                              # the bright one shows where he painted
        self.assertLess((np.abs(lift) > 3).mean(), .25)                                 # and nowhere else
        quiet(row.read, text)
        self.assertEqual((row.chosen, row.open), (None, False))
        self.assertGreater(row.mask.sum(), 0)

    def test_a_request_has_a_page_too(self):
        row, _ = quiet(bench.ask, self.S, 'The white flocks: wax, or dirt?', out=self.dir / 'ask.html', instead='I leave them')
        tab = self.open(row)
        tab.locator('#words').fill('wax')
        self.assertEqual(tab.locator('#text').input_value(), f'Request {row.number}: wax')
        quiet(row.read, tab.locator('#text').input_value())
        self.assertFalse(row.open)


# ---- peek ----

def ground(shape, rng):
    return np.abs(rng.normal(0, .02, shape)) + .30


def animal(legs=((-1, 0), (-1, 1), (1, 0), (1, 1)), line=True, cut=False, seed=3):
    """A small beetle in cells, as shots.py hands it on: a body with two legs a side, seven shots, dark ground."""
    rng, (h, w) = np.random.default_rng(seed), (594, 396)
    i, j = np.mgrid[:h, :w].astype(float)
    m = ((i - 300) / 200) ** 2 + ((j - 198) / 90) ** 2 < 1
    if not line:                                                        # a body that is the same on no two sides
        m = (((i - 300) / 200) ** 2 + ((j - 198) / 90) ** 2 < 1) & ~((i > 250) & (j > 215)) | (np.hypot(i - 170, j - 262) < 70)
    for side, n in legs:
        for a, b, c, d in ((85, 0, 130, -60), (130, -60, 150, -130)):
            p, q = np.array([240 + 120 * n + b, 198 + side * a]), np.array([240 + 120 * n + d, 198 + side * c])
            t = np.clip(((i - p[0]) * (q - p)[0] + (j - p[1]) * (q - p)[1]) / ((q - p) @ (q - p)), 0, 1)
            m |= np.hypot(i - p[0] - t * (q - p)[0], j - p[1] - t * (q - p)[1]) < 8
    if cut:
        m, i, j = m[:, 75:], i[:, 75:], j[:, 75:]
    light, detail = [], []
    for k in range(7):
        near = np.exp(-((i / h * 6 - k) / 1.5) ** 2)
        detail.append(np.where(m, .3 + 6 * near * rng.uniform(.5, 1.5, m.shape), ground(m.shape, rng)))
        light.append(np.where(m, 400., 12.)[..., None] + rng.normal(0, .3, (*m.shape, 3)))
    return few.Shots(np.array(light, np.float32), np.array(detail, np.float32), np.zeros((7, *m.shape), np.float32), list(range(7)), 7, 16,
                     (16 * m.shape[1], 16 * m.shape[0]), 14848., np.ones(3, np.float32))


def darkened(s, box, f):
    """The same shots, the light over the ground brought down to a share `f` of itself in a box of cells."""
    s, (x0, y0, x1, y1) = copy.copy(s), box
    s.light, s.detail = s.light.copy(), s.detail.copy()
    at = np.s_[:, y0:y1, x0:x1]
    s.light[at] = 12 + (s.light[at] - 12) * f
    s.detail[at] = np.where(s.detail[at] > .6, np.sqrt((s.detail[at] * f) ** 2 + .32 ** 2), s.detail[at])
    return s


def dimmed(s, f):
    """The same shots, light over the ground and detail over the noise times `f` [i, j]."""
    s = copy.copy(s)
    s.light = (12 + (s.light - 12) * f[..., None]).astype(np.float32)
    s.detail = np.sqrt(np.maximum(s.detail ** 2 - .32 ** 2, 0) * f ** 2 + np.minimum(s.detail, .32) ** 2).astype(np.float32)
    return s


def mirrored(s):
    s = copy.copy(s)
    s.light, s.detail, s.burnt = (a[:, :, ::-1].copy() for a in (s.light, s.detail, s.burnt))
    return s


class BeforeTheLongCapture(unittest.TestCase):
    """A1 to A7 on a drawn animal. On real ones: experiments/agent-toolbox-build/m1/README.md."""

    def test_a_whole_animal_is_left_in_peace(self):                                     # A4
        p = PEEK.Peek('drawn', animal())
        self.assertEqual((p.edges, p.lost_ends, p.questions), ([], [], []))
        self.assertEqual([b is None for _, b in p.pairs], [False, False])
        self.assertRegex(repr(p), r'I asked nothing, which is no proof.*for parts without a partner')
        for s in (animal(), animal(cut=True)):                                          # and it never gives leave
            self.assertRegex(repr(PEEK.Peek('drawn', s)), 'I miss some parts that fade evenly .* follow every leg')

    def test_a_cut_side(self):                                                          # A1
        p = PEEK.Peek('drawn', animal(cut=True))
        self.assertEqual({e[0] for e in p.edges}, {'left'})
        self.assertRegex(p.questions[0][0], r'left side cuts the animal .* Is that meant\?')

    def test_a_part_without_its_partner(self):                                          # A3
        for gone, side in ((((-1, 0)), 'left'), ((1, 1), 'right')):
            p = PEEK.Peek('drawn', animal([q for q in ((-1, 0), (-1, 1), (1, 0), (1, 1)) if q != gone]))
            alone = [part for part, partner in p.pairs if partner is None]
            self.assertEqual(len(alone), 1)
            x, y = alone[0]['mirror']
            self.assertEqual('left' if x < p.size[0] / 2 else 'right', side)
            self.assertLess(abs(y / 16 - (240 + 120 * gone[1])), 40)
            self.assertTrue(any('no partner' in q for q, _ in p.questions))

    def test_an_end_that_melts(self):                                                   # A2
        whole = animal()
        near = lambda p: any(abs(x / 16 - 344) < 25 and 95 - 25 < y / 16 < 160 + 25 for x, y, *_ in p.lost_ends)
        self.assertFalse(near(PEEK.Peek('drawn', whole)))
        self.assertFalse(near(PEEK.Peek('drawn', darkened(whole, (330, 95, 396, 160), .5))))    # one stop darker than the leg: no question
        for f in (.006, .012):
            p = PEEK.Peek('drawn', darkened(whole, (330, 95, 396, 160), f))              # the end of the right front leg
            self.assertTrue(near(p), (f, p.lost_ends))
            self.assertTrue(any('light' in q for q, _ in p.questions))

    def test_where_it_cannot_tell_it_says_so(self):                                     # A5
        bare = animal()
        rng = np.random.default_rng(5)
        bare.detail, bare.light = ground(bare.detail.shape, rng).astype(np.float32), np.full_like(bare.light, 12)
        p = PEEK.Peek('bare', bare)
        self.assertRegex(p.questions[0][0], 'Nothing stands out')
        p = PEEK.Peek('no middle', animal(line=False))
        self.assertIsNone(p.pairs)
        self.assertIn('I cannot tell', repr(p))
        full = animal()
        full.detail = np.random.default_rng(6).uniform(2, 9, full.detail.shape).astype(np.float32)
        p = PEEK.Peek('seeds', full)                                                    # F9
        self.assertEqual((p.questions, p.edges, p.pairs), ([], [], None))
        self.assertRegex(repr(p), r'The frame is full: there is no ground')
        self.assertNotRegex(repr(p), 'partner|focus|Nothing to ask')
        few_seeds = full.detail.copy()
        few_seeds[:, :, 200:] = ground((7, 594, 196), np.random.default_rng(7))          # half of the frame is ground: not full
        full.detail = few_seeds.astype(np.float32)
        self.assertNotIn('The frame is full', repr(PEEK.Peek('half', full)))

    def test_a_leg_that_fades_away_and_one_that_is_dark_and_whole(self):                # F1 to F4, F7
        whole, w = animal(), 396
        near = lambda p: [q for q, (x, y) in p.questions if x / 16 > 290 and 60 < y / 16 < 190]
        for start in (285, 310):                                                        # the right front leg, from there on
            f = np.ones((594, w))
            f[60:190] = np.clip(np.interp(np.arange(w), (start, 344), (1, 0)), 0, 1)
            f[:, :285] = 1
            t = dimmed(whole, f)
            p = PEEK.Peek('fades', t)
            self.assertTrue(near(p), (start, p.questions))
        for f in (.5, .3, .1):
            p = PEEK.Peek('dark', dimmed(whole, np.where((np.arange(w) > 285) & (np.arange(594)[:, None] < 262), f, 1)))
            self.assertEqual(near(p), [], f)

    def test_a_part_that_curls_back_to_the_body_has_its_partner(self):                  # F8
        curled = animal([(-1, 0), (-1, 1), (1, 1)])                                     # no right front leg, but a hoop there
        i, j = np.mgrid[:594, :396]
        hoop = (np.abs(np.hypot((i - 232) / 1.4, j - 283) - 26) < 7)
        for k in range(7):
            curled.detail[k][hoop] = 4
            curled.light[k][hoop] = 400
        for s in (curled, mirrored(curled)):
            p = PEEK.Peek('curled', s)
            self.assertEqual([q for q, _ in p.questions if 'partner' in q], [])
            self.assertEqual(sum(b['touches'] for _, b in p.pairs), 1)
        gone = animal([(-1, 0), (-1, 1), (1, 1)])
        for s in (gone, mirrored(gone)):
            self.assertEqual(sum('no partner' in q for q, _ in PEEK.Peek('gone', s).questions), 1)

    def test_every_finding_is_a_question_that_ask_takes(self):                          # A6
        p = PEEK.Peek('drawn', darkened(animal([(-1, 0), (-1, 1), (1, 0)], cut=True), (255, 95, 321, 160), .02))
        self.assertGreaterEqual(len(p.questions), 2)
        self.assertEqual(len(p.questions), len({e[0] for e in p.edges}) + len(p.lost_ends) + sum(b is None for _, b in p.pairs or ()))
        for sentence, (x, y) in p.questions:
            self.assertTrue(sentence.endswith('?'))
            self.assertTrue(0 <= x < p.size[0] and 0 <= y < p.size[1])

    @needs_engine
    def test_on_shots_that_the_engine_reads(self):
        p, _ = quiet(bench.peek, 'made')
        self.assertEqual((p.size, p.planes, len(p.numbers)), ((1000, 1250), 16, 7))
        self.assertEqual({e[0] for e in p.edges}, {'left', 'bottom'})                   # it is drawn so
        S, _ = quiet(bench.stack, 'made')
        sentence, at = p.questions[-1]
        row, _ = quiet(bench.ask, S, sentence, at=(min(at[0], 599), min(at[1], 899)))
        self.assertTrue(row.open)
        with self.assertRaises(LookupError):
            quiet(bench.peek, 'no such animal')
        empty = Path(tempfile.mkdtemp(dir=STORE.name)) / 'taken-20310405-secret'
        empty.mkdir()
        with self.assertRaises(RuntimeError) as why:
            quiet(bench.peek, empty)
        self.assertNotIn('20310405', str(why.exception))


class NoRig(unittest.TestCase):
    """A7."""
    WORDS = re.compile(r'strehl[-_]capture|capture[-_](?:host|control|receiver)|serial|gphoto|libusb|ptp|smart ?plug|\bkasa\b', re.I)

    def reaches(self, folder):
        """Files that import or start anything of a rig, or of a network."""
        out = []
        for f in Path(folder).glob('*.py'):
            for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
                names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ''] if isinstance(n, ast.ImportFrom) else []
                if any(q.split('.')[0] in ('socket', 'urllib', 'http', 'requests', 'usb', 'serial', 'paramiko', 'asyncio', 'websockets') for q in names):
                    out.append(f.name)
                if isinstance(n, ast.Call) or isinstance(n, (ast.Import, ast.ImportFrom)):
                    text = [c.value for c in ast.walk(n) if isinstance(c, ast.Constant) and isinstance(c.value, str)] + names
                    if any(self.WORDS.search(t) and len(t) < 60 for t in text):
                        out.append(f.name)
        return sorted(set(out))

    def test_nothing_of_the_bench_reaches_a_rig(self):
        here = Path(bench.__file__).parent
        self.assertEqual(self.reaches(here), [])
        with tempfile.TemporaryDirectory() as d:
            for name, code in (('a.py', "import subprocess\nsubprocess.run(['strehl-capture-control', 'shoot'])"), ('b.py', 'import socket')):
                (Path(d) / name).write_text(code)
            self.assertEqual(self.reaches(d), ['a.py', 'b.py'])

    @needs_engine
    def test_peek_and_ask_where_no_door_is_open(self):
        code = textwrap.dedent('''
            import sys
            def shut(event, given):
                if event.startswith('socket.') or event == 'open' and str(given[0]).upper().startswith(('COM', chr(92) * 2 + '.')):
                    raise RuntimeError('a door: ' + event)
                if event == 'subprocess.Popen' and 'strehl' not in str(given[1])[:400]:
                    raise RuntimeError('a program: ' + str(given[1]))
            sys.path.insert(0, sys.argv[1])
            import bench
            import scipy.ndimage                # the bench loads it late, and while it loads it asks this PC for its own name
            sys.addaudithook(shut)
            bench.peek('made'); bench.ask(bench.stack('made'), 'Is it dirt?')
            try:
                import socket; socket.socket(); print('open')
            except RuntimeError:
                print('shut')''')
        run = subprocess.run([sys.executable, '-c', code, str(Path(__file__).parent)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual((run.returncode, run.stdout.split()[-1:]), (0, ['shut']), run.stderr[-600:])


if __name__ == '__main__':
    unittest.main(verbosity=2)
