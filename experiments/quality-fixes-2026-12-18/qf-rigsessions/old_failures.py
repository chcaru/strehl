"""Prints why each scenario fails on the old program (no expected-failure markers), to show the failures are the
thermostat's final state or a write, not the harness.

    python -I old_failures.py
"""
import importlib.util
import pathlib
import sys
import unittest

sys.dont_write_bytecode = True

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('hold_tests', HERE / 'test_heating_hold.py')
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)


class Plain(T.Scenarios, unittest.TestCase):
    PROGRAM = T.OLD
    NAME = 'heating_hold_old_plain'


result = unittest.TestResult()
unittest.defaultTestLoader.loadTestsFromTestCase(Plain).run(result)
for test, tb in result.failures + result.errors:
    kind = 'ERROR' if (test, tb) in result.errors else 'FAIL'
    lines = [line for line in tb.strip().splitlines() if line.strip()]
    last = next((line for line in lines if 'Error:' in line), lines[-1])
    print('%-5s %-52s %s' % (kind, test.id().split('.')[-1], last.strip()[:150]))
print('ran', result.testsRun, 'failures', len(result.failures), 'errors', len(result.errors),
      'skipped', len(result.skipped))
