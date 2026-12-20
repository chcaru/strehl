"""Tests of the heating hold program against a stand-in thermostat (lane qf-holdrestore, 2026-12-20).

    python -I test_heating_hold.py            (or: python -m pytest test_heating_hold.py)

Each scenario runs against the new program (heating-hold.py beside this file) and against the old one
(experiments/frontier-impl-2026-12-10/rig-night/owner-heating-hold.py). The two outside calls (the thermostat
read and the helper's write) are replaced by a stand-in in every test, and `subprocess` in the loaded module is
replaced by a guard that raises: no test can reach the real thermostat, and one that tries fails loudly.

A scenario marked as an old-program defect is expected to fail on the old program (unittest's "expected
failure"); if it passed there, the run would report an "unexpected success". Files go to a fresh temporary
folder per test, under HOLD_TEST_TMP when it is set.
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True   # loading the programs must leave no cache beside them
HERE = pathlib.Path(__file__).resolve().parent
NEW = HERE / 'heating-hold.py'
OLD = HERE.parents[1] / 'frontier-impl-2026-12-10' / 'rig-night' / 'owner-heating-hold.py'

HEAT, OFF = 1, 0


class Crash(BaseException):
    """The process dies here (not an Exception: the program cannot catch it)."""


class RealPathCalled(AssertionError):
    pass


class Guard:
    """Stands in for `subprocess` inside the loaded program: any use is a test failure."""

    def run(self, *a, **k):
        raise RealPathCalled('a test reached the real thermostat path: %r' % (a[:1],))

    def __getattr__(self, name):
        raise RealPathCalled('a test touched subprocess.%s' % name)


class FastTime:
    """Stands in for `time` in the loaded program: the lock's wait passes at once (from the review)."""

    def __init__(self, real):
        self.real, self.t = real, 0.0

    def monotonic(self):
        self.t += 10.0
        return self.t

    def sleep(self, s):
        pass

    def __getattr__(self, name):
        return getattr(self.real, name)


class Thermostat:
    """The stand-in: mode and target, a write log, and switches for failures and crashes."""

    def __init__(self, mode, target):
        self.mode, self.target = mode, target
        self.readable = True
        self.write_fails = False
        self.crash_before_write = False
        self.crash_after_write = False
        self.writes = []
        self.max_target_seen = target

    def reading(self):
        return {'selected_mode': self.mode, 'target_c': self.target, 'equipment_state': 0, 'indoor_c': 19.5}

    def read(self):
        if not self.readable:
            return 1, None
        return 0, self.reading()

    def write(self, c):
        if self.crash_before_write:
            self.crash_before_write = False
            raise Crash('killed before the write')
        if self.write_fails or not self.readable:
            return 4, None
        if not 10.0 <= float(c) <= 23.0:
            return 1, None            # the helper refuses
        self.writes.append(float(c))
        self.mode, self.target = HEAT, float(c)
        self.max_target_seen = max(self.max_target_seen, self.target) if self.target is not None else None
        if self.crash_after_write:
            self.crash_after_write = False
            raise Crash('killed after the write, before anything else')
        return 0, self.reading()

    def state(self):
        return self.mode, self.target


def load(path, name, folder):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.subprocess = Guard()
    mod.T6_DIR = str(folder / 'no-such-t6')
    mod.T6_PY = str(folder / 'no-such-python.exe')
    mod.LOG = folder / 'heating-hold.log'
    mod.HELPER = folder / 'no-such-helper.py'
    for attr in ('STATE', 'LOCK', 'HERE'):
        if hasattr(mod, attr):
            setattr(mod, attr, folder / getattr(mod, attr).name if attr != 'HERE' else folder)
    return mod


class Prog:
    """One program, its stand-in thermostat and its own folder."""

    def __init__(self, path, name, thermostat, folder):
        self.t = thermostat
        self.mod = load(path, name, folder)
        self.new = hasattr(self.mod, 'read_thermostat')
        if self.new:
            self.mod.read_thermostat = self.t.read
            self.mod.write_heat_target = self.t.write
        else:
            self.mod.t6 = lambda op: self.t.read() if op == 'read' else (_ for _ in ()).throw(
                RealPathCalled('old program asked the script for ' + op))
            self.mod.heat_target = self.t.write

    def run(self, op, token=None):
        """Exit code, or 'crash' when the stand-in killed the process; the printed first line in .out."""
        argv = ['heating-hold.py', op] + ([token] if token is not None else [])
        old_argv = sys.argv
        sys.argv = argv
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                return self.mod.main()
        except Crash:
            return 'crash'
        finally:
            sys.argv = old_argv
            self.out = buf.getvalue().strip()

    def state_file(self):
        p = getattr(self.mod, 'STATE', None)
        return p is not None and p.exists()


