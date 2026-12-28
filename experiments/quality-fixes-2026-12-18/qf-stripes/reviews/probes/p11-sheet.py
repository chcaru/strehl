import sys, importlib.util, unittest
P = sys.argv[1]; sys.path.insert(0, P + '/scripts'); s = importlib.util.spec_from_file_location('th', P + '/scripts/test-help.py'); m = importlib.util.module_from_spec(s); sys.modules['th'] = m; s.loader.exec_module(m); n = sys.argv[2].split(','); m.H.CALLS = {k: m.H.CALLS[k] for k in n} if isinstance(m.H.CALLS, dict) else n
r = unittest.TextTestRunner().run(unittest.TestSuite([m.Binds('test_the_second_line_is_what_happens')])); print('failed', len(r.failures) + len(r.errors), [str(x[0])[-12:] for x in r.failures + r.errors])
