"""The checks of `remake`. Each names what it holds, and shows an input that makes it fail.

Run: python scripts/test-bench-remake.py      (STREHL_TEST_TMP names a scratch folder; no engine, no capture, no network)
A drawn animal of 300 by 400 pixels has a small finish of its own here, with the files that the real ones have: an outline, a hair,
three crumbs, a look. Nothing of the real green scarab is made: its merge is in no repository."""
import contextlib
import importlib
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import tifffile
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
bench = importlib.import_module('bench')
R, SH = sys.modules['bench.remake'], sys.modules['bench.shelf']
WIDE, HIGH = 300, 400
CRUMBS = [(100, 120), (180, 200), (120, 290)]

PLACE = "import os\nD = os.environ['REMAKE_WORK'] + '/'\n"
PREP = """import sys, numpy as np, tifffile
from place import D
np.save(D + 'up.npy', np.rot90(tifffile.imread(sys.argv[1]), 1))
"""
EDGE = """import numpy as np
from place import D
m = np.load(D + 'up.npy'); a = (np.clip(m.mean(-1) / .02, 0, 1) * 255).astype(np.uint8)
np.save(D + 'alpha.npy', a); np.save(D + 'body.npy', (a > 128).astype(np.uint8)); print('stain dropped at 30 40 99 px')
"""
HAIR = """import json, numpy as np
from place import D
a = np.load(D + 'alpha.npy'); m = np.load(D + 'up.npy'); np.save(D + 'alpha-rim.npy', a)
back = (m[..., 0] > .005) & (a < 128); a[back] = 255; np.save(D + 'alpha.npy', a); y, x = np.nonzero(back)
json.dump([[int(x.mean()), int(y.mean()), 40]] if len(x) else [], open(D + 'hairs.json', 'w'))
"""
DUST = """import json, os, sys, numpy as np, cv2
from place import D
m = np.load(D + 'up.npy')
if sys.argv[1] == 'find':
    np.save(D + 'dust-half.npy', (m[::2, ::2].min(-1) > .45).astype(np.uint8)); sys.exit()
k = cv2.dilate(cv2.resize(np.load(D + 'dust-half.npy'), m.shape[1::-1], interpolation=0), np.ones((5, 5), np.uint8))
n, lab, st, c = cv2.connectedComponentsWithStats(k); kept = json.load(open(D + 'sources.json')) if os.path.exists(D + 'sources.json') else {}
used = {}; full = np.zeros_like(k); out = m.copy()
for i in range(1, n):
    at = [int(v) for v in c[i]]; y, x = np.nonzero(lab == i)
    pin = next((v for q, v in kept.items() if max(abs(int(t) - o) for t, o in zip(q.split(','), at)) < 12), None)
    for d in [pin] if pin else sorted(([24, 0], [-24, 0], [0, 24]), key=lambda d: m[y + d[1], x + d[0], 0].max() > .25):
        if m[y + d[1], x + d[0]].min(-1).max() < .45:
            out[y, x] = m[y + d[1], x + d[0]]; full[y, x] = 1; used['%d,%d' % tuple(at)] = d; break
np.save(D + 'up-clean.npy', out); np.save(D + 'drawn.npy', full); json.dump(used, open(D + 'sources-used.json', 'w'))
"""
LOOK = """import os, numpy as np, tifffile
from PIL import Image
from place import D
GAIN = 1.30
m = np.load(D + 'up-clean.npy') * (np.load(D + 'alpha.npy')[..., None] / 255.); os.makedirs(D + 'out', exist_ok=True)
b = np.load(D + 'body.npy'); r, c = np.flatnonzero(b.any(1)), np.flatnonzero(b.any(0))
m = np.pad(m, ((60, 60), (60, 60), (0, 0)))[r[0]:r[-1] + 121, c[0]:c[-1] + 121]
v = np.clip(m * GAIN, 0, 1); tifffile.imwrite(D + 'out/p.tif', (v * 65535 + .5).astype(np.uint16))
Image.fromarray((v * 255 + .5).astype(np.uint8)).save(D + 'out/p.jpg', quality=92); Image.fromarray((v[::2, ::2] * 255 + .5).astype(np.uint8)).save(D + 'out/p-small.jpg')
"""
ROWS = [('upright', 'nothing', '', 'prep.py', ['the merge'], ['the merge'], ['up.npy'], ''),
        ('outline', 'light', 'cut to black', 'edge.py', [], ['up.npy'], ['alpha.npy', 'body.npy'], 'stains'),
        ('hair', 'light', 'given back', 'hair.py', [], ['up.npy', 'alpha.npy of outline'], ['alpha.npy', 'alpha-rim.npy', 'hairs.json'], 'hairs'),
        ('crumbs', 'nothing', '', 'dust.py', ['find'], ['up.npy'], ['dust-half.npy'], 'crumbs'),
        ('fill', 'light', 'drawn', 'dust.py', ['fill'], ['up.npy', 'dust-half.npy'], ['up-clean.npy', 'drawn.npy', 'sources-used.json'], 'fills'),
        ('hold', 'light', 'cut to black', '', [], ['alpha.npy of hair'], ['alpha.npy'], 'outline'),
        ('look', 'light', 'toned', 'look.py', [], ['up-clean.npy', 'alpha.npy of hold', 'body.npy'], ['out/p.tif', 'out/p.jpg', 'out/p-small.jpg'], '')]