class Scenarios:
    """Each test states the thermostat's final state and whether it is the found one or untouched."""

    PROGRAM = None
    NAME = None

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('HOLD_TEST_TMP'))
        self.folder = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def prog(self, mode, target):
        t = Thermostat(mode, target)
        return Prog(self.PROGRAM, self.NAME, t, self.folder)

    def new_only(self, p, code, want):
        if p.new:
            self.assertEqual(code, want)

    # ---------------------------------------------------------------- found settings
    def test_found_21(self):
        """Final: Heat 21, the found setting."""
        p = self.prog(HEAT, 21.0)
        self.new_only(p, p.run('check'), 1)
        self.assertEqual(p.run('hold'), 0)
        self.assertEqual(p.t.state(), (HEAT, 15.0))
        self.new_only(p, p.run('check', p.out), 0)
        self.assertEqual(p.run('release', p.out), 0)
        self.new_only(p, p.run('check'), 1)
        self.assertEqual(p.t.state(), (HEAT, 21.0))

    def test_found_between_hold_and_21(self):
        """Final: Heat 18, the found setting (old: Heat 21)."""
        p = self.prog(HEAT, 18.0)
        self.assertEqual(p.run('hold'), 0)
        self.assertEqual(p.t.state(), (HEAT, 15.0))
        self.assertEqual(p.run('release', p.out), 0)
        self.assertEqual(p.t.state(), (HEAT, 18.0))

    def test_found_at_hold_target(self):
        """Final: Heat 15 untouched, no write at all (old: Heat 21)."""
        p = self.prog(HEAT, 15.0)
        self.assertEqual(p.run('hold'), 0)
        self.new_only(p, p.run('check', p.out), 0)
        self.assertEqual(p.run('release', p.out), 0)
        self.new_only(p, p.run('check'), 1)
        self.assertEqual(p.t.state(), (HEAT, 15.0))
        self.assertEqual(p.t.writes, [])

    def test_found_below_hold_target(self):
        """Final: Heat 12 untouched; never raised during the hold (old: raised to 15, then Heat 21)."""
        p = self.prog(HEAT, 12.0)
        self.assertEqual(p.run('hold'), 0)
        self.assertEqual(p.t.state(), (HEAT, 12.0))
        self.new_only(p, p.run('check', p.out), 0)
        self.assertEqual(p.run('release', p.out), 0)
        self.assertEqual(p.t.state(), (HEAT, 12.0))
        self.assertEqual(p.t.writes, [])
        self.assertEqual(p.t.max_target_seen, 12.0)

    def test_mode_not_heat(self):
        """Final: Off with its target untouched; the mode never changed (old: Heat 15, then Heat 21)."""
        p = self.prog(OFF, 18.0)
        self.assertEqual(p.run('hold'), 0)
        self.assertEqual(p.t.state(), (OFF, 18.0))
        self.new_only(p, p.run('check', p.out), 0)
        self.assertEqual(p.run('release', p.out), 0)
        self.assertEqual(p.t.state(), (OFF, 18.0))
        self.assertEqual(p.t.writes, [])

    def test_found_above_writable_range(self):
        """Final: Heat 24 untouched: a target the helper could not write back is never lowered."""
        p = self.prog(HEAT, 24.0)
        self.new_only(p, p.run('hold'), 0)
        self.assertEqual(p.t.state(), (HEAT, 24.0))
        self.new_only(p, p.run('release', p.out), 0)
        self.assertEqual(p.t.state(), (HEAT, 24.0))
        self.assertEqual(p.t.writes, [])

    # ---------------------------------------------------------------- failures at the hold
    def test_unreadable_at_hold(self):
        """Final: Heat 18 untouched; no state file; the product's later release writes nothing (old: 21)."""
        p = self.prog(HEAT, 18.0)
        p.t.readable = False
        self.assertEqual(p.run('hold'), 3)
        self.assertFalse(p.state_file())
        p.t.readable = True
        self.assertEqual(p.run('release', ''), 0)     # the product releases a failed hold's record
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.assertEqual(p.t.writes, [])

    def test_write_fails_at_hold(self):
        """Final: Heat 18 untouched; the record cleared by the release without a write (old: 21)."""
        p = self.prog(HEAT, 18.0)
        p.t.write_fails = True
        self.assertEqual(p.run('hold'), 4)
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        p.t.write_fails = False
        self.assertEqual(p.run('release', p.out), 0)
        self.assertFalse(p.state_file())
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.assertEqual(p.t.writes, [])

    def test_second_hold_before_release(self):
        """Final: Heat 18, the first hold's found setting; the record is not replaced by the held state (old: the
        second token reads the held state, and the release writes 21)."""
        p = self.prog(HEAT, 18.0)
        self.assertEqual(p.run('hold'), 0)
        first = p.out
        self.assertEqual(p.run('hold'), 0)
        self.new_only(p, p.out == first, True)
        self.assertEqual(p.t.writes, [15.0])
        self.assertEqual(p.run('release', p.out), 0)
        self.assertEqual(p.run('release', first), 0)
        self.assertEqual(p.t.state(), (HEAT, 18.0))

    # ---------------------------------------------------------------- releases
    def test_release_twice(self):
        """Final: Heat 18; the second release writes nothing (old: 21, twice)."""
        p = self.prog(HEAT, 18.0)
        p.run('hold')
        tok = p.out
        self.assertEqual(p.run('release', tok), 0)
        n = len(p.t.writes)
        self.assertEqual(p.run('release', tok), 0)
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.assertEqual(len(p.t.writes), n)

    def test_release_with_no_hold(self):
        """Final: Heat 18 untouched: a stray release or the receiver's sweep writes nothing (old: 21)."""
        p = self.prog(HEAT, 18.0)
        self.assertEqual(p.run('release', ''), 0)
        self.assertEqual(p.run('release'), 0)
        self.new_only(p, p.run('check'), 1)
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.assertEqual(p.t.writes, [])

    def test_write_fails_at_release_then_later_succeeds(self):
        """Final: Heat 18 after the retry; held at 15 between (old: 21)."""
        p = self.prog(HEAT, 18.0)
        p.run('hold')
        tok = p.out
        p.t.write_fails = True
        self.assertEqual(p.run('release', tok), 4)
        self.assertEqual(p.t.state(), (HEAT, 15.0))
        self.new_only(p, p.state_file(), True)
        p.t.write_fails = False
        self.assertEqual(p.run('release', tok), 0)
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.assertFalse(p.state_file())

    def test_unreadable_at_release_then_later(self):
        """Final: Heat 18; an unreadable thermostat keeps the record for a later release (old: 21)."""
        p = self.prog(HEAT, 18.0)
        p.run('hold')
        tok = p.out
        p.t.readable = False
        self.new_only(p, p.run('release', tok), 4)
        self.new_only(p, p.run('check', tok), 2)
        p.t.readable = True
        self.assertEqual(p.run('release', tok), 0)
        self.assertEqual(p.t.state(), (HEAT, 18.0))

    def test_change_by_hand_during_hold(self):
        """Final: Heat 19.5, the hand's setting, untouched (old: overwritten with 21)."""
        p = self.prog(HEAT, 18.0)
        p.run('hold')
        tok = p.out
        p.t.mode, p.t.target = HEAT, 19.5         # the owner's app, during the hold
        self.new_only(p, p.run('check', tok), 1)   # the product then releases and holds again
        n = len(p.t.writes)
        self.assertEqual(p.run('release', tok), 0)
        self.assertEqual(p.t.state(), (HEAT, 19.5))
        self.assertEqual(len(p.t.writes), n)
        self.assertFalse(p.state_file())

    def test_hand_change_after_a_lost_hold_then_new_hold(self):
        """Final: Heat 20, the hand's setting: a record left by a hold never released is not used to write over a
        later hand change (old: Heat 15 by the new hold, then 21)."""
        p = self.prog(HEAT, 18.0)
        p.run('hold')                               # its release never ran (the PC died, say)
        p.t.mode, p.t.target = HEAT, 20.0         # later changed by hand
        self.new_only(p, p.run('hold'), 4)         # nothing written over the hand
        self.assertEqual(p.t.state(), (HEAT, 20.0))
        self.assertEqual(p.run('release', ''), 0)
        self.assertEqual(p.t.state(), (HEAT, 20.0))
        self.assertFalse(p.state_file())

    def test_token_never_decides(self):
        """Final: Heat 18 whatever token the release is given (old: 21 whatever the token)."""
        p = self.prog(HEAT, 18.0)
        p.run('hold')
        self.assertEqual(p.run('release', '1/21'), 0)
        self.assertEqual(p.t.state(), (HEAT, 18.0))

    # ---------------------------------------------------------------- crashes
    def test_crash_between_state_file_and_write(self):
        """Final: Heat 18 untouched; the release finds the found setting and only clears the record (old:
        21)."""
        p = self.prog(HEAT, 18.0)
        p.t.crash_before_write = True
        self.assertEqual(p.run('hold'), 'crash')
        self.new_only(p, p.state_file(), True)
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.assertEqual(p.run('release', ''), 0)   # the watchdog: no token, the process having died
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.assertEqual(p.t.writes, [])
        self.assertFalse(p.state_file())

    def test_crash_after_hold_write(self):
        """Final: Heat 18: held at 15 by a hold that died after its write; the watchdog's release restores."""
        p = self.prog(HEAT, 18.0)
        p.t.crash_after_write = True
        self.assertEqual(p.run('hold'), 'crash')
        self.assertEqual(p.t.state(), (HEAT, 15.0))
        self.assertEqual(p.run('release', ''), 0)
        self.assertEqual(p.t.state(), (HEAT, 18.0))

    def test_crash_between_restore_and_deletion(self):
        """Final: Heat 18; the next release sees the found setting and only clears the record (old: 21)."""
        p = self.prog(HEAT, 18.0)
        p.run('hold')
        tok = p.out
        p.t.crash_after_write = True
        self.assertEqual(p.run('release', tok), 'crash')
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.new_only(p, p.state_file(), True)
        self.new_only(p, p.run('check', tok), 1)
        n = len(p.t.writes)
        self.assertEqual(p.run('release', tok), 0)
        self.assertEqual(len(p.t.writes), n)
        self.assertEqual(p.t.state(), (HEAT, 18.0))
        self.assertFalse(p.state_file())

    # ---------------------------------------------------------------- an unreadable state file
    def corrupt(self, text):
        p = self.prog(HEAT, 18.0)
        if not p.new:
            self.skipTest('the old program has no state file')
        p.run('hold')
        p.mod.STATE.write_text(text)
        n = len(p.t.writes)
        self.assertEqual(p.run('release', ''), 5)
        self.assertEqual(p.run('release', ''), 5)        # every retry: still nothing, still failing
        self.assertEqual(p.run('check'), 2)
        self.assertEqual(p.run('hold'), 5)
        self.assertEqual(len(p.t.writes), n)
        self.assertEqual(p.t.state(), (HEAT, 15.0))       # left at the hold target, never guessed
        self.assertTrue(p.mod.STATE.exists())
        self.assertEqual(p.mod.STATE.with_name(p.mod.STATE.name + '.bad').read_text(), text)

    def test_corrupt_state_file(self):
        """Final: Heat 15 (the hold target) untouched, every call failing loudly until a person looks."""
        self.corrupt('{"schema": "heating-hold-state-v1", "found_mode": ')

    def test_empty_state_file(self):
        """Final: Heat 15 untouched, as for a corrupt file."""
        self.corrupt('')

    # ---------------------------------------------------------------- one call at a time
    def test_calls_wait_for_each_other(self):
        """A check started while another call holds the lock waits for it (the product may run them together)."""
        import threading
        import time
        p = self.prog(HEAT, 18.0)
        if not p.new:
            self.skipTest('the old program takes no lock')
        p.run('hold')
        got = []

        def second_call():
            # What main() does for a call: the lock, then the command.
            with p.mod.Lock():
                got.append(p.mod.check())

        with p.mod.Lock():
            th = threading.Thread(target=second_call)
            th.start()
            time.sleep(0.6)
            self.assertTrue(th.is_alive())
        th.join(10)
        self.assertFalse(th.is_alive())
        self.assertEqual(got, [0])
        self.assertEqual(p.t.state(), (HEAT, 15.0))

    # ---------------------------------------------------------------- the review's five (qf-holdrestore review)
    def new_program_only(self, p):
        if not p.new:
            self.skipTest('a state record or the lock: the old program has neither')

    def test_r1_release_readback_differs(self):
        """The helper exits 0 but the thermostat still reads the hold target: the record stays (exit 4)."""
        p = self.prog(HEAT, 18.0)
        self.new_program_only(p)
        self.assertEqual(p.run('hold'), 0)
        p.mod.write_heat_target = lambda c: (0, {'selected_mode': HEAT, 'target_c': 15.0})
        self.assertEqual(p.run('release', p.out), 4)
        self.assertTrue(p.state_file())

    def test_r2_hold_readback_differs(self):
        """The helper exits 0 but the thermostat still reads the found target: the hold does not say held."""
        p = self.prog(HEAT, 18.0)
        self.new_program_only(p)
        p.mod.write_heat_target = lambda c: (0, {'selected_mode': HEAT, 'target_c': 18.0})
        self.assertEqual(p.run('hold'), 4)

    def test_r3_lock_timeout_is_not_released(self):
        """A call that cannot get the lock does not answer "released": check 2, release 6; nothing written."""
        p = self.prog(HEAT, 18.0)
        self.new_program_only(p)
        self.assertEqual(p.run('hold'), 0)
        p.mod.LOCK_WAIT_S = 1
        with p.mod.Lock():
            p.mod.time = FastTime(p.mod.time)
            try:
                code = p.run('check')
            except OSError:
                code = 1          # what Python's own exit would be
            try:
                rcode = p.run('release', '')
            except OSError:
                rcode = 1
        self.assertNotEqual(code, 1)
        self.assertEqual(code, 2)
        self.assertNotIn(rcode, (0, 1))
        self.assertEqual(p.t.state(), (HEAT, 15.0))

    def test_r4_state_record_off_with_hold_is_not_written_from(self):
        """A state record with an Off found mode and a hold target: no write (it would switch Off to Heat)."""
        p = self.prog(HEAT, 15.0)
        self.new_program_only(p)
        p.mod.STATE.write_text(json.dumps({'schema': 'heating-hold-state-v1', 'found_mode': 0,
                                           'found_target_c': 18.0, 'hold_target_c': 15.0}))
        p.run('release', '')
        self.assertEqual(p.t.writes, [])

    def test_r5_state_record_with_a_raising_hold_target_is_not_written_from(self):
        """A state record whose hold target is above its found target: `hold` writes nothing."""
        p = self.prog(HEAT, 18.0)
        self.new_program_only(p)
        p.mod.STATE.write_text(json.dumps({'schema': 'heating-hold-state-v1', 'found_mode': 1,
                                           'found_target_c': 18.0, 'hold_target_c': 23.0}))
        p.run('hold')
        self.assertEqual(p.t.writes, [])

    # ---------------------------------------------------------------- the guard itself
    def test_real_path_fails_loudly(self):
        """The unreplaced outside calls raise instead of reaching the thermostat."""
        p = self.prog(HEAT, 18.0)
        fresh = load(self.PROGRAM, self.NAME + '_raw', self.folder)
        if p.new:
            with self.assertRaises(RealPathCalled):
                fresh.read_thermostat()
            with self.assertRaises(RealPathCalled):
                fresh.write_heat_target(15)
        else:
            with self.assertRaises(RealPathCalled):
                fresh.t6('read')
            with self.assertRaises(RealPathCalled):
                fresh.heat_target(15)


