"""test-help.py's own test of the examples, for the named calls alone. python -B two-examples.py <scripts folder> price lies_on"""
import sys, importlib.util, unittest
where, *names = sys.argv[1:]
sys.path.insert(0, where)
spec = importlib.util.spec_from_file_location('test_help', where + '/test-help.py'); t = importlib.util.module_from_spec(spec); sys.modules['test_help'] = t; spec.loader.exec_module(t)
t.H.CALLS = {n: t.H.CALLS[n] for n in names}
s = unittest.TestSuite([t.Examples('test_every_example_runs')])
sys.exit(not unittest.TextTestRunner(verbosity=2).run(s).wasSuccessful())
