"""What the second read of `compose` found on 02b8c8667, as tests: lengths on a page that no measurement gave. All four fail there.

Run from the repository's root: python experiments/agent-toolbox-build/p5/reviews/second-read-tests.py
Made pictures only, no card. 1 pixel of the master is 5 micrometres in all of them.
"""
import contextlib
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
HOME = tempfile.TemporaryDirectory(prefix='compose-second-', ignore_cleanup_errors=True)
unittest.addModuleCleanup(HOME.cleanup)
ROOT = pathlib.Path(HOME.name)
os.environ['BENCH_STORE'] = HOME.name
from bench import compose, small, stack                                         # noqa: E402
from bench import marks as mk                                                   # noqa: E402
from bench.scale import Scale                                                   # noqa: E402

LIGHT = small.light()
SHOWN = np.zeros((*LIGHT.shape[:2], 3), np.uint16)
SHOWN[100:800, 90:510] = 20000


def photograph(name, **more):
    """A made photograph of 600 x 900 pixels, and what its person already made of it."""
    (ROOT / name).mkdir()
    small.write(ROOT / name / 'master.tiff', LIGHT)
    file = ROOT / 'stacks.json'
    d = json.loads(file.read_text()) if file.is_file() else {'stacks': {}}
    d['stacks'][name] = {'renders': [str(ROOT / name)], 'turn': 1} | more
    file.write_text(json.dumps(d))
    with contextlib.redirect_stdout(io.StringIO()):
        return stack(name, author='reader')


def bar(S, page, what):
    """The words of a size bar on a picture that fills 60 mm, and how long it is in mm."""
    with contextlib.redirect_stdout(io.StringIO()):
        c = compose(S, page, page=(120, 130))
        c.pane('fig', what, box=(30, 10, 60, 90))
        c.bar(on='fig')
    marks = [m for m in c._lay()[0] if m.pane == 'bar']
    line = next(m.points for m in marks if not isinstance(m, mk.Words))
    return next(m.text for m in marks if isinstance(m, mk.Words)), float(np.ptp(line[:, 0]))


class Lengths(unittest.TestCase):
    def true(self, got, mm_an_mm):
        """Either it counts pixels, or its length is the right one."""
        words, long = got
        number, unit = words.split()[:2]
        if unit not in ('µm', 'mm'):
            return
        real = float(number.replace(',', '')) / (1000 if unit == 'µm' else 1)
        self.assertAlmostEqual(long / real / mm_an_mm, 1, delta=.02, msg=f'it says {words}, and that is {long / mm_an_mm:.2f} mm')

    def test_a_the_persons_own_picture_was_made_smaller(self):
        cv2.imwrite(str(ROOT / 'half.png'), cv2.resize(SHOWN, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        S = photograph('one', theirs={'file': str(ROOT / 'half.png'), 'corner': [0, 0]})
        S.scale = 5
        self.true(bar(S, 'a', 'theirs'), 20)

    def test_b_the_persons_own_picture_is_a_cut_as_large_as_the_master(self):
        cv2.imwrite(str(ROOT / 'cut.png'), cv2.resize(SHOWN[200:650, 100:400], (600, 900), interpolation=cv2.INTER_CUBIC))
        S = photograph('two', theirs=str(ROOT / 'cut.png'))
        S.scale = 5
        self.true(bar(S, 'b', 'theirs'), 40)

    def test_c_another_master_of_the_photograph_has_other_pixels(self):
        S = photograph('three')
        S.scale = 5
        small.write(ROOT / 'three' / 'half.tiff', LIGHT[::2, ::2].copy())
        with contextlib.redirect_stdout(io.StringIO()):
            S = stack('three', master=str(ROOT / 'three' / 'half.tiff'))
        from bench import field
        self.true(bar(S, 'c', field(S, 'master')), 20)

    def test_d_a_slide_read_from_a_reduced_picture_is_not_called_measured(self):
        slide = np.full((400, 1200, 3), .6, np.float32)
        for i in range(3):
            slide[:, 30 + i::40] = .05
        half = cv2.resize(slide, (600, 200), interpolation=cv2.INTER_AREA)
        try:
            s = Scale.of(dict(slide='slide A', of=half, line=((5, 100), (595, 100)), every=100))
        except (TypeError, ValueError):
            return                                  # refused is as good
        self.assertFalse(s.how.startswith('measured'), f'1 px is 2.5 µm, and it says {s.said}')


if __name__ == '__main__':
    unittest.main(verbosity=1)
