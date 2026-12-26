"""What the read of slice 1 of `compose` found, as tests. On the head that was read (d19311135) every one of them fails.

Run from the repository's root: python experiments/agent-toolbox-build/p5/reviews/slice-1-tests.py
Made pictures only, no card, no BENCH_PROGRAM. The largest child process takes 2.1 GB on that head.
"""
import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np

SCRIPTS = pathlib.Path(__file__).resolve().parents[4] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
HOME = tempfile.TemporaryDirectory(prefix='compose-review-', ignore_cleanup_errors=True)
unittest.addModuleCleanup(HOME.cleanup)
ROOT = pathlib.Path(HOME.name)
os.environ['BENCH_STORE'] = HOME.name
from bench import compose, marks, small, stack                                  # noqa: E402

for n in 'ab':
    small.write(ROOT / n / 'master.tiff', small.light())
SKIN = np.zeros((900, 600, 3), np.uint16)
SKIN[100:800, 90:510] = 20000
cv2.imwrite(str(ROOT / 'full.png'), SKIN)
cv2.imwrite(str(ROOT / 'half.png'), cv2.resize(SKIN, (300, 450), interpolation=cv2.INTER_AREA))
(ROOT / 'stacks.json').write_text(json.dumps({'stacks': {
    'one': {'renders': [str(ROOT / 'a')], 'turn': 1, 'theirs': {'file': str(ROOT / 'full.png'), 'corner': [0, 0]}},
    'two': {'renders': [str(ROOT / 'b')], 'turn': 1}}}))


