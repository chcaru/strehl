"""A page in millimetres: does what a hand did stand, and does the page show what its file says?

Run: python scripts/test-bench-compose.py. No capture, some 60 MB among the temporary files. The live photograph needs
BENCH_PROGRAM, a strehl built from this source; without it those tests are skipped and say so.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

import numpy as np

os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
sys.path.insert(0, str(Path(__file__).resolve().parent))
HOME = tempfile.TemporaryDirectory(prefix='bench-compose-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
unittest.addModuleCleanup(HOME.cleanup)
os.environ['BENCH_STORE'] = HOME.name
os.environ.pop('BENCH_LOCKS', None)
import bench                                                                    # noqa: E402
from bench import draw, faces, scale, small                                     # noqa: E402
from bench import compose as compose_call                                       # noqa: E402
M = sys.modules['bench.compose']
LOOK = sys.modules['bench.look']
PROGRAM = os.environ.get('BENCH_PROGRAM')
CORNER = (-20, -30)                                 # where the finished picture begins in the master
DOTS = {'red': ((150, 200), (1, 0, 0)), 'green': ((420, 610), (0, 1, 0)), 'blue': ((330, 330), (0, 0, 1))}


def quiet(f, *given, **named):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        got = f(*given, **named)
    return got, out.getvalue()


def finished():
    """A finished picture of 640 x 960 whose places are known: grey skin on black, and three dots of 5 x 5 pixels."""
    a = np.zeros((960, 640, 3), np.uint16)
    a[130:830, 110:530] = 14000
    for (x, y), rgb in DOTS.values():
        a[y - CORNER[1] - 2:y - CORNER[1] + 3, x - CORNER[0] - 2:x - CORNER[0] + 3] = np.array(rgb) * 65535
    return a


def photograph():
    home = Path(HOME.name)
    if not (home / 'stacks.json').is_file():
        import cv2
        small.write(home / 'made-here' / 'master.tiff', small.light())
        cv2.imencode('.png', finished()[..., ::-1])[1].tofile(home / 'theirs.png')
        (home / 'stacks.json').write_text(json.dumps({'stacks': {'shell': {
            'renders': [str(home / 'made-here')], 'turn': 1, 'theirs': {'file': str(home / 'theirs.png'), 'corner': CORNER}}}}))
    return quiet(bench.stack, 'shell', author='the code')[0]


class Page(unittest.TestCase):
    many = 0

    def setUp(self):
        self.S = photograph()
        self.S.scale = None
        Page.many += 1
        self.name = f'page-{Page.many}'

    def page(self, **more):
        return compose_call(self.S, self.name, **{'page': (120, 130)} | more)

    def dot(self, a, rgb, k):
        """The middle, in mm, of what is of one pure colour on a page."""
        a = a.astype(np.float64) / 65535
        rgb = np.array(rgb) > 0
        w = np.clip(a[..., rgb].min(2) - 1.5 * a[..., ~rgb].max(2), 0, None)
        ys, xs = np.nonzero(w > .05)
        w = w[ys, xs]
        return (np.sum(xs * w) / w.sum() + .5) / k, (np.sum(ys * w) / w.sum() + .5) / k


class HandAndCode(Page):
    """The pass line: moved, retyped, taken away; the code runs again; all three stand."""

    def code(self, more=False, tibia=(480, 640)):
        with self.page() as c:
            c.pane('beetle', 'theirs', box=(30, 10, 60, 100))
            if more:
                c.pane('new', 'new', on='beetle', at=(300, 700), source='seen')
            c.pane('shield', 'shield', on='beetle', at=(300, 150), source='seen')
            c.pane('suture', 'suture', on='beetle', at=(300, 500), source='seen')
            c.pane('tibia', 'tibia', on='beetle', at=tibia, source='seen')
        return c

    def told(self, c):
        """What the page shows of the three, read from the marks that every writer gets."""
        marks, _ = c._lay()
        words = {m.pane: m for m in marks if isinstance(m, M.mk.Words) and m.key == 'words'}
        ends = {m.pane for m in marks if m.key == 'end'}
        return words, ends

    def stands(self, c):
        words, ends = self.told(c)
        return (abs(words['shield'].at[0] - 5) < .01 and abs(words['shield'].at[1] - (100 + .72 * 11 * faces.PT)) < .01,
                words['suture'].text == 'Naht', 'tibia' not in words and 'tibia' not in ends)

    def three(self, c):
        c.hand('shield', box=(5, 100), by='its person')
        c.hand('suture', text='Naht', by='its person')
        c.hand('tibia', off=True, by='its person')

    def test_all_three_stand_when_the_code_runs_again(self):
        c = self.code()
        self.assertEqual(self.stands(c), (False, False, False))
        before = c.picture(100)
        self.three(c)
        self.assertEqual(self.stands(c), (True, True, True))
        by_hand = c.picture(100)
        again = self.code()
        self.assertEqual(self.stands(again), (True, True, True))
        self.assertTrue(np.array_equal(again.picture(100), by_hand))
        self.assertGreater((before != by_hand).any(2).sum(), 500)
        self.assertEqual(self.told(self.code(more=True))[0]['new'].text, 'new')         # what the code adds comes
        self.assertEqual(self.stands(again), (True, True, True))
        said = again.said
        for word in ("'shield' moved by its person", "retyped 'Naht' for 'suture' by its person", "'tibia' taken away by its person",
                     "Given: 'Naht' (by its person)"):
            self.assertIn(word, said)

    def test_a_page_without_the_hands_part_fails_it(self):
        c = self.code()
        self.three(c)
        d = json.loads(c.file.read_text('utf-8'))
        for p in d['panes'].values():
            p['hand'] = {}
        c.file.write_text(json.dumps(d), 'utf-8')
        self.assertEqual(self.stands(self.code()), (False, False, False))

    def test_the_code_may_say_something_else_and_the_hand_still_stands(self):
        c = self.code()
        c.hand('tibia', at=(200, 610), by='its person')
        c = self.code(tibia=(470, 660))
        ends = {m.pane: m.points.mean(0) for m in c._lay()[0] if m.key == 'end'}
        np.testing.assert_allclose(ends['tibia'], c.at('beetle', 200, 610), atol=1e-6)
        self.assertIn('the code has since said [470.0, 660.0]', c.said)
        c.hand('tibia', at=None, by='its person')                                       # and lets go
        ends = {m.pane: m.points.mean(0) for m in c._lay()[0] if m.key == 'end'}
        np.testing.assert_allclose(ends['tibia'], c.at('beetle', 470, 660), atol=1e-6)

    def test_nothing_else_jumps_when_a_hand_moves_one(self):
        c = self.code()
        before = {n: m.at for n, m in self.told(c)[0].items()}
        c.hand('shield', box=(5, 100), by='its person')
        c.hand('suture', off=True, by='its person')
        self.assertEqual(before['tibia'], self.told(c)[0]['tibia'].at)

    def test_what_the_block_does_not_name_is_switched_off_and_kept(self):
        self.code(more=True)
        c = self.code()
        self.assertNotIn('new', self.told(c)[0])
        self.assertIn("Switched off, and still in the file: 'new'", c.said)
        self.assertIn('new', self.told(self.code(more=True))[0])
        c = self.page()                                                                 # no block: one thing is added, the rest stays
        c.pane('title', 'A shell', box=(4, 4))
        self.assertEqual(set(self.told(c)[0]), {'new', 'shield', 'suture', 'tibia', 'title'})
        c.pane('title', None)
        self.assertNotIn('title', self.told(c)[0])

    def test_words_of_the_hands_own_and_an_open_one_filled(self):
        c = self.code()
        c.hand('note', new=True, text='look here', box=(4, 120), by='its person')
        c.pane('species', 'species', box=(4, 4), source='open')
        amber = lambda: (np.abs(c.picture(300) / 65535 - np.array(M.mk.rgb('amber'))).max(2) < .02).sum()
        self.assertGreater(amber(), 50)
        self.assertIn("Open, until somebody says: 'species'", c.said)
        c.hand('species', text='Made beetle', by='its person')
        self.assertEqual(amber(), 0)
        c = self.code()
        self.assertIn('note', self.told(c)[0])
        c.pane('species', 'species', box=(4, 4), source='open')
        self.assertIn("'Made beetle' (by its person)", c.said)

    def test_a_hand_with_a_text_editor(self):
        c = self.code()
        d = json.loads(c.file.read_text('utf-8'))
        d['panes']['suture']['code']['text'] = 'Naht'                                   # typed into the code's own part
        del d['panes']['tibia']                                                         # and one cut out whole
        c.file.write_text(json.dumps(d), 'utf-8')
        words, _ = self.told(self.code())
        self.assertEqual((words['suture'].text, 'tibia' in words), ('Naht', False))
        self.assertIn('whoever edited the file', c.said)

    def test_a_pens_marks(self):
        def code(first=False, moved=0, wide=.2):
            def f(g):
                if first:
                    g.line([(0, 1), (2, 1)])
                g.line([(10, 10), (20, 10 + moved)], wide)
                g.line([(10, 30), (20, 30)], name='low')
                g.words('here', (10, 50))
            c = self.page()
            c.pane('lines', f)
            return c
        c = code()
        self.assertEqual(list(c.marks('lines')), ['line 1', 'low', 'words 1'])
        c.hand('lines', mark='line 1', points=[(10, 70), (20, 70)], by='its person')
        c.hand('lines', mark='low', off=True, by='its person')
        c.hand('lines', mark='words 1', text='there', by='its person')
        drawn = lambda c: sorted((float(m.points[0][1]), m.width) for m in c._lay()[0] if isinstance(m, M.mk.Line))
        self.assertEqual(drawn(c), [(70, .2)])
        self.assertEqual(drawn(code()), [(70, .2)])
        self.assertEqual(drawn(code(wide=.4)), [(70, .4)])                              # the code's own new width comes
        self.assertEqual(drawn(code(first=True)), [(1, .1), (70, .2)])                  # it is line 2 now, and the hand's goes with it
        c = code(moved=3)                                                               # another line: the change is set aside, aloud
        self.assertEqual(drawn(c), [(10, .2)])
        self.assertIn("Set aside, for the code no longer draws what the hand changed: 'lines', line 1", c.said)
        self.assertEqual(drawn(code()), [(70, .2)])                                     # and was not lost
        self.assertEqual([m.text for m in c._lay()[0] if isinstance(m, M.mk.Words)], ['there'])

    def test_refusals(self):
        c = self.code()
        for f, word in ((lambda: c.hand('suture', text='x', by=' '), 'whose hand'), (lambda: c.hand('sutur', text='x', by='p'), 'no pane'),
                        (lambda: c.hand('beetle', text='x', by='p'), 'cannot change text='), (lambda: c.pane('x', 'x', source='slide 3'), 'source='),
                        (lambda: c.pane('x', 'x', source='record:'), 'which one'), (lambda: c.pane('x', 'x'), 'where do the words'),
                        (lambda: c.pane('x', 'x', on='nobody', at=(1, 1)), 'Pictures: beetle'), (lambda: c.pane('x', 'x', at=(1, 1)), 'say which'),
                        (lambda: c.pane('x', 'theirs', at=(1, 1), box=(1, 1, 9, 9)), 'needs both'),
                        (lambda: c.pane('x', self.S.master, box=(1, 1, 9, 9)), 'is a master'), (lambda: c.pane('gone', None), 'no pane'),
                        (lambda: compose_call('shell', 'x'), 'takes a photograph'), (lambda: c.bar(on='beetle', length=2), 'nobody knows')):
            with self.assertRaises((ValueError, TypeError, LookupError)) as why:
                f()
            self.assertIn(word, str(why.exception))


class Programs(Page):
    def test_two_programs_lose_nothing(self):
        self.page()
        script = ("import sys; sys.path.insert(0, sys.argv[1]); from bench import *; S = stack('shell'); c = compose(S, sys.argv[2])\n"
                  "for i in range(12):\n"
                  "    c.pane(f'{sys.argv[3]}{i}', 'x', box=(1, i + 1))\n"
                  "    c.hand(f'{sys.argv[3]}{i}', box=(5, i + 1), by=sys.argv[3])\n")
        runs = [subprocess.Popen([sys.executable, '-c', script, str(Path(__file__).parent), self.name, who], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.PIPE) for who in 'abc']
        self.assertEqual([(r.communicate()[1][-300:], r.returncode) for r in runs], [(b'', 0)] * 3)
        d = json.loads(self.page().file.read_text('utf-8'))
        self.assertEqual(set(d['panes']), {f'{w}{i}' for w in 'abc' for i in range(12)})
        self.assertTrue(all(p['hand']['box']['is'][0] == 5 for p in d['panes'].values()))

    def test_the_lock_of_a_program_that_is_gone(self):
        c = self.page()
        done = subprocess.Popen([sys.executable, '-c', ''])
        done.wait()
        (c.folder / 'page.lock').write_text(str(done.pid))
        c.pane('title', 'x', box=(1, 1))
        self.assertFalse((c.folder / 'page.lock').exists())


class Places(Page):
    """What lies where."""

    def test_a_place_of_the_master_is_where_the_page_says(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(10, 20, 80, 90))
        c.pane('detail', 'theirs', at=(330, 330), size=60, box=(95, 20, 20, 20))
        k = c.dpi / 25.4
        a = c.picture()
        left, right = np.array(a), np.array(a)
        left[:, round(94 * k):] = 0                                                     # not in the detail
        right[:, :round(94 * k)] = 0
        for name, ((x, y), rgb) in DOTS.items():
            mm = c.at('beetle', x, y)
            np.testing.assert_allclose(self.dot(left, rgb, k), mm, atol=1.0 / k, err_msg=name)
            self.assertEqual(c.where(*mm), ('beetle', x, y))
        np.testing.assert_allclose(self.dot(right, (0, 0, 1), k), c.at('detail', 330, 330), atol=1.0 / k)
        np.testing.assert_allclose(c.at('detail', 330, 330), (105, 30), atol=.2)
        self.assertIsNone(c.where(1, 1))
        wrong = np.hypot(*(np.array(c.at('beetle', 150 + 20, 200 + 30)) - self.dot(left, (1, 0, 0), k)))
        self.assertGreater(wrong, 3.0 / k)                                              # an address of the file would miss

    def test_a_pen_draws_in_the_masters_places(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(10, 20, 80, 90))
        (x, y), _ = DOTS['green']
        k = c.dpi / 25.4
        c.pane('ring', lambda g: g.area([(x - 9, y - 9), (x + 9, y - 9), (x + 9, y + 9), (x - 9, y + 9)], '#ff00ff', 1), on='beetle')
        np.testing.assert_allclose(self.dot(c.picture(), (1, 0, 1), k), c.at('beetle', x, y), atol=1.0 / k)
        mask = np.zeros((900, 600))
        mask[y - 9:y + 10, x - 9:x + 10] = 1
        c.pane('ring', lambda g: g.area(mask, '#ff00ff', 1), on='beetle')
        np.testing.assert_allclose(self.dot(c.picture(), (1, 0, 1), k), c.at('beetle', x, y), atol=1.0 / k)

    def test_the_light_behind_a_pane(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(10, 20, 80, 90))
        before = c.picture()
        c.pane('dim', lambda g: g.behind([(200, 400), (300, 400), (300, 500), (200, 500)], gain=.25), on='beetle')
        after, k = c.picture(), c.dpi / 25.4
        at = lambda x, y: tuple(int(v * k) for v in c.at('beetle', x, y))[::-1]
        np.testing.assert_allclose(LOOK._light(after[at(250, 450)]), LOOK._light(before[at(250, 450)]) * .25, rtol=.01)
        np.testing.assert_array_equal(after[at(350, 450)], before[at(350, 450)])

    def test_what_it_warns_of(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(30, 10, 60, 100))
        c.pane('air', 'air', on='beetle', at=(20, 20))
        c.pane('skin', 'skin', on='beetle', at=(300, 450), source='seen')
        c.pane('one', 'over each other', box=(4, 120))
        c.pane('two', 'over each other', box=(6, 121))
        c.pane('tiny', 'tiny', box=(60, 120), size=4)
        c.pane('far', 'far over the edge of it', box=(100, 120))
        c.pane('large', 'theirs', at=(300, 450), size=40, box=(92, 10, 24, 24))
        said = repr(c)
        for word in ("pointer of 'air' ends where the picture is black", "'one' and 'two' lie on each other", "'tiny' is set in 4 points",
                     "'far' runs over the edge", "'large' is drawn", "they say no source: 'air'"):
            self.assertIn(word, said)
        self.assertNotIn("pointer of 'skin'", said)


class Bars(Page):
    def slide(self, um):
        """A drawn slide: a ruling every 100 micrometres, `um` micrometres a pixel, each line where it should be to a part of a
        pixel. The first ruling lies on the edge of the first pixel and is left out."""
        x = np.arange(600) + .5
        a = np.full(600, .8, np.float32)
        for n in range(1, int(600 * um / 100)):
            a *= 1 - .9 * np.clip(2 - np.abs(x - n * 100 / um), 0, 1).astype(np.float32)
        return np.broadcast_to(a[None, :, None], (900, 600, 3)).astype(np.float32)

    def bar(self, c):
        line = next(m for m in c._lay()[0] if m.pane == 'bar' and isinstance(m, M.mk.Line))
        text = next(m.text for m in c._lay()[0] if m.pane == 'bar' and m.key == 'length')
        return float(line.points[1][0] - line.points[0][0]), text

    def test_a_bar_is_as_long_as_what_it_measures(self):
        for um, box in ((4.17, (5, 5, 60, 90)), (2.31, (5, 5, 97, 80)), (12.6, (5, 5, 33, 90))):
            c = self.page()
            c.pane('slide', self.slide(um), box=box)
            self.S.scale = dict(um_per_px=um, slide='a drawn slide')
            c.bar(on='slide', box=(5, 110))
            long, text = self.bar(c)
            number, unit = text.split()
            said = float(number) * {'mm': 1000, 'µm': 1}[unit]
            k = 600 / 25.4                                                              # and now with a ruler on the page itself
            a, (left, top, w, h) = c.picture(600), c.box('slide')
            row = LOOK._light(a[round((top + h / 2) * k), round(left * k) + 3:round((left + w) * k) - 3, 1])
            dark = np.clip(.75 * row.max() - row, 0, None)
            runs = np.split(np.arange(len(dark)), np.flatnonzero(np.diff((dark > 0).astype(int))) + 1)
            middles = [np.average(r, weights=dark[r]) for r in runs if dark[r[0]] > 0]
            ruling = (middles[-1] - middles[0]) / (len(middles) - 1) / k                # mm of the page for 100 micrometres
            self.assertEqual(len(middles), int(600 * um / 100) - 1)
            self.assertLess(abs(long / (said / 100 * ruling) - 1), .01, (um, text))
            self.S.scale = um * 1.03                                                    # a scale that is 3 in 100 wrong fails it
            self.assertGreater(abs(self.bar(c)[0] / (said / 100 * ruling) - 1), .01)

    def test_a_bar_follows_a_picture_that_a_hand_makes_larger(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(5, 5, 40, 60))
        self.S.scale = 5
        c.bar(on='beetle', length=1)
        one = self.bar(c)
        c.hand('beetle', box=(5, 5, 80, 120), by='its person')
        two = self.bar(c)
        self.assertEqual((one[1], two[1]), ('1 mm', '1 mm'))
        self.assertAlmostEqual(two[0] / one[0], 2, delta=.01)

    def test_without_a_scale_it_counts_pixels(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(5, 5, 60, 90))
        c.bar(on='beetle')
        long, text = self.bar(c)
        self.assertEqual(text, '100 px')
        self.assertAlmostEqual(long, c.at('beetle', 200, 0)[0] - c.at('beetle', 100, 0)[0], places=6)
        self.assertIn('nobody knows how large one is', c.said)

    def test_one_scale_and_what_it_says_of_itself(self):
        S = self.S
        self.assertIsNone(S.scale)
        S.scale = 4.1
        self.assertEqual(S.scale.how, 'measured, as the code says; no slide is named')
        S.scale = dict(magnification=2, pitch_um=3.76)
        self.assertEqual((S.scale.um, 'entered, not measured: 2 times' in S.scale.how), (1.88, True))
        S.entry['scale'] = {'um_per_px': 1.88, 'source': {'kind': 'measured', 'slide': 'stage micrometre'}}         # as Strehl writes it
        self.addCleanup(S.entry.pop, 'scale')
        self.assertIsNone(S.scale.also)
        S.scale = 2.0
        self.assertIn('The subject in Strehl says 1.88 µm, measured on stage micrometre: they differ by 6 in 100', S.scale.said)
        S.scale = None
        self.assertEqual(S.scale.how, 'measured on stage micrometre')
        for wrong in (0, -1, float('nan'), {'um_per_px': 2, 'source': {'kind': 'guessed'}}, {'um': 3},
                      {'um_per_px': 2, 'source': {'kind': 'entered', 'magnification': 2, 'pitch_um': 3.76}}):
            with self.assertRaises((ValueError, TypeError)):
                S.scale = wrong

    def test_the_rule_for_a_round_length_is_strehls(self):
        source = Path(bench.__file__).parents[2] / 'crates/strehl-edit/src/recipe-finishing.rs'
        if source.is_file():
            self.assertIn('let step = [1.0, 2.0, 5.0, 10.0]', source.read_text('utf-8'))
        for v, want in ((1.4, 1), (1.6, 2), (3.4, 2), (3.6, 5), (7.4, 5), (8, 10), (130, 100), (.26, .2)):
            self.assertAlmostEqual(scale.round_length(v), want)
        self.assertEqual([scale.label(v) for v in (500, 1500, 1000, .5)], ['500 µm', '1.5 mm', '1 mm', '0.5 µm'])


class Pixels(Page):
    """The marks as pixels: how much of the page each covers."""

    def drawn(self, mark, size=(60, 40), k=12):
        return draw.page([mark], size, k, (0, 0, 0))[..., 0].sum() / k ** 2

    def test_lines_and_areas_cover_what_they_should(self):
        L = lambda p, w, dash=None: M.mk.Line(np.array(p, float), w, (1, 1, 1), 1, dash, 'p', 'k')
        for wide in (.03, .1, .5, 2.0):
            for p in ([(5, 5), (45, 5)], [(5, 5), (45, 35)], [(5, 5.013), (45, 5.013)]):
                area = np.hypot(*np.subtract(p[1], p[0])) * wide
                self.assertAlmostEqual(self.drawn(L(p, wide)), area, delta=.02 * area + wide ** 2 + .01 * wide)
        self.assertAlmostEqual(self.drawn(L([(5, 5), (45, 5), (5, 5)], .5)), self.drawn(L([(5, 5), (45, 5)], .5)), delta=.01)      # there and back once
        self.assertAlmostEqual(self.drawn(L([(5, 5), (45, 5)], .2, (1, 1))), 4, delta=.8)
        A = lambda p: M.mk.Area(np.array(p, float), (1, 1, 1), 1, 'p', 'k')
        self.assertAlmostEqual(self.drawn(A([(5, 5), (35, 5), (5, 35)])), 450, delta=1.5)
        self.assertAlmostEqual(self.drawn(A([(5.01, 5.02), (5.31, 5.02), (5.31, 5.32), (5.01, 5.32)])), .09, delta=.006)
        self.assertAlmostEqual(self.drawn(A([(-20, -20), (20, -20), (20, 20), (-20, 20)])), 400, delta=1.5)        # over the edge

    def test_type_stands_where_it_was_set(self):
        f = faces.face('serif')
        line, wide = faces.run('HHHH', 40, f)
        for turn in (0, 90):
            w = M.mk.Words((20, 20), 'HHHH', line, wide, 40, 'serif', (1, 1, 1), 1, turn, 'p', 'k')
            a = draw.page([w], (80, 80), 12, (0, 0, 0))[..., 0] > .5
            ys, xs = np.nonzero(a)
            x0, x1, y0, y1 = (v / 12 for v in (xs.min(), xs.max() + 1, ys.min(), ys.max() + 1))
            along, across = ((x0, x1), (y0, y1)) if not turn else ((y0, y1), (40 - x1, 40 - x0))
            self.assertTrue(20 <= along[0] < 21.5 and 20 + wide - 1.5 < along[1] <= 20 + wide + .2, (turn, along, wide))
            self.assertAlmostEqual(across[1], 20, delta=.15)                            # they stand on the line
            self.assertAlmostEqual(20 - across[0], .7 * 40 * faces.PT, delta=1)

    def test_a_smaller_picture_keeps_its_light(self):
        r = np.random.default_rng(1)
        a = r.integers(0, 65536, (377, 251, 3)).astype(np.uint16)
        light = lambda v: float(LOOK._light(v).mean(dtype=np.float64))
        self.assertAlmostEqual(light(draw.codes(draw.shrunk(a, (0., 0., 251., 377.), 70, 97))), light(a), places=4)
        self.assertGreater(abs(light(np.full((1, 1, 3), round(a.mean()), np.uint16)) - light(a)), .02)      # an average of codes fails it
        flat = draw.shrunk(np.full((90, 80, 3), 9000, np.uint16), (3.3, 4.1, 61.7, 70.2), 20, 23)
        self.assertLess(np.abs(flat - 9000 / 65535).max(), 1e-4)
        np.testing.assert_allclose(draw.shrunk(a, (10., 20., 50., 60.), 50, 60), a[20:80, 10:60] / 65535, atol=1e-4)
        over = draw.shrunk(np.full((50, 50, 3), 65535, np.uint16), (-50., 0., 100., 50.), 20, 10)
        self.assertEqual((float(over[:, :10].max()), round(float(over[:, 10:].min()), 4)), (0, 1))

    def test_the_file(self):
        c = self.page(dpi=100)
        c.pane('beetle', 'theirs', box=(10, 20, 80, 90))
        out = Path(HOME.name) / f'{self.name}.png'
        quiet(c.write, out)
        import cv2
        a = cv2.imdecode(np.fromfile(out, np.uint8), cv2.IMREAD_UNCHANGED)
        self.assertEqual((a.dtype, a.shape), (np.uint16, (round(130 / .254), round(120 / .254), 3)))
        self.assertTrue(np.array_equal(a[..., ::-1], c.picture()))
        data = out.read_bytes()
        at = data.index(b'pHYs')
        self.assertEqual(struct.unpack('>IIB', data[at + 4:at + 13]), (3937, 3937, 1))
        for word in (b'tEXt', b'iTXt', b'eXIf', b'tIME', b'shell'):
            self.assertNotIn(word, data)
        with self.assertRaises(FileExistsError):
            c.write(out)
        with self.assertRaisesRegex(ValueError, 'beside a master'):
            c.write(self.S.master.parent / 'plate.png')
        self.assertFalse((self.S.master.parent / 'plate.png').exists())


@unittest.skipUnless(PROGRAM, 'BENCH_PROGRAM names no strehl: the live photograph is not looked at')
class Live(Page):
    def test_a_live_pane_follows_the_photograph_and_a_pinned_one_stays(self):
        home, S = Path(HOME.name), self.S
        quiet(bench.develop, S, name='kept')
        c = self.page()
        c.pane('live', S, box=(5, 5, 50, 80))
        c.pane('pinned', 'kept', box=(60, 5, 50, 80))
        k = c.dpi / 25.4
        part = lambda a, n: (lambda b: a[round(b[1] * k):round((b[1] + b[3]) * k), round(b[0] * k):round((b[0] + b[2]) * k)])(c.box(n))
        before = quiet(c.picture)[0]
        self.assertTrue(np.array_equal(part(before, 'live'), part(before, 'pinned')))
        (home / 'edits.json').write_text(json.dumps({'version': 1, 'global': {'exposure': -1.0}}))
        S.entry['settings'] = 'edits.json'                                              # a step of the photograph
        self.addCleanup(S.entry.pop, 'settings', None)
        after = quiet(c.picture)[0]
        self.assertFalse(np.array_equal(part(after, 'live'), part(before, 'live')))
        self.assertTrue(np.array_equal(part(after, 'pinned'), part(before, 'pinned')))
        (home / 'edits.json').write_text(json.dumps({'version': 1}))                    # and its undo
        self.assertTrue(np.array_equal(part(quiet(c.picture)[0], 'live'), part(before, 'live')))

    def test_a_place_under_a_frame_that_is_turned(self):
        S = self.S
        S.frame = dict(turn=90, crop=(40, 60, 500, 780), margin=10)
        self.addCleanup(setattr, S, 'frame', None)
        c = self.page()
        c.pane('live', S, box=(5, 5, 100, 80))
        x, y = small.PLACES['glint']
        a, k = quiet(c.picture)[0], c.dpi / 25.4
        mx, my = c.at('live', x, y)
        near = a[round(my * k) - 6:round(my * k) + 7, round(mx * k) - 6:round(mx * k) + 7].astype(int).sum(2)
        top = np.unravel_index(near.argmax(), near.shape)
        self.assertLessEqual(max(abs(top[0] - 6), abs(top[1] - 6)), 2)
        self.assertEqual(c.where(mx, my), ('live', x, y))


if __name__ == '__main__':
    unittest.main(verbosity=1)
