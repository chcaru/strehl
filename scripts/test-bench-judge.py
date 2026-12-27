"""`judge`: a blind deck of two renders. On a made animal, with truth known and faults put in on purpose. Run: python scripts/test-bench-judge.py

No engine is needed. With BENCH_PROGRAM, a strehl built from this source, two masters of the made beetle are judged as well: that takes the
graphics card, so follow the rules of your PC for sharing it.

Memory: `made_stack()`, which the class TwoMasters and the sets of the other calls write once, draws six planes side by side and takes some 2 GB
while it does. Under a limit of 2.5 GB for a process it can fail with a MemoryError that is no fault of the call and no leak. So run one set at a time,
each in a process of its own, with 3 GB for it; or let `made_stack()` write its folder in BENCH_STORE first, by itself, and start the set after it.
"""
import base64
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


DEEP = (480, 600), (720, 600)      # a pillar that is sharp in the first plane, and a pillar of the fifth with a pit of the first round it


def made(root, deep=False):
    """A kept window over the whole made animal, written as the engine keeps one: eight planes, the fifth sharp."""
    if deep not in _kept:
        room = tempfile.TemporaryDirectory(prefix='bench-judge-made-', dir=os.environ.get('STREHL_TEST_TMP'))
        folder = Path(room.name) / 'kept'
        folder.mkdir()
        T, on = animal()
        lot, n, frames, at = np.random.default_rng(6), SIZE // 2, [], 0
        whole = soft(T, .8)
        i, j = np.mgrid[:SIZE, :SIZE]
        (a, b), (c, d) = DEEP
        far = np.hypot(i - d, j - c)
        first = ((np.hypot(i - b, j - a) < 23) | (far > 23) & (far < 60))[..., None]
        with open(folder / 'planes.bin', 'wb') as f:
            for k in range(8):
                light = soft(T, .8 * abs(k - SHARP))
                light = np.where(first, soft(T, .8 * k), light) if deep else light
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
        _kept[deep] = room, folder, T, on
    _, folder, T, on = _kept[deep]
    return bench.Window(folder, root / 'program', root, 0), T, on


def tearDownModule():
    for room, *_ in _kept.values():
        room.cleanup()


