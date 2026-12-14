"""Offline test of pi-install.py's refusal for holds (fifteenth reading of hold-state; rig trap: a
standing record already released blocked a deploy). Runs on any machine: `fcntl` is stubbed.

    python -I test-pi-install-holds.py
"""
import importlib.util
import sys
import types
import unittest
from pathlib import Path

sys.modules.setdefault('fcntl', types.ModuleType('fcntl'))
spec = importlib.util.spec_from_file_location('pi_install', Path(__file__).with_name('pi-install.py'))
pi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pi)


def state(*states):
    return {'holds': {'active': [{'name': f'H{i}', 'state': s} for i, s in enumerate(states)]}}


class HoldsOn(unittest.TestCase):
    def test_a_hold_that_may_be_on_refuses(self):
        for s in ('held', 'releasing', 'failing', 'unknown'):
            self.assertEqual(pi.holds_on(state(s)), ['H0'], s)

    def test_a_record_already_released_does_not(self):
        for s in ('released', 'dismissed', 'release_run'):
            self.assertEqual(pi.holds_on(state(s)), [], s)

    def test_no_holds_does_not(self):
        self.assertEqual(pi.holds_on({}), [])
        self.assertEqual(pi.holds_on({'holds': {}}), [])
        self.assertEqual(pi.holds_on({'holds': {'active': []}}), [])

    def test_holds_being_applied_refuse(self):
        # Sixteenth reading (d): a stand being applied refuses a deploy.
        self.assertEqual(pi.holds_on({'holds': {'active': [], 'applying': True}}), ['holds being applied'])
        self.assertEqual(pi.holds_on({'holds': {'active': [], 'applying': False}}), [])

    def test_only_those_on_are_named(self):
        self.assertEqual(pi.holds_on(state('released', 'held', 'dismissed', 'unknown')), ['H1', 'H3'])


if __name__ == '__main__':
    unittest.main()