def animal(new=False):
    """A drawn animal, upright, in linear light. `new`: another merge of it, with a spur on the rim, a crumb more, and other light on the ground
    that lies under the second crumb and where it is filled from."""
    rng = np.random.default_rng(3)
    y, x = np.mgrid[:HIGH, :WIDE].astype(np.float32)
    inside = ((x - 150) / 90) ** 2 + ((y - 200) / 150) ** 2 < 1
    m = np.zeros((HIGH, WIDE, 3), np.float32)
    m[inside] = [.12, .2, .05]
    m *= (1 + .3 * np.sin(x / 5) * np.sin(y / 7))[..., None] * rng.uniform(.95, 1.05, (HIGH, WIDE, 1)).astype(np.float32)
    m[200, 240:285] = .008                              # the hair
    for cx, cy in CRUMBS + [(200, 140)] * new:
        m[cy - 5:cy + 6, cx - 5:cx + 6] = rng.uniform(.5, .8, (11, 11, 1))
    if new:
        m[60:74, 20:34] = .05                           # the spur, outside the animal
        m[170:231, 150:211] = np.roll(m[170:231, 150:211], 4, 1)
        m[195:206, 175:186] = .6
    return m


def merge(folder, m, run=True):
    folder.mkdir(parents=True)
    tifffile.imwrite(folder / 'master.tiff', np.rot90(m, -1).copy(), photometric='rgb', description='Strehl scene-linear master v1; made for a test')
    if run:
        (folder / 'run.json').write_text(json.dumps({'set': {'STREHL_SITE_HITS': 'reject'}, 'master_sha256': R._sha(folder / 'master.tiff')}))
    return folder / 'master.tiff'


def card(rows=ROWS, notes=''):
    out = ['answers = "A drawn animal as somebody chose it."', 'also = ["drawn animal"]', 'kind = "finish"', 'of = "a drawn animal"', 'cannot = "It finishes no other."',
           f'of_size = [{HIGH}, {WIDE}]', 'turn = 1', 'margin = 60', 'animal = "body.npy"', 'pictures = ["out/p.tif", "out/p.jpg", "out/p-small.jpg"]',
           'licence = "MIT"', 'rights = "None."', '[from]', 'author = "own agent"', '[fills]', 'row = "fill"']
    for name, changes, mark, program, args, reads, gives, then in rows:
        out += ['[[row]]', f'name = "{name}"', f'what = "The {name}."', f'kind = ["{"drawn" if mark == "drawn" else "rule"}"]', f'changes = "{changes}"',
                f'program = "{program}"' if program else 'check = "held"', f'args = {json.dumps(args)}', f'reads = {json.dumps(reads)}', f'gives = {json.dumps(gives)}']
        out += ([f'mark = "{mark}"'] if mark else []) + ([f'then = "{then}"'] if then else []) + (['last = true'] if name == 'look' else [])
    return '\n'.join(out) + '\n' + notes


