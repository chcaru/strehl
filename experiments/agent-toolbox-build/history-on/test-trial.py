"""trial.py against a window that is made of nothing: an agent's step comes between two of its looks.

  python -B experiments/agent-toolbox-build/history-on/test-trial.py
"""
import json
import pathlib
import sys
import tempfile
import types
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import trial


class Window(trial.Trial):
    """What a desktop does with a command: one that was written for an older look is refused. Another program's step
    comes in after every look but the last few."""

    def __init__(self, folder, comes):
        self.out, self.on = pathlib.Path(folder), True
        self.now, self.revision, self.comes, self.sent = {'contrast': 0.0, 'tint': 0.0}, 1, comes, 0

    def ctl(self, what, *more, ok=True):
        if what == 'snapshot':
            seen = {'data': {'revision': self.revision, 'result': {'development': {'global': dict(self.now)}}}}
            if self.comes:
                self.comes -= 1
                self.revision += 1
                self.now['contrast'] += 1.0
            return seen
        ask = json.loads(pathlib.Path(more[1]).read_text('utf-8'))
        self.sent += 1
        if ask['expected_revision'] != self.revision:
            return {'error': 'Workspace changed; read a fresh snapshot and reconsider the command'}
        self.now = ask['command']['adjustments']
        self.revision += 1
        return {}


class Looks(unittest.TestCase):
    def test_a_step_that_comes_between_two_looks_is_not_written_over(self):
        trial.time = types.SimpleNamespace(sleep=lambda s: None, time=lambda: 0)
        for comes in range(5):
            with tempfile.TemporaryDirectory() as folder:
                window = Window(folder, comes)
                got = trial.tint(window, 3.0)
                self.assertFalse(got.get('error'), got)
                self.assertEqual(window.now, {'contrast': float(comes), 'tint': 3.0})
                self.assertEqual(window.sent, comes + 1)


if __name__ == '__main__':
    unittest.main()
