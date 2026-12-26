"""What the third read of `compose` found on 7f7bdb7af, as tests: two hands on one mark that a pen drew. Both fail there.

Run from the repository's root: python experiments/agent-toolbox-build/p5/reviews/third-read-tests.py
No picture, no card.
"""
import contextlib
import io
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
HOME = tempfile.TemporaryDirectory(prefix='compose-third-', ignore_cleanup_errors=True)
unittest.addModuleCleanup(HOME.cleanup)
os.environ['BENCH_STORE'] = HOME.name
from bench import compose, stack                                                # noqa: E402


class TwoHands(unittest.TestCase):
    def setUp(self):
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        self.c = compose(stack('made', author='reader'), self.id()[-40:].replace('.', '-'), page=(120, 130))
        self.c.pane('pen', lambda g: g.line([(10, 10), (50, 10)], name='a'))
        self.c.hand('pen', mark='a', points=[(10, 12), (50, 12)], by='A')
        self.c.hand('pen', mark='a', colour='blue', by='B')

    def test_a_the_code_may_draw_something_else_after_one_hands_undo(self):
        self.c.undo(by='A')
        self.c.pane('pen', lambda g: g.line([(10, 30), (50, 30)], name='z'))      # KeyError: 'over'
        self.assertEqual(list(self.c.marks('pen')), ['z'])

    def test_b_each_change_of_a_mark_is_said_of_the_hand_that_made_it(self):
        line = next(row for row in self.c.said.split('\n') if 'A hand' in row)
        self.assertIn('B', line, line)


if __name__ == '__main__':
    unittest.main(verbosity=1)
