"""Mutation run for the review of qf-holdrestore: each mutant of heating-hold.py is run through the lane's own
NewProgram tests (test_heating_hold.py), with the lane's stand-in and its subprocess guard.

    python -I mutate.py <path to qf-rigsessions folder> <scratch folder>

Nothing here reaches the thermostat: mutants are written to the scratch folder and loaded only by the lane's
test loader, which replaces `subprocess`, T6_DIR, T6_PY, HELPER, LOG, STATE, LOCK and HERE before any call.
This script asserts that the loader still does so before it runs anything.
"""
import importlib.util
import io
import pathlib
import sys
import unittest

sys.dont_write_bytecode = True
LANE = pathlib.Path(sys.argv[1]).resolve()
SCRATCH = pathlib.Path(sys.argv[2]).resolve()
SCRATCH.mkdir(parents=True, exist_ok=True)
SRC = (LANE / 'heating-hold.py').read_text()

MUTANTS = {
    # The four the root named.
    'M1 never-raise guard removed (lower whatever the found target)':
        [('found[1] is not None and found[1] > HOLD_C + NEAR_C\n', 'found[1] is not None\n')],
    'M2 release restores from the token':
        [("rc, r = write_heat_target(s['found'][1])",
          "rc, r = write_heat_target(float(tok.split('/')[1]) if tok and '/' in tok else s['found'][1])")],
    'M3 state file deleted before the restore and its read-back':
        [("    try:\n        rc, r = write_heat_target(s['found'][1])",
          "    drop_state()\n    try:\n        rc, r = write_heat_target(s['found'][1])")],
    'M4 hold writes the thermostat before the state file':
        [("        write_state(found, target)\n        s = {'found': found, 'hold_target_c': target}\n"
          "        kept = False\n",
          "        if target is not None:\n            write_heat_target(target)\n"
          "        write_state(found, target)\n        s = {'found': found, 'hold_target_c': target}\n"
          "        kept = False\n")],
    # Further mutants of this review.
    'M5 mode test removed (an Off thermostat is held)':
        [('target = HOLD_C if (found[0] == HEAT and ', 'target = HOLD_C if (')],
    'M6 release ignores a hand change (restores whenever not found)':
        [("    if not same(now, left_by_hold(s)):\n        drop_state()",
          "    if False:\n        drop_state()")],
    'M7 hold ignores a hand change since an earlier hold':
        [("    if kept and not same(now, s['found']):", "    if False:")],
    'M8 release drops the state file even when the restore failed':
        [("    if ok:\n        drop_state()", "    if True:\n        drop_state()")],
    'M9 hold overwrites a kept state file with what it reads now':
        [("    if s is None:\n        # The found setting", "    if True:\n        # The found setting")],
    'M10 check reads held whenever a state file exists':
        [("    code = 0 if same(now, left_by_hold(s)) else 1", "    code = 0")],
    'M11 lock does nothing':
        [("        self.f = open(LOCK, 'a+')\n", "        self.f = open(LOCK, 'a+')\n        return self\n")],
    'M12 writable range test removed':
        [("\n                            and WRITABLE_C[0] <= found[1] <= WRITABLE_C[1])", ")")],
    'M13 corrupt state file read as no state file':
        [("        raise BadState('not a state record')", "        return None")],
    'M14 release ignores the read-back value (exit code only)':
        [("    ok = rc == 0 and same(pair(r), s['found'])", "    ok = rc == 0")],
    'M15 hold ignores the read-back value (exit code only)':
        [("    ok = rc == 0 and same(pair(r), want)", "    ok = rc == 0")],
    'M16 release writes the hold target over a hand change instead of nothing':
        [("        why='changed by hand during the hold: left as it is')\n        return 0",
          "        why='changed by hand during the hold: left as it is')\n"
          "        write_heat_target(s['found'][1]) if s['found'][0] == HEAT and s['found'][1] else None\n"
          "        return 0")],
    'M17 lock time-out returns from the lock without holding it':
        [("                if time.monotonic() > end:\n                    raise",
          "                if time.monotonic() > end:\n                    return self")],
    'M18 tolerance widened from 0.3 to 3 C':
        [("NEAR_C = 0.3 ", "NEAR_C = 3.0 ")],
    'M19 release keeps the state file after reading the found setting':
        [("    if same(now, s['found']):\n        drop_state()", "    if same(now, s['found']):\n        pass")],
    'M20 unreadable thermostat at release reads as released (exit 0)':
        [("        note(op='release', token=tok, found=list(s['found']), error=why, state_kept=True)\n        return 4",
          "        note(op='release', token=tok, found=list(s['found']), error=why, state_kept=True)\n        return 0")],
}


def load_tests_module():
    spec = importlib.util.spec_from_file_location('lane_tests', LANE / 'test_heating_hold.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def guard_ok(tm, path):
    """The loader replaces every outside path before a test can call it."""
    folder = SCRATCH / 'guardcheck'
    folder.mkdir(exist_ok=True)
    mod = tm.load(path, 'guardcheck', folder)
    assert isinstance(mod.subprocess, tm.Guard), 'subprocess not replaced'
    for name in ('T6_DIR', 'T6_PY', 'HELPER', 'LOG', 'STATE', 'LOCK', 'HERE'):
        v = str(getattr(mod, name))
        assert v.startswith(str(folder)), (name, v)
    try:
        mod.read_thermostat()
    except tm.RealPathCalled:
        pass
    else:
        raise AssertionError('read_thermostat reached past the guard')
    try:
        mod.write_heat_target(15)
    except tm.RealPathCalled:
        pass
    else:
        raise AssertionError('write_heat_target reached past the guard')
    return True


def run(tm, path):
    tm.NewProgram.PROGRAM = path
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tm.NewProgram)
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    bad = [t.id().split('.')[-1] for t, _ in res.failures + res.errors]
    return res.testsRun, bad


def main():
    tm = load_tests_module()
    import os
    os.environ.setdefault('HOLD_TEST_TMP', str(SCRATCH / 'tmp'))
    (SCRATCH / 'tmp').mkdir(exist_ok=True)
    base = SCRATCH / 'mutant-base.py'
    base.write_text(SRC)
    guard_ok(tm, base)
    n, bad = run(tm, base)
    print('base: %d tests, %d failing %s' % (n, len(bad), bad))
    survivors = []
    for name, edits in MUTANTS.items():
        text = SRC
        for old, new in edits:
            assert text.count(old) == 1, (name, 'edit does not apply once', text.count(old))
            text = text.replace(old, new)
        path = SCRATCH / ('mutant-%s.py' % name.split()[0])
        path.write_text(text)
        guard_ok(tm, path)
        n, bad = run(tm, path)
        print('%s: %d tests, caught by %d: %s' % (name, n, len(bad), ', '.join(bad) or 'SURVIVES'))
        if not bad:
            survivors.append(name)
    print('survivors: %s' % (survivors or 'none'))


if __name__ == '__main__':
    main()
