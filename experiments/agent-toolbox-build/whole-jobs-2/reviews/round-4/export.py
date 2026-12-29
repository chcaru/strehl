"""The test of the stopped export N times, and what its child said where it had ended before it was stopped"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import importlib.util, io, os, time, unittest, psutil
S = os.environ.get('TREE', 'C:/strehl-scratch/impl/wt/tb-review-wholejobs4') + '/scripts'
sys.path.insert(0, S)
s = importlib.util.spec_from_file_location('tg', S + '/test-bench-guards.py'); T = importlib.util.module_from_spec(s); sys.modules['tg'] = T; s.loader.exec_module(T)
kid = T.Guards.child
kids = []
def child(self, *a, **k):
    p = kid(self, *a, **k); kids.append(p); return p
T.Guards.child = child
bad = 0
for n in range(int(sys.argv[1])):
    t = time.time(); r = unittest.TextTestRunner(stream=io.StringIO()).run(T.Guards('test_a_stopped_export_leaves_no_file_under_its_name'))
    if not r.wasSuccessful():
        bad += 1; print(n, round(time.time() - t), 's |', (r.errors + r.failures)[0][1][-200:], '| the child, exit', kids[-1].poll(), 'said:', [str(x)[-1500:] for x in kids[-1].communicate()], flush=True)
print(bad, 'failed of', sys.argv[1])
