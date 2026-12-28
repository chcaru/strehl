"""The two example tests for `stripes` alone, in the reviewed tree, with the program set."""
import sys; sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-stripes/scripts'); import importlib.util, unittest
s = importlib.util.spec_from_file_location('th', 'C:/strehl-scratch/impl/wt/qf-review-stripes/scripts/test-help.py'); m = importlib.util.module_from_spec(s); sys.modules['th'] = m; s.loader.exec_module(m); m.H.CALLS = {'stripes': m.H.CALLS['stripes']} if isinstance(m.H.CALLS, dict) else ['stripes']
r = unittest.TextTestRunner().run(unittest.TestSuite([m.Examples('test_every_example_runs'), m.Binds('test_the_second_line_is_what_happens')])); print('RAN', r.testsRun, 'failed', len(r.failures) + len(r.errors))