OLD_DEFECTS = {
    'test_found_between_hold_and_21', 'test_found_at_hold_target', 'test_found_below_hold_target',
    'test_mode_not_heat', 'test_found_above_writable_range', 'test_unreadable_at_hold', 'test_write_fails_at_hold',
    'test_second_hold_before_release', 'test_release_twice', 'test_release_with_no_hold',
    'test_write_fails_at_release_then_later_succeeds', 'test_unreadable_at_release_then_later',
    'test_change_by_hand_during_hold', 'test_hand_change_after_a_lost_hold_then_new_hold',
    'test_token_never_decides', 'test_crash_between_state_file_and_write', 'test_crash_after_hold_write',
    'test_crash_between_restore_and_deletion',
}


class NewProgram(Scenarios, unittest.TestCase):
    PROGRAM = NEW
    NAME = 'heating_hold_new'


class OldProgram(Scenarios, unittest.TestCase):
    PROGRAM = OLD
    NAME = 'heating_hold_old'


def _expect_failure(name):
    # A wrapper of its own: marking the shared function would mark the new program's test too.
    f = getattr(Scenarios, name)

    def wrapper(self):
        return f(self)
    wrapper.__doc__ = f.__doc__
    return unittest.expectedFailure(wrapper)


for _name in OLD_DEFECTS:
    setattr(OldProgram, _name, _expect_failure(_name))


if __name__ == '__main__':
    unittest.main(verbosity=2)