def squares(file, size=90):
    """The upper squares of a card, by their place in the line, as somebody sees them."""
    a = cv2.imdecode(np.fromfile(file, np.uint8), cv2.IMREAD_COLOR)
    step = -(-(3 * size + 4) // 8) * 8
    return [a[30:30 + 3 * size:3, k * step:k * step + 3 * size:3].astype(np.float32) for k in range(a.shape[1] // step)]


def looks(d, lead=1.03):
    """A reader who sees nothing but the cards: which side stands nearer to the shot, square by square."""
    out = {}
    for n, file in enumerate(d.files, 1):
        shot, a, b = squares(file)[:3]
        off = [float(np.sqrt((soft(v - shot, 1.) ** 2).mean())) for v in (a, b)]
        out[n] = 'alike' if max(off) < lead * min(off) else 'AB'[off[1] < off[0]]
    return out


def the_key_says(d):
    """The answers of somebody who knows the key."""
    return {q['n']: 'alike' if q['check'] in ('twin', 'grain') else ('B' if q['false'] == 'A' else 'A') if q['check'] in J.FALSE else 'AB'[q['a'] != 1]
            for q in d._open()[0]['rows'] if q['n'] is not None}


def secrets_():
    return os.urandom(4).hex()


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

    def heads(self, d, **more):
        """The words above a sheet, and the sheet."""
        module, said = sys.modules['bench.sheet'], []
        real = module.sheet
        with mock.patch.object(module, 'sheet', lambda *a, **k: said.append(k['head']) or real(*a, **k)):
            s = quiet(d.sheet, self.root / f'{d.folder.name}.png', **more)
        return ' '.join(said[-1]), s

    def right(self, d):
        return the_key_says(d)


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
        self.assertIn('blind here', self.summed(blurred=0)['why'])

    def summed(self, **more):
        """The figure of 10 x 10 cells that all say the same, but for what is given."""
        all_ = lambda v: np.zeros((10, 10)) + v
        f = {'first': all_(-1), 'blurred': all_(1), 'slight': [all_(1), all_(1)], 'strong': [all_(1), all_(1)], 'glints': all_(0) > 0, 'real': all_(1) > 0,
             'flat': all_(0) > 0, 'grain': [all_(1), all_(1)]}
        return J._summed([f | {k: all_(v) if np.isscalar(v) else v for k, v in more.items()}], mock.Mock(names=['the old one', 'the new one']))

    def test_no_figure_where_a_slight_blur_reads_as_nearer(self):
        crisp = self.T + .3 * (self.T - soft(self.T, 1.2))                      # a finish that draws more strongly than the shots are
        crisp = np.maximum(soft(crisp, .5), 0)
        n = self.deck(crisp, soft(crisp, .7))._open()[0]['numbers']
        self.assertGreater(n['blurred farther'], .9)                            # the coarse check alone lets it pass
        self.assertGreater(n['slight blur'][0][0], 300)                         # and the harm would be told as a gain
        self.assertIn('No figure by numbers on this deck', n['why'])
        self.assertIn('times as strongly as the single shots', n['why'])
        self.assertNotIn('nearer', n)
        n = self.deck(self.old, soft(self.old, .7))._open()[0]['numbers']       # and where none is stronger, the same harm is called one
        self.assertGreater(n['farther'], 5 * n['nearer'])
        self.assertGreater(n['slight blur'][0][1], 4 * n['slight blur'][0][0])

    def test_either_picture_must_pass_the_slight_blur(self):
        at = lambda n: np.where(np.arange(100).reshape(10, 10) < n, -1., 1.)    # so many cells read as nearer
        self.assertNotIn('why', self.summed(slight=[at(20), at(20)]))
        self.assertIn('"the old one" blurred', self.summed(slight=[at(21), at(0)])['why'])
        self.assertIn('"the new one" blurred', self.summed(slight=[at(0), at(21)])['why'])
        few = np.where(np.arange(100).reshape(10, 10) < 19, 1., 0)              # it moves too little to say anything
        self.assertIn('No figure', self.summed(slight=[few, few])['why'])

    def test_glint_cells_are_left_out_of_both_figures(self):
        k = np.arange(100).reshape(10, 10)
        n = self.summed(first=np.where(k < 60, -1., 1.), glints=(k < 10) | (k >= 95))
        self.assertEqual([n[w] for w in ('nearer', 'farther', 'glint cells', 'nearer without glints', 'farther without glints')], [60, 40, 15, 50, 35])

    def test_the_counts_say_how_strongly_both_are_drawn(self):
        all_ = lambda v: np.zeros((10, 10)) + v
        said = lambda a, b, **k: J.of_strength(self.summed(strong=[all_(a), all_(b)], **k), ['the old one', 'the new one'])
        self.assertEqual(said(1.06, 1.07), ('Drawn against the single shots: "the old one" 1.06 times as strongly, "the new one" 1.07 times.', ''))
        self.assertIn('not equally strong', said(1.06, 1.10)[1])
        self.assertIn('not equally strong', said(1.06, 1.02)[1])
        self.assertIn('1.06 times', said(1.06, 1.07, slight=[all_(0)] * 2)[0])  # also where the figure is withheld
        self.assertIn('not told: only 5 cells', said(1, 1, real=np.arange(100).reshape(10, 10) < 5)[0])
        self.assertIn('not told', J.of_strength(None, ['a', 'b'])[0])
        self.assertIn('older', J.of_strength({'cells': 99}, ['a', 'b'])[0])
        d = self.deck()                                                         # blurred by 1.8 px, and by 0.5
        r = d.read(self.right(d), by='x', before=0)
        a, b = r.numbers['drawn']
        self.assertGreater(b, a + .1)
        head, _ = self.heads(d, rows=1)
        for text in (repr(r), head):
            self.assertIn(f'"the old one" {a:.2f} times as strongly, "the new one" {b:.2f} times. These two are not equally strong: the verdict speaks about strength too.', text)
        self.assertIn('truer to the single shots, not which is more beautiful', head)
        d = self.deck(self.new, self.new * np.float32([1.3, 1, 1]))             # another colour, and drawn as strongly
        r = d.read(self.right(d), by='x', before=0)
        self.assertNotIn('not equally strong', repr(r) + self.heads(d, rows=1)[0])

    def test_grain_is_told_or_said_not_to_be(self):
        names = ['the old one', 'the new one']
        self.assertIn('not told: too few flat cells, 0 of the 20', J.of_grain(self.summed(), names))
        self.assertIn('can read as nearer, by eye and by numbers', J.of_grain(self.summed(slight=[np.zeros((10, 10))] * 2), names))      # also without a figure
        flat = np.arange(100).reshape(10, 10) < 20
        more = J.of_grain(self.summed(flat=flat, grain=[flat * 1., flat * 1.5]), names)
        self.assertIn('1.50 times', more)
        self.assertIn('some of what is nearer may be grain', more)
        self.assertNotIn('may be grain', J.of_grain(self.summed(flat=flat, grain=[flat * 1., flat * 1.]), names))
        self.assertIn('not told', J.of_grain(None, names))
        d = self.deck()
        text = repr(d.read(self.right(d), by='x', before=0))
        self.assertIn('Grain', text)

    def test_the_shots_stand_in_the_light_of_the_first_picture(self):
        """The whole way of a shot from the camera's colours to the card."""
        d = self.deck(self.T, self.new)
        for q in d._open()[0]['rows']:
            if q['kind'] == 'by lot' and not q['check'] and q['n']:
                shot, a, b = squares(d.files[q['n'] - 1])[:3]
                self.assertLess(abs(float(shot.mean() / [a, b][q['a']].mean()) - 1), .06, q)

    def test_the_shot_is_the_sharp_plane(self):
        d = self.deck()
        planes = [q['planes'][0] for q in d._open()[0]['rows'] if q['kind'] == 'by lot']
        self.assertTrue(all(p == 20 + SHARP for p in planes), planes)

    def test_a_deep_place_has_two_shots_each_in_its_column(self):
        w, T, _ = made(self.root, deep=True)
        d = self.deck(shots=w, picked=[('a pillar', DEEP[0]), ('a pit round one', DEEP[1])], many={'by lot': 1, 'largest': 1})
        rows = {q['words']: q for q in d._open()[0]['rows'] if q.get('words') and not q['check']}
        self.assertEqual([rows[k]['planes'] for k in ('a pillar', 'a pit round one')], [[20, 24], [24, 20]])
        i, j = np.mgrid[:90, :90] - 45
        inside, round_it = np.hypot(i, j) < 18, (np.hypot(i, j) > 27) & (np.hypot(i, j) < 38)
        drawn = lambda a, where: float((((a - soft(a, 2.)) ** 2).mean(-1))[where].mean())
        for q in rows.values():
            line = squares(d.files[q['n'] - 1])
            self.assertEqual(len(line), 4)
            self.assertGreater(drawn(line[0], inside), 2 * drawn(line[3], inside), q)
            self.assertGreater(drawn(line[3], round_it), 2 * drawn(line[0], round_it), q)

    def test_the_cards_show_what_the_key_says(self):
        d = self.deck()
        key, cuts = d._open()
        mine = [q for q in key['rows'] if q['n'] is not None and not q['check']]
        self.assertEqual({q['a'] for q in mine}, {0, 1})
        seen = lambda c: J._shown(J._middle(c, 90), J._Codes, 0, None, None)[..., ::-1]
        drawn = lambda c: float(((c.astype(np.float32) - soft(c.astype(np.float32), 2.)) ** 2).mean())
        for q in mine:
            line = squares(d.files[q['n'] - 1])
            for side, which in ((1, q['a']), (2, 1 - q['a'])):
                np.testing.assert_array_equal(line[side], seen(cuts[f'{q["n"]}-{which}']))
            self.assertGreater(drawn(cuts[f'{q["n"]}-1']), drawn(cuts[f'{q["n"]}-0']))      # the new one is the sharper here

    def test_a_small_change_is_shown_and_a_smaller_one_is_not(self):
        a = (self.old / 2500).clip(0, .8) ** (1 / 2.2) * 65535
        for by, shown in ((1, False), (3, True)):
            d = self.deck(a.astype(np.uint16), (a + by * 257).astype(np.uint16), shots=())
            self.assertEqual({q['n'] is not None for q in d._open()[0]['rows'] if q['kind'] == 'by lot' and not q['check']}, {shown}, by)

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
        tags = re.findall('src="data:image/jpeg;base64,([^"]+)"', d.page.read_text('utf-8'))
        self.assertEqual(len(tags), d.cards)
        for n, tag in enumerate(tags, 1):                                       # and on the telephone
            a = cv2.imdecode(np.frombuffer(base64.b64decode(tag), np.uint8), cv2.IMREAD_COLOR)[30:]
            self.assertEqual(np.array_equal(a[:, 280:550], a[:, 560:830]), n in twins, n)
        file = d.files[min(twins) - 1]                                          # must fail: one code changed
        a = cv2.imdecode(np.fromfile(file, np.uint8), cv2.IMREAD_COLOR)
        a[30 + 3 * 7, 280 + 3 * 5] ^= 1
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
                self.assertTrue(r.table is None and r.numbers is None and r.chance is None)
                self.assertFalse([q for q in r.rows if 'new is' in q])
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

    def test_a_slip_in_each_kind_of_spoilt_side_is_two(self):
        d = self.deck()
        said = self.right(d)
        for kind in J.FALSE:
            q = next(q for q in d._open()[0]['rows'] if q['check'] == kind)
            said[q['n']] = q['false']
        self.assertFalse(d.read(said, by='x').passed)
        d = self.deck(checks=2)                                                 # and with two of each not one is forgiven
        said = self.right(d)
        q = next(q for q in d._open()[0]['rows'] if q['check'] == 'blurred')
        self.assertFalse(d.read(said | {q['n']: 'alike'}, by='x').passed)

    def test_a_place_comes_again_with_its_sides_changed(self):
        rows = self.deck()._open()[0]['rows']
        first = {q['n']: q for q in rows if not q['check']}
        again = [q for q in rows if q['check'] == 'again']
        self.assertEqual(len(again), 4)
        for q in again:
            self.assertEqual((q['a'], q['x'], q['y']), (1 - first[q['of']]['a'], first[q['of']]['x'], first[q['of']]['y']))

    def test_a_blur_is_made_strong_enough_to_be_seen(self):
        for soft_, least in ((.5, 2), (4, 3)):
            d = self.deck(soft(self.T, soft_ + .4), soft(self.T, soft_))
            rows = [q for q in d._open()[0]['rows'] if q['check'] in J.FALSE]
            self.assertEqual(sorted(q['false'] for q in rows), ['A'] * 4 + ['B'] * 4)
            self.assertTrue(all(q['by'] >= least for q in rows if q['check'] == 'blurred'), rows)
            for q in rows:
                a = cv2.imdecode(np.fromfile(d.files[q['n'] - 1], np.uint8), cv2.IMREAD_COLOR).astype(np.float32)[30:]
                a = a.reshape(2, a.shape[0] // 2, *a.shape[1:])[:, :270, :]
                self.assertGreaterEqual(max(np.sqrt(((r[:, 280:550] - r[:, 560:830]) ** 2).mean()) for r in a), 1.9, q)

    def test_chance_is_of_the_places_by_lot_alone(self):
        row = lambda n, kind: {'n': n, 'x': 1, 'y': 1, 'kind': kind, 'check': '', 'a': 1, 'shot': True}
        rows = [*(row(n, 'by lot') for n in range(1, 5)), *(row(n, 'largest') for n in range(5, 15))]
        tests = [{'n': 15 + k, 'x': 1, 'y': 1, 'kind': c, 'check': c, 'a': 1, 'false': 'B', 'shot': True} for k, c in enumerate(('twin', 'blurred', 'planted'))]
        said = {str(q['n']): ['A', ''] for q in rows + tests} | {'1': ['B', ''], '15': ['alike', '']}
        c = J.Counts({'names': ['o', 'n'], 'rows': rows + tests}, said, 'x')
        self.assertTrue(c.passed)
        self.assertAlmostEqual(c.chance, J._by_chance(3, 4))
        self.assertNotAlmostEqual(c.chance, J._by_chance(13, 14))

    def test_sides_are_spoilt_from_either_picture(self):
        spoilt = [q['a'] for lot in range(4) for q in self.deck(lot=lot)._open()[0]['rows'] if q['check'] in (*J.FALSE, 'grain')]
        self.assertTrue(12 < sum(spoilt) < 36, spoilt)

    def test_sides_are_spoilt_equally_often_with_odd_numbers_too(self):
        rows = self.deck(checks=3)._open()[0]['rows']
        self.assertEqual(sorted(q['false'] for q in rows if q['check'] in J.FALSE), ['A'] * 3 + ['B'] * 3)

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


class TheGrain(Decks):
    def cards(self, d):
        return [q for q in d._open()[0]['rows'] if q['check'] == 'grain']

    def test_one_side_has_the_grain_of_a_shot(self):
        d = self.deck(self.T, self.T, many={'by lot': 1, 'largest': 0, 'flat dark': 0, 'the ground': 0})
        every = self.cards(d)
        self.assertEqual(len(every), 4)
        self.assertEqual(sorted(q['false'] for q in every), ['A', 'A', 'B', 'B'])
        fine = lambda a: float((a - soft(a, 1.)).std())
        for q in every:
            shot, a, b = squares(d.files[q['n'] - 1])[:3]
            bad, good = (a, b) if q['false'] == 'A' else (b, a)
            self.assertGreater(np.abs(bad - good).mean(), .3, q)
            self.assertLess(abs(float(bad.mean() / good.mean()) - 1), .02, q)   # grain, and no other light
            own = float(((shot - good) - soft(shot - good, 1.)).std())          # what the shot itself has more than the truth
            added = float(((bad - good) - soft(bad - good, 1.)).std())
            self.assertTrue(.3 < added / own < 1.5, (added, own, fine(good)))

    def test_who_takes_grain_for_drawing_is_told_so_and_keeps_the_counts(self):
        d = self.deck()
        said = self.right(d) | {q['n']: q['false'] for q in self.cards(d)[:3]}
        r = d.read(said, by='x', before=0)
        self.assertTrue(r.passed)
        self.assertEqual(r.checks['grain'], (1, 4))
        self.assertIn('This reader took added grain for drawing at 3 of 4: read "nearer" with that.', repr(r))
        s = quiet(d.sheet, self.root / 'new.png')
        self.assertIn('at 3 of 4', self.head(d))
        self.assertLess(s.codes.shape[0], 8000)
        d = self.deck()
        self.assertIn('at none of 4', repr(d.read(self.right(d) | {self.cards(d)[0]['n']: 'AB'[self.cards(d)[0]['false'] == 'A']}, by='x')))

    def head(self, d):
        module = sys.modules['bench.sheet']
        with mock.patch.object(module, 'sheet', wraps=module.sheet) as s:
            quiet(d.sheet, self.root / f'head-{secrets_()}.png')
        return ' '.join(s.call_args.kwargs['head'])

    def test_the_sheet_says_chance_and_grain(self):
        d = self.deck()
        r = d.read(self.right(d), by='x', before=0)
        text = self.head(d)
        self.assertIn('Chance alone: a coin does as well or as badly in', text)
        self.assertIn('Grain', text)
        self.assertIn(J.of_grain(r.numbers, r.names), text)

    def test_without_windows_no_grain_is_tried_and_the_counts_say_so(self):
        codes = [J.np.round(J._curve(a / 3000) * 65535).astype(np.uint16) for a in (self.old, self.new)]
        d = self.deck(*codes, shots=())
        self.assertFalse(self.cards(d))
        text = repr(d.read(self.right(d), by='x'))
        self.assertIn('was not tried', text)
        self.assertIn('not told', text)


class TheKey(Decks):
    def test_the_reader_says_how_many_decks_came_before(self):
        d = self.deck()
        copy = self.root / 'copy'
        shutil.copytree(d.folder, copy)
        judge(copy).give_up()                                                   # what no file of the deck itself can know
        self.assertFalse(d._open()[0].get('opened'))
        self.assertIn('How many decks of these two pictures', d.page.read_text('utf-8'))
        self.assertIn('before=', repr(d))
        mark, last = d._mark, d.cards + 1
        said = lambda more: f'Questions {mark}\n' + '\n'.join(f'{n}: {v}' for n, v in self.right(d).items()) + more
        with self.assertRaisesRegex(ValueError, 'how many decks'):
            d.read(said(f'\n{last}: perhaps'), by='x')
        with self.assertRaisesRegex(ValueError, 'before='):
            d.read(self.right(d), by='x', before=-1)
        self.assertFalse(d.filed)
        r = d.read(said(f'\n{last}: 2 or more'), by='x')
        self.assertEqual(r.before, 2)
        self.assertIn('had read 2 decks of these two before', repr(r))
        self.assertIn('had read 2 decks', repr(judge(d.folder / 'record.json')))
        for before, words in ((None, 'nobody said'), (0, 'the first deck of these two')):
            one = self.deck()
            self.assertIn(words, repr(one.read(self.right(one), by='x', before=before)))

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
        with self.assertRaises(J.zlib.error):                                   # packed alone would not hide it
            J.zlib.decompress((d.folder / 'key.sealed').read_bytes()[32:])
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

    def test_answers_that_were_taken_away_and_given_again_are_late(self):
        d = self.deck()
        said = self.right(d)
        self.assertFalse(d.read(said, by='x').late)
        for n in ('answers.json', 'answers-hash.txt', 'record.json'):
            (d.folder / n).unlink()
        r = judge(d.folder).read(said, by='somebody else')
        for n in ('answers.json', 'answers-hash.txt'):                          # and with the record of the first ones left there
            (d.folder / n).unlink()
        judge(d.folder).read(said, by='a third')
        self.assertEqual(judge(d.folder / 'record.json').by, 'a third')
        self.assertTrue(r.late and judge(d.folder).counts.late and judge(d.folder / 'record.json').late)

    def test_a_program_that_was_ended_while_it_filed(self):
        d = self.deck()
        said = self.right(d)
        with mock.patch.object(J, '_put_key', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            d.read(said, by='x')
        self.assertTrue(d.filed and not (d.folder / 'record.json').exists())
        r = judge(d.folder).counts
        self.assertTrue(r.passed and not r.late)
        self.assertEqual(judge(d.folder / 'record.json').table, r.table)

    def test_a_typed_answer_is_a_side_alone_or_with_a_sign(self):
        d = self.deck()
        said = self.right(d)
        for no in ('a tie', 'a bit sharper on B', 'B or A', 'neither', '', 'ab'):
            with self.subTest(no), self.assertRaisesRegex(ValueError, 'Not understood: 3'):
                d.read(said | {3: no})
        with self.assertRaisesRegex(ValueError, 'card 3 holds a path'):
            d.read(said | {3: 'A: as in C:\\one\\two'})
        self.assertFalse(d.filed)
        for yes, side, why in (('a', 'A', ''), (' B. ', 'B', ''), ('A: hair/edge is whole', 'A', 'hair/edge is whole'), (('b', 'why'), 'B', 'why'),
                               ('Alike, both soft', 'alike', 'both soft'), ('-', 'alike', '')):
            self.assertEqual(d._parsed(said | {3: yes})['3'], [side, why])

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

    def test_every_cell_has_the_same_chance_by_lot(self):
        n, k = 60, J.CELL // 8
        parts = {q: np.ones((n, n), np.float32) for q in ('light', 'fine', 'level', 'drawn')}
        for q in parts.values():
            q[:, :n // 5] = 200                                                 # a fifth of it changed most, and is the lightest and richest
        parts['level'] += 9
        good, hits, of = np.ones((n, n), bool), 0, 0
        for lot in range(150):
            places, _ = J._drawn_by_lot(np.random.default_rng(lot), parts, np.ones((n * k, n * k), bool), [], J.MANY, 2, [], (good, None), J.SPREAD)
            mine = [q['x'] for q in places if q['kind'] == 'by lot']
            hits, of = hits + sum(x < n // 5 * J.CELL for x in mine), of + len(mine)
            self.assertTrue(all(q['x'] < n // 5 * J.CELL for q in [q for q in places if q['kind'] == 'largest'][:4]))
        self.assertEqual(of, 1500)
        self.assertLess(abs(hits / of - .2), .04)

    def test_what_no_window_holds_is_drawn_apart(self):
        n, k = 60, J.CELL // 8
        parts, good = {q: np.full((n, n), 9., np.float32) for q in ('light', 'fine', 'level', 'drawn')}, np.zeros((n, n), bool)
        good[:, :30] = True
        places, tests = J._drawn_by_lot(np.random.default_rng(1), parts, np.ones((n * k, n * k), bool), [], J.MANY, 2, [], (good, ~good | good), J.SPREAD)
        self.assertEqual({q['x'] > 30 * J.CELL for q in places if q['kind'] == 'outside'}, {True})
        self.assertEqual({q['x'] > 30 * J.CELL for q in [*places, *tests] if q['kind'] != 'outside'}, {False})

    def test_flat_dark_places_are_dark_and_flat(self):
        level, fine = soft(self.T.mean(-1), 12), np.sqrt(soft((self.T[..., 1] - soft(self.T[..., 1], 3)) ** 2, 12))
        at = lambda a, q: a[q['y'], q['x']]
        rows = [q for q in self.deck()._open()[0]['rows'] if q['kind'] == 'flat dark' and not q['check']]
        self.assertGreaterEqual(len(rows), 2)                                   # a small animal has no room for all four
        for q in rows:
            self.assertLess(at(level, q), np.median(level[self.on]), q)
            self.assertLess(at(fine, q), np.median(fine[self.on]), q)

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
        self.assertTrue(all(max(abs(q['x'] - 600), abs(q['y'] - 600)) >= J.FAR for q in d._open()[0]['rows']))      # the checks and the largest too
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
        self.assertLess(r.chance, .05)
        self.assertTrue(' better, ' in repr(r) and 'a coin does' in repr(r) and 'nearer' not in repr(r).lower(), repr(r))
        with self.assertRaisesRegex(ValueError, 'no place of this deck has a single shot'):
            d.sheet(self.root / 'a.png')
        with self.assertRaisesRegex(ValueError, 'like='):
            self.deck(self.finished(self.old), self.finished(self.new))

    def test_what_is_refused_leaves_nothing(self):
        for told, more in (('not of one kind', {'new': self.finished(self.new)}), ('whole numbers', {'many': {'by lott': 3}}), ('checks= is 2', {'checks': 1}),
                           ('outside the picture', {'picked': [(5, 5)]}), ('not whole light', {'new': self.new[:900]}), ('size=', {'size': 300}),
                           ('lot=', {'lot': 'x'}), ('a place is', {'seen': [5]}), ('give the window itself', {'shots': self.w.folder}),
                           ('holds a path', {'picked': [('C:\\one\\two', (600, 600))]}), ('not all|animal=', {'animal': np.zeros((150, 150))})):
            with self.subTest(told), self.assertRaisesRegex(ValueError, told):
                self.deck(**more)
            self.assertFalse(list(self.root.glob('deck-*')) + list(self.root.glob('.part-*')) + list(self.root.glob('tmp/judge-*')))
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

    def test_one_picked_place_may_stand_alone(self):
        for one in ((600, 600), ('its middle', (600, 600)), [(600, 600)]):
            rows = self.deck(picked=one)._open()[0]['rows']
            self.assertEqual([(q['x'], q['y']) for q in rows if q['kind'] == 'picked' and not q['check']], [(600, 600)])

    def test_a_page_heavier_than_was_allowed_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'more than mb=2'):
            self.deck(mb=2)
        self.assertFalse(list(self.root.glob('deck-*')) + list(self.root.glob('.part-*')) + list(self.root.glob('tmp/judge-*')))

    def test_what_the_places_by_lot_speak_for(self):
        d = self.deck()
        d.read(self.right(d), by='x')
        note = json.loads((d.folder / 'record.json').read_text('utf-8'))
        note['key'] |= {'covered': .52, 'where': 'the windows'}
        (self.root / 'some.json').write_text(json.dumps(note), 'utf-8')
        self.assertIn('for the 52% of the part named that the windows hold.', repr(judge(self.root / 'some.json')))     # animal= was given
        note['key'] |= {'animal': "Strehl's ground, and what the animal encloses"}
        (self.root / 'found.json').write_text(json.dumps(note), 'utf-8')
        self.assertIn('for the 52% of the animal that the windows hold.', repr(judge(self.root / 'found.json')))
        note['key'] |= {'covered': 1.}
        (self.root / 'all.json').write_text(json.dumps(note), 'utf-8')
        self.assertIn('for the whole animal.', repr(judge(self.root / 'all.json')))

    def test_a_place_of_a_merge_speaks_for_no_more_than_is_known(self):
        w = quiet(bench.window, self.w.folder, at=(550, 550), size=500, turn=0)
        x, y = w.where(0, 0)
        h, wide = w.shape
        cut = lambda a: a[y:y + h, x:x + wide]
        for animal_, share in ((None, None), (self.on, h * wide / self.on.sum())):
            d = self.deck(cut(self.old), cut(self.new), shots=w, animal=animal_, many={'by lot': 3, 'largest': 2}, checks=2)
            r = d.read(self.right(d), by='x')
            head, _ = self.heads(d, rows=2)
            if share is None:
                self.assertIsNone(r.covered)
                self.assertTrue('is not known' in repr(r) and 'is not known' in head and 'whole animal' not in repr(r) + head)
            else:
                self.assertTrue(.3 * share < r.covered < share, (r.covered, share))
                self.assertTrue('of the part named that this place holds.' in repr(r) and '% of the part named' in head)

    def test_what_became_worse_stands_last_as_a_price(self):
        old, new = self.old.copy(), self.new.copy()
        old[:, 600:], new[:, 600:] = self.new[:, 600:], self.old[:, 600:]
        d = self.deck(old, new, picked=[(400, 500), (400, 700)])
        d.read(self.right(d) | {q['n']: 'AB'[(q['a'] == 1) == (q['x'] < 600)] for q in d._open()[0]['rows'] if q['n'] and q['check'] in ('', 'again')}, by='x')
        head, s = self.heads(d, prices='two faint patches', rows=9)
        titles = list(dict.fromkeys(t for t, _ in s.cuts))
        price = [t.startswith('A PRICE') for t in titles]
        self.assertTrue(any(price) and price == sorted(price), titles)
        self.assertTrue(all('FARTHER' in t for t in titles if t.startswith('A PRICE')))
        self.assertTrue('Worse than before at' in head and 'What it costs: two faint patches.' in head and '2 of the 2 PICKED' in head, head)
        self.assertNotIn('LATE', head)
        self.assertIn('Elsewhere, ', head)

    def test_a_single_place_that_became_worse_is_never_left_out(self):
        d = self.deck()
        last = [q for q in d._open()[0]['rows'] if q['kind'] == 'largest' and not q['check'] and q['n']][-1]
        first = next(q for q in d._open()[0]['rows'] if q['kind'] == 'by lot' and not q['check'] and q['n'])
        said = self.right(d)
        d.read(said | {first['n']: said[first['n']] + ': the hair in B is broken'} | {last['n']: 'AB'[last['a'] == 1]} | {q['n']: 'AB'[q['a'] == 1] for q in d._open()[0]['rows'] if q.get('of') == last['n']}, by='x')
        self.assertTrue(all(t.startswith('A PRICE') for t, _ in quiet(d.sheet, self.root / 'one.png', rows=1).cuts))     # even where one place has room
        head, s = self.heads(d, rows=6)
        why = next(t for t, _ in s.cuts if 'the hair in B' in t)                 # nobody who sees the sheet knows who A and B were
        self.assertIn(f'(A was the {("old", "new")[first["a"]]} one; B was the {("new", "old")[first["a"]]} one)', why)
        self.assertIn('1 of the 1 that became WORSE', head)
        self.assertIn(f'at {last["x"]}, {last["y"]})', next(t for t, _ in s.cuts if t.startswith('A PRICE')))

    def test_a_late_sheet_claims_no_blind_read(self):
        d = self.deck()
        said = self.right(d)
        d.give_up()
        d.read(said, by='x')
        head, _ = self.heads(d, rows=2)
        self.assertTrue('LATE' in head and 'passed' not in head and 'hidden. ' not in head, head)
        with self.assertRaisesRegex(ValueError, 'rows=0'):
            d.sheet(self.root / 'none.png', rows=0)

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
        pair = mock.Mock(masters=())
        pair.base.S.turn, pair.base.S.master = 0, 'x'
        lot = np.random.default_rng(1)
        with mock.patch.object(J.ph, 'opened', lambda p: (self.old / 9000).astype(np.float32)):
            m = J._matrix([self.w], pair)
        self.assertLess(np.abs(m * 9000 - np.eye(3)).max(), .2)
        colours = np.float32([[2.7, -.3, 0], [-.3, 1.6, -.4], [-.5, -1.2, 3.7]])     # and a softer master has the same colours
        with mock.patch.object(J.ph, 'opened', lambda p: soft(self.T, 3) @ colours):
            m = J._matrix([self.w], pair)
        self.assertLess(np.abs(m - colours).max(), .12, m)

    def test_the_order_of_the_two_decides_nothing_about_a_window(self):
        """A cure that changed the light: the window follows the other one, and either order must take it."""
        i = np.arange(SIZE, dtype=np.float32)[:, None, None]
        cured = (self.T * (1 + .5 * np.sin(i / 60)) / 9000).astype(np.float32)
        light = {'old': (self.old / 9000).astype(np.float32), 'cured': cured, 'other': np.rot90(self.old).copy() / 9000}
        S = {n: mock.Mock(turn=0, master=n) for n in light}
        pair = lambda *names: mock.Mock(base=mock.Mock(S=S[names[0]]), masters=[S[n] for n in names])
        with mock.patch.object(J.ph, 'opened', lambda p: light[p]):
            one, two = J._matrix([self.w], pair('old', 'cured')), J._matrix([self.w], pair('cured', 'old'))
            self.assertTrue(np.array_equal(one, two))
            with self.assertRaisesRegex(ValueError, 'has changed the light'):   # with the cured one alone: the true reason
                J._matrix([self.w], pair('cured'))
            with self.assertRaisesRegex(ValueError, 'not of this photograph'):
                J._matrix([self.w], pair('other', 'other'))

    def test_a_cell_in_two_windows_counts_once(self):
        at = np.arange(30) * J.CELL + J.CELL // 2
        inside = J._others([(0, 0, 400, 800)], at, at)                          # windows that end where cells do
        self.assertEqual((int(inside.any(0).sum()), int(inside.any(1).sum())), (10, 20))

    def test_a_window_turned_is_refused(self):
        pair = mock.Mock(masters=())
        pair.base.S.turn, pair.base.S.master = 0, 'x'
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
        patch = mock.patch.dict(os.environ, {'BENCH_STORE': str(cls.root), 'BENCH_HOME': str(cls.root)})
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
        # 16 planes far apart: the sharper master is crisper than its own shots, a slight blur of it reads as nearer, and no figure is told.
        self.assertIn('"new" blurred by 0.7 px more', r.numbers['why'])
        self.assertIn('No figure by numbers on this deck', repr(r))
        near, far = r.numbers['slight blur'][0]                                 # the soft one, which is not, passes
        self.assertGreater(far, 4 * near)
        with mock.patch.object(J, 'SAME', .5):                                  # cells whose two shots part are not counted: they are many here
            self.assertGreater(self.deck('deck-all', 'soft', 'sharp')._open()[0]['numbers']['cells'], 2 * r.numbers['cells'])
        self.assertTrue((J.ph.home() / 'tmp').is_dir() and not list((J.ph.home() / 'tmp').glob('judge-*')))
        twice = self.deck('deck-twice', 'soft', 'sharp', shots=[self.w, self.w])
        self.assertEqual(twice.read(the_key_says(twice), by='x').numbers['cells'], r.numbers['cells'])     # each cell once


if __name__ == '__main__':
    unittest.main()