class Found(unittest.TestCase):
    many = 0

    def setUp(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.S = stack('one', author='an agent')
        self.S.scale = None
        Found.many += 1
        self.c = compose(self.S, f'p{Found.many}', page=(120, 130))

    def code(self, name='w', source='seen'):
        with self.c as c:
            c.pane('fig', 'theirs', box=(30, 10, 60, 90))
            c.pane(name, 'word', on='fig', at=(300, 400), source=source)
        return self.c

    def words(self, pane):
        return [m.text for m in self.c._lay()[0] if isinstance(m, marks.Words) and m.pane == pane]

    # ---- 1: memory, and a file taken for words ----

    def test_1a_a_file_hung_on_a_picture_is_never_words(self):
        self.code()
        for what in (str(ROOT / 'full.png'), 'theirs'):
            with self.assertRaises((TypeError, ValueError), msg=what):
                self.c.pane('detail', what, on='fig', at=(300, 400), size=20, box=(92, 10, 20, 20))

    def test_1b_a_path_that_leads_nowhere_is_not_printed_on_the_page(self):
        with self.assertRaises((LookupError, FileNotFoundError, TypeError, ValueError)):
            self.c.pane('x', str(ROOT / 'missing.tiff'), box=(5, 5, 50, 50))

    def test_1c_large_type_takes_no_more_memory_than_its_page(self):
        script = ("import sys, psutil; sys.path.insert(0, sys.argv[1]); from bench import *; S = stack('one')\n"
                  "c = compose(S, 'title ' + sys.argv[2], page=(210, 297)); c.pane('t', 'Black jewel beetle', box=(5, 60), size=float(sys.argv[2]))\n"
                  "c.picture(); print(psutil.Process().memory_info().peak_pagefile / 2 ** 20)")
        peak = [float(subprocess.run([sys.executable, '-c', script, str(SCRIPTS), size], capture_output=True, text=True, check=True,
                                     env=os.environ | {'OPENBLAS_NUM_THREADS': '4', 'OMP_NUM_THREADS': '4'}).stdout.split()[-1])
                for size in ('22', '144')]
        self.assertLess(peak[1] - peak[0], 210 * 297 * (300 / 25.4) ** 2 * 12 / 2 ** 20, f'MB at 22 and at 144 points: {peak}')

    # ---- 2: the scale ----

    def test_2a_no_millimetres_on_a_file_whose_place_nobody_knows(self):
        self.S.scale = dict(um_per_px=5, slide='a slide')
        self.c.pane('fig', str(ROOT / 'half.png'), box=(5, 5, 60, 90))          # a pixel of it is 10 micrometres
        self.c.bar(on='fig', box=(5, 110))
        line = next(m for m in self.c._lay()[0] if m.pane == 'bar')
        pixels = (line.points[1][0] - line.points[0][0]) / (self.c.box('fig')[2] / 300)
        text = self.words('bar')[0]
        if not text.endswith('px'):
            said = float(text.split()[0]) * {'mm': 1000, 'µm': 1}[text.split()[1]]
            self.assertAlmostEqual(said / (pixels * 10), 1, delta=.01, msg=f'{text} drawn over {pixels * 10:.0f} µm')

    def test_2b_a_number_that_somebody_typed_is_not_called_measured(self):
        self.S.scale = 4.1
        self.assertFalse(self.S.scale.how.startswith('measured'), self.S.scale.how)

    def test_2c_a_misspelt_word_in_a_scale_is_refused(self):
        with self.assertRaises((TypeError, ValueError)):
            self.S.scale = dict(um_per_px=4.1, slid='stage micrometre')

    # ---- 3: sources ----

    def test_3a_a_word_that_was_retyped_never_carries_the_old_words_record(self):
        c = self.code(source='record: museum label 12')
        c.hand('w', text='another', source=None, by='p')
        c.sources(box=(5, 110))
        self.assertNotIn('another: museum label 12', self.words('sources'))

    def test_3b_nor_one_typed_into_the_file(self):
        c = self.code(source='record: museum label 12')
        d = json.loads(c.file.read_text('utf-8'))
        d['panes']['w']['code']['text'] = 'another'
        c.file.write_text(json.dumps(d), 'utf-8')
        self.code(source='record: museum label 12')
        c.sources(box=(5, 110))
        self.assertNotIn('another: museum label 12', self.words('sources'))

    def test_3c_words_in_a_box_without_a_source_are_said(self):
        self.code()
        self.c.pane('t', 'Elytron', box=(50, 50))                               # it lies on the picture
        self.assertIn('Elytron', self.c.said)

    def test_3d_a_ring_that_nothing_on_the_page_explains_is_said(self):
        self.assertIn('sources', self.code().said)

    # ---- 4: the file ----

    def test_4a_a_picture_moved_by_two_numbers(self):
        c = self.code()
        try:
            c.hand('fig', box=(10, 10), by='p')
        except (TypeError, ValueError):
            return                                                              # a refusal is as good
        c.picture(50)

    def test_4b_a_size_for_a_whole_picture(self):
        c = self.code()
        try:
            c.hand('fig', size=200, by='p')
        except (TypeError, ValueError):
            return
        c.picture(50)

    def test_4c_a_change_to_a_pane_that_the_code_renamed_does_not_stand(self):
        c = self.code()
        c.hand('w', text='Wort', by='p')
        self.code('w2')
        self.assertEqual(self.words('w'), [])
        self.assertNotRegex(c.said, r"A hand: 'w' .*It stands")

    def test_4d_a_file_that_was_cut_off_is_named(self):
        c = self.code()
        text = c.file.read_text('utf-8')
        c.file.write_text(text[:len(text) // 2], 'utf-8')
        with self.assertRaisesRegex(Exception, 'page.json'):
            compose(self.S, c.name)

    def test_4e_a_pens_mark_moved_in_the_file_is_not_lost_in_silence(self):
        c, draw = self.c, lambda g: g.line([(10, 10), (20, 20)], .2)
        c.pane('p', draw)
        d = json.loads(c.file.read_text('utf-8'))
        d['panes']['p']['code']['marks']['line 1']['points'] = [[10, 70], [20, 70]]
        c.file.write_text(json.dumps(d), 'utf-8')
        c.pane('p', draw)
        self.assertTrue(c.marks('p')['line 1']['points'][0][1] == 70 or 'edited the file' in c.said)

    def test_4f_a_lock_that_cannot_be_made_ends_in_words(self):
        (self.code().folder / 'page.lock').mkdir()
        script = "import sys; sys.path.insert(0, sys.argv[1]); from bench import *; compose(stack('one'), sys.argv[2])"
        try:
            got = subprocess.run([sys.executable, '-c', script, str(SCRIPTS), self.c.name], timeout=40, capture_output=True)
        except subprocess.TimeoutExpired:
            self.fail('it waits for ever: 40 s, and the code says 20')
        self.assertNotEqual(got.returncode, 0)

    # ---- 5: writing ----

    def test_5a_a_file_that_came_while_the_page_was_drawn_is_kept(self):
        c, out = self.code(), ROOT / 'plate.png'
        real = c.picture

        def slow(dpi=None):
            a = real(dpi)
            out.write_bytes(b'somebody else')
            return a
        c.picture = slow
        with contextlib.suppress(FileExistsError), contextlib.redirect_stdout(io.StringIO()):
            c.write(out)
        self.assertEqual(out.read_bytes()[:13], b'somebody else')

    def test_5b_nothing_is_written_beside_the_master_of_another_photograph(self):
        with self.assertRaises(ValueError), contextlib.redirect_stdout(io.StringIO()):
            self.code().write(ROOT / 'b' / 'plate.png')


if __name__ == '__main__':
    unittest.main(verbosity=1)
