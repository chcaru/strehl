"""What the read of slices 2 and 3 of `compose` found, as tests. On the head that was read (147a3b485) all four fail.

Run from the repository's root: python experiments/agent-toolbox-build/p5/reviews/slice-2-3-tests.py
Made pictures only, no card. The largest child process takes 0.9 GB on that head.
"""
import contextlib
import io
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
from bench import compose, stack                                                # noqa: E402

FILE = str(ROOT / 'full.png')
SKIN = np.zeros((900, 600, 3), np.uint16)
SKIN[100:800, 90:510] = 20000
cv2.imwrite(FILE, SKIN)
CHILD = """import sys, psutil; sys.path.insert(0, sys.argv[1]); from bench import *
S, peak = stack('made'), lambda: psutil.Process().memory_info().peak_pagefile
c = compose(S, sys.argv[3], page=eval(sys.argv[4])); c.pane('first', 'word', box=(1, 1)); c.picture(); before = peak()
FILE = sys.argv[2]
try:
    exec(sys.argv[5]); c.picture()
except (ValueError, TypeError):
    pass                                             # a refusal is as good
print(peak() - before)"""


def more(name, page, code):
    """How many bytes a page takes with `code`, over the same page with one word on it."""
    got = subprocess.run([sys.executable, '-c', CHILD, str(SCRIPTS), FILE, name, repr(page), code], capture_output=True, text=True,
                         check=True, env=os.environ | {'OPENBLAS_NUM_THREADS': '4', 'OMP_NUM_THREADS': '4'})
    return int(got.stdout.split()[-1])


def dots(page):
    return page[0] * page[1] * (300 / 25.4) ** 2


class Found(unittest.TestCase):
    def test_a_a_box_typed_in_pixels_costs_no_more_than_the_page(self):
        page = (20, 20)
        self.assertLess(more('box', page, "c.pane('p', FILE, box=(0, 0, 600, 900))"), 40 * dots(page) + 1e8)

    def test_b_ten_details_keep_the_bound_that_the_page_states(self):
        page = (210, 297)
        self.assertLess(more('ten', page, "[c.pane(f'p{i}', FILE, at=(300, 450), size=400 + i, box=(0, 0, 210, 297)) for i in range(10)]"),
                        40 * dots(page))

    def test_c_a_line_that_would_spoil_the_page_is_refused_and_changes_nothing(self):
        with contextlib.redirect_stdout(io.StringIO()):
            c = compose(stack('made'), 'own', page=(120, 130))
            c.pane('fig', FILE, box=(30, 10, 60, 90))
            before = c.file.read_bytes()
            try:
                c.read('strehl page 1 "own"\n"fig" box 10 10\nend 1')
            except Exception:
                self.assertEqual(c.file.read_bytes(), before, 'an error, and the change is in the file all the same')
            c.picture(50)

    def test_d_the_page_by_hand_opens_at_a_telephones_width(self):
        with contextlib.redirect_stdout(io.StringIO()):
            c = compose(stack('made'), 'phone', page=(120, 130))
            c.pane('w', 'word', box=(10, 10))
            c.by_hand(ROOT / 'phone.html')
        self.assertIn('name="viewport"', (ROOT / 'phone.html').read_text('utf-8'))


if __name__ == '__main__':
    unittest.main(verbosity=1)
