"""`judge`: a blind deck of two renders. On a made animal, with truth known and faults put in on purpose. Run: python scripts/test-bench-judge.py

No engine is needed. With BENCH_PROGRAM, a strehl built from this source, two masters of the made beetle are judged as well: that takes the
graphics card, so follow the rules of your PC for sharing it.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench                                                       # noqa: E402
from bench import judge                                            # noqa: E402

J = sys.modules['bench.judge']
PROGRAM = os.environ.get('BENCH_PROGRAM')
sha = lambda data: hashlib.sha256(data).hexdigest()
SITES = [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2], [0, 0, 1], [0, 0, 2], [1, 0, 0], [1, 0, 2], [0, 1, 0], [0, 1, 2], [1, 1, 0], [1, 1, 1]]
SIZE, SHARP = 1200, 4
_kept = {}


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def soft(a, s):
    return cv2.GaussianBlur(a, (0, 0), s) if s else a


def animal():
    """The truth: a round animal with fine drawing on black ground, some of it dark. And where it is."""
    lot = np.random.default_rng(5)
    grain = soft(lot.standard_normal((SIZE, SIZE, 3)).astype(np.float32), 1.1)
    grain /= grain.std()
    wide = soft(lot.standard_normal((SIZE, SIZE)).astype(np.float32), 60)
    level = 350 * np.exp(1.1 * wide / wide.std())[..., None]
    i, j = np.mgrid[:SIZE, :SIZE] - SIZE / 2
    on = np.hypot(i, j) < 480
    calm = soft(lot.standard_normal((SIZE, SIZE)).astype(np.float32), 50)
    calm = (calm > .9 * calm.std())[..., None]
    return np.where(on[..., None], level * np.clip(1 + np.where(calm, .05, .4) * grain, .05, None), 1).astype(np.float32), on


def made(root):
    """A kept window over the whole made animal, written as the engine keeps one: eight planes, the fifth sharp."""
    if not _kept:
        _kept['room'] = tempfile.TemporaryDirectory(prefix='bench-judge-made-', dir=os.environ.get('STREHL_TEST_TMP'))
        folder = Path(_kept['room'].name) / 'kept'
        folder.mkdir()
        T, on = animal()
        lot, n, frames, at = np.random.default_rng(6), SIZE // 2, [], 0
        whole = soft(T, .8)
        with open(folder / 'planes.bin', 'wb') as f:
            for k in range(8):
                light = soft(T, 1.6 * abs(k - SHARP))
                light = light + lot.standard_normal(light.shape).astype(np.float32) * np.sqrt(1.8 + .4 * light)
                blocks = []
                for dx, dy, c in SITES:
                    data = np.clip(light[dy::2, dx::2, c], 0, 65535).round().astype('<u2').tobytes()
                    blocks.append([at, 0, sha(data)])
                    at += f.write(data)
                data = np.full(n * n, 100, '<u2').tobytes()                     # the noise variance comes last
                blocks.append([at, 0, sha(data)])
                at += f.write(data)
                frames.append({'plane': k + 20, 'chunk': 0, 'beta': [], 'blocks': blocks})
        flat = np.stack([whole[dy::2, dx::2, c] for dx, dy, c in SITES]).astype('<f4').tobytes()
        (folder / 'whole.f32').write_bytes(flat)
        text = json.dumps({'form': 3, 'build': 'b', 'rect': [0, 0, n, n], 'grid': [n, n], 'place': [0, 0, SIZE, SIZE], 'sites': SITES,
                           'thresholds': [1.0], 'recipe': {}, 'noise': [[1.8, .4]] * 3, 'whole_sha256': sha(flat), 'frames': frames}).encode()
        (folder / 'window.json').write_bytes(text)
        (folder / 'window.sha256').write_text(sha(text))
        _kept.update(folder=folder, T=T, on=on)
    return bench.Window(_kept['folder'], root / 'program', root, 0), _kept['T'], _kept['on']


def tearDownModule():
    if _kept:
        _kept['room'].cleanup()


def squares(file, size=90):
    """The upper squares of a card, by their place in the line, as somebody sees them."""
    a = cv2.imdecode(np.fromfile(file, np.uint8), cv2.IMREAD_COLOR)
    step = 3 * size + 8
    return [a[30:30 + 3 * size:3, k * step:k * step + 3 * size:3].astype(np.float32) for k in range(a.shape[1] // step)]


def looks(d, lead=1.03):
    """A reader who sees nothing but the cards: which side stands nearer to the shot, square by square."""
    out = {}
    for n, file in enumerate(d.files, 1):
        shot, a, b = squares(file)[:3]
        off = [float(np.sqrt((soft(v - shot, 1.) ** 2).mean())) for v in (a, b)]
        out[n] = 'alike' if max(off) < lead * min(off) else 'AB'[off[1] < off[0]]
    return out


class Decks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-judge-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ('BENCH_STORE', 'BENCH_HOME'):
            before = os.environ.get(name)
            os.environ[name] = str(self.root)
            self.addCleanup(lambda n=name, v=before: os.environ.__setitem__(n, v) if v is not None else os.environ.pop(n, None))
        self.w, self.T, self.on = made(self.root)
        self.old, self.new = soft(self.T, 1.8), soft(self.T, .5)
        self.count = 0

    def deck(self, old=None, new=None, **more):
        self.count += 1
        more = {'shots': self.w, 'lot': 11, 'animal': self.on} | more
        return quiet(judge, self.root / f'deck-{self.count}', {'the old one': self.old if old is None else old, 'the new one': self.new if new is None else new}, **more)

    def right(self, d):
        """The answers of somebody who knows the key."""
        return {q['n']: 'alike' if q['check'] == 'twin' else ('B' if q['false'] == 'A' else 'A') if q['check'] in J.FALSE else 'AB'[q['a'] != 1]
                for q in d._open()[0]['rows'] if q['n'] is not None}


class TheRead(Decks):
    def test_a_reader_of_the_pixels_finds_the_better_one(self):
        d = self.deck()
        r = d.read(looks(d), by='a reader of pixels')
        self.assertTrue(r.passed, repr(r))
        self.assertGreaterEqual(r.table['by lot']['nearer'], 7)
        self.assertEqual(r.table['by lot']['farther'], 0)
        turned = self.deck(self.new, self.old)
        r = turned.read(looks(turned), by='a reader of pixels')
        self.assertEqual(r.table['by lot']['nearer'], 0)
        self.assertGreaterEqual(r.table['by lot']['farther'], 7)
        self.assertGreater(r.numbers['farther'], 5 * r.numbers['nearer'])

    def test_the_numbers_over_every_cell(self):
        n = self.deck().read(self.right(self.deck()), by='x').numbers
        self.assertGreater(n['nearer'], 5 * n['farther'])
        self.assertGreater(n['blurred farther'], .5)
        blind = J._summed([{k: np.zeros((9, 9)) if k != 'real' else np.ones((9, 9), bool) for k in ('first', 'blurred', 'glints', 'real', 'flat')}],
                          mock.Mock(names=['a', 'b']))
        self.assertIn('No figure is told', blind['why'])

    def test_the_shot_is_the_sharp_plane(self):
        d = self.deck()
        planes = [q['planes'][0] for q in d._open()[0]['rows'] if q['kind'] == 'by lot']
        self.assertTrue(all(p == 20 + SHARP for p in planes), planes)

    def test_places_where_nothing_changed_are_counted_and_not_shown(self):
        new = self.old.copy()
        new[:600] = self.new[:600]
        d = self.deck(new=new)
        r = d.read(self.right(d), by='x')
        quiet_ones = [q for q in r.rows if q['n'] is None]
        self.assertTrue(quiet_ones)
        for q in r.rows:
            self.assertTrue(q['check'] or q['n'] is None or q['y'] < 660, q)
        self.assertTrue(all(q['y'] < 660 for q in r.rows if q['kind'] == 'largest'))
        self.assertEqual(sum(t['by numbers'] for t in r.table.values()), len(quiet_ones))

    def test_picked_places_stand_apart(self):
        d = self.deck(picked=[('its middle', (600, 600)), (500, 760)])
        r = d.read(self.right(d), by='x')
        self.assertEqual(sum(r.table['picked'].values()), 2)
        self.assertIn('PICKED', repr(r))
        self.assertEqual({(q['x'], q['y']) for q in r.rows if q['kind'] == 'picked' and not q['check']}, {(600, 600), (500, 760)})


class TheChecks(Decks):
    def test_a_twin_is_the_same_pixels_on_both_sides(self):
        d = self.deck()
        same = lambda file: (lambda s: np.array_equal(s[1], s[2]))(squares(file))
        twins = {q['n'] for q in d._open()[0]['rows'] if q['check'] == 'twin'}
        self.assertEqual({n for n, f in enumerate(d.files, 1) if same(f)}, twins)
        self.assertEqual(len(twins), 4)
        file = d.files[min(twins) - 1]                                          # must fail: one code changed
        a = cv2.imdecode(np.fromfile(file, np.uint8), cv2.IMREAD_COLOR)
        a[30 + 3 * 7, 278 + 3 * 5] ^= 1
        cv2.imencode('.png', a)[1].tofile(file)
        self.assertFalse(same(file))

    def test_who_fails_a_check_gets_no_counts(self):
        for name, wrong in (('alike', lambda q, s: 'alike'), ('left', lambda q, s: 'A'),
                            ('takes the spoilt side', lambda q, s: q['false'] if q['check'] in J.FALSE else s),
                            ('sees what is not there', lambda q, s: 'A' if q['check'] == 'twin' else s)):
            with self.subTest(name):
                d = self.deck()
                rows = {q['n']: q for q in d._open()[0]['rows'] if q['n'] is not None}
                r = d.read({n: wrong(rows[n], s) for n, s in self.right(d).items()}, by=name)
                self.assertFalse(r.passed)
                self.assertIsNone(r.table)
                self.assertTrue(repr(r).startswith('REFUSED, no counts'), repr(r))
                self.assertNotIn(' nearer,', repr(r))
                with self.assertRaisesRegex(ValueError, 'REFUSED'):
                    d.sheet(self.root / f'{name}.png')
                self.assertIsNone(judge(d.folder / 'record.json').table)

    def test_one_slip_is_forgiven_and_two_are_not(self):
        for kind in ('twin', 'blurred', 'again'):
            for slips in (1, 2):
                d = self.deck()
                rows = d._open()[0]['rows']
                said, left = self.right(d), slips
                for q in rows:
                    if q['check'] == kind and left:
                        said[q['n']] = 'A' if kind == 'twin' else q['false'] if kind == 'blurred' else 'BA'[said[q['of']] == 'B' and q['a'] == 1 or q['a'] != 1]
                        said[q['n']] = said[q['n']] if kind != 'again' else 'AB'[q['a'] == 1]
                        left -= 1
                self.assertEqual(d.read(said, by='x').passed, slips == 1, (kind, slips))

    def test_who_always_says_one_side_does_no_better_than_chance(self):
        wins = 0
        for lot in range(300):
            r = np.random.default_rng(lot)
            rows = [{'n': n, 'kind': 'by lot', 'check': '', 'a': int(r.integers(2))} for n in range(1, 11)]
            rows += [{'n': 11 + n, 'kind': k, 'check': k, 'a': 0, 'false': '' if k == 'twin' else 'AB'[r.integers(2)]}
                     for n, k in enumerate(['twin'] * 4 + ['blurred'] * 4 + ['planted'] * 4)]
            said = {q['n']: 'A' for q in rows}
            table, checks, passed = J.count(rows, said)
            self.assertFalse(passed)
            self.assertEqual(checks['twin'], (0, 4))
            wins += table['by lot'][0]
        self.assertLess(abs(wins / 3000 - .5), .03)
        for q in rows:                                                          # must fail: with the twins known and every spoilt side B it would pass
            q['false'] = q.get('false') and 'B'
        self.assertTrue(J.count(rows, said | {q['n']: 'alike' for q in rows if q['check'] == 'twin'})[2])
        self.assertFalse(J.count([q for q in rows if q['check'] != 'twin'], said)[2])       # and a deck without twins passes nobody


class TheKey(Decks):
    def test_nothing_in_the_deck_tells_before_the_answers(self):
        d = self.deck(picked=[('a word of its maker', (600, 600))])
        with self.assertRaisesRegex(ValueError, 'the key opens when the answers are filed'):
            d.key
        with self.assertRaisesRegex(ValueError, 'nobody has read'):
            d.counts
        rows = d._open()[0]['rows']
        words = {b'the old one', b'the new one', b'by lot', b'largest', b'blurred', b'planted', b'a word of its maker'}
        words |= {f'{q["x"]}, {q["y"]}'.encode() for q in rows}
        for f in d.folder.iterdir():
            data = f.read_bytes()
            self.assertFalse([w for w in words if w in data], f.name)
        self.assertNotIn('the new one', repr(d))
        with self.assertRaises(Exception):
            bench.look.__globals__['unseal'](d.folder / 'key.sealed')
        d.read(self.right(d), by='x')
        self.assertIn(b'the new one', (d.folder / 'record.json').read_bytes())        # the same search finds them afterwards

    def test_the_hash_stands_before_the_key_is_opened(self):
        d, order = self.deck(), []
        said = self.right(d)
        real, new = J._get_key, J.closed.new
        with mock.patch.object(J, '_get_key', lambda *a: order.append('key') or real(*a)), \
                mock.patch.object(J.closed, 'new', lambda f: order.append(Path(f).name) or new(f)):
            d.read(said, by='x')
        self.assertEqual(order[:3], ['answers-hash.txt', 'answers.json', 'key'])
        self.assertEqual((d.folder / 'answers-hash.txt').read_text().strip(), sha((d.folder / 'answers.json').read_bytes()))

    def test_a_key_that_was_opened_first_is_told_for_good(self):
        d = self.deck()
        said = self.right(d)
        self.assertTrue(d.give_up())
        again = judge(d.folder)                                                 # another session
        r = again.read(said, by='x')
        self.assertTrue(r.late and repr(r).startswith('LATE'))
        self.assertTrue(judge(d.folder).counts.late and judge(d.folder / 'record.json').late)
        s = quiet(d.sheet, self.root / 'late.png')
        self.assertTrue(s.codes.size)
        ok = self.deck()
        ok.read(said, by='x')
        ok.give_up()                                                            # after the answers it is no fault
        self.assertFalse(ok.counts.late)

    def test_answers_are_filed_once_and_whole(self):
        d = self.deck()
        said = self.right(d)
        with self.assertRaisesRegex(ValueError, 'No answer yet: 1.*Nothing was filed'):
            d.read({n: s for n, s in said.items() if n != 1})
        with self.assertRaisesRegex(ValueError, 'Not understood: 2'):
            d.read(said | {2: 'perhaps'})
        self.assertFalse(d.filed or (d.folder / 'answers-hash.txt').exists())
        d.read(said, by='x')
        with self.assertRaisesRegex(ValueError, 'was read, and its answers are filed'):
            d.read(said, by='y')
        file = d.folder / 'answers.json'
        file.write_text(file.read_text().replace('alike', 'A', 1))
        with self.assertRaisesRegex(ValueError, 'changed after they were filed'):
            d.counts

    def test_a_key_that_was_changed_is_no_key(self):
        d = self.deck()
        data = bytearray((d.folder / 'key.sealed').read_bytes())
        data[len(data) // 2] ^= 1
        (d.folder / 'key.sealed').write_bytes(bytes(data))
        with self.assertRaisesRegex(ValueError, 'not as it was sealed'):
            d.read({n: 'A' for n in range(1, d.cards + 1)})

    def test_the_record_counts_the_same_and_holds_no_path(self):
        d = self.deck()
        r = d.read(self.right(d), by='x')
        text = (d.folder / 'record.json').read_text('utf-8')
        self.assertEqual(judge(d.folder / 'record.json').table, r.table)
        self.assertNotIn(self.root.name, text)
        note = json.loads(text)                                                 # must fail: two sides changed
        for q in [q for q in note['key']['rows'] if q['kind'] == 'by lot' and not q['check']][:2]:
            q['a'] = 1 - q['a']
        (self.root / 'other.json').write_text(json.dumps(note), 'utf-8')
        self.assertNotEqual(judge(self.root / 'other.json').table, r.table)


class ThePlaces(Decks):
    def places(self, d):
        return [(q['x'], q['y'], q['kind'], q['check'], q['n']) for q in d._open()[0]['rows']]

    def test_the_same_lot_is_the_same_deck(self):
        a, b, c = self.deck(), self.deck(), self.deck(lot=12)
        self.assertEqual(self.places(a), self.places(b))
        self.assertEqual([Path(f).read_bytes() for f in a.files], [Path(f).read_bytes() for f in b.files])
        self.assertNotEqual(self.places(a), self.places(c))
        self.assertNotEqual(self.places(self.deck(lot=None)), self.places(self.deck(lot=None)))

    def test_places_by_lot_stand_on_the_animal(self):
        on = lambda m, q: m[q['y'] - 20:q['y'] + 20, q['x'] - 20:q['x'] + 20]
        for how in ({}, {'animal': None}):
            for q in self.deck(**how)._open()[0]['rows']:
                if q['kind'] == 'the ground':
                    self.assertFalse(on(self.on, q).any())
                elif q['kind'] in ('by lot', 'largest', 'flat dark'):
                    self.assertGreaterEqual(on(self.on, q).mean(), 1 if not how else .8, (q, how))
        aside = np.roll(self.on, 400, 1)                                        # must fail: a mask that lies beside it
        rows = self.deck(animal=aside)._open()[0]['rows']
        self.assertTrue(any(not on(self.on, q).all() for q in rows if q['kind'] == 'by lot'))
        self.assertTrue(all(on(aside, q).all() for q in rows if q['kind'] == 'by lot'))

    def test_the_largest_differ_most_and_places_stand_apart(self):
        new = self.old.copy()
        new[480:560, 640:720] += 300
        d = self.deck(new=new)
        big = [q for q in d._open()[0]['rows'] if q['kind'] == 'largest']
        self.assertTrue(max(abs(big[0]['x'] - 680), abs(big[0]['y'] - 520)) <= 80, big[0])
        d = self.deck(seen=[(600, 600)])
        spots = [(q['x'], q['y']) for q in d._open()[0]['rows'] if not q['check'] and q['kind'] != 'largest'] + [(600, 600)]
        self.assertTrue(all(max(abs(a - c), abs(b - e)) >= J.FAR for k, (a, b) in enumerate(spots) for c, e in spots[:k]), spots)


class WhatItTakes(Decks):
    def finished(self, a):
        return np.round(np.clip(a / 2500, 0, 1) ** (1 / 2.2) * 65535).astype(np.uint16)

    def test_finished_pictures_are_judged_by_form_without_shots(self):
        d = self.deck(self.finished(self.old), self.finished(self.new), shots=())
        r = d.read(self.right(d), by='x')
        self.assertTrue(all('by form' in k for k in r.table))
        self.assertIsNone(r.numbers)
        with self.assertRaisesRegex(ValueError, 'no place of this deck has a single shot'):
            d.sheet(self.root / 'a.png')
        with self.assertRaisesRegex(ValueError, 'like='):
            self.deck(self.finished(self.old), self.finished(self.new))

    def test_what_is_refused_leaves_nothing(self):
        for told, more in (('not of one kind', {'new': self.finished(self.new)}), ('whole numbers', {'many': {'by lott': 3}}), ('checks= is 2', {'checks': 1}),
                           ('outside the picture', {'picked': [(5, 5)]}), ('not whole light', {'new': self.new[:900]}), ('size=', {'size': 300}),
                           ('holds a path', {'picked': [('C:\\one\\two', (600, 600))]}), ('not all|animal=', {'animal': np.zeros((150, 150))})):
            with self.subTest(told), self.assertRaisesRegex(ValueError, told):
                self.deck(**more)
            self.assertFalse(list(self.root.glob('deck-*')) + list(self.root.glob('.part-*')))
        (self.root / 'deck-99').mkdir()
        self.count = 98
        with self.assertRaises(FileExistsError):
            self.deck()

    def test_the_telephone_page_is_read_by_the_deck(self):
        d = self.deck()
        page = d.page.read_text('utf-8')
        mark = re.search('"mark": "([0-9a-f]{8})"', page)[1]
        self.assertEqual(page.count('<img '), d.cards)
        text = f'Questions {mark}\n' + '\n'.join(f'{n}: {s}. a word' for n, s in self.right(d).items())
        with self.assertRaisesRegex(ValueError, 'another page'):
            d.read(text.replace(mark, 'abcdef12'))
        r = d.read(text, by='its person')
        self.assertTrue(r.passed)
        self.assertEqual(r.rows[0]['why'], 'a word')

    def test_the_sheet_for_the_person(self):
        d = self.deck(picked=[('the seam', (600, 600))])
        d.read(self.right(d), by='a fresh reader')
        s = quiet(d.sheet, self.root / 'new.png', title='The new merge is nearer', prices=['two faint patches'])
        self.assertLess(s.codes.shape[0], 8000)
        self.assertEqual(s.codes.shape[1], 1224)
        self.assertTrue(next(iter(s.cuts))[0].startswith('PICKED: the seam'), list(s.cuts)[0])
        self.assertTrue(any(t.startswith('BY LOT') for t, _ in s.cuts))
        with mock.patch.object(J, 'TALL', 4000):
            low = quiet(d.sheet, self.root / 'low.png')
        self.assertLess(low.codes.shape[0], 4000)
        with self.assertRaises(FileExistsError):
            d.sheet(self.root / 'new.png')

    def test_a_window_of_another_photograph_is_refused(self):
        pair = mock.Mock()
        pair.base.S.turn, pair.base.S.master = 0, 'x'
        lot = np.random.default_rng(1)
        with mock.patch.object(J.ph, 'opened', lambda p: (self.old / 9000).astype(np.float32)):
            m = J._matrix([self.w], pair)
        self.assertLess(np.abs(m * 9000 - np.eye(3)).max(), .2)
        with mock.patch.object(J.ph, 'opened', lambda p: np.rot90(self.old).copy() / 9000), self.assertRaisesRegex(ValueError, 'not of this photograph'):
            J._matrix([self.w], pair)


@unittest.skipUnless(PROGRAM, 'NOT RUN: BENCH_PROGRAM names no strehl')
class TwoMasters(unittest.TestCase):
    """The made beetle, merged by a real strehl: a master, the same pixels under another white, and the same blurred."""

    @classmethod
    def setUpClass(cls):
        import tifffile
        temp = tempfile.TemporaryDirectory(prefix='bench-judge-', dir=os.environ.get('STREHL_TEST_TMP'))
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        patch = mock.patch.dict(os.environ, {'BENCH_STORE': str(cls.root)})
        patch.start()
        cls.addClassCleanup(patch.stop)
        cls.m = m = bench.made_stack()
        cls.w = quiet(bench.window, m.stack, at=m.places['pit'], size=600, store=m.store).wide
        for n in ('sharp', 'white', 'soft'):
            (cls.root / n).mkdir()
        cls.sharp = cls.root / 'sharp/master.tiff'
        with bench._pace.held('a master of the made beetle', 2):
            bench._run([PROGRAM, 'stack', m.stack, '--merge', 'pyramid', '--srgb', '--out', cls.root / 'photo.tiff', '--linear-master', cls.sharp],
                       bench._environment(cls.root, bench.RENDER | bench.PACE), cls.root / 'log.txt')
        data = cls.sharp.read_bytes()
        white = re.search(rb'"white":([0-9.]+)', data)
        lower = f'{float(white[1]) * .7:.12f}'[:len(white[1])].encode()
        (cls.root / 'white/master.tiff').write_bytes(data[:white.start(1)] + lower + data[white.end(1):])
        (cls.root / 'soft/master.tiff').write_bytes(data)
        a = tifffile.memmap(cls.root / 'soft/master.tiff', mode='r+')
        a[:] = soft(np.array(a), 1.6)
        a.flush()

    def deck(self, name, a, b, **more):
        return quiet(judge, self.root / name, {'old': self.root / a, 'new': self.root / b}, **{'shots': self.w, 'lot': 3, 'many': {'largest': 6}} | more)

    def test_another_white_is_no_matter_of_a_place(self):
        d = self.deck('deck-white', 'sharp', 'white')
        key = d._open()[0]
        self.assertTrue(all(q['shown'] <= 0 for q in key['rows'] if not q['check']), 'the same pixels must look the same')
        self.assertIn('for itself', key['held'])
        S = quiet(bench.stack, self.root / 'sharp/master.tiff'), quiet(bench.stack, self.root / 'white/master.tiff')
        a, b = (quiet(bench.develop, s).whole() for s in S)
        self.assertGreater(np.abs(a[::4, ::4].astype(int) - b[::4, ::4]).max() / 257, J.ALIKE)     # must fail: each under its own white

    def test_the_sharper_master_is_nearer(self):
        d = self.deck('deck-soft', 'soft', 'sharp')
        r = d.read(looks(d), by='a reader of pixels')
        self.assertTrue(r.passed, repr(r))
        self.assertEqual(r.table['largest']['farther'], 0, repr(r))
        self.assertGreaterEqual(r.table['largest']['nearer'], 4, repr(r))
        self.assertGreater(r.numbers['blurred farther'], .5)
        self.assertFalse(list((self.root / 'tmp').glob('judge-*')))


if __name__ == '__main__':
    unittest.main()
