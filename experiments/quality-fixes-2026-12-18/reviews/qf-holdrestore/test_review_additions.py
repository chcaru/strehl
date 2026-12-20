"""Tests the review of qf-holdrestore adds to the lane's (2026-12-20). They reuse the lane's loader and stand-in,
so `subprocess` in the loaded program is the lane's guard and no test can reach the thermostat.

    python -I test_review_additions.py <path to heating-hold.py> <path to the lane's test_heating_hold.py>

Run against the lane's program, R1 to R5 fail (the gaps this review reports); against the proposed patch they
pass. The lane's own 23 scenarios are run too (class LaneScenarios), so the patch is checked against them.
"""
import importlib.util
import json
import pathlib
import sys
import unittest

sys.dont_write_bytecode = True
PROGRAM = pathlib.Path(sys.argv[1]).resolve()
TESTS = pathlib.Path(sys.argv[2]).resolve()
del sys.argv[1:3]
spec = importlib.util.spec_from_file_location('lane_tests_r', TESTS)
tm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tm)


class FastTime:
    """Stands in for `time` in the loaded program: the lock's wait passes at once."""

    def __init__(self, real):
        self.real, self.t = real, 0.0

    def monotonic(self):
        self.t += 10.0
        return self.t

    def sleep(self, s):
        pass

    def __getattr__(self, name):
        return getattr(self.real, name)


class Additions(tm.Scenarios, unittest.TestCase):
    PROGRAM = PROGRAM
    NAME = 'heating_hold_review'

    def test_r1_release_readback_differs(self):
        """The helper exits 0 but the thermostat still reads the hold target: the record must stay."""
        p = self.prog(tm.HEAT, 18.0)
        self.assertEqual(p.run('hold'), 0)
        p.mod.write_heat_target = lambda c: (0, {'selected_mode': tm.HEAT, 'target_c': 15.0})
        self.assertEqual(p.run('release', p.out), 4)
        self.assertTrue(p.state_file())

    def test_r2_hold_readback_differs(self):
        """The helper exits 0 but the thermostat still reads the found target: the hold must not say held."""
        p = self.prog(tm.HEAT, 18.0)
        p.mod.write_heat_target = lambda c: (0, {'selected_mode': tm.HEAT, 'target_c': 18.0})
        self.assertEqual(p.run('hold'), 4)

    def test_r3_lock_timeout_is_not_released(self):
        """A check that cannot get the lock must not exit 1 ("released")."""
        p = self.prog(tm.HEAT, 18.0)
        self.assertEqual(p.run('hold'), 0)
        p.mod.time = FastTime(p.mod.time)
        if hasattr(p.mod, 'LOCK_WAIT_S'):
            p.mod.LOCK_WAIT_S = 1
        with p.mod.Lock():
            p.mod.time = FastTime(p.mod.time.real)
            try:
                code = p.run('check')
            except OSError:
                code = 1          # what Python's exit would be
            try:
                rcode = p.run('release', '')
            except OSError:
                rcode = 1
        self.assertNotEqual(code, 1)
        self.assertNotIn(rcode, (0, 1))
        self.assertEqual(p.t.state(), (tm.HEAT, 15.0))

    def test_r4_state_record_off_with_hold_is_not_written_from(self):
        """A state record with an Off found mode and a hold target: no write (it would switch Off to Heat)."""
        p = self.prog(tm.HEAT, 15.0)
        p.mod.STATE.write_text(json.dumps({'schema': 'heating-hold-state-v1', 'found_mode': 0,
                                           'found_target_c': 18.0, 'hold_target_c': 15.0}))
        p.run('release', '')
        self.assertEqual(p.t.writes, [])

    def test_r5_state_record_with_a_raising_hold_target_is_not_written_from(self):
        """A state record whose hold target is above its found target: `hold` must not write it."""
        p = self.prog(tm.HEAT, 18.0)
        p.mod.STATE.write_text(json.dumps({'schema': 'heating-hold-state-v1', 'found_mode': 1,
                                           'found_target_c': 18.0, 'hold_target_c': 23.0}))
        p.run('hold')
        self.assertEqual(p.t.writes, [])


class LaneScenarios(tm.Scenarios, unittest.TestCase):
    PROGRAM = PROGRAM
    NAME = 'heating_hold_review_lane'


if __name__ == '__main__':
    unittest.main(verbosity=1)