def laid(got):
    """The finished file at the merge's own places, by the frame that its record names."""
    x, y, w, h = got.record['frame']
    out = np.zeros((HIGH + 120, WIDE + 120, 3), int)
    out[y + 60:y + 60 + h, x + 60:x + 60 + w] = tifffile.imread(got.files[0])
    return out[60:-60, 60:-60]


class Remake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.top = pathlib.Path(tempfile.mkdtemp(prefix='remake-', dir=os.environ.get('STREHL_TEST_TMP')))
        cls.was = R.ROOT, {k: os.environ.get(k) for k in ('BENCH_STORE', 'BENCH_AUTHOR')}
        R.ROOT = cls.top / 'repository'
        (cls.top / 'store').mkdir()
        os.environ['BENCH_STORE'], os.environ['BENCH_AUTHOR'] = str(cls.top / 'store'), 'tester'
        cls.old, cls.new = merge(cls.top / 'old', animal()), merge(cls.top / 'new', animal(new=True))
        cls.bare = merge(cls.top / 'bare', animal() * 1.001, run=False)
        cls.folder = R.ROOT / 'finishes/drawn-animal'
        cls.folder.mkdir(parents=True)
        for name, text in dict(place=PLACE, prep=PREP, edge=EDGE, hair=HAIR, dust=DUST, look=LOOK).items():
            (cls.folder / f'{name}.py').write_text(text, 'utf-8')
        cls.notes = ''.join(R.note_of(m) + '\n' for m in (cls.old, cls.new))
        (cls.folder / 'finish.toml').write_text(card(notes=cls.notes), 'utf-8')
        (cls.folder / 'README.md').write_text('# A drawn animal\n', 'utf-8')
        with contextlib.redirect_stdout(io.StringIO()):
            cls.kept = R.keep('drawn-animal', bench.stack(cls.old), cls.top / 'kept/a.tif')

    @classmethod
    def tearDownClass(cls):
        R.ROOT = cls.was[0]
        for k, v in cls.was[1].items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(cls.top, ignore_errors=True)

    def make(self, name, of=None, **named):
        """Runs it, and hands back (what it gave or how it ended, what it printed)."""
        said = io.StringIO()
        out = self.top / name / 'a.tif'
        with contextlib.redirect_stdout(said):
            try:
                got = bench.remake('drawn-animal', on=bench.stack(of or self.old), out=out, **named)
            except Exception as why:                    # noqa: BLE001
                got = why
        if isinstance(got, Exception):
            self.assertFalse(out.parent.exists() and list(out.parent.iterdir()), 'something was written although it was refused')
        self.assertEqual([p.name for p in (self.top / 'store/remakes').iterdir() if p.is_dir()], [], 'a work folder was left')
        return got, said.getvalue()

    @contextlib.contextmanager
    def changed(self, file, was, now):
        text = (self.folder / file).read_text('utf-8')
        self.assertIn(was, text)
        try:
            (self.folder / file).write_text(text.replace(was, now), 'utf-8')
            yield
        finally:
            (self.folder / file).write_text(text, 'utf-8')

    def test_the_same_pixels(self):
        """Of the same merge every pixel comes out again; and one number of the look, changed by a hundredth, is seen."""
        got, said = self.make('same')
        self.assertTrue(got.same, said)
        a, b = (tifffile.imread(f) for f in (self.kept.files[0], got.files[0]))
        self.assertEqual(int((a != b).sum()), 0)
        self.assertLess(got.peak, R.MOST)
        with self.changed('look.py', 'GAIN = 1.30', 'GAIN = 1.31'):
            other, said = self.make('hundredth')
        self.assertFalse(other.same)
        self.assertIn('NOT THOSE THAT MADE THE CHOSEN PICTURE', said)

    def test_the_record_names_what_was_done(self):
        """Each hand and drawn row with its px and its share, and what the merge owes."""
        got, _ = self.make('record')
        note = R.tomllib.loads(pathlib.Path(f'{got.files[0]}.made.toml').read_text('utf-8'))
        fill = next(r for r in note['row'] if r['row'] == 'fill')
        self.assertEqual((fill['mark'], len(fill['things'])), ('drawn', len(CRUMBS)))
        self.assertGreater(fill['share_of_the_animal'], 0)
        self.assertIn('drawn', note['layers'])
        self.assertTrue(note['owed'][0].startswith('STREHL_SITE_HITS = reject: NOT CLEARED'))
        self.assertIn('a note by hand', note['owed_by'])
        x, y, w, h = note['frame']
        self.assertEqual(tifffile.imread(got.files[0]).shape[:2], (h, w))
        self.assertEqual(note['picture_sha256'], R._sha(got.files[0]))

    def test_one_crumb_left_out(self):
        """`without` changes the picture round that crumb and nowhere else."""
        got, _ = self.make('without', without='crumb 2')
        self.assertEqual(got.record['without'], ['crumb 2'])
        a, b = (laid(g) for g in (self.kept, got))
        y, x = np.nonzero((a != b).any(-1))
        self.assertGreater(len(x), 50)
        self.assertLess(max(np.abs(x - CRUMBS[1][0]).max(), np.abs(y - CRUMBS[1][1]).max()), 50)
        got, _ = self.make('without-hair', without=['hair 1'])
        self.assertIsInstance(got, R.Remade, str(got))
        thin, full = (int(laid(g)[200, 250:280].max()) for g in (got, self.kept))
        self.assertLess(thin, full / 2)
        for wrong in ('crumb 9', 'stain 1'):
            self.assertIn('without= takes', str(self.make('wrong', without=wrong)[0]))

    def test_another_merge_is_asked_about(self):
        """Each place that does not fit is asked about, all in one answer; and answered it is made, as it was answered."""
        got, _ = self.make('new-out', self.new)
        self.assertIsInstance(got, R.Asks)
        self.assertEqual(sorted(k.split()[0] for k in got.asks), ['crumb', 'outline', 'place', 'source'])
        spur, crumb, under, source = (next(k for k in got.asks if k.startswith(w)) for w in ('outline', 'crumb', 'place', 'source'))
        fills = {under: 'looked at', source: 'looked at'}
        self.assertEqual(crumb, 'crumb 200,140')
        shown = np.asarray(Image.open(got.sheets[0]))   # the spur stands on the left, where let leaves it, and is gone on the right
        self.assertEqual((len(got.sheets), shown.shape), (1, (2 * 488, 2 * 968, 3)))
        at = lambda k: (244 + 488 * (list(got.asks).index(k) // 2), 968 * (list(got.asks).index(k) % 2))
        (y, x), (v, u) = at(spur), at(crumb)
        self.assertGreater(shown[y, x + 244].min(), 0)
        self.assertEqual(shown[y, x + 724].max(), 0)
        self.assertGreater(shown[v, u + 244].min(), 120)                               # the crumb: left, and filled
        self.assertLess(shown[v, u + 724].max(), 120)
        got, _ = self.make('half', self.new, let={crumb: 'its own'})
        self.assertEqual(sorted(got.asks), sorted([spur, under, source]))
        cut, _ = self.make('cut', self.new, let={crumb: 'its own'} | fills, take={spur: 'light of the merge'})
        self.assertEqual(laid(cut)[60:74, 20:34].max(), 0)
        self.assertIn(('take', spur, 'light of the merge'), [(w['word'], w['place'], w['reason']) for w in cut.record['word']])
        self.assertRegex(next(r for r in cut.record['row'] if r['row'] == 'hold')['did'], r'^[1-9]\d+ px held')
        self.assertFalse(cut.same)
        rest, _ = self.make('rest', self.new, let={crumb: 'its own'} | fills, take={'outline': 'soft light'})
        self.assertEqual([(w['place'], w['reason']) for w in rest.record['word'] if w.get('for_all')], [(spur, 'soft light')])
        self.assertEqual(R._sha(rest.files[0]), R._sha(cut.files[0]))
        stands, _ = self.make('stands', self.new, let={spur: 'a part of it'} | fills, take={crumb: 'dirt'})
        self.assertGreater(laid(stands)[60:74, 20:34].min(), 0)
        self.assertGreater(laid(cut)[140, 200].min(), laid(stands)[140, 200].min())

    def test_a_check_that_always_stops_or_never(self):
        """What the last two tests hold is lost with a check that stops at everything, and with one that stops at nothing."""
        with mock.patch.object(R, 'LIKE', 1.01):
            self.assertEqual(sorted(k.split()[0] for k in self.make('always')[0].asks), ['place'] * len(CRUMBS) + ['source'] * len(CRUMBS))
        with mock.patch.object(R, 'LIKE', -1), mock.patch.object(R, 'SHIFT', 99):
            self.assertEqual(sorted(k.split()[0] for k in self.make('never', self.new)[0].asks), ['crumb', 'outline'])

    def test_a_word_that_does_nothing(self):
        """On the chosen merge nothing is asked, so a word is refused, and so is one without a reason."""
        self.assertIn('nobody asked', str(self.make('idle', let={'crumb 200,140': 'its own'})[0]))
        self.assertIn('reason in words', str(self.make('silent', let={'crumb 200,140': ''})[0]))
        self.assertIn('is no place', str(self.make('odd', let={'the spur': 'it stands'})[0]))

    def other(self, name, m):
        """Another merge of the drawn animal, with its note."""
        got = merge(self.top / name, m)
        self.addCleanup((self.folder / 'finish.toml').write_text, (self.folder / 'finish.toml').read_text('utf-8'), 'utf-8')
        (self.folder / 'finish.toml').write_text(card(notes=self.notes + R.note_of(got)), 'utf-8')
        return got

    def test_a_part_of_the_animal_is_missing(self):
        """The outline is held against the chosen one both ways: a head that is gone is asked about, and so is a hole that a row cut."""
        m = animal()
        m[40:90] = 0
        headless = self.other('headless', m)
        got, _ = self.make('headless-out', headless)
        self.assertIsInstance(got, R.Asks, str(got))
        gone, = [k for k in got.asks if k.startswith('missing ')]
        x, y = map(int, gone.split()[1].split(','))
        self.assertTrue(120 < x < 180 and 50 < y < 90, gone)
        self.assertIn('nothing here to take off', str(self.make('headless-take', headless, take={gone: 'why not'})[0]))
        got, _ = self.make('headless-let', headless, let={gone: 'this one has none'})
        self.assertIsInstance(got, R.Remade, str(got))
        with self.changed('hair.py', "np.save(D + 'alpha.npy', a)", "a[300:320, 140:160] = 0; np.save(D + 'alpha.npy', a)"):
            self.assertIn('missing 149,309', self.make('hole')[0].asks)

    def test_something_new_in_a_source(self):
        """What a fill copies is held against what it copied for the chosen picture, and not its distance alone."""
        for name, light in (('red', [.4, .02, .02]), ('as-bright', [.3, .07, .0])):       # the second is no brighter than the skin
            m = animal()
            m[116:125, 119:129] = light
            got, _ = self.make(name + '-out', self.other(name, m))
            self.assertIsInstance(got, R.Asks, name)
            self.assertEqual(list(got.asks), ['source 100,120'])
            self.assertIn('is not what lay there', got.asks['source 100,120'])
        got, _ = self.make('red-let', self.top / 'as-bright/master.tiff', let={'source 100,120': 'another place, then'})
        self.assertEqual(got.record['word'][0]['did'], 'filled from -24,+0 px beside it')

    def test_another_source_than_the_chosen_one(self):
        """A program that takes another source than it was given is asked about."""
        with self.changed('dust.py', 'for d in [pin] if pin else', 'for d in [[0, 24]] if i == 1 else [pin] if pin else'):
            got, _ = self.make('elsewhere')
        self.assertIsInstance(got, R.Asks, str(got))
        self.assertEqual([k.split()[0] for k in got.asks], ['source'])
        self.assertIn('was filled from +24,+0 px beside it, and here from +0,+24 px', str(got))

    def test_a_crumb_or_a_hair_that_is_gone(self):
        m = animal()
        m[285:296, 115:126] = m[285:296, 165:176]       # the third crumb is not there
        m[200, 240:285] = 0                             # nor is the hair
        got, _ = self.make('gone-out', self.other('gone', m))
        self.assertIn('crumb 3 of the chosen picture is not found', got.asks['crumb 120,290'])
        hair = next(k for k in got.asks if k.startswith('hair '))
        self.assertIn('is not given back on this merge', got.asks[hair])

    def test_a_word_answers_one_place_that_was_asked(self):
        """No word before the question, no square round many places, no word for a place that was not named; and each stands in the record."""
        beyond = {'outline 150,200,9999': 'fine', 'crumb 150,200,9999': 'fine'}
        self.assertIn('is no place', str(self.make('wave', self.new, let=beyond)[0]))
        fresh = self.other('fresh', animal(new=True) * 1.001)
        self.assertIn('nobody asked', str(self.make('early', fresh, take={'outline': 'fine'})[0]))
        self.assertIn('nobody asked', str(self.make('early', fresh, let={'crumb 200,140': 'its own'})[0]))
        got, _ = self.make('ask', fresh)
        spur = next(k for k in got.asks if k.startswith('outline'))
        beside = '%s %d,%d' % (spur.split()[0], int(spur.split()[1].split(',')[0]) + 3, int(spur.split(',')[1]))
        self.assertIn('nobody asked', str(self.make('beside', fresh, let={beside: 'near enough'})[0]))
        done, _ = self.make('named', fresh, let=dict.fromkeys(got.asks, 'looked at') | {spur: 'a spur'})
        said = {w['place']: w for w in R.tomllib.loads(pathlib.Path(f'{done.files[0]}.made.toml').read_text('utf-8'))['word']}
        self.assertEqual(sorted(said), sorted(got.asks))
        self.assertEqual((said[spur]['word'], said[spur]['reason'], said[spur]['asked']), ('let', 'a spur', got.asks[spur]))

    def test_a_row_that_says_nothing_changes(self):
        """It is measured. Light that is changed with no mark is refused, by whichever row."""
        red = 'm[300:320, 140:160] = [1, 0, 0]; '
        for file, was, now, words in (
                ('dust.py', "if sys.argv[1] == 'find':", "if sys.argv[1] == 'find':\n    " + red + "np.save(D + 'up.npy', m)", 'crumbs'),
                ('dust.py', "if sys.argv[1] == 'find':", "if sys.argv[1] == 'find':\n    np.load(D + 'up.npy', mmap_mode='r+')[300:320] = 1", 'crumbs'),
                ('edge.py', "np.save(D + 'alpha.npy', a)", red + "np.save(D + 'up.npy', m); np.save(D + 'alpha.npy', a)", 'outline')):
            with self.changed(file, was, now):
                self.assertIn(f"row {words!r} changed up.npy", str(self.make('hid')[0]))
        with self.changed('prep.py', "np.rot90(tifffile.imread(sys.argv[1]), 1)", "np.rot90(tifffile.imread(sys.argv[1]), 1) * np.float32(1.01)"):
            self.assertIn("row 'upright' says that it changes nothing", str(self.make('tint')[0]))
        with self.changed('finish.toml', 'gives = ["dust-half.npy"]', 'gives = ["dust-half.npy", "up.npy"]'):
            self.assertIn('says that it changes nothing, and gives up.npy anew', str(self.make('anew')[0]))

    def test_the_most_changed_comes_first(self):
        """The places come in the order of what they change in the finished file, with a picture three times as large."""
        m = animal(new=True)
        m[330:370, 20:26] = .022                        # larger than the spur, and dark
        got, _ = self.make('order-out', self.other('order', m))
        some = [k for k in got.asks if k.startswith('outline ')]
        self.assertEqual([int(k.split(',')[1]) > 300 for k in some], [False, True])
        self.assertRegex(got.asks[some[0]], r'in the finished file up to \d+ of 255')

    def test_the_source_of_a_fill(self):
        """A fill never looks for another source by itself: where the chosen one is not clean, it is asked about."""
        file = self.folder / 'chosen/things.json'
        kept = json.loads(file.read_text('utf-8'))['things']['crumbs'][0]
        self.assertEqual(kept['source'], [24, 0])
        m = animal()
        m[CRUMBS[0][1], CRUMBS[0][0] + 24] = .46        # one pale px in the source, too small to count as a crumb of its own
        m[CRUMBS[0][1] + 1, CRUMBS[0][0] + 25] = .46
        dirty = merge(self.top / 'dirty', m)
        with self.changed('finish.toml', '[from]', '[from]'):
            (self.folder / 'finish.toml').write_text(card(notes=self.notes + R.note_of(dirty)), 'utf-8')
            got, _ = self.make('dirty-out', dirty)
            self.assertIn('source 100,120', got.asks)
            self.assertIn('not clean', got.asks['source 100,120'])
            own = {k: 'its own' for k in got.asks if k.startswith('crumb ')}
            self.assertIn('nothing here to take off', str(self.make('dirty-take', dirty, let=own, take={'source 100,120': 'fine'})[0]))
            got, _ = self.make('dirty-let', dirty, let=own | {'source 100,120': 'another place, then'})
            self.assertLess(laid(got)[120, 100].max() // 257, 120)                         # filled, and not left white

    def test_no_debts_no_picture(self):
        """A merge that has neither a record nor a note is refused; with Strehl's record its debts are handed on."""
        got, _ = self.make('bare-out', self.bare)
        self.assertIn('nobody says what this merge owes', str(got))
        beside = pathlib.Path(f'{self.bare}.made.toml')
        beside.write_text(f'picture_sha256 = "{"0" * 64}"\nmarks = []\nowed = []\n')
        self.assertIn('nobody says', str(self.make('bare-out', self.bare)[0]), 'the record of another file was taken for its own')
        beside.write_text(f'picture_sha256 = "{R._sha(self.bare)}"\nmarks = ["NOT TIMED"]\nowed = ["A = b: NOT TIMED: a clock"]\n')
        got, _ = self.make('bare-out', self.bare)
        self.assertEqual((got.record['marks'], got.record['owed'], got.record['owed_by']), (['NOT TIMED'], ['A = b: NOT TIMED: a clock'], 'its record'))

    def test_a_row_says_what_it_does(self):
        """A mark taken out, a read of what nobody gave, a file that no row names: refused."""
        for was, now, words in (('mark = "drawn"\n', '', 'NO MARK'), ('"alpha.npy of hold"', '"alpha.npy"', 'say of which'),
                                ('"alpha.npy of hold"', '"alpha.npy of hair"', 'it is of hold by then'), ('["up-clean.npy", "alpha', '["wide.npy", "alpha', 'no row before it')):
            with self.changed('finish.toml', was, now):
                self.assertIn(words, str(self.make('form')[0]))
        with self.changed('look.py', "GAIN = 1.30", "GAIN = 1.30; np.load(D + 'dust-half.npy')"):
            self.assertIn("row 'look': it opens dust-half.npy, which its row does not read", str(self.make('unnamed')[0]))
        beside = self.top / 'layer.npy'
        np.save(beside, np.zeros(3))
        for line in (f"np.load({str(beside)!r})", f"__import__('cv2').imread({str(beside)!r})"):
            with self.changed('look.py', "GAIN = 1.30", "GAIN = 1.30; " + line):
                self.assertIn('no row names', str(self.make('outside')[0]))
        with self.changed('dust.py', 'out = m.copy()', 'out = m.copy(); out[0, 0] = 1'):
            self.assertIn('its own mask does not name', str(self.make('beyond')[0]))

    def test_the_guard(self):
        """A row that asks for more than its memory is ended, and nothing is made."""
        with self.changed('look.py', 'GAIN = 1.30', 'GAIN = 1.30; np.ones(3 << 27)'):
            got, _ = self.make('guard')
        self.assertIsInstance(got, MemoryError)
        self.assertIn('2.5 GB', str(got))

    def test_a_row_waits_for_its_memory(self):
        """Until its own and the PC's are free; and after half an hour it says so."""
        free, said = [4., 4., 40.], []
        with mock.patch.object(R.pace, 'available', lambda: free.pop(0) if len(free) > 1 else free[0]), mock.patch.object(R.time, 'sleep'):
            R._room(lambda text, **_: said.append(text))
            self.assertEqual((free, len(said)), ([40.], 1))
            free[:] = [4.]
            with mock.patch.object(R, 'WAIT', -1):
                self.assertRaises(MemoryError, R._room, lambda *_, **__: None)

    def test_another_library_is_said_aloud(self):
        """A changed version of a library is a loud word and no refusal."""
        now = R.versions()
        with mock.patch.object(R, 'versions', lambda: now | {'numpy': '9.9.9'}):
            got, said = self.make('library')
        self.assertIn(f"THE LIBRARIES ARE NOT THOSE OF THE CHOSEN PICTURE: numpy 9.9.9, not {now['numpy']}", said)
        self.assertEqual((got.same, got.record['made_with']['numpy']), (True, '9.9.9'))

    def test_nothing_is_written_over(self):
        got, _ = self.make('twice')
        with contextlib.redirect_stdout(io.StringIO()):
            S = bench.stack(self.old)
            for out, why in ((got.files[0], FileExistsError), (self.old.with_name('mine.tif'), ValueError), (self.top / 'x/a.jpg', R.Refused)):
                self.assertRaises(why, bench.remake, 'drawn-animal', on=S, out=out)
        self.assertEqual(sorted(p.name for p in self.old.parent.iterdir()), ['master.tiff', 'run.json'])

    def test_the_animal_must_be_its_own(self):
        small = merge(self.top / 'small', animal()[:200])
        self.assertIn('Its programs hold the places of one animal', str(self.make('small-out', small)[0]))

    def test_the_way_that_a_thing_moved(self):
        """Ground that lies 3 px further right is said to have moved by +3."""
        m = animal()
        m[170:231, 150:211] = np.roll(m[170:231, 150:211], 3, 1)       # with the crumb on it
        self.assertIn('moved by +3,+0 px', self.make('right-out', self.other('right', m))[0].asks['place 180,200'])

    def test_what_is_kept_is_there_and_unchanged(self):
        for file in ('outline.png', 'shown.png', 'round-the-fills.npz'):
            there = self.folder / 'chosen' / file
            there.rename(there.with_suffix('.away'))
            try:
                self.assertIn(f'chosen/{file} is missing', str(self.make('lost')[0]))
            finally:
                there.with_suffix('.away').rename(there)

    def test_all_the_files_or_none(self):
        real, n = R.closed.new, []

        @contextlib.contextmanager
        def full(file):
            n.append(file)
            if len(n) == 3:
                raise OSError('the disk is full')
            with real(file) as part:
                yield part
        with mock.patch.object(R.closed, 'new', full):
            self.assertIn('the disk is full', str(self.make('full')[0]))       # make() looks that nothing is left

    def test_check_finds_what_is_wrong(self):
        self.assertEqual(R.check(), [])
        for file, was, now, words in (('look.py', '1.30', '1.31', 'changed since'), ('README.md', '# A', '# Users: C:\\Users\\somebody\\x', 'something private'),
                                      ('finish.toml', 'licence = "MIT"\n', '', 'lacks licence'), ('finish.toml', 'by_hand = true\n', '', 'does not say by whom')):
            with self.changed(file, was, now):
                self.assertTrue([w for w in R.check() if words in w], (file, R.check()))


class TheRealOnes(unittest.TestCase):
    def test_they_are_sound(self):
        self.assertEqual(R.check(), [])

    def test_the_search_finds_them(self):
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(SH.shelf('the finished green scarab retouched')[0].kind, 'finish')
            self.assertRaises(SH.Refused, SH.use, 'green-scarab-a2')
        self.assertIn("remake('green-scarab-a2') prints its card", said.getvalue())


if __name__ == '__main__':
    unittest.main()
